# CST-sim-agent Architecture / CST-sim-agent 架构

> This document describes the suite's code organization and key design decisions, for contributors and maintainers. For a structural overview, see README "Directory structure"; this document focuses on "how the parts cooperate" and "why it is designed this way".
> 本文档描述套件的代码组织与关键设计决策，面向贡献者与维护者。结构概览见 README「目录结构」；本文档聚焦「各部分如何协作」与「为什么这样设计」。

---

## English Version

### 1. Component overview

A single-direction call chain with three clearly separated layers:

```
MCP-capable AI client (e.g. Claude Code)
   │  MCP (stdio JSON-RPC)
   ▼
src/server.py        — MCP protocol entry: FastMCP registers 53 tools, each a thin wrapper
   │
   ▼
src/controller.py    — CSTController (facade): exposes uniform methods to the tool layer,
   │                    hides "connect CST / use the official API" details internally
   ▼
src/connection.py    — CSTConnection (lowest channel): CST process & project lifecycle
   │
   ▼
Official cst.interface (2026 Python lib) → CST COM → CST Studio Suite
```

| Module | Responsibility |
|--------|----------------|
| `server.py` | MCP entry. `FastMCP("CST-sim-agent")` + module-level singleton `ctl`; 53 `@mcp.tool` functions are all thin wrappers over the controller; static interception before `cst_execute_vba` (see decision 4); stdio transport (stdout = JSON-RPC, logs = stderr). |
| `controller.py` | Facade. Aggregates one `CSTConnection`, exposes connect / disconnect / open / save / execute_vba (diffs the CST Messages Window around each call to catch silent failures) / solver / parameter / geometry-material query / SBR / parameter sweep (blocking `Start()` runs in a background daemon thread, polled locally via `parameter_sweep_status`). |
| `connection.py` | Lifecycle. Resolves the official library path before importing `cst.interface` (`CST_INSTALL_DIR` first + auto-detect common install locations) and raises an actionable `ImportError` when the library is missing. Connect (`connect_to_any_or_new`, reuse first), open/close projects (reuse the existing DE by default), disconnect (project triage → close DE → poll to verify process exit, **check only, never kill**); 8-project-type whitelist. |
| `version_manager.py` | Three-layer versioning: operation log (JSONL) → named snapshots (`checkpoints/index.json`) → optional git integration. Git activates only when the project directory itself is a git repository (no implicit `git init`): each checkpoint is committed and tagged `checkpoint/<name>`; rollback opens the snapshot and never touches git HEAD. |
| `popup_watchdog.py` | Popup watchdog. `run_with_popup_watchdog(fn, target_pid=...)`: a daemon thread runs `fn`, the main loop enumerates top-level windows **of the target CST process**, and auto-sends Enter (="click OK") when a title matches a keyword. `_send_enter` verifies `GetForegroundWindow() == hwnd` before sending keys; default keywords exclude "Error" (error dialogs carry the only diagnostic info). |
| `popup_utils.py` | Popup detect/dismiss. ctypes + user32 enumerates CST child windows and reads titles/bodies; `dismiss_popup` clicks the first `Button` child via BM_CLICK, then falls back to SetForegroundWindow + Enter for self-drawn (Qt) dialogs — it never sends WM_CLOSE. Includes the Modeler-title guard (a 3D view is not a popup; dismiss is refused). |
| `dezip.py` | Parser for CST's `.cst` DE-ZIP container (non-standard ZIP signature); reads internal project-file content. |

Hooks and the skill are parallel constraint mechanisms (see decision 7 and the extension points).

### 2. Anatomy of one request

Using `cst_execute_vba(...)` (the most typical fallback channel):

```
① server.py receives the MCP call
② _vba_static_check(): statically intercepts operations that have dedicated tools (SaveAs/Close/parameter-type etc.); on a hit, returns an error without touching CST
③ ctl.execute_vba(): validates connection + gets model3d + snapshots Project.get_messages()
④ run_with_popup_watchdog(model.add_to_history("vba bridge", code), target_pid=<CST DE pid>)
     — add_to_history writes history (replayable), not a direct macro-engine call; popups during execution are auto-Entered by the watchdog (windows of the CST process only, foreground verified before sending keys)
⑤ re-reads Project.get_messages(), diffs against the snapshot → {"success", "message", "messages_checked", "new_messages", ["warning"]} → MCP → Agent
     — new ERROR entries set "warning" (the VBA may have failed without raising); messages_checked=false means the diff was unavailable and the caller should read cst_get_messages
```

Geometry/solver tools take the same chain; only the thin `server.py` wrapper changes to the matching method (e.g. `cst_create_brick` → `ctl` → inline VBA block → the same `execute_vba` channel).

### 3. Key design decisions

1. **Single persistent session (session-style automation)**: `ctl` is a module-level singleton; the entire server lifetime holds one CST connection; `connect` / `open` always reuse first. The alternative (a new instance per operation) causes instance buildup, file-lock conflicts, and indeterminate COM routing.
2. **Process/project two-layer separation**: `cst_create_project` only creates a blank project in the current process, never disconnects and restarts; whether to create is decided solely by the explicit parameter `new_project`, never by on-the-fly state (avoids a second call accidentally reusing an old project with stale geometry).
3. **Channel selection: VBA primary, official Python API auxiliary**: there are two channels for operating CST — the official Python API (`cst.interface` direct calls) and VBA strings (`execute_vba` → `add_to_history`). Decision rule in one sentence: **use the official API when it can reliably do it directly; otherwise use VBA**.
   - **VBA is the workhorse** (modeling primitives, materials, ports, SBR config, STEP import, frequency setting, etc.): ① broadest coverage — nearly every CST UI operation has a VBA command (the 8-domain syntax library is the evidence), whereas the official Python library is incomplete and version-shifty (2024→2026 changed a lot); VBA commands are relatively stable; ② writable history — VBA enters the modeling history via `add_to_history`, is replayable/undoable and identical to manual GUI operations, while some Python direct calls leave no history trace and can't be replayed in the GUI; ③ the knowledge base is VBA-first — official docs and examples document VBA most completely, so the agent looks it up and uses it directly.
   - **Official Python API is the precision channel** (parameter read/write, solver control, status query, parameter sweep, history rebuild): officially and reliably wrapped, and VBA can't see simulation tasks in the history context. (`start_solver()` is asynchronous; `ParameterSweep.Start()` blocks, so the sweep runs in a background thread — see decision 10.)
   - **VBA risks & countermeasures**:

   | Risk | Mechanized countermeasure | Effect |
   |------|---------------------------|--------|
   | **Phantom methods**: VBA is interpreted with no compile-time check; a wrong method/argument raises `(10091)` at runtime, or even fails silently (wrote but didn't take effect) | 8-domain `vba_syntax` knowledge base + `pre_vba`/`post_vba` hooks ("check the library before writing; writing from memory = violation") + `_vba_static_check` static interception | most phantom methods eliminated at the source; look it up and use it, no trial-and-error |
   | **Silent failure**: VBA errors aren't thrown directly; you must read the CST message window | `execute_vba` snapshots `Project.get_messages()` before/after each call and returns `new_messages` (+ `warning` on new ERROR entries); `post_vba` hook tells the caller to inspect those fields and call `cst_get_messages` when warned | silent failures surface in the tool result itself |
   | **Modal popup blocks COM**: a confirmation dialog during execution hangs the call | four-tier popup defense (decision 6) | long tasks don't hang; popups handled automatically |
   | **Illegal commands pollute history**: e.g. `RebuildAll` breaks replay; History update fails | official API direct call (`full_history_rebuild`) + static interception of RebuildAll | clean, replayable history |
   | **History context can't see simulation tasks**: parameters/sweeps via VBA always fail | official API direct call (`MakeSureParameterExists` / `ParameterSweep` RemoteObject) | reliable parameterization and sweeping |

4. **`cst_execute_vba` is a fallback channel, and it has a static gate**: wrapped operations (modeling/material/port/solver/save/parameter) always go through dedicated tools; raw VBA is only for unwrapped operations; `execute_vba` statically intercepts `SaveAs`/`Close`/`FileCopy`/`Kill`/parameter-type keywords and points to the dedicated tools (Close uses a precise regex that passes file-I/O `Close #n` and object `.Close`).
5. **Official API direct call takes precedence over VBA (prevents misuse in the other direction)**: when the official API is reliably wrapped (parameter read/write, solver control, parameter sweep, history rebuild), it must be used instead of routing everything through `execute_vba` for convenience — those operations can't see simulation tasks in the `add_to_history` context, and the VBA version always fails. Complements decision 3: decision 3 explains why VBA is the workhorse; this rule says "when an official API exists, you must use it".
6. **Four-tier popup defense**: ① `set_quiet_mode(True)` on connect suppresses modals → ② long operations use `popup_watchdog` to auto-Enter known confirmation dialogs → ③ `cst_detect_popups` / `cst_dismiss_popup` detect and dismiss surviving popups (read content first, then decide; windows titled "Modeler" are 3D views, not popups — dismiss is refused) → ④ manual. Implementation & portability: ②③ are pure Win32 API (ctypes + user32.dll), zero third-party dependencies, Windows-generic; version-sensitive points — the window-class whitelist assumes MFC dialog classes (Qt popups are missed and can't be programmatically closed), title keywords are English, and the quiet_mode interface drifts across CST versions; the four-tier redundancy tolerates failures, with downstream fallback and a manual channel.
7. **Hooks only remind, never block**: all hooks inject prompt text only (systemMessage / additionalContext), returning no `permissionDecision`. The iron rule is "check the library first, don't blind-try", not "forbid operations"; blocking would break the agent's freedom and debugging ability.
8. **Disconnect must be graceful; taskkill is forbidden**: `disconnect` first triages projects (save valuable ones, close temporary ones directly), then closes the DE, then polls to verify the process pid has exited — check only, never kill; taskkill would kill the MCP server as collateral.
9. **Explicit UTF-8 text I/O**: every `open()` passes an explicit `encoding="utf-8"`, avoiding Windows-default GBK read/write mismatches; the source itself is all UTF-8 without BOM.
10. **No blocking CST call holds an MCP request**: the client times out on long tool calls, so any CST call that blocks for minutes-to-hours must leave the request thread. `Model3D.start_solver()` is already asynchronous — `cst_run_simulation` returns once submitted and the caller polls `cst_is_solver_running`. `ParameterSweep.Start()`, by contrast, blocks until the whole sweep finishes, so `cst_parameter_sweep` configures the sweep synchronously and runs `Start()` in a daemon thread, returning at once with `state: "running"` and a `job_id`. `cst_parameter_sweep_status` is a purely local lookup (no CST RPC, never blocks) and a second sweep is rejected while one is running. A live probe confirmed the CST bridge serves concurrent RPCs from other threads while `Start()` is blocked, so other tools keep working during a sweep.

### 4. Extension points

**Add a new MCP tool**:

1. Add `@mcp.tool def cst_xxx(...) -> Dict[str, Any]` in `server.py` (thin wrapper);
2. Put business logic in `controller.py` (keep the tool layer thin);
3. If it writes VBA, inline the VBA block, wrap every user-supplied string interpolated into a VBA string literal with `_vba_str()`, and check whether it should enter `_VBA_STATIC_BLOCK` or the `post_mutate.py` whitelist;
4. If it's a critical operation (mutates model/project), confirm it hits the save whitelist in `post_mutate.py`.

**Add a new hook constraint**: declare the event + matcher in `hooks/hooks.json`, put the protocol-neutral logic in `hooks/hook_core.py` (pure functions: event arguments → reminder text), and add a thin entry script in `hooks/` that calls the Claude Code shell (`hooks/claude_code.py`: read stdin JSON → call the core → output `{"systemMessage": ..., "hookSpecificOutput": {"hookEventName": ..., "additionalContext": ...}}` → `exit 0`; remind only, never block). Supporting another client's hook protocol means adding a sibling shell module that maps that client's payload to `hook_core` — the core and the entry scripts stay unchanged.

### 5. External relationships (data-flow view)

```
MCP-capable client (e.g. Claude Code plugin sandbox)
  ├─ MCP stdio → src/server.py (launched by `py -3` when the host starts the server)
  ├─ hooks     → hooks/*.py (events: PreToolUse / PostToolUse / Stop; remind only)
  └─ skill     → skills/cst-expert/ (knowledge base: read on demand by the agent)
CST Studio Suite (separate process, connected via COM)
```

- The suite and CST are two separate processes: the MCP server communicates with CST via the official `cst.interface` → COM;
- The knowledge base lives inside the suite (`skills/cst-expert/references/`), no out-of-suite path dependencies;
- In the Claude Code plugin packaging, hooks locate scripts via `${CLAUDE_PLUGIN_ROOT}`, so the plugin directory can be placed anywhere.

### 6. Future evolution roadmap

> Guiding principle: **let the host harness's (e.g. Claude Code's) capability boundary decide the suite's evolution boundary**. Capabilities the harness natively provides (long context, prompt caching, on-demand Read, subagents, hooks, skills, session-level memory) are not rebuilt; the suite only builds its own mechanism where a harness capability becomes a bottleneck. Every item below marks its "trigger scenario" — do it when reached, don't stack technology early.

#### 6.1 Structured knowledge base (near-term, low cost)

- **Now**: the knowledge base is free-form markdown (8-domain syntax library, 158-example index, 35 structured case summaries, experience list); the agent relies on a directory index + its own judgment to decide what to read.
- **Trigger**: experience entries grow until "the index itself doesn't fit in context" (hundreds of entries), or the same entry needs to distinguish applicable CST versions.
- **Action**: add frontmatter metadata to every knowledge entry (domain / scenario / applicable CST version / keywords) and maintain a structured index (JSON); `pre_vba` / lookup flows can filter precisely by metadata.
- **Why before RAG**: zero infrastructure, explainable, no recall or hallucination risk; this step is the natural prelude to 6.2.

#### 6.2 When to introduce RAG (mid/long-term, and restrained)

A typical agent host's (e.g. Claude Code's) long context + prompt caching + on-demand Read already covers most "library big enough, readable" scenarios — **at most scales, reading the static library directly beats RAG**. RAG is not the default option; it brings three ongoing costs (embedding model, vector store, update pipeline) plus recall-relevance and hallucination-amplification risk. Only introduce it when any of these appears:

| Trigger scenario | Rationale |
|------------------|-----------|
| **Library size exceeds context capacity** | experience accumulates to thousands of entries from multi-user contributions; even the "full index" can't fit context |
| **Semantic recall instead of exact match** | users ask "something like my conformal antenna problem" — not keyword hits but vector recall of structural/physical similarity |
| **Knowledge source exceeds plugin-controlled scope** | want the full CST official docs (tens of GB of Online Help) + community experience as a knowledge source; static embedding impossible |
| **Multi-user distributed accumulation** | experience consolidated by a community; needs a centralized index and update pipeline |

- **Evolution shape**: RAG as a **retrieval layer**, not an "answer layer" — retrieve first, inject the hit knowledge blocks into context, then let the LLM reason. **Complementary, not a replacement**, to the current "static library + lookup": the static library keeps the 80% high-frequency operations written correctly in one shot; RAG only covers the long tail.
- **Cheap first**: at moderate data sizes, use a subagent as a "retrieval agent" (index + keywords + coarse vector filtering) without a standalone vector store; add standalone infrastructure only when size truly exceeds the limit.

#### 6.3 Simulation semantic memory (mid/long-term)

- **Now**: checkpoints record "geometry / parameters / versions", but not "why this simulation was done, what the conclusion was" (see version_manager's three layers next to the decisions).
- **Trigger**: continuing the same project across multiple sessions (need to recall the last intent), or cross-project horizontal comparison (parameter ↔ conclusion ↔ evidence correspondence).
- **Action**: structure "simulation intent + parameter set + conclusion + evidence files" into a semantic summary for each checkpoint, traceable and reproducible across sessions. The landing point can cooperate with the harness's project-memory mechanism instead of a separate store.

#### 6.4 Self-evolution from "remind" to "auto-validate and consolidate" (near-term priority)

- **Now**: `stop_check` only reminds (decision 7: hooks don't block); consolidation quality depends on agent judgment.
- **Trigger**: the most likely real bottleneck today — the same domain / same error code recurs, yet consolidation still depends on human (or agent) conscientiousness.
- **Action**: detect "the same domain / same error code (e.g. `(10091)`) recurring across sessions" → semi-automatically generate pitfall entries (with human review); consolidate validated multi-step operation sequences into reusable recipes (tool-combination templates).
- **Judgment**: on priority order, **this item + 6.1 are likely earlier than 6.2** — because the current bottleneck is not "too much knowledge to read", but "consolidation quality depends on self-discipline".

#### 6.5 Live regression testing (CI from static to behavioral)

- **Now**: CI only runs `py_compile` + JSON validation (`.github/workflows/ci.yml`); real behavior relies on blind acceptance.
- **Trigger**: the toolset grows to the point where changing one tool can silently break another.
- **Action**: build "golden cases" for critical tools (fixed CST version + fixed operation sequence + result assertions), run smoke tests on a CST-equipped runner; keep the CI static layer as-is.

#### 6.6 Multi-agent collaboration pipeline (long-term)

- **Now**: a single agent serially completes modeling → solving → analysis.
- **Trigger**: large parameter sweeps, heavy result-interpretation tasks, need for parallel throughput.
- **Action**: the main agent splits tasks (modeling / sweep / interpretation subagents), using 6.3's semantic memory as shared context.
- **Boundary**: CST is a single-instance COM; the same project can't be written in parallel; the parallel window is in "different projects in parallel" and "result interpretation in parallel" — modeling/solving stay serial.

---

## 中文版

### 一、组件全景

整体是一条单向调用链，三层明确分离：

```
MCP 客户端（如 Claude Code）
   │  MCP（stdio JSON-RPC）
   ▼
src/server.py        —— MCP 协议入口：FastMCP 注册 53 个工具，每个是薄封装
   │
   ▼
src/controller.py    —— CSTController（门面层 Facade）：对工具层暴露统一方法，
   │                    把「连 CST / 用官方 API」的细节收敛在内部
   ▼
src/connection.py    —— CSTConnection（最底层通道）：CST 进程与工程生命周期
   │
   ▼
官方 cst.interface（2026 Python 库）→ CST COM → CST Studio Suite
```

| 模块 | 职责 |
|------|------|
| `server.py` | MCP 入口。`FastMCP("CST-sim-agent")` + 全局单例 `ctl`；53 个 `@mcp.tool` 全是对 controller 的薄封装；`cst_execute_vba` 前做静态拦截（见决策 4）；stdio 传输（stdout 走 JSON-RPC，日志走 stderr） |
| `controller.py` | 门面层。聚合一个 `CSTConnection`，暴露 connect / disconnect / open / save / execute_vba（执行前后比对 CST 消息窗口，捕获静默失败）/ 求解器 / 参数 / 几何材料查询 / SBR / 参数扫描（阻塞的 `Start()` 放后台 daemon 线程，`parameter_sweep_status` 本地轮询）等统一方法 |
| `connection.py` | 生命周期层。在 `import cst.interface` 之前解析官方库路径（`CST_INSTALL_DIR` 优先 + 自动探测常见安装位置），库缺失时抛出带指引的 `ImportError`。连接（`connect_to_any_or_new` 复用优先）、打开/关闭工程（默认复用已有 DE）、断开（工程分流处置 → 关 DE → 轮询验证进程退出，**只查不杀**）；8 种工程类型白名单 |
| `version_manager.py` | 版本管理三层：操作日志（JSONL）→ 命名快照（checkpoints/index.json）→ 可选 git 集成。仅当工程目录本身是 git 仓库时才启用 git（不隐式 `git init`）：每个 checkpoint 提交并打 `checkpoint/<name>` 标签；回滚只打开快照，不动 git HEAD |
| `popup_watchdog.py` | 弹窗看门狗。`run_with_popup_watchdog(fn, target_pid=...)`：daemon 线程跑 fn，主循环只枚举**目标 CST 进程**的顶层窗口，标题命中关键词自动发 Enter（= 点确认按钮）。`_send_enter` 发键前校验 `GetForegroundWindow() == hwnd`；默认关键词不含 "Error"（错误框承载唯一诊断信息） |
| `popup_utils.py` | 弹窗检测/关闭。ctypes + user32 枚举 CST 子窗口读标题/正文；`dismiss_popup` 先用 BM_CLICK 点第一个 `Button` 子控件，自绘（Qt）弹窗回退到 SetForegroundWindow + Enter，从不发 WM_CLOSE。含 Modeler 标题防御（3D 视图非弹窗，拒绝 dismiss） |
| `dezip.py` | `.cst` DE-ZIP 容器解析器（非标准 ZIP 签名），读取工程文件内部内容 |

hooks 与 skill 是平行的约束机制（见决策 7、扩展点）。

### 二、一次请求的完整链路

以 `cst_execute_vba(...)` 为例（最典型的兜底通道）：

```
① server.py 收到 MCP 调用
② _vba_static_check()：静态拦截命中专用工具的操作（SaveAs/Close/参数类等），命中即返回错误，不碰 CST
③ ctl.execute_vba()：校验连接 + 取 model3d + 快照 Project.get_messages()
④ run_with_popup_watchdog(model.add_to_history("vba bridge", code), target_pid=<CST DE pid>)
     —— add_to_history 是写历史（可回放），非直调宏引擎；执行期间弹窗由 watchdog 自动 Enter（只处理 CST 进程的窗口，发键前校验前台）
⑤ 再读一次 Project.get_messages()，与快照比对 → {"success", "message", "messages_checked", "new_messages", ["warning"]} → MCP → Agent
     —— 新增 ERROR 会附 "warning"（VBA 可能未抛异常却已失败）；messages_checked=false 表示比对不可用，调用方应自行调 cst_get_messages
```

几何/求解工具走同一条链，只是 `server.py` 的薄封装换成对应方法（如 `cst_create_brick` → `ctl` → 内联 VBA 块 → 同一 `execute_vba` 通道）。

### 三、关键设计决策

1. **单实例持续操作（会话式自动化）**：`ctl` 是模块级全局单例，整个 server 生命周期只持有一个 CST 连接；`connect` / `open` 一律复用优先。替代方案（每次操作新建实例）会导致实例堆积、文件锁冲突、COM 路由不确定。
2. **进程层永远复用、工程层显式新建（两层分离）**：`cst_create_project` 只在当前进程里新建空白工程，绝不 disconnect 重启；是否新建只由显式参数 `new_project` 决定，不看现场状态（避免二次调用误复用旧工程、残留旧几何）。
3. **通道选型：VBA 为主、官方 Python API 为辅**：操作 CST 有两条通道——官方 Python API（`cst.interface` 直调）与 VBA 字符串（`execute_vba` → `add_to_history`）。决策规则一句话：**能用官方 API 可靠直调 → 直调；否则 → VBA**。
   - **VBA 是操作主力**（建模原语、材料、端口、SBR 配置、STEP 导入、频率设置等）：① 覆盖面最全——CST 几乎所有 UI 操作都有对应 VBA 命令（知识库 8 域语法库即是佐证），官方 Python 库覆盖不全且接口随版本漂移（2024→2026 多有变化），VBA 命令相对稳定；② 可写历史——VBA 经 `add_to_history` 进入建模历史，可回放、可撤销、与 GUI 手工操作完全一致，部分 Python 直调不在历史留痕、工程在 GUI 中不可回放；③ 知识库以 VBA 为主——官方文档与案例库对 VBA 记录最完整，agent 查库即用。
   - **官方 Python API 是精确通道**（参数读写、求解控制、状态查询、参数扫描、历史重建）：官方已可靠封装、且 VBA 在历史上下文读不到仿真任务的操作。（`start_solver()` 本身异步；`ParameterSweep.Start()` 阻塞，故扫描在后台线程跑——见决策 10。）
   - **VBA 风险与对策**：

   | VBA 通道的风险 | 机制化对策 | 效果 |
   |----------------|-----------|------|
   | **幽灵方法**：VBA 解释执行、无编译期检查，方法名/参数写错运行时报 `(10091)`，甚至静默失败（写了没生效） | 知识库 8 域 vba_syntax + `pre_vba`/`post_vba` hook「写前查库、凭记忆写 = 违规」+ `_vba_static_check` 静态拦截 | 从源头消灭大部分幽灵方法；查库即用，不靠试错 |
   | **静默失败**：VBA 执行后错误不直接抛，要读 CST 消息窗口 | `execute_vba` 执行前后快照 `Project.get_messages()` 并比对，返回 `new_messages`（新增 ERROR 附 `warning`）；`post_vba` hook 提示先看这些字段，有 warning 再调 `cst_get_messages` | 静默失败在工具返回里直接暴露 |
   | **模态弹窗阻塞 COM**：执行中 CST 弹确认框会挂起调用、卡死等待 | 弹窗防御四级链（见决策 6） | 长任务不卡死，弹窗自动处理 |
   | **非合法命令污染历史**：如 `RebuildAll` 写入历史后重放报错、History update 失败 | 官方 API 直调（`full_history_rebuild`）+ 静态拦截 RebuildAll | 历史干净、可回放 |
   | **历史上下文读不到仿真任务**：参数/扫描走 VBA 必失败 | 官方 API 直调（`MakeSureParameterExists` / `ParameterSweep` RemoteObject） | 参数化与扫描可靠 |

4. **`cst_execute_vba` 是兜底通道，且有静态闸门**：已封装的操作（建模/材料/端口/求解/保存/参数）一律走专用工具，裸 VBA 仅用于未封装操作；`execute_vba` 前静态拦截 `SaveAs`/`Close`/`FileCopy`/`Kill`/参数类等关键词并提示专用工具（Close 用精确正则，放行文件 I/O 的 `Close #n` 与对象 `.Close`）。
5. **官方 API 直调优先于 VBA（防止反方向误用）**：当官方已可靠封装时（参数读写、求解控制、参数扫描、历史重建），必须走官方 API 而非图省事全走 `execute_vba`——这些操作在 `add_to_history` 的历史上下文读不到仿真任务，VBA 版必失败。与决策 3 互补：决策 3 解释主力为什么是 VBA，本条约束「有官方 API 时必须用它」。
6. **弹窗防御四级链**：① 连接时 `set_quiet_mode(True)` 抑制模态框 → ② 长操作用 `popup_watchdog` 自动 Enter 已知确认框 → ③ `cst_detect_popups` / `cst_dismiss_popup` 检测并关闭漏网弹窗（先读内容再决定，标题含 Modeler 的是 3D 视图非弹窗，拒绝 dismiss）→ ④ 用户手动。实现与可移植性：②③ 为纯 Win32 API（ctypes + user32.dll），零第三方依赖、Windows 通用；版本敏感点——窗口类名白名单假设 MFC 对话框类（Qt 弹窗漏检且无法程序化关闭）、标题关键词为英文、quiet_mode 接口随 CST 版本漂移；四级链冗余容错，单级失效有下游兜底与手动通道。
7. **hooks 只提醒、不阻断**：所有 hook 只注入提示文本（systemMessage / additionalContext），不返回 `permissionDecision`。铁律是「先查库、不盲试」，不是「禁止操作」；阻断会破坏 agent 的自由度与调试能力。
8. **断开必须优雅关闭，禁止 taskkill**：`disconnect` 先对工程分流处置（有价值工程保存、临时工程直接关），再关 DE，最后轮询验证进程 pid 已退出——只查不杀，taskkill 会连坐杀死 MCP server。
9. **文本 I/O 显式 UTF-8**：所有 `open()` 显式 `encoding="utf-8"`，避免 Windows 默认 GBK 编码导致读写不一致；源码本身全部 UTF-8 无 BOM。
10. **阻塞的 CST 调用不占着 MCP 请求线程**：客户端会对长时间工具调用超时，凡可能阻塞数分钟到数小时的 CST 调用都必须离开请求线程。`Model3D.start_solver()` 本身异步——`cst_run_simulation` 提交后即返回，调用方轮询 `cst_is_solver_running`。`ParameterSweep.Start()` 则阻塞到整个扫描结束，因此 `cst_parameter_sweep` 同步完成扫描配置后把 `Start()` 放进 daemon 线程，立即返回 `state: "running"` 与 `job_id`；`cst_parameter_sweep_status` 纯本地查询（不发 CST RPC、不阻塞），已有扫描运行时拒绝再启动。实测在 `Start()` 阻塞期间 CST 桥仍可从其它线程并发 RPC，扫描期间其余工具照常可用。

### 四、扩展点

**加一个新 MCP 工具**：

1. 在 `server.py` 加 `@mcp.tool def cst_xxx(...) -> Dict[str, Any]`（薄封装）；
2. 业务逻辑放 `controller.py`（保持工具层薄）；
3. 若涉及写 VBA，vba 块内联，拼进 VBA 字符串字面量的用户输入一律经 `_vba_str()` 转义，并检查是否应进 `_VBA_STATIC_BLOCK` 或 `post_mutate.py` 白名单；
4. 若属关键操作（会改动模型/工程），确认命中 `post_mutate.py` 的保存白名单。

**加一个新 hook 约束**：在 `hooks/hooks.json` 声明事件 + matcher，协议无关逻辑放 `hooks/hook_core.py`（纯函数：事件参数 → 提醒文本），`hooks/` 下加薄入口脚本调用 Claude Code 壳（`hooks/claude_code.py`：读 stdin JSON → 调核心 → 输出 `{"systemMessage": ..., "hookSpecificOutput": {"hookEventName": ..., "additionalContext": ...}}` → `exit 0`，只提醒不阻断）。接入其它客户端的 hook 协议只需新增一个同层壳模块，把该客户端的事件载荷映射到 `hook_core`——核心与入口脚本不动。

### 五、外部关系（数据流视角）

```
MCP 客户端（如 Claude Code 插件沙箱）
  ├─ MCP stdio → src/server.py（宿主启动时由 `py -3` 拉起）
  ├─ hooks     → hooks/*.py（事件触发：PreToolUse / PostToolUse / Stop，只提醒）
  └─ skill     → skills/cst-expert/（知识库：agent 按需 Read）
CST Studio Suite（独立进程，通过 COM 连接）
```

- 套件与 CST 是两个独立进程：MCP server 通过官方 `cst.interface` → COM 与 CST 通信；
- 知识库在套件内（`skills/cst-expert/references/`），无套件外路径依赖；
- Claude Code 插件封装下 hooks 用 `${CLAUDE_PLUGIN_ROOT}` 定位脚本，插件目录可任意放置。

### 六、未来演进路线

> 演进总原则：**让宿主 harness（如 Claude Code）的能力边界决定套件的演进边界**。harness 已原生提供的能力（长上下文、prompt caching、按需 Read、subagent、hooks、skills、会话级记忆）不重复自造；只在 harness 能力出现瓶颈的环节，套件才需要自建机制。本节的每一条都标注「触发场景」，达到才做，不提前堆技术。

#### 6.1 知识库结构化（近期、低成本）

- **现状**：知识库为自由 markdown（8 域语法库、158 案例索引、35 例结构化案例摘要、经验清单），agent 靠目录索引 + 自身判断决定读什么。
- **触发场景**：经验条目增长到「索引本身读不完」（数百条量级），或跨多版本 CST 后同一条目需要区分适用版本。
- **演进动作**：为每条知识加 frontmatter 元数据（域 / 场景 / 适用 CST 版本 / 关键词），并维护结构化索引（JSON）。`pre_vba` / 查库流程可按元数据精确过滤。
- **为什么先于 RAG**：零基础设施、可解释、无召回与幻觉风险；这一步是 6.2 的自然前奏。

#### 6.2 RAG 的引入时机（中远期、且克制）

宿主（如 Claude Code）的长上下文 + prompt caching + 按需 Read 已经覆盖了「库足够大、读得动」的大部分场景——**在绝大多数规模下，直接读静态库优于 RAG**。RAG 不是默认选项，它带来三套持续成本（embedding 模型、向量库、更新管线）+ 召回相关性与幻觉放大的风险。只有出现以下任一场景才值得引入：

| 触发场景 | 判断依据 |
|---------|---------|
| **库规模超出上下文承载** | 经验累积到数千条、且为多用户贡献，连「全量索引」都放不进上下文 |
| **需要语义召回而非精确匹配** | 用户问「类似我的共形天线的问题」，不是关键词命中，而是结构/物理相似性的向量召回 |
| **知识源超出套件可控范围** | 要把完整 CST 官方文档（数十 GB Online Help）+ 社区经验纳为知识源，静态内嵌不可能 |
| **多用户分布式累积** | 经验由社区多人沉淀，需要中心化索引与更新管线 |

- **演进形态**：RAG 作为**检索层**而非「回答层」——先检索，把命中的知识块注入上下文，再由 LLM 推理。与当前「静态库 + 查库」**互补而非替代**：静态库保持 80% 高频操作一次写对，RAG 只覆盖长尾。
- **低配先行**：数据量中等时，用 subagent 扮演「检索 agent」（读索引 + 关键词 + 向量粗筛），不引入独立向量库；真正规模超标后再上独立基础设施。

#### 6.3 仿真语义记忆（中远期）

- **现状**：checkpoint 记录「几何 / 参数 / 版本」，但不记录「为什么做这个仿真、结论是什么」（见决策旁 version_manager 三层）。
- **触发场景**：同一工程跨多轮会话继续（需回忆上次意图），或跨工程横向对比（参数↔结论↔证据对应关系）。
- **演进动作**：把「仿真意图 + 参数集 + 结论 + 证据文件」结构化为每个 checkpoint 的语义摘要，跨会话可追溯、可复现。落点可与 harness 的项目记忆机制协同，而非另起存储。

#### 6.4 自进化从「提醒」到「自动验证沉淀」（近期优先）

- **现状**：`stop_check` 只提醒（决策 7：hooks 不阻断），沉淀质量依赖 agent 判断。
- **触发场景**：当前最可能的真实瓶颈——同域 / 同报错码反复出现，而沉淀仍靠人（或 agent）自觉。
- **演进动作**：检测「同一域 / 同一报错码（如 `(10091)`）在多次会话重复」→ 半自动生成避坑条目（保留人工审阅）；把已验证的多步操作序列沉淀为可复用 recipe（工具组合模板）。
- **判断**：演进优先序上，**这一条 + 6.1 大概率早于 6.2**——因为当前瓶颈不在「知识太多读不完」，而在「沉淀质量依赖自律」。

#### 6.5 真机回归测试（CI 从静态到行为）

- **现状**：CI 仅 `py_compile` + JSON 校验（`.github/workflows/ci.yml`）；真机行为靠盲测。
- **触发场景**：工具集扩大到改一个工具可能悄悄破坏另一个。
- **演进动作**：为关键工具建「黄金用例」（固定 CST 版本 + 固定操作序列 + 结果断言），在带 CST 的 runner 上跑冒烟测试；CI 静态层保持现状不变。

#### 6.6 多 agent 协作流水线（远期）

- **现状**：单 agent 串行完成建模 → 求解 → 分析。
- **触发场景**：参数扫描规模大、结果解读任务重、需要并行吞吐。
- **演进动作**：主 agent 拆分任务（建模 / 扫描 / 解读子 agent），以 6.3 的语义记忆作为协同上下文。
- **边界**：CST 是单实例 COM，同一工程无法并行写；并行窗口在「不同工程并行」与「结果解读并行」，建模/求解仍串行。
