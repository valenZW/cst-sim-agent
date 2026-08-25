#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
CST Controller — cst-sim-agent 统一控制器。

【文件思路】
- 本文件是 MCP server 与 CST 之间的「门面层」(Facade)：对 server.py 暴露少量
  统一方法（connect / disconnect / open / save / execute_vba ...），把底层
  CSTConnection（connection.py）与官方 cst.interface（2026）的使用细节封装在内部。
- 设计原则：会话式自动化 = 单实例持续操作。connect 复用优先、open 复用优先，
  所有建模/仿真动作都作用在同一个已连接实例上，任务结束才 disconnect。

【结构】
- CSTController：唯一入口类，聚合一个 CSTConnection 实例
- execute_vba / set_frequency_range / set_parameter / start_solver 等为
  具体操作的薄封装，最终都落到 self.connection 或官方 API

【与连接层的协作】
- self.connection（CSTConnection）由 connect() 创建，open() 复用之
- 所有子操作通过 self.connection.get_*() 取得 project / model3d 后执行
"""

import os
import sys
import math
import logging
from collections import OrderedDict
from typing import Dict, Any, List, Tuple, Optional

from .connection import CSTConnection, cst_connection
from .popup_watchdog import run_with_popup_watchdog  # execute_vba 弹窗自动确认

# CST Python library path resolution：环境变量 CST_INSTALL_DIR 优先（可移植安装），
# 否则探测常见标准安装位置。官方库路径注入必须发生在 import cst.interface 之前
# （connection.py 的注入只在它自己被 import 后生效，本文件顶部 import cst.interface
# 会先执行 → 这里重复注入一次，幂等无害）。
_CST_PY_CANDIDATES = []
_env_dir = os.environ.get("CST_INSTALL_DIR")
if _env_dir:
    _CST_PY_CANDIDATES.append(os.path.join(_env_dir, "AMD64", "python_cst_libraries"))
_CST_PY_CANDIDATES += [
    r"C:\Program Files\CST Studio Suite 2026\AMD64\python_cst_libraries",
    r"C:\Program Files (x86)\CST Studio Suite 2026\AMD64\python_cst_libraries",
    r"C:\Program Files\CST Studio Suite 2025\AMD64\python_cst_libraries",
    r"C:\Program Files (x86)\CST Studio Suite 2025\AMD64\python_cst_libraries",
    r"C:\Program Files\CST Studio Suite 2024\AMD64\python_cst_libraries",
    r"C:\Program Files (x86)\CST Studio Suite 2024\AMD64\python_cst_libraries",
]
for _p in _CST_PY_CANDIDATES:
    if os.path.exists(_p):
        sys.path.insert(0, _p)
        break

import cst.interface  # noqa: E402,F401

# HAS_MZCST 兼容位：恒为 True，表示「官方 API 可用」。
HAS_MZCST = True

logger = logging.getLogger(__name__)


class CSTController:
    """Main controller — one-stop entry for all CST operations."""

    def __init__(self):
        self.connection: Optional[CSTConnection] = None
        self._initialized: bool = False

    # ------------------------------------------------------------------
    # lifecycle
    # ------------------------------------------------------------------

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()

    def connect(self, new_project: bool = False, reuse_existing: bool = True,
                project_type: str = "mws") -> bool:
        """Connect to CST and initialise all state.

        Args:
            new_project: Create a new blank project if none is active.
            reuse_existing: Reuse CST process + active project if available.
            project_type: 新建工程的 CST 模块类型（mws/pcbs/ems/ps/cs/ds/mps/
                fd3d），仅 new_project=True 时生效。
        """
        try:
            # 每次 connect 新建一个 CSTConnection 连接管理器
            self.connection = CSTConnection()
            # reuse_existing=True：底层 connect_to_any_or_new() 优先复用已运行实例
            if not self.connection.connect(new_project, reuse_existing, project_type):
                return False
            self._initialized = True
            logger.info("CST Controller initialised")
            return True
        except Exception as exc:
            logger.error("Controller connect failed: %s", exc)
            return False

    def disconnect(self):
        """Disconnect and close CST — returns the real closing result.

        透传 CSTConnection.disconnect() 的结构化结果，关闭失败如实暴露。
        """
        if self.connection:
            result = self.connection.disconnect()
            self.connection = None
            self._initialized = False
            return result
        self.connection = None
        self._initialized = False
        return {"success": False, "error": "no connection"}

    def is_connected(self) -> bool:
        return self._initialized and self.connection is not None and self.connection.check_connection()

    # ------------------------------------------------------------------
    # project open / close / save
    # ------------------------------------------------------------------

    def open(self, project_path: str) -> bool:
        """打开 .cst 项目文件。

        ⚠️ 设计要点：
        复用在 `cst_connect` 中已建立的 CST 实例，不再强制新建环境。
        会话式自动化要求「单实例持续操作」——每次 open 都新开进程会导致
        实例堆积、文件锁冲突、COM 路由不确定。create_new_env 传 False，
        与 connection.open_project() 的默认值保持一致（复用优先）。
        """
        logger.info("Opening project: %s", project_path)
        if not self.connection:
            # 尚未建立连接时，创建新的连接管理器
            self.connection = CSTConnection()
        # create_new_env=False：已有 design_env 则复用，仅无连接时才新建
        ok = self.connection.open_project(project_path, create_new_env=False)
        if ok:
            self._initialized = True
        return ok

    def close(self, save: bool = False) -> bool:
        """Close project and Design Environment."""
        logger.info("Closing project (save=%s)", save)
        if self.connection:
            result = self.connection.close_project(save)
            self.connection.close_design_environment()
            self._initialized = False
            return result
        return True

    def save(self, project_path: Optional[str] = None) -> bool:
        """Save current project, optionally to a new path.

        官方 Project 只有 save()（无 save_as()）。无参 save() 不可靠
        （报 "Failed to save project"）。正解：**永远显式传路径**——
        无路径时用 project.filename() 补全当前路径，再
        `proj.save(path, include_results=False, allow_overwrite=True)`。
        include_results=False（结果走 farfield 文件，不存省空间），
        allow_overwrite=True 让另存可覆盖同名。
        """
        if not self.is_connected():
            return False
        try:
            proj = self.connection.get_project()
            target = project_path or proj.filename()
            if not target:
                logger.error("Save failed: 当前工程无路径，请用 cst_save_project(path) 指定")
                return False
            proj.save(target, include_results=False, allow_overwrite=True)
            logger.info("Project saved (path=%s)", target)
            return True
        except Exception as exc:
            logger.error("Save failed: %s", exc)
            return False

    # ------------------------------------------------------------------
    # state query
    # ------------------------------------------------------------------

    def get_project_state(self) -> Dict[str, Any]:
        """Return structured summary of current project for Claude."""
        if not self.connection:
            return {"connected": False, "has_project": False}
        return self.connection.get_project_state()

    def get_system_status(self) -> Dict[str, Any]:
        """Full status dump."""
        c = self.connection
        return {
            "initialized": self._initialized,
            "cst_connected": self.is_connected(),
            "has_project": c.project is not None if c else False,
            "design_environment_pid": c.get_design_environment_pid() if c else -1,
            "open_projects": c.list_open_projects() if c else [],
            "api_layer": "cst.interface (official 2026)",
        }

    # ------------------------------------------------------------------
    # VBA passthrough (covers 20 % of operations not yet wrapped)
    # ------------------------------------------------------------------

    def execute_vba(self, vba_code: str) -> Dict[str, Any]:
        """Execute a raw VBA string through CST's internal interpreter.

        Returns:
            {"success": bool, "message": str}
        """
        if not self.is_connected():
            return {"success": False, "message": "Not connected to CST"}
        try:
            model = self.connection.get_model3d()
            if not model:
                return {"success": False, "message": "No 3D modeler available"}

            def _run() -> None:
                model.add_to_history("vba bridge", vba_code)

            # add_to_history 可能被 CST 模态弹窗
            # （"Results May Get Incompatible"）阻塞——用 watchdog 包裹，出现
            # 确认框自动发 Enter，不卡死。
            _, handled = run_with_popup_watchdog(_run)
            msg = "VBA executed"
            if handled:
                msg += f"（watchdog 自动确认弹窗 {handled} 次）"
            return {"success": True, "message": msg}
        except Exception as exc:
            logger.error("VBA execution failed: %s", exc)
            return {"success": False, "message": str(exc)}

    # ------------------------------------------------------------------
    # frequency
    # ------------------------------------------------------------------

    def set_frequency_range(self, fmin: float, fmax: float) -> bool:
        """Set simulation frequency range (GHz).

        官方权威 VBA 块（vba_syntax/solver.md §0）：
        `Solver.FrequencyRange "min", "max"` —— 无 .Reset，直接调用。
        通过 execute_vba 执行（会给 execute_vba 挂弹窗 watchdog）。
        """
        if not self.is_connected():
            return False
        try:
            vba = f'Solver.FrequencyRange "{fmin:g}", "{fmax:g}"'
            result = self.execute_vba(vba)
            if not result.get("success"):
                logger.error("set_frequency_range VBA failed: %s", result.get("message"))
                return False
            logger.info("Frequency range set to %g–%g GHz", fmin, fmax)
            return True
        except Exception as exc:
            logger.error("set_frequency_range failed: %s", exc)
            return False

    # ------------------------------------------------------------------
    # parameter get / set
    # ------------------------------------------------------------------

    def set_parameter(self, name: str, value: float) -> bool:
        """Set a project-level parameter value.

        参数必须用官方 Model3D 原生参数 API **直接调用**
        `m3d.MakeSureParameterExists(name, expr)`——勿走 execute_vba
        （命令不会真正执行，参数不进模型）。参数存 Parameters.json
        （不存 ModelHistory）。
        """
        if not self.is_connected():
            return False
        try:
            m3d = self.connection.get_model3d()
            if m3d is None:
                logger.error("set_parameter failed: no model3d")
                return False
            m3d.MakeSureParameterExists(name, f"{value:g}")
            logger.info("Parameter '%s' = %g", name, value)
            return True
        except Exception as exc:
            logger.error("set_parameter failed: %s", exc)
            return False

    def get_parameter(self, name: str) -> Optional[float]:
        """Read a project-level parameter value.

        官方 Model3D 有完整参数 API：
        - DoesParameterExist(name) / GetParameterName(i) / GetNumberOfParameters()
          可用；
        - GetParameterNValue / GetParameterSValue **必须按索引调用**，传名字会
          抛 "bad lexical cast"（COM 层类型转换失败）。
        读取流程 = DoesParameterExist 判断 → 遍历索引找名字 → GetParameterNValue 取值。
        不杜撰、不静默失败。
        """
        if not self.is_connected():
            return None
        m3d = self.connection.get_model3d()
        if m3d is None:
            return None
        try:
            if not m3d.DoesParameterExist(name):
                return None
            n = m3d.GetNumberOfParameters()
            for i in range(n):
                if m3d.GetParameterName(i) == name:
                    return float(m3d.GetParameterNValue(i))
            logger.error("get_parameter: 参数 '%s' 存在但遍历未命中索引", name)
            return None
        except Exception as exc:
            logger.error("get_parameter failed: %s", exc)
            return None

    # ------------------------------------------------------------------
    # solver control
    # ------------------------------------------------------------------

    def start_solver(self) -> bool:
        """Start the solver and wait for completion.

        官方 Project 无 solver()。正解：官方 Model3D.start_solver()，
        阻塞等待求解完成（CST 内部处理弹窗）。
        """
        if not self.is_connected():
            return False
        try:
            m3d = self.connection.get_model3d()
            m3d.start_solver()
            logger.info("Solver started")
            return True
        except Exception as exc:
            logger.error("start_solver failed: %s", exc)
            return False

    def is_solver_running(self) -> bool:
        if not self.is_connected():
            return False
        try:
            m3d = self.connection.get_model3d()
            return bool(m3d.is_solver_running())
        except Exception:
            return False

    def abort_solver(self) -> bool:
        if not self.is_connected():
            return False
        try:
            m3d = self.connection.get_model3d()
            m3d.abort_solver()
            logger.info("Solver aborted")
            return True
        except Exception as exc:
            logger.error("abort_solver failed: %s", exc)
            return False

    def full_history_rebuild(self) -> Dict[str, Any]:
        """Trigger a full rebuild of the modeler history (official API).

         正解：官方 Model3D.full_history_rebuild() 直接触发
        完整历史重建。替代非法的 VBA 'RebuildAll'（非 CST 合法命令，宏库零
        出现；经 add_to_history 写入历史后，重放报 "Expecting an existing
        scalar var." 且永久污染工程历史——求解时 History update 失败）。
        """
        if not self.is_connected():
            return {"success": False, "message": "Not connected to CST"}
        try:
            m3d = self.connection.get_model3d()
            if not m3d:
                return {"success": False, "message": "No 3D modeler available"}
            m3d.full_history_rebuild()
            logger.info("Full history rebuild triggered")
            return {"success": True, "message": "full history rebuilt"}
        except Exception as exc:
            logger.error("full_history_rebuild failed: %s", exc)
            return {"success": False, "message": str(exc)}

    # ------------------------------------------------------------------
    # 几何 / 材料查询（补齐读方向）
    # 原则：只调**已确认存在**的官方 API；属性方法
    # 失败只跳过该属性（不杜撰、不整条失败），主方法失败返回明确 error。
    # ------------------------------------------------------------------

    def _get_model3d_or_error(self) -> Tuple[Optional[Any], Optional[Dict[str, Any]]]:
        """Return (model3d, None) or (None, error_dict)."""
        if not self.is_connected():
            return None, {"success": False, "error": "Not connected to CST"}
        m3d = self.connection.get_model3d()
        if not m3d:
            return None, {"success": False, "error": "No 3D modeler available"}
        return m3d, None

    def get_model_tree(self) -> Dict[str, Any]:
        """List model tree items (components / solids) via official get_tree_items."""
        m3d, err = self._get_model3d_or_error()
        if err:
            return err
        try:
            items = list(m3d.get_tree_items())
            return {"success": True, "count": len(items), "items": items}
        except Exception as exc:
            return {"success": False, "error": f"get_tree_items failed: {type(exc).__name__}: {exc}"}

    def query_geometry(self) -> Dict[str, Any]:
        """Query all solids: name / material / volume / bounding box / sim flag."""
        m3d, err = self._get_model3d_or_error()
        if err:
            return err
        try:
            solid = m3d.Solid
            n = int(solid.GetNumberOfShapes())
        except Exception as exc:
            return {"success": False, "error": f"Solid API failed: {type(exc).__name__}: {exc}"}
        shapes = []
        for i in range(n):
            entry: Dict[str, Any] = {"index": i}
            try:
                entry["name"] = solid.GetNameOfShapeFromIndex(i)
            except Exception as exc:
                entry["name"] = f"<err:{exc}>"
                shapes.append(entry)
                continue
            name = entry["name"]
            for attr, fn in (
                ("material", lambda: solid.GetMaterialNameForShape(name)),
                ("simulation", lambda: bool(solid.IsConsideredForSimulation(name))),
                ("bounding_box", lambda: solid.GetLooseBoundingBoxOfShape(name)),
                ("volume", lambda: solid.GetVolume(name)),
            ):
                try:
                    entry[attr] = fn()
                except Exception:
                    pass  # 属性方法不存在时跳过该属性，不杜撰
            shapes.append(entry)
        return {"success": True, "shape_count": n, "shapes": shapes}

    def get_materials(self) -> Dict[str, Any]:
        """Query all materials: name / type / epsilon / sigma."""
        m3d, err = self._get_model3d_or_error()
        if err:
            return err
        try:
            mat = m3d.Material
            n = int(mat.GetNumberOfMaterials())
        except Exception as exc:
            return {"success": False, "error": f"Material API failed: {type(exc).__name__}: {exc}"}
        materials = []
        for i in range(n):
            entry: Dict[str, Any] = {"index": i}
            try:
                entry["name"] = mat.GetNameOfMaterialFromIndex(i)
            except Exception as exc:
                entry["name"] = f"<err:{exc}>"
                materials.append(entry)
                continue
            name = entry["name"]
            for attr, fn in (
                ("type", lambda: mat.GetTypeOfMaterial(name)),
                ("epsilon", lambda: mat.GetEpsilon(name)),
                ("sigma", lambda: mat.GetSigma(name)),
            ):
                try:
                    entry[attr] = fn()
                except Exception:
                    pass  # 属性方法不存在时跳过该属性，不杜撰
            materials.append(entry)
        return {"success": True, "material_count": n, "materials": materials}

    # ------------------------------------------------------------------
    # SBR / 远场（补齐写方向高频能力）
    # farfield 完成判据见 BP-027（数据行数 = 1 + 频点数 × 观测角数）。
    # ------------------------------------------------------------------

    def import_step(self, step_file: str, step_id: int = 1) -> Dict[str, Any]:
        """Import a STEP file as a new shape (authoritative STEP VBA block).

        step_id 对应权威块（vba_import.txt）的 .Id——同一工程多次导入 STEP 时
        用递增 id 区分各段（zone1~5 分别用 1..5）。
        """
        if not os.path.exists(step_file):
            return {"success": False, "error": f"STEP 文件不存在: {step_file}"}
        m3d, err = self._get_model3d_or_error()
        if err:
            return err
        vba = (
            'With STEP\n'
            '  .Reset\n'
            f'  .FileName "{step_file}"\n'
            f'  .Id "{step_id}"\n'
            '  .Version "11.0"\n'
            '  .ScaleToUnit "True"\n'
            '  .ImportToActiveCoordinateSystem "False"\n'
            '  .Curves "False"\n'
            '  .ImportAttributes "False"\n'
            '  .Read\n'
            'End With'
        )
        return self.execute_vba(vba)

    def configure_sbr(self, fmin: float, fmax: float) -> Dict[str, Any]:
        """Configure SBR solver: HF Asymptotic / SBR / monostatic / full-angle sweep.

        权威块：Solver.FrequencyRange +
        ChangeSolverType + AsymptoticSolver 频点/观察角重配。频点按 1GHz 步长
        扫 fmin..fmax，观察角 THETA 0..180° 每 1°（181 角）。

        新建工程全局最大频率仍是默认值，AddFrequencySweep 上界会超界报
        &H8000ffff。故先设 Solver.FrequencyRange 再 ChangeSolverType，使一个
        调用即配好完整扫频，不依赖调用方先设全局频率。
        """
        m3d, err = self._get_model3d_or_error()
        if err:
            return err
        vba = (
            f'Solver.FrequencyRange "{fmin:g}", "{fmax:g}"\n'
            'ChangeSolverType "HF Asymptotic"\n'
            'With AsymptoticSolver\n'
            '  .SetSolverType "SBR"\n'
            '  .SetSolverMode "MONOSTATIC_SCATTERING"\n'
            '  .SetAccuracyLevel "MEDIUM"\n'
            '  .SetSolverMaximumNumberOfReflections "5"\n'
            '  .AddHorizontalPolarization "1"\n'
            '  .AddVerticalPolarization "1"\n'
            '  .ResetFrequencyList\n'
            f'  .AddFrequencySweep "{fmin:g}", "{fmax:g}", "1"\n'
            '  .ResetObservationAngleList\n'
            '  .AddObservationAngleSweep "THETA", "0", "180", "1", "0", "0", "0"\n'
            'End With'
        )
        return self.execute_vba(vba)

    def run_sbr(self) -> Dict[str, Any]:
        """Start the SBR solver (async) with popup watchdog.

        start_solver() 异步启动，返回即已提交；完成性由
        调用方轮询 is_solver_running 或校验 farfield 产物（BP-026/027）。
        """
        m3d, err = self._get_model3d_or_error()
        if err:
            return err

        def _start() -> None:
            m3d.start_solver()

        _, handled = run_with_popup_watchdog(_start)
        return {"success": True, "message": "SBR solver started (async)",
                "popups_auto_dismissed": handled}

    def farfield_read(self, ff_dir: str) -> Dict[str, Any]:
        """Parse farfield_HP(1).txt / farfield_VP(1).txt into per-frequency RCS.

        SBR 产物（BP-027）：每文件行数 = 1 表头 + 频点数×观测角数。主极化
        HP→Ephi（列 5,6），VP→Etheta（列 7,8）；RCS = 10log10(4π|E|²) dB。
        返回 {"success", "frequencies_ghz", "angles_per_freq", "polarizations":{HP,VP}}，
        每个极化下 {"<fGHz>": [[theta, rcs_db], ...]}。
        """
        hp_path = os.path.join(ff_dir, "farfield_HP(1).txt")
        vp_path = os.path.join(ff_dir, "farfield_VP(1).txt")
        missing = [p for p in (hp_path, vp_path) if not os.path.exists(p)]
        if missing:
            return {"success": False,
                    "error": f"farfield 文件缺失（需 HP+VP 双极化）: {[os.path.basename(p) for p in missing]}"}

        def _load(path: str):
            is_hp = "HP" in os.path.basename(path)
            rows = []
            with open(path, encoding="ascii", errors="replace") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#") or line.startswith("f/"):
                        continue
                    parts = line.split()
                    if len(parts) < 9:
                        continue
                    try:
                        fghz = float(parts[0])
                        theta = float(parts[4])
                        re_ephi, im_ephi = float(parts[5]), float(parts[6])
                        re_etheta, im_etheta = float(parts[7]), float(parts[8])
                    except ValueError:
                        continue
                    if is_hp:
                        re, im = re_ephi, im_ephi
                    else:
                        re, im = re_etheta, im_etheta
                    mag2 = re * re + im * im
                    rcs = 10 * math.log10(4 * math.pi * mag2) if mag2 > 0 else -300.0
                    rows.append((fghz, theta, rcs))
            return rows

        def _group(rows):
            g = OrderedDict()
            for fghz, theta, rcs in rows:
                g.setdefault(fghz, []).append((theta, rcs))
            return g

        hp_g = _group(_load(hp_path))
        vp_g = _group(_load(vp_path))
        if not hp_g and not vp_g:
            return {"success": False, "error": "farfield 文件为空或无有效数据行"}
        n_angles = len(next(iter(hp_g.values()))) if hp_g else 0
        return {
            "success": True,
            "frequencies_ghz": list(hp_g.keys()) or list(vp_g.keys()),
            "angles_per_freq": n_angles,
            "polarizations": {
                "HP": {f"{f:g}": [[t, r] for t, r in rows] for f, rows in hp_g.items()},
                "VP": {f"{f:g}": [[t, r] for t, r in rows] for f, rows in vp_g.items()},
            },
        }

    # ------------------------------------------------------------------
    # 参数扫描（官方 ParameterSweep）
    # 官方 cst.interface 的 Model3D.ParameterSweep 是 RemoteObject（COM 直传），
    # 有完整方法（AddSequence/AddParameter_Samples/SetSimulationType/Start…）。
    # 三条铁律：
    #   1) 必须官方直调，勿走 execute_vba/add_to_history——VBA 对象在建模
    #      历史上下文读不到仿真任务，Start 报 "Simulation type is undefined"；
    #   2) 必须先 SetSimulationType("Parameter Sweep1") 指定扫描任务——不调报
    #      Simulation type undefined，空参数报 Unknown simulation type；
    #   3) Start 前 DeleteAllSequences 清理旧 sequence，否则重跑报
    #      "The specified sequence does already exist"。
    # `.AddParameter_Samples(seq, param, from, to, steps, log)` 6 参数。
    # 职责 = 配置+启动+等待（Start 阻塞）；结果读取依赖求解器类型，不在本方法范围。
    # ------------------------------------------------------------------

    def parameter_sweep(self, param_name: str, from_value: float,
                        to_value: float, steps: int,
                        logarithmic: bool = False) -> Dict[str, Any]:
        """Configure and run a native CST ParameterSweep (官方 API 直调).

        VBA 版走 execute_vba 的 add_to_history 建模历史上下文，
        ParameterSweep.Start 报 "Simulation type is undefined"
        （&H8000ffff）——VBA 对象在历史上下文读不到仿真任务。正解 =
        **官方 Model3D.ParameterSweep RemoteObject 直调**（不走
        add_to_history），且必须：
          1) DeleteAllSequences 清理旧 sequence（避免 "does already exist"）；
          2) SetSimulationType("Parameter Sweep1") 指定扫描任务
             （V2 空参数报 "Unknown simulation type"，V1 不调报
             "Simulation type is undefined"；带任务名才成功）；
          3) AddSequence → AddParameter_Samples → Start。
        Start 是阻塞的（跑完整轮扫描后才返回）。职责 = 配置+启动+等待；
        结果读取依赖求解器类型，不在本方法范围。
        """
        if not self.is_connected():
            return {"success": False, "error": "Not connected to CST"}
        m3d = self.connection.get_model3d()
        if not m3d:
            return {"success": False, "error": "No 3D modeler available"}
        try:
            # 确保参数存在（官方 API，复用 set_parameter 的正解）
            m3d.MakeSureParameterExists(param_name, f"{from_value:g}")
            ps = m3d.ParameterSweep
            ps.DeleteAllSequences()
            ps.SetSimulationType("Parameter Sweep1")
            ps.AddSequence("Sweep")
            ps.AddParameter_Samples("Sweep", param_name, from_value,
                                    to_value, steps, logarithmic)
            ps.Start()  # 阻塞直到全部样本求解完成
            logger.info("Parameter sweep on '%s' %g→%g (%d steps) done",
                        param_name, from_value, to_value, steps)
            return {"success": True,
                    "message": f"Parameter sweep on '{param_name}' completed"}
        except Exception as exc:
            logger.error("parameter_sweep failed: %s", exc)
            return {"success": False, "error": str(exc)}
