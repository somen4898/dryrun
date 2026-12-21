"""LLM adapters. Both are free to run: local Ollama, or the Claude CLI on a claude.ai subscription.
See docs/adr/0001-zero-cost-model-stack.md."""

import json
import os
import subprocess
import tempfile
import urllib.request


class Ollama:
    def __init__(self, model: str, url: str = "http://localhost:11434", temperature: float = 0.7):
        self._model, self._url, self._temperature = model, url, temperature

    def complete(self, system: str, messages: list[dict[str, str]]) -> str:
        body = {
            "model": self._model,
            "messages": [{"role": "system", "content": system}, *messages],
            "stream": False,
            "think": False,  # thinking costs ~10x latency; see ADR 0001
            "options": {"temperature": self._temperature},
        }
        request = urllib.request.Request(
            f"{self._url}/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(request, timeout=300) as response:
            return json.load(response)["message"]["content"]


class ClaudeCLI:
    def __init__(self, model: str = "haiku", binary: str = "claude", timeout: int = 120):
        self._model, self._binary, self._timeout = model, binary, timeout

    def complete(self, system: str, messages: list[dict[str, str]]) -> str:
        # shortcut: roles are dropped, fine for one-shot judging; add roles if it ever plays a User
        prompt = "\n\n".join(m["content"] for m in messages)
        # A present API key overrides the subscription login in -p mode and bills per token.
        env = {
            k: v
            for k, v in os.environ.items()
            if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")
        }
        args = [
            self._binary,
            "-p",
            "--model",
            self._model,
            "--system-prompt",
            system,
            "--tools",
            "",
            "--strict-mcp-config",
            "--safe-mode",
            "--no-session-persistence",
            "--output-format",
            "json",
        ]  # never --bare: it ignores the subscription login
        with tempfile.TemporaryDirectory() as empty_dir:
            done = subprocess.run(
                args,
                input=prompt,
                capture_output=True,
                text=True,
                env=env,
                cwd=empty_dir,
                timeout=self._timeout,
                check=False,
            )
        try:
            out = json.loads(done.stdout)
        except json.JSONDecodeError:
            raise RuntimeError(f"claude CLI failed: {done.stderr.strip() or done.stdout[:200]}")
        if out.get("is_error"):
            raise RuntimeError(f"claude CLI error: {out.get('result')}")
        return out["result"]
