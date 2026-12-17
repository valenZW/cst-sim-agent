#!/usr/bin/env python3
# 【文件思路】cst-sim-agent 约束机制化 hook —— Claude Code 入口（薄壳）
# 定位：PreToolUse hook（hooks.json matcher: cst_execute_vba），写 VBA 前注入
#   「先查 vba_syntax 语法库」铁律。逻辑已拆两层：hook_core.py（协议无关的域嗅探
#   + 文案）与 claude_code.py（CC 的 stdin/stdout JSON 协议壳）；本文件只传事件名。
"""cst-sim-agent PreToolUse hook: 写 VBA 前注入「先查语法库」铁律."""

from claude_code import run

if __name__ == "__main__":
    run("pre_vba")
