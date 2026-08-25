# Security Policy / 安全策略

## English Version

### Supported versions

The latest released version of cst-sim-agent (see [Releases](https://github.com/<owner>/cst-sim-agent/releases)).

### Reporting a vulnerability

**Please do not disclose security vulnerabilities in public issues.** Report privately:

- GitHub repository page → **Security → Report a vulnerability** (GitHub Security Advisory)

### Response commitment

- Confirm receipt within 48 hours;
- Assess impact and produce a fix plan;
- Ship a patched release and note it in the CHANGELOG.

### Usage notes

The plugin connects to and automates a **local** CST instance via COM; use it only on machines you control. Do not enable the plugin in uncontrolled or shared environments. The knowledge base and hooks run locally and send no data to any external service.

---

## 中文版

### 支持范围

当前支持 cst-sim-agent 的最新发布版本（见 [Releases](https://github.com/<owner>/cst-sim-agent/releases)）。

### 报告漏洞

**请不要在公开 Issue 中披露安全漏洞。** 请通过私密方式报告：

- GitHub 仓库页 → **Security → Report a vulnerability**（GitHub Security Advisory）

### 响应承诺

- 收到报告后 48 小时内确认；
- 评估影响并给出修复计划；
- 修复后发布补丁版本，并在 CHANGELOG 中注明。

### 使用须知

插件通过 COM 连接并自动化**本机**的 CST 实例，仅在你有权控制的机器上运行。请勿在不受控或共享环境中启用该插件；知识库与 hooks 均为本机执行，不向外部服务发送任何数据。
