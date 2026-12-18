# CST-sim-agent

**计算电磁仿真 agent**（Computational Electromagnetics Simulation Agent）

[English](README.md)

基于 MCP 的电磁仿真 agent，把 [CST Studio Suite](https://www.3ds.com/products/simulia/cst-studio-suite) 变成可对话的仿真助手。支持任意 MCP 客户端（Claude Code、Cursor、Qoder、Codex 等）；随仓附带 Claude Code 插件清单与 hook 接线作为一种现成接入，MCP server、领域知识库与 hook 逻辑本身与客户端无关。

**AI for Science（AI4S）正把 AI 从"会聊天"推向"能上手做科研与工程"。**

对电磁仿真而言，一个真实的堵点是：agent 要操作 CST 这类专业软件，却无法和软件丝滑通信，即便连接成功，连正确的 VBA 方法名或者适配 CST 的 Python 写法都不知道——通用大模型没学过如何操作 CST，裸写代码会编造幽灵方法，一个 `(10091)` 报错就浪费几小时。

CST-sim-agent 用三层设计解决：**MCP 工具集**让自然语言驱动建模 → 赋材料 → 设端口 → 求解 → 读结果；**内嵌领域知识库**（8 域 VBA 语法库、158 官方案例、避坑清单）让 agent 查库即用，跨应用域切换时不必像人类工程师那样重读技术文档、重学接口设置、甚至重学物理理论；**约束 hooks** 写 VBA 前查库、执行后查消息窗口，防幻觉与静默失败。在端到端验证实践中，这套机制 **2 天完成了接近 20 个多方法仿真工程**（建模、方法切换、参数化对比），同样的产出走纯手动流程需要数周。更关键的是，这套机制**随着你的使用而自进化**——每次仿真踩过的坑、验证过的经验，会在收尾时引导沉淀回知识库，形成「用 → 沉淀 → 复用」的闭环，越用越懂，同类任务越跑越顺。

**我们的愿景**，是让 AI for Science 真正落到工程师与科研人员的仿真台上——不是取代工程师，而是扩展人类通过物理仿真进行科学研究的边界：把重复性、机械性的操作与跨域学习交给 agent，把人类留在电磁设计与物理判断上，解放人类工程师。

## 特性

| 类别 | 工具 |
|------|------|
| 连接与工程 | `cst_connect` / `cst_disconnect` / `cst_create_project` / `cst_open_project` / `cst_save_project` / `cst_close_project` / `cst_get_project_state` / checkpoint 系列 |
| 几何查询 | `cst_query_geometry` / `cst_get_model_tree` / `cst_get_materials` |
| 建模原语 | `cst_create_brick` / `cst_create_cylinder` / `cst_create_cone` / `cst_create_sphere` / 布尔运算 / 变换 / 删除 |
| 材料 | `cst_create_material` / `cst_create_sit_material`（SIT 阻抗表）/ `cst_set_material` |
| 求解器 | `cst_set_frequency_range` / `cst_start_solver` / `cst_is_solver_running` / `cst_stop_solver` / `cst_run_simulation` / `cst_parameter_sweep` / `cst_parameter_sweep_status` |
| SBR/RCS | `cst_configure_sbr` / `cst_run_sbr` / `cst_farfield_read` |
| VBA/脚本 | `cst_execute_vba`（任意 CST VBA） |
| 运维 | `cst_get_messages` / `cst_check_status` / `cst_detect_popups` / `cst_dismiss_popup` |

## 成熟度与验证

本项目源自若干 CST 自动化工程实践，经多轮内部迭代与独立盲测验收后首次公开。已通过验收的覆盖：安装与 hooks、连接真实 CST、官方贴片天线教程案例端到端、知识库与残留审查；尚未充分覆盖的：多版本 CST 兼容、更复杂模型与更多工具组合——这需要社区开发者一同验证。

端到端官方案例（圆贴片天线，2–3 GHz）跑通：S11 谐振 **2.40 GHz**，与 CST 官方教程参考值（≈2.4 GHz）一致。详见 [验证报告](docs/verification-report.md)。演示视频，见bilibili链接：https://www.bilibili.com/video/BV1CC896qEAt/

技术选型与设计决策（VBA 通道为主、官方 API 为辅的取舍）见 [架构文档](docs/architecture.md)。

## 前置依赖

- **Windows**（CST 的 COM 接口在 Windows 上）
- **CST Studio Suite 2024/2025/2026**（建议 2026；旧版本应可用但未逐版验证）
- **Python 3.10–3.13**（CST 2026 官方 Python 库最高提供到 cp313；含 Windows `py` launcher——Python 官方安装默认带；MCP server 用 `py -3` 启动，不依赖 `python` 在 PATH）
- Python 依赖：`pip install -r requirements.txt`（`mcp`、`fastmcp`、`pywin32`）

CST 官方 Python 库路径解析（`src/controller.py`、`src/connection.py`）：
1. 优先读环境变量 **`CST_INSTALL_DIR`**（指向 CST 安装根目录，如 `C:\Program Files\CST Studio Suite 2026`）
2. 否则自动探测常见安装位置（`C:\Program Files\CST Studio Suite 202x` 等）

> 建议设置 `CST_INSTALL_DIR` 环境变量，路径解析最可靠。

## 安装

### 任意 MCP 客户端（推荐）

在客户端的 MCP 配置中把 `src/server.py` 注册为 stdio MCP server，例如：

```json
{
  "mcpServers": {
    "cst-sim": {
      "command": "py",
      "args": ["-3", "/path/to/CST-sim-agent/src/server.py"],
      "env": { "CST_INSTALL_DIR": "C:\\Program Files\\CST Studio Suite 2026" }
    }
  }
}
```

`py -3` 走 Windows Python launcher；脚本路径与 `CST_INSTALL_DIR` 按本机实际位置调整（server 日志走 stderr，stdout 只走 MCP JSON-RPC）。注册后对话中即可直接调用 `cst_*` 工具。随仓的 skill（`skills/cst-expert/`）是纯 markdown，任何客户端都可以作为项目知识/指令加载；`hooks/` 的约束 hook 按 Claude Code 的 hook 协议接线（见下），其它客户端可通过一个薄的 I/O 壳复用协议无关的 `hooks/hook_core.py`。

### Claude Code（插件封装）

```bash
# 方式一：从 GitHub marketplace 安装
claude plugin marketplace add https://github.com/valenZW/cst-sim-agent
claude plugin install cst-sim-agent@cst-sim-agent

# 方式二：从本地目录安装（开发 / 离线）
claude plugin marketplace add /path/to/cst-sim-agent
claude plugin install cst-sim-agent@cst-sim-agent
```

安装后重启 Claude Code，用 `/plugins` 确认插件已加载；对话中可直接调用 `cst_*` 工具。

> 仓库根自带 `.claude-plugin/marketplace.json`，本身就是一个 marketplace（source=./）。`directory` 型 marketplace 原地加载不复制。`CST-sim-agent` 是项目展示名；技术标识（GitHub 仓库名、插件 / marketplace 的 `name`、`cst-sim` MCP server key）保持小写 kebab-case `cst-sim-agent` / `cst-sim`。

## Hook 机制（按需注入）

仓库内置 4 个约束 hook，按 Claude Code 的 hook 协议在 `hooks/hooks.json` 声明（提醒逻辑在协议无关的 `hooks/hook_core.py`），仅当会话中调用 `cst_*` 工具时才触发提醒：

| Hook | 触发点 | 提醒内容 |
|------|--------|---------|
| `pre_vba` | 即将 `cst_execute_vba` | 写 VBA 前查语法库（按域嗅探精准提示） |
| `post_vba` | `cst_execute_vba` 之后 | 查 CST 消息窗口 + 下次写前查库 |
| `post_mutate` | 几何/材料变更工具之后 | 关键操作后立即保存 |
| `stop_check` | 涉 CST 会话收尾 | 强制经验沉淀（写入知识库） |

所有 hook 只提醒、不阻断（不返回 `permissionDecision`）。

## 自进化：越用越懂

内置知识库既是初始知识，也是积累容器：

- **用**：agent 在每次仿真中执行建模、求解、结果分析；
- **沉淀**：会话收尾时 `stop_check` hook 强制提醒，把本次踩过的坑、验证过的结论写入 `references/`（避坑清单、VBA 语法库、经验手册）；
- **复用**：下次遇到同类问题，`pre_vba` / `post_vba` hook 引导先查库命中，不再重复踩坑。

形成「用 → 沉淀 → 复用」的自进化闭环——知识库随使用不断积累领域经验，同类任务越跑越顺。知识库由你掌控（`skills/cst-expert/references/`），沉淀什么、保留什么，都由你决定。

## Skill 知识库

`skills/cst-expert/references/` 随仓内嵌：

- `vba-rules.md` — 四条铁律、代码注释规范、MCP 排障
- `official-docs.md` — 官方文档地图与查询技术
- `case-study-flow.md` — 官方案例深度学习流程
- `common-pitfalls.md` — 通用避坑清单（端口/网格/求解器/API 陷阱）
- `best-practices-template.md` — 空白增量经验模板（供你 DIY 追加）
- `knowledge/` — VBA 语法库（8 域）、158 官方案例索引、35 例结构化案例摘要、经验手册

## 目录结构

```
CST-sim-agent/
├── .claude-plugin/plugin.json   # Claude Code 插件清单
├── .mcp.json                    # MCP server 定义（cst-sim）
├── src/                         # MCP server 实现
│   ├── server.py                # 工具注册（FastMCP）
│   ├── controller.py            # 统一控制器（facade）
│   ├── connection.py            # CST 进程/工程生命周期
│   ├── dezip.py                 # CST DE-ZIP 容器解析
│   ├── popup_utils.py           # 弹窗检测/关闭
│   ├── popup_watchdog.py        # 弹窗看门狗
│   └── version_manager.py       # checkpoint 版本管理
├── hooks/                       # 约束机制化 hooks（hook_core.py + Claude Code I/O 壳）
├── skills/cst-expert/           # 领域知识 skill
└── requirements.txt
```

## 常见问题

- **`cst_connect` 失败 / 工具不出现**：先看所用 MCP 客户端的 server stderr 日志（Claude Code 下为 `%LOCALAPPDATA%\claude-cli-nodejs\Cache\<工作目录编码>\mcp-logs-*.jsonl` 中的 `Server stderr`），不要猜。
- **工具报找不到 CST**：确认 `CST_INSTALL_DIR` 已设置，或 CST 安装在标准位置。
- **`.cst` 打不开**：`.cst` 是 CST 私有 DE-ZIP 容器，Python `zipfile` 打不开，用 `src/dezip.py`。
- **SBR 结果全零**：先查几何材料——STEP 导入的几何默认材料对散射透明，须先赋 PEC/介质。

## 贡献

欢迎社区参与验证与改进：报告问题、提交代码、补充知识库经验。开发与提交规范见 [CONTRIBUTING](CONTRIBUTING.md)；社区行为准则见 [CODE_OF_CONDUCT](CODE_OF_CONDUCT.md)；安全漏洞报告见 [SECURITY](SECURITY.md)。版本记录见 [CHANGELOG](CHANGELOG.md)。

## License

[Apache License 2.0](LICENSE)
