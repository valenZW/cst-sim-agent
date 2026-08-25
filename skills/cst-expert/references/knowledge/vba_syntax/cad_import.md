# VBA 语法速查 — CAD 导入导出

> 源文档: `common_vbaimpexp/` (24) + `special_vbaimpexp/` (3)

---

## 1. STEP 导入

### 关键方法

| 方法 | 参数 | 默认值 | 说明 |
|------|------|--------|------|
| `.Reset` | — | — | 重置导入选项 |
| `.FileName` | string path | "" | 导入文件路径 |
| `.Id` | string int | — | 唯一 ID（同文件多次导入时递增） |
| `.Version` | string double | — | 导入过滤器版本（最新: "11.0"） |
| `.Healing` | bool | False | 导入后自动修复几何 |
| `.ScaleToUnit` | bool | — | 自动缩放到当前单位 |
| `.ImportToActiveCoordinateSystem` | bool | False | 导入到活动坐标系 |
| `.Curves` | bool | False | 导入曲线 |
| `.ImportAttributes` | bool | False | 导入属性（名称/颜色等） |
| `.Read` | — | — | 执行导入 |

### 最简示例

```vba
With STEP
    .Reset
    .FileName "<your STEP file path>"
    .Id "1"
    .Version "11.0"
    .Healing "False"
    .ScaleToUnit "True"
    .ImportToActiveCoordinateSystem "False"
    .Curves "False"
    .ImportAttributes "False"
    .Read
End With
```

### 导出

```vba
With STEP
    .Reset
    .FileName ".\output.stp"
    .Write
End With
```

### ⚠️ 注意

- **Version 向后兼容**：设为 "11.0" 是最新版，老版本如 "8.5"
- **Healing**：导入复杂几何时建议开启，但会增加时间
- **ScaleToUnit**：强烈推荐开启，避免单位不匹配

---

## 2. 其他 CAD 格式

CST 支持以下格式的导入导出，语法与 STEP 对象一致（对象名不同）：

| 格式 | VBA 对象 | 来源 |
|------|---------|------|
| IGES | `IGES` | `common_vbaimp_exp_iges.htm` |
| SAT (ACIS) | `SAT` | — |
| STL | `STL` | — |
| DXF | `DXF` | — |
| Gerber | `Gerber` | — |
| CATIA V5 | `CATIA` | — |
| Pro/ENGINEER | `ProE` | — |
| SolidWorks | `SolidWorks` | — |
| Parasolid | `Parasolid` | — |
| Siemens NX | `NXMetric` | — |

### 通用模式

所有 CAD 导入对象的 API 类似：

```vba
With <FormatName>
    .Reset
    .FileName "<path>"
    .Healing "False"
    .ScaleToUnit "True"
    .Read
End With
```

---

## 3. Touchstone (S 参数)

### 导入

```vba
With Touchstone
    .Reset
    .FileName ".\data.s2p"
    .Read
End With
```

---

## 4. 参数化导入

源文档: `special_vbaimpexp/parametricimport.htm`

```vba
With ParametricImport
    .Reset
    .FileName ".\model.step"
    .Read
End With
```
