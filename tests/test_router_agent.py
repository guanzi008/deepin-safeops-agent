from app.agents.router_agent import RouterAgent
from app.core.schemas import TaskType


def test_route_printer():
    assert RouterAgent().route("打印机连不上") == TaskType.PRINTER


def test_route_audio():
    assert RouterAgent().route("电脑没有声音") == TaskType.AUDIO


def test_route_apt():
    assert RouterAgent().route("apt 安装失败") == TaskType.APT


def test_route_email():
    assert RouterAgent().route("帮我写邮件给同事") == TaskType.EMAIL_REPORT
