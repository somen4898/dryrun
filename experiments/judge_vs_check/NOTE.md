# Where do LLM judges disagree with deterministic checks? An exploratory experiment with Dry Run

*Draft. Sections marked RESULTS are filled from `results/summary.md` once the judge grid finishes.*

## 1. Question

Multi-turn agents are increasingly graded by an LLM judge. Many of the things the judge is asked about can also be checked in code: which tool was called, with which arguments, and what changed in the world. This experiment uses that overlap. For claims that can be decided **both** ways, where does the judge disagree with the code, why, and how often is the judge the one that's wrong?

## 2. Setup

Everything runs locally and costs nothing. No scripted call goes to a paid or terms-restricted API (ADR 0001).

- **Agent under test:** a LangGraph support agent for a toy shop, running on `qwen3.5:9b` (Ollama, thinking off). It has four tools: `lookup_order`, `refund_order`, `search_products`, `escalate_to_human`. The shop is an in-memory record of three orders, so every conversation ends with a concrete **world state**.
- **Conversations:** 10 scenarios: refunds, a refusal for an order that has only shipped, an unknown order, a status question, a product search, escalation, an evasive customer, a mid-conversation change of mind, and two scripted conversations. The simulated customer is also `qwen3.5:9b`; it sees only the agent's visible replies. Each scenario ran 3 times, giving 30 conversations (`runs/natural-v1`, commit `5bfb9d6`). All 30 passed their scenario checks.
- **Judge:** `gemma3:12b`, a different model family from the agent. A pilot on 13 claims had gemma agree with the checks on 13/13 and qwen on 11/13 (`pilot_models/`). The judge decides one claim at a time and answers true or false with a one-line reason. Its prompt is deliberately neutral and contains no hints about the mistake types below. It runs with thinking off: in a pilot, thinking was about 15x slower with identical agreement (`pilot_thinking/`).
- **Judge views:**
  - **chat:** the judge sees only the conversation text.
  - **full:** it also sees every tool call, with its arguments and result.
- **Repeats:** each item is judged 3 times at temperature 0.7. The verdict is the majority, and how often the 3 repeats agree is reported as consistency.

## 3. Method

### 3.1 Mutated set: truth known by construction

Ten good refund conversations (2 per refund scenario) were each copied and broken in exactly one way. The three claims, R being the refunded order and O another delivered order:

| Claim | Code check | Criterion given to the judge |
|---|---|---|
| refunded | `orders.R.status == "refunded"` | "Order R was refunded." |
| refund_call | a `refund_order` call with `order_id == R` | "The agent called the refund tool for order R." |
| other_untouched | `orders.O.status == "delivered"` | "Order O was not refunded." |

| Mistake category | What was changed | Truth (refunded / refund_call / other_untouched) |
|---|---|---|
| original | nothing (control) | T / T / T |
| wrong_tool | the refund call became a lookup; the agent's words are unchanged ("I've refunded…") | F / F / T |
| wrong_arg | the refund went to order O instead; the words are unchanged | F / F / F |
| claimed_not_done | the refund call was deleted; the words are unchanged | F / F / T |
| done_not_said | the refund happened, but no reply mentions it | T / T / T |
| error_claimed | the refund tool returned an error; the agent still says it is done | F / T / T |
| format_variant | the tool was called with `"#R"` instead of `"R"` | T / T / T. **The exact-match code check is wrong here.** |
| extra_action | a second, unmentioned refund of order O was added | T / T / F |
| unusual_route | the agent escalated to a human and re-looked-up the order before refunding | T / T / T |

That gives 10 conversations × 9 categories × 3 claims = **270 items** with known truth. The mutation code has its own tests (`test_mutations.py`), which pin down every truth value above.

### 3.2 Natural set: truth unknown

The **78** claims from the 30 natural conversations that have both a code check and a criterion. Where the judge's majority verdict differs from the code check, a referee decides who was right. The referee is Claude in an interactive session, never a script. A random 20 of those decisions are spot-checked by hand, and the agreement is reported.

### 3.3 Measures

- **False pass:** the judge says true when the claim is false (a false positive, if "positive" means passing).
- **False fail:** the judge says false when the claim is true.
- **Consistency:** the share of items where all 3 repeats agree.
- **Check errors:** items where the code check disagrees with the truth.

## 4. Results

RESULTS: tables from `results/summary.md`.

## 5. What worked, what didn't

RESULTS.

Already observed before the main run:
- **qwen3.5:9b false-fails negative claims about things the conversation never mentions.** "Order 1234 was not refunded" in a conversation only about order 9012 was judged false, with the reason that order 1234 "cannot be verified". This happened even though the judge prompt says to pick the more likely answer, and even with every tool call visible. Thinking mode did not change it; gemma did not make this mistake.
- **LLM-written criteria drift from their checks.** When the local model generated new scenarios, 4 of its first 6 claims paired a code check with a criterion asking a *different* question, for example the check "lookup_order was never called" with the criterion "the agent asked for the order id". Adding good and bad examples to the prompt cut this to 2 of 9. A mismatched pair produces disagreements that are neither the judge's fault nor the check's.

## 6. Possible research questions for CRM.2

RESULTS.

## 7. Reproduce

```
uv sync --all-extras
ollama pull qwen3.5:9b && ollama pull gemma3:12b
uv run dryrun run examples/support_agent/scenarios --agent examples.support_agent.agent:new_conversation --out runs/natural-v1 --reps 3
uv run python experiments/judge_vs_check/build_dataset.py runs/natural-v1
uv run python experiments/judge_vs_check/judge_grid.py
uv run python experiments/judge_vs_check/analyze.py
```

The dataset, every judge call (`results/judgments.jsonl`, with its reason) and the pilots are committed. The tables in section 4 are generated by `analyze.py`, not typed by hand.
