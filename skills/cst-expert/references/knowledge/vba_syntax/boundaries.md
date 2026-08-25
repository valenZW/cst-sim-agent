# VBA 语法速查 — 边界条件 (Boundaries)

> 源文档: `special_vbasolver/special_vbasolver_boundary_object.htm`

---

## Boundary 对象

用于设置计算域的边界条件类型（开放、电壁、磁壁、周期等）。

### 边界类型

| 枚举值 | 物理含义 | 适用场景 |
|--------|---------|----------|
| "expanded open" | 扩展开放边界 (PML/ABC，推荐) | 天线、辐射、RCS 散射 |
| "open (add space)" | 开放 + 自动扩展空间（旧版枚举） | 部分 CST 版本支持；新版推荐用 "expanded open" |
| "Electric" | 理想电壁 (Et=0) | 波导壁、金属腔 |
| "Magnetic" | 理想磁壁 (Ht=0) | 对称面 |
| "Periodic" | 周期边界 | FSS、阵列单元 |
| "Conducting Wall" | 有耗电壁 | 非理想金属边界 |
| "Unit Cell" | Floquet 单元边界 | 超材料、频率选择表面 |
| "Thermal" | 热边界 | 热仿真 |

### 关键方法

| 方法 | 参数 | 说明 |
|------|------|------|
| `.Xmin` | enum | X 最小面边界类型 |
| `.Xmax` | enum | X 最大面边界类型 |
| `.Ymin` | enum | Y 最小面边界类型 |
| `.Ymax` | enum | Y 最大面边界类型 |
| `.Zmin` | enum | Z 最小面边界类型 |
| `.Zmax` | enum | Z 最大面边界类型 |

> **无 `.Reset` / `.Create` / `.ReflectionLevel`**：Boundary 是全局设置对象，没有这些方法（实测 `.Reset` 报 `(10091) no such property or method`）。直接对 `.Xmin` 等赋值即生效；PML 反射水平不在此对象上设置。

### 最简示例 (天线 — 全开放)

```vba
With Boundary
    .Xmin "expanded open"
    .Xmax "expanded open"
    .Ymin "expanded open"
    .Ymax "expanded open"
    .Zmin "expanded open"
    .Zmax "expanded open"
End With
```

### 最简示例 (波导 — 端口+电壁)

```vba
With Boundary
    .Xmin "open"      ' 端口面
    .Xmax "open"      ' 端口面
    .Ymin "electric"  ' 波导侧壁
    .Ymax "electric"  ' 波导侧壁
    .Zmin "electric"  ' 波导上下壁
    .Zmax "electric"  ' 波导上下壁
End With
```

### 最简示例 (周期结构 — FSS 单元)

```vba
With Boundary
    .Xmin "unit cell"
    .Xmax "unit cell"
    .Ymin "unit cell"
    .Ymax "unit cell"
    .Zmin "expanded open"
    .Zmax "expanded open"
End With
```

---

## 对称面设置

当结构具有对称性时，可利用对称面减少计算量：

```vba
With Boundary
    .Xmin "expanded open"
    .Xmax "expanded open"
    .Ymin "magnetic"   ' Ymin 面对称面，磁壁
    .Ymax "expanded open"
    .Zmin "expanded open"
    .Zmax "expanded open"
End With
```

### ⚠️ 注意

- **推荐 `"expanded open"`**：CST 会自动根据模型计算合适的自由空间距离，实测可用；`"open (add space)"` 为旧版枚举，部分 CST 版本已失效
- **对称面**：电壁用于切向电场为零的对称面，磁壁用于切向磁场为零的对称面
- **无需 `.Reset` / `.Create` / `.ReflectionLevel`**：Boundary 直接赋值即生效，PML 反射水平不在此对象上设置
