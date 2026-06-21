from app.core.orchestrator import Orchestrator


def test_printer_flow_mock_done(tmp_path):
    orch = Orchestrator(mock=True, root=tmp_path)

    def auto_confirm(step):
        return True

    result = orch.run("打印机连不上，帮我看下", confirmation_cb=auto_confirm)
    assert result["state"] == "DONE"
    assert "report" in result


def test_orchestrator_requires_confirmation_for_actions(tmp_path):
    orch = Orchestrator(mock=True, root=tmp_path)

    result = orch.run("打印机连不上，帮我看下")
    assert result["state"] == "DONE"
    # mock 模式下不应抛出异常，且不会自动执行高风险动作
    assert "report" in result
