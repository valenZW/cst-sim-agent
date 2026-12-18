# Contributing Guide / 贡献指南

> Welcome to development and validation of CST-sim-agent. This guide explains how to report issues, submit code, and test changes.
> 欢迎参与 CST-sim-agent 的开发与验证。本指南说明如何报告问题、提交代码与测试改动。

---

## English Version

### Environment requirements

- **Windows + CST Studio Suite** (2026 recommended) — real integration testing needs CST's COM interface.
- **Python 3.10+**
- `pip install -r requirements.txt`

### Reporting issues

- **Bug**: describe reproduction steps, expected/actual behavior, CST and Python versions; attach your MCP client's server log (in Claude Code: `Server stderr` inside `%LOCALAPPDATA%\claude-cli-nodejs\Cache\<workdir-encoded>\mcp-logs-*.jsonl`) and the output of `cst_get_messages`.
- **Feature request**: describe the problem you want to solve and the expected behavior.

### Submitting code (pull requests)

1. Branch naming: `feat/description`, `fix/description`, `docs/description`.
2. Scope of change:
   - Adding an MCP tool: see the "Extension points" section of `docs/architecture.md` (thin tool layer + business logic in the controller).
   - Adding a hook constraint: see `hooks/hooks.json` and the "Extension points" section of `docs/architecture.md`.
   - Changing VBA-related logic: follow the iron rules in `skills/cst-expert/references/vba-rules.md` (check the library first, never blind-try); the bundled library is a quick-lookup layer — **CST's official documentation is the highest authority**: when in doubt or not covered, defer to the official docs.
3. Testing:
   - Paths that don't touch a real CST (pure logic, JSON, docs) → passing CI is enough.
   - Paths that affect real CST behavior → run a minimal live repro via `cst_connect` + the relevant tools on your machine, and describe how you verified in the PR description.
4. Commit message: one sentence summarizing the change (e.g. `feat: add cst_xxx tool`).
5. CI must be green before merging.

### Code conventions

- Python 3.10+; source and docs are UTF-8 (no BOM).
- All `open()` calls pass an explicit `encoding="utf-8"`.
- No new third-party runtime dependencies (the MCP server depends only on `mcp`, `fastmcp` and `pywin32`).
- Comments and docs may be written in Chinese or English; keep the language consistent within a single file.

### Design constraints (read before editing)

See "Key design decisions" in `docs/architecture.md` — especially:

- Single persistent session (session-style automation); `connect`/`open` reuse first.
- Process/project two-layer separation: the CST process is always reused; creating a project is an explicit action.
- VBA channel primary, official Python API preferred when available; `cst_execute_vba` is a fallback channel behind a static gate.
- Hooks only remind, never block.
- Disconnect must be graceful; `taskkill` is forbidden.
- Four-tier popup defense (quiet_mode / watchdog / detect-dismiss / manual).

---

## 中文版

### 环境要求

- **Windows + CST Studio Suite**（建议 2026）——真实集成测试需要 CST 的 COM 接口
- **Python 3.10+**
- `pip install -r requirements.txt`

### 报告问题（Issue）

- **Bug**：说明复现步骤、期望/实际行为、CST 版本与 Python 版本；附所用 MCP 客户端的 server 日志（Claude Code 中为 `%LOCALAPPDATA%\claude-cli-nodejs\Cache\<工作目录编码>\mcp-logs-*.jsonl` 里的 `Server stderr`）与 `cst_get_messages` 输出。
- **功能请求**：说明要解决的问题与预期行为。

### 提交代码（Pull Request）

1. 分支命名：`feat/描述`、`fix/描述`、`docs/描述`。
2. 改动范围：
   - 新增 MCP 工具：见 `docs/architecture.md`「扩展点」（工具层薄封装 + controller 收敛业务）。
   - 新增 hook 约束：见 `hooks/hooks.json` 与 `docs/architecture.md`「扩展点」。
   - 修改 VBA 相关逻辑：遵循知识库 `skills/cst-expert/references/vba-rules.md` 的铁律（先查库、不盲试）；内嵌库是速查层，**CST 官方文档才是最高标准**——查不到或存疑时以官方文档为准。
3. 测试：
   - 不影响真实 CST 的路径（纯逻辑、JSON、文档）→ 通过 CI 即可。
   - 涉及真实 CST 行为 → 请在本机 CST 环境跑通 `cst_connect` + 相关工具的最小复现，并在 PR 描述中说明验证方式。
4. 提交信息：一句话概括改动（如 `feat: 新增 cst_xxx 工具`）。
5. 合并前 CI 必须全绿。

### 代码规范

- Python 3.10+；源码与文档统一 UTF-8（无 BOM）。
- 所有 `open()` 显式 `encoding="utf-8"`。
- 不引入新的第三方运行时依赖（MCP server 仅依赖 `mcp`、`fastmcp`、`pywin32`）。
- 注释与文档中英文均可，单个文件内保持一致。

### 设计约束（改动前必读）

参见 `docs/architecture.md`「关键设计决策」——尤其：

- 单实例持续操作（会话式自动化），`connect`/`open` 复用优先；
- 进程层永远复用、工程层显式新建（两层分离）；
- VBA 通道为主、官方 Python API 直调优先，`cst_execute_vba` 是带静态闸门的兜底通道；
- hooks 只提醒、不阻断；
- 断开必须优雅关闭、禁止 taskkill；
- 弹窗防御四级链（quiet_mode / watchdog / detect-dismiss / 手动）。
