# 演示脚本

## 场景 1：打印机连不上

**目的**: 展示完整的打印机诊断流程 — 路由 → 采集 → 诊断 → 修复建议 → 报告导出

```bash
# CLI 演示
python -m app.main --mock --cli "打印机连不上，帮我检查"
```

**演示步骤**:
1. 输入命令，系统识别任务类型为 `printer`
2. 展示将采集的命令：`systemctl status cups`, `lpstat -t`, `lpinfo -v`, `journalctl -u cups`
3. 展示诊断结论（如 CUPS 服务异常 / 未发现打印队列 / 设备发现异常）
4. 展示修复建议及风险等级（低风险/脚本化）
5. 查看产物目录中生成的文件：

```bash
ls ~/.local/share/deepin-safeops-agent/artifacts/task-*-printer/
# diagnosis.md  diagnosis.json  email_draft.md  repair_script.sh  ...
```

6. 查看报告内容：

```bash
cat ~/.local/share/deepin-safeops-agent/artifacts/task-*-printer/diagnosis.md
```

## 场景 2：电脑没有声音

**目的**: 展示音频诊断流程 + 自动确认执行

```bash
python -m app.main --mock --cli "电脑没有声音了" --auto-confirm
```

**演示步骤**:
1. 系统识别任务类型为 `audio`
2. 采集 PipeWire 状态、pactl 信息、输出设备列表
3. 展示诊断结论
4. 自动确认低风险修复动作（`systemctl --user restart pipewire`）
5. 修复后重新验证音频状态
6. 生成报告

## 场景 3：APT 软件源异常

```bash
python -m app.main --mock --cli "apt源坏了，更新不了软件"
```

**演示步骤**:
1. 识别为 `apt` 类型
2. 执行 `dpkg --audit` 和 `apt-cache policy`
3. 展示修复建议

## 场景 4：网络异常

```bash
python -m app.main --mock --cli "网络老是连不上"
```

## 场景 5：邮件工单生成

```bash
python -m app.main --mock --cli "邮件发不出去，提示服务端拒绝"
```

**演示步骤**:
1. 识别为 `email_report` 类型
2. 采集系统环境信息
3. 生成 `email_draft.md` 邮件草稿
4. 查看邮件格式：

```bash
cat ~/.local/share/deepin-safeops-agent/artifacts/task-*-email_report/email_draft.md
```

## 场景 6：GUI 悬浮球模式

```bash
./run_demo.sh --gui
```

**演示步骤**:
1. 桌面右下角出现蓝色悬浮球 🤖
2. 左键点击打开诊断面板
3. 输入 "打印机连不上"，点击 "开始诊断"
4. 查看诊断结果和产物路径
5. 右键悬浮球弹出菜单：打开面板 / 打开产物目录 / 退出
6. 点击面板底部 "📂 打开产物目录" 打开文件管理器
7. 点击 "📋 复制邮件正文" 复制邮件草稿到剪贴板
8. 右键悬浮球 → 退出

## GUI 快捷操作演示

任务完成后，面板底部出现三个按钮：

| 按钮 | 演示 |
|------|------|
| 📂 打开产物目录 | 点击后弹出文件管理器显示任务产物 |
| 📋 复制邮件正文 | 点击后邮件草稿复制到剪贴板，可粘贴到邮件客户端 |
| 📝 打开诊断报告 | 点击后用默认编辑器打开 diagnosis.md |
