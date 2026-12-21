import pytest

from dryrun.llm import Ollama


@pytest.mark.ollama
def test_ollama_answers_quickly_with_thinking_off():
    reply = Ollama("qwen3.5:9b").complete(
        "Reply with exactly: ok", [{"role": "user", "content": "go"}]
    )
    assert reply.strip().lower().startswith("ok")
