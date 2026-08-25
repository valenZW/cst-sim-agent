# VBA 语法速查 — 网格 (Mesh)

> 源文档: `special_vbamesh/` (3) + MeshSettings

---

## 1. MeshSettings (全局网格设置)

### 关键参数

| 设置 | 参数 | 默认值 | 说明 |
|------|------|--------|------|
| `.SetMeshType` | enum | — | "Hex" / "Tet" / "Surface" |
| `.Set "StepsPerWaveNear"` | string int | — | 近场每波长步数 |
| `.Set "StepsPerWaveFar"` | string int | — | 远场每波长步数 |
| `.Set "StepsPerBoxNear"` | string int | — | 近场每盒步数 |
| `.Set "StepsPerBoxFar"` | string int | — | 远场每盒步数 |
| `.Set "MinStep"` | string double | "0" | 最小网格步长 (mm) |

### 最简示例

```vba
With MeshSettings
    .SetMeshType "Hex"
    .Set "StepsPerWaveNear", "15"
    .Set "StepsPerWaveFar", "10"
    .Set "StepsPerBoxNear", "10"
    .Set "StepsPerBoxFar", "5"
End With
```

```vba
' 四面体网格
With MeshSettings
    .SetMeshType "Tet"
    .Set "StepsPerWaveNear", "4"
    .Set "StepsPerWaveFar", "4"
    .Set "MinStep", "0"
End With
```

### GPT

- **StepsPerWaveNear**: 电磁波一个波长内的网格分割数，值越大越精确（15-30 适合大多数天线）
- **StepsPerWaveFar**: 远场区域（开放边界）的密度，通常取 Near 的 1/2 ~ 2/3
- **StepsPerBoxNear/Far**: 几何结构边缘的分割数，影响几何细节捕捉

---

## 2. Mesh (网格对象)

### 关键方法

| 方法 | 参数 | 说明 |
|------|------|------|
| `.MeshType` | enum | "Tetrahedral" / "Hexahedral" / "Surface" |
| `.SetCreator` | enum | "High Frequency" 等 |

### 最简示例

```vba
With Mesh
    .MeshType "Tetrahedral"
    .SetCreator "High Frequency"
End With
```

---

## 3. MeshAdaption3D (六面体自适应网格)

### 关键方法

| 方法 | 参数 | 说明 |
|------|------|------|
| `.SetMaxNumberOfPasses` | int | 最大自适应轮数 |
| `.SetAccuracy` | double | 收敛精度目标 |

---

## 4. 局部网格加密 (Local Mesh Properties)

局部加密通过创建命名的 Mesh Group 并设置参数实现。

### 最简示例

```vba
' 创建局部网格组
With MeshSettings
    .NewLocalMeshGroup "feedline_refinement"
    .Set "StepsPerWaveNear", "30"
    .Set "MinStep", "0.1"
End With

' 将实体加入网格组
With MeshSettings
    .AddToMeshGroup "feedline_refinement", "component1:feedline"
End With
```

### ⚠️ 已踩坑

| 假方法/参数 | 原因 |
|-------------|------|
| `RatioLimitGeo` | CST 2026 无此方法 |
| `SmallestMeshStepAbs` | CST 2026 无此方法 |
| `LocalMeshProperties` | 应通过 MeshSettings 对象操作 |

---

## 网格选择参考

| 场景 | 推荐网格 | 原因 |
|------|---------|------|
| 微带天线 | Hex (六面体) | 规则几何，时域默认，速度快 |
| 复杂三维天线/连接器 | Tet (四面体) | 自适应加密，复杂面拟合好 |
| 薄层结构 | Surface+Hex/Tet | 面网格先处理薄层 |
| 电大RCS | Surface (面网格) | IE 求解器只需面 |
