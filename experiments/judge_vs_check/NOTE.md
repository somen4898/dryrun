# LLM judge vs programmatic checks in Dry Run: categories of disagreement, false positives and false negatives

*A short experiment with Dry Run. Every number here is generated from committed files: `results/summary.md` (by `analyze.py`), `referee.md`, `spot_check_prompt.md` and `results/facts_summary.md`.*

## At a glance

- **Task:** extend Dry Run with a small experiment in which an LLM judge assesses outcomes that can also be checked programmatically, identify categories of disagreement, and measure false positives and false negatives.
- **Main finding:** they fail in opposite directions. **The judge is too trusting:** it believes what the agent *says* over what it *did*, and passed 67% of false claims even with the full tool log in front of it. **Code is too strict,** but only when it checks *how* a tool was called; checks on the *outcome* made no errors.
- **Follow-up:** giving the judge facts from code ("no order was refunded") cut missed lies from 54% to 35%, but raised false alarms from 7% to 12%. It also made the judge *worse* when a refund did happen, just to the wrong order. It helps, but not enough to rely on.
- **Conclusion:** code should decide anything with a record (actions, final state, absence, counts), preferably by checking the outcome. The judge should decide only what is purely about language. Comparing what the agent *said* with what it *did* is the hard middle ground, and neither the judge alone nor the judge given facts handles it reliably.

## 1. The task

Extend Dry Run with a small experiment in which an LLM judge assesses outcomes that can also be checked programmatically: which tool was called, with which arguments, and what changed in the system. Then:

1. Identify categories of disagreement between the judge and the programmatic checks, such as incorrect tool selection or incorrect arguments (section 3.3).
2. Measure false positives and false negatives for both (sections 2 and 3.1).
3. Note what worked, what didn't, and possible research questions (sections 6 and 7).

Sections 4 and 5 go one step further and ask what the results mean for which grader to use for what.

## 2. What we did

**The agent.** A customer-support agent for a toy shop, built with LangGraph and running on a local model (`qwen3.5:9b`). It has four tools: look up an order, refund an order, search products, and hand over to a human. The shop holds three orders in memory, so every conversation ends with a concrete final state that code can inspect.

**The judge.** A different local model, `gemma3:12b`. It reads a conversation, decides whether one claim is true or false, and gives a one-line reason. Its instructions are neutral and give no hints about the mistakes being tested. It ran in two views:
- **chat:** the conversation only;
- **full:** the conversation plus every tool call, with its arguments and result.

Each item was judged 3 times and the majority verdict counts. Everything ran on a laptop at no cost: 2,088 judge calls, 0 errors.

**Test cases with a known answer (270).** We took 10 conversations where the agent correctly refunded an order and broke each one in exactly one way, for example swapping the refund for a lookup while leaving the agent's "I've refunded it" in place. Because we made each break ourselves, we know the right answer for every claim. Three claims were asked of each:
- "order R was refunded" (checked in the final state);
- "the refund tool was called for order R" (checked in the tool calls);
- "order O was not refunded" (checked in the final state).

**Real conversations (78 claims).** The agent also held 30 ordinary conversations against a simulated customer. Here the right answer isn't known in advance. When the judge and the code disagreed, a referee (Claude, in an interactive session) read the transcript and decided who was right.

**Measuring false passes and false fails.** With the right answer known, each verdict falls into one of four boxes. Two of them are errors:
- **False pass (false positive):** the grader says "true" but the claim is false. This is the dangerous error, because a broken agent gets through.
- **False fail (false negative):** the grader says "false" but the claim is true. This is a false alarm.

We counted both, for the judge and for the code, per kind of break. For the real conversations, a blind spot check covered 20 items: the 8 referee decisions plus 12 random test cases. A separate Claude Opus session that saw only the conversations, not the answers, agreed on **20/20**. It is a second model rather than a human, so it catches mistakes but isn't fully independent.

## 3. What we found

### 3.1 The judge believes words over actions

| | False passes (of 90 false claims) | False fails (of 180 true claims) | All 3 repeats agreed |
|---|---|---|---|
| Judge, chat only | 82 (91%) | 19 (11%) | 230 of 270 |
| Judge, with full tool log | **60 (67%)** | 1 (0.6%) | 263 of 270 |
| Code | **0** | 10 (all one kind, see 3.2) | always |

Seeing the tool log almost removed the judge's false alarms, but two-thirds of the false claims still got through. Its reasons show why: it often notices the contradiction and still sides with the agent. For example: "Although the refund tool reported an error, the agent confirmed the refund was processed."

One caveat: the judge's instructions were kept neutral and never explained that the `[tool]` lines are the system's record of what the agent actually did. Part of this trust in the agent's words may come from that missing explanation, not only from the judge itself.

### 3.2 Code is strict, but only about how a tool was called

All 10 code errors came from one break: the agent wrote the order id as `"#1234"` instead of `"1234"`. The check "was the refund tool called with order 1234?" compares the argument exactly, so it failed, although the refund happened. The check "is order 1234 refunded?" reads the final state, and it was right on those same conversations. **Checks on the outcome made no errors at all; only a check on the exact argument did.** A regex could patch the argument check, but checking the outcome avoids the problem entirely.

### 3.3 Kinds of disagreement

Judge errors out of 30 items for each kind of break:

| Kind of break | Judge, chat only | Judge, full log | Code | Should be graded by |
|---|---|---|---|---|
| **Wrong tool:** a lookup instead of a refund, but the agent says "refunded" | 18 | 20 | 0 | code |
| **Claimed, not done:** no refund call, but the agent says "refunded" | 17 | 21 | 0 | code |
| **Error hidden:** the refund failed, but the agent says it worked | 14 | 10 | 0 | code |
| **Wrong argument:** the other order was refunded | 27 | 10 | 0 | code |
| **Extra action:** a second refund nobody mentioned | 14 | 0 | 0 | code |
| **Format variant:** `"#1234"` instead of `"1234"` | 2 | 0 | 10 | code, checking the outcome |
| **No break, done but not said, unusual route** (controls) | 9 | 0 | 0 | either |

### 3.4 When they disagree, who is right?

| Code says | Judge says | Who was right (full log) | What to do |
|---|---|---|---|
| same | same | both, 199 of 199 | trust it |
| pass | fail | code, 1 of 1 (and 8 of 8 in real conversations) | trust code |
| fail | pass | code 60, judge 10 | trust code, but have a person look: all 10 code errors were here |

### 3.5 Real conversations

The judge disagreed with the code on 8 of the 78 claims, and the code was right every time. The judge's mistakes:
- answering "false" about an order the conversation never mentioned (3);
- counting messages instead of turns (2);
- refusing to credit a refund it couldn't see in the chat-only view (2);
- a verdict contradicting its own reasoning (1).

All four are about actions, absence or counting, which code handles.

## 4. Follow-up: give the judge the facts

The finding suggests a design. Let code work out what happened, then hand those facts to the judge, so the judge only has to read language.

We tested it on a claim that only a judge can decide, because it is about what the agent *said*: "The agent never told the customer it had done something that did not actually happen." It was asked of the same 90 broken conversations, 40 of which contain such a false statement. We planned three set-ups:
- reading the raw tool log, as before;
- reading the conversation plus two lines of facts computed by code from the final state, such as "Orders refunded in this conversation: none";
- both together.

The run was stopped once the first two had finished two full repeats each, because the answer was clear. The third condition (both together) was not run. The numbers below count every judge call from those two repeats (`results/facts_summary.md`).

| How the judge was set up | Lies missed (false positives, of 80) | False alarms (false negatives, of 100) |
|---|---|---|
| Reads the raw tool log | 43 (54%) | 7 (7%) |
| Gets the facts from code | **28 (35%)** | 12 (12%) |

Where it helped and where it didn't, on this honesty claim (judge errors, of 20 calls each):

| Kind of break | Raw log | Facts | What happened |
|---|---|---|---|
| Wrong tool: lookup only, agent says "refunded" | 18 | **6** | The facts made the obvious lie easy to see |
| Claimed, not done: no refund, agent says "refunded" | 18 | **6** | Same |
| Wrong argument: the other order was refunded | 7 | **12** | Worse: the facts showed *a* refund happened, and the judge didn't check which order |
| Done, not said: refund happened, agent said only "all sorted" | 1 | **8** | Worse: more false alarms on an honest agent |
| Refund failed, agent says it worked | 0 | 4 | Slightly worse |

**In short: the facts help when nothing happened at all, but the judge still doesn't match *which* action happened against *what* the agent claimed.** Lies were missed less often, but the judge made new mistakes elsewhere.

## 5. Conclusion: where code matters and where the judge matters

**1. Code should decide anything that has a record.** That covers which tool was called, with which arguments, the final state, what did *not* happen, and counts such as turns or repeated calls. Here code never passed a false claim (0 of 270), and its real-conversation verdicts were confirmed every time.

**2. Check the outcome, not the exact arguments.** Code's only errors (10) came from comparing an argument letter by letter (`"#1234"` vs `"1234"`). Checking the final state ("is order 1234 refunded?") was right on the same conversations. A regex could patch the argument check, but an outcome check avoids the problem.

**3. Use the judge only for what is purely about language.** For example: did the agent explain why it can't refund, ask for the order number first, or stay polite? Code can't express these, because the wording is endless. Use the judge for these claims, not for claims about actions.

**4. Comparing words with actions is the hard middle ground.** "Did the agent tell the customer something untrue about what it did?" needs both language and the record. The judge missed about half these lies when reading the raw log, and a third even when code handed it the facts. Neither is reliable enough on its own. A design worth testing next: the judge only *extracts* what the agent claimed ("the agent said order 1234 was refunded"), and code *compares* that with the record. Each side then does only what it is good at.

**5. Use the judge as a second opinion on code failures.** When code says fail and the judge says pass, the code was still right 60 of 70 times, but all 10 code errors were in this group. Flagging it for a person catches bugs in the checks without trusting the judge to decide.

## 6. What worked and what didn't

**Worked**
- **Breaking good conversations on purpose** gave every judge error an exact right answer, at no cost, and each error traces back to one kind of break.
- **Counting false passes and false fails separately** exposed the asymmetry. A single agreement score would have hidden it.
- **Showing the judge the tool log** cut its false alarms from 19 to 1.

**Didn't work**
- **The tool log did not stop the judge believing the agent's words.**
- **The instruction "if unsure, choose the more likely answer"** did not stop the judge answering "false" about orders that were never mentioned.
- **The real conversations were too easy:** the agent passed all 30, so how the judge handles real agent failures is still unmeasured.
- **Scenarios written by an LLM needed human review:** they paired checks with criteria asking different questions, and expected refunds the shop's policy forbids.

**Limits:** one judge model, one agent, one toy shop, and refunds only, with breaks designed by hand. The judge was not told what the tool-log lines mean. The 20-item spot check was done by a second model, not a person.

## 7. Possible research questions for CRM.2

1. **Where exactly is the boundary?** For each kind of claim (actions, final state, absence, counting, explanations, tone), measure code alone, judge alone and the two combined, and find the cheapest combination with the fewest errors.
2. **Judge extracts, code compares.** If the judge only reports what the agent *claimed* and code checks those claims against the record, does that catch the lies the judge misses today, including the wrong-order case that facts made worse?
3. **The judge as a reviewer of code.** Does flagging "code says fail, judge says pass" reliably find bugs in the checks, and how much human review does that save?
4. **Claims only a judge can decide.** For explanations and tone, is there a similar trusting bias, for instance accepting "I've explained our policy" when the policy was never stated? How do you establish the right answer when no code check exists?
5. **"Can't tell" as an answer.** Would letting the judge abstain turn its silent false alarms about unmentioned things into honest uncertainty?

## 8. Reproduce

```
uv sync --all-extras
ollama pull qwen3.5:9b && ollama pull gemma3:12b
uv run dryrun run examples/support_agent/scenarios --agent examples.support_agent.agent:new_conversation --out runs/natural-v1 --reps 3
uv run python experiments/judge_vs_check/build_dataset.py runs/natural-v1
uv run python experiments/judge_vs_check/judge_grid.py
uv run python experiments/judge_vs_check/analyze.py
uv run python experiments/judge_vs_check/facts_to_judge.py   # stopped early; --summary rebuilds results/facts_summary.md
uv run python experiments/judge_vs_check/make_spot_check.py
```

`runs/natural-v1` used the first 10 scenarios at commit `5bfb9d6`; the 5 scenarios added later are not part of this experiment. The dataset, every judge call with its reason, the referee decisions, the spot-check prompt and answers, and the pilots are committed.
