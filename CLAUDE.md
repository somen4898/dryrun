# Dry Run v2

Read `GLOSSARY.md` before naming anything, and `docs/adr/` before changing models, storage or the experiment method.

- Tests: `uv run pytest -q`. Tests that need a live model: `uv run pytest -q -m ollama`.
- Lint: `uv run ruff check . && uv run ruff format --check .`
- Running anything must never cost money, and code must never call Claude (ADR 0001: Anthropic's terms forbid scripted subscription use). All scripted LLM calls go to local Ollama. Never add a paid API SDK.
- Test-first, at the agreed seams: `converse()`, the Users, `LangGraphConversation`, the LLM adapters, `check()`/`judge()`, `run()`, `compare()`.
- Every number in `experiments/` must be reproducible from committed raw files (ADR 0003).
- Hand mechanical work to Sonnet subagents (scenario YAML, fixtures, mutations once their interface exists), then review what they produce.
- The v1 code is in the old repo (`somen4898/Dry-run`), for reference only. Do not port it.
