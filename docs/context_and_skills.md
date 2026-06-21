# 环境感知与 Skills 说明

本项目在基础诊断链路上增加了本地环境感知和内置 Skills 分工，用于满足 deepin Agent Teams 对“环境感知、意图识别、多智能体协作、Skills”的要求。

## 环境感知

默认采集范围：

1. 活动窗口标题和窗口类名。
2. 当前桌面会话和显示服务类型。
3. 剪贴板文本摘要，最多保留 800 字符，并进行邮箱、手机号、用户目录脱敏。
4. `/proc` 中的相关进程名摘要，不读取命令行参数。
5. 最近任务的本地行为摘要，保存在 `XDG_STATE_HOME/deepin-safeops-agent/context_history.jsonl` 或 `~/.local/state/deepin-safeops-agent/context_history.jsonl`。

默认不采集截图，不上传上下文，不自动发送邮件。后续如接入 OCR 或多模态模型，应由用户在 GUI 中显式开启。

## Skills 分工

当前内置 Skills：

1. `safeops.system_operator`：生成可审计修复动作，并在用户确认后执行低风险命令。
2. `safeops.info_collector`：按白名单读取系统状态、日志和服务信息。
3. `safeops.email_assistant`：根据窗口、剪贴板、诊断证据和用户目标生成邮件/工单草稿。
4. `safeops.log_summarizer`：识别剪贴板或窗口中的错误信息，整理成报告证据。
5. `safeops.general_triage`：意图不明确时进行上下文整理和澄清。

这些 Skills 目前为本地确定性注册表，后续可把同名能力映射为 MCP 工具或外部插件。

## 场景覆盖

### 智能邮件助手

当请求、窗口标题或剪贴板中出现“邮件、工单、报告、SMTP、收件人”等线索时，系统会进入 `email_report` 场景，并调用 `safeops.email_assistant` 生成邮件草稿。草稿只保存在本地产物目录，发送前必须由用户自行确认。

### 系统问题诊断与修复

打印机、音频、网络和 APT 场景会同时调用 `safeops.info_collector` 与 `safeops.system_operator`。系统先采集状态，再生成修复计划；低风险动作需要确认，高风险动作只生成脚本。
