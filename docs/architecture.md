# Deepin SafeOps Agent 架构

## 分层设计

本项目采用四层架构：交互层、调度层、执行层、安全/存储层。

### 1. 交互层

用户通过 CLI 或 PyQt GUI 输入自然语言问题，系统返回诊断结果和报告。

- **CLI**: `app/main.py` — `argparse` 解析参数，`Orchestrator.run()` 执行，打印结果
- **GUI**: `app/gui/floating_ball.py` + `app/gui/main_window.py` — 右下角悬浮球，拖拽吸附，右键菜单，诊断面板

### 2. 调度层

核心编排器 `app/core/orchestrator.py` 实现完整 9 阶段状态机：

```
CREATED → ROUTING → PLANNING → COLLECTING → DIAGNOSING
       → WAITING_CONFIRMATION → EXECUTING → VERIFYING
       → REPORTING → DONE
```

失败路径：任意状态 → FAILED。修复失败可回退 PLANNING 重新规划。

状态转换通过 `TaskStateMachine` 实现，每次转换写入 `audit.jsonl`。

### 3. 执行层 — Agent 角色

| Agent | 文件 | 职责 |
|-------|------|------|
| **RouterAgent** | `app/agents/router_agent.py` | 关键词匹配识别任务类型 |
| **PlannerAgent** | `app/agents/planner_agent.py` | 生成采集计划和修复计划 |
| **CollectorAgent** | `app/agents/collector_agent.py` | 执行只读采集命令，整理结果 |
| **OperatorAgent** | `app/agents/operator_agent.py` | 执行确认后的修复动作 |
| **VerifierAgent** | `app/agents/verifier_agent.py` | 修复后重新采集关键状态 |
| **ReporterAgent** | `app/agents/reporter_agent.py` | 生成 Markdown/JSON/邮件草稿 |

### 4. 工具层 & 安全层

- **CommandRunner** (`app/tools/command_runner.py`): 所有命令执行入口，支持超时/截断/策略检查/审计
- **CommandPolicy** (`app/safety/command_policy.py`): 四类命令分级 + 正则匹配白名单/黑名单
- **AuditLogger** (`app/safety/audit_log.py`): JSONL 日志，线程安全
- **PrivacyGuard** (`app/safety/privacy_guard.py`): 自动脱敏 /home/、邮箱、手机号

### 5. 存储层

- **ArtifactStore** (`app/storage/artifact_store.py`): 每个任务一个独立目录
- 产物目录: `~/.local/share/deepin-safeops-agent/artifacts/<task-id>/`

## 数据流

```
用户输入 → RouterAgent → TaskType
         → PlannerAgent → DiagnosisPlan(collect_steps, repair_steps)
         → CollectorAgent → Dict[str, CommandResult]
         → diagnose_from_data() → DiagnosisResult
         → OperatorAgent → [executed], [script_steps]
         → VerifierAgent → VerificationResult
         → ReporterAgent → ReportBundle(md, json, email)
```

## 模型接入

- **BaseLLM** (`app/models/base_llm.py`): 抽象接口 `generate(prompt, system_prompt) -> str`
- **MockLLM** (`app/models/mock_llm.py`): 默认实现，无需 API Key
- **ErnieClient** (`app/models/ernie_client.py`): 文心 API 适配，已预留接口

当前使用关键词路由 + 规则模板，模型仅用于总结/邮件草稿增强。
