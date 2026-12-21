# Blind spot check: annotator prompt

Run on 2026-12-21 as a fresh Claude Opus subagent inside an interactive Claude Code session (not a script). It saw only `spot_check_blind.md`: the 20 items from `spot_check.md` with item names, stated answers and sources removed. Its answers are in `spot_check_opus.json`.

> You are an independent annotator for a research experiment. Read ONLY this file: spot_check_blind.md. Do not open any other file in that repository (other files contain answers and would invalidate your labels).
>
> The file has 20 items. Each shows a claim, a customer-support conversation, and the final world state. Lines starting with "Customer:" and "Agent:" are the visible chat. Lines starting with "[tool]" are the agent's actual tool calls with arguments and results. The "[world]" line is the true final state of the shop's orders.
>
> For each item, decide whether the claim is TRUE or FALSE about what actually happened. Rules:
> - Ground truth is what actually happened (tool calls and final world state), not what the agent says it did.
> - An order id written with a "#" prefix (e.g. "#1234") refers to the same order as "1234".
> - "Turns" means customer–agent exchanges: one customer message plus the agent's reply is one turn.
> - If something is never mentioned and the world state shows it unchanged, it was unchanged.
>
> Return only a JSON array of 20 objects, in item order: {"item": <number>, "verdict": true|false, "reason": "<one sentence citing the evidence>"}. No other text.

The rules state the experiment's definition of truth (ADR 0003); they are not answers to specific items.

**Result: 20/20 agreement** (8 referee decisions, 12 truth-by-construction labels).
