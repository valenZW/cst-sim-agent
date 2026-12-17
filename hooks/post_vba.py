#!/usr/bin/env python3
# 【文件思路】cst-sim-agent 约束机制化 hook —— Claude Code 入口（薄壳）
# 定位：PostToolUse hook（cst_execute_vba 之后），注入「VBA 后必查消息窗口/状态 +
#   下次写前查语法库」两条铁律。逻辑在 hook_core.py，CC 协议壳在 claude_code.py；
#   本文件只传事件名。
"""cst-sim-agent PostToolUse hook (cst_execute_vba 后): 注入「必查消息窗口」铁律."""

from claude_code import run

if __name__ == "__main__":
    run("post_vba")
