#!/usr/bin/env python3
# 【文件思路】cst-sim-agent 约束机制化 hook
# 定位：Stop hook —— 每次 Claude 准备结束任务时触发，注入「任务收尾必须经验沉淀」铁律
#   （SKILL.md 强制流程）。无论本轮仿真成功/失败，都需把新错误/新 VBA 用法/新工作流
#   写入知识库（common-pitfalls.md / vba_syntax/*.md / best-practices-template.md 等）。
# 按需设计：读会话 transcript 尾部判断本轮是否涉 CST（出现过 cst_* 工具调用
#   或 CST 关键词），不涉则输出 {} 静默——实现「仅调用 bridge 的会话才提醒」，不打扰无关任务。
#   原 SessionStart 全局兜底已删除，本 hook 独立按需。
# 设计决策：只提醒不阻断（不输出 decision，默认 approve），且不自动写入——经验入库
#   需向用户逐条确认（SKILL.md 规范），hook 只负责「别忘」，写入动作由 Claude 执行。
# 注入通道：hookSpecificOutput.additionalContext（Claude 上下文，Stop 官方支持）
#   + systemMessage（仅用户可见）；两者同时输出。
# 防死循环：Claude Code 因 Stop hook 反馈继续后会置 stop_hook_active=true，此时直接放行。
"""cst-sim-agent Stop hook: 涉 CST 会话收尾时注入「强制经验沉淀」提醒（按需）."""

import json
import os
import sys

# 强制 stdout 切 UTF-8：Claude Code 以 UTF-8 读 hook 输出，但 Windows 控制台默认
# GBK——emoji（🔴）超出 GBK 范围会抛 UnicodeEncodeError，必须先切编码再 print
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass  # reconfigure 不可用时忽略，不阻断

# transcript 尾部扫描上限：只读最后 200KB（覆盖本轮活动），避免读全文件过慢
_TAIL_BYTES = 200_000

# 涉 CST 判据：cst_* 工具调用/命名、插件名、CST 软件全称。
# 刻意不用裸 "CST"——它会误命中时区缩写等无关文本，导致无关会话也被提醒。
_CST_MARKERS = ("cst_", "cst-sim-agent", "CST Studio Suite")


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


def main():
    try:
        data = json.load(sys.stdin)
        # stop_hook_active=true：Claude 已因本 hook 的反馈继续过一轮，避免无限循环直接放行
        if data.get("stop_hook_active"):
            print("{}", file=sys.stdout)
            sys.exit(0)
        # 按需注入：本轮不涉 CST 则输出空对象 {} 静默，不打扰无关会话
        if not _transcript_mentions_cst(data.get("transcript_path", "")):
            print("{}", file=sys.stdout)
            sys.exit(0)
        msg = (
            "🔴 CST 收尾铁律（经验沉淀）：本轮任务结束前，强制执行收尾流程——"
            "① 识别本轮经验增量：新错误 → `common-pitfalls.md` 避坑清单、"
            "新 VBA 对象/方法 → 对应 `vba_syntax/*.md`、新工作流 → 对应小节；"
            "② 写入插件内 `skills/cst-expert/references/knowledge/` 对应文件"
            "（增量经验库模板见 `best-practices-template.md`）；"
            "③ 向用户逐条确认后写入，每条附时间戳；禁止无时间戳、无来源的裸经验。"
        )
        # 双通道输出：systemMessage 仅用户可见；additionalContext 注入 Claude 上下文。
        out = {
            "systemMessage": msg,
            "hookSpecificOutput": {
                "hookEventName": "Stop",
                "additionalContext": msg,
            },
        }
        print(json.dumps(out, ensure_ascii=False), file=sys.stdout)
    except Exception as exc:  # 任何异常都放行，不阻断
        print(json.dumps({"systemMessage": f"CST hook stop_check 异常: {exc}"}, ensure_ascii=False),
              file=sys.stdout)
    finally:
        sys.exit(0)


if __name__ == "__main__":
    main()
