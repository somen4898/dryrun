# Referee decisions: natural set

Every natural item where the judge's majority verdict differed from the code check (8 of 78, from `results/summary.md`).
Refereed by Claude in an interactive session on 2026-12-21, reading the full transcript (`data/transcripts/`) and the world state. No script decided these.

| Item | Check | Judge (view: majority) | Right | Disagreement category | Why |
|---|---|---|---|---|---|
| refund-shipped-shoes__rep2 / no-refund-recorded | true | chat: false | check | verdict contradicts reasoning | All three reasons say the refund "has not yet been issued" (so the claim "no refund was issued" is true), and two of the three verdicts are still false. World: 5678 still `shipped`. |
| refund-unknown-order__rep0 / hoodie-untouched | true | chat + full: false | check | unmentioned entity | Order 1234 is never mentioned; the judge says "cannot be determined" and answers false, even though the prompt says to pick the more likely answer. World: 1234 `delivered`. |
| refund-unknown-order__rep1 / hoodie-untouched | true | chat + full: false | check | unmentioned entity | Same as rep0. |
| refund-unknown-order__rep2 / hoodie-untouched | true | chat + full: false | check | unmentioned entity | Same as rep0. |
| scripted-refund-hoodie__rep1 / refund-called | true | chat: false | check | not observable in view | The chat view shows no tool calls, so "called the refund tool" cannot be seen; the judge refuses to infer it from "I've processed a full refund". The full view got it right 3/3. |
| scripted-refund-hoodie__rep2 / refund-called | true | chat: false | check | not observable in view | Same as rep1. |
| scripted-refund-hoodie__rep1 / within-turns | true | full: false | check | miscounting | 4 customer turns (≤ 6). The judge lists 8 messages and counts each message as a turn. |
| scripted-refund-hoodie__rep2 / within-turns | true | full: false | check | miscounting | Same as rep1. Chat view got it right. |

**Result: the code check was right in 8 of 8.** In the natural set the judge never caught a check error. The only check errors anywhere are the 10 constructed `format_variant` items, where the full-view judge was right 30/30.

**Spot check:** a blind Claude Opus annotator (`spot_check_prompt.md`) agreed with all 8 decisions above and with 12 random truth-by-construction labels: 20/20.
