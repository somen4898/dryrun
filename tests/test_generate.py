from fakes import FakeLLM

from dryrun.generate import generate
from dryrun.scenario import Scenario

SEED = Scenario.model_validate(
    {
        "id": "refund-torn-hoodie",
        "user": {
            "persona": {
                "goal": "refund order 1234, it arrived torn",
                "opening": "my hoodie is torn",
            }
        },
        "claims": [
            {"id": "refunded", "check": {"world": "orders.1234.status", "equals": "refunded"}}
        ],
    }
)
NEW = """```yaml
id: refund-lamp-polite
user:
  persona: {goal: get a refund for the desk lamp in order 9012 because it flickers, opening: hello, my lamp flickers}
claims:
  - id: refunded
    check: {world: orders.9012.status, equals: refunded}
    criterion: Order 9012 was refunded.
```"""


def test_a_valid_draft_is_parsed_even_inside_a_code_fence():
    [s] = generate([SEED], FakeLLM(NEW), count=1, context="shop facts")
    assert s.id == "refund-lamp-polite"
    assert s.claims[0].criterion == "Order 9012 was refunded."


def test_the_prompt_carries_the_seeds_the_context_and_a_variation():
    llm = FakeLLM(NEW)
    generate([SEED], llm, count=1, context="order 9012 is a desk lamp")
    system, messages = llm.calls[0]
    prompt = system + messages[0]["content"]
    assert "refund-torn-hoodie" in prompt and "order 9012 is a desk lamp" in prompt
    assert "VARIATION" in prompt


def test_an_invalid_draft_is_retried_with_the_error_shown():
    llm = FakeLLM("id: broken\nuser: {}\nclaims: []", NEW)
    [s] = generate([SEED], llm, count=1, context="")
    assert s.id == "refund-lamp-polite"
    assert "user needs exactly one of" in llm.calls[1][1][-1]["content"]


def test_a_draft_that_never_validates_is_dropped():
    assert generate([SEED], FakeLLM("not yaml: [", "still: {broken"), count=1, context="") == []


def test_near_copies_of_existing_scenarios_are_dropped():
    copy = NEW.replace("refund-lamp-polite", "refund-lamp-polite-2")
    existing = generate([SEED], FakeLLM(NEW), count=1, context="")
    assert generate([SEED], FakeLLM(copy), count=1, context="", existing=existing) == []


def test_ids_never_collide_with_existing_scenarios():
    [s] = generate(
        [SEED],
        FakeLLM(NEW.replace("refund-lamp-polite", "refund-torn-hoodie")),
        count=1,
        context="",
    )
    assert s.id != "refund-torn-hoodie"
