# deepin SafeOps Agent 最终提交说明

## 基本信息

- 赛道：飞桨黑客松第十期文心合作伙伴赛道
- 厂商：统信
- 任务：统信：deepin Agent Teams 智能体团队协作系统
- GitHub ID：guanzi008
- 项目仓库：https://github.com/guanzi008/deepin-safeops-agent
- 最终提交日期：2026-06-21

## 提交内容

1. 源代码：完整项目代码已托管在 GitHub，包含 CLI、GUI、智能体编排、安全执行、报告导出、模型配置等模块。
2. 部署文档：README.md 已包含依赖安装、CLI/GUI 启动、Mock 演示、Debian 打包和手工验收步骤。
3. 技术报告：docs/architecture.md、docs/security.md、docs/QUALITY.md 说明系统架构、安全边界和质量验证情况。
4. GUI 文档：docs/GUI_GUIDE.md 说明悬浮球入口、诊断面板和设置界面。
5. 环境感知与 Skills 说明：docs/context_and_skills.md 说明本地上下文采集、隐私边界和智能体分工。
6. 演示材料：演示脚本：docs/demo-script.md。
7. Debian 打包：debian/ 目录已包含 control、rules、install、desktop、copyright 等构建规则。

## 核心实现

- 交互入口：提供悬浮球 GUI 和 CLI 两种入口，GUI 支持拖拽吸附、右键菜单、诊断面板、设置界面。
- 多智能体协作：Router、Planner、Collector、Operator、Verifier、Reporter 分工完成意图识别、采集、规划、执行、验证和报告。
- 环境感知：采集活动窗口、桌面会话、剪贴板摘要、相关进程和近期行为历史，并在本地完成意图推断。
- Skills 分工：内置系统操作员、信息收集员、内容创作员、日志分析员、意图澄清员等本地 Skills，按任务动态选择。
- 系统诊断场景：支持打印机、音频、网络、APT、邮件/工单等系统问题处理。
- 安全执行：命令白名单、风险分级、用户确认、sudo 默认不直接执行、审计日志、隐私脱敏。
- 百度模型：支持按活动要求配置百度文心模型，包含 ernie-lite 与 ernie-3.5 双模型路由；无 Key 时可用 Mock 模式完成演示。
- 报告输出：生成 Markdown、JSON、邮件草稿、修复脚本和支持包。

## 验证情况

- 本地单元测试：37 passed。
- deepin 25 远程虚拟机：CLI Mock 诊断流程运行通过。
- Debian 打包：dpkg-buildpackage 构建通过，deb 包含命令入口、桌面文件、源码和文档。
- 安全检查：SMTP 信息和活动邮箱配置未写入项目代码，仓库不包含活动邮件凭据。

## 仓库链接

- 项目主页：https://github.com/guanzi008/deepin-safeops-agent
- README：https://github.com/guanzi008/deepin-safeops-agent/blob/main/README.md
- 架构文档：https://github.com/guanzi008/deepin-safeops-agent/blob/main/docs/architecture.md
- 环境感知与 Skills：https://github.com/guanzi008/deepin-safeops-agent/blob/main/docs/context_and_skills.md
- GUI 文档：https://github.com/guanzi008/deepin-safeops-agent/blob/main/docs/GUI_GUIDE.md
- 演示材料：https://github.com/guanzi008/deepin-safeops-agent/blob/main/docs/demo-script.md
