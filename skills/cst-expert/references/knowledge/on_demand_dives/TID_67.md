# TID 67: Indoor Factory Propagation
> 标签: High Frequency, Asymptotic, Channel Simulation, Network Simulation, MIMO
> 文件: Indoor Factory Propagation.cst (20879KB)

## 设计参数

| 参数名 | 默认值 | 说明 |
|--------|--------|------|
| AGV_position | 0 |  |
| alpha | 0 | Rotation angle of E-field Vector (relative to x-axis) |
| theta | 0 | spherical angle of incident plane wave |
| phi | 0 | spherical angle of incident plane wave |

## 求解器配置

- **求解器类型**: Frequency Domain, Integral Equation, Asymptotic
- **频率范围**: "3.4", "3.6"
- **Method**: "Surface Mesh"

## 网格设置

- **SetMeshType**: "All"
- **Set**: "Transform", "1", "0", "0", "0", "0", "-1", "0", "1", "0"

## 边界条件

- Xmin="expanded open"
- Xmax="expanded open"
- Ymin="expanded open"
- Ymax="expanded open"
- Zmin="expanded open"
- Zmax="expanded open"
- Xsymmetry="none"
- Ysymmetry="none"
- Zsymmetry="none"

## 其他关键操作

- Mesh.SetCreator: "High Frequency"
- Group.AddItem: "solid$ReducedModel_FactoryGeometry/component1:window1", "Excluded from Simulation"
- Group.AddItem: "solid$ReducedModel_FactoryGeometry/component1:window1_1", "Excluded from Simulation"
- Group.AddItem: "solid$ReducedModel_FactoryGeometry/component1:window1_1_1_1", "Excluded from Simulation"
- Group.AddItem: "solid$ReducedModel_FactoryGeometry/component1:window1_1_2_1", "Excluded from Simulation"
- Group.AddItem: "solid$ReducedModel_FactoryGeometry/component1:window1_1_3_1", "Excluded from Simulation"
- Group.Add: "ReducedModel_FactoryGeometry_meshgroup4", "mesh"
- Group.AddItem: "solid$ReducedModel_FactoryGeometry/component1:window1", "ReducedModel_FactoryGeometry_meshgroup4"
- Group.AddItem: "solid$ReducedModel_FactoryGeometry/component1:window1_1", "ReducedModel_FactoryGeometry_meshgroup4"
- Group.AddItem: "solid$ReducedModel_FactoryGeometry/component1:window1_1_1_1", "ReducedModel_FactoryGeometry_meshgroup4"
- Group.AddItem: "solid$ReducedModel_FactoryGeometry/component1:window1_1_2_1", "ReducedModel_FactoryGeometry_meshgroup4"
- Group.AddItem: "solid$ReducedModel_FactoryGeometry/component1:window1_1_3_1", "ReducedModel_FactoryGeometry_meshgroup4"
- 变换: "simpleAGV"
- 变换: "ffs2"
- 变换: "ffs2"
- ... (共 18 项)

---
> 共 30 条 VBA 操作 | 提取自 ModelHistory.json