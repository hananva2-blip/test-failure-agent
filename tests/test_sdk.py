"""Runs the agent with the real SDK. Only the network is fake."""
import json

import anthropic
import httpx2

from agent import investigate
from failures import Failure

VERDICT = {
    "category": "test_bug",
    "confidence": "high",
    "explanation": "Wrong value.",
    "evidence": [],
    "suggested_fix": "Use 2",
}


def reply(message_id, content, stop_reason):
    return httpx2.Response(200, json={
        "id": message_id, "type": "message", "role": "assistant", "model": "claude-opus-5-6",
        "content": content, "stop_reason": stop_reason, "stop_sequence": None,
        "usage": {"input_tokens": 1000, "output_tokens": 100},
    })


def test_agent_uses_a_tool_and_then_answers(tmp_path):
    (tmp_path / "test_app.py").write_text("def test_sum(): assert 1 + 1 == 3")
    requests = []

    def fake_api(request):
        requests.append(json.loads(request.content))
        if len(requests) == 1:
            call = {"type": "tool_use", "id": "toolu_1", "name": "read_file", "input": {"path": "test_app.py"}}
            return reply("msg_1", [call], "tool_use")
        return reply("msg_2", [{"type": "text", "text": json.dumps(VERDICT)}], "end_turn")

    http_client = anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(fake_api))
    client = anthropic.Anthropic(api_key="fake", http_client=http_client)
    result = investigate(client, Failure("test_app.py::test_sum", "assert 2 == 3"), tmp_path)

    assert result.problem == ""
    assert result.verdict.category == "test_bug"
    assert result.steps == 2
    assert "assert 1 + 1 == 3" in json.dumps(requests[1]["messages"])  # the file content went back to the model
