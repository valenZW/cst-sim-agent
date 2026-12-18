#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
CST Connection Management — CST-sim-agent 连接管理层。

【文件思路】
- 本文件负责 CST 进程的生命周期：连接（connect）、打开/关闭项目、断开
  （disconnect）、状态查询。是 server.py → controller.py 之下、与 CST 之间的
  「最底层通道」。
- 复用策略：connect() 用 connect_to_any_or_new()（优先复用已运行实例）；
  open_project() 默认 create_new_env=False（复用已有 design_env，无连接才新建）。
  全链路贯彻「单实例持续操作」，避免多实例堆积。
- 连接状态保存在 CSTConnection 实例属性（design_env / project / model3d /
  is_connected）中，controller.py 持有该实例，所有工具操作都经它透传。

【功能说明】
  1. disconnect() 真正关闭 CST：工程分流处置（有价值工程 save 后 close，
     Untitled·临时测试工程用官方 Project.close() 直接丢弃，语义=不保存关闭）；
     design_env.close() 独立 try 必达；关闭后轮询验证 DE 主进程 pid 退出
     （只查不杀）；结果结构化返回。
  2. connect() 启用 quiet_mode 抑制模态弹窗
  3. get_project_state() 支持会话恢复/项目复用

【关键约定】
- 禁止 taskkill 强杀本进程启动的 CST 子进程——会连坐杀死 MCP server
  （见文件头约定）。优雅关闭一律走 close_design_environment()。
"""

import sys
import os
import time
import logging
from typing import Optional, Any, Dict, List
from contextlib import contextmanager
from pathlib import Path

# ---------------------------------------------------------------------------
# 1. Official CST Python library paths (CST_INSTALL_DIR override + auto-detect)
# ---------------------------------------------------------------------------
CST_PYTHON_PATHS = []
_env_dir = os.environ.get("CST_INSTALL_DIR")
if _env_dir:
    CST_PYTHON_PATHS.append(os.path.join(_env_dir, "AMD64", "python_cst_libraries"))
# 自动探测：遍历所有盘符的标准安装位置（不写死盘符，CST 装在任何盘都能找到）
import string as _string
for _drive in _string.ascii_uppercase:
    for _pf in (f"{_drive}:\\Program Files", f"{_drive}:\\Program Files (x86)"):
        for _ver in ("2026", "2025", "2024"):
            CST_PYTHON_PATHS.append(
                os.path.join(_pf, f"CST Studio Suite {_ver}", "AMD64", "python_cst_libraries")
            )
for _p in CST_PYTHON_PATHS:
    if os.path.exists(_p):
        sys.path.insert(0, _p)
        logging.info("Added CST Python library: %s", _p)
        break

# ---------------------------------------------------------------------------
# 2. Official CST Python API (cst.interface)
# ---------------------------------------------------------------------------
try:
    import cst.interface  # noqa: E402  (2026 官方库路径已在上方 sys.path 注入)
except ImportError as exc:
    raise ImportError(
        "无法导入 CST 官方 Python 库 cst.interface。请确认已安装 CST Studio Suite "
        "2024/2025/2026，或设置环境变量 CST_INSTALL_DIR 指向 CST 安装根目录"
        r"（如 C:\Program Files\CST Studio Suite 2026）。"
        f"原始错误: {exc}"
    ) from exc

logger = logging.getLogger(__name__)


def _pid_alive(pid: int) -> bool:
    """Check whether a Windows process PID is still alive (read-only).

    用于 disconnect 关闭 DE 后验证进程是否真退。
    只查不杀——禁止 taskkill 连坐（见文件头约定）。
    """
    try:
        import subprocess
        out = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}"],
            capture_output=True, text=True, errors="replace", timeout=10,
        )
        # 查询本身出错（非零退出/有 stderr）时无法判断，保守按「仍存活」处理，
        # 避免把 tasklist 的失败误报成「进程已退出」。
        if out.returncode != 0 or (out.stderr or "").strip():
            return True
        return (str(pid) in out.stdout) and ("No tasks" not in out.stdout)
    except Exception:
        return True  # 查询失败时保守认为进程仍存活


# ---------------------------------------------------------------------------
# 支持的工程类型（对应官方 DesignEnvironment.new_<type>() 与 ProjectType 枚举）
# cst_create_project 扩为 8 类型通用版，白名单校验。
# ---------------------------------------------------------------------------
PROJECT_TYPES = ("mws", "pcbs", "ems", "ps", "cs", "ds", "mps", "fd3d")


class CSTConnection:
    """CST connection manager — single session, proper lifecycle."""

    def __init__(self):
        self.design_env: Optional[Any] = None
        self.project: Optional[Any] = None
        self.model3d: Optional[Any] = None
        self.is_connected: bool = False

    # ------------------------------------------------------------------
    # connect
    # ------------------------------------------------------------------

    def connect(self, new_project: bool = False, reuse_existing: bool = True,
                project_type: str = "mws") -> bool:
        """Connect to a running CST instance (or start a new one).

        两层分离原则（BP-028）：
          - 进程层：永远复用已有 CST 进程（connect_to_any_or_new），绝不多开
            （经验固化）。
          - 工程层：是否新建**只由显式请求 new_project 决定**，不看现场状态——
            new_project=True 无条件新建，new_project=False
            才看 has_active_project() 复用。

        工程类型：new_project=True 时按 project_type
        新建对应模块的空白工程（new_mws / new_pcbs / new_ps / ...），白名单
        PROJECT_TYPES 校验。判断工程类型是调用方（agent/用户）的职责——按
        任务性质传参，工具只执行不猜。

        Args:
            new_project: True = 在当前（复用）进程里**总是新建**一个空白
                工程（create_project 语义：复用进程 + 新建工程）。False =
                复用已有活动工程（"什么都不说" = 复用当前）。
            reuse_existing: If already connected, skip reconnection.
            project_type: 新建工程的 CST 模块类型（mws/pcbs/ems/ps/cs/ds/
                mps/fd3d），仅 new_project=True 时生效，默认 "mws"。
        """
        if project_type.lower() not in PROJECT_TYPES:
            raise ValueError(
                f"unknown project_type '{project_type}', "
                f"valid: {list(PROJECT_TYPES)}"
            )
        # Re-use existing connection if valid.
        # 关键：`not new_project` —— 显式请求新建时**必须绕过短路**，
        # 否则已连接会直接 return True，new_mws() 永不执行（创建工具"误报成功"）。
        if reuse_existing and not new_project and self.is_connected and self.design_env:
            try:
                if hasattr(self.design_env, 'is_connected') and self.design_env.is_connected():
                    logger.info("Reusing existing CST connection")
                    return True
            except Exception:
                logger.warning("Existing connection validation failed — reconnecting")

        try:
            # 连接到任意已运行的 CST，或启动一个新的（复用优先）。
            # connect_to_any_or_new() 内部会先探测 running_design_environments()，
            # 有实例则复用，无实例才启动新进程 —— 这是「单实例」的基石。
            self.design_env = cst.interface.DesignEnvironment.connect_to_any_or_new()
            logger.info("Connected to CST Design Environment")

            # --- suppress all modal message boxes via quiet mode ---
            try:
                self.design_env.set_quiet_mode(True)
                logger.info("Quiet mode enabled — modal dialogs suppressed")

                # CST 2026: set_quiet_mode() itself pops a notification dialog.
                # Auto-dismiss it by clicking Minimize button (or wait + timeout).
                import time
                time.sleep(0.5)  # Give CST time to show the notification
                try:
                    # Try to programmatically dismiss the quiet mode notification
                    # CST 2026 may respond to window.minimize() or a key press
                    # This is best-effort; if it fails, we continue anyway
                    if hasattr(self.design_env, '_com_object'):
                        # Access underlying COM object if available
                        com_obj = self.design_env._com_object
                        if hasattr(com_obj, 'ExecuteCommand'):
                            # Try a CST VBA command to dismiss notifications
                            com_obj.ExecuteCommand('System.MsgBoxResult = 1')  # Default OK
                except Exception as e:
                    logger.warning("Could not auto-dismiss quiet mode notification: %s", e)
                    # Continue anyway — the notification won't block further operations

            except Exception:
                logger.warning("Could not enable quiet mode (non-critical)")

            # Detect existing project.
            # new_project=True 时**无条件**新建——即使已有活动工程也新建，
            # 使 cst_create_project「新建工程」语义名副其实：若复用已打开工程，
            # 二次调用会复用旧工程、残留旧几何（如 STEP 重复导入叠加成 2N 个 solid）。
            if new_project:
                # 按 project_type 动态分发到官方 new_<type>()
                method = getattr(self.design_env, f"new_{project_type.lower()}")
                self.project = method()
                logger.info("Created new %s project", project_type.upper())
            elif self.design_env.has_active_project():
                self.project = self.design_env.active_project()
                logger.info("Reusing existing active project")
            else:
                logger.info("No active project — use cst_open_project to open one")

            # Acquire 3D modeler handle
            if self.project and hasattr(self.project, 'model3d'):
                self.model3d = self.project.model3d

            self.is_connected = True
            return True

        except Exception as exc:
            logger.error("Failed to connect to CST: %s", exc)
            self.is_connected = False
            return False

    # ------------------------------------------------------------------
    # project state (reconnect support)
    # ------------------------------------------------------------------

    def get_project_state(self) -> Dict[str, Any]:
        """Return a summary of the current project state for the agent to consume.

        This is the key enabler for 'resume from where I left off'.

        - project.materials() / project.solver() 官方 Project 没有（读取会失真）
          → 改用 m3d 的 Solid.GetNumberOfShapes + Material.GetNumberOfMaterials
          + get_active_solver_name()。
        - project_name 用 filename() 的 basename（官方 Project 有 filename()，
          无 name()）。
        """
        state: Dict[str, Any] = {
            "connected": self.is_connected,
            "has_project": self.project is not None,
        }
        if not self.project:
            return state

        # 工程名 = 文件 basename（官方 Project 只有 filename()，无 name()）
        try:
            fname = self.project.filename()
            state["project_path"] = fname
            state["project_name"] = str(Path(fname).name) if fname else None
        except Exception:
            state["project_path"] = None
            state["project_name"] = None

        # 几何体数量（官方 Model3D.Solid）
        try:
            state["shape_count"] = int(self.model3d.Solid.GetNumberOfShapes())
        except Exception:
            state["shape_count"] = 0

        # 材料数量（官方 Model3D.Material）
        try:
            state["material_count"] = int(self.model3d.Material.GetNumberOfMaterials())
        except Exception:
            state["material_count"] = 0

        # 求解器类型（官方 Model3D.get_active_solver_name()）
        try:
            state["solver_type"] = self.model3d.get_active_solver_name()
        except Exception:
            state["solver_type"] = None

        return state

    # ------------------------------------------------------------------
    # close / disconnect
    # ------------------------------------------------------------------

    def get_project_type(self) -> Optional[str]:
        """当前活动工程的官方类型名（小写，如 "fd3d"/"mws"），无工程/未知返回 None。

        fd3d 是 8 类型里唯一启动独立子进程的模块，通用 Project.close()/save()
        不可靠，工具层须先识别类型再分流。官方 Project.project_type() 返回
        ProjectType 枚举（repr 如 "ProjectType.FD3D: 24"，注意是方法不是属性），
        取 .name 转小写；兜底用 str() 搜白名单关键词。
        """
        if not self.project:
            return None
        try:
            pt = self.project.project_type()
            name = getattr(pt, "name", None)
            if name:
                return str(name).lower()
            s = str(pt).upper()
            for t in PROJECT_TYPES:
                if t.upper() in s:
                    return t
            return None
        except Exception as exc:
            logger.warning("get_project_type failed: %s", exc)
            return None

    def _is_fd3d(self) -> bool:
        """当前工程是否为 FD3D（Filter Designer 3D，独立子进程模块）。"""
        return self.get_project_type() == "fd3d"

    def close_project(self, save: bool = False) -> bool:
        """Close current project, optionally saving first.

        fd3d 分流：FD3D 是独立子进程模块，通用 Project.close() 会挂起
        （被「关闭前保存确认」流程阻塞，且污染后续 env.close()）。官方正解
        = project.filter_designer_3d.close()。save 对 fd3d 无意义（官方
        Python 接口无保存能力），一律直接关。
        """
        if not self.project:
            return True
        if self._is_fd3d():
            try:
                logger.info("FD3D project detected — closing via filter_designer_3d")
                self.project.filter_designer_3d.close()
                self.project = None
                self.model3d = None
                logger.info("FD3D project closed")
                return True
            except Exception as exc:
                logger.error("Failed to close FD3D project: %s", exc)
                return False
        try:
            if save:
                logger.info("Saving project before closing...")
                self.project.save()
            self.project.close()
            self.project = None
            self.model3d = None
            logger.info("Project closed")
            return True
        except Exception as exc:
            logger.error("Failed to close project: %s", exc)
            return False

    def close_design_environment(self) -> bool:
        """Close the CST Design Environment (the entire application)."""
        if not self.design_env:
            return True
        result: Dict[str, Any] = {
            "project_handled": None, "de_closed": False,
            "pid_gone": False, "remaining_pids": [],
        }

        # ① 工程分流处置：有价值工程先 save 再 close；
        #    Untitled/临时测试工程用官方 Project.close()（语义=不保存直接关闭）丢弃。
        #    两种都让 CST 拿到明确答复 → 关闭流程不被「是否保存」确认阻塞。
        if self.project:
            try:
                # fd3d 分流：独立子进程模块，通用
                # Project.close() 会挂起；官方正解 filter_designer_3d.close()。
                # 无 Python 保存能力，UI 工作流才谈保存，此处直接关。
                if self._is_fd3d():
                    self.project.filter_designer_3d.close()
                    result["project_handled"] = "fd3d closed via filter_designer_3d"
                    logger.info("FD3D project closed via filter_designer_3d")
                else:
                    fname = self.project.filename() or ""
                    is_temp = (
                        not fname
                        or "Untitled" in fname
                        or "CSTDE" in fname
                        or "\\Temp\\" in fname
                    )
                    if is_temp:
                        self.project.close()  # 官方：不保存直接关闭
                        result["project_handled"] = f"discarded (untitled/temp: {fname})"
                        logger.info("Project discarded (untitled/temp): %s", fname)
                    else:
                        self.project.save()
                        self.project.close()
                        result["project_handled"] = f"saved then closed ({fname})"
                        logger.info("Project saved then closed: %s", fname)
            except Exception as exc:
                result["project_handled"] = f"error: {exc}"
                logger.error("Error disposing project: %s", exc)
            finally:
                self.project = None
                self.model3d = None
        else:
            result["project_handled"] = "none"

        # ② 关闭 DE（独立 try，绝不因工程处置失败而跳过）
        de_pid: Optional[int] = None
        try:
            if self.design_env:
                try:
                    # 官方 cst.interface.DesignEnvironment.pid 是方法（需调用）
                    de_pid = self.design_env.pid()
                except Exception:
                    de_pid = None
                self.design_env.close()
                result["de_closed"] = True
                logger.info("Design Environment close() requested (pid=%s)", de_pid)
        except Exception as exc:
            result["de_closed"] = False
            result["de_close_error"] = str(exc)
            logger.error("Error closing Design Environment: %s", exc)

        # ③ 验证 DE 主进程退出（只查不杀，最多等 15s）
        if de_pid:
            gone = False
            for _ in range(15):
                if not _pid_alive(de_pid):
                    gone = True
                    break
                time.sleep(1)
            result["pid_gone"] = gone
            if not gone:
                result["remaining_pids"] = [de_pid]
                logger.warning("DE pid %s still alive after close()", de_pid)
        else:
            result["pid_gone"] = None

        self.design_env = None
        self.is_connected = False
        return result

    def disconnect(self) -> Dict[str, Any]:
        """Disconnect and close CST — returns real closing result.

        直接透传 close_design_environment() 的结构化结果——DE 未关、
        进程未退、工程处置失败都会如实暴露。
        """
        if not self.design_env and not self.project:
            return {"success": False, "error": "not connected"}

        result = self.close_design_environment()
        # success = DE 已关 且 进程已退（无 pid 信息时按已退处理）
        result["success"] = bool(result["de_closed"]) and (result["pid_gone"] is not False)
        return result

    # ------------------------------------------------------------------
    # open project from file
    # ------------------------------------------------------------------

    def open_project(self, project_path: str, create_new_env: bool = False) -> bool:
        """Open a .cst project file.

        Args:
            project_path: Full path to the .cst file.
            create_new_env: If True, create a fresh Design Environment first.

        NOTE: CST may show an un-suppressible modal popup during project
        loading (e.g. missing geometry references).  If the call blocks
        indefinitely, the caller should use cst_check_quiet_mode to
        verify popup suppression is active, or fall back to manually
        dismissing the popup in the CST GUI.
        """
        import os as _os
        import traceback as _traceback

        # --- pre-flight: verify file exists ---
        if not _os.path.exists(project_path):
            logger.error("Project file not found: %s", project_path)
            return False

        try:
            # create_new_env=False 时：已有 design_env 则复用，避免多实例堆积
            # 。仅当显式要求新建、或从未连接过才新建。
            if create_new_env or not self.design_env:
                self.design_env = cst.interface.DesignEnvironment()
                try:
                    self.design_env.set_quiet_mode(True)
                except Exception:
                    pass

            # --- ensure quiet_mode is active (even with existing DE) ---
            try:
                if hasattr(self.design_env, 'in_quiet_mode') and not self.design_env.in_quiet_mode():
                    logger.warning("quiet_mode was OFF — re-enabling")
                    self.design_env.set_quiet_mode(True)
            except Exception:
                pass  # best effort

            logger.info("Opening project: %s", project_path)
            self.project = self.design_env.open_project(project_path)

            if self.project and hasattr(self.project, 'model3d'):
                self.model3d = self.project.model3d

            self.is_connected = True
            logger.info("Project opened")
            return True

        except Exception as exc:
            # --- capture full diagnostic context ---
            tb = _traceback.format_exc()
            logger.error("Failed to open project: %s\n%s", exc, tb)

            # Try CST's per-project log file for error clues
            try:
                log_candidates = [
                    _os.path.join(_os.path.dirname(project_path), "Result", "output.txt"),
                    _os.path.join(project_path, "Result", "output.txt"),
                ]
                for log_path in log_candidates:
                    if _os.path.exists(log_path):
                        with open(log_path, encoding="utf-8", errors="replace") as lf:
                            tail = lf.read()[-2000:]
                        logger.info("CST output.txt tail:\n%s", tail)
                        break
            except Exception:
                pass

            return False

    # ------------------------------------------------------------------
    # utilities
    # ------------------------------------------------------------------

    def list_open_projects(self) -> list:
        """Return list of open project paths."""
        if not self.design_env:
            return []
        try:
            return self.design_env.list_open_projects()
        except Exception:
            return []

    def get_design_environment_pid(self) -> int:
        """Return the PID of the connected CST process, or -1."""
        if not self.design_env:
            return -1
        try:
            return self.design_env.pid()
        except Exception:
            return -1

    def check_connection(self) -> bool:
        """Quick liveness check."""
        if not self.is_connected or not self.design_env:
            return False
        try:
            if self.design_env.pid() > 0:
                return True
        except Exception:
            pass
        return False

    def get_model3d(self) -> Optional[Any]:
        if not self.is_connected:
            raise RuntimeError("Not connected to CST — call connect() first")
        return self.model3d

    def get_messages(self) -> List[Dict[str, str]]:
        """Read the CST Messages Window via official Project.get_messages().

        官方返回类型标注为 object；实测返回 list[dict]（如
        {"text": "...", "type": "ERROR"}，累积保留全部历史消息）。这里统一归一成
        [{"type": str, "text": str}]，供 cst_get_messages 与 execute_vba 的静默
        失败检测共用。
        """
        if not self.project:
            return []
        raw = self.project.get_messages() if hasattr(self.project, "get_messages") else None
        if raw is None:
            return []
        items = raw if isinstance(raw, (list, tuple)) else [raw]
        out: List[Dict[str, str]] = []
        for item in items:
            if isinstance(item, dict):
                text = item.get("text")
                typ = item.get("type", "")
                out.append({
                    "type": str(typ or ""),
                    "text": str(item if text is None else text),
                })
            elif isinstance(item, str):
                if item.strip():
                    out.append({"type": "", "text": item})
            else:
                out.append({"type": "", "text": str(item)})
        return out

    def get_project(self) -> Optional[Any]:
        if not self.is_connected:
            raise RuntimeError("Not connected to CST — call connect() first")
        return self.project

    def get_design_env(self) -> Optional[Any]:
        if not self.is_connected:
            raise RuntimeError("Not connected to CST — call connect() first")
        return self.design_env


# ---------------------------------------------------------------------------
# Context manager
# ---------------------------------------------------------------------------

@contextmanager
def cst_connection(new_project: bool = False):
    """Context manager that ensures proper disconnect on exit."""
    conn = CSTConnection()
    try:
        if conn.connect(new_project=new_project):
            yield conn
        else:
            raise RuntimeError("Failed to connect to CST")
    finally:
        conn.disconnect()
