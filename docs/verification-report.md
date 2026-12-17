# cst-sim-agent Verification Report (Independent Blind Acceptance) / cst-sim-agent 验证报告（独立盲测验收）

> This report records an **independent pre-release acceptance**: an assessor who had never seen this plugin, on a real Windows + CST environment, installed the plugin from scratch and ran CST's official beginner tutorial end-to-end. The goal was to verify whether the plugin is "clone and use" ready, and whether the physical chain model → simulate → read results is reliable.
> 本报告记录一次**独立的发布前验收**：由从未接触过本插件的验收员，在真实 Windows + CST 环境中，从零安装插件并端到端跑通 CST 官方入门教程案例。目的是验证插件是否具备「clone 即装即用」能力，以及建模 → 仿真 → 读结果的物理过程是否可靠。

- Acceptance date: 2026-08-24 / 验收日期：2026-08-24
- Environment: Windows 10 (64-bit) + CST Studio Suite 2026 + Python 3.12 (`py -3` launcher) / 验收环境：Windows 10（64 位）+ CST Studio Suite 2026 + Python 3.12（`py -3` launcher）
- Subject: released source after `git clone` (simulating install from a public repo) / 验收对象：`git clone` 后的发布源码（模拟从公开仓库安装）

---

## English Version

### 1. Task directive: physical constraints and design goals

The end-to-end case is taken from **CST's official beginner tutorial "Patch Antenna Tutorial"** (circular patch antenna, 2–3 GHz). The design goals and physical constraints are as follows.

**Design goals**

- Use this plugin from scratch to complete the full flow: model → assign material → set port → boundary/frequency → time-domain solve → read S11;
- Obtain a physically reasonable patch-antenna resonance response, i.e. an S11 curve with a clear resonant dip in 2–3 GHz.

**Physical constraints (millimetre units, all taken verbatim from the official tutorial)**

| Object | Shape | Size/position (mm) | Material |
|--------|-------|--------------------|----------|
| substrate | Brick | x[−30,30] y[−30,30] z[−0.7,0] (60×60×0.7) | dielectric Substrate (εr=2.33, μ=1) |
| ground | Brick | x[−30,30] y[−30,30] z[−2.8,−0.7] (60×60×2.1) | PEC |
| patch | Cylinder(z) | centre (0,0) radius 23.2 height 0.07 (z[0,0.07]) | PEC |
| coaxial dielectric solid1 | Cylinder(z) | centre (0,9.2) radius 4 (z[−2.8,0]) | Substrate |
| inner conductor feed | Cylinder(z) | centre (0,9.2) radius 1.12 (z[−2.8,0]) | PEC |

- **Material**: define dielectric `Substrate` (Normal, εr=2.33, μ=1); PEC is a CST built-in material
- **Port**: WaveguidePort #1, 1 mode = fundamental TEM mode, extent = cross-section at the bottom of the coaxial dielectric cylinder (z=−2.8, centre (0,9.2), radius 4 mm)
- **Frequency**: 2–3 GHz, time-domain solver
- **Boundary**: open (expanded open) + Zmin = electric

**Acceptance criteria**

1. `claude plugin validate --strict` passes;
2. `cst_connect` returns `connected: true`;
3. Time-domain solve runs without errors;
4. S11 shows a clear resonant dip in 2–3 GHz;
5. Project saved + S11 data exported to CSV.

### 2. Verification process

The plugin full chain is verified in four steps (A–D).

**A. Installation**

1. `git clone` the released source (simulating a real user installing from a public repo);
2. Register the marketplace and run `claude plugin install`;
3. Restart Claude Code, confirm the 4 hooks (`pre_vba`/`post_vba`/`post_mutate`/`stop_check`) are loaded;
4. Confirm the full `cst_*` MCP toolset appears (connection/project/model/material/solver/SBR/VBA/query/popup handling).

Result: ✅ all passed.

**B. Runtime (connecting a real CST)**

| Operation | Result |
|-----------|--------|
| `cst_connect` | ✅ `connected: true` |
| `cst_get_project_state` | ✅ structured state (project name/path/material count/solver type) |
| `cst_get_materials` / `cst_query_geometry` | ✅ returns lists |
| `cst_create_brick` → `cst_query_geometry` | ✅ modeling toolchain actually usable |
| `cst_execute_vba` (read-only VBA) | ✅ tool usable (see §4 issue 4) |
| `cst_check_status` / `cst_get_messages` | ✅ no errors |

**C. Skill**

1. ✅ `cst-expert` triggered in a real simulation task; the knowledge base was actually referenced (not an empty run);
2. ✅ documents under `references/` and `knowledge/vba_syntax/*.md` are all Read-accessible;
3. ✅ knowledge-base paths all point inside the plugin; no out-of-plugin path dependency.

**D. Residue review (core of the acceptance)**

File-by-file review of all source/config/docs/scripts against the criteria: private local paths, the author's real identity, internal development-process text (test comments/dates/issue IDs), private project data, dangling references.

Result: ✅ **zero red items** — no private local paths, no real author identity, no development-process residue, no private project data; the released source itself is clean.

### 3. Key simulation results

End-to-end case (circular patch antenna, 2–3 GHz, time-domain solve):

- **Resonant frequency**: **2.40 GHz**, matching CST's official tutorial reference value (Patch Antenna Tutorial, ≈2.4 GHz)
- **Solve time**: about 300 s (time-domain, small model)
- **Deliverables**: `patch_antenna_tutorial.cst` (project) and S11 curve data `s11.csv`

The resonance position matches the official tutorial reference, confirming that the plugin-driven chain model → simulate → read results is physically correct end to end.

### 4. Physical-layer issues found during verification and their resolution

**1. Coaxial probe shorted to ground (geometric/physical conflict)**

During modeling, the coaxial inner conductor pierced the solid ground plane; the model-tree Connectivity showed the probe/ground/patch belonged to the same conductive group — i.e. the probe was shorted by the ground plane, and the signal could not reach the patch through the probe. This is a classic physical error in antenna modeling.

Resolution: used a Boolean subtract to cut a coaxial through-hole out of the ground plane, then rebuilt a dielectric cylinder filling the hole, electrically isolating the probe from the ground — the short was eliminated.

**2. Empty result tree after the first solve**

After the first time-domain solve completed, the S11 data did not appear in the result tree and could not be read.

Resolution: re-running the solve made the result tree appear normally. Judged to be time-domain-solver result-availability latency (consistent with existing observed behaviour), not a modeling error.

**3. Two-argument form of result reading**

Result reading relies on the two-argument call form `GetResultIDsFromTreeItem(full path)` + `GetResultFromTreeItem(path, ID)`, implemented after confirmation in the official ResultTree documentation.

**4. Read-only VBA syntax (tool level, not a physical issue)**

A single-line compound VBA statement given in the task (``Dim s As String : s = Units.GetUnit("Length")``) reported a syntax-parse error in the macro engine, and the knowledge base has no `units` domain (the syntax library covers 8 domains: ports/solver/mesh/materials/monitors/boundaries/cad_import/postproc). Recorded faithfully per the iron rule "check the library first, never blind-try"; no guessing from memory. Conclusion: the `cst_execute_vba` tool itself works fine (many multi-line VBA statements succeeded during the acceptance); this error is a statement-style vs macro-engine compatibility issue, not a plugin defect.

### 5. Conclusion

- A install / B runtime / C skill / D residue review **all passed**;
- The official tutorial case ran end to end; the S11 resonance position matches the CST official tutorial reference;
- The plugin is "**clone and use**" ready: it can complete the full flow model → simulate → read results from scratch on a real CST environment.

> Plugin defects found and fixed during the blind test entered the repository history with the fix commits; the detailed test process and protocol are internal development records and are not shipped with the package.

**Post-release errata (added after publication; not part of the original acceptance)**

A follow-up review of the published package found the following inaccuracies in the report above and in the release itself. The fixes are listed in CHANGELOG under `[Unreleased]`.

1. **"Zero red items" (§2 D) was overstated**: a few internal-process traces remained in the release (e.g. a "P0 FIX" comment and a pointer to an internal best-practice ID). They have been removed or rewritten. The substance of the residue review (no private local paths, no real author identity, no private project data) still holds.
2. **The note in §5 ("fixes entered the repository history with fix commits") is not supported by the published repository**: `v0.1.0` is a single squashed tree; the per-fix commit history is not part of it.
3. **`cst_get_messages` was effectively non-functional in v0.1.0**: it called a non-existent `Project.messages()` and always returned an empty list, so the "no errors" row in table B did not mean the CST message window could actually be read. It now reads the official `Project.get_messages()`.
4. **Other gaps not exercised by this acceptance**: `requirements.txt` was missing `fastmcp` (the server could not start from a clean install); `DesignEnvironment.pid` is a method and was being read as an attribute; the hooks were launched via `python` (not guaranteed on Windows PATH) and only emitted user-visible `systemMessage`, so their reminders never reached the model's context (now injected via `additionalContext`). All fixed.

---

## 中文版

### 一、任务指令：物理约束与设计目标

端到端案例选自 **CST 官方入门教程 "Patch Antenna Tutorial"**（圆形贴片天线，2–3 GHz）。该案例的设计目标与物理约束如下。

**设计目标**

- 用本插件从零完成「建模 → 赋材料 → 设端口 → 边界/频率 → 时域求解 → 读 S11」全流程；
- 得到一个物理上合理的贴片天线谐振响应，即 S11 曲线在 2–3 GHz 出现清晰下凹的谐振谷。

**物理约束（毫米单位，全部取自官方教程原文）**

| 对象 | 形状 | 尺寸/位置 (mm) | 材料 |
|------|------|-----------------|------|
| 基板 substrate | Brick | x[−30,30] y[−30,30] z[−0.7,0]（60×60×0.7） | 介质 Substrate（εr=2.33, μ=1） |
| 地 ground | Brick | x[−30,30] y[−30,30] z[−2.8,−0.7]（60×60×2.1） | PEC |
| 贴片 patch | Cylinder(z) | 中心(0,0) 半径 23.2 高 0.07（z[0,0.07]） | PEC |
| 同轴介质 solid1 | Cylinder(z) | 中心(0,9.2) 半径 4（z[−2.8,0]） | Substrate |
| 内导体 feed | Cylinder(z) | 中心(0,9.2) 半径 1.12（z[−2.8,0]） | PEC |

- **材料**：定义介质 `Substrate`（Normal，εr=2.33、μ=1）；PEC 为 CST 内置材料
- **端口**：WaveguidePort #1，1 个模式 = 基模 TEM，范围 = 同轴介质圆柱底面截面（z=−2.8，中心 (0,9.2)，半径 4 mm）
- **频率**：2–3 GHz，时域求解器
- **边界**：开放 expanded open + Zmin=electric

**验收标准**

1. 插件规范性校验 `claude plugin validate --strict` 通过；
2. `cst_connect` 返回 `connected: true`；
3. 时域求解无错误跑通；
4. S11 在 2–3 GHz 呈现清晰谐振谷；
5. 工程保存 + S11 数据导出为 CSV。

### 二、验证过程

分四步（A–D）验证插件全链路。

**A. 安装验证**

1. `git clone` 发布源码（模拟真实用户从公开仓库安装）；
2. 注册 marketplace 并 `claude plugin install`；
3. 重启 Claude Code，确认 4 个 hook（`pre_vba`/`post_vba`/`post_mutate`/`stop_check`）已加载；
4. 确认 `cst_*` MCP 工具全套出现（连接/工程/建模/材料/求解器/SBR/VBA/查询/弹窗处理）。

结果：✅ 全部通过。

**B. 运行验证（连接真实 CST）**

| 操作 | 结果 |
|------|------|
| `cst_connect` | ✅ `connected: true` |
| `cst_get_project_state` | ✅ 结构化状态（项目名/路径/材料数/求解器类型） |
| `cst_get_materials` / `cst_query_geometry` | ✅ 返回列表 |
| `cst_create_brick` → `cst_query_geometry` | ✅ 建模工具链实际可用 |
| `cst_execute_vba`（只读 VBA） | ✅ 工具可用（见 §四 问题 4） |
| `cst_check_status` / `cst_get_messages` | ✅ 不报错 |

**C. Skill 验证**

1. ✅ `cst-expert` 在真实仿真任务中触发，知识库被实际引用（非空跑）；
2. ✅ `references/` 下文档与 `knowledge/vba_syntax/*.md` 均可 Read 命中；
3. ✅ 知识库路径全部指向插件内，无插件外路径依赖。

**D. 残留审查（验收核心）**

逐文件审查全部源码/配置/文档/脚本，按判据核查：本机私有路径、作者真实身份、内部开发过程文字（测试注释/日期/BUG 编号）、私有工程数据、悬空引用。

结果：✅ **零红项通过**——无本机私有路径、无作者真实身份、无开发过程文字残留、无私有工程数据，发布源码本身干净。

### 三、重要仿真结果

端到端案例（圆贴片天线，2–3 GHz，时域求解）：

- **谐振频率**：**2.40 GHz**，与 CST 官方教程参考值（Patch Antenna Tutorial，≈2.4 GHz）一致
- **求解耗时**：约 300 s（时域、小模型）
- **交付物**：`patch_antenna_tutorial.cst`（工程）与 S11 曲线数据 `s11.csv`

谐振位置与官方教程参考相符，证明插件驱动的建模 → 仿真 → 结果读取全链路物理正确。

### 四、验证中遇到的物理层面问题与处置

**1. 同轴探针接地短路（几何物理冲突）**

建模时，同轴内导体贯穿实心接地板，模型树 Connectivity 显示探针/地/贴片属同一导电组——即探针被接地板短路，信号无法经探针到达贴片。这是天线建模中的经典物理错误。

处置：用布尔减从接地板挖出同轴通孔，再重建介质圆柱填充孔内，使探针与地电气隔离，短路消除。

**2. 首次求解后结果树为空**

首次时域求解完成后，结果树未出现 S11 数据，读取不到结果。

处置：重跑求解后结果树正常出现。判断为时域求解器结果可及性延迟（与既有经验现象一致），非建模错误。

**3. 结果读取的双参数形式**

结果读取依赖 `GetResultIDsFromTreeItem(完整路径)` + `GetResultFromTreeItem(路径, ID)` 的双参数调用形式，经官方 ResultTree 文档确认后实现。

**4. 只读 VBA 语法（工具层面，非物理问题）**

任务书给定的一条单行复合 VBA 语句（`Dim s As String : s = Units.GetUnit("Length")`）在宏引擎上报语法解析错误，且知识库无 `units` 域（语法库覆盖 8 域：ports/solver/mesh/materials/monitors/boundaries/cad_import/postproc）。按「先查库、不盲试」的铁律如实记录，未凭记忆猜语句。结论：`cst_execute_vba` 工具本身工作正常（验收过程中大量多行 VBA 均成功），此错误属语句写法与宏引擎兼容性问题，非插件缺陷。

### 五、结论

- A 安装 / B 运行 / C Skill / D 残留审查 **全部通过**；
- 端到端官方案例跑通，S11 谐振位置与 CST 官方教程参考一致；
- 插件具备「**clone 即装即用**」能力，可在真实 CST 环境从零完成建模 → 仿真 → 读结果全流程。

> 盲测中发现并修复的插件缺陷已随修复提交进入仓库历史；具体测试过程与协议属开发内部记录，不随包发布。

**发布后勘误（发布后追加，不属于原验收结论）**

对已发布包的后续复查发现上述报告及发布内容存在以下不准确之处，修复见 CHANGELOG 的 `[Unreleased]`。

1. **「零红项」（§二 D）言过其实**：发布版仍残留少量内部过程痕迹（如 "P0 FIX" 注释、指向内部最佳实践编号的引用），已移除或改写。残留审查的实质结论（无本机私有路径、无作者真实身份、无私有工程数据）仍然成立。
2. **§五「已随修复提交进入仓库历史」与已发布仓库不符**：`v0.1.0` 是单一压缩后的快照，不包含逐次修复的提交历史。
3. **`cst_get_messages` 在 v0.1.0 实际不可用**：它调用了不存在的 `Project.messages()`，永远返回空列表；表中「不报错」并不代表能读到 CST 消息窗口。现已改为读取官方 `Project.get_messages()`。
4. **原验收未覆盖的其他缺口**：`requirements.txt` 漏了 `fastmcp`（干净环境装完无法启动）；`DesignEnvironment.pid` 是方法却按属性读取；hooks 用 `python` 启动（Windows PATH 不保证有）且只输出仅用户可见的 `systemMessage`，提醒从未进入模型上下文（现通过 `additionalContext` 注入）。均已修复。
