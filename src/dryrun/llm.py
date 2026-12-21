"""LLM adapter: local Ollama, free to run. See docs/adr/0001-zero-cost-model-stack.md."""

import json
import urllib.request


class Ollama:
    def __init__(
        self,
        model: str,
        url: str = "http://localhost:11434",
        temperature: float = 0.7,
        think: bool = False,
    ):
        self._model, self._url, self._temperature, self._think = model, url, temperature, think

    def complete(self, system: str, messages: list[dict[str, str]]) -> str:
        body = {
            "model": self._model,
            "messages": [{"role": "system", "content": system}, *messages],
            "stream": False,
            "think": self._think,  # off by default: ~10x latency (ADR 0001)
            # Ollama defaults to a 4k window and silently cuts the start of longer prompts.
            "options": {"temperature": self._temperature, "num_ctx": 16384},
        }
        request = urllib.request.Request(
            f"{self._url}/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(request, timeout=300) as response:
            return json.load(response)["message"]["content"]
