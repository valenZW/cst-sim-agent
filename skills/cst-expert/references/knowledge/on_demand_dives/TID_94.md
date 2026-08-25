# TID 94: Brick Resonator
> 标签: High Frequency, Eigenmode, TET
> 文件: Brick Resonator.cst (145KB)

## 设计参数

| 参数名 | 默认值 | 说明 |
|--------|--------|------|
| c | 20 | Height |
| b | 17 | Width |
| a | 13 | Length |

## 几何建模步骤

| 类型 | 名称 | 材料 | 尺寸 |
|------|------|------|------|
| Brick | "Box" | ? | "0", "a", "0", "b", "0", "c" |

## 求解器配置

- **求解器类型**: Eigenmode
- **频率范围**: "10", "20"

## 网格设置

- **SetMeshType**: "Unstr"
- **Set**: "UseDC", "0"

## 边界条件

- Xmin="electric"
- Xmax="electric"
- Ymin="electric"
- Ymax="electric"
- Zmin="electric"
- Zmax="electric"
- Xsymmetry="none"
- Ysymmetry="none"
- Zsymmetry="none"

## 其他关键操作

- Mesh.SetCreator: "High Frequency"
- Mesh.MeshType: "PBA"
- Mesh.SetCreator: "High Frequency"
- Mesh.SetCreator: "High Frequency"
- Mesh.SetCreator: "High Frequency"
- Mesh.MeshType: "Tetrahedral"
- Mesh.SetCreator: "High Frequency"
- Mesh.MeshType: "PBA"
- Mesh.SetCreator: "High Frequency"
- Mesh.SetCreator: "High Frequency"
- Mesh.MeshType: "Tetrahedral"
- Mesh.MeshType: "Tetrahedral"
- Mesh.SetFlavor: "High Frequency"
- Mesh.SetCreator: "High Frequency"

---
> 共 24 条 VBA 操作 | 提取自 ModelHistory.json