"""Command policy and category definitions."""
from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum


class CommandCategory(str, Enum):
    ALLOW_READONLY = "ALLOW_READONLY"
    ALLOW_LOW_RISK = "ALLOW_LOW_RISK"
    SCRIPT_ONLY = "SCRIPT_ONLY"
    DENY = "DENY"


@dataclass
class PolicyDecision:
    category: CommandCategory
    requires_confirmation: bool
    reason: str


class CommandPolicy:
    """Command policy based on a strict whitelist."""

    _DENY_PATTERNS = (
        r"(^|\s)rm\s+(-[\w-]+\s+)?-rf\s+/\s*($|\s)",
        r"(^|\s)mkfs(\s|$)",
        r"(^|\s)dd\s+if=",  # block direct disk writes
        r"\|\s*sh",  # pipe to shell
        r"curl\s+.*\|\s*sh",
        r"wget\s+.*\|\s*sh",
        r"shutdown(\s|$)",
        r"reboot(\s|$)",
        r"apt\s+purge",
        r"apt\s+autoremove -y",
        r"chown -R",
        r"chmod -R.*777",
    )

    _WHITELIST_READONLY = (
        r"^cat /etc/os-release(\s|$)",
        r"^uname -a(\s|$)",
        r"^df -h(\s|$)",
        r"^free -h(\s|$)",
        r"^lpstat -t(\s|$)",
        r"^lpinfo -v(\s|$)",
        r"^journalctl -u cups --no-pager -n 120(\s|$)",
        r"^systemctl status cups --no-pager(\s|$)",
        r"^systemctl --user status pipewire --no-pager(\s|$)",
        r"^systemctl --user status pipewire-pulse --no-pager(\s|$)",
        r"^pactl info(\s|$)",
        r"^pactl list short sinks(\s|$)",
        r"^pactl get-default-sink(\s|$)",
        r"^nmcli dev status(\s|$)",
        r"^nmcli conn show --active(\s|$)",
        r"^dpkg --audit(\s|$)",
        r"^apt-cache policy(\s|$)",
    )

    _WHITELIST_LOW_RISK = (
        r"^systemctl --user restart pipewire(\s|$)",
        r"^systemctl --user restart pipewire-pulse(\s|$)",
    )

    _WHITELIST_SCRIPT_ONLY = (
        r"^sudo systemctl restart cups(\s|$)",
        r"^sudo apt install --reinstall printer-driver-all cups-filters(\s|$)",
        r"^sudo dpkg --configure -a(\s|$)",
        r"^sudo apt install -f(\s|$)",
        r"^sudo chmod(\s|$)",
        r"^sudo chown(\s|$)",
        r"^sudo lpadmin -x .+(\s|$)",
    )

    def _match_prefix(self, cmd: str, pattern: str) -> bool:
        return bool(re.match(pattern, cmd.strip()))

    def _is_readonly(self, cmd: str) -> bool:
        return any(self._match_prefix(cmd, p) for p in self._WHITELIST_READONLY)

    def _is_low_risk(self, cmd: str) -> bool:
        return any(self._match_prefix(cmd, p) for p in self._WHITELIST_LOW_RISK)

    def _is_script_only(self, cmd: str) -> bool:
        return any(self._match_prefix(cmd, p) for p in self._WHITELIST_SCRIPT_ONLY)

    def classify(self, command: str) -> PolicyDecision:
        command = (command or "").strip()
        if not command:
            return PolicyDecision(CommandCategory.DENY, True, "empty command")

        if any(re.search(pattern, command) for pattern in self._DENY_PATTERNS):
            return PolicyDecision(CommandCategory.DENY, True, "matched deny pattern")

        if self._is_script_only(command):
            return PolicyDecision(CommandCategory.SCRIPT_ONLY, True, "high/medium risk, script only")

        if self._is_low_risk(command):
            return PolicyDecision(CommandCategory.ALLOW_LOW_RISK, True, "low risk, requires user confirmation")

        if self._is_readonly(command):
            return PolicyDecision(CommandCategory.ALLOW_READONLY, False, "readonly command")

        if command.startswith("sudo "):
            inner = command[5:].strip()
            if self._is_script_only(inner):
                return PolicyDecision(CommandCategory.SCRIPT_ONLY, True, "sudo command requires script execution")
            if self._is_low_risk(inner) or self._is_readonly(inner):
                return PolicyDecision(CommandCategory.SCRIPT_ONLY, True, "sudo command not executed directly")
            return PolicyDecision(CommandCategory.DENY, True, "sudo command not in whitelist")

        return PolicyDecision(CommandCategory.DENY, True, "command not in whitelist")
