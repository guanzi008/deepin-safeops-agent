# GUI 启动说明

## 依赖

GUI 基于 PyQt5 构建。首次使用前请确保安装依赖：

```bash
pip install PyQt5
# 或
pip install -r requirements.txt
```

`requirements.txt` 中需包含 `PyQt5>=5.15`。

## 启动命令

```bash
# 方式一：使用脚本
./run_demo.sh --gui

# 方式二：直接运行
python -m app.main --mock --gui

# 如需关闭 mock 模式（真实环境执行，需 sudo 权限）
python -m app.main --gui
```

启动后桌面右下角会出现一个蓝色悬浮球 🤖。

## 悬浮球交互

| 操作 | 效果 |
|------|------|
| **左键点击** | 弹出诊断面板 |
| **拖拽** | 移动悬浮球位置，松手后自动吸附到屏幕左右边缘 |
| **右键点击** | 弹出上下文菜单 |
| **鼠标悬停** | 悬浮球略微放大 |

### 右键菜单

- **🔍 打开诊断面板** — 与左键点击相同，打开/关闭面板
- **设置** — 配置运行模式和百度文心双模型
- **📂 打开产物目录** — 打开最近一次诊断任务的产物目录（含 `diagnosis.md`、`email_draft.md` 等）；若无最近任务则置灰
- **❌ 退出** — 退出程序

## 诊断面板

面板包含以下区域：

1. **输入框** — 输入故障描述，例如 "打印机连不上"、"电脑没有声音了"
2. **自动确认复选框** — mock 模式下默认勾选，非 mock 模式下可手动勾选
3. **开始诊断按钮** — 点击后执行完整诊断流程
4. **日志输出区** — 实时显示诊断结果和关键信息
5. **快捷操作按钮栏** — 任务完成后出现

### 设置面板

设置面板保存到 `~/.config/deepin-safeops-agent/settings.json`，文件权限为 `600`。按活动要求，百度模型配置采用双模型路由：

| 配置项 | 说明 |
|------|------|
| 模型提供方 | `MockLLM` 或 `百度文心双模型` |
| 默认 mock 模式 | 无 API Key 演示时保持开启 |
| Lite Token | `ernie-lite` 使用的 AI Studio Access Token |
| Strong Token | `ernie-3.5` 使用的 AI Studio Access Token；为空时复用 Lite Token |
| Lite 模型 | 默认 `ernie-lite`，用于摘要、分类、通用说明 |
| Strong 模型 | 默认 `ernie-3.5`，用于诊断、报告、邮件草稿增强 |
| API Key / Secret Key | 兼容千帆 API Key 模式 |

模型只用于解释、总结、计划和报告增强，不参与命令白名单外的命令生成与执行。

### 快捷操作按钮（任务完成后显示）

| 按钮 | 功能 |
|------|------|
| **📂 打开产物目录** | 使用系统默认文件管理器打开 artifact 目录 |
| **📋 复制邮件正文** | 读取 `email_draft.md` 内容并复制到系统剪贴板 |
| **📝 打开诊断报告** | 使用系统默认应用打开 `diagnosis.md` |

## 产物目录

每个诊断任务在 `~/.local/share/deepin-safeops-agent/artifacts/<task-id>/` 下生成独立目录，包含：

| 文件 | 说明 |
|------|------|
| `diagnosis.md` | Markdown 格式的诊断报告 |
| `diagnosis.json` | 结构化诊断数据（JSON） |
| `email_draft.md` | 邮件/工单草稿 |
| `repair_script.sh` | 修复脚本（需要高权限操作时生成） |
| `task.json` | 完整任务状态和结果 |
| `audit.jsonl` | 状态机审计日志 |
| `commands.jsonl` | 命令执行日志 |
| `support_bundle.txt` | 工单支持材料索引 |

## 已知限制

- 悬浮球不在系统任务栏显示（使用 `Qt.Tool` 标志）
- 尚未实现系统托盘图标（退出需通过右键菜单）
- 非 mock 模式下实际修复命令需要 sudo 权限，受系统环境限制
- 诊断面板为简化版，尚未集成历史任务列表和完整诊断详情
