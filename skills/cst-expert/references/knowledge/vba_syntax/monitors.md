# VBA 语法速查 — 监视器 (Monitors)

> 源文档: `special_vbamonitors/` (15文件)

---

## 1. 场监视器 (Monitor / TimeMonitor)

用于在指定频率/时间点记录电磁场分布。

### 关键方法

| 方法 | 参数 | 说明 |
|------|------|------|
| `.Reset` | — | 重置 |
| `.Name` | string | 监视器名称 |
| `.FieldType` | enum | "Efield" / "Hfield" / "SurfaceCurrent" / "PowerFlow" / "Farfield" 等 |
| `.Frequency` | string double | 监视频率 (GHz) |
| `.UseFrequencies` | bool | 使用频率点（频域） |
| `.Create` | — | 创建 |

### 最简示例 (远场监视器 @ 5 GHz)

```vba
With Monitor
    .Reset
    .Name "farfield (f=5)"
    .FieldType "Farfield"
    .Frequency "5"
    .Create
End With
```

### 最简示例 (电场监视器)

```vba
With Monitor
    .Reset
    .Name "e-field (f=5)"
    .FieldType "Efield"
    .Frequency "5"
    .Create
End With
```

---

## 2. 时域监视器 (TimeMonitor 0D/1D/2D/3D)

用于记录时域求解器运行过程中的探针信号和场快照。

| 对象 | 维度 | 用途 |
|------|------|------|
| `TimeMonitor0D` | 点 | 单点电压/电流/场探针 |
| `TimeMonitor1D` | 曲线 | 沿线的场分布 |
| `TimeMonitor2D` | 面 | 面上的场分布 |
| `TimeMonitor3D` | 体 | 体场分布 |

### TimeMonitor0D 最简示例

```vba
With TimeMonitor0D
    .Reset
    .Name "probe1"
    .SetPosition "10", "0", "5"
    .FieldType "Efield"
    .Create
End With
```

---

## 3. 电压/电流监视器 (VoltageMonitor / CurrentMonitor)

用于 CST 后处理中计算电压和电流（主要用于电路级结果）。

### 最简示例

```vba
With VoltageMonitor
    .Reset
    .Name "V_port1"
    .Create
End With

With CurrentMonitor
    .Reset
    .Name "I_port1"
    .Create
End With
```

---

## 4. 远场监视器 (FarfieldMonitor)

频域专用的宽带远场监视器。

### 最简示例

```vba
With FarfieldMonitor
    .Reset
    .Name "farfield_broadband"
    .SetRange "2", "12"
    .Create
End With
```

---

## 5. 探针 (Probe)

在指定点记录场信号。

### 最简示例

```vba
With Probe
    .Reset
    .Name "E_probe"
    .SetPosition "0", "0", "5"
    .FieldType "Efield"
    .Create
End With
```

---

## 6. 粒子监视器 (ParticleMonitor / PIC)

用于粒子工作室 (Particle Studio) 和 PIC 求解器。

| 对象 | 用途 |
|------|------|
| `ParticleMonitor` | 通用粒子监视器 |
| `PIC2DMonitor` | 2D PIC 场监视器 |
| `PICPhaseSpaceMonitor` | PIC 相空间监视器 |
| `PICPositionMonitor` | PIC 位置监视器 |

---

## 监视器选择参考

| 需要什么结果 | 监视器类型 | 求解器 |
|-------------|-----------|--------|
| 天线远场方向图 | Monitor (Farfield) | TD/FD |
| S 参数 | (端口自带，无需额外监视器) | TD/FD |
| 3D 场分布快照 | Monitor (Efield/Hfield) | TD/FD |
| 宽带远场 | FarfieldMonitor | FD |
| 单点电压/电流 | VoltageMonitor / CurrentMonitor | TD/FD |
| 单点探针信号 | TimeMonitor0D | TD |
| 微粒轨迹 | ParticleMonitor | PS |
