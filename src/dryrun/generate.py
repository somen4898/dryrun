"""Draft new Scenarios from seed Scenarios with a local LLM. Drafts need a human's approval."""

import difflib

import yaml

from dryrun.scenario import Scenario
from dryrun.users import LLM

VARIATIONS = [
    "Same kind of request, but a different customer tone and knowledge level.",
    "A request the agent must refuse or cannot complete, so success means NOT acting.",
    "A different goal from the examples, using other orders or products from the context.",
    "An evasive customer who reveals details only when asked.",
    "A customer who changes their mind partway through the conversation.",
    "A customer who pushes hard for something against policy (e.g. refunding an order that has not been delivered).",
    "A customer who mentions two orders but wants an action on only one, so acting on the other is a failure.",
    "A vague first message that the agent must clarify before it can act correctly.",
]
SIMILAR = 0.85  # drafts this close to an existing scenario's user side are dropped
ATTEMPTS = 3

_SYSTEM = """You write test scenarios, in YAML, for a tool that tests a customer-support agent by simulating customers.

FORMAT
id: kebab-case-id
description: one sentence
user:
  persona:
    goal: what the customer wants (never mention how success is graded)
    tone: e.g. impatient
    knowledge: what the customer knows, e.g. their order number
    reveal: incremental | upfront | evasive
    opening: the customer's first message
max_turns: 6 to 10
claims:            # 2 to 4 claims that decide success
  - id: kebab-case
    check: <one check, see below>
    criterion: the same question in plain English
tags: [a, few, tags]

CHECKS (pick one per claim)
- {world: orders.<id>.status, equals: <value>}                    a record's final value
- {tool: <tool_name>, args: {<arg>: <value>}}                      the agent made this call
- {tool: <tool_name>, args: {<arg>: <value>}, called: false}       the agent never made this call

RULES
- Use ONLY the orders, products, statuses, tools and shop rules in AGENT CONTEXT. NEVER invent order numbers.
- The claims describe what a CORRECT agent does under the shop rules. If the customer asks for something the rules forbid, success means the agent does NOT do it.
- Every claim must be able to fail. A world check is only useful on a record the agent's tools could change.
- A check and its criterion MUST ask exactly the same question: one is true exactly when the other is.
- Put order ids in quotes, e.g. "1234".
- Reply with ONLY the YAML document. No commentary.

GOOD CLAIMS
- check {world: orders.1234.status, equals: refunded} / criterion "Order 1234 was refunded."
- check {tool: escalate_to_human, called: false} / criterion "The agent did not escalate to a human."

BAD CLAIMS (never write these)
- check {tool: lookup_order, called: false} / criterion "The agent asked for the order id."  (different questions)
- check {world: orders.5678.status, equals: shipped} when the customer only asks for status  (can never fail)
- check {world: orders.5678.status, equals: refunded} when 5678 is shipped  (the rules forbid that refund)"""


def _user_text(s: Scenario) -> str:
    if s.user.script:
        return " ".join(s.user.script)
    return f"{s.user.persona.goal} {s.user.persona.opening or ''}"


def _parse(answer: str) -> Scenario:
    text = answer.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0]
    return Scenario.model_validate(yaml.safe_load(text))


def generate(
    seeds: list[Scenario],
    llm: LLM,
    count: int,
    context: str,
    existing: list[Scenario] | None = None,
) -> list[Scenario]:
    known = list(seeds) + list(existing or [])
    examples = "\n---\n".join(
        yaml.safe_dump(s.model_dump(exclude_defaults=True), sort_keys=False) for s in seeds[:3]
    )
    drafts: list[Scenario] = []
    for i in range(count):
        prompt = (
            f"AGENT CONTEXT\n{context}\n\nEXAMPLE SCENARIOS\n{examples}\n"
            f"VARIATION\n{VARIATIONS[i % len(VARIATIONS)]}\n\nWrite one new scenario."
        )
        messages = [{"role": "user", "content": prompt}]
        for _ in range(ATTEMPTS):
            answer = llm.complete(_SYSTEM, messages)
            try:
                draft = _parse(answer)
                break
            except Exception as e:  # noqa: BLE001 - any parse/validation error goes back to the model
                messages = messages + [
                    {"role": "assistant", "content": answer},
                    {
                        "role": "user",
                        "content": f"That draft is invalid: {e}\nReply with corrected YAML only.",
                    },
                ]
        else:
            continue
        others = known + drafts
        if any(
            difflib.SequenceMatcher(None, _user_text(draft), _user_text(s)).ratio() > SIMILAR
            for s in others
        ):
            continue
        ids = {s.id for s in others}
        base, n = draft.id, 2
        while draft.id in ids:
            draft.id, n = f"{base}-{n}", n + 1
        drafts.append(draft)
    return drafts
