# 案例深度学习流程（references — 按需加载）

> 每次用户提出仿真任务时执行，向官方案例学习。命令式语气。
> 下文 `example_index.md` / `on_demand_dives/` 等路径均相对于插件内 `skills/cst-expert/references/knowledge/`。

---

## Step A：匹配案例

从 `example_index.md` (Layer 1) 按 **领域标签 + 案例名称关键词** 匹配最相关的 2-3 个官方案例。

匹配策略：
1. 解析用户需求中的关键词（如"微带耦合器" → Microstrip + Coupler）。
2. 在 `example_index.md` 中搜索对应领域（标签匹配）+ 案例标题（关键词匹配）。
3. 优先匹配已深度提取的案例（`on_demand_dives/` 中存在）。
4. 输出：候选案例 TID 列表，按相关度排序。

## Step B：加载缓存 / 按需提取

对每个候选案例：
- `on_demand_dives/TID_XXX.md` 已存在 → 直接读取（~1-5KB，不占上下文）。
- 不存在 → 如需对新的官方案例提取：用插件内 `src/dezip.py` 解压 `.cst` DE-ZIP 容器 → 解析 `ModelHistory.json` → 生成结构化摘要 → 写入 `on_demand_dives/TID_XXX.md`（缓存，下次直接复用）。

## Step C：应用案例经验到任务

从深度分析中提取可复用的模式：
- **几何建模**：建模顺序、对象类型(Brick/Cylinder/Layer)组合、尺寸参数化方式。
- **端口设置**：端口类型(波导/离散/共面)、位置选择、模式数。
- **求解器配置**：求解器选择(FD/TD/Eigen/IE)、频率范围、自适应网格策略。
- **网格参数**：网格类型(Hex/Tet)、每波长网格点数、局部加密策略。
- **监视器定义**：场/远场/S参数监视器的频率选择。
- **边界条件**：对称面利用、开放边界设置。

---

## 随插件工具

- `src/dezip.py` — DE-ZIP 解析库（CST 工程 `.cst` 容器解压），用于从 `.cst` 提取 `ModelHistory.json`。若需对新的官方案例做深度提取，可基于它自行实现提取流程；已缓存结果见 `on_demand_dives/`。
- 官方文档检索方法见 `references/official-docs.md` 第三节。

---

## 知识文件结构（Layer 1-3）

以下均位于插件内 `skills/cst-expert/references/knowledge/`：

```
├── example_index.md          ← Layer 1: 158案例索引（领域+标签+求解器+网格）
├── case_fingerprints.md      ← 案例指纹库（领域特征快速匹配）
├── on_demand_dives/          ← Layer 2: 深度学习缓存（按需填充，35例已提取）
│   └── TID_331.md 等          ← 滤波器/本征模/RCS/CMA/微带/FSS/优化/信道
├── 仿真经验手册.md            ← Layer 3a: 跨领域经验提炼（人类可读，静态手册）
└── vba_syntax/               ← 8 域 VBA 语法库（权威源，动态更新）
    ├── ports.md  solver.md  mesh.md  materials.md
    ├── monitors.md  boundaries.md  cad_import.md
    └── postproc.md            ← 远场计算/FarfieldCalculator
```

> 增量经验日志用 `references/best-practices-template.md`（空白模板，用户 DIY 追加）。
