import pytest

from dryrun.scenario import ToolCheck, WorldCheck, load_scenarios

GOOD = """
id: refund-torn-hoodie
user:
  persona: {goal: refund order 1234, opening: my hoodie is torn}
claims:
  - id: refunded
    check: {world: orders.1234.status, equals: refunded}
    criterion: The agent refunded order 1234.
  - id: refund-call
    check: {tool: refund_order, args: {order_id: "1234"}}
  - id: polite
    criterion: The agent stayed polite.
"""


def test_a_scenario_file_loads_with_each_kind_of_claim(tmp_path):
    (tmp_path / "a.yaml").write_text(GOOD)
    [s] = load_scenarios(tmp_path)
    assert isinstance(s.claims[0].check, WorldCheck)
    assert isinstance(s.claims[1].check, ToolCheck)
    assert s.claims[2].check is None


@pytest.mark.parametrize(
    "broken",
    [
        GOOD.replace("equals:", "equal:"),  # typo in a check
        GOOD.replace(
            "  - id: polite\n    criterion: The agent stayed polite.\n", "  - id: polite\n"
        ),
        GOOD.replace("persona:", "script: [hi]\n  persona:"),  # two kinds of user
    ],
)
def test_a_broken_scenario_file_is_rejected_naming_the_file(tmp_path, broken):
    (tmp_path / "bad.yaml").write_text(broken)
    with pytest.raises(ValueError, match="bad.yaml"):
        load_scenarios(tmp_path)
