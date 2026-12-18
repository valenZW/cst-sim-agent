# Changelog

All notable changes to this project are documented here, following [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/).

## English Version

### [0.2.0] - 2026-12-18

**Added**

- **VBA silent-failure detection**: `cst_execute_vba` now snapshots the CST Messages Window (`Project.get_messages()`) before and after execution, diffs the new entries, and returns `messages_checked`, `new_messages`, and — when new ERROR entries appear — `warning`, so a VBA run that failed without raising is no longer invisible. `cst_get_messages` returns normalized `[TYPE] text` lines plus `error_count`. The `post_vba` hook reminder and `vba-rules.md` point at these fields first.
- **Async parameter sweep**: `cst_parameter_sweep` configures the sweep synchronously, then runs the blocking `ParameterSweep.Start()` in a background daemon thread and returns immediately with `state: "running"` and a `job_id`; the new tool `cst_parameter_sweep_status` reports local job state (`none` / `running` / `succeeded` / `failed`, `elapsed_seconds`, `error`) without touching CST. A second sweep is rejected while one is running, and inputs are validated (finite range, `steps >= 2`, logarithmic bounds must be positive). Server now exposes 53 tools.
- **`cst_set_frequency_range`**: validates `0 < fmin < fmax` (GHz) and returns a structured result (`success`, `fmin_ghz`, `fmax_ghz`, plus `message` / `error` / message-diff fields).

**Fixed**

- **Dependencies**: added `fastmcp` to `requirements.txt` — `src/server.py` imports `FastMCP` from `fastmcp`, which the `mcp` package alone does not provide.
- **`cst_disconnect`**: the CST Design Environment PID is now read by calling `DesignEnvironment.pid()` (it is a method in the official API); `_pid_alive` treats an inconclusive `tasklist` query as "still alive".
- **`cst_get_messages`**: now reads the official `Project.get_messages()`; the previous call to the non-existent `Project.messages()` always returned an empty list.
- **Hooks**: all four hook commands run via `py -3` (Windows has no guaranteed `python` on PATH); `pre_vba` and `stop_check` deliver their reminder through `hookSpecificOutput.additionalContext` (the model previously never saw `systemMessage`); `stop_check` honours `stop_hook_active` (anti-loop) and matches CST-specific markers instead of the bare word `CST`.
- **Popup watchdog**: the window scan is scoped to the CST Design Environment process (`target_pid`); Enter is sent only after verifying the dialog owns the foreground window; `"Error"` removed from the auto-confirm keywords so error dialogs are never blindly dismissed.
- **Checkpoint version manager**: checkpoint names are validated (filesystem + git ref), re-saving a name replaces its index entry, explicit files are staged with `git add -f --`, and each checkpoint is tagged `checkpoint/<name>`; git integration activates only when the project directory is itself a git repository (no implicit `git init`), rollback opens the snapshot without touching git HEAD, and `compare` / `diff` report errors instead of silent success; the version-manager cache now follows the current project directory.
- **VBA string escaping**: user-supplied strings interpolated into VBA go through `_vba_str()` (double quotes doubled, CR/LF neutralised) to prevent VBA string breakout.
- **Tool surface**: removed the placeholder `cst_get_s_parameters` tool (always returned "not implemented"); the server now exposes 53 tools, matching the docs.
- **Startup**: a missing `cst.interface` raises an actionable `ImportError` mentioning `CST_INSTALL_DIR`; the entry-point log no longer counts `dir(mcp)` attributes.

**Changed**

- **Hooks refactored into a protocol-neutral core + swappable I/O shell**: all reminder logic now lives in `hooks/hook_core.py` (pure functions, no stdin/stdout); the Claude Code stdin/stdout JSON protocol is isolated in `hooks/claude_code.py`; `pre_vba.py` / `post_vba.py` / `post_mutate.py` / `stop_check.py` are thin entry scripts. Supporting another client's hook protocol means adding a sibling shell module — the core and the entry scripts stay unchanged. Behaviour in Claude Code is unchanged.
- **Tool docstrings**: `cst_run_simulation` / `start_solver` now state that the official `start_solver()` is asynchronous (poll `cst_is_solver_running`); `cst_execute_vba`, `cst_get_messages`, `cst_parameter_sweep` and `cst_parameter_sweep_status` document the new behaviour.
- **`post_mutate` hook**: ignores `*_status` tools, so `cst_parameter_sweep_status` no longer triggers the "save now" reminder.
- **Rebranding & host-neutral positioning**: the project display name is now **CST-sim-agent** — an electromagnetic simulation agent suite that turns CST Studio Suite into a conversational simulation assistant. README / manifest descriptions / AGENTS.md / architecture diagrams present it as an MCP-based suite usable from any MCP-capable AI client; Claude Code plugin manifests and hook wiring are documented as one ready-made host integration. Technical ids (GitHub repo slug, plugin/marketplace `name`, `cst-sim` MCP server key) stay lowercase `cst-sim-agent` / `cst-sim`; the FastMCP server display name is now `CST-sim-agent`, and the `stop_check` transcript markers also match `CST-sim-agent`.

**Docs**

- `AGENTS.md`, `docs/architecture.md`: tool count 53; documented the VBA message-window diff (`messages_checked` / `new_messages` / `warning`) and the background parameter sweep with local status polling (decision 10: blocking CST calls never hold an MCP request).
- `skills/cst-expert/references/vba-rules.md`: iron rule 4 reads `messages_checked` / `new_messages` / `warning` first, then calls `cst_get_messages` when warned or when `messages_checked=false`; "validated facts" updated for silent VBA failures.

- `SECURITY.md`: replaced the `<owner>` placeholder with the real repository owner.
- README / README_CN: dependency list includes `fastmcp`; Python range stated as 3.10–3.13 (CST 2026 library wheels end at cp313); removed the "after publishing to GitHub" marketplace note; case digests described as structured summaries.
- `docs/architecture.md`: updated to match the code (library-path resolution lives in `connection.py`, optional git integration, PID-scoped watchdog, VBA string escaping).
- `docs/verification-report.md`: appended a post-release errata note.
- Knowledge base: `vba-rules.md` (accurate statement on VBA error detection), `postproc.md` (pointer to an existing pitfalls section), `case_fingerprints.md` (fingerprint count in the header).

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

### [0.2.0] - 2026-12-18

**新增**

- **VBA 静默失败检测**：`cst_execute_vba` 执行前后各读一次 CST 消息窗口（`Project.get_messages()`）并比对新增消息，返回 `messages_checked`、`new_messages`，出现新 ERROR 时附 `warning`——不抛异常但实际失败的 VBA 不再隐形。`cst_get_messages` 输出统一的 `[类型] 文本` 行并附 `error_count`。`post_vba` hook 提醒与 `vba-rules.md` 改为优先看这些字段。
- **参数扫描异步化**：`cst_parameter_sweep` 同步配置扫描后把阻塞的 `ParameterSweep.Start()` 放进后台 daemon 线程，立即返回 `state: "running"` 与 `job_id`；新增工具 `cst_parameter_sweep_status` 只在本地查任务状态（`none` / `running` / `succeeded` / `failed`、`elapsed_seconds`、`error`），不碰 CST。已有扫描运行时拒绝重复启动；入参校验（有限范围、`steps >= 2`、对数扫描边界须为正）。server 现暴露 53 个工具。
- **`cst_set_frequency_range`**：校验 `0 < fmin < fmax`（GHz），返回结构化结果（`success`、`fmin_ghz`、`fmax_ghz`，及 `message` / `error` / 消息比对字段）。

**修复**

- **依赖**：`requirements.txt` 补上 `fastmcp`——`src/server.py` 从 `fastmcp` 导入 `FastMCP`，只装 `mcp` 无法启动。
- **`cst_disconnect`**：CST Design Environment 的 PID 改为调用 `DesignEnvironment.pid()`（官方 API 中是方法）；`_pid_alive` 在 `tasklist` 查询无结论时保守按「仍存活」处理。
- **`cst_get_messages`**：改为读取官方 `Project.get_messages()`；此前调用的 `Project.messages()` 不存在，永远返回空列表。
- **Hooks**：4 个 hook 命令统一用 `py -3` 启动（Windows 不保证 `python` 在 PATH）；`pre_vba` 与 `stop_check` 通过 `hookSpecificOutput.additionalContext` 注入提醒（此前模型看不到仅用户可见的 `systemMessage`）；`stop_check` 遵守 `stop_hook_active` 防死循环，并用 CST 专有标记替代裸 `CST` 匹配。
- **弹窗 watchdog**：窗口扫描限定在 CST Design Environment 进程（`target_pid`）；发 Enter 前确认弹窗确实在前台；自动确认关键词移除 `"Error"`，错误框不再被盲按掉。
- **checkpoint 版本管理**：校验 checkpoint 名称（文件系统 + git ref）、同名重存替换索引项、显式文件用 `git add -f --` 暂存、每个 checkpoint 打 `checkpoint/<name>` 标签；仅当工程目录本身是 git 仓库时才启用 git（不再隐式 `git init`），回滚只打开快照、不动 git HEAD，`compare` / `diff` 失败时如实报错；版本管理缓存跟随当前工程目录切换。
- **VBA 字符串转义**：拼进 VBA 的用户字符串统一经 `_vba_str()` 处理（双引号加倍、CR/LF 替换为空格），防止 VBA 字符串逃逸。
- **工具集**：移除占位工具 `cst_get_s_parameters`（永远返回 "not implemented"）；server 现暴露 53 个工具，与文档一致。
- **启动**：缺少 `cst.interface` 时抛出带 `CST_INSTALL_DIR` 指引的 `ImportError`；入口日志不再用 `dir(mcp)` 数属性。

**变更**

- **hooks 拆分为协议无关核心 + 可替换 I/O 壳**：提醒逻辑全部收进 `hooks/hook_core.py`（纯函数，不碰 stdin/stdout）；Claude Code 的 stdin/stdout JSON 协议隔离在 `hooks/claude_code.py`；`pre_vba.py` / `post_vba.py` / `post_mutate.py` / `stop_check.py` 变为薄入口脚本。接入其它客户端的 hook 协议只需新增一个同层壳模块，核心与入口脚本不动；Claude Code 下行为不变。
- **工具说明**：`cst_run_simulation` / `start_solver` 明确官方 `start_solver()` 本身是异步（轮询 `cst_is_solver_running`）；`cst_execute_vba`、`cst_get_messages`、`cst_parameter_sweep`、`cst_parameter_sweep_status` 说明改为新行为。
- **`post_mutate` hook**：忽略 `*_status` 工具，`cst_parameter_sweep_status` 不再触发「立即保存」提醒。
- **更名与宿主中立定位**：项目展示名改为 **CST-sim-agent**（电磁仿真 agent 套件，把 CST Studio Suite 变成可对话的仿真助手）。README / 清单简介 / AGENTS.md / 架构图改为「基于 MCP 的 agent 套件，可用于任意支持 MCP 的 AI 客户端」；Claude Code 插件清单与 hook 接线作为其中一种现成接入方式说明。技术标识（GitHub 仓库名、插件 / marketplace 的 `name`、`cst-sim` MCP server key）保持小写 `cst-sim-agent` / `cst-sim`；FastMCP server 展示名改为 `CST-sim-agent`，`stop_check` 的 transcript 判据也匹配 `CST-sim-agent`。

**文档**

- `AGENTS.md`、`docs/architecture.md`：工具数 53；补充 VBA 消息窗口比对（`messages_checked` / `new_messages` / `warning`）与后台参数扫描 + 本地状态轮询（决策 10：阻塞的 CST 调用不占 MCP 请求线程）。
- `skills/cst-expert/references/vba-rules.md`：铁律四改为先看 `messages_checked` / `new_messages` / `warning`，有 warning 或 `messages_checked=false` 再调 `cst_get_messages`；「已验证事实」补充 VBA 静默失败说明。

- `SECURITY.md`：`<owner>` 占位符改为真实仓库属主。
- README / README_CN：依赖清单补 `fastmcp`；Python 版本写明 3.10–3.13（CST 2026 官方库 wheel 到 cp313）；去掉「发布到 GitHub 后可用」备注；案例摘要措辞改为结构化摘要。
- `docs/architecture.md`：与代码对齐（库路径解析归 `connection.py`、可选 git 集成、PID 限定 watchdog、VBA 字符串转义）。
- `docs/verification-report.md`：追加发布后勘误说明。
- 知识库：`vba-rules.md`（如实说明 VBA 错误检测边界）、`postproc.md`（BP-015 指向实际存在的避坑条目）、`case_fingerprints.md`（头部指纹计数）。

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
