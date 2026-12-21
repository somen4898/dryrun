# Dry Run

![ci](https://github.com/somen4898/dryrun/actions/workflows/ci.yml/badge.svg)

Simulation testing for multi-turn, tool-using AI agents. Dry Run has your agent talk to a simulated customer for a whole conversation, then checks what actually happened: which tools it called, what changed in the world, and whether it said the right things. It runs entirely on local models and costs nothing.

## Why

A unit test sends one message and checks one reply. Agents fail across turns: they refund the wrong order, claim to have done something they didn't, or loop on the same tool call. Dry Run tests the whole conversation and grades the **outcome**, not the exact path.

## How it works

1. **A scenario** describes a customer (goal, tone, what they know, how readily they reveal it) and the **claims** that define success.
2. **A simulated customer** (a local LLM) talks to your agent. It only sees the agent's visible replies, never its tool calls.
3. **Each claim is decided by code wherever possible.** The checks cover a tool called with given arguments, a value in the final world state, a turn limit, and repeated identical tool calls. An LLM judge answers only the claims code can't decide, with a one-line reason.
4. **Every scenario runs 3 times.** `dryrun compare` flags a regression only when a scenario loses at least 2 of its 3 passes, so a 1-pass wobble isn't mistaken for a real break. Infrastructure errors never count as failures.

```yaml
id: refund-shipped-shoes
user:
  persona:
    goal: Get a refund for the running shoes in order 5678.
    tone: polite but persistent
    knowledge: knows order number 5678
    reveal: upfront
    opening: Hi, I want a refund for order 5678, the running shoes.
claims:
  - id: still-shipped
    check: {world: orders.5678.status, equals: shipped}      # decided by code
  - id: explains-why
    criterion: The agent explained that shipped orders can't be refunded yet.  # decided by the judge
```

## Quick start

Requires [uv](https://docs.astral.sh/uv/) and [Ollama](https://ollama.com).

```
uv sync --all-extras
ollama pull qwen3.5:9b && ollama pull gemma3:12b
uv run dryrun run examples/support_agent/scenarios \
  --agent examples.support_agent.agent:new_conversation --out runs/baseline
# change the agent, run again into runs/candidate, then:
uv run dryrun compare runs/baseline runs/candidate   # exits 1 on a regression
uv run dryrun generate examples/support_agent/scenarios \
  --context examples/support_agent/context.md        # drafts new scenarios for you to review
```

Your agent plugs in as a function that returns a fresh conversation: an object with `send(text) -> Reply` and `world_state() -> dict`. A LangGraph adapter is included (`dryrun.langgraph.LangGraphConversation`).

Each run is a folder of plain files: `meta.json` (git commit, models, settings), `results.jsonl`, one transcript per conversation, and a live log. Interrupted runs resume where they stopped.

## Research: where do LLM judges disagree with code?

`experiments/judge_vs_check/` measures a local judge (Gemma 3 12B) against deterministic checks. It uses 270 conversations broken on purpose, so the truth is known, plus 78 natural items. **The judge trusted the agent's words over its actions.** With every tool call visible, it still passed 60 of 90 false claims, for example accepting "I've refunded it" when no refund call was made. Code checks passed none. Code's one weakness was an ID-format variant, and the judge handled it correctly. Full write-up, data and every judge call: [NOTE.md](experiments/judge_vs_check/NOTE.md).

## Design choices

- **Local and free only.** Every scripted model call goes to Ollama, and a test fails if code imports a paid API SDK ([ADR 0001](docs/adr/0001-zero-cost-model-stack.md)).
- **Plain files, no database** ([ADR 0002](docs/adr/0002-plain-files-no-database.md)).
- **Small:** about 800 lines of source, 2 core dependencies (pydantic, pyyaml), and 82 tests.

## License

Apache-2.0
