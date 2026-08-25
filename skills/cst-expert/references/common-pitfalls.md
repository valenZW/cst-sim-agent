# CST 通用避坑清单（references — 按需加载）

> 承接 SKILL.md「通用避坑」导航项。汇集在真实 CST 自动化仿真中沉淀的**通用操作经验**
> （可迁移规律，不含任何特定工程数据）。全部条目均已实测验证。
> 新增经验按同样格式追加（日期 + 来源 + 适用场景）；特定工程的数值/结果不入此文件。
> 条目后 `BP-xxx` 为旧经验库编号，便于跨文档追溯。

---

## A. 元规则（纪律，优先于其他一切）

### A1. 🔴 写 VBA 前必查语法库（BP-010）

- **适用**：任何需要产出 CST VBA 代码的时刻，包括 `cst_execute_vba` 调用、VBA 模板编写、排查 VBA 报错。
- **内容**：写任何 VBA 之前，先读插件内 `skills/cst-expert/references/knowledge/vba_syntax/` 对应域文件
  （ports/solver/mesh/materials/monitors/boundaries/cad_import/postproc）。**凭训练记忆写 CST VBA 属于违规操作。**
- **为什么**：VBA 是工具链上最容易凭记忆瞎猜、且瞎猜代价最高的环节。CST 的 VBA 错误码（如 `10091 no such property or method`）
  是 ActiveX 通用码，看不出哪个属性错了，猜错一次就要多轮试探。而正确答案本来就在库里，查一次成本远低于猜一轮。
- **反例代价**（两次实证，均因未查库）：

  | 错误写法 | 正确写法 | 后果 |
  |---------|---------|------|
  | 凭记忆造对象名 | 库中真实对象名 | `Expecting an existing scalar var.` |
  | 凭记忆造方法名 | 库中真实方法名 | `Method or property not found.` |
  | `.ImportCurves` | **`.Curves`** | 属性名错误 |
  | 漏写 `.Version "11.0"` | 必填（导入过滤器版本） | 疑为 `(10091)` 来源 |

### A2. 🔴 修改源码必须带【文件思路】注释（BP-011）

- **适用**：修改/新增 `src/*.py` 任何文件时。
- **内容**：
  1. 文件头部必须有【文件思路】注释块——说明整个文件定位、结构、核心设计决策与关键历史（含 Bug 编号）。中英文均可，单个文件内保持一致。
  2. 关键语段必须有行注释（中英文均可）——非显而易见的逻辑（复用策略、进程管理、弹窗处理、错误恢复等）写「为什么这么写」而非「做了什么」。
  3. 涉及历史 Bug 的代码注释引用 Bug 编号（如 `BUG-YYYYMMDD-xxx`），便于跨文档追溯修复意图。
- **为什么**：插件被多个会话/多次迭代修改，代码意图容易在传承中丢失。曾因「底层默认值改了、调用点漏改」导致两层语义矛盾。
  注释的价值在传承，不在当下。

### A3. add_to_history 写入历史并尝试执行；写历史不可逆（BP-025）

- **适用**：`execute_vba` / 一切 CST 操作实现。
- **内容**：
  - 官方语义：`add_to_history(header, code)` = 「创建一个新的历史块 **并执行 vba_code**」。写历史是**永久的**（命令再怪也会留在历史里）。
  - **静默成功（返回 True 但模型无变化）是最难排查的失败模式**——命令执行失败但历史已写入。
  - **凡官方 API 有的操作直接调 API，不要走 execute_vba 拼 VBA 字符串**：参数（`MakeSureParameterExists`）、
    求解器（`start_solver`/`is_solver_running`/`abort_solver`）、重建（`full_history_rebuild`）。
  - 写历史前先查 `Library\Macros` 确认命令合法——坏命令（如臆造的 `RebuildAll`）写入后**永久污染工程历史**。

---

## B. Python 驱动 CST（环境）

### B1. Python 驱动 CST 的正确模式（BP-001）

- **适用**：任何用 Python 驱动 CST 的脚本/工具。
- **内容**：
  ```python
  from cst import interface  # 官方接口（路径由 controller/connection 注入 sys.path）

  design_env = interface.DesignEnvironment()      # 连接或启动 CST
  try:
      proj = design_env.open_project(PROJECT_FILE)  # 打开已有工程
  except RuntimeError:
      proj = design_env.new_mws()                   # 或新建空白工程
  m3d = proj.model3d
  m3d.add_to_history("操作描述", vba_code_string)   # 执行 VBA（写历史+执行）
  m3d.start_solver()                                # 启动仿真（异步，见 E2）
  proj.save(PROJECT_FILE)                           # 保存（显式路径，见 I2）
  ```
- **验证**：VBA 执行后读 `<项目>/Model/3D/ModelHistory.json` 确认命令已写入；求解后读 `<项目>/Result/Model.log` 看诊断。

### B2. GBK 编码陷阱（BP-009）

- **适用**：Windows 下 Python 输出中文/emoji。
- **内容**：避免在 `print()` 中直接输出 Unicode 特殊字符（如 ✓ ✗ 🔴），Windows GBK 控制台会报编解码错误。
  hook 脚本需先 `sys.stdout.reconfigure(encoding="utf-8", errors="replace")` 再输出。

---

## C. VBA 命令安全

### C1. VBA 命令安全准则（BP-002）

- **适用**：编写一切 CST VBA。
- **内容**：
  1. 参数类型注意：CST VBA 中大多数参数是字符串（`"50"` 而非 `50`）。
  2. `True`/`False` 是字符串：写 `"True"` 和 `"False"`（带引号）。
  3. Python 中用三引号 `'''...'''` 保持多行 VBA 可读性。
  4. 涉及具体对象时先查 `vba_syntax/` 对应文件，再写代码。

### C2. 频域求解器不支持的方法清单（BP-007）

- **适用**：FD 求解器配置。
- **内容**（实测，含错误替代）：

  | 假方法 | 报错原因 | 正确替代 |
  |--------|---------|---------|
  | `.MinimumFrequency` / `.MaximumFrequency` | FDSolver 无此属性 | `Solver.FrequencyRange` 全局设置 |
  | `.MeshAdaptionFDS` | 方法名错误 | `.MeshAdaptionTet` |
  | `.StoreTDResultsInCache` (FDSolver) | 仅时域有效 | 删除此行 |
  | `RatioLimitGeo` | 2026 无此方法 | `MeshSettings.Set` |
  | `SmallestMeshStepAbs` | 2026 无此方法 | `MeshSettings.Set "MinStep"` |
  | `LocalMeshProperties` | 语法已变 | `MeshSettings.NewLocalMeshGroup` |

---

## D. 网格

### D1. 网格设置经验值（BP-003）

- **适用**：Hex 网格每波长步数选择。
- **内容**：

  | 场景 | StepsPerWaveNear | StepsPerWaveFar | 说明 |
  |------|-----------------|-----------------|------|
  | 快速预览 | 6-10 | 5-8 | 数分钟级，精度低 |
  | 常规仿真 | 15-20 | 10-12 | 中等等待时间 |
  | 精细仿真 | 25-30 | 15-20 | 高精度，时间长 |
  | 自适应（四面体） | 4-6 | 4-6 | 靠自适应补偿 |

- **局部加密策略**：馈线、间隙等小特征单独建 MeshGroup（StepsPerWaveNear 30-40、MinStep 设小），
  不需要全局加密所有区域。

---

## E. 求解器

### E1. 求解器选择决策树（BP-004）

- **适用**：任务启动时选求解器。
- **内容**：
  ```
  天线 / 微波电路（宽带 S 参数）
  ├── 时域 (TD) ← 首选：一次求解全部频率
  └── 频域 (FD) ← 备选：窄带精确分析、自适应网格

  电大平台天线 / RCS
  ├── 积分方程 (IE) ← 只需面网格，内存小
  └── 渐近 (Asymptotic/SBR) ← 极快但近似

  谐振结构 / 滤波器本征分析
  └── 本征模 (Eigenmode) ← 直接给出谐振频率和 Q
  ```
- **自适应建议**：FD+Tet 自适应 MaxIterations=4-6、Accuracy=1e-4；TD+Hex 不推荐自适应（六面体自适应不如四面体成熟）。

### E2. 求解器启动唯一正解：`m3d.start_solver()`，且是异步（BP-016 + BP-026）

- **适用**：任何求解器（SBR/全波）的启动与完成判定。
- **内容**：
  1. **正确**：`m3d.start_solver()`（官方 Model3D Python API，COM 层触发）。
  2. **错误**：VBA `Application.RunSolver` → "Not an object reference"；VBA `Solver.Start`/`Solver.Run` → Solver 对象官方方法表无 Run/Start。
  3. **`start_solver()` 是异步**（实测 0.0s 立即返回）——**返回成功 ≠ 求解完成**。必须轮询 `is_solver_running()` 直到 False，再校验产物。
  4. **`abort_solver()` 同为异步**（1-7s 消化延迟），abort 后必须轮询 `is_solver_running()` 直到 False，不可指望调用即停。
     abort 后长时间不停优先怀疑 COM 通道卡死。
- **为什么**：把「启动成功」误判成「求解完成」会让下游产物校验永远失败。

### E3. 扫频配置先设全局频率范围，再设扫频表（BP-029）

- **适用**：任何频率扫频类配置（SBR 扫频、频点列表）。
- **内容**：新建工程全局最大频率是默认值（随模型尺寸），`AddFrequencySweep` 上界一旦超过它报
  `&H8000ffff`「Upper frequency bound larger than global maximum」。
  正解顺序：`Solver.FrequencyRange "fmin","fmax"` → `ChangeSolverType` → 扫频频点/观察角表。

---

## F. 端口

### F1. 端口选择决策树（BP-005）

- **适用**：定义激励端口。
- **内容**：
  ```
  需要精确端口场分布？
  ├── 是 → Waveguide Port
  │       └── ⚠️ 模式识别错误(TM→Quasi-TEM) → 增大端口尺寸 或 换 DiscretePort
  └── 否 → Discrete Port
           ├── SParameter → S 参数仿真
           ├── Voltage → 电压源激励
           └── Current → 电流源激励

  周期结构？
  └── FloquetPort + Unit Cell 边界
  ```

### F2. 波导端口 TM 模式误识别（BP-006）

- **适用**：微带/带状线波导端口。
- **内容**：波导端口截面中如果馈线太细（< 端口宽度的 1/10），CST 端口模式求解器可能把 Quasi-TEM 识别为 TM 模式，
  导致 Z-wave 异常（3000Ω 而非 ~50Ω）。
  - 修复：端口宽 ≥ 馈线+10h、高 ≥ 6h+导体，或直接换 DiscretePort 50Ω 激励（无需模式求解）。
  - 参考：εr≈3.5 基板时 50Ω 微带线宽度 ≈ 2×h（基板厚度）。

---

## G. STEP 导入

### G1. STEP 导入最佳设置（BP-008）

- **适用**：外部 CAD 几何导入。
- **内容**：
  - `.Version "11.0"` 是 CST 2026 导入过滤器版本（随版本更新）。
  - `.ScaleToUnit "True"` 强烈推荐，避免 CAD 建模单位不一致。
  - `.Healing` 默认 False 即可，简单几何无需修复。
  - 外部 CAD 导入的几何是「死」的——没有参数化 History，只是一个形状。

### G2. STEP 导入几何默认材料对散射透明，必须先赋真实材料（BP-012）

- **适用**：任何 RCS/散射仿真、以及「几何导入后结果全零」的排查。
- **内容**：
  - **现象**：导入的 CAD 几何默认材料是 `default`（Normal 型，ε=1, σ=0，等同真空）——对射线/波场透明，不产生散射。
  - **错误信息不可靠**：「The model does not contain any valid geometry for the asymptotic solver」+
    「No rays have hit the structure」——几何可能有效，只是材料透明。**先查材料**（`Material.GetTypeOfMaterial`）再下结论。
  - **修复**：`Solid.ChangeMaterial "组件:实体", "PEC"`（或真实介质）→ 散射非零。
  - **判定散射是否发生**：看求解日志 "Number of ray-tubes ... reflections"，0 命中=材料问题；非零=正常。

---

## H. RCS 后处理

### H1. FDFD 全波方向性 RCS 提取（FarfieldCalculator）（BP-015）

- **适用**：FDFD 全波远场是二进制 `.ffm`，需要从 CST 提取方向性 RCS。
- **内容**（正确提取流程 @θ=0）：
  ```python
  fc = m3d.FarfieldCalculator
  tp = r'Farfields\farfield (f=10) [pw]'
  fc.Reset()
  fc.AddListEvaluationPoint('0','0','1','spherical','frequency','10')
  fc.CalculateList(tp, 'farfield')
  r = fc.GetList('rcs', 'spherical abs')   # 返回 [RCS m²]
  ```
- **枚举值**（官方文档 `special_vbapostproc_farfieldcalculator_object.htm`，小写）：
  - resultType：`"rcs"`(m²) / `"rcsunits"` / `"rcssw"`(λ²) / `"directivity"` / `"efield"` 等。
  - fieldComponent：`<坐标系> <极化> <分量> <复数>`，如 `"spherical abs"` / `"spherical linear theta abs"`。
- **5 个坑**：
  1. 远场监视器用 `.FieldType "Farfield"`，**不是** `.Dimension "Farfield"`（后者只收 plane/volume）。
  2. `GetTotalRCS` 的 RCSUnit 是 `"m2"`（不是 "m^2"/"sm"），且**返回的不是指定方向值**，勿用于方向对比。
  3. `GetList` resultType 大写 "RCS" 报错，须小写 `"rcs"`。
  4. `AddListEvaluationPoint` 的 tf_type 是 `"frequency"`，不是 "farfield"。
  5. 方向性 RCS 用 `GetList`（物理正确）。
- **教训**：语法库查不到 → 直接查官方文档，不盲试（此前盲试 10+ 轮才从官方文档读到枚举值）。

---

## I. 参数 / 保存 / API

### I1. 参数存 Model/Parameters.json，读写正解=官方 API（BP-023）

- **适用**：参数 get/set；判断「参数是否落盘」。
- **内容**：
  - 参数**不存** ModelHistory.json，存 `Model/Parameters.json`
    （`{"parameters":[{"name":"...","value":"123.5","expr":"123.5"}],"version":1}`；`"parameters": null` = 无参数，不是文件缺失）。
  - **写**：`Model3D.MakeSureParameterExists(name, expr)`（expr 字符串）。实测 save 后 Parameters.json 正确更新。
  - **读**：`DoesParameterExist(name)` 判断；`GetNumberOfParameters()`+`GetParameterName(i)` 找索引；
    `GetParameterNValue(i)` 取数值。**必须按索引传参**，传名字抛 `bad lexical cast`（COM 层类型转换失败）。
- **为什么**：走 execute_vba 拼 VBA 字符串的参数根本不进模型（返回 success 但 Parameters.json 保持 null），静默失败。

### I2. Project.save 必须显式传路径；另存目标名用 ASCII（BP-024）

- **适用**：一切 save 调用。
- **内容**：
  - 无路径 `proj.save()` 实测报 `Failed to save project`（docstring 说会用当前 filename，实际不可靠）。
    **永远显式传** `proj.save(path, include_results=False, allow_overwrite=True)`；无路径时用 `proj.filename()` 补全。
  - 另存到含**中文文件名**的新路径不可靠（GBK vs UTF-8 编码错乱，报 "Project file not found: ...乱码.cst"）。
    open 读中文路径 OK，save 新中文名失败。**另存/快照目标路径用纯 ASCII**。

---

## J. 文件格式

### J1. .cst 是 CST 私有 DE-ZIP 容器，Python zipfile 打不开（BP-022）

- **适用**：任何需要离线读 .cst 内容（ModelHistory/Parameters/材料）的脚本。
- **内容**：
  - 标准 zipfile 打开 .cst 报 `BadZipFile: Bad magic number for central directory`——**不是文件损坏**，是容器格式不同。
  - DE-ZIP 与标准 ZIP 差异：本地文件头签名 `DE\x03\x04`、中央目录签名 `DE\x01\x02`（EOCD 仍 `PK\x05\x06`）；
    中央目录固定头 **50 字节**（标准 46）；compressed_size 字段实际存**解压后数据 CRC-32**；
    本地文件名**前 4 字节是名字长度 LE uint32**；解压用裸 deflate `zlib.decompress(raw, -15)`。
  - 正解：用插件内 `src/dezip.py` 的 `DEZipFile`：`dz = DEZipFile(path)` → `dz.namelist()` / `dz.read("Model/Parameters.json")`。

---

## K. SBR 完成判据

### K1. SBR 完成判据 = farfield 数据产物行数齐全，不用 Model.log 关键词（BP-027）

- **适用**：SBR 求解完成性校验、farfield 读取工具。
- **内容**：
  - SBR 最终产物 = `farfield_HP(1).txt` / `farfield_VP(1).txt`（双极化）。完成判据 = 文件存在且**数据行数齐全**：
    **行数 = 1 表头 + 频点数 × 观测角数**（按当前扫描设置动态算，不写死具体数字）。
  - Model.log **没有 "completed" 字样**，收尾行是 `Creating parametric 1D results`——不能用日志关键词当完成判据，只作存在性佐证。
- **为什么**：用具体工程数字（如某次 40×181）当判据会绑定工程；行数公式才是可迁移规律。

---

## L. 工程管理

### L1. 工程跨机分发/路径迁移（BP-020）

- **适用**：CST 工程跨机分发、压缩发送、路径迁移；工程历史含绝对路径时。
- **内容**：
  1. **ModelHistory.json 无校验**（`{"general":..., "history":[...]}`，无 checksum），STEP 导入的 `.FileName` 行可精确字符串替换。
  2. **JSON 转义关键坑**：ModelHistory.json 是 JSON，路径反斜杠必须**双写 `\\`**（出现 `\g`/`\z` = 非法转义 → 整个文件损坏）。
  3. **CST 从缓存加载几何**：STEP 导入后几何缓存为 `Model/3D/*.sab`（ACIS），打开工程读缓存、不重跑 STEP 导入 →
     **分发包必须含缓存**，路径失效也不影响打开/结果。
  4. **STEP 相对路径**：`.\geometry\xxx.step`（CST 官方示例语法，相对 .cst 所在目录解析）。
  5. **预期内报错可忽略**：某些工程类型（如含表面阻抗表）rebuild 报 "Expecting an existing scalar var" 是固有错误，
     源工程同样存在，不因路径改写引起，不影响打开与结果查看。
  6. 分发后验证清单：`Solid.GetNumberOfShapes` 数量正确、ModelHistory JSON `json.loads` 合法、缓存文件数齐全、结果文件齐全。

### L2. 显式新建标志不被隐式状态覆盖（两层分离：进程复用 + 工程显式新建）（BP-028）

- **适用**：任何「新建工程 / 重置会话 / 连接」类工具。
- **内容**（两个层次各守各的规则）：
  - **进程层永远复用**：连接走复用优先，已有实例绝不新开（硬编码新建进程 → 实例泄漏堆积）。
  - **工程层显式新建**：请求 `new_project=True` 时**无条件**新建空白工程；复用只在未请求新建时考虑
    （否则「has_active_project 优先」会把显式新建吞掉 → 几何叠加到旧工程上）。判断依据是「显式请求」不是「现场状态」。
  - **防短路**：带复用快路的 connect（`if reuse_existing and is_connected: return`）必须加 `not new_project`——
    已连接时显式请求新建若走短路会「伪成功」（返回 True 但没建）。
  - **「什么都不说」= 复用当前**：未表达意图时复用现有工程是正确默认；要干净工程必须显式新建。
- **为什么**：单方向修复会踩出反向的坑（改新建压复用 → 改复用压新建）；只有分层次、按显式请求分叉才两向安全。

---

## 补充：编码与 emoji 输出（GBK 控制台）

hook 脚本（pre_vba/post_vba/stop_check 等）在 Windows 下输出含 emoji 的中文前必须切 UTF-8，否则
`UnicodeEncodeError: 'gbk' codec`。标准写法：

```python
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
```
