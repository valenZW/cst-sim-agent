# TID 93: Brick Resonator Optimized
> 标签: High Frequency, Eigenmode, TET, Optimizer
> 文件: Brick Resonator Optimized.cst (141KB)

## 设计参数

| 参数名 | 默认值 | 说明 |
|--------|--------|------|
| c | 20.482865559504 | Height |
| b | 21.984676280708 | Width |
| a | 12.107864654118 | Length |

## 几何建模步骤

| 类型 | 名称 | 材料 | 尺寸 |
|------|------|------|------|
| Brick | "Box" | ? | "0", "a", "0", "b", "0", "c" |

## 求解器配置

- **求解器类型**: Eigenmode
- **频率范围**: "10", "20"
- **SetMethod**: "AKS"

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
- Mesh.SetCreator: "High Frequency"
- Mesh.SetCreator: "High Frequency"
- Mesh.MeshType: "Tetrahedral"
- Mesh.SetCreator: "High Frequency"
- Mesh.MeshType: "Tetrahedral"
- EigenmodeSolver.SetMethodType: "Classical (Lossless)", "Tet"

---
> 共 47 条 VBA 操作 | 提取自 ModelHistory.json