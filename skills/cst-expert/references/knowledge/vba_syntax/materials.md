# VBA 语法速查 — 材料 (Materials)

> 源文档: `special_vbalayer/materiallibrary_object.htm`

---

## 1. Material (定义新材料)

材料通过 VBA 的 `Material` 对象定义，可设置介质/金属属性。

### 关键方法（从操作日志和文档推断）

| 方法 | 参数 | 说明 |
|------|------|------|
| `.Reset` | — | 重置 |
| `.Name` | string | 材料名称 |
| `.Folder` | string | 存放文件夹，"" 即根目录 |
| `.Type` | enum | "Normal" / "PEC" / "Anisotropic" 等 |
| `.Epsilon` | string | 相对介电常数 εr |
| `.Mue` | string | 相对磁导率 μr |
| `.Sigma` | string | 电导率 (S/m) |
| `.TanD` | string | 介电损耗角正切 tanδ |
| `.TanDFrequency` | string | tanδ 的参考频率 (GHz) |
| `.ThermalConductivity` | string | 热导率 (W/K/m) |
| `.MassDensity` | string | 质量密度 (kg/m³) |
| `.Colour` | string R, string G, string B | RGB 颜色 |
| `.Create` | — | 创建材料 |

### 最简示例 (介质基板)

```vba
With Material
    .Reset
    .Name "Rogers RO4350B"
    .Folder ""
    .Type "Normal"
    .Epsilon "3.48"
    .Mue "1.0"
    .Sigma "0.0"
    .TanD "0.0037"
    .TanDFrequency "10.0"
    .ThermalConductivity "0.62"
    .MassDensity "1860"
    .Colour "0.8", "0.8", "0.6"
    .Create
End With
```

### 最简示例 (金属导体)

```vba
With Material
    .Reset
    .Name "Copper"
    .Folder ""
    .Type "Normal"
    .Epsilon "1.0"
    .Mue "1.0"
    .Sigma "5.8e7"
    .Colour "1.0", "0.6", "0.2"
    .Create
End With
```

---

## 2. MaterialLibrary (材料库操作)

从 CST 内置材料库加载或更新材料。

### 关键方法

| 方法 | 参数 | 返回 | 说明 |
|------|------|------|------|
| `LoadMaterialFromLibrary` | name matName, name folderName, bool Replace | bool | 从库加载材料 |
| `UpdateMaterialPropertiesFromLibrary` | name modelerMat, name libraryMat | bool | 更新材料属性 |
| `UpdateAllMaterialsFromLibrary` | — | bool | 更新项目中所有材料 |

### 最简示例

```vba
' 从库加载 RO4350B
MaterialLibrary.LoadMaterialFromLibrary "RO4350B", "", True
```

---

## 3. 将材料分配给几何体

通过 `ChangeMaterial` 或直接在 Brick 等几何对象的 `.Material` 属性中指定。

### 最简示例

```vba
' 方式1: 在创建几何时指定
With Brick
    .Reset
    .Name "substrate"
    .Material "Rogers RO4350B"
    ' ... 尺寸设置 ...
    .Create
End With

' 方式2: 创建后修改材料
Solid.ChangeMaterial "component1:substrate", "Rogers RO4350B"
```
