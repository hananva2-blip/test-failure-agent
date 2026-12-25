"""Tests the agent with a fake client, so they are free and need no API key."""
from types import SimpleNamespace

import anthropic
import httpx2
import pytest

from agent import MAX_STEPS, Verdict, build_prompt, investigate
from failures import Failure
from report import build_report

FAILURE = Failure("tests/test_shop.py::test_total", "assert 100 == 90")
VERDICT = Verdict(
    category="product_bug", confidence="high", explanation="No discount.", evidence=["shop.py"], suggested_fix="Use >="
)


def message(stop_reason, verdict=None):
    usage = SimpleNamespace(
        input_tokens=1000, output_tokens=100, cache_creation_input_tokens=0, cache_read_input_tokens=None
    )
    return SimpleNamespace(stop_reason=stop_reason, parsed_output=verdict, usage=usage)


class FakeClient:
    def __init__(self, messages, error=None):
        self.beta = self.messages = self
        self.replies, self.error = messages, error

    def tool_runner(self, **kwargs):
        self.request = kwargs
        yield from self.replies
        if self.error:
            raise self.error


def test_returns_verdict_and_cost(tmp_path):
    client = FakeClient([message("tool_use"), message("end_turn", VERDICT)])
    result = investigate(client, FAILURE, tmp_path)
    assert result.verdict == VERDICT
    assert result.steps == 2
    assert result.cost == pytest.approx(0.012)
    assert client.request["max_iterations"] == MAX_STEPS


@pytest.mark.parametrize("stop_reason", ["tool_use", "max_tokens", "refusal", "schema_enforcement_failed"])
def test_no_verdict_when_the_agent_stops_early(tmp_path, stop_reason):
    result = investigate(FakeClient([message(stop_reason)]), FAILURE, tmp_path)
    assert result.verdict is None
    assert stop_reason in result.problem


def test_api_error_is_reported(tmp_path):
    error = anthropic.APIConnectionError(request=httpx2.Request("POST", "https://example.com"))
    result = investigate(FakeClient([message("tool_use")], error), FAILURE, tmp_path)
    assert result.verdict is None
    assert "APIConnectionError" in result.problem
    assert "No answer" in build_report([result])


def test_screenshot_is_sent():
    content = build_prompt(Failure("test", "error", b"png"))
    assert [block["type"] for block in content] == ["image", "text"]


def test_report(tmp_path):
    result = investigate(FakeClient([message("end_turn", VERDICT)]), FAILURE, tmp_path)
    report = build_report([result], skipped=3)
    assert "🐞 Product bug: `tests/test_shop.py::test_total`" in report
    assert "3 more failed tests were not checked" in report
