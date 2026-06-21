from pathlib import Path

from app.agents.reporter_agent import ReporterAgent
from app.core.schemas import VerificationResult
from app.storage.artifact_store import ArtifactStore


def test_reporter_sanitizes(tmp_path):
    store = ArtifactStore(task_id="task-test", root=tmp_path)
    agent = ReporterAgent()
    bundle = agent.build(
        store=store,
        task_id="task-test",
        task_type="printer",
        request_text="张三路径 /home/zhangsan 邮箱 a@b.com",
        evidence=["/home/zhangsan 的打印服务", "a@b.com"],
        suggested_actions=["sudo systemctl restart cups"],
        verification=VerificationResult(passed=True, summary="done", evidence=[]),
        collect_snapshot="/home/zhangsan",
    )
    assert "<user>" in Path(bundle.markdown_path).read_text(encoding="utf-8")
    assert "<email>" in Path(bundle.email_body_path).read_text(encoding="utf-8")
    assert "附件说明" in Path(bundle.email_body_path).read_text(encoding="utf-8")
    assert bundle.email_body == Path(bundle.email_body_path).read_text(encoding="utf-8")
