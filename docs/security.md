# 安全说明

## 命令安全策略

### 四级分类

| 级别 | 策略 | 示例 |
|------|------|------|
| **ALLOW_READONLY** | 允许直接执行 | `systemctl status cups`, `lpstat -t`, `pactl info`, `df -h`, `uname -a` |
| **ALLOW_LOW_RISK** | 用户确认后执行 | `systemctl --user restart pipewire`, `systemctl --user restart pipewire-pulse` |
| **SCRIPT_ONLY** | 只生成脚本，不直接执行 | `sudo systemctl restart cups`, `sudo apt install --reinstall ...`, `sudo dpkg --configure -a` |
| **DENY** | 禁止生成和执行 | `rm -rf /`, `mkfs`, `dd`, `curl|sh`, `wget|sh`, `apt purge`, `apt autoremove -y` |

### 执行约束

- 所有命令必须通过 `CommandPolicy` 检查
- 模型不直接生成并执行命令
- 高风险动作必须用户确认
- 脚本带 `set -euo pipefail` 和 `read -p "Type YES to continue"` 确认头
- 超时默认 10 秒，输出截断 4000 字符

## 隐私保护

### 自动脱敏字段

| 字段 | 规则 | 示例 |
|------|------|------|
| 用户路径 | 正则 `/home/[a-zA-Z0-9_]+` | `/home/alice` → `/home/<user>` |
| 邮箱地址 | 正则 `[\w.-]+@[\w.-]+\.\w+` | `name@example.com` → `<email>` |
| 手机号 | 正则 `1[3-9]\d{9}` | `13812340000` → `<phone>` |

### 不采集的内容

- 剪贴板内容：默认不采集，需用户授权
- 截图/屏幕截图：默认不采集，需用户授权
- 日志不上传外部服务

## 审计要求

### 审计日志 (`audit.jsonl`)

每条记录包含：
```json
{"timestamp": "...", "task_id": "...", "state_from": "...", "state_to": "...",
 "action": "...", "risk_level": "...", "requires_confirmation": false,
 "user_confirmed": false, "result_summary": ""}
```

### 命令执行日志 (`commands.jsonl`)

每条记录包含：
```json
{"timestamp": "...", "task_id": "...", "command": "...", "exit_code": 0,
 "stdout_summary": "...", "stderr_summary": "", "duration_ms": 12}
```
