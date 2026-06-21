from app.models.baidu_router import BaiduModelRouter


class FakeClient:
    def __init__(self, result, fail=False):
        self.result = result
        self.fail = fail
        self.calls = 0

    def generate(self, prompt, system_prompt=""):
        self.calls += 1
        if self.fail:
            raise RuntimeError("failed")
        return self.result


def test_router_uses_strong_for_diagnosis():
    lite = FakeClient("lite")
    strong = FakeClient("strong")
    router = BaiduModelRouter(lite_client=lite, strong_client=strong)

    assert router.generate_for_task("diagnosis", "prompt") == "strong"
    assert strong.calls == 1
    assert lite.calls == 0


def test_router_uses_lite_for_summary():
    lite = FakeClient("lite")
    strong = FakeClient("strong")
    router = BaiduModelRouter(lite_client=lite, strong_client=strong)

    assert router.generate_for_task("summary", "prompt") == "lite"
    assert lite.calls == 1
    assert strong.calls == 0


def test_router_falls_back_to_lite_when_strong_fails():
    lite = FakeClient("lite")
    strong = FakeClient("strong", fail=True)
    router = BaiduModelRouter(lite_client=lite, strong_client=strong)

    assert router.generate_for_task("report", "prompt") == "lite"
    assert strong.calls == 1
    assert lite.calls == 1
