# Deepin SafeOps Agent AI 开发规格文档

> 用途：本文件用于指导 AI 编程工具进行项目开发。请严格按本文档拆分任务、生成代码、编写测试和产出演示材料。  
> 项目定位：面向 deepin 25 / UOS 桌面系统的可审计系统诊断与安全修复智能体。  
> 推荐仓库名：`deepin-safeops-agent`  
> 推荐应用名：`Deepin SafeOps Agent` / `UOS Doctor Agent`

---

## 1. 项目目标

开发一个运行在 deepin 25 / UOS 桌面环境中的 AI 系统诊断助手。它能够通过自然语言理解用户遇到的系统问题，采集本机状态和相关日志，生成诊断计划，在用户确认后执行安全修复动作，并在执行后验证结果，最后导出 Markdown / JSON / 邮件草稿形式的诊断报告。

本项目不要做成普通聊天机器人，而要做成一个可演示、可复现、可审计的桌面运维智能体。

核心闭环：

```text
用户输入问题
  -> 识别问题类型
  -> 采集系统上下文
  -> 生成诊断结论和修复计划
  -> 用户确认
  -> 执行白名单修复动作或生成待执行脚本
  -> 验证修复效果
  -> 生成工单/邮件/支持包
```

---

## 2. MVP 范围

第一版只实现 3 个高稳定场景：

### 2.1 打印机连不上

能力要求：

- 检查 CUPS 服务状态。
- 检查打印队列。
- 检查可发现打印设备。
- 读取最近 CUPS 日志。
- 给出诊断结论。
- 支持生成修复脚本，例如重启 CUPS、清理队列、重新安装打印相关包。
- 默认不直接执行高权限命令。

### 2.2 没有声音

能力要求：

- 检查 PipeWire / PulseAudio 状态。
- 检查默认音频输出设备。
- 检查音量和静音状态。
- 给出诊断结论。
- 支持用户确认后重启用户级音频服务。
- 执行后复查音频状态。

### 2.3 生成诊断邮件/工单

能力要求：

- 基于一次诊断任务自动整理问题描述。
- 自动整理系统环境、执行动作、验证结果。
- 生成邮件标题、正文、附件建议。
- 支持导出 Markdown 草稿和 JSON 诊断记录。

---

## 3. 非目标

第一版不要实现以下内容：

- 不做全功能聊天助手。
- 不做复杂办公套件助手。
- 不自动执行 `sudo rm`、`sudo apt purge`、系统级删除等高风险操作。
- 不静默上传截图、日志、剪贴板内容。
- 不要求完整实现标准 MCP 协议，第一版可以实现轻量 Tool Registry。
- 不要求实现真实邮件发送，只生成草稿和导出文件。
- 不要求一次覆盖所有系统故障，只保证打印机、音频、软件安装残留或网络检查中的核心演示链路。

---

## 4. 技术栈建议

### 4.1 推荐技术栈

```text
语言：Python 3.10+
桌面 UI：PyQt5 或 PyQt6
模型接入：文心 API 适配层 + Mock LLM fallback
OCR：PaddleOCR，可选
系统命令：subprocess + 白名单策略
数据存储：本地 JSONL + Markdown 文件
测试：pytest
打包：requirements.txt + run_demo.sh，后续可补 deb / AppImage
```

### 4.2 开发原则

- UI 可以简单，但诊断流程必须完整。
- 模型只负责理解、总结、规划文本，不允许模型直接拼接危险命令执行。
- 系统命令必须走 `CommandRunner` 和 `CommandPolicy`。
- 所有动作必须写审计日志。
- 所有高风险动作必须让用户确认，第一版优先生成脚本，不直接执行。
- 任何失败都要返回可读错误，不允许程序直接崩溃。

---

## 5. 推荐目录结构

AI 编程工具应优先生成以下结构：

```text
deepin-safeops-agent/
├── README.md
├── requirements.txt
├── run_demo.sh
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── router_agent.py
│   │   ├── planner_agent.py
│   │   ├── collector_agent.py
│   │   ├── operator_agent.py
│   │   ├── verifier_agent.py
│   │   └── reporter_agent.py
│   ├── gui/
│   │   ├── __init__.py
│   │   ├── main_window.py
│   │   ├── diagnosis_panel.py
│   │   ├── action_confirm_dialog.py
│   │   ├── history_panel.py
│   │   └── floating_button.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── ernie_client.py
│   │   └── mock_llm.py
│   ├── safety/
│   │   ├── __init__.py
│   │   ├── command_policy.py
│   │   ├── audit_log.py
│   │   └── privacy_guard.py
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── command_runner.py
│   │   ├── cups_tool.py
│   │   ├── audio_tool.py
│   │   ├── apt_tool.py
│   │   ├── network_tool.py
│   │   └── report_tool.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── task_state.py
│   │   ├── schemas.py
│   │   └── orchestrator.py
│   └── storage/
│       ├── __init__.py
│       └── artifact_store.py
├── docs/
│   ├── AI_DEV_SPEC.md
│   ├── architecture.md
│   ├── demo-script.md
│   └── security.md
├── tests/
│   ├── test_command_policy.py
│   ├── test_command_runner.py
│   ├── test_router_agent.py
│   ├── test_reporter_agent.py
│   └── test_orchestrator_flow.py
└── examples/
    ├── cups_error_sample.log
    ├── audio_error_sample.txt
    └── diagnosis_sample.json
```

---

## 6. 核心状态机

所有诊断任务必须经过状态机，不能随意跳转。

```text
CREATED
  -> ROUTING
  -> PLANNING
  -> COLLECTING
  -> DIAGNOSING
  -> WAITING_CONFIRMATION
  -> EXECUTING
  -> VERIFYING
  -> REPORTING
  -> DONE
```

失败分支：

```text
任意状态 -> FAILED
EXECUTING -> WAITING_CONFIRMATION，适用于需要用户再次确认
VERIFYING -> PLANNING，适用于修复失败后重新规划
```

状态要求：

- 每次状态变化都写入 JSONL 审计日志。
- 每次工具调用都记录命令、参数、开始时间、结束时间、退出码、标准输出摘要、标准错误摘要。
- 日志中敏感字段必须脱敏。

---

## 7. 数据结构设计

建议在 `app/core/schemas.py` 中定义以下数据结构。

```python
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

class TaskType(str, Enum):
    PRINTER = "printer"
    AUDIO = "audio"
    NETWORK = "network"
    APT = "apt"
    EMAIL_REPORT = "email_report"
    UNKNOWN = "unknown"

class RiskLevel(str, Enum):
    READONLY = "readonly"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

@dataclass
class UserRequest:
    text: str
    created_at: str
    task_id: str

@dataclass
class SystemSnapshot:
    os_release: str = ""
    kernel: str = ""
    desktop: str = ""
    memory_summary: str = ""
    disk_summary: str = ""
    network_summary: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

@dataclass
class ActionStep:
    id: str
    title: str
    command: str
    risk: RiskLevel
    requires_confirmation: bool
    reason: str

@dataclass
class DiagnosisPlan:
    task_type: TaskType
    summary: str
    collect_steps: List[ActionStep]
    repair_steps: List[ActionStep]

@dataclass
class CommandResult:
    command: str
    exit_code: int
    stdout: str
    stderr: str
    duration_ms: int

@dataclass
class DiagnosisResult:
    task_type: TaskType
    root_cause: str
    evidence: List[str]
    suggested_actions: List[ActionStep]
    confidence: float

@dataclass
class VerificationResult:
    passed: bool
    summary: str
    evidence: List[str]

@dataclass
class ReportBundle:
    markdown_path: str
    json_path: str
    email_subject: str
    email_body: str
```

---

## 8. Agent 角色定义

### 8.1 RouterAgent

职责：

- 根据用户输入判断任务类型。
- 输出 `TaskType`。
- 不执行任何系统命令。

规则：

```text
包含“打印、打印机、CUPS、队列” -> PRINTER
包含“声音、音频、麦克风、扬声器、PipeWire、PulseAudio” -> AUDIO
包含“网络、Wi-Fi、DNS、联网、网卡” -> NETWORK
包含“安装失败、apt、dpkg、依赖、软件源” -> APT
包含“邮件、工单、报告、发给、整理” -> EMAIL_REPORT
其他 -> UNKNOWN
```

第一版可以先使用关键词规则，后续再接文心模型。

### 8.2 PlannerAgent

职责：

- 根据任务类型生成采集计划和修复计划。
- 只生成白名单中的命令。
- 对每个命令标记风险等级。

输出：`DiagnosisPlan`

### 8.3 CollectorAgent

职责：

- 执行只读采集命令。
- 整理命令结果。
- 采集失败时返回错误，不中断整体流程。

禁止：

- 不允许执行写操作。
- 不允许修改系统服务。
- 不允许调用 `sudo`。

### 8.4 OperatorAgent

职责：

- 接收用户确认后的修复动作。
- 对低风险动作可直接执行。
- 对中高风险动作默认生成脚本。
- 执行后返回 `CommandResult`。

禁止：

- 未经确认不执行任何写操作。
- 不执行命令策略中禁止的命令。
- 不执行模型临时生成的未注册命令。

### 8.5 VerifierAgent

职责：

- 修复后重新采集关键状态。
- 判断问题是否缓解。
- 生成 `VerificationResult`。

示例：

- 打印机：复查 CUPS 服务、打印队列、设备发现。
- 音频：复查 PipeWire 状态、默认输出设备、静音状态。
- apt：复查 `dpkg --audit` 是否还有异常。

### 8.6 ReporterAgent

职责：

- 生成 Markdown 诊断报告。
- 生成 JSON 结构化记录。
- 生成邮件标题和正文草稿。
- 将所有材料写入 artifact 目录。

---

## 9. 工具层设计

### 9.1 CommandRunner

所有系统命令必须通过 `CommandRunner` 执行。

功能要求：

- 支持超时。
- 支持 stdout / stderr 截断。
- 支持命令策略检查。
- 支持审计日志。
- 支持 dry-run。
- 支持返回结构化结果。

默认超时：10 秒。

### 9.2 CommandPolicy

命令分为四类：

```text
ALLOW_READONLY：允许直接执行的只读命令
ALLOW_LOW_RISK：允许用户确认后执行的低风险命令
SCRIPT_ONLY：只允许生成脚本，不允许应用内直接执行
DENY：禁止生成和执行
```

允许的只读命令示例：

```text
cat /etc/os-release
uname -a
df -h
free -h
lpstat -t
lpinfo -v
journalctl -u cups --no-pager -n 120
systemctl status cups --no-pager
systemctl --user status pipewire --no-pager
pactl info
pactl list short sinks
pactl get-default-sink
nmcli dev status
nmcli conn show --active
dpkg --audit
apt-cache policy
```

低风险命令示例：

```text
systemctl --user restart pipewire
systemctl --user restart pipewire-pulse
```

只生成脚本的命令示例：

```text
sudo systemctl restart cups
sudo apt install --reinstall printer-driver-all cups-filters
sudo dpkg --configure -a
sudo apt install -f
sudo chmod ...
sudo chown ...
```

绝对禁止命令示例：

```text
rm -rf /
rm -rf ~
mkfs
fdisk
parted
dd if=
shutdown
reboot
curl ... | sh
wget ... | sh
chmod -R 777 /
chown -R ... /
apt purge
apt autoremove -y
```

---

## 10. 场景实现细节

### 10.1 打印机诊断流程

采集步骤：

```text
1. cat /etc/os-release
2. uname -a
3. systemctl status cups --no-pager
4. lpstat -t
5. lpinfo -v
6. journalctl -u cups --no-pager -n 120
```

诊断规则：

```text
如果 cups 服务 inactive / failed：提示 CUPS 服务异常。
如果 lpstat 无打印机：提示未发现打印队列。
如果 lpinfo 无设备：提示设备发现异常或驱动缺失。
如果日志中包含 filter failed：提示过滤链或驱动异常。
如果日志中包含 permission denied：提示权限异常。
```

修复建议：

```text
低风险：导出支持包、生成诊断报告。
中风险：重启 CUPS，默认生成脚本。
中风险：清理旧队列，默认生成脚本。
高风险：重装打印驱动包，只生成脚本。
```

### 10.2 音频诊断流程

采集步骤：

```text
1. systemctl --user status pipewire --no-pager
2. systemctl --user status pipewire-pulse --no-pager
3. pactl info
4. pactl list short sinks
5. pactl get-default-sink
```

诊断规则：

```text
如果 pipewire inactive / failed：提示音频服务异常。
如果 pactl 连接失败：提示 PulseAudio/PipeWire 会话异常。
如果 sinks 为空：提示未发现输出设备。
如果默认 sink 为空：提示默认输出设备异常。
```

修复建议：

```text
低风险：重启用户级 pipewire。
低风险：重启用户级 pipewire-pulse。
中风险：生成手动排查报告。
```

### 10.3 邮件/工单生成流程

输入来源：

- 用户原始问题。
- 系统快照。
- 诊断证据。
- 执行动作。
- 验证结果。
- 导出的附件路径。

输出格式：

```text
主题：[deepin 诊断] 打印机无法连接 - 已完成初步排查
正文：
1. 问题描述
2. 系统环境
3. 诊断过程
4. 发现的问题
5. 已执行/建议执行的动作
6. 当前状态
7. 附件说明
```

---

## 11. UI 设计

第一版 UI 不追求复杂，但要完整展示流程。

主窗口建议包含以下区域：

```text
顶部：应用标题 + 当前任务状态
左侧：用户输入框 + 任务类型标签 + 开始诊断按钮
中间：诊断计划、证据、修复建议
右侧：执行日志、确认按钮、导出按钮
底部：状态栏 + artifact 目录入口
```

页面组件：

- `DiagnosisPanel`：展示输入、计划、诊断结果。
- `ActionConfirmDialog`：展示待执行动作、风险等级、命令预览。
- `HistoryPanel`：展示历史诊断任务。
- `ReportPanel`：展示邮件草稿和导出路径。

交互要求：

- 用户输入问题后点击“开始诊断”。
- 系统展示采集计划。
- 采集完成后展示结论和证据。
- 如果有修复动作，必须展示确认弹窗。
- 未确认时不能执行修复命令。
- 报告生成后提供“打开目录”和“复制邮件正文”。

---

## 12. 本地存储设计

默认 artifact 目录：

```text
~/.local/share/deepin-safeops-agent/artifacts/
```

每个任务一个目录：

```text
artifacts/
└── task-20260609-153000-printer/
    ├── task.json
    ├── audit.jsonl
    ├── commands.jsonl
    ├── diagnosis.md
    ├── diagnosis.json
    ├── email_draft.md
    ├── repair_script.sh
    └── support_bundle.txt
```

要求：

- `audit.jsonl` 记录状态变化。
- `commands.jsonl` 记录命令执行。
- `diagnosis.md` 面向用户阅读。
- `diagnosis.json` 面向程序复现。
- `repair_script.sh` 只在需要高权限动作时生成。

---

## 13. 模型接入设计

### 13.1 第一版策略

第一版必须支持无 API Key 运行，因此需要 `MockLLM`。

模型调用分两层：

```text
规则优先：关键词路由 + 固定诊断模板
模型增强：总结、邮件草稿、自然语言解释
```

### 13.2 ErnieClient

`ErnieClient` 只负责文本生成，不直接执行工具。

接口建议：

```python
class BaseLLM:
    def generate(self, prompt: str, system_prompt: str = "") -> str:
        raise NotImplementedError

class MockLLM(BaseLLM):
    def generate(self, prompt: str, system_prompt: str = "") -> str:
        return "这是 Mock LLM 生成的诊断说明。"

class ErnieClient(BaseLLM):
    def __init__(self, api_key: str, secret_key: str):
        ...

    def generate(self, prompt: str, system_prompt: str = "") -> str:
        ...
```

### 13.3 模型安全提示词

系统提示词必须包含：

```text
你是 deepin SafeOps Agent 的诊断规划助手。
你只能生成解释、总结、计划和报告。
你不能要求系统直接执行危险命令。
你不能编造已经执行的结果。
所有系统修改都必须要求用户确认。
如果证据不足，请明确说明需要继续采集。
```

---

## 14. 安全和隐私要求

### 14.1 命令安全

- 所有命令必须来自白名单模板。
- 禁止模型直接生成命令并执行。
- 高风险命令默认只生成脚本。
- 脚本必须带注释，说明每条命令的目的和风险。
- 脚本开头必须包含：

```bash
#!/usr/bin/env bash
set -euo pipefail

echo "This script was generated by Deepin SafeOps Agent."
echo "Please review every command before running."
read -p "Type YES to continue: " CONFIRM
if [ "$CONFIRM" != "YES" ]; then
  echo "Cancelled."
  exit 1
fi
```

### 14.2 隐私保护

必须脱敏的信息：

```text
用户名路径：/home/alice -> /home/<user>
邮箱地址：name@example.com -> <email>
手机号：138xxxx0000 -> <phone>
IP 地址：按需保留内网网段，可配置脱敏
剪贴板内容：默认不采集，必须用户点击授权
截图：默认不采集，必须用户点击授权
```

### 14.3 审计要求

审计日志必须包含：

```text
timestamp
task_id
state_from
state_to
action
risk_level
requires_confirmation
user_confirmed
result_summary
```

---

## 15. 测试计划

AI 编程工具必须同步生成测试。

### 15.1 单元测试

必须包含：

```text
test_command_policy.py
- 只读命令允许执行
- sudo 命令不允许直接执行
- rm -rf / 被拒绝
- systemctl --user restart pipewire 需要确认

test_router_agent.py
- “打印机连不上” -> PRINTER
- “没有声音” -> AUDIO
- “apt 安装失败” -> APT
- “帮我写邮件” -> EMAIL_REPORT

test_reporter_agent.py
- 能生成 Markdown 报告
- 能生成邮件草稿
- 能脱敏用户路径和邮箱

test_orchestrator_flow.py
- 一次完整打印机诊断流程可以走到 REPORTING/DONE
- 未确认时不会执行修复动作
```

### 15.2 手工验收

必须能完成：

```text
1. python -m app.main --mock
2. 输入：打印机连不上
3. 展示采集计划
4. 展示诊断结果
5. 展示修复建议和风险等级
6. 不确认时不执行修复
7. 点击导出后生成 diagnosis.md 和 email_draft.md
```

---

## 16. 开发迭代计划

### 第 1 轮：项目骨架

目标：生成可运行项目。

任务：

- 创建目录结构。
- 创建 `requirements.txt`。
- 创建 `app/main.py`。
- 创建基础 PyQt 主窗口。
- 创建 `MockLLM`。
- 创建 `README.md`。

验收：

```bash
python -m app.main --mock
```

能打开窗口或启动 CLI demo。

### 第 2 轮：安全命令执行层

目标：实现命令白名单和审计。

任务：

- 实现 `CommandPolicy`。
- 实现 `CommandRunner`。
- 实现命令结果结构。
- 实现 dry-run。
- 实现审计日志。
- 添加单元测试。

验收：

```bash
pytest tests/test_command_policy.py tests/test_command_runner.py
```

### 第 3 轮：诊断工具

目标：实现打印机和音频采集。

任务：

- 实现 `cups_tool.py`。
- 实现 `audio_tool.py`。
- 实现 `apt_tool.py` 基础检查。
- 每个工具只返回结构化数据，不直接做 UI。

验收：

```bash
python -m app.tools.cups_tool --demo
python -m app.tools.audio_tool --demo
```

### 第 4 轮：Agent 和编排器

目标：实现完整诊断状态机。

任务：

- 实现 `RouterAgent`。
- 实现 `PlannerAgent`。
- 实现 `CollectorAgent`。
- 实现 `VerifierAgent`。
- 实现 `ReporterAgent`。
- 实现 `Orchestrator`。

验收：

```bash
python -m app.main --mock --cli "打印机连不上"
```

输出完整诊断报告路径。

### 第 5 轮：GUI 整合

目标：将完整流程接入 GUI。

任务：

- 输入框接入 Orchestrator。
- 日志实时显示。
- 诊断结果展示。
- 修复动作确认弹窗。
- 报告导出按钮。

验收：

用户可以通过 GUI 完成一次完整诊断。

### 第 6 轮：演示材料

目标：准备最终提交材料。

任务：

- 完善 README。
- 编写 `docs/architecture.md`。
- 编写 `docs/security.md`。
- 编写 `docs/demo-script.md`。
- 添加截图。
- 准备 3-5 分钟演示视频脚本。

---

## 17. AI 编程工具执行提示词

下面提示词可以直接复制给 AI 编程工具。

### 17.1 初始化项目提示词

```text
请根据 docs/AI_DEV_SPEC.md 创建 deepin-safeops-agent 项目骨架。
要求：
1. 使用 Python 3.10+。
2. 生成 app/、tests/、docs/、examples/ 目录。
3. 实现可运行的 app/main.py，支持 --mock 和 --cli 参数。
4. 先不要接真实文心 API，使用 MockLLM。
5. 所有代码必须有类型标注和基础异常处理。
6. 不允许执行任何高风险系统命令。
7. 生成 README.md 和 requirements.txt。
完成后给出运行命令。
```

### 17.2 实现安全层提示词

```text
请实现 Deepin SafeOps Agent 的安全命令执行层。
需要新增或完善：
- app/safety/command_policy.py
- app/tools/command_runner.py
- app/safety/audit_log.py
- tests/test_command_policy.py
- tests/test_command_runner.py
要求：
1. 所有命令执行前必须通过 CommandPolicy 检查。
2. rm -rf /、mkfs、dd、curl|sh、wget|sh、apt purge 等必须拒绝。
3. sudo 命令默认不直接执行，只能生成脚本。
4. readonly 命令可以执行，但要设置 timeout。
5. 命令结果返回结构化 CommandResult。
6. 所有执行写 JSONL 审计日志。
```

### 17.3 实现诊断流程提示词

```text
请实现打印机和音频两个诊断场景。
需要新增或完善：
- app/tools/cups_tool.py
- app/tools/audio_tool.py
- app/agents/router_agent.py
- app/agents/planner_agent.py
- app/agents/collector_agent.py
- app/agents/verifier_agent.py
- app/core/orchestrator.py
要求：
1. 用户输入“打印机连不上”能路由到 PRINTER。
2. 用户输入“没有声音”能路由到 AUDIO。
3. CollectorAgent 只执行只读命令。
4. PlannerAgent 输出 DiagnosisPlan。
5. Orchestrator 按状态机推进。
6. 修复动作必须进入 WAITING_CONFIRMATION。
7. 未确认时不能执行修复动作。
```

### 17.4 实现报告导出提示词

```text
请实现报告和邮件草稿导出。
需要新增或完善：
- app/agents/reporter_agent.py
- app/tools/report_tool.py
- app/storage/artifact_store.py
- tests/test_reporter_agent.py
要求：
1. 每次任务生成独立 artifact 目录。
2. 导出 diagnosis.md、diagnosis.json、email_draft.md。
3. 邮件草稿必须包含问题描述、系统环境、诊断证据、建议动作、当前状态。
4. 报告中必须对 /home/用户名、邮箱、手机号进行脱敏。
5. 返回 ReportBundle。
```

### 17.5 实现 GUI 提示词

```text
请为 Deepin SafeOps Agent 实现 PyQt GUI。
需要新增或完善：
- app/gui/main_window.py
- app/gui/diagnosis_panel.py
- app/gui/action_confirm_dialog.py
- app/gui/history_panel.py
要求：
1. 窗口包含输入框、开始诊断按钮、状态显示、日志区域、诊断结果区域、导出按钮。
2. 点击开始诊断后调用 Orchestrator。
3. 诊断过程不能卡死 UI，使用 QThread 或后台线程。
4. 当出现修复动作时弹出确认窗口。
5. 未确认不能执行修复。
6. 报告生成后显示文件路径。
```

---

## 18. 最终 README 要点

README 必须包含：

```text
1. 项目简介
2. 核心能力
3. 系统架构图
4. 安装方法
5. 运行方法
6. Demo 场景
7. 安全边界
8. 目录结构
9. 测试方法
10. 已知限制
```

README 示例简介：

```text
Deepin SafeOps Agent 是一个面向 deepin 25 / UOS 的可审计系统诊断与修复智能体。
它通过本地系统工具采集打印机、音频、网络和软件安装状态，使用大模型生成诊断说明和邮件工单，
并通过命令白名单、用户确认和审计日志保证系统修复动作可控、可追踪、可复现。
```

---

## 19. 演示脚本

### 19.1 演示 1：打印机连不上

```text
1. 打开 Deepin SafeOps Agent。
2. 输入“打印机连不上，帮我看看”。
3. 展示系统识别任务类型为“打印机诊断”。
4. 展示将要采集 CUPS、lpstat、lpinfo、journalctl。
5. 点击开始采集。
6. 展示诊断证据。
7. 展示修复建议，例如“重启 CUPS 服务，生成脚本”。
8. 展示确认弹窗。
9. 不直接执行 sudo，导出 repair_script.sh。
10. 生成 diagnosis.md 和 email_draft.md。
```

### 19.2 演示 2：没有声音

```text
1. 输入“电脑没有声音了”。
2. 系统识别为音频诊断。
3. 采集 PipeWire、pactl、默认输出设备。
4. 展示问题判断。
5. 用户确认后执行 systemctl --user restart pipewire。
6. 复查音频状态。
7. 生成报告。
```

### 19.3 演示 3：生成邮件工单

```text
1. 打开一次历史诊断任务。
2. 点击“生成邮件草稿”。
3. 展示邮件标题和正文。
4. 导出 Markdown。
5. 打开 artifact 目录展示报告文件。
```

---

## 20. 完成标准

项目最终必须满足：

```text
1. 能在 deepin 25 / UOS 或普通 Linux 环境下以 mock 模式运行。
2. 能完成打印机诊断流程。
3. 能完成音频诊断流程。
4. 能生成诊断报告和邮件草稿。
5. 有命令白名单和禁止命令测试。
6. 有用户确认机制。
7. 有审计日志。
8. 有 README、架构文档、安全文档和演示脚本。
9. 没有 API Key 也能跑通演示。
10. 项目启动命令简单清晰。
```

建议最终启动命令：

```bash
python -m app.main --mock
```

CLI 演示命令：

```bash
python -m app.main --mock --cli "打印机连不上"
python -m app.main --mock --cli "电脑没有声音了"
```

---

## 21. 重要约束

AI 编程工具在开发时必须遵守：

```text
1. 不要为了演示效果伪造已经执行的系统修复结果。
2. 不要让模型输出直接变成 shell 命令执行。
3. 不要默认读取剪贴板和截图，必须用户授权。
4. 不要把日志上传到外部服务。
5. 不要把 API Key 写死在代码中。
6. 不要破坏系统环境。
7. 不要依赖现场一定存在打印机或音频异常，要提供 mock 数据和 sample 日志。
8. 所有失败都必须有可读提示。
```

---

## 22. 推荐优先级

开发时按以下顺序推进：

```text
P0：项目骨架、CLI mock 流程、安全命令策略、报告导出
P1：打印机诊断、音频诊断、审计日志、确认弹窗
P2：GUI 美化、历史记录、文心 API 接入、PaddleOCR 接入
P3：网络诊断、apt 修复、支持包 zip、deb 打包
```

第一版只要 P0 + P1 稳定，就可以作为黑客松最终项目提交。
