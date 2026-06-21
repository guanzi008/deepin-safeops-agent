# deepin-safeops agent 开发记录（本地 + 远端）

创建时间：2026-06-10

## 1. 目标与约束

- 参照规格：`docs/deepin_safeops_agent_ai_dev_spec.md`
- 参考实现：`https://github.com/sshnuke3/deepin-agent-teams`
- 远端调试主机：`hao@192.168.122.191`，密码 `123`
- 避免使用系统 `/tmp`，所有临时文件在本地仓库 `tmp/` 下
- 实际运行与调试在远端完成

---

## 2. 需求完成情况（截至当前）

### 2.1 核心闭环修复与稳定化（已完成）

- 协调器闭环改造已实现：
  - `app/core/orchestrator.py` 完整流程：`ROUTING -> PLANNING -> COLLECTING -> DIAGNOSING -> WAITING_CONFIRMATION -> EXECUTING -> VERIFYING -> REPORTING -> DONE`
  - 失败路径 `FAILED` 可回退
  - `audit.jsonl` 记录状态机日志
- 命令执行安全策略重写：
  - `app/safety/command_policy.py`
  - 白名单/高低风险/脚本化分级更明确
  - 对 `sudo` 与高风险命令执行控制
- 命令执行器加强：
  - `app/tools/command_runner.py`
  - 执行前策略校验、`dry_run`、超时与输出截断、审计归档
- 采集/规划/复核/执行/报告链路落地：
  - `app/agents/collector_agent.py`
  - `app/agents/planner_agent.py`
  - `app/agents/verifier_agent.py`
  - `app/agents/operator_agent.py`
  - `app/agents/reporter_agent.py`
- 报告结构化输出：
  - `app/tools/report_tool.py`
  - `ReportBundle` 增补字段并兼容路径类字段

### 2.2 GUI（悬浮球）实现（已完成）

- 参考实现风格（基于 `tmp/deepin-agent-teams/gui/floating_ball.py`）重构为本地可用版：
  - 新增：[app/gui/floating_ball.py](/home/hao/deepin-uos/app/gui/floating_ball.py)
  - 重写：[app/gui/main_window.py](/home/hao/deepin-uos/app/gui/main_window.py)
- 新增交互：
  - 右下角悬浮球常驻窗口
  - 拖拽 + 边缘吸附（动画）
  - 点击弹出诊断面板
  - 输入诊断需求后执行本地 Orchestrator
  - 输出任务摘要（任务ID/类型/状态/结论/验证/产物目录）
  - ball 状态图标与执行状态联动：`idle / working / success / error`

### 2.3 CLI 交互健壮化（已完成）

- `app/main.py`
  - 交互确认遇到 `EOFError` 不再崩溃，默认拒绝该次执行并继续收敛到 `DONE`
  - 避免了非 TTY 下输入中断导致流程失败

### 2.4 测试更新（已完成）

- 新增/更新：
  - `tests/test_command_runner.py`
  - `tests/test_command_policy.py`
  - `tests/test_orchestrator_flow.py`
  - `tests/test_reporter_agent.py`

---

## 3. 远端（192.168.122.191）调试记录

- 已将工程同步到远端：`~/deepin-uos`
- 已执行并通过：
  - `python -m app.main --mock --auto-confirm --cli "打印机连不上"`
  - `python -m app.main --mock --auto-confirm --cli "电脑没有声音了"`
  - `python -m app.main --mock --auto-confirm --cli "apt源坏了，更新不了软件"`
  - `python -m app.main --mock --auto-confirm --cli "网络老是连不上"`
  - `python -m app.main --mock --auto-confirm --cli "邮件发不出去，提示服务端拒绝"`
  - `python -m app.main --mock --cli "桌面很卡，蓝牙也有点不稳定"`
  - `python -m app.main --cli "发送工单请求：邮件服务异常"`
  - `printf "y\n" | python -m app.main --mock --cli "电脑没有声音了"`（修复前后对比后，现不再因 EOF 报错）
- 产物检查结果（远端）：
  - `audit.jsonl`、`commands.jsonl`、`task.json`、`diagnosis.*` 均正常生成
  - 最新任务可见状态链完整：`CREATED -> ROUTING -> ... -> DONE`

---

## 4. 已知现状与风险

- `python` 命令在某些环境中未指向 Python3；当前使用 `python3` 做远端执行/检查
- GUI 目前为“悬浮球 + 简版任务面板”，尚未补齐“右键菜单/托盘图标/最近任务历史持久化面板”
- 非 mock 场景的实际动作执行受系统环境限制（安全与权限）

---

## 5. 下步建议

1. ~~完成悬浮球的右键菜单与托盘退出逻辑（对齐参考体验）~~ ✅ 已完成
2. ~~面板内增加”打开产物目录/复制邮件草稿”快捷操作~~ ✅ 已完成
3. ~~补一版本地 GUI 启动说明到 docs，明确依赖与启动参数~~ ✅ 已完成（`docs/GUI_GUIDE.md`）
4. 必要时补充可视化验收步骤文档（非 mock 实机演示清单）

## 6. GUI 增强（2026-06-10 下午）

- `app/gui/main_window.py`：
  - 悬浮球右键菜单：打开诊断面板 / 打开产物目录 / 退出
  - 面板底部快捷操作按钮栏（任务完成后显示）：打开产物目录、复制邮件正文、打开诊断报告
  - 快捷按钮使用 `xdg-open` 打开路径，失败时 fallback 到 QMessageBox 提示
- `app/gui/floating_ball.py`：移除 enterEvent 中多余的 `_pos_animation.setDuration(120)`
- `docs/GUI_GUIDE.md`：新增 GUI 启动说明，涵盖依赖、启动命令、交互说明、产物目录结构、已知限制

## 7. 参赛完善（2026-06-10 下午）

### 7.1 代码质量修复
- `app/agents/verifier_agent.py`：将 `verify()` 函数包装为 `VerifierAgent` 类，同时保留模块级 `verify()` 向后兼容
- `app/agents/verifier_agent.py`：修复 `_verify_apt` 逻辑反转 bug（"no packages are" 表示正常而非异常）
- `app/core/orchestrator.py`：`_snapshot_to_text` 增加 dpkg/apt/nmcli 等键，增加 fallback 遍历所有采集结果
- `app/tools/apt_tool.py`：新增 `diagnose_apt()` 函数
- `app/tools/network_tool.py`：新增 `diagnose_network()` 函数
- `app/config.py`：增加全局配置常量（超时、LLM 默认值、隐私开关）

### 7.2 模块导出完善
- 所有 `__init__.py` 增加 `__all__` 导出：
  - `app/models/__init__.py` → BaseLLM, MockLLM, ErnieClient
  - `app/safety/__init__.py` → CommandPolicy, AuditLogger, sanitize_text/dict
  - `app/agents/__init__.py` → 全部 6 个 Agent 类
  - `app/tools/__init__.py` → CommandRunner, report_tool 函数
  - `app/storage/__init__.py` → ArtifactStore

### 7.3 测试完善
- `pytest.ini`：新增 pytest 配置
- `requirements.txt`：更新依赖说明
- 新增 3 个测试文件（16 个新用例）：
  - `tests/test_verifier_agent.py`（6 用例）
  - `tests/test_planner_agent.py`（4 用例）
  - `tests/test_collector_agent.py`（6 用例）
- **总计 30 个测试用例，全部通过**

### 7.4 文档完善
- `README.md`：完全重写，包含架构图、安装方法、6 个 Demo 场景、安全边界表、测试方法、已知限制
- `docs/architecture.md`：扩展为分层架构说明 + 数据流图
- `docs/security.md`：扩展为四级命令分类 + 隐私脱敏规则 + 审计日志格式
- `docs/demo-script.md`：扩展为 6 个场景 + GUI 操作步骤

## 8. 设置与 Debian 打包（2026-06-14）

### 8.1 参考项目依据

- 继续参考 `tmp/deepin-agent-teams`：
  - `config.py`：采用 `ernie-lite` + `ernie-3.5` 双文心模型配置
  - `model_router.py`：轻量任务走 lite，复杂诊断/报告任务走 strong，并支持降级
  - `gui/tray_icon.py`、`gui/chat_window.py`：GUI 常驻入口、菜单和后台线程执行方式

### 8.2 百度模型配置

- 新增 `app/settings.py`：
  - 用户配置路径：`~/.config/deepin-safeops-agent/settings.json`
  - 文件权限：`600`
  - 支持 `model_provider=mock/baidu`
  - 支持活动双模型配置：`ernie-lite` + `ernie-3.5`
  - 支持 AI Studio Access Token 与千帆 API Key / Secret Key 兼容字段
- 新增 `app/models/baidu_router.py`：
  - `summary/intent/classify/general` 路由到 lite
  - `diagnosis/report/email/printer/audio/network/apt` 路由到 strong
  - strong 失败时降级 lite
- 更新 `app/models/ernie_client.py`：
  - 增加规格要求的 SafeOps 安全系统提示词
  - 支持 AI Studio token 路径（优先使用 `erniebot`，缺失时走 HTTP fallback）
  - 模型只生成解释、总结、计划和报告，不直接执行命令
- 更新 GUI 设置面板：
  - 可配置默认 mock、模型提供方、Lite/Strong token、Lite/Strong 模型名、API Key/Secret
- 更新 `ReporterAgent` 与 `Orchestrator`：
  - 报告生成阶段可使用 LLM 做诊断说明增强
  - 模型失败时回退规则诊断摘要，不影响无 Key 演示

### 8.3 Debian 打包

- 新增 `debian/` 目录：
  - `debian/control`
  - `debian/rules`
  - `debian/changelog`
  - `debian/source/format`
  - `debian/deepin-safeops-agent.install`
  - `debian/bin/deepin-safeops-agent`
  - `debian/deepin-safeops-agent.desktop`
  - `debian/copyright`
  - `debian/README.Debian`
- 构建命令：

```bash
dpkg-buildpackage -us -uc -b
```

### 8.4 测试补充

- 新增 `tests/test_settings.py`
- 新增 `tests/test_baidu_router.py`
- 本地 `python3.11` 验证：
  - `py_compile` 通过
  - `tests/test_settings.py tests/test_baidu_router.py tests/test_reporter_agent.py tests/test_orchestrator_flow.py` 共 10 个用例通过
- 远端 `192.168.122.191` 验证：
  - `python3 -m py_compile ...` 通过
  - `python3 -m app.main --mock --cli "打印机连不上"` 输出 `DONE`
  - `dpkg-buildpackage -us -uc -b` 成功生成 `../deepin-safeops-agent_0.1.0_all.deb`
  - `dpkg-deb -c` 抽查确认包含 `/usr/bin/deepin-safeops-agent`、桌面文件、源码和文档
## 2026-06-21 晚间增强记录

- 新增 `app/context/environment_sensor.py`：采集活动窗口、桌面会话、显示服务、剪贴板摘要、相关进程和近期行为历史；默认不截图、不上传，剪贴板截断并脱敏。
- 新增 `app/skills/registry.py`：内置 `safeops.system_operator`、`safeops.info_collector`、`safeops.email_assistant`、`safeops.log_summarizer`、`safeops.general_triage`，按任务和上下文动态选择。
- 新增 `app/tools/email_assistant.py`：基于用户请求、环境上下文、诊断证据和建议动作生成邮件/工单草稿，草稿只落本地产物目录。
- 调整 `RouterAgent`：先使用用户明确输入路由，再用环境上下文补充，避免 Mock 场景多线索导致邮件请求误判为打印机请求。
- 调整 `Orchestrator`：每次 `run()` 重置状态机，解决 GUI/CLI 连续多次任务时状态停在 `DONE` 可能导致后续任务无法进入 `ROUTING` 的问题。
- 调整 `CollectorAgent`、`ReporterAgent`、`report_tool`：将环境上下文和 Skills 分工写入 Markdown 报告、JSON 产物和邮件草稿。
- 远程 deepin 25 机器完成最小可用性检查：`py_compile` 通过；`email_report` 和 `printer` 两个 Mock 场景均运行到 `DONE`。
- 远程运行日志已放在项目内 `~/deepin-safeops-agent/tmp/`，并清理了误放到远程 `/tmp` 的临时日志。
- GitHub 最新提交：`c901f32`。
