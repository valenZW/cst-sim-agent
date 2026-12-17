# 官方文档架构与查询（references — 按需加载）

> 原则：**CST 官方文档能回答的问题，禁止凭训练记忆猜。** CST 安装目录自带完整官方文档（Online Help + PDF 手册），本地检索成本远低于盲猜。安装根目录以环境变量 `CST_INSTALL_DIR`（或探测到的安装路径）为准，下文 `<安装>` 即指它。命令式语气。

---

## 一、CST 本地官方文档地图

| 层 | 位置 | 内容 | 典型用途 |
|----|------|------|---------|
| PDF 用户手册 | `<安装>\Documentation\` | 14 本分域手册；《High Frequency Simulation》最全 | 求解器原理/能力/流程（渐近/RCS/色散材料） |
| HTML 在线帮助 | `<安装>\Online Help\mergedProjects\` | 按域：`VBA_3D`脚本 / `3D`建模材料求解器 / `Python` / `EXP_HF`高频案例 / `EXP_*`其他域 | 对象方法、材料模型、案例 |
| 案例库 | `...\EXP_HF\examplesoverview\` | 官方案例文档（Drude Scatterer、Plasma Applicator 等） | 官方建模做法、材料用法 |
| 视频 | `<安装>\Videos\` | Getting Started / Quick Intro | 入门 |

## 二、按需查询路径

| 要查什么 | 去哪查 |
|---------|--------|
| VBA 对象方法/签名 | `VBA_3D\` help（grep 关键词） |
| 求解器支持的材料/能力边界 | High Frequency Simulation PDF 或 `3D\special_overview\special_overview_asymptotic.htm` |
| 材料模型（色散/涂层） | `3D\special_struct\special_struct_coated_material.htm`、`layer_parameters_dispersion.htm` |
| 官方做法/案例 | `EXP_HF\examplesoverview\*.htm`（grep 主题词） |
| Python API | Online Help `Python\` + `python_cst_libraries` 源码 |
| 案例索引 | `example_index.md` / `case_fingerprints.md`（已沉淀） |

## 三、查询技术

1. **HTML 帮助**：`grep -rli <关键词> "<安装>\Online Help\mergedProjects\"` → 打开目标 .htm，剔除 `<script>` 块后读正文。
2. **PDF 手册**：用 PyMuPDF（fitz）提取文本 + 关键词定位页码（针对超大型 PDF 更高效）。
3. **案例文档**：读 `EXP_HF\examplesoverview\<name>.htm` 提取 求解器/材料/流程。

## 四、已证实的官方结论

- **渐近(SBR)求解器支持材料**：PEC、复表面阻抗、**Coated 包覆**（含频率/角度相关）、薄面板、完美吸收体；**不直接支持体色散 Drude**。
- **体色散 Drude 材料 → 全波求解器**（官方 Drude Scatterer 案例用 TD/FD Tetrahedral）。
- **色散材料的官方路径**：先读官方文档材料模型章节，确认所选求解器对色散模型的支持边界，再决定用体模型还是等效表面模型。

> 相关经验见 `references/common-pitfalls.md` 与 `references/knowledge/仿真经验手册.md`。

## 五、兜底规则

> **语法库查不到的操作 → 按第三节技术查 CST 官方文档，禁止凭记忆盲试。**
> （反例教训：postproc 盲试 10+ 轮 vs 查文档一次找到 GetList('rcs','spherical abs')）

**查询顺序**：常见操作 → 语法库速查（`references/knowledge/vba_syntax/`）；查不到/罕见域/报错 → 官方文档（第三节）；两者都无 → 记入经验库待沉淀。

---

## Python 环境（当前用法）

- **接口**：直连 CST 官方 `cst.interface`（无第三方封装依赖）。`server.py` 与 `connection.py` 文件头均注明。
- **CST 库路径解析**：优先读环境变量 `CST_INSTALL_DIR`（指向 CST 安装根目录），否则自动探测常见安装位置（`C:\Program Files\CST Studio Suite 202x` 等）；命中后把 `<安装>\AMD64\python_cst_libraries` 加入 `sys.path`。无硬编码本机路径。
- **关键导入**：
  ```python
  import sys
  sys.path.insert(0, r"<CST_INSTALL_DIR>\AMD64\python_cst_libraries")
  from cst import interface  # 官方接口
  ```
- **运行时依赖**：`mcp` + `fastmcp`（MCP 框架）、`pywin32`（Windows COM）。
- **插件内工具**：`src/dezip.py` 为 DE-ZIP 解析库（CST 工程文件容器解压），随插件分发。
