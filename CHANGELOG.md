# Changelog

All notable changes to this project are documented here, following [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/).

## English Version

### [Unreleased]

(TBD)

### [0.1.0] - 2026-08-25

Initial release.

**Added**

- **MCP toolset**: 52 `cst_*` tools covering connection/project, geometry query, modeling primitives, materials (incl. SIT impedance tables), ports, solver, SBR/RCS, parameter sweep, checkpoint versioning, popup handling, and a VBA fallback.
- **Embedded domain knowledge base** (`skills/cst-expert/`): an 8-domain VBA syntax library, a 158-example official-docs index, 35 deep-dive analyses, and a general pitfall checklist.
- **Constraint mechanization hooks**: 4 (`pre_vba` / `post_vba` / `post_mutate` / `stop_check`), remind only, never block.
- **Four-tier popup defense**: quiet_mode → popup watchdog auto-Enter → detect/dismiss → manual.
- **Checkpoint versioning**: operation log + named snapshots + git automation — the user never touches git.

**Verified**

- Independent blind acceptance passed: installation, connecting to a real CST instance, the official patch-antenna tutorial end-to-end, and knowledge-base & residue review. See `docs/verification-report.md`.

**Dependencies**

- Windows + CST Studio Suite 2024/2025/2026 + Python 3.10+ (`mcp`, `pywin32`).

---

## 中文版

### [Unreleased]

（待定）

### [0.1.0] - 2026-08-25

首次发布。

**新增**

- **MCP 工具集**：52 个 `cst_*` 工具，覆盖连接/工程、几何查询、建模原语、材料（含 SIT 阻抗表）、端口、求解器、SBR/RCS、参数扫描、checkpoint 版本管理、弹窗处理与 VBA 兜底。
- **内嵌领域知识库**（`skills/cst-expert/`）：8 域 VBA 语法库、158 官方案例索引、35 例深度分析、通用避坑清单。
- **约束机制化 hooks**：4 个（`pre_vba` / `post_vba` / `post_mutate` / `stop_check`），只提醒、不阻断。
- **弹窗防御四级链**：quiet_mode → 弹窗 watchdog 自动 Enter → 检测/关闭 → 手动。
- **checkpoint 版本管理**：操作日志 + 命名快照 + git 自动化，用户不碰 git。

**验证**

- 独立盲测验收通过：安装、连接真实 CST、官方贴片天线教程案例端到端、知识库与残留审查。详见 `docs/verification-report.md`。

**依赖**

- Windows + CST Studio Suite 2024/2025/2026 + Python 3.10+（`mcp`、`pywin32`）
