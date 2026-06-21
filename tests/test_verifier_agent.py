from app.agents.verifier_agent import VerifierAgent, verify


def test_verifier_agent_is_class():
    """VerifierAgent should be a class with a .verify() method."""
    agent = VerifierAgent()
    result = agent.verify("printer", {}, {})
    assert hasattr(result, "passed")
    assert isinstance(result.passed, bool)


def test_verifier_agent_printer_active():
    agent = VerifierAgent()
    after = {
        "systemctl status cups --no-pager": "active (running)",
        "lpstat -t": "scheduler is running\nprinter1 is idle",
        "lpinfo -v": "network ipp://printer/ipp/print",
    }
    result = agent.verify("printer", {}, after)
    assert result.passed


def test_verifier_agent_printer_inactive():
    agent = VerifierAgent()
    after = {
        "systemctl status cups --no-pager": "inactive (dead)",
        "lpstat -t": "scheduler is not running",
        "lpinfo -v": "no local printers",
    }
    result = agent.verify("printer", {}, after)
    assert not result.passed


def test_verifier_agent_audio_all_good():
    agent = VerifierAgent()
    after = {
        "systemctl --user status pipewire --no-pager": "active (running)",
        "systemctl --user status pipewire-pulse --no-pager": "active (running)",
        "pactl list short sinks": "alsa_output.pci-0000_00_1f.3.analog-stereo",
        "pactl get-default-sink": "alsa_output.pci-0000_00_1f.3.analog-stereo",
    }
    result = agent.verify("audio", {}, after)
    assert result.passed


def test_verifier_agent_apt_clean():
    agent = VerifierAgent()
    after = {"dpkg --audit": "no packages are in a half-configured state"}
    result = agent.verify("apt", {}, after)
    assert result.passed


def test_legacy_module_wrapper():
    """The module-level verify() function should still work for backward compat."""
    result = verify("network", {}, {})
    assert result.passed  # network has no strict verification
