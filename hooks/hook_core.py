#!/usr/bin/env python3
"""Protocol-neutral core of the CST-sim-agent hooks.

Pure functions: event arguments in, reminder text out — no stdin/stdout and
no client-specific JSON. The client wire format lives in a shell module
(claude_code.py for Claude Code); swapping clients means swapping the shell.

    pre_vba      -> pre_vba_message(vba_code)                             -> str
    post_vba     -> post_vba_message()                                    -> str
    post_mutate  -> post_mutate_message(tool_name)                        -> str | None (None = silent)
    stop_check   -> stop_check_message(transcript_path, stop_hook_active) -> str | None (None = silent)
"""

import os
from typing import List, Optional, Tuple

# 域关键词 → vba_syntax 对应文件（嗅探表，覆盖库的 8 个域）
_DOMAIN_KEYWORDS = [
    # (关键词, 语法库文件, 一句话用途)
    ("Import", "cad_import.md", "STEP/IGES/CATIA 等导入导出"),
    ("Step", "cad_import.md", "STEP 导入"),
    ("Touchstone", "cad_import.md", "Touchstone 导入导出"),
    ("DiscretePort", "ports.md", "离散端口"),
    ("WaveguidePort", "ports.md", "波导端口"),
    ("Material", "materials.md", "材料定义"),
    ("Mesh", "mesh.md", "网格"),
    ("Boundary", "boundaries.md", "边界条件"),
    ("Monitor", "monitors.md", "监视器（注意 .FieldType 而非 .Dimension）"),
    ("Farfield", "postproc.md", "远场计算"),
    ("Solver", "solver.md", "求解器"),
    ("ParameterSweep", "solver.md", "参数扫描"),
]

# 永不触发的安全 VBA（避免对简单操作过度打扰）
_SKIP_SUBSTRINGS = ("Solid.Delete", "Solid.Add", "Solid.Subtract", "Solid.Intersect")


def _hint_for(vba_code: str) -> Optional[List[Tuple[str, str]]]:
    """按 vba_code 内容返回应查的语法库文件清单；嗅探不到返回 None."""
    if any(s in vba_code for s in _SKIP_SUBSTRINGS):
        return None
    hits = [(f, why) for kw, f, why in _DOMAIN_KEYWORDS if kw in vba_code]
    if hits:
        return sorted(set(hits))  # 去重（如 cad_import 可能命中两次）
    return None


def pre_vba_message(vba_code: str) -> str:
    """「写 VBA 前查语法库」提醒：命中域则精准提示对应文件，否则提示全库清单."""
    hints = _hint_for(vba_code or "")
    if hints:
        files = "、".join(f"`{f}`（{why}）" for f, why in hints)
        return (
            "🔴 CST 铁律：写 VBA 前先读语法库对应文件，凭记忆写 CST VBA = 违规操作。"
            f"本次建议查：{files}（位于插件 `skills/cst-expert/references/knowledge/vba_syntax/`）。"
            "Solid 操作用 `\"component:shape\"` 格式（非裸名）；多行 With...End With 透传正常。"
            "语法库查不到 → 查 CST 官方文档（Online Help），禁止盲试。"
        )
    return (
        "🔴 CST 铁律：写 VBA 前先读插件内 `skills/cst-expert/references/knowledge/vba_syntax/` "
        "对应域文件（cad_import/ports/materials/mesh/solver/boundaries/monitors/postproc），"
        "凭记忆写 CST VBA = 违规操作。Solid 操作用 `\"component:shape\"` 格式。"
    )


def post_vba_message() -> str:
    """「VBA 执行后查消息窗口 + 下次写前查库」提醒."""
    return (
        "🔴 CST 铁律：刚执行完 cst_execute_vba——①先看返回里的 messages_checked / new_messages / warning"
        "（工具已自动比对 CST 消息窗口的新增消息，新增 ERROR 会附 warning）；"
        "有 warning 或 messages_checked=false 时立即调 `cst_get_messages` 读消息窗口，"
        "再调 `cst_check_status` 确认未被模态弹窗卡住，禁止在未查消息/状态的情况下重试；"
        "若返回错误，错误信息原文完整粘贴（禁止摘写，对象名/方法名是唯一定位线索）。"
        "②下次写 VBA 前先读插件内 `skills/cst-expert/references/knowledge/vba_syntax/` 对应域文件"
        "（materials/ports/solver/mesh/boundaries/monitors/cad_import/postproc），凭记忆写 = 违规；"
        "语法库查不到 → 查 CST 官方文档（Online Help），禁止盲试。"
    )


# 关键操作白名单子串：工具名含任一子串即命中「需立即保存」
_SAVE_TRIGGERS = (
    "import_step",        # STEP 导入
    "create_",            # 建模原语 create_brick/cylinder/sphere/cone/material/project
    "set_material",       # 赋材料
    "boolean_",           # 布尔运算 add/subtract/intersect
    "transform_",         # 变换 translate/rotate/scale
    "delete_object",      # 删除
    "run_simulation",     # 求解运行
    "start_solver",       # 异步启动求解
    "parameter_sweep",    # 参数扫描
    "set_frequency_range",  # 设频率
    "set_parameter",      # 设参数
    "full_history_rebuild",  # 历史重建
)


def post_mutate_message(tool_name: str) -> Optional[str]:
    """会改动模型/工程的工具 → 「立即保存」提醒；只读工具返回 None（静默）."""
    if not tool_name or tool_name.endswith("_status"):
        return None
    if not any(t in tool_name for t in _SAVE_TRIGGERS):
        return None
    return (
        "🔴 CST 铁律（关键操作后立即保存）：刚完成 `%s`，模型/工程已在内存中变更。"
        "立即调 `cst_save_project` 写盘并验证文件大小。`cst_disconnect` 写死 save=False，"
        "CST 不自动保存——现在不存，后续断开或进程崩溃将丢失全部内存修改。" % tool_name
    )


# transcript 尾部扫描上限：只读最后 200KB（覆盖本轮活动），避免读全文件过慢
_TAIL_BYTES = 200_000

# 涉 CST 判据：cst_* 工具调用/命名、插件名、CST 软件全称。
# 刻意不用裸 "CST"——它会误命中时区缩写等无关文本，导致无关会话也被提醒。
_CST_MARKERS = ("cst_", "cst-sim-agent", "CST-sim-agent", "CST Studio Suite")


def _transcript_mentions_cst(transcript_path: str) -> bool:
    """读会话 transcript 尾部，判断本轮是否涉 CST（出现过 cst_* 工具调用或 CST 关键词）."""
    if not transcript_path or not os.path.exists(transcript_path):
        return False
    try:
        size = os.path.getsize(transcript_path)
        with open(transcript_path, "r", encoding="utf-8", errors="replace") as f:
            if size > _TAIL_BYTES:
                f.seek(size - _TAIL_BYTES)  # 跳到尾部，只读最近活动
            content = f.read()
        return any(m in content for m in _CST_MARKERS)
    except Exception:
        return False


def stop_check_message(transcript_path: str, stop_hook_active: bool = False) -> Optional[str]:
    """「经验沉淀」收尾提醒。

    stop_hook_active=True（客户端因上次 Stop 反馈已继续过一轮）或本轮不涉 CST → None。
    """
    if stop_hook_active:
        return None
    if not _transcript_mentions_cst(transcript_path or ""):
        return None
    return (
        "🔴 CST 收尾铁律（经验沉淀）：本轮任务结束前，强制执行收尾流程——"
        "① 识别本轮经验增量：新错误 → `common-pitfalls.md` 避坑清单、"
        "新 VBA 对象/方法 → 对应 `vba_syntax/*.md`、新工作流 → 对应小节；"
        "② 写入插件内 `skills/cst-expert/references/knowledge/` 对应文件"
        "（增量经验库模板见 `best-practices-template.md`）；"
        "③ 向用户逐条确认后写入，每条附时间戳；禁止无时间戳、无来源的裸经验。"
    )
