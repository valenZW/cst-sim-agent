#!/usr/bin/env python3
# 【文件思路】cst-sim-agent 约束机制化 hook —— Claude Code 入口（薄壳）
# 定位：PostToolUse hook（matcher 覆盖所有 cst_* 工具），核心层白名单只对「会改动
#   模型/工程」的关键操作注入「立即保存」铁律，只读查询静默。逻辑在 hook_core.py，
#   CC 协议壳在 claude_code.py；本文件只传事件名。
"""cst-sim-agent PostToolUse hook: 关键操作后注入「立即保存」铁律."""

from claude_code import run

if __name__ == "__main__":
    run("post_mutate")
