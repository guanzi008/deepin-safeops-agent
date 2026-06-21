from app.agents.collector_agent import CollectorAgent, diagnose_from_data
from app.core.schemas import CommandResult, TaskType
from app.tools.command_runner import CommandRunner


def _mock_runner(mock_output="ok"):
    return CommandRunner(dry_run=True, timeout_seconds=5, task_id="test", audit_logger=None)


def test_collector_printer(mock=False):
    agent = CollectorAgent()
    runner = _mock_runner()
    result = agent.collect(TaskType.PRINTER, runner, mock=True)
    assert result
    # Should contain at least cups-related keys
    assert any("cups" in k.lower() or "lpstat" in k.lower() for k in result)


def test_collector_audio():
    agent = CollectorAgent()
    runner = _mock_runner()
    result = agent.collect(TaskType.AUDIO, runner, mock=True)
    assert result
    assert any("pipewire" in k.lower() or "pactl" in k.lower() for k in result)


def test_collector_apt():
    agent = CollectorAgent()
    runner = _mock_runner()
    result = agent.collect(TaskType.APT, runner, mock=True)
    assert result
    assert "dpkg --audit" in result


def test_collector_network():
    agent = CollectorAgent()
    runner = _mock_runner()
    result = agent.collect(TaskType.NETWORK, runner, mock=True)
    assert result
    assert "nmcli dev status" in result


def test_diagnose_from_data_printer():
    data = {
        "systemctl status cups --no-pager": CommandResult(
            "systemctl status cups --no-pager", 0, "active (running)", "", 10
        ),
        "lpstat -t": CommandResult("lpstat -t", 0, "scheduler is running\nprinter1 is idle", "", 10),
        "lpinfo -v": CommandResult("lpinfo -v", 0, "network ipp://printer/ipp/print", "", 10),
    }
    evidence = diagnose_from_data(TaskType.PRINTER, data)
    assert evidence
    assert isinstance(evidence, list)


def test_diagnose_from_data_audio_empty_sinks():
    data = {
        "systemctl --user status pipewire --no-pager": CommandResult(
            "systemctl --user status pipewire --no-pager", 0, "active (running)", "", 10
        ),
        "systemctl --user status pipewire-pulse --no-pager": CommandResult(
            "systemctl --user status pipewire-pulse --no-pager", 0, "inactive (dead)", "", 10
        ),
        "pactl list short sinks": CommandResult("pactl list short sinks", 0, "", "", 10),
        "pactl get-default-sink": CommandResult("pactl get-default-sink", 0, "", "", 10),
    }
    evidence = diagnose_from_data(TaskType.AUDIO, data)
    assert any("异常" in e or "未" in e for e in evidence)
