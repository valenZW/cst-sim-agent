#!/usr/bin/env python3
# 【文件思路】cst-sim-agent 约束机制化 hook
# 定位：PostToolUse hook —— 匹配所有 cst_* 工具（matcher: mcp__.*cst_.*），脚本内部
#   用白名单判断是否「关键操作」，命中才注入「关键操作后立即保存」铁律（SKILL.md 核心
#   原则6）。cst_disconnect 写死 save=False，CST 不自动保存，进程崩溃丢全部内存修改，
#   所以每次导入/建模/赋材料/仿真后必须 proj.save() 写盘。
# 设计决策：白名单未命中 → 输出空对象 {}（Claude 看不到任何提示），避免对只读查询
#   （cst_get_* / cst_query_* / cst_check_*）也打扰。
"""cst-sim-agent PostToolUse hook: 关键操作后注入「立即保存」铁律."""

import json
import sys

# 强制 stdout 切 UTF-8：Claude Code 以 UTF-8 读 hook 输出，但 Windows 控制台默认
# GBK——emoji（🔴）超出 GBK 范围会抛 UnicodeEncodeError，必须先切编码再 print
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass  # reconfigure 不可用时忽略，不阻断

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


def _is_mutating(tool_name: str) -> bool:
    """判断工具是否属于「会改动模型/工程」的关键操作."""
    return any(t in tool_name for t in _SAVE_TRIGGERS)


def main():
    try:
        data = json.load(sys.stdin)
        tool_name = data.get("tool_name", "")
        if not _is_mutating(tool_name):
            print("{}", file=sys.stdout)  # 空对象：静默跳过，不打扰
            sys.exit(0)
        msg = (
            "🔴 CST 铁律（关键操作后立即保存）：刚完成 `%s`，模型/工程已在内存中变更。"
            "立即调 `cst_save_project` 写盘并验证文件大小。`cst_disconnect` 写死 save=False，"
            "CST 不自动保存——现在不存，后续断开或进程崩溃将丢失全部内存修改。" % tool_name
        )
        # 双通道输出：systemMessage 仅用户可见、不进 Claude 上下文；
        #   additionalContext 才是 Claude 上下文。hookSpecificOutput 必须含 hookEventName
        #   （缺它整个输出被验证器拒绝 = hook_non_blocking_error，additionalContext 不注入）。
        out = {
            "systemMessage": msg,
            "hookSpecificOutput": {
                "hookEventName": "PostToolUse",
                "additionalContext": msg,
            },
        }
        print(json.dumps(out, ensure_ascii=False), file=sys.stdout)
    except Exception as exc:  # 任何异常都放行，不阻断
        print(json.dumps({"systemMessage": f"CST hook post_mutate 异常: {exc}"}, ensure_ascii=False),
              file=sys.stdout)
    finally:
        sys.exit(0)


if __name__ == "__main__":
    main()
