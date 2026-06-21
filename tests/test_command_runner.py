from app.tools.command_runner import CommandRunner, CommandExecutionError


def test_runner_blocks_script_only_commands_by_default():
    runner = CommandRunner(dry_run=False)
    try:
        runner.run("sudo systemctl restart cups", dry_run_override=False)
        raise AssertionError("should not execute script-only command")
    except CommandExecutionError:
        pass


def test_runner_allows_readonly_in_mock():
    runner = CommandRunner(dry_run=True)
    result = runner.run("cat /etc/os-release", dry_run_override=True, dry_run_output="ok")
    assert result.exit_code == 0
    assert result.stdout == "ok"
    assert result.skipped is True


def test_runner_reports_command_output():
    runner = CommandRunner(dry_run=True)
    result = runner.run(
        "systemctl --user restart pipewire",
        dry_run_override=True,
        dry_run_output="restarted",
    )
    assert result.exit_code == 0
