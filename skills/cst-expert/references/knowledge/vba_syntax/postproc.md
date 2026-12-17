# VBA 语法速查 — 远场计算/后处理 (Post-processing)

> 源文档: `special_vbapostproc/`（FarfieldCalculator、FarfieldPlot）
> 已验证可用（FDFD 平板 RCS 对照验证）
> 经验教训见 `../../common-pitfalls.md` §H1「FDFD 全波方向性 RCS 提取（FarfieldCalculator）」（BP-015）

---

## 1. 远场监视器（求解前定义）

⚠️ **用 `.FieldType "Farfield"`，不是 `.Dimension "Farfield"`**（后者只收 plane/volume，会报 "Invalid dimension"）。

```vba
With Monitor
    .Reset
    .Name "farfield (f=10)"
    .FieldType "Farfield"
    .Frequency "10"
    .Create
End With
```

## 2. 方向性远场/RCS 求值（FarfieldCalculator）⭐

从已解场提取**指定方向**的 RCS 值（FDFD/时域全波，最可靠）。

### 2.1 GetList 方向求值（推荐）

```python
fc = m3d.FarfieldCalculator
tp = r'Farfields\farfield (f=10) [pw]'

fc.Reset()
fc.AddListEvaluationPoint('0', '0', '1', 'spherical', 'frequency', '10')
fc.CalculateList(tp, 'farfield')
r = fc.GetList('rcs', 'spherical abs')   # ← 关键枚举
```

**resultType 枚举**（官方文档原值，小写）：
`"directivity"` / `"gain"` / `"realized gain"` / `"efield"` / `"epattern"` / `"hfield"` / `"pfield"` / `"rcs"`(m²) / `"rcsunits"` / `"rcssw"`(λ²)

**fieldComponent 枚举** = `<坐标系> <极化> <分量> <复数分量>` 空格连接：
- `<Coord.System>`: `"spherical"`, `"ludwig2ae"`, `"ludwig2ea"`, `"ludwig3"`
- `<Polarization>`: `"linear"`, `"circular"`, `"slant"`, `"abs"`
- `<Component>`: `"theta"`, `"phi"`, `"vertical"`, `"horizontal"`, `"copolar"`, ...
- `<ComplexComp.>`: `"abs"`, `"phase"`, `"re"`, `"im"`
- 矢量幅值: `"spherical abs"`；分量: `"spherical linear theta abs"`

**AddListEvaluationPoint 签名**：
`(polarAngleInDegree, lateralAngleInDegree, radiusInMeters, coordinateSystem, tf_type, freq_time)`
- coordinateSystem: `"spherical"`
- tf_type: `"frequency"`（**不是** "farfield"）
- freq_time: 频率值字符串 `"10"`

### 2.2 GetTotalRCS（⚠️ 慎用）

```python
r = fc.GetTotalRCS(tp, '10', 'm2')   # 单位是 "m2"，不是 "m^2"/"sm"
```

⚠️ **GetTotalRCS 返回的不是 θ=0 方向单站值**——实测裸 PEC 100mm 板应 +1.45 dBsm，GetTotalRCS 给 -16.79。它是"总量"类指标，**不要用于方向性对比**。

## 3. 已验证的 RCS 对照（FDFD 平板）

| 配置 | GetList('rcs','spherical abs') @θ=0 | 理论 |
|------|:--:|:--:|
| 裸 PEC 100×100mm 板 | 1.567 m² = 1.95 dBsm | 4πA²/λ² = 1.396 m² = 1.45 dBsm ✓ |

方向性 RCS 提取物理正确；GetTotalRCS 不可用于方向对比。

## 4. 其他远场后处理对象

- `FarfieldPlot` — 远场绘图（`special_vbapostproc_farfieldploto.htm`）
- `FarfieldArray` — 阵列方向图
- `ResultTree.GetFileFromTreeItem(tp)` — 返回远场 `.ffm` 文件路径（二进制，不可直接解析）

## 4b. SBR 远场表格导出的 RCS 提取（实测验证）⭐

SBR 求解器跑完自动导出 `Export/Farfield/farfield_HP(1).txt` 与 `farfield_VP(1).txt`。
每文件 181 行（θ 0-180 步1，φ=0），列：`f, phi_inc, theta_inc, phi_obs, theta_obs, Re{Ephi}, Im{Ephi}, Re{Etheta}, Im{Etheta}`。

**提取公式（与 CST 原生 RCS 全角一致，maxerr 0.0005 dB = 舍入）：**

| 量 | 公式 | 数据来源 |
|----|------|---------|
| RCS_HP | `10·log10(4π·|Ephi|²)` | **farfield_HP(1).txt** |
| RCS_VP | `10·log10(4π·|Etheta|²)` | **farfield_VP(1).txt** |

⚠️ 关键坑：VP 必须用 **VP 文件**的 Etheta，不是 HP 文件的 Etheta（差 ~24 dB）。HP 文件里也有 Etheta 列，但那是 HP 入射的交叉极化，不是 VP 同极化。

## 5. 已踩坑

| 坑 | 说明 |
|----|------|
| `.Dimension "Farfield"` | Monitor 只收 plane/volume，远场用 `.FieldType "Farfield"` |
| `GetTotalRCS` 单位 "m^2"/"sm" | 报 "Invalid RCSUnit"，合法值是 `"m2"` |
| `GetTotalRCS` 用于方向对比 | ❌ 它不是 θ=0 单站值 |
| `GetList` resultType 大写 "RCS" | 报错，合法是小写 `"rcs"` |
| `AddListEvaluationPoint` tf_type="farfield" | 报 "Invalid time/frequency type"，用 `"frequency"` |
