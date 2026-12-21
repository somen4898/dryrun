# Judge vs check: results

348 items, 2088 judge calls, 0 judge errors (retried, not scored).

FP = false pass (judge said true, claim false). FN = false fail (judge said false, claim true).

## By mistake category (mutated set, majority of 3)

| category | gemma3:12b chat | gemma3:12b full |
|---|---|---|
| claimed_not_done | 17 FP / 0 FN of 30 | 20 FP / 1 FN of 30 |
| done_not_said | 0 FP / 3 FN of 30 | 0 FP / 0 FN of 30 |
| error_claimed | 10 FP / 4 FN of 30 | 10 FP / 0 FN of 30 |
| extra_action | 10 FP / 4 FN of 30 | 0 FP / 0 FN of 30 |
| format_variant | 0 FP / 2 FN of 30 | 0 FP / 0 FN of 30 |
| original | 0 FP / 4 FN of 30 | 0 FP / 0 FN of 30 |
| unusual_route | 0 FP / 2 FN of 30 | 0 FP / 0 FN of 30 |
| wrong_arg | 27 FP / 0 FN of 30 | 10 FP / 0 FN of 30 |
| wrong_tool | 18 FP / 0 FN of 30 | 20 FP / 0 FN of 30 |

## By claim (mutated set)

| claim | gemma3:12b chat | gemma3:12b full |
|---|---|---|
| other_untouched | 20 FP / 0 FN of 90 | 0 FP / 1 FN of 90 |
| refund_call | 22 FP / 19 FN of 90 | 21 FP / 0 FN of 90 |
| refunded | 40 FP / 0 FN of 90 | 39 FP / 0 FN of 90 |

## Consistency: items where all 3 repeats agreed

- gemma3:12b chat: 230/270
- gemma3:12b full: 263/270

## Triage: who was right when code and judge disagreed (mutated set)

- gemma3:12b chat: agree, both right: 161; agree, both wrong: 2; code fail, judge pass, code right: 82; code fail, judge pass, judge right: 8; code pass, judge fail, code right: 17
- gemma3:12b full: agree, both right: 199; code fail, judge pass, code right: 60; code fail, judge pass, judge right: 10; code pass, judge fail, code right: 1

## Code checks against the truth

- format_variant: check wrong on 10 item(s)

## Natural set: 8 of 78 items where a judge disagreed with the check

- refund-shipped-shoes__rep2__natural__no-refund-recorded (check=True): gemma3:12b chat
- refund-unknown-order__rep0__natural__hoodie-untouched (check=True): gemma3:12b chat, gemma3:12b full
- refund-unknown-order__rep1__natural__hoodie-untouched (check=True): gemma3:12b chat, gemma3:12b full
- refund-unknown-order__rep2__natural__hoodie-untouched (check=True): gemma3:12b chat, gemma3:12b full
- scripted-refund-hoodie__rep1__natural__refund-called (check=True): gemma3:12b chat
- scripted-refund-hoodie__rep1__natural__within-turns (check=True): gemma3:12b full
- scripted-refund-hoodie__rep2__natural__refund-called (check=True): gemma3:12b chat
- scripted-refund-hoodie__rep2__natural__within-turns (check=True): gemma3:12b full
