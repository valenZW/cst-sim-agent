#!/usr/bin/env python3
# 【文件思路】cst-sim-agent 约束机制化 hook
# 定位：PreToolUse hook —— 每次即将调用 cst_execute_vba 前触发，注入「写 VBA 前必查
#   vba_syntax 语法库」铁律，把「凭记忆写 VBA = 违规」这条约束从 SKILL.md 自然语言
#   变成机制化提醒（hookify 模式：读 stdin JSON → 输出 systemMessage → 永远 exit 0，
#   只提醒不阻断）。
# 设计决策：从 tool_input.vba_code 里做轻量关键词嗅探，命中哪个域就提示读哪个语法库
#   文件（精准注入），嗅探不到则提示读全库清单。
# 注入通道：hookSpecificOutput.additionalContext（注入 Claude 上下文，PreToolUse 官方支持）
#   + systemMessage（仅用户可见）；只提醒不阻断（不返回 permissionDecision，永远 exit 0）。
"""cst-sim-agent PreToolUse hook: 写 VBA 前注入「先查语法库」铁律."""

import json
import sys

# 强制 stdout 切 UTF-8：Claude Code 以 UTF-8 读 hook 输出，但 Windows 控制台默认
# GBK——emoji（🔴）超出 GBK 范围会抛 UnicodeEncodeError，必须先切编码再 print
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass  # reconfigure 不可用时忽略，不阻断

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


def _hint_for(vba_code: str):
    """按 vba_code 内容返回应查的语法库文件清单；嗅探不到返回 None."""
    if any(s in vba_code for s in _SKIP_SUBSTRINGS):
        return None
    hits = [(f, why) for kw, f, why in _DOMAIN_KEYWORDS if kw in vba_code]
    if hits:
        return sorted(set(hits))  # 去重（如 cad_import 可能命中两次）
    return None


def main():
    try:
        data = json.load(sys.stdin)
        vba_code = (data.get("tool_input") or {}).get("vba_code", "") or ""
        hints = _hint_for(vba_code)
        if hints:
            files = "、".join(f"`{f}`（{why}）" for f, why in hints)
            msg = (
                "🔴 CST 铁律：写 VBA 前先读语法库对应文件，凭记忆写 CST VBA = 违规操作。"
                f"本次建议查：{files}（位于插件 `skills/cst-expert/references/knowledge/vba_syntax/`）。"
                "Solid 操作用 `\"component:shape\"` 格式（非裸名）；多行 With...End With 透传正常。"
                "语法库查不到 → 查 CST 官方文档（Online Help），禁止盲试。"
            )
        else:
            msg = (
                "🔴 CST 铁律：写 VBA 前先读插件内 `skills/cst-expert/references/knowledge/vba_syntax/` "
                "对应域文件（cad_import/ports/materials/mesh/solver/boundaries/monitors/postproc），"
                "凭记忆写 CST VBA = 违规操作。Solid 操作用 `\"component:shape\"` 格式。"
            )
        # 双通道输出：systemMessage 仅用户可见；additionalContext 注入 Claude 上下文。
        # hookSpecificOutput 必须含 hookEventName（缺它整个输出被验证器拒绝，
        # hook_non_blocking_error，additionalContext 不注入）。
        out = {
            "systemMessage": msg,
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "additionalContext": msg,
            },
        }
        print(json.dumps(out, ensure_ascii=False), file=sys.stdout)
    except Exception as exc:  # 任何异常都放行，不阻断工具
        print(json.dumps({"systemMessage": f"CST hook pre_vba 异常: {exc}"}, ensure_ascii=False),
              file=sys.stdout)
    finally:
        sys.exit(0)


if __name__ == "__main__":
    main()
