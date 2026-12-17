#!/usr/bin/env python3
# 【文件思路】cst-sim-agent 约束机制化 hook —— Claude Code I/O 壳
# 定位：唯一懂 Claude Code hook 协议的文件。stdin = 事件 JSON（tool_name /
#   tool_input / transcript_path / stop_hook_active），stdout = JSON
#   {systemMessage, hookSpecificOutput: {hookEventName, additionalContext}}。
# 分工：提醒逻辑全在 hook_core.py（协议无关纯函数）；本文件只做字段提取 +
#   输出包装，永远 exit 0、异常放行，只提醒不阻断（不返回 permissionDecision）。
# 换客户端：新增一个同层壳模块（如 <client>.py 暴露 run(event)），把该客户端
#   的事件字段映射到 hook_core 的函数，再按该客户端的 schema 输出文本；
#   hook_core.py 与入口脚本无需改动。
"""Claude Code I/O shell for the cst-sim-agent hooks."""

import json
import sys

import hook_core

# hookSpecificOutput.hookEventName（Claude Code 验证器要求；缺它整个输出被拒绝 =
# hook_non_blocking_error，additionalContext 不注入）
_EVENT_NAME = {
    "pre_vba": "PreToolUse",
    "post_vba": "PostToolUse",
    "post_mutate": "PostToolUse",
    "stop_check": "Stop",
}


def _message(event: str, data: dict):
    """把 Claude Code 事件 JSON 映射到 hook_core；None 表示静默."""
    if event == "pre_vba":
        vba_code = (data.get("tool_input") or {}).get("vba_code", "") or ""
        return hook_core.pre_vba_message(vba_code)
    if event == "post_vba":
        return hook_core.post_vba_message()
    if event == "post_mutate":
        return hook_core.post_mutate_message(data.get("tool_name", "") or "")
    if event == "stop_check":
        return hook_core.stop_check_message(
            data.get("transcript_path", "") or "",
            bool(data.get("stop_hook_active")),
        )
    raise ValueError(f"unknown hook event: {event!r}")


def run(event: str) -> None:
    """读 stdin 事件 JSON → 核心逻辑 → 输出 Claude Code hook JSON，永远 exit 0."""
    # 强制 stdout 切 UTF-8：Claude Code 以 UTF-8 读 hook 输出，但 Windows 控制台默认
    # GBK——emoji（🔴）超出 GBK 范围会抛 UnicodeEncodeError，必须先切编码再 print
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass  # reconfigure 不可用时忽略，不阻断
    try:
        data = json.load(sys.stdin)
        msg = _message(event, data)
        if not msg:
            print("{}", file=sys.stdout)  # 空对象：静默跳过，不打扰
            return
        # 双通道输出：systemMessage 仅用户可见、不进模型上下文；
        #   additionalContext 才是模型上下文。
        out = {
            "systemMessage": msg,
            "hookSpecificOutput": {
                "hookEventName": _EVENT_NAME[event],
                "additionalContext": msg,
            },
        }
        print(json.dumps(out, ensure_ascii=False), file=sys.stdout)
    except Exception as exc:  # 任何异常都放行，不阻断
        print(json.dumps({"systemMessage": f"CST hook {event} 异常: {exc}"}, ensure_ascii=False),
              file=sys.stdout)
    finally:
        sys.exit(0)
