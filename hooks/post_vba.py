#!/usr/bin/env python3
# 【文件思路】cst-sim-agent 约束机制化 hook
# 定位：PostToolUse hook —— 每次 cst_execute_vba 执行完毕后触发，注入两条铁律：
#   ①「VBA 后必查消息窗口 + 状态」（SKILL.md 四条记录铁律之一）。
#   ②「下次写 VBA 前查语法库」——实现「仅调用 cst_* 工具才注入」的按需语义
#   （pre_vba 是 PreToolUse，Claude 收不到提醒，故写前提醒由本 hook 在写 VBA
#   的语境注入，虽为「事后+为下次」，但完全按需）。
# 设计决策：只提醒不阻断（exit 0）；不自动代查（保持 hook 职责单一）。
"""cst-sim-agent PostToolUse hook (cst_execute_vba 后): 注入「必查消息窗口」铁律."""

import json
import sys

# 强制 stdout 切 UTF-8：Claude Code 以 UTF-8 读 hook 输出，但 Windows 控制台默认
# GBK——emoji（🔴）超出 GBK 范围会抛 UnicodeEncodeError，必须先切编码再 print
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass  # reconfigure 不可用时忽略，不阻断


def main():
    try:
        json.load(sys.stdin)  # 读入但不使用具体内容；该铁律对每次 execute_vba 都成立
        msg = (
            "🔴 CST 铁律：刚执行完 cst_execute_vba——①立即调 `cst_get_messages` 读 CST 消息窗口，"
            "再调 `cst_check_status` 确认未被模态弹窗卡住，禁止在未查消息/状态的情况下重试；"
            "若返回错误，错误信息原文完整粘贴（禁止摘写，对象名/方法名是唯一定位线索）。"
            "②下次写 VBA 前先读插件内 `skills/cst-expert/references/knowledge/vba_syntax/` 对应域文件"
            "（materials/ports/solver/mesh/boundaries/monitors/cad_import/postproc），凭记忆写 = 违规；"
            "语法库查不到 → 查 CST 官方文档（Online Help），禁止盲试。"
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
        print(json.dumps({"systemMessage": f"CST hook post_vba 异常: {exc}"}, ensure_ascii=False),
              file=sys.stdout)
    finally:
        sys.exit(0)


if __name__ == "__main__":
    main()
