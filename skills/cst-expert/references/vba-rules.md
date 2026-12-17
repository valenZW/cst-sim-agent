# cst-expert 铁律与规则（references — 按需加载）

> 本文件承接 SKILL.md「铁律速查表」的完整细节。四条记录铁律违反会直接导致误诊。命令式语气。

---

## 🔴 铁律一：错误信息原文完整粘贴，禁止摘写

CST 会主动回传失败的**对象名或方法名**，那是唯一的定位线索：

| 场景 | CST 回传 |
|------|---------|
| 对象不存在 | `Expecting an existing scalar var.` + `(With XXX)` ← 对象名 |
| 方法执行失败 | `(&H8000ffff) Cannot open STEP file: <路径>` + `(.Read)` ← **方法名** |

写成「原因: `.FileName` 属性不存在」这类转述，会丢掉方法名，把一步定位变成四次盲猜。`.FileName` 实测完全可用，不要因一次转述就断定其不可用。

## 🔴 铁律二：排障第 0 步是确认输入存在

报路径相关的错之前，先 `ls` 目标文件。曾有一轮完全消耗在 STEP 语法上，而目标 `.step` 文件从一开始就不存在。

## 🔴 铁律三：超时 ≠ 故障

后台任务未回收前，只报「仍在执行」，不报性质判定。`cst_execute_vba` 对不存在的 STEP 文件会耗时 **5–8 分钟**才返回正确错误；MCP 层 120s 后转后台，**期间无法区分「正在算」与「已挂死」**。同理适用于 `cst_run_simulation`。
判定 CST 是否真的死了：查进程 `Responding` 状态 + 主窗口标题是否为模态框，而非凭等待时长。

## 🔴 铁律四：VBA 执行后必须立即查 CST 消息窗口，禁止盲猜

每次 `cst_execute_vba` 调用后（无论成功/失败/超时）：
1. **先看 `cst_execute_vba` 返回的 `messages_checked` / `new_messages` / `warning`** — 工具会自动比对执行前后 CST 消息窗口，把新增消息带回来，新增 ERROR 会附 `warning`；有 `warning` 或 `messages_checked=false` 时**调 `cst_get_messages`** 读全量消息窗口。弹窗内容、警告、错误原因通常在此。曾有实例：VBA 语法正确但 Solid.Add 连续 7 次报 "Shape does not exist"，全程未查消息 → 浪费约 40 分钟盲猜 component:shape 格式。
2. **再调 `cst_check_status`** — 确认 CST 是否响应、是否被模态弹窗卡住（弹窗会阻塞后续 VBA 执行）。
3. **禁止在未查消息/状态的情况下重试。** 错误信息原文已在 VBA 返回值中，但补充上下文（CST 自身消息窗口）能极大缩小问题定位范围。

> 此铁律已由 `hooks/post_vba.py` 在每次 `cst_execute_vba` 后自动注入提醒。

---

## 已验证的 VBA 事实（勿再重复试探）

- 多行 `With ... End With` 块透传正常。
- `STEP` 对象存在，`.Reset` / `.FileName` / `.Id` / `.ScaleToUnit` 均可用。
- `cst_execute_vba` 以官方 `add_to_history` 抛出的异常判失败；**部分 VBA 失败不抛异常、只写消息窗口**（静默失败），工具会自动比对执行前后消息窗口（`new_messages` / `warning`），看到 warning 或 `messages_checked=false` 时必须调 `cst_get_messages` 核对（铁律四）。
- Solid 操作需 `"component:shape"` 格式（非裸名）。
- Cone/Sphere 参数用括号+数值（非字符串引号）。
- 布尔运算：`Solid.Add` / `Solid.Subtract` / `Solid.Intersect`，参数 `"component:shape"` 格式。
- 变换：`With Transform ... .Transform "Shape", "Translate"`（或 `"Rotate"`/`"Scale"`），轴类基元用 `.Xrange`/`.Yrange`/`.Zrange` 分支。

---

## 🔴 代码注释规范

修改或新增本插件的任何 Python 源文件（`src/*.py`、`hooks/*.py`）时，必须遵守：
1. **文件头部必须有【文件思路】注释块** — 简要说明整个文件的定位、整体结构、核心设计决策与关键历史。中英文均可，单个文件内保持一致。
2. **关键语段必须有行注释（中英文均可）** — 非显而易见的逻辑（复用策略、进程管理、弹窗处理、错误恢复等）须添加 `# 注释`，说明「为什么这么写」而非「做了什么」。
3. **注释面向使用者与贡献者** — 用「为什么」解释约束与陷阱；不要写入内部开发流水号、临时工单编号（如 `BUG-YYYYMMDD-xxx`、`P0 FIX` 之类）。

**理由**：本插件会被长期维护、多次迭代，代码意图容易在传承中丢失。尤其要注意参数默认值与调用点的语义一致性——默认值改过而调用点漏改，会出现两层语义矛盾、多实例堆积的隐性 Bug。

---

## ⚠️ MCP 工具不可用时的排障铁律

若 `cst_*` 工具完全不出现，或 `cst_connect` 立刻失败 —— **先读 stderr 日志，不要猜**：

```
<claude CLI 日志缓存目录>\mcp-logs-plugin-cst-sim-agent-cst-sim\<时间戳>.jsonl
```

- Windows 下 claude CLI 日志缓存位于 `%LOCALAPPDATA%\claude-cli-nodejs\Cache\<工作目录编码>\`；工作目录编码：盘符与分隔符换成 `-`。
- **按工作目录分目录**，在别处测试的日志不会出现在当前目录下。
- 取最新 `.jsonl`，看 `{"error": "Server stderr: ..."}` 字段 = Python 进程完整 stderr。
- 成功标志：`Successfully connected (transport: stdio)`。

**无效判据（勿用）**：`~/.claude/plugins/cache/` 下有无本插件目录。`directory` 型 marketplace 的插件**原地加载不复制**，cache 永远为空是正常的。曾因误用此判据，把一个 Python 路径错误连续误诊成三个不同的 Bug。

**若 `enabledPlugins` 里本插件消失了**：这是已知的配置漂移（settings.json 有多个写入方）。重新 `claude plugin install` 即可补回，但**需重启才生效**。

---

## 🔴 兜底查文档顺序（语法库查不到时）

1. 常见操作 → 先查 `vba_syntax/` 速查。
2. 查不到 / 罕见域 / 报错 → 查 CST 官方文档（Online Help / PDF 手册，检索方式见 `references/official-docs.md`）。
3. 两者都无 → 记入经验库待沉淀。

**禁止凭记忆盲试。** 反例教训：postproc 盲试 10+ 轮 vs 查文档一次找到 `GetList('rcs','spherical abs')`。CST 官方文档能回答的问题，禁止凭训练记忆猜（官方文档可在安装目录本地检索）。

---

## 语法库定位（vba_syntax 的价值与边界）

**语法库 = 常见操作速查 + 经验避坑层；官方文档 = 完整权威源（兜底）。两者互补，不是替代。**

语法库的真实价值（按不可替代性排序）：
1. **经验避坑**（官方文档没有的）——如 `references/knowledge/vba_syntax/monitors.md` 的 `.FieldType "Farfield"`（文档的 `.Dimension` 会误导）、`mesh.md` 的"已踩坑"表。
2. **常见操作速查**——建模/材料/求解器/端口等 80% 高频操作预过滤，一次写对。
3. **项目记忆**——记录"使用的 CST 版本 + 同类问题"能用的语法与版本差异。

语法库的边界（必须知道）：
- 只覆盖 8 域：ports/solver/mesh/materials/monitors/boundaries/cad_import/postproc（位于 `references/knowledge/vba_syntax/`）。
- 未覆盖 `special_vbapostproc`其余、`special_vbalayer`涂层、`special_vbaimpexp`其余、参数扫描、coil 等 20+ 域。
- 可能含过期/错误语法（如 `.NewLocalMeshGroup` 在 2026 不存在）——以官方文档为准。
