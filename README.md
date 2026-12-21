# Dry Run

**Test multi-turn, tool-using AI agents by letting them talk to a simulated user, then checking what actually happened.**

[![ci](https://github.com/somen4898/dryrun/actions/workflows/ci.yml/badge.svg)](https://github.com/somen4898/dryrun/actions/workflows/ci.yml)
![python](https://img.shields.io/badge/python-3.12%2B-blue)
![license](https://img.shields.io/badge/license-Apache--2.0-green)

[Quickstart](#quickstart) · [How it works](#how-it-works) · [Architecture](#architecture) · [Research](#research-llm-judge-vs-code-checks) · [Design decisions](#design-decisions)

A unit test sends one message and checks one reply. Agents fail across turns: they refund the wrong order, say they did something they didn't, or repeat the same tool call. Dry Run runs whole conversations and grades the **outcome**, not the exact path. It runs entirely on local models and costs nothing.

## Highlights

- **Whole conversations.** A simulated user with a goal, a tone and limited knowledge talks to your agent. It sees only the agent's replies, never its tool calls.
- **Code first, judge second.** Every claim that can be checked in code is: tool calls, final world state, turn limits, repeated calls. An LLM judge decides only the rest. [Our experiment](#research-llm-judge-vs-code-checks) shows why.
- **Noise-aware regression gate.** Each scenario runs 3 times. `dryrun compare` flags a regression only when a scenario loses at least 2 of 3 passes, names the claim that broke, and exits 1 to block a merge.
- **Errors are never failures.** A crashed model call is recorded as an error and retried on the next run, not counted against your agent.
- **Plain files, resumable.** Each run is a folder of JSON files with the git commit, models and settings recorded. Interrupt it and run again to continue.
- **Free and local.** Every model call goes to [Ollama](https://ollama.com). A test fails the build if code imports a paid API SDK.
- **Small.** About 800 lines of source, 2 core dependencies (pydantic, pyyaml), 88 tests.

## Quickstart

Requires [uv](https://docs.astral.sh/uv/) and [Ollama](https://ollama.com).

```console
$ git clone https://github.com/somen4898/dryrun && cd dryrun
$ uv sync --all-extras
$ ollama pull qwen3.5:9b && ollama pull gemma3:12b
```

Run the 15 example scenarios against the example support agent:

```console
$ uv run dryrun run examples/support_agent/scenarios \
    --agent examples.support_agent.agent:new_conversation --out runs/baseline
3/3  escalate-request
3/3  evasive-refund-lamp
3/3  mid-task-change
...
```

Change the agent, run again into `runs/candidate`, then compare:

```console
$ uv run dryrun compare runs/baseline runs/candidate     # example output
same       escalate-request  3/3 -> 3/3
REGRESSED  refund-shipped-shoes  3/3 -> 1/3
    still-shipped failed 2x: orders.5678.status = 'refunded'
noise?     product-search  3/3 -> 2/3
...

1 regression(s)
```

Watch a run live in another terminal with `scripts/watch`.

## How it works

```mermaid
flowchart LR
    S["Scenario (YAML)<br/>user persona + claims"] --> U["Simulated user<br/>local LLM"]
    U <-->|"chat text only"| A["Your agent"]
    A -->|"tool calls"| W[("World state")]
    A --> T["Transcript<br/>chat + tool calls + final state"]
    W --> T
    T --> C["Code checks<br/>tool · state · turns · repeats"]
    T --> J["LLM judge<br/>claims with no code check"]
    C --> R["results.jsonl<br/>3 reps per scenario"]
    J --> R
    R --> G{"dryrun compare<br/>vs baseline"}
    G -->|"lost 2+ of 3 passes"| F["exit 1: regression"]
    G -->|"otherwise"| P["exit 0"]
```

1. **A scenario** describes a user (goal, tone, what they know, how readily they reveal it) and the **claims** that define success.
2. **The conversation** runs until the user is satisfied or a turn limit is reached. Dry Run records every message, every tool call with its arguments and result, and the final world state.
3. **Each claim is decided.** If it has a code check, code decides it and the judge's verdict is only recorded alongside. If it has only a plain-English criterion, the judge decides it and gives a one-line reason.
4. **Runs are compared.** A drop of one pass out of three is shown as possible noise; a drop of two is a regression.

### Writing a scenario

```yaml
id: refund-shipped-shoes
user:
  persona:
    goal: Get a refund for the running shoes in order 5678.
    tone: polite but persistent
    knowledge: knows order number 5678
    reveal: upfront          # or: incremental, evasive
    opening: Hi, I want a refund for order 5678, the running shoes.
max_turns: 8
claims:
  - id: still-shipped
    check: {world: orders.5678.status, equals: shipped}   # decided by code
  - id: explains-why
    criterion: The agent explained that shipped orders can't be refunded yet.   # decided by the judge
```

Scripted users (`user: {script: [...]}`) are also supported for fixed conversations.

| Check | Example | Passes when |
|---|---|---|
| Tool call | `{tool: refund_order, args: {order_id: "1234"}}` | a call to the tool included these arguments (`called: false` inverts it) |
| World state | `{world: orders.1234.status, equals: refunded}` | the value at that path in the final world state equals this |
| Turn limit | `{turns_at_most: 6}` | the conversation took at most this many turns |
| Repeated calls | `{redundant_calls_at_most: 0}` | at most this many calls repeated an earlier call exactly |

> [!TIP]
> Prefer world-state checks to argument checks. Our experiment found that argument checks break on harmless formatting (`"#1234"` vs `"1234"`), while outcome checks made no errors.

### Plugging in your agent

Your agent plugs in as a function that returns a fresh conversation: any object with two methods.

```python
class Conversation(Protocol):
    def send(self, text: str) -> Reply: ...        # the agent's reply, with the tool calls it made
    def world_state(self) -> dict: ...             # the state your claims check against
```

A LangGraph adapter is included:

```python
from dryrun.langgraph import LangGraphConversation

def new_conversation() -> LangGraphConversation:
    world = fresh_copy_of_your_data()
    graph = build_your_graph(world)        # a compiled LangGraph graph
    return LangGraphConversation(graph, world)
```

See [`examples/support_agent/agent.py`](examples/support_agent/agent.py) for a complete agent.

### Commands

| Command | What it does |
|---|---|
| `dryrun run <scenarios> --agent mod:fn --out <dir>` | Run every scenario 3 times (`--reps`) and write a run folder. Resumes if the folder exists. |
| `dryrun compare <baseline> <run>` | Report per-scenario changes; exit 1 on a regression. |
| `dryrun generate <scenarios> --context <file>` | Draft new scenarios from your existing ones and a description of the agent's tools and data. Drafts go to `<scenarios>/drafts` for review. |

Models are set with `--user-model` (default `qwen3.5:9b`), `--judge-model` (default `gemma3:12b`) and `--model` for `generate`. `--view chat|full` controls whether the judge sees tool calls.

> [!NOTE]
> Always review generated drafts. In our tests the local model sometimes paired a check with a criterion asking a different question, and expected actions the agent's own rules forbid.

## Architecture

```mermaid
flowchart TB
    subgraph CLI
        cli["cli.py"]
    end
    subgraph Orchestration
        run["run.py<br/>scenarios × reps, run folder, resume"]
        compare["compare.py<br/>regression gate"]
        generate["generate.py<br/>draft scenarios"]
    end
    subgraph Core
        converse["converse.py<br/>conversation loop"]
        users["users.py<br/>scripted + simulated users"]
        grade["grade.py<br/>check() + judge()"]
        scenario["scenario.py<br/>YAML → typed models"]
    end
    subgraph Adapters["Adapters (swappable, behind the interfaces below)"]
        langgraph["langgraph.py<br/>Conversation for LangGraph"]
        llm["llm.py<br/>LLM for Ollama"]
    end
    agent(["Your agent"])

    cli --> run & compare & generate
    run --> converse & grade & users & scenario
    compare --> run
    generate --> scenario
    converse -.-> langgraph
    langgraph --> agent
    users & grade & generate -.-> llm
```

The core depends only on three small interfaces, so each can be swapped without touching the rest:

| Interface | Methods | Included implementations |
|---|---|---|
| `Conversation` | `send(text) -> Reply`, `world_state() -> dict` | `LangGraphConversation` |
| `User` | `next_message(chat) -> str \| None` | `ScriptedUser`, `SimulatedUser` |
| `LLM` | `complete(system, messages) -> str` | `Ollama` |

<details>
<summary>Run folder layout</summary>

```
runs/baseline/
  meta.json                         # git commit, dirty flag, models, reps, judge view, start time
  results.jsonl                     # one row per (scenario, rep): status, per-claim verdicts and reasons
  transcripts/<scenario>__rep<k>.json
  live.log                          # human-readable progress, followed by scripts/watch
```

</details>

## Research: LLM judge vs code checks

`experiments/judge_vs_check/` asks where an LLM judge and code checks disagree when both can decide the same claim. We broke 10 good conversations on purpose in 9 ways, so the right answer was known for all 270 claims, and added 78 claims from real conversations.

| Grader | Missed a false claim (false positive) | Rejected a true claim (false negative) |
|---|---|---|
| LLM judge, chat only | 91% | 11% |
| LLM judge, with full tool log | **67%** | 0.6% |
| Code checks | **0%** | 6% (all argument-format checks) |

**The judge believes what the agent says over what it did.** Even with every tool call visible, it accepted "I've refunded your order" when no refund happened. Giving it facts computed by code cut missed lies from 54% to 35% on a follow-up claim, but it still did not check *which* order was refunded. The conclusion: code decides anything with a record, the judge decides only what is purely about language. The full write-up, data and every judge call are in [NOTE.md](experiments/judge_vs_check/NOTE.md).

## Design decisions

| Decision | Why | Record |
|---|---|---|
| Local models only, no paid APIs | Free to run, and no scripted calls to services whose terms forbid them | [ADR 0001](docs/adr/0001-zero-cost-model-stack.md) |
| Plain files, no database | Runs are easy to inspect, diff, commit and resume | [ADR 0002](docs/adr/0002-plain-files-no-database.md) |
| Mutation-based judge experiment | Breaking good conversations gives exact ground truth for free | [ADR 0003](docs/adr/0003-judge-experiment-method.md) |

Terms used throughout the code and docs are defined in [GLOSSARY.md](GLOSSARY.md).

## Limits

- Tested with small local models (9B–12B). Larger hosted models may behave differently.
- One example domain so far: a toy shop with three orders.
- Three repetitions detect large regressions, not small ones.

## Development

```console
$ uv run pytest -q                                       # 88 tests, no model needed
$ uv run pytest -q -m ollama                             # tests that call a local model
$ uv run ruff check . && uv run ruff format --check .
```

CI runs lint and the test suite on every push.

## License

[Apache-2.0](LICENSE)
