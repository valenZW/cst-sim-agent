# TID 66: ISAR of a Ship
> 标签: High Frequency, Asymptotic, Ship, RCS, ISAR
> 文件: ISAR of a Ship.cst (2902KB)

## 设计参数

| 参数名 | 默认值 | 说明 |
|--------|--------|------|
| freq | 16 |  |

## 组件结构

- **component1**
- **component2**

## 几何建模步骤

| 类型 | 名称 | 材料 | 尺寸 |
|------|------|------|------|
| Cylinder | "ant1" | "PEC" | ".3", "0", "z", ".5", "12.5" |
| Brick | "solid3" | "Vacuum" | "0.1", "20.1", "-18.7", "22.8", "-1.5", "0" |
| Brick | "solid3" | "PEC" | "44.1", "54.2", "-4.7", "4.7", "0", "7" |
| Brick | "solid4" | "PEC" | "20.1", "21.9", "-7.8", "-3.9", "0", "1.5" |
| Brick | "solid5" | "PEC" | "26.3", "44.7", "-7", "7", "0", "3.2" |
| Brick | "solid6" | "PEC" | "xp(2)", "4.8", "-7", "yp(2)", "0", "4" |
| Brick | "solid8" | "Vacuum" | "-5.1", "31", "7.7", "11.5", "-0.8", "0" |
| Cylinder | "solid8" | "PEC" | "0.5", "0", "z", "0", "13.1" |
| Cylinder | "solid9" | "PEC" | "0.5", "0", "z", "0", "5" |
| Brick | "solid10" | "PEC" | "-17.5", "-16.7", "-1.1", "1.1", "0", "1" |
| Brick | "solid11" | "PEC" | "xp(3)", "xp(4)-0.5", "yp(3)", "yp(4)", "0", "0.8" |
| Brick | "solid13" | "PEC" | "-5.4", "-2.3", "-8", "8", "0", "1.8" |
| Brick | "solid14" | "PEC" | "-3", "1.8", "-9", "9", "0", "0" |
| Brick | "solid19" | "PEC" | "0.8", "8.2", "-4", "4", "0", "1" |
| Brick | "solid21" | "PEC" | "-3.5", "-3.4", "-2", "2", "-0.4", "0" |
| Cylinder | "solid22" | "PEC" | "0.15", "0", "z", "0", "9" |
| Brick | "solid15" | "PEC" | "xp(7)", "xp(8)", "yp(8)", "yp(7)", "0", "zp(9)" |
| Brick | "solid16" | "PEC" | "xp(10)", "xp(11)", "yp(10)", "yp(11)", "0", "0.2" |

## 求解器配置

- **求解器类型**: Frequency Domain, Integral Equation, Asymptotic
- **频率范围**: "1", "freq"
- **AccuracyHex**: "1e-6"
- **AccuracySrf**: "1e-2"
- **AccuracyTet**: "1e-4"
- **MaxCPUs**: "2"
- **MeshAdaptionHex**: "False"
- **MeshAdaptionTet**: "True"
- **Method**: "Surface Mesh"
- **ModesOnly**: "False"
- **NormingImpedance**: "50"
- **OrderSrf**: "First"
- **OrderTet**: "Second"

## 端口设置

- **DiscretePort #"1"**: PortNumber="1", Type="SParameter", Impedance="50.0", Voltage="1.0"
- **DiscretePort #"2"**: PortNumber="2", Type="SParameter", Impedance="50.0", Voltage="1.0"
- **DiscretePort #"2"**: PortNumber="2", Type="SParameter", Impedance="50.0", Voltage="1.0"

## 监视器

- Monitor ""e-field (t=0..2e-7(1e-8))""
- Monitor ""farfield (f=17)"" @ "17"
- Monitor ""farfield (f=28)"" @ "28"
- Monitor ""h-field (f=28)"" @ "28"
- Monitor ""e-field (f=28)"" @ "28"
- Monitor "?"
- Monitor ""e-field (f=1)"" @ "1"
- Monitor "?"
- Monitor ""h-field (f=1)"" @ "1"
- Monitor "?"
- Monitor ""farfield (f=1)"" @ "1"
- Monitor "?"
- Monitor ""farfield (f=.05)"" @ ".05"
- Monitor "?"
- Monitor ""h-field (f=.05)"" @ ".05"
- Monitor "?"
- Monitor ""e-field (f=.025)"" @ ".025"
- Monitor "?"
- Monitor ""h-field (f=.025)"" @ ".025"
- Monitor ""farfield (f=.05)"" @ "0.025"
- Monitor "?"
- Monitor ""e-field (f=.0125)"" @ ".0125"
- Monitor "?"
- Monitor ""h-field (f=.0125)"" @ ".0125"
- Monitor ""farfield (f=.05)"" @ "0.0125"
- Monitor ""h-field (f=0.05)"" @ "0.05"
- Monitor ""h-field (f=0.05)"" @ "0.05"
- Monitor ""farfield (f=0.05)"" @ "0.05"
- Monitor "?"
- Monitor ""h-field (f=0.025)"" @ "0.025"
- Monitor "?"
- Monitor ""farfield (f=0.025)"" @ "0.025"
- Monitor ""e-field (f=156.8)"" @ "156.8"
- Monitor ""h-field (f=156.8)"" @ "156.8"
- Monitor ""farfield (f=156.8)"" @ "156.8"
- Monitor ""e-field (f=freq)"" @ "freq"
- Monitor ""h-field (f=freq)"" @ "freq"
- Monitor ""farfield (f=freq)"" @ "freq"

## 边界条件

- Xmin="electric"
- Xmax="electric"
- Ymin="electric"
- Ymax="electric"
- Zmin="expanded open"
- Zmax="electric"
- Xsymmetry="none"
- Ysymmetry="none"
- Zsymmetry="none"
- Layer="4"
- Reflection="0.0001"
- Progression="parabolic"
- MinimumLinesDistance="5"
- MinimumDistancePerWavelength="8"
- ActivePMLFactor="1.0"
- Ymin="expanded open"
- Xmin="expanded open"
- Xmax="expanded open"
- Ymax="expanded open"
- Xmin="open"
- Xmax="open"
- Ymin="open"
- Ymax="open"
- Ysymmetry="magnetic"
- Zmax="open"
- XminThermal="isothermal"
- XmaxThermal="isothermal"
- YminThermal="adiabatic"
- YmaxThermal="isothermal"
- ZminThermal="isothermal"
- ZmaxThermal="isothermal"
- ApplyInAllDirections="False"
- YminThermal="isothermal"
- XsymmetryThermal="none"
- YsymmetryThermal="none"
- ZsymmetryThermal="none"
- XminTemperature=""
- XminTemperatureType="None"
- XmaxTemperature=""
- XmaxTemperatureType="None"
- YminTemperature=""
- YminTemperatureType="None"
- YmaxTemperature=""
- YmaxTemperatureType="None"
- ZminTemperature=""
- ZminTemperatureType="None"
- ZmaxTemperature=""
- ZmaxTemperatureType="None"
- Zmin="open"
- ApplyInAllDirections="True"

## 其他关键操作

- Curve.NewCurve: "curve1"
- 变换: "component1"
- 变换: "component1:ant1"
- Port.Delete: "2"
- Port.Delete: "1"
- Monitor.Delete: "e-field (t=0..2e-7(1e-8))"
- Monitor.Delete: "farfield (f=28)"
- Port.Delete: "2"
- Monitor.Delete: "e-field (f=.0125)"
- Monitor.Delete: "h-field (f=.0125)"
- Monitor.Delete: "h-field (f=0.05)"
- Monitor.Delete: "farfield (f=.05)"
- Port.Delete: "1"
- Port.Delete: "2"
- 变换: "component1:solid8"
- ... (共 56 项)

---
> 共 402 条 VBA 操作 | 提取自 ModelHistory.json