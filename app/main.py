"""Entry point."""
from __future__ import annotations

import argparse
import sys
from typing import Optional

from app.core.orchestrator import Orchestrator
from app.core.schemas import ActionStep
from app.settings import build_llm, load_settings


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Deepin SafeOps Agent")
    parser.add_argument("--mock", dest="mock", action="store_true", default=None, help="禁用真实执行，输出演示结果")
    parser.add_argument("--no-mock", dest="mock", action="store_false", help="使用真实采集/执行策略")
    parser.add_argument("--cli", nargs="?", const=None, default=None, help="CLI 单条输入（可直接提供文本）")
    parser.add_argument("--auto-confirm", action="store_true", help="修复动作自动确认")
    parser.add_argument("--gui", action="store_true", help="启动 GUI")
    return parser


def _confirm_prompt(step: ActionStep) -> bool:
    prompt = (
        f"执行动作: {step.title}\n"
        f"  命令: {step.command}\n"
        "确认执行？[y/N]: "
    )
    while True:
        try:
            ans = input(prompt).strip().lower()
        except EOFError:
            print("\n未读取到用户输入，默认拒绝执行该动作。")
            return False

        if ans in {"y", "yes"}:
            return True
        if ans in {"", "n", "no"}:
            return False
        print("无效输入，请输入 y 或 n。")


def _run_cli(args: argparse.Namespace) -> int:
    settings = load_settings()
    mock_mode = settings.use_mock_by_default if args.mock is None else bool(args.mock)
    orch = Orchestrator(mock=mock_mode, llm=build_llm(settings))

    if args.cli is None:
        try:
            request_text = input("请输入诊断需求: ").strip()
        except EOFError:
            print("未读取到用户输入。")
            return 1
    else:
        request_text = args.cli.strip()

    def confirmation_cb(step: ActionStep) -> bool:
        if args.auto_confirm:
            return True
        return _confirm_prompt(step)

    result = orch.run(request_text, confirmation_cb=confirmation_cb)

    print("=== 诊断结果 ===")
    if "error" in result:
        print(f"任务失败：{result['error']}")
        return 1
    print(f"任务ID: {result['task_id']}")
    print(f"任务类型: {result['task_type']}")
    print(f"状态: {result['state']}")
    diag = result.get("diagnosis")
    if hasattr(diag, "root_cause"):
        print(f"结论: {diag.root_cause}")
    verify = result.get("verification")
    if hasattr(verify, "summary"):
        print(f"验证: {verify.summary}")
    report = result.get("report")
    if report:
        print(f"报告: {report.markdown_path}")
        print(f"JSON: {report.json_path}")
        print(f"邮件草稿: {report.email_body_path}")
    print(f"产物目录: {result.get('artifact_dir')}")
    return 0


def _run_gui(args: argparse.Namespace) -> int:
    from app.gui.main_window import run_gui

    settings = load_settings()
    mock_mode = settings.use_mock_by_default if args.mock is None else bool(args.mock)
    run_gui(mock=mock_mode)
    return 0


def main(argv: Optional[list[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.gui:
        return _run_gui(args)
    return _run_cli(args)


if __name__ == "__main__":
    raise SystemExit(main())
