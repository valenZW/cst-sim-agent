# VBA 语法速查 — 求解器 (Solver)

> 源文档: `special_vbasolver/` (14) + `special_vbathermalsolver/` (18) + `special_vbastaticsolver/` (6) + `special_vbatransientsolvers/` (2) + `special_vbapicsolver/` (1) + `special_vbawakefieldsolver/` (2)

---

## 0. Solver (通用求解器对象)

所有求解器共用的基础对象。

### 关键方法

| 方法 | 参数 | 说明 |
|------|------|------|
| `Solver.FrequencyRange` | string min, string max | 设置全局频率范围 (GHz) |
| `ChangeSolverType` | string | 切换求解器类型。**完整列表**："HF Time Domain", "HF Eigenmode", "HF Frequency Domain", **"HF IntegralEq"**, "HF Multilayer", "HF Asymptotic", "LF EStatic", "LF MStatic", "LF Stationary Current", "LF Frequency Domain", "LF Time Domain (MQS)", "PT Tracking", "PT Wakefields", "PT PIC", "Thermal Steady State", "Thermal Transient", "Mechanics", "Cable Solver" |
| `RunSolver()` | — | **启动求解器**（Application 对象方法，非 Solver 方法）|
| `.Method` | enum | 网格方法 ("Hexahedral"/"Tetrahedral"/"Surface") |
| `.StimulationPort` | enum | 激励端口 ("All") |
| `.StimulationMode` | enum | 激励模式 ("All") |
| `.SteadyStateLimit` | string dB | 稳态收敛判据 (dB) |
| `.MeshAdaption` | bool | 自适应网格开关 |
| `.AutoNormImpedance` | bool | 自动归一化阻抗 |
| `.NormingImpedance` | string Ω | 归一化阻抗值 |
| `.SParaSymmetry` | bool | S 参数对称性利用 |
| `.StoreTDResultsInCache` | bool | **仅时域**：缓存时域结果 |
| `.FullDeembedding` | bool | 全去嵌入 |

### 最简示例 (频率设置)

```vba
Solver.FrequencyRange "2", "12"
ChangeSolverType "HF Time Domain"
```

---

## 1. 时域求解器 (Solver / Time Domain)

### 关键附加方法

| 方法 | 参数 | 说明 |
|------|------|------|
| `.Method` | "Hexahedral" | 六面体网格（时域默认） |
| `.CalculateModesOnly` | bool | 仅计算端口模式 |

### 最简示例

```vba
With Solver
    .Method "Hexahedral"
    .StimulationPort "All"
    .StimulationMode "All"
    .SteadyStateLimit "-40"
    .MeshAdaption "False"
    .AutoNormImpedance "True"
    .NormingImpedance "50"
End With
```

### ⚠️ 注意

- **`.StoreTDResultsInCache` 仅时域有效**，频域求解器没有此属性
- 时域 + 六面体网格是天线/微波电路的最常用组合
- 离散端口在时域下不会触发"adaptive port meshing"错误

---

## 2. 频域求解器 (FDSolver)

### 关键方法

| 方法 | 参数 | 默认值 | 说明 |
|------|------|--------|------|
| `.Reset` | — | — | 重置 |
| `.SetMethod` | string mesh, string type | — | 网格类型和求解方式 |
| `.OrderTet` | string | "Second" | 四面体单元阶数 |
| `.MaxIterations` | string int | 6 | 自适应最大迭代次数 |
| `.AccuracyTet` | string double | 1e-4 | 四面体自适应收敛精度 |
| `.UseDistributedComputing` | bool | False | 分布式计算 |

### 最简示例

```vba
With FDSolver
    .Reset
    .SetMethod "Tetrahedral", "General purpose"
    .OrderTet "Second"
    .MaxIterations "6"
    .AccuracyTet "1e-4"
End With
```

### ⚠️ 已踩坑

| 假方法 | 原因 |
|--------|------|
| `.MinimumFrequency` | FDSolver 无此属性，频率通过 `Solver.FrequencyRange` 全局设置 |
| `.MaximumFrequency` | 同上 |
| `.MeshAdaptionFDS` | **方法名错误**，正确为 `.MeshAdaptionTet` |
| `.StoreTDResultsInCache` | 时域专属参数，频域不可用 |

---

## 3. 本征模求解器 (EigenmodeSolver)

### 关键方法

| 方法 | 参数 | 说明 |
|------|------|------|
| `.Reset` | — | 重置 |
| `.SetMethod` | string | "Tetrahedral" / "Hexahedral" |
| `.NumberOfModes` | int | 求解的模式数 |
| `.FrequencyTarget` | double | 目标频率 |

---

## 4. 积分方程求解器 (IESolver)

### 关键方法

| 方法 | 参数 | 说明 |
|------|------|------|
| `.Reset` | — | 重置 |
| `.SetMethod` | string | "Surface"/"Multilayer" 等 |
| `.Accuracy` | double | 收敛精度 |

---

## 5. 渐近求解器 (AsymptoticSolver)

### ⚠️ `.Reset` 不是 AsymptoticSolver 的方法！

实测报错 `(10097) wrong number of parameters (.Reset)`。官方方法列表**无 `.Reset`**。
ModelHistory.json 里以 `.Reset` 开头的 `With AsymptoticSolver` 块是**失败尝试**（CST 标记 hidden=True）。
正确写法直接以 `.SetSolverType` 开头。

### 关键方法（官方已验证）

| 方法 | 参数 | 说明 |
|------|------|------|
| `.SetSolverType` | enum | `{"SBR", "SBR_RAYTUBES"}` |
| `.SetSolverMode` | enum | `{"MONOSTATIC_SCATTERING","BISTATIC_SCATTERING","FIELD_SOURCES","RANGE_PROFILES"}` |
| `.SetAccuracyLevel` | string | "MEDIUM" 等 |
| `.SetSolverMaximumNumberOfReflections` | int | 最大反射次数 |
| `.AddHorizontalPolarization` | double | 1=启用 |
| `.AddVerticalPolarization` | double | 1=启用 |
| `.ResetFrequencyList` | — | 重置频率列表（合法，不用 .Reset） |
| `.AddFrequencySweep` | fmin,fmax,step | 频率列表添加 |
| `.ResetObservationAngleList` | — | 重置角度列表（合法） |
| `.AddObservationAngleSweep` | 见下 | 角度扫描 |

### 已验证可用块

```vba
Solver.FrequencyRange "8", "12"      ' ← 直接调用，无 .Reset
With AsymptoticSolver
    .SetSolverType "SBR"
    .SetSolverMode "MONOSTATIC_SCATTERING"
    .SetAccuracyLevel "MEDIUM"
    .SetSolverMaximumNumberOfReflections "5"
    .AddHorizontalPolarization "1"
    .AddVerticalPolarization "1"
    .ResetFrequencyList
    .AddFrequencySweep "10", "10", "0"          ' 单频 10GHz
    .ResetObservationAngleList
    .AddObservationAngleSweep "THETA", "0", "180", "1", "0", "0", "0"   ' θ0-180 步1, φ=0
End With
```

**全角度扫描**：`AddObservationAngleSweep "THETA", ...` = 1D θ 扫描（φmin=φmax）。
全角度 = θ 0-180°, φ 0-360° 用 `"BOTH"`。输出 "Incidence direction sweep for N angles" 即生效。

### ⚠️ 克隆工程运行时状态丢失

单 .cst 复制出的克隆工程打开后：`solver_type=null`（无求解器模式）、频率 0-0、material_count=0（桥读取）。
需重新 `ChangeSolverType "HF Asymptotic"` + `Solver.FrequencyRange "8","12"` + 重建材料。
几何（STEP 历史回放）与磁盘 .cst 内容不丢；运行期 CST 会自动落盘 .cst。

---

## 6. 热求解器 (ThermalSolver)

### 关键方法

| 方法 | 参数 | 默认值 | 说明 |
|------|------|--------|------|
| `.Reset` | — | — | 重置 |
| `.Method` | enum | "Tetrahedral Mesh" | 离散方法 |
| `.Accuracy` | double | 1e-6 | 收敛精度 |
| `.AmbientTemperature` | double, enum unit | 293.15, "Kelvin" | 环境温度 |
| `.MeshAdaption` | bool | True | 六面体自适应 |
| `.TetAdaption` | bool | True | 四面体自适应 |
| `.TetAdaptionMaxCycles` | int | 6 | 最大自适应轮数 |
| `.TetSolverOrder` | int | 2 | 单元阶数 (1/2) |

### 最简示例

```vba
With ThermalSolver
    .Reset
    .Accuracy "1e-4"
    .AmbientTemperature "293.15", "Kelvin"
End With
```

---

## 7. 共轭传热求解器 (CHTSolver)

### 关键方法

| 方法 | 参数 | 默认值 | 说明 |
|------|------|--------|------|
| `.Reset` | — | — | 重置 |
| `.SolverMode` | enum | "Steady-state" | "Steady-state"/"Transient" |
| `.FluidFlow` | bool | True | 流场计算开关 |
| `.ThermalConduction` | bool | False | 热传导开关 |
| `.Radiation` | bool | False | 热辐射开关 |
| `.Gravity` | double X,Y,Z | 0,0,-9.81 | 重力矢量 (m/s²) |
| `.UseGravity` | bool | False | 启用重力 |
| `.Accuracy` | double | 0.001 | 方程残差收敛精度 |
| `.TurbulenceModelChoice` | enum | "Automatic" | 湍流模型 |
| `.PerformancePriority` | enum | "Speed" | "Speed"/"Memory" |
| `.AmbientTemperatureUnit` | double, enum | 293.15, "Kelvin" | 背景温度 |

### ⚠️ 重要限制

- **不可压缩 N-S 方程**：不适用于超音速/高超音速外部气动
- **仅支持封闭腔体流体域**：用 `FluidDomain` 对象定义
- **主要应用场景**：电子散热、内部流道、自然对流
- **不适用**：外部绕流、激波捕获、远场边界条件

---

## 8. 静场求解器 (Static Solvers)

| 求解器 | 对象 | 用途 |
|--------|------|------|
| Electrostatic | EStaticSolver | 静电场 |
| Magnetostatic | MStaticSolver | 静磁场 |
| Low Frequency | LFSolver | 低频电磁 |
| Stationary Current | StationaryCurrentSolver | 稳态电流 |

---

## 求解器选择决策参考

| 场景 | 推荐求解器 | 原因 |
|------|-----------|------|
| 天线 S 参数 + 远场 | TD (时域) | 宽带一次求解 |
| 窄带天线精确分析 | FD (频域) | 自适应网格更灵活 |
| 电大尺寸天线平台 | IE (积分方程) | 只网格面 |
| 电大 RCS | Asymptotic (SBR/PO) | 近似但极快 |
| 谐振结构 | Eigenmode | 直接求谐振频率和 Q 值 |
| 电子散热 | CHT | 流固耦合传热 |
| 纯热传导 | Thermal | 无流场 |
| 周期性结构 | FD + Unitcell | Floquet 边界 |
