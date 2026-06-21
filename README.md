# Deepin SafeOps Agent

面向 deepin 25 / UOS 的可审计系统诊断与安全修复智能体。

通过自然语言理解用户遇到的系统问题，采集本机状态和相关日志，生成诊断结论和修复计划，在用户确认后执行安全修复动作，并在执行后验证结果，最后导出 Markdown / JSON / 邮件草稿形式的诊断报告。

## 核心能力

| 能力 | 说明 |
|------|------|
| **任务路由** | 关键词匹配自动识别：打印机 / 音频 / 网络 / APT / 邮件工单 |
| **状态机驱动** | 9 阶段状态流转（CREATED → ROUTING → PLANNING → ... → DONE），异常自动回退 |
| **安全命令执行** | 四类命令分级：只读 / 低风险 / 脚本化 / 禁止，白名单策略 |
| **用户确认** | 所有写操作需用户确认；高风险默认只生成脚本 |
| **审计可追溯** | JSONL 审计日志 + 命令执行日志，完整记录状态机流转 |
| **报告导出** | Markdown 诊断报告 + JSON 结构化记录 + 邮件/工单草稿 |
| **悬浮球 GUI** | 桌面右下角常驻悬浮球，拖拽吸附 + 右键菜单 + 诊断面板 |
| **百度模型配置** | 按活动要求支持 ernie-lite + ernie-3.5 双文心模型路由，默认 Mock 可无 Key 演示 |

## 系统架构

```
┌─────────────────────────────────────────────────────┐
│                  交互层 (CLI / GUI)                  │
│   app/main.py  │  app/gui/floating_ball.py           │
├─────────────────────────────────────────────────────┤
│               调度层 (Orchestrator)                   │
│   app/core/orchestrator.py  │  app/core/task_state.py │
├──────────────┬───────────┬──────────┬───────────────┤
│  RouterAgent │ PlannerAgent│CollectorAgent│OperatorAgent│
│  VerifierAgent│ReporterAgent│              │              │
├──────────────┴───────────┴──────────┴───────────────┤
│               工具层 & 安全层                         │
│  CommandRunner │ CommandPolicy │ cups/audio/apt/net   │
│  AuditLogger   │ PrivacyGuard  │ ReportTool           │
├─────────────────────────────────────────────────────┤
│               存储层                                  │
│  ArtifactStore (本地 JSONL + Markdown)               │
└─────────────────────────────────────────────────────┘
```

## 安装方法

### 系统要求

- **Python**: 3.10+（项目代码使用 `|` 联合类型语法，不兼容 3.9 以下）
- **桌面环境**: deepin 25 / UOS 或任意 Linux 桌面
- **GUI 依赖**: PyQt5 >= 5.15

### 安装步骤

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 验证安装
python -m app.main --mock --cli "打印机连不上"
```

> 如果没有 GUI 依赖，可使用 `--cli` 纯命令行模式，或 `pip install PyQt5` 后再试。

## 运行方法

### CLI 模式

```bash
# 交互模式
python -m app.main --mock

# 单条诊断
python -m app.main --mock --cli "打印机连不上"
python -m app.main --mock --cli "电脑没有声音了" --auto-confirm
python -m app.main --mock --cli "apt源坏了，更新不了软件"
python -m app.main --mock --cli "网络老是连不上"

# 邮件/工单生成
python -m app.main --mock --cli "发送工单请求：邮件服务异常"
```

### GUI 模式（悬浮球）

```bash
# 启动悬浮球
python -m app.main --mock --gui

# 或使用快捷脚本
./run_demo.sh --gui
```

悬浮球位于桌面右下角，支持：
- **左键点击**: 打开诊断面板
- **拖拽**: 移动位置，松手自动吸附屏幕边缘
- **右键菜单**: 打开面板 / 打开产物目录 / 退出

## Demo 场景

### 场景 1：打印机连不上

```bash
python -m app.main --mock --cli "打印机连不上，帮我检查"
```

自动采集 CUPS 服务状态、打印队列、设备发现、CUPS 日志，给出诊断结论和修复建议。

### 场景 2：电脑没有声音

```bash
python -m app.main --mock --cli "电脑没有声音了" --auto-confirm
```

自动采集 PipeWire / PulseAudio 状态、输出设备、音量状态，支持确认后重启音频服务。

### 场景 3：邮件工单生成

```bash
python -m app.main --mock --cli "邮件发不出去，提示服务端拒绝"
```

自动生成 `diagnosis.md`、`diagnosis.json`、`email_draft.md`、`repair_script.sh` 等产物。

## 安全边界

| 类别 | 策略 |
|------|------|
| **只读命令** | 白名单内的命令可直接执行（如 `systemctl status`, `lpstat`, `pactl info`） |
| **低风险命令** | 用户确认后可执行（如 `systemctl --user restart pipewire`） |
| **中/高风险** | 只生成脚本，不直接执行（如 `sudo systemctl restart cups`） |
| **禁止命令** | 直接拒绝：`rm -rf /`, `mkfs`, `dd`, `curl|sh`, `apt purge` 等 |
| **sudo** | 不直接执行 sudo 命令，默认生成脚本 |
| **隐私** | `/home/<user>` 自动脱敏，邮箱/手机号脱敏 |
| **Mock 模式** | `--mock` 下所有命令返回模拟数据，不触达真实系统 |

## 目录结构

```text
deepin-uos/
├── app/
│   ├── main.py               # 入口：CLI 解析 + GUI 启动
│   ├── config.py             # 全局配置
│   ├── agents/               # 智能体角色
│   │   ├── router_agent.py   # 任务类型路由
│   │   ├── planner_agent.py  # 生成采集/修复计划
│   │   ├── collector_agent.py# 执行只读采集
│   │   ├── operator_agent.py # 执行修复动作
│   │   ├── verifier_agent.py # 修复后验证
│   │   └── reporter_agent.py # 生成报告/邮件
│   ├── core/                 # 核心编排
│   │   ├── orchestrator.py   # 状态机调度
│   │   ├── task_state.py     # 状态机定义
│   │   └── schemas.py        # 数据结构
│   ├── gui/                  # GUI 组件
│   │   ├── floating_ball.py  # 悬浮球控件
│   │   ├── main_window.py    # 面板 + 控制器
│   │   └── ...
│   ├── models/               # LLM 层
│   │   ├── base_llm.py       # 抽象基类
│   │   ├── mock_llm.py       # Mock 实现（无需 API Key）
│   │   ├── baidu_router.py   # 双文心模型路由
│   │   └── ernie_client.py   # 文心 API 适配
│   ├── safety/               # 安全层
│   │   ├── command_policy.py # 命令白名单
│   │   ├── audit_log.py      # JSONL 审计日志
│   │   └── privacy_guard.py  # PII 脱敏
│   ├── tools/                # 工具层
│   │   ├── command_runner.py # 命令执行引擎
│   │   ├── cups_tool.py      # 打印机诊断
│   │   ├── audio_tool.py     # 音频诊断
│   │   ├── apt_tool.py       # APT 诊断
│   │   ├── network_tool.py   # 网络诊断
│   │   └── report_tool.py    # 报告生成
│   └── storage/              # 存储层
│       └── artifact_store.py # 产物目录管理
├── docs/
│   ├── deepin_safeops_agent_ai_dev_spec.md  # 完整开发规格
│   ├── architecture.md       # 架构说明
│   ├── security.md           # 安全说明
│   ├── demo-script.md        # 演示脚本
│   ├── GUI_GUIDE.md          # GUI 启动说明
│   └── QUALITY.md            # 质量说明
├── tests/                    # 单元测试
├── examples/                 # 示例数据
├── requirements.txt
├── run_demo.sh
└── README.md
```

## 测试方法

```bash
# 运行所有测试
pytest tests/ -v

# 运行单个测试
pytest tests/test_command_policy.py -v
pytest tests/test_orchestrator_flow.py -v
```

## Debian 打包

项目已包含 `debian/` 打包目录，可在安装 `debhelper`、`dh-python` 后构建：

```bash
dpkg-buildpackage -us -uc -b
```

安装后提供命令：

```bash
deepin-safeops-agent --mock --cli "打印机连不上"
deepin-safeops-agent --mock --gui
```

### 手工验收

```bash
# 1. 完整打印机诊断
python -m app.main --mock --cli "打印机连不上"

# 2. 音频诊断（自动确认）
python -m app.main --mock --cli "电脑没有声音了" --auto-confirm

# 3. 检查产物
ls ~/.local/share/deepin-safeops-agent/artifacts/

# 4. GUI 模式
./run_demo.sh --gui
```

## 已知限制

- **模型接入**: 默认使用 MockLLM；配置百度凭据后可按活动要求使用 ernie-lite + ernie-3.5 双模型路由
- **GUI**: 悬浮球 + 简版面板，尚未实现系统托盘图标和历史任务持久化面板
- **Python 版本**: 代码使用 `|` 联合类型语法，需要 Python 3.10+
- **非 mock 场景**: 真实修复命令需要 sudo 权限，受系统环境限制
- **场景覆盖**: 第一版仅覆盖打印机、音频、APT、网络核心场景

## 项目背景

本项目按照 deepin SafeOps Agent AI 开发规格实现，核心设计理念：

1. **可审计** — 所有动作写入 JSONL 审计日志，状态机流转可追溯
2. **安全可控** — 命令白名单 + 风险分级 + 用户确认，模型不直接生成并执行危险命令
3. **可演示** — `--mock` 模式下无需 API Key 即可跑通完整诊断流程
4. **可扩展** — LLM 层抽象为接口，百度模型只用于解释、总结和报告增强，不直接执行命令
