from app.safety.command_policy import CommandPolicy, CommandCategory


def test_readonly_allowed():
    policy = CommandPolicy()
    assert policy.classify("cat /etc/os-release").category == CommandCategory.ALLOW_READONLY


def test_low_risk_command():
    policy = CommandPolicy()
    d = policy.classify("systemctl --user restart pipewire")
    assert d.category == CommandCategory.ALLOW_LOW_RISK
    assert d.requires_confirmation is True


def test_sudo_script_only():
    policy = CommandPolicy()
    assert policy.classify("sudo systemctl restart cups").category == CommandCategory.SCRIPT_ONLY
    assert policy.classify("sudo lpadmin -x old-printer").category == CommandCategory.SCRIPT_ONLY


def test_denied_command():
    policy = CommandPolicy()
    assert policy.classify("rm -rf /").category == CommandCategory.DENY
    assert policy.classify("apt purge something").category == CommandCategory.DENY
