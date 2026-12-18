#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""
CST-sim-agent MCP Server — stdio transport for MCP-capable AI clients (e.g. Claude Code).

【文件思路】
- 本文件是 MCP 协议入口：用 FastMCP 把 CST 能力暴露成 53 个 MCP 工具，供
  任意 MCP 客户端（Claude Code、Cursor、Qoder 等）调用。每个工具都是对
  controller.py（CSTController）的薄封装。
- 调用链：MCP tool → ctl（全局单例 CSTController）→ CSTConnection → 官方
  cst.interface（2026）→ CST COM。
- 单实例约定：ctl 是模块级全局单例，整个 server 生命周期只持有一个 CST 连接，
  所有工具操作都复用该连接 —— 与「会话式自动化 = 单实例持续操作」一致。
- 弹窗处理：cst_detect_popups / cst_dismiss_popup 用 Windows API 检测/关闭
  CST 模态弹窗。
- 建模能力补齐：新增建模原语
  （球/锥/布尔/删除/变换）、材料创建、非阻塞求解器
  控制、参数扫描、get_parameter、close_project。要点：ParameterSweep 必须官方
  RemoteObject 直调 + SetSimulationType（VBA 版报
  Simulation type undefined）；get_materials 的 epsilon 是三元组（各向异性）。
- 8 类型工程通用版：cst_create_project 支持
  mws/pcbs/ems/ps/cs/ds/mps/fd3d 全类型新建 + cst_list_project_types 查询。
  分工：agent 按任务性质判断 project_type 传参，工具只执行不猜。

Usage (registered automatically by plugin.json):
    py -3 src/server.py

Tools exposed (53):
  Connection  : cst_connect, cst_disconnect, cst_open_project, cst_save_project,
                cst_create_project, cst_list_project_types, cst_get_project_state,
                cst_close_project
  Popup       : cst_detect_popups, cst_dismiss_popup, cst_check_quiet_mode
  Geometry    : cst_create_brick, cst_create_cylinder, cst_create_sphere,
                cst_create_cone, cst_boolean_add, cst_boolean_subtract,
                cst_boolean_intersect, cst_delete_object, cst_set_material,
                cst_import_step
  Query       : cst_query_geometry, cst_get_model_tree, cst_get_materials
  Transform   : cst_transform_translate, cst_transform_rotate, cst_transform_scale
  Materials   : cst_create_material, cst_create_sit_material
  Ports       : cst_create_discrete_port, cst_create_waveguide_port
  Simulation  : cst_set_frequency_range, cst_run_simulation, cst_start_solver,
                cst_stop_solver, cst_is_solver_running, cst_check_status,
                cst_get_messages
  SBR / RCS   : cst_configure_sbr, cst_run_sbr, cst_farfield_read
  Parameters  : cst_set_parameter, cst_get_parameter, cst_parameter_sweep,
                cst_parameter_sweep_status,
                cst_full_history_rebuild
  VBA bridge  : cst_execute_vba
  Version     : cst_save_checkpoint, cst_list_checkpoints, cst_rollback,
                cst_version_tree, cst_compare_checkpoints, cst_recent_history
"""

import csv
import logging
import re
import sys
from pathlib import Path
from typing import Dict, Any, Optional, List, Tuple

# -- path setup (run from project root or src/) ---------------------------------
_project_root = Path(__file__).parent.parent
sys.path.insert(0, str(_project_root))
# 官方库路径由 connection.py 注入 sys.path，
# 这里不再注入第三方封装库路径。

try:  # 以脚本方式运行（src/ 在 sys.path[0]）
    from popup_utils import detect_popups, dismiss_popup
except ImportError:  # 以包方式导入（如 `from src import server`）
    from src.popup_utils import detect_popups, dismiss_popup

# -- FastMCP --------------------------------------------------------------------
try:
    from fastmcp import FastMCP
except ImportError:
    print("FastMCP not available.  Install: pip install fastmcp", file=sys.stderr)
    sys.exit(1)

# -- controller ----------------------------------------------------------------
from src.controller import CSTController, HAS_MZCST

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    stream=sys.stderr,  # stdio transport uses stdout for JSON-RPC
)
logger = logging.getLogger("cst-server")

# -- globals -------------------------------------------------------------------
mcp = FastMCP("CST-sim-agent")
# 全局单例：整个 server 生命周期只持有一个 CSTController（内含一个 CST 连接）。
# 所有工具操作都经它透传，确保「单实例持续操作」，不因并发调用而堆叠实例。
ctl = CSTController()


def _vba_str(value: Any) -> str:
    """Escape a value for interpolation inside a VBA string literal.

    VBA escapes a double quote by doubling it; CR/LF are replaced with a space
    because a line break would end the VBA statement and inject new code.
    """
    text = str(value).replace("\r", " ").replace("\n", " ")
    return text.replace('"', '""')

# =============================================================================
#  CONNECTION TOOLS
# =============================================================================

@mcp.tool
def cst_connect() -> Dict[str, Any]:
    """Connect to CST Studio Suite (auto-launch if not running).

    Enables quiet mode so modal dialogs are suppressed.
    Detects existing active project for reuse.
    """
    try:
        ok = ctl.connect()
        state = ctl.get_project_state() if ok else {}
        return {"success": ok, "state": state}
    except Exception as exc:
        return {"success": False, "error": str(exc)}


@mcp.tool
def cst_disconnect() -> Dict[str, Any]:
    """Disconnect from CST and **close** the application.

    ctl.disconnect() 会：工程分流处置（价值工程保存 / Untitled 测试工程
    丢弃）→ design_env.close() → 验证 DE 主进程退出，结果如实透传。
    """
    try:
        return ctl.disconnect()
    except Exception as exc:
        return {"success": False, "error": str(exc)}


@mcp.tool
def cst_open_project(project_path: str) -> Dict[str, Any]:
    """Open a .cst project file. Auto-connects if needed."""
    try:
        if not ctl.is_connected():
            ctl.connect()
        ok = ctl.open(project_path)
        return {"success": ok, "project_path": project_path}
    except Exception as exc:
        return {"success": False, "error": str(exc)}


@mcp.tool
def cst_save_project(project_path: str = "") -> Dict[str, Any]:
    """Save current project (optionally to a new path).

    fd3d 提示：FD3D 工程官方 Python API 无
    保存能力（官方接口只做 tuning automation），工程文件 .fil 的持久化是
    交互式 UI 工作流——检测到 fd3d 返回引导提示让用户手动操作，不做伪造兜底。
    """
    try:
        # fd3d：官方 Python 接口无保存能力，返回明确引导（用户拍板：提示即可）
        pt = ctl.connection.get_project_type() if ctl.connection else None
        if pt == "fd3d":
            return {
                "success": False,
                "project_type": "fd3d",
                "error": "官方 Python API 不支持 FD3D 工程保存",
                "hint": "请在 FD3D UI 手动操作：File → Save（或 Save As）。"
                        "FD3D 的 Python 接口只用于 tuning automation（开工程/喂 S 参数/"
                        "提取结果），工程文件 .fil 的持久化是交互式 UI 工作流，脚本层不提供。"
                        "如要导出提取结果（耦合矩阵/模型参数），提取结果可从 Python 读回落盘。",
            }
        ok = ctl.save(project_path if project_path else None)
        return {"success": ok}
    except Exception as exc:
        return {"success": False, "error": str(exc)}


# 支持的工程类型 → 中文用途说明
# 对应官方 DesignEnvironment.new_<type>()，判断类型是调用方（agent/用户）的职责：
# 按性质决定 project_type 传参，工具只执行不猜。
_PROJECT_TYPES = {
    "mws": "微波工作室 Microwave Studio（3D 电磁/天线/RCS 通用）",
    "pcbs": "印制电路板工作室 PCB Studio（电路板设计）",
    "ems": "电磁工作室 EM Studio（低频静磁/感应）",
    "ps": "粒子工作室 Particle Studio（带电粒子/加速器）",
    "cs": "线缆工作室 Cable Studio（线束/线缆）",
    "ds": "设计工作室 Design Studio（系统级电路/网络）",
    "mps": "多物理场工作室 Multiphysics Studio（热/结构/电磁耦合）",
    "fd3d": "滤波器件工作室 Filter Designer 3D（滤波器设计）",
}


@mcp.tool
def cst_create_project(project_type: str = "mws") -> Dict[str, Any]:
    """Create a new blank CST project of a given module type (reuses the CST
    process — no restart).

    设计要点：不再 disconnect 重启 CST，
    而是复用当前进程 + new_<type>() 新建空白工程。旧工程保持打开不动（不会被
    新建动作关闭），新建失败也不再取决于脆弱的 disconnect。进程层永远复用、
    工程层显式新建（两层分离，BP-028）。

    8 类型通用版：project_type 决定新建哪种 CST 工程。
    判断工程类型是调用方（agent/用户）的职责——按任务性质传参，工具只执行
    不猜。查合法类型用 cst_list_project_types()。

    Args:
        project_type: CST 模块类型（mws/pcbs/ems/ps/cs/ds/mps/fd3d），
            默认 "mws"（3D 电磁通用）。非法值返回 error + valid_types。
    """
    pt = project_type.lower()
    if pt not in _PROJECT_TYPES:
        return {
            "success": False,
            "error": f"unknown project_type '{project_type}'",
            "valid_types": sorted(_PROJECT_TYPES),
        }
    try:
        ok = ctl.connect(new_project=True, project_type=pt)
        if not ok:
            return {"success": False, "project_type": pt,
                    "error": "connect(new_project=True) returned False"}
        return {"success": True, "project_type": pt, "project": pt.upper()}
    except Exception as exc:
        return {"success": False, "project_type": pt, "error": str(exc)}


@mcp.tool
def cst_list_project_types() -> Dict[str, Any]:
    """List all CST project types cst_create_project can create.

    Returns the 8 module types (mws/pcbs/ems/ps/cs/ds/mps/fd3d) with a
    one-line Chinese description of each — use this to decide which
    project_type to pass when creating a project.
    """
    return {"success": True, "project_types": dict(_PROJECT_TYPES)}


@mcp.tool
def cst_get_project_state() -> Dict[str, Any]:
    """Return structured state of the current CST project.

    Includes: project name, path, material count, solver type.
    Use this to understand what's already in the project before making changes.
    """
    return ctl.get_project_state()


# =============================================================================
#  GEOMETRY TOOLS (VBA bridge for now — native wrappers coming in future iters)
# =============================================================================

@mcp.tool
def cst_create_brick(
    name: str,
    x_min: float, x_max: float,
    y_min: float, y_max: float,
    z_min: float, z_max: float,
    material: str = "PEC",
    component: str = "component1",
) -> Dict[str, Any]:
    """Create a brick (rectangular solid) in CST.

    Args:
        name: Name for the brick.
        x_min, x_max, y_min, y_max, z_min, z_max: Dimensions in current units.
        material: Material name (e.g. 'PEC', 'FR-4 (lossy)', 'Copper (annealed)').
        component: CST component to place the brick in.
    """
    vba = (
        f'With Brick\n'
        f'  .Reset\n'
        f'  .Name "{_vba_str(name)}"\n'
        f'  .Component "{_vba_str(component)}"\n'
        f'  .Material "{_vba_str(material)}"\n'
        f'  .Xrange "{x_min}", "{x_max}"\n'
        f'  .Yrange "{y_min}", "{y_max}"\n'
        f'  .Zrange "{z_min}", "{z_max}"\n'
        f'  .Create\n'
        f'End With'
    )
    return ctl.execute_vba(vba)


@mcp.tool
def cst_create_cylinder(
    name: str,
    axis: str,          # "X", "Y", or "Z"
    outer_radius: float,
    inner_radius: float,  # 0 = solid
    z_min: float,
    z_max: float,
    x_center: float = 0.0,
    y_center: float = 0.0,
    material: str = "PEC",
    component: str = "component1",
) -> Dict[str, Any]:
    """Create a cylinder in CST.

    Args:
        name: Name for the cylinder.
        axis: Axis direction — "X", "Y", or "Z".
        outer_radius: Outer radius in current units.
        inner_radius: Inner radius (0 = solid cylinder).
        z_min, z_max: Height range along the chosen axis.
        x_center, y_center: Center position in the perpendicular plane.
        material: Material name.
        component: CST component.
    """
    vba = (
        f'With Cylinder\n'
        f'  .Reset\n'
        f'  .Name "{_vba_str(name)}"\n'
        f'  .Component "{_vba_str(component)}"\n'
        f'  .Material "{_vba_str(material)}"\n'
        f'  .Axis "{_vba_str(axis.lower())}"\n'
        f'  .OuterRadius "{outer_radius}"\n'
        f'  .InnerRadius "{inner_radius}"\n'
        f'  .Xcenter "{x_center}"\n'
        f'  .Ycenter "{y_center}"\n'
        f'  .Zrange "{z_min}", "{z_max}"\n'
        f'  .Create\n'
        f'End With'
    )
    return ctl.execute_vba(vba)


@mcp.tool
def cst_set_material(name: str, material: str) -> Dict[str, Any]:
    """Change the material of an existing shape.

    Args:
        name: Full solid path, e.g. "component1:substrate".
        material: Material name to assign.

    VBA 严格对照官方 Solid 对象文档（CST 2026, solid_object.htm）：
    改材质用 Solid.ChangeMaterial "component:shape", "mat"（官方 Example +
    Macros 库标准写法）。原实现用 With Material ... .ChangeLocalMaterial
    —— 该对象与方法官方均无，全库（Online Help + Macros）零命中，执行必
    报 (10091)，已改。
    """
    vba = f'Solid.ChangeMaterial "{_vba_str(name)}", "{_vba_str(material)}"\n'
    return ctl.execute_vba(vba)


# =============================================================================
#  GEOMETRY / MATERIAL QUERY TOOLS  
# =============================================================================

@mcp.tool
def cst_get_model_tree() -> Dict[str, Any]:
    """List the CST model tree structure (components / solids).

    Returns items from the official Model3D.get_tree_items() — useful to
    confirm what a STEP import produced (component:shape names).
    """
    return ctl.get_model_tree()


@mcp.tool
def cst_query_geometry() -> Dict[str, Any]:
    """Query all solids in the current project.

    For each shape returns: name / material / volume / bounding box /
    simulation flag. Missing attributes are omitted (not fabricated).

    Returns:
        {"success": true, "shape_count": N, "shapes": [...]}
    """
    return ctl.query_geometry()


@mcp.tool
def cst_get_materials() -> Dict[str, Any]:
    """Query all materials in the current project.

    For each material returns: name / type / epsilon / sigma.
    Missing attributes are omitted (not fabricated).

    Returns:
        {"success": true, "material_count": N, "materials": [...]}
    """
    return ctl.get_materials()


# =============================================================================
#  MATERIAL MANAGEMENT    
#  通用建模能力补齐：创建材料（当前只能 execute_vba 裸写）。
#  VBA 命令取自官方 Material 对象语法（命令本身正确）：
#  With Material / .Reset / .Name / .Folder / .Type / .Epsilon / .Mu /
#  .Sigma / .TanD / .TanDModel / .Create。
#  执行统一走 ctl.execute_vba。
# =============================================================================


@mcp.tool
def cst_create_material(
    name: str,
    material_type: str = "Normal",       # "Normal" | "Lossy metal" | "PEC"
    epsilon: str = "1.0",
    mu: str = "1.0",
    sigma: str = "0.0",
    tan_d: str = "0.0",
    tan_d_model: str = "ConstTanD",      # "ConstTanD" | "ConstSigma"
    folder: str = "",
) -> Dict[str, Any]:
    """【已实现】Create a material in CST (official VBA Material).

    All attributes are written uniformly. For PEC use material_type="PEC"
    (other defaults are ignored by CST).

    Presets examples:
      Copper  : material_type="Lossy metal", sigma="5.8e7"
      FR-4    : material_type="Normal", epsilon="4.3", tan_d="0.025"
      Air     : material_type="Normal", epsilon="1.0"

    Args:
        name: Material name.
        material_type: "Normal" | "Lossy metal" | "PEC".
        epsilon: Relative permittivity.
        mu: Relative permeability.
        sigma: Conductivity (S/m).
        tan_d: Loss tangent.
        tan_d_model: "ConstTanD" | "ConstSigma".
        folder: Material folder (default root).
    """
    vba = (
        f'With Material\n'
        f'  .Reset\n'
        f'  .Name "{_vba_str(name)}"\n'
        f'  .Folder "{_vba_str(folder)}"\n'
        f'  .Type "{_vba_str(material_type)}"\n'
        f'  .Epsilon "{_vba_str(epsilon)}"\n'
        f'  .Mu "{_vba_str(mu)}"\n'
        f'  .Sigma "{_vba_str(sigma)}"\n'
        f'  .TanD "{_vba_str(tan_d)}"\n'
        f'  .TanDModel "{_vba_str(tan_d_model)}"\n'
        f'  .Create\n'
        f'End With'
    )
    return ctl.execute_vba(vba)


@mcp.tool
def cst_create_sit_material(
    name: str,
    csv_dir: str,
    prefix: str = "",
    folder: str = "",
) -> Dict[str, Any]:
    """【通用】Create a SURFACE_IMPEDANCE_TABLE coating material.

    Scans csv_dir for per-frequency impedance tables named
    "<prefix><freq>GHz.csv" (e.g. ztable_Coated_Z1_1.0GHz.csv), parses the
    frequency from the filename, and inlines every row as an
    .AddTabulatedSurfaceImpedance command — CST's add_to_history only accepts
    command sequences (no file I/O), so all table data must be inlined.
    Reading happens server-side, so large tables never cross the tool boundary.

    Each CSV has a header row followed by value rows (column names may differ,
    only the value order matters):
        theta_deg,ZRe_TE,ZIm_TE,ZRe_TM,ZIm_TM

    Args:
        name: Material name.
        csv_dir: Directory holding the per-frequency impedance CSV files.
        prefix: Filename prefix before the frequency, e.g. "ztable_Coated_Z1_".
        folder: Material folder (default root).
    """
    base = Path(csv_dir)
    if not base.is_dir():
        return {"success": False, "error": f"csv_dir 不存在或不是目录: {csv_dir}"}
    files = sorted(base.glob(f"{prefix}*GHz.csv"))
    if not files:
        return {
            "success": False,
            "error": f"csv_dir 下未匹配到 {prefix}*GHz.csv",
            "csv_dir": csv_dir,
            "sample": [p.name for p in sorted(base.glob(f"{prefix}*.csv"))][:10],
        }
    freq_re = re.compile(r"(\d+(?:\.\d+)?)GHz")
    freq_pairs: List[Tuple[float, Path]] = []
    for p in files:
        m = freq_re.search(p.name)
        if m:
            freq_pairs.append((float(m.group(1)), p))
    if not freq_pairs:
        return {
            "success": False,
            "error": "文件名中未解析到频率（需包含 <数字>GHz）",
            "files": [p.name for p in files],
        }
    freq_pairs.sort(key=lambda t: t[0])

    vba = [
        "With Material",
        "    .Reset",
        f'    .Name "{_vba_str(name)}"',
        f'    .Folder "{_vba_str(folder)}"',
        '    .Type "PEC"',
        '    .SetCoatingTypeDefinition "SURFACE_IMPEDANCE_TABLE"',
    ]
    nrows = 0
    for freq, p in freq_pairs:
        with open(p, encoding="utf-8") as fh:
            rd = csv.reader(fh)
            next(rd, None)  # 表头行
            for row in rd:
                if not row or len(row) < 5:
                    continue
                theta, zrte, zite, zrtm, zitm = (_vba_str(v) for v in row[:5])
                vba.append(
                    f'    .AddTabulatedSurfaceImpedance "{freq:g}e9", "{theta}", '
                    f'"{zrte}", "{zite}", "{zrtm}", "{zitm}"'
                )
                nrows += 1
    if nrows == 0:
        return {
            "success": False,
            "error": "所有 CSV 均无有效数据行（至少需 1 行），未创建材料",
            "freq_files": len(freq_pairs),
        }
    vba.append("    .Create")
    vba.append("End With")
    code = "\n".join(vba)

    result = ctl.execute_vba(code)
    out = {
        "success": bool(result.get("success")),
        "material": name,
        "freq_files": len(freq_pairs),
        "rows": nrows,
        "vba_chars": len(code),
        "vba_lines": len(vba),
        "message": result.get("message", ""),
    }
    if not out["success"]:
        out["error"] = result.get("message", "unknown")
    if out["success"]:
        _log_op("cst_create_sit_material",
                {"name": name, "freq_files": len(freq_pairs), "rows": nrows}, result)
    return out


# =============================================================================
#  MODELING PRIMITIVES    
#  通用建模能力补齐：球/锥基元、布尔运算、删除、变换。
#  本组**直接写官方 VBA**（CST 2026 官方帮助
#  VBA_3D/common_vbasphere_object / common_vbacone_object /
#  common_vbasolido_solid_object / special_vbatransformo_transform_object）。
#  执行统一走 ctl.execute_vba（add_to_history + popup watchdog）。
# =============================================================================


@mcp.tool
def cst_create_sphere(
    name: str,
    axis: str = "z",          # "x", "y", or "z"
    center_x: float = 0.0,
    center_y: float = 0.0,
    center_z: float = 0.0,
    radius: float = 1.0,
    material: str = "PEC",
    component: str = "component1",
    segments: int = 0,        # 0 = auto
) -> Dict[str, Any]:
    """【已实现】Create a sphere in CST (official VBA Sphere).

    Args:
        name: Name for the sphere.
        axis: Sphere axis — "x", "y", or "z".
        center_x/y/z: Sphere center coordinates.
        radius: Sphere radius.
        material: Material name.
        component: CST component.
        segments: Number of segments (0 = auto).
    """
    vba = (
        f'With Sphere\n'
        f'  .Reset\n'
        f'  .Name "{_vba_str(name)}"\n'
        f'  .Component "{_vba_str(component)}"\n'
        f'  .Material "{_vba_str(material)}"\n'
        f'  .Axis "{_vba_str(axis.lower())}"\n'
        f'  .CenterRadius ({radius})\n'
        f'  .BottomRadius (0)\n'
        f'  .TopRadius (0)\n'
        f'  .Center ({center_x}, {center_y}, {center_z})\n'
        f'  .Segments ({segments})\n'
        f'  .Create\n'
        f'End With'
    )
    return ctl.execute_vba(vba)


@mcp.tool
def cst_create_cone(
    name: str,
    axis: str = "z",          # "x", "y", or "z"
    center_x: float = 0.0,
    center_y: float = 0.0,
    center_z: float = 0.0,
    bottom_radius: float = 1.0,
    top_radius: float = 0.5,
    range_1: float = 0.0,     # range start along axis
    range_2: float = 1.0,     # range end along axis
    material: str = "PEC",
    component: str = "component1",
    segments: int = 0,        # 0 = auto
) -> Dict[str, Any]:
    """【已实现】Create a cone in CST (official VBA Cone).

    Axis 分支规则同 Cylinder（shapes.py:321-346）：
      X 轴 → .Xrange + .Ycenter + .Zcenter
      Y 轴 → .Yrange + .Xcenter + .Zcenter
      Z 轴 → .Zrange + .Xcenter + .Ycenter

    Args:
        name: Name for the cone.
        axis: Cone axis — "x", "y", or "z".
        center_x/y/z: Center of the perpendicular plane.
        bottom_radius, top_radius: Radii at the two ends.
        range_1, range_2: Extent along the chosen axis.
        material: Material name.
        component: CST component.
        segments: Number of segments (0 = auto).
    """
    ax = axis.lower()
    if ax == "x":
        range_line = f'  .Xrange ({range_1}, {range_2})\n  .Ycenter ({center_y})\n  .Zcenter ({center_z})\n'
    elif ax == "y":
        range_line = f'  .Yrange ({range_1}, {range_2})\n  .Xcenter ({center_x})\n  .Zcenter ({center_z})\n'
    else:
        range_line = f'  .Zrange ({range_1}, {range_2})\n  .Xcenter ({center_x})\n  .Ycenter ({center_y})\n'
    vba = (
        f'With Cone\n'
        f'  .Reset\n'
        f'  .Name "{_vba_str(name)}"\n'
        f'  .Component "{_vba_str(component)}"\n'
        f'  .Material "{_vba_str(material)}"\n'
        f'  .Axis "{_vba_str(ax)}"\n'
        f'  .BottomRadius ({bottom_radius})\n'
        f'  .TopRadius ({top_radius})\n'
        f'{range_line}'
        f'  .Segments ({segments})\n'
        f'  .Create\n'
        f'End With'
    )
    return ctl.execute_vba(vba)


@mcp.tool
def cst_boolean_add(
    solid1: str, solid2: str,
    component1: str = "component1",
    component2: str = "component1",
) -> Dict[str, Any]:
    """【已实现】Boolean ADD two solids.

    Args:
        solid1, solid2: Solid names (within their components).
        component1, component2: Components of solid1 / solid2 (default "component1").
    """
    vba = f'Solid.Add "{_vba_str(component1)}:{_vba_str(solid1)}", "{_vba_str(component2)}:{_vba_str(solid2)}"'
    return ctl.execute_vba(vba)


@mcp.tool
def cst_boolean_subtract(
    solid1: str, solid2: str,
    component1: str = "component1",
    component2: str = "component1",
) -> Dict[str, Any]:
    """【已实现】Boolean SUBTRACT solid2 from solid1.

    Args:
        solid1, solid2: Solid names (solid2 is removed from solid1).
        component1, component2: Components of solid1 / solid2.
    """
    vba = f'Solid.Subtract "{_vba_str(component1)}:{_vba_str(solid1)}", "{_vba_str(component2)}:{_vba_str(solid2)}"'
    return ctl.execute_vba(vba)


@mcp.tool
def cst_boolean_intersect(
    solid1: str, solid2: str,
    component1: str = "component1",
    component2: str = "component1",
) -> Dict[str, Any]:
    """【已实现】Boolean INTERSECT two solids.

    Args:
        solid1, solid2: Solid names.
        component1, component2: Components of solid1 / solid2.
    """
    vba = f'Solid.Intersect "{_vba_str(component1)}:{_vba_str(solid1)}", "{_vba_str(component2)}:{_vba_str(solid2)}"'
    return ctl.execute_vba(vba)


@mcp.tool
def cst_delete_object(
    name: str,
    component: str = "component1",
) -> Dict[str, Any]:
    """【已实现】Delete a solid from the model.

    Args:
        name: Solid name to delete.
        component: Component of the solid (default "component1").
    """
    vba = f'Solid.Delete "{_vba_str(component)}:{_vba_str(name)}"'
    return ctl.execute_vba(vba)


@mcp.tool
def cst_transform_translate(
    name: str,
    dx: float, dy: float, dz: float,
    component: str = "component1",
) -> Dict[str, Any]:
    """【已实现】Translate a solid by a vector.

    Args:
        name: Solid name.
        dx, dy, dz: Translation vector in current units.
        component: Component of the solid.
    """
    vba = (
        f'With Transform\n'
        f'  .Reset\n'
        f'  .Name "{_vba_str(component)}:{_vba_str(name)}"\n'
        f'  .Origin "Free"\n'
        f'  .MultipleObjects "False"\n'
        f'  .GroupObjects "False"\n'
        f'  .Repetitions "1"\n'
        f'  .MultipleSelection "False"\n'
        f'  .Destination ""\n'
        f'  .Material ""\n'
        f'  .Vector ({dx}, {dy}, {dz})\n'
        f'  .Transform "Shape", "Translate"\n'
        f'End With'
    )
    return ctl.execute_vba(vba)


@mcp.tool
def cst_transform_rotate(
    name: str,
    angle_x: float, angle_y: float, angle_z: float,
    center_x: float = 0.0, center_y: float = 0.0, center_z: float = 0.0,
    component: str = "component1",
) -> Dict[str, Any]:
    """【已实现】Rotate a solid about a center point.

    Args:
        name: Solid name.
        angle_x/y/z: Rotation angles about each axis (degrees).
        center_x/y/z: Rotation center.
        component: Component of the solid.
    """
    vba = (
        f'With Transform\n'
        f'  .Reset\n'
        f'  .Name "{_vba_str(component)}:{_vba_str(name)}"\n'
        f'  .Origin "Free"\n'
        f'  .Center ({center_x}, {center_y}, {center_z})\n'
        f'  .MultipleObjects "False"\n'
        f'  .GroupObjects "False"\n'
        f'  .Repetitions "1"\n'
        f'  .MultipleSelection "False"\n'
        f'  .Destination ""\n'
        f'  .Material ""\n'
        f'  .Angle ({angle_x}, {angle_y}, {angle_z})\n'
        f'  .Transform "Shape", "Rotate"\n'
        f'End With'
    )
    return ctl.execute_vba(vba)


@mcp.tool
def cst_transform_scale(
    name: str,
    scale_x: float, scale_y: float, scale_z: float,
    center_x: float = 0.0, center_y: float = 0.0, center_z: float = 0.0,
    component: str = "component1",
) -> Dict[str, Any]:
    """【已实现】Scale a solid about a center point.

    Args:
        name: Solid name.
        scale_x/y/z: Scale factors per axis.
        center_x/y/z: Scale center.
        component: Component of the solid.
    """
    vba = (
        f'With Transform\n'
        f'  .Reset\n'
        f'  .Name "{_vba_str(component)}:{_vba_str(name)}"\n'
        f'  .Origin "Free"\n'
        f'  .Center ({center_x}, {center_y}, {center_z})\n'
        f'  .MultipleObjects "False"\n'
        f'  .GroupObjects "False"\n'
        f'  .Repetitions "1"\n'
        f'  .MultipleSelection "False"\n'
        f'  .Destination ""\n'
        f'  .Material ""\n'
        f'  .ScaleFactor ({scale_x}, {scale_y}, {scale_z})\n'
        f'  .Transform "Shape", "Scale"\n'
        f'End With'
    )
    return ctl.execute_vba(vba)


# =============================================================================
#  SBR / FARFIELD TOOLS  
#  STEP 导入 + SBR 配置/运行 + 远场读取，
#  补齐完整 RCS 仿真闭环的写方向能力。
# =============================================================================

@mcp.tool
def cst_import_step(step_file: str, step_id: int = 1) -> Dict[str, Any]:
    """Import a STEP CAD file into the current project.

    Wraps the authoritative STEP VBA block (Version 11.0, scale-to-unit,
    no curves/attributes). Returns the execute_vba result (success + message).

    Args:
        step_file: Absolute path to the .step file on disk.
        step_id: Import id — use increasing ids (1, 2, ...) when importing
            several STEP parts into one project so each keeps its identity.
    """
    return ctl.import_step(step_file, step_id)


@mcp.tool
def cst_configure_sbr(fmin: float, fmax: float) -> Dict[str, Any]:
    """Configure the SBR solver for a monostatic RCS sweep.

    Switches solver to HF Asymptotic / SBR, monostatic scattering, medium
    accuracy, 5 reflections, HP+VP polarizations. Frequency list is swept
    fmin..fmax at 1 GHz steps; observation angles THETA 0..180° every 1°.

    Args:
        fmin: Sweep start frequency in GHz.
        fmax: Sweep end frequency in GHz.
    """
    return ctl.configure_sbr(fmin, fmax)


@mcp.tool
def cst_run_sbr() -> Dict[str, Any]:
    """Start the SBR solver (async) with the popup watchdog enabled.

    Returns immediately after submission; poll completion via the farfield
    output files or is_solver_running (BP-026/027). Any "Results May Get
    Incompatible"-style modal is auto-dismissed (Enter).
    """
    result = ctl.run_sbr()
    _log_op("cst_run_sbr", {}, result)
    return result


@mcp.tool
def cst_farfield_read(ff_dir: str) -> Dict[str, Any]:
    """Read SBR farfield files into per-frequency monostatic RCS.

    Parses farfield_HP(1).txt / farfield_VP(1).txt. For each frequency
    (1 GHz steps) returns 181 observation angles [theta, RCS_db]. HP maps
    to Ephi (cols 5-6), VP to Etheta (cols 7-8); RCS = 10log10(4π|E|²).

    Args:
        ff_dir: Directory containing the farfield output files.

    Returns:
        {"success": true, "frequencies_ghz": [...], "angles_per_freq": N,
         "polarizations": {"HP": {fGHz: [[theta, rcs_db], ...]}, "VP": {...}}}
    """
    return ctl.farfield_read(ff_dir)


# =============================================================================
#  PORT TOOLS
# =============================================================================

@mcp.tool
def cst_create_discrete_port(
    port_number: int,
    start_x: float, start_y: float, start_z: float,
    end_x: float, end_y: float, end_z: float,
    impedance: float = 50.0,
) -> Dict[str, Any]:
    """Create a discrete (lumped) port between two points.

    Args:
        port_number: Unique port number (1, 2, ...).
        start_x/y/z, end_x/y/z: Two points defining the port.
        impedance: Port impedance in ohms (default 50).
    """
    # VBA 严格对照官方 DiscretePort 文档（CST 2026）：
    # 仅使用官方 Methods 列表内的方法。曾有 .SetPortImpedance/.UseProjectCurve/
    # .Full2dPlaneMonitor/.Folder —— 官方均无，执行必报 (10091)，已全部移除。
    vba = (
        f'With DiscretePort\n'
        f'  .Reset\n'
        f'  .PortNumber "{port_number}"\n'
        f'  .Type "SParameter"\n'
        f'  .Label ""\n'
        f'  .Impedance "{impedance}"\n'
        f'  .Voltage "1.0"\n'
        f'  .Monitor True\n'
        f'  .Radius "0.0"\n'
        f'  .Wire ""\n'
        f'  .SetP1 False, "{start_x}", "{start_y}", "{start_z}"\n'
        f'  .SetP2 False, "{end_x}", "{end_y}", "{end_z}"\n'
        f'  .Create\n'
        f'End With'
    )
    return ctl.execute_vba(vba)


@mcp.tool
def cst_create_waveguide_port(
    port_number: int,
    face: str,          # "xmin", "xmax", "ymin", "ymax", "zmin", "zmax"
    x_min: float, x_max: float,
    y_min: float, y_max: float,
    z_min: float, z_max: float,
) -> Dict[str, Any]:
    """Create a waveguide port on one face of the bounding box.

    Args:
        port_number: Unique port number.
        face: Which face — "xmin", "xmax", "ymin", "ymax", "zmin", "zmax".
        x/y/z_min/max: Coordinates defining the port area.
    """
    vba = (
        f'With Port\n'
        f'  .Reset\n'
        f'  .PortNumber "{port_number}"\n'
        f'  .NumberOfModes "1"\n'
        f'  .AdjustPolarization False\n'
        f'  .Xrange "{x_min}", "{x_max}"\n'
        f'  .Yrange "{y_min}", "{y_max}"\n'
        f'  .Zrange "{z_min}", "{z_max}"\n'
        f'  .Coordinates "Picks"\n'
        f'  .Orientation "{_vba_str(face)}"\n'
        f'  .Create\n'
        f'End With'
    )
    return ctl.execute_vba(vba)


# =============================================================================
#  SIMULATION TOOLS
# =============================================================================

@mcp.tool
def cst_set_frequency_range(fmin: float, fmax: float) -> Dict[str, Any]:
    """Set the frequency range for the time-domain solver (GHz)."""
    res = ctl.set_frequency_range(fmin, fmax)
    result: Dict[str, Any] = {"success": bool(res.get("success")),
                              "fmin_ghz": fmin, "fmax_ghz": fmax}
    for key in ("message", "error", "messages_checked", "new_messages", "warning"):
        if key in res:
            result[key] = res[key]
    _log_op("cst_set_frequency_range", {"fmin_ghz": fmin, "fmax_ghz": fmax}, result)
    return result


@mcp.tool
def cst_run_simulation() -> Dict[str, Any]:
    """Start the CST solver (asynchronous — returns once submitted).

    Official Model3D.start_solver() does NOT wait for completion.  Poll
    cst_is_solver_running until False, then verify results/artifacts.
    """
    if not ctl.is_connected():
        return {"success": False, "error": "Not connected to CST"}
    try:
        ok = ctl.start_solver()
        result = {"success": ok,
                  "message": "Solver started (async) — poll cst_is_solver_running until False"
                             if ok else "Solver start failed"}
        # start_solver() 异步启动，0.0s 返回、后台跑。
        # 记录启动事件本身；完成性由调用方轮询 is_solver_running 或校验 farfield 产物。
        _log_op("cst_run_simulation", {}, result)
        return result
    except Exception as exc:
        return {"success": False, "error": str(exc)}


@mcp.tool
def cst_check_status() -> Dict[str, Any]:
    """Check CST connection and solver running state."""
    return ctl.get_system_status()


@mcp.tool
def cst_check_quiet_mode() -> Dict[str, Any]:
    """Verify whether CST quiet mode (popup suppression) is currently active.

    Call this before long-running operations to confirm modal dialogs
    will be suppressed.  Returns the quiet_mode flag AND attempts to
    enable it if currently off.
    """
    result = {"quiet_mode": None, "action": "unknown"}
    try:
        if ctl.is_connected() and ctl.connection and ctl.connection.design_env:
            de = ctl.connection.design_env
            currently = bool(de.in_quiet_mode()) if hasattr(de, 'in_quiet_mode') else None
            result["quiet_mode"] = currently
            if not currently:
                try:
                    de.set_quiet_mode(True)
                    result["quiet_mode"] = True
                    result["action"] = "was OFF — re-enabled now"
                except Exception as exc:
                    result["action"] = f"was OFF — failed to re-enable: {exc}"
            else:
                result["action"] = "already ON"
        else:
            result["quiet_mode"] = False
            result["action"] = "not connected"
    except Exception as exc:
        result["quiet_mode"] = False
        result["action"] = f"error checking: {exc}"
    return result


@mcp.tool
def cst_get_messages() -> Dict[str, Any]:
    """Retrieve CST message window content (errors, warnings, info).

    Reads the official ``Project.get_messages()`` and formats each entry as
    ``[TYPE] text`` (CST returns ``{"type": ..., "text": ...}`` items).
    Useful for diagnosing simulation / VBA failures when quiet mode is on.
    """
    return ctl.get_messages()


@mcp.tool
def cst_detect_popups() -> Dict[str, Any]:
    """Scan for CST modal popup dialogs and read their text.

    When a CST operation blocks (e.g. cst_open_project stuck due to
    a modal error dialog), call this tool to see what the popup says
    BEFORE deciding whether to dismiss it.

    Returns a list of detected popups with their title and message text.
    """
    try:
        popups = detect_popups()
        if not popups:
            return {"success": True, "popups": [], "message": "No modal popups detected"}
        return {
            "success": True,
            "popups": popups,
            "count": len(popups),
            "hint": "Review popup content.  If safe to dismiss, call cst_dismiss_popup(hwnd=<id>).",
        }
    except Exception as exc:
        return {"success": False, "error": str(exc)}


@mcp.tool
def cst_dismiss_popup(hwnd: int) -> Dict[str, Any]:
    """Dismiss a modal CST popup by its window handle (hwnd).

    Obtain hwnd from cst_detect_popups first.  Only dismiss after
    reviewing the popup's message content to understand what went wrong.
    """
    try:
        ok = dismiss_popup(hwnd)
        return {
            "success": ok,
            "dismissed": ok,
            "hwnd": hwnd,
            "message": "Popup dismissed" if ok else "Failed to dismiss — popup may no longer exist",
        }
    except Exception as exc:
        return {"success": False, "error": str(exc)}


# =============================================================================
#  PARAMETER TOOLS
# =============================================================================

@mcp.tool
def cst_set_parameter(name: str, value: float) -> Dict[str, Any]:
    """Set a project-level parameter value.

    Call cst_full_history_rebuild after changing parameters to update geometry.
    """
    ok = ctl.set_parameter(name, value)
    return {"success": ok, "parameter": name, "value": value}


@mcp.tool
def cst_full_history_rebuild() -> Dict[str, Any]:
    """Rebuild the full model from the history list (official API).

     正解：弃 VBA 'RebuildAll'（非合法命令，写入历史后
    重放必失败且污染历史），改用官方 Model3D.full_history_rebuild()。
    Call this after changing parameters or materials that affect geometry.
    """
    result = ctl.full_history_rebuild()
    _log_op("cst_full_history_rebuild", {}, result)
    return result


@mcp.tool
def cst_get_parameter(name: str) -> Dict[str, Any]:
    """【已实现】Read a project-level parameter value.

    Wraps controller.get_parameter() (official Model3D parameter API).

    Args:
        name: Parameter name.

    Returns:
        {"success": true, "value": float} or {"success": false, "error": ...}.
    """
    if not ctl.is_connected():
        return {"success": False, "error": "Not connected to CST"}
    value = ctl.get_parameter(name)
    if value is None:
        return {"success": False, "error": f"Parameter '{name}' not found or not readable"}
    return {"success": True, "parameter": name, "value": value}


@mcp.tool
def cst_parameter_sweep(
    param_name: str,
    from_value: float,
    to_value: float,
    steps: int,
    logarithmic: bool = False,
) -> Dict[str, Any]:
    """【已实现】Configure a native CST ParameterSweep and start it in the background.

    Wraps controller.parameter_sweep() — official Model3D.ParameterSweep
    RemoteObject direct call (SetSimulationType "Parameter Sweep1" +
    DeleteAllSequences first).  Configuration happens synchronously (errors
    return immediately), but the blocking ``Start()`` runs in a daemon thread:
    this tool returns at once with ``state: "running"`` and a ``job_id``.
    Poll ``cst_parameter_sweep_status`` (local, no CST RPC) until ``state``
    is ``succeeded`` or ``failed``.  Other CST tools keep working while the
    sweep runs.  Result reading is out of scope (depends on solver type).

    Args:
        param_name: Parameter to sweep (must exist or be created).
        from_value, to_value: Sweep range (must differ; log sweep requires > 0).
        steps: Number of samples (>=2).
        logarithmic: Use logarithmic sweep spacing.

    Returns:
        On start: {"success": true, "state": "running", "job_id": N, ...}
        or {"success": false, "error": ...}.
    """
    result = ctl.parameter_sweep(param_name, from_value, to_value, steps, logarithmic)
    _log_op("cst_parameter_sweep",
            {"param_name": param_name, "from": from_value, "to": to_value, "steps": steps},
            result)
    return result


@mcp.tool
def cst_parameter_sweep_status() -> Dict[str, Any]:
    """Check the background parameter sweep started by cst_parameter_sweep.

    Purely local lookup (no CST RPC, never blocks on a running sweep).
    Returns {"success": true, "state": "none"|"running"|"succeeded"|"failed",
    "job_id", "param_name", "from_value", "to_value", "steps", "logarithmic",
    "started_at", "finished_at", "elapsed_seconds", "error"}.
    """
    return ctl.parameter_sweep_status()


# =============================================================================
#  SOLVER CONTROL TOOLS    
#  非阻塞求解器控制：start_solver / abort_solver / is_solver_running 走官方
#  Model3D API（controller 已实现），server 层将其暴露为独立工具。
#  注意 abort 是异步的（1-7s 消化延迟）。
# =============================================================================


@mcp.tool
def cst_start_solver() -> Dict[str, Any]:
    """【已实现】Start the solver (non-blocking).

    Wraps controller.start_solver() — official Model3D.start_solver().
    Returns immediately after submission; poll cst_is_solver_running to
    check completion.
    """
    if not ctl.is_connected():
        return {"success": False, "error": "Not connected to CST"}
    ok = ctl.start_solver()
    return {"success": ok, "message": "Solver started (non-blocking)" if ok else "Solver start failed"}


@mcp.tool
def cst_stop_solver() -> Dict[str, Any]:
    """【已实现】Abort the running solver.

    Wraps controller.abort_solver() — official Model3D.abort_solver().
    Abort is async (1-7s digest); poll cst_is_solver_running until False.
    """
    if not ctl.is_connected():
        return {"success": False, "error": "Not connected to CST"}
    ok = ctl.abort_solver()
    return {"success": ok, "message": "Solver abort requested" if ok else "Solver abort failed"}


@mcp.tool
def cst_is_solver_running() -> Dict[str, Any]:
    """【已实现】Check whether the solver is currently running.

    Wraps controller.is_solver_running() — official Model3D.is_solver_running().
    """
    if not ctl.is_connected():
        return {"success": False, "running": False, "error": "Not connected to CST"}
    running = ctl.is_solver_running()
    return {"success": True, "running": running}


@mcp.tool
def cst_close_project(save: bool = False) -> Dict[str, Any]:
    """【已实现】Close the current project (keep DE alive).

    Wraps connection.close_project(save) — safely closes only the current
    project, without closing the whole design environment / application.
    Unlike cst_disconnect (which closes everything).

    Args:
        save: Save the project before closing (default False).
    """
    if not ctl.is_connected():
        return {"success": False, "error": "Not connected to CST"}
    try:
        ok = ctl.connection.close_project(save)
        return {"success": ok,
                "message": "Project closed" if ok else "Project close failed",
                "saved": save}
    except Exception as exc:
        return {"success": False, "error": str(exc)}


# =============================================================================
#  VBA BRIDGE (universal escape hatch)
# =============================================================================

# VBA 静态分流——命中危险/有专用工具的操作即拒绝，避免
# 用户（或 LLM）用裸 VBA 绕过专用工具造成不可逆后果（另存改文件名、关工程、
# 删文件等）。启发式关键词匹配，宁可提示不可放过。
_VBA_STATIC_BLOCK: Dict[str, str] = {
    "SaveAs": "另存请用 cst_save_project(新路径)",
    "Save": "保存请用 cst_save_project",
    "Close": "关闭工程勿用 VBA，交给 cst_connect/cst_disconnect 生命周期管理",
    "FileCopy": "文件复制/快照请用 cst_save_checkpoint",
    "Kill": "删除文件不可恢复，禁止 VBA 执行（如确需整理请到文件系统操作）",
    "StoreParameter": "参数设置请用 cst_set_parameter（VBA 通道不生效）",
    "MakeSureParameterExists": "参数设置请用 cst_set_parameter（官方 API 正解）",
    "RebuildAll": "重建请用 cst_full_history_rebuild（官方 full_history_rebuild API；裸 RebuildAll 非合法命令，写入历史会报错且污染工程）",
}


# Close 只拦「关闭工程/设计环境」上下文；放行文件 I/O 的 `Close #n` 与对象 `.Close`
_CLOSE_ENGINE_RE = re.compile(
    r"\b(Close\s*Project|CloseProject|Application\.Close|DesignEnvironment\.Close|"
    r"Close\s+All|\.CloseModeler|Modeler\.Close)\b",
    re.IGNORECASE,
)


def _vba_static_check(vba_code: str) -> Optional[str]:
    """Return a blocking reason if the VBA text hits a forbidden/dedicated operation."""
    # Close 单独处理：只拦工程/环境关闭，放行文件 I/O 的 Close #n 与对象 .Close
    if _CLOSE_ENGINE_RE.search(vba_code):
        return f"VBA 含被拦截的操作「Close」→ {_VBA_STATIC_BLOCK['Close']}。已拒绝执行，请改走专用工具。"
    for kw, hint in _VBA_STATIC_BLOCK.items():
        if kw == "Close":
            continue
        if re.search(rf"\b{re.escape(kw)}\b", vba_code, re.IGNORECASE):
            return f"VBA 含被拦截的操作「{kw}」→ {hint}。已拒绝执行，请改走专用工具。"
    return None


@mcp.tool
def cst_execute_vba(vba_code: str) -> Dict[str, Any]:
    """Execute a raw VBA command string in CST.

    Use this for any CST operation not directly wrapped by other tools.
    The VBA code runs through CST's internal VBA interpreter (add_to_history).
    The tool snapshots the CST Messages Window before and after execution and
    returns new entries in ``new_messages``, with a ``warning`` when new ERROR
    entries appear (some VBA failures are silent and only show up there).
    ``messages_checked=false`` means the window could not be read — call
    cst_get_messages afterwards in that case.
    """
    blocked = _vba_static_check(vba_code)
    if blocked:
        return {"success": False, "error": blocked, "hint": "请使用对应专用工具"}
    result = ctl.execute_vba(vba_code)
    if result.get("success"):
        _log_op("cst_execute_vba", {"vba_code": vba_code}, result)
    return result


# =============================================================================
#  VERSION MANAGEMENT (Phase 3 — real implementation)
# =============================================================================

from src.version_manager import VersionManager

# The VersionManager needs a project dir; we resolve it lazily on first use.
_vm: Optional[VersionManager] = None
_vm_project_dir: str = ""


def _get_vm() -> VersionManager:
    """Return a VersionManager bound to the active CST project directory."""
    global _vm, _vm_project_dir
    # Try to get project directory from active connection
    project_dir = ""
    try:
        if ctl.is_connected() and ctl.connection and ctl.connection.project:
            path = ctl.connection.project.filename()
            if path:
                project_dir = str(Path(path).parent)
    except Exception:
        pass
    if not project_dir:
        project_dir = str(Path.cwd())
    # 只有工程目录没变才复用缓存；切换工程后必须重建，否则日志/checkpoint 落到旧目录
    if _vm is not None and _vm_project_dir == project_dir:
        return _vm
    _vm_project_dir = project_dir
    _vm = VersionManager(project_dir)
    return _vm


def _log_op(tool: str, params: Dict[str, Any], result: Any):
    """Record a tool call to the operation log (best-effort, never throws).

    Note: only key tools call this explicitly — it is NOT a global hook for every tool.
    """
    try:
        vm = _get_vm()
        vm.record(tool, params, result, "")
    except Exception:
        pass


@mcp.tool
def cst_save_checkpoint(name: str, description: str = "",
                        cst_file_path: str = "",
                        s11_min: float = 0.0,
                        bandwidth: float = 0.0) -> Dict[str, Any]:
    """Save the current CST project as a named checkpoint.

    Creates:
      - A .cst snapshot in checkpoints/<name>.cst
      - A metadata entry in checkpoints/index.json
      - A git commit (if git is available)

    Args:
        name: Short name for the checkpoint (e.g. '匹配OK').
        description: What makes this checkpoint notable.
        cst_file_path: Path to the .cst file to save (auto-detected if empty).
        s11_min: Optional S11 minimum in dB for metrics.
        bandwidth: Optional bandwidth in MHz for metrics.
    """
    try:
        # Auto-detect CST file path if not provided
        if not cst_file_path:
            try:
                if ctl.is_connected() and ctl.connection and ctl.connection.project:
                    cst_file_path = ctl.connection.project.filename()
            except Exception:
                pass
        if not cst_file_path:
            return {"success": False, "error": "No CST project file to save — connect to CST first or provide cst_file_path"}

        metrics = {}
        if s11_min != 0.0:
            metrics["s11_min"] = s11_min
        if bandwidth != 0.0:
            metrics["bandwidth"] = bandwidth

        # checkpoint 直接 copy2 磁盘文件，若 CST 内存有未保存修改，快照会
        # 丢内存结构。先触发 CST 内存落盘（proj.save() 到当前路径），再让
        # version_manager 做文件层快照。
        # 仅当当前工程已有路径才 save()：无路径 save() 会弹 Save As → 断连
        # （同源）。新工程请先 cst_save_project 给路径。
        try:
            if ctl.is_connected() and ctl.connection and ctl.connection.project:
                if ctl.connection.project.filename():
                    if not ctl.save():
                        return {"success": False, "error": "checkpoint 前保存 CST 工程失败"}
        except Exception as exc:
            return {"success": False, "error": f"checkpoint 前保存失败: {exc}"}

        vm = _get_vm()
        result = vm.save_checkpoint(name, description, cst_file_path, metrics)
        _log_op("cst_save_checkpoint", {"name": name, "description": description}, result)
        return result
    except Exception as exc:
        return {"success": False, "error": str(exc)}


@mcp.tool
def cst_list_checkpoints() -> Dict[str, Any]:
    """List all saved checkpoints with their metrics."""
    try:
        vm = _get_vm()
        cps = vm.list_checkpoints()
        return {"success": True, "count": len(cps), "checkpoints": cps}
    except Exception as exc:
        return {"success": False, "error": str(exc)}


@mcp.tool
def cst_rollback(name: str) -> Dict[str, Any]:
    """Roll back to a named checkpoint.

    Automatically closes the current project and opens the checkpoint .cst file.
    """
    try:
        vm = _get_vm()
        result = vm.rollback(name)
        if not result.get("success"):
            _log_op("cst_rollback", {"name": name}, result)
            return result

        cst_file = result.get("cst_file")
        if not cst_file:
            return {"success": False, "error": "Rollback succeeded but no .cst file path returned"}

        # Close current project (without saving — user is rolling back, abandoning current state)
        if ctl.is_connected():
            try:
                ctl.connection.close_project(save=False)
            except Exception:
                pass  # Best effort

        # Open the checkpoint file
        if ctl.connection and ctl.connection.open_project(str(cst_file)):
            _log_op("cst_rollback", {"name": name},
                     {"success": True, "checkpoint": name, "opened": str(cst_file)})
            return {"success": True, "checkpoint": name, "message": f"已回滚至 '{name}'，打开了 {cst_file}"}
        else:
            _log_op("cst_rollback", {"name": name},
                     {"success": True, "checkpoint": name, "warning": "已回滚但无法自动打开，请手动打开", "cst_file": str(cst_file)})
            return {"success": True, "checkpoint": name,
                    "warning": "Rolled back but could not auto-open; use cst_open_project",
                    "cst_file": str(cst_file)}
    except Exception as exc:
        return {"success": False, "error": str(exc)}


@mcp.tool
def cst_version_tree() -> Dict[str, Any]:
    """Generate an ASCII version tree showing all checkpoints and branches."""
    try:
        vm = _get_vm()
        tree = vm.version_tree()
        _log_op("cst_version_tree", {}, "ok")
        return {"success": True, "tree": tree}
    except Exception as exc:
        return {"success": False, "error": str(exc)}


@mcp.tool
def cst_compare_checkpoints(name_a: str, name_b: str) -> Dict[str, Any]:
    """Compare two checkpoints — shows what operations differed."""
    try:
        vm = _get_vm()
        return vm.compare(name_a, name_b)
    except Exception as exc:
        return {"success": False, "error": str(exc)}


@mcp.tool
def cst_recent_history(max_count: int = 10) -> Dict[str, Any]:
    """Show recent git commit history (Chinese-friendly)."""
    try:
        vm = _get_vm()
        history = vm.recent_history(max_count)
        return {"success": True, "count": len(history), "history": history}
    except Exception as exc:
        return {"success": False, "error": str(exc)}


# =============================================================================
#  ENTRY POINT
# =============================================================================

if __name__ == "__main__":
    logger.info("Starting CST-sim-agent MCP Server (stdio)")
    logger.info("API 层: 官方 cst.interface (2026)")
    logger.info(f"Ready — Python={sys.executable}, API=官方 cst.interface")
    mcp.run()
