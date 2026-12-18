#!/usr/bin/env python3
# 【文件思路】CST-sim-agent 约束机制化 hook —— Claude Code 入口（薄壳）
# 定位：Stop hook，会话收尾时注入「经验沉淀」铁律；核心层按 transcript 是否涉 CST
#   按需提醒，stop_hook_active=true 时直接放行防死循环。逻辑在 hook_core.py，
#   CC 协议壳在 claude_code.py；本文件只传事件名。
"""CST-sim-agent Stop hook: 涉 CST 会话收尾时注入「强制经验沉淀」提醒（按需）."""

from claude_code import run

if __name__ == "__main__":
    run("stop_check")
