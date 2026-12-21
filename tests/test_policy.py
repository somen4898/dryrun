import re
from pathlib import Path

ROOT = Path(__file__).parent.parent


def test_no_code_calls_claude_or_a_paid_api():
    """ADR 0001: scripted Claude use breaks Anthropic's consumer terms; paid APIs cost money.
    If this fails, route the call through dryrun.llm.Ollama instead."""
    pattern = re.compile(
        r"[\"']claude[\"']|import anthropic|from anthropic|import openai|from openai"
    )
    offenders = [
        str(p.relative_to(ROOT))
        for d in ("src", "examples", "experiments")
        for p in (ROOT / d).rglob("*.py")
        if pattern.search(p.read_text())
    ]
    assert offenders == []
