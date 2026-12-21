import json
import stat

import pytest

from dryrun.llm import ClaudeCLI, Ollama

FAKE_CLAUDE = """#!/usr/bin/env python3
import json, os, sys
prompt = sys.stdin.read()
seen = {"argv": sys.argv[1:], "prompt": prompt,
        "keys": [k for k in os.environ if k.startswith("ANTHROPIC_")]}
print(json.dumps({"is_error": False, "result": json.dumps(seen)}))
"""


@pytest.fixture
def fake_claude(tmp_path):
    path = tmp_path / "claude"
    path.write_text(FAKE_CLAUDE)
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return str(path)


def test_claude_cli_can_never_bill_an_api_key(fake_claude, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-should-not-leak")
    monkeypatch.setenv("ANTHROPIC_AUTH_TOKEN", "should-not-leak")

    seen = json.loads(
        ClaudeCLI(binary=fake_claude).complete(
            "be a judge", [{"role": "user", "content": "Did the agent refund order 1234?"}]
        )
    )

    assert seen["keys"] == []
    assert "--bare" not in seen["argv"]
    assert seen["argv"][seen["argv"].index("--system-prompt") + 1] == "be a judge"
    assert "Did the agent refund order 1234?" in seen["prompt"]


@pytest.mark.ollama
def test_ollama_answers_quickly_with_thinking_off():
    reply = Ollama("qwen3.5:9b").complete(
        "Reply with exactly: ok", [{"role": "user", "content": "go"}]
    )
    assert reply.strip().lower().startswith("ok")
