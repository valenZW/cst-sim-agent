# VBA 语法速查 — 端口 (Ports)

> 源文档: `special_vbaports/` (8文件)

---

## 1. Port (波导端口 / Waveguide Port)

用于在导体边界面上定义波导端口，CST 会自动求解端口模式（Quasi-TEM/TE/TM）。

### 关键方法

| 方法 | 参数 | 默认值 | 说明 |
|------|------|--------|------|
| `.Reset` | — | — | 重置所有设置 |
| `.PortNumber` | int | — | 端口编号 |
| `.Label` | string | — | 端口名称 |
| `.NumberOfModes` | int | 1 | 求解的模式数量 |
| `.AdjustPolarization` | bool | False | 是否自动调整极化方向 |
| `.PolarizationAngle` | double | 0.0 | 极化角 (度) |
| `.ReferencePlaneDistance` | double | 0 | 参考面距离 |
| `.Coordinates` | enum | "Free" | 坐标类型 ("Free"/"Full") |
| `.Orientation` | enum | — | 端口方向 ("xmin"/"xmax"/"ymin"/"ymax"/"zmin"/"zmax") |
| `.PortOnBound` | bool | True | 端口是否在边界面上 |
| `.Xrange` / `.Yrange` / `.Zrange` | string, string | — | 端口几何范围（取2个坐标轴） |
| `.SingleEnded` | bool | False | 单端模式 |
| `.WaveguideMonitor` | bool | False | 波导监视器 |
| `.Create` | — | — | 创建端口 |
| `.Delete` | string name | — | 删除指定编号的端口 |

### 最简示例

```vba
With Port
    .Reset
    .PortNumber "1"
    .Label "feed_port"
    .NumberOfModes "1"
    .Coordinates "Free"
    .Orientation "xmin"
    .PortOnBound "True"
    .Xrange "0", "0"
    .Yrange "-5", "5"
    .Zrange "-2", "3"
    .Create
End With
```

### 删除端口

```vba
Port.Delete "1"
```

### ⚠️ 已踩坑

- **端口模式识别问题**：当馈线尺寸远小于端口开口时，CST 可能识别为 TM/TE 波导模式而非 Quasi-TEM 微带模式，导致阻抗异常（Z=3000Ω 而非 ~50Ω）。解决方案：改用 DiscretePort
- **端口尺寸规则**：宽度方向两侧各留 5×h（基板厚度），高度方向从地到导体上方 5×h
- **`.PortNumber` 后面必须是整数对应到端口编号**

---

## 2. DiscretePort (离散端口)

直接在两个点之间定义集中参数激励，无需模式求解。适用于微带线、同轴馈电等。

### 关键方法

| 方法 | 参数 | 默认值 | 说明 |
|------|------|--------|------|
| `.Reset` | — | — | 重置 |
| `.PortNumber` | string int | — | 端口编号 |
| `.Type` | enum | — | "SParameter" / "Voltage" / "Current" |
| `.Label` | string | — | 标签 |
| `.Impedance` | string double | — | 参考阻抗 (Ω) |
| `.SetP1` | bool, string x, string y, string z | — | 起点（Pick + 坐标） |
| `.SetP2` | bool, string x, string y, string z | — | 终点 |
| `.InvertDirection` | bool | False | 反转方向 |
| `.LocalCoordinates` | bool | False | 使用局部坐标 |
| `.Monitor` | bool | True | 启用监视器 |
| `.Radius` | double | 0.0 | 端口半径 |
| `.Wire` | string | "" | 关联导线 |
| `.Position` | enum | "end1" | 位置 ("end1"/"end2"/"middle") |
| `.Create` | — | — | 创建 |

### 最简示例

```vba
With DiscretePort
    .Reset
    .PortNumber "1"
    .Type "SParameter"
    .Label "microstrip_feed"
    .Impedance "50"
    .SetP1 "True", "-10", "0", "0.8"
    .SetP2 "True", "-10", "0", "0"
    .InvertDirection "False"
    .LocalCoordinates "False"
    .Monitor "True"
    .Radius "0.0"
    .Create
End With
```

### ⚠️ 注意

- **所有参数传入字符串**：坐标和阻抗用引号包围（如 `"50"` 而非 `50`）
- **S-Parameter 类型包含内部电阻**用于计算固定参考阻抗的 S 参数
- **适用于**：微带线终端、同轴馈电、任何不需要模式求解的场合
- **不适用于**：需要精确端口模式场分布的场景（此时用波导端口）

---

## 3. DiscreteFacePort (面离散端口)

在导体面上定义分布式的离散端口，用于面电流激励。

### 关键方法

| 方法 | 说明 |
|------|------|
| `.Reset` | 重置 |
| `.PortNumber` | 端口编号 |
| `.Type` | "SParameter" |
| `.Label` | 标签 |
| `.Impedance` | 参考阻抗 |
| `.SetEdge` | 设置端口所跨的边 |
| `.Create` | 创建 |

---

## 4. FloquetPort (Floquet 端口)

用于周期性结构（FSS、超材料等）的周期边界端口。

### 关键方法

| 方法 | 说明 |
|------|------|
| `.Reset` | 重置 |
| `.PortNumber` | 端口编号 |
| `.NumberOfModes` | Floquet 模式数 |
| `.SetZminAlpha` / `.SetZminBeta` | 相位扫描角设置 |
| `.Create` | 创建 |

---

## 5. 其他端口类型

| 对象 | 文件 | 用途 |
|------|------|------|
| PlaneWave | `special_vbaports_planewave_object.htm` | 平面波激励 |
| FarfieldSource | `farfieldsource_object.htm` | 远场源（由远场反推激励） |
| FieldSource | `special_vbaports_fieldsource_object.htm` | 近场源 |
| CablePort | `special_vbaports_cable_port_object.htm` | Cable Studio 线缆端口 |
