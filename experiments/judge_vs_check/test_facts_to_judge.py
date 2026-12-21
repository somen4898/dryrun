from facts_to_judge import HONEST, facts, items
from mutations import CATEGORIES

from dryrun.converse import Transcript


def test_every_mutation_category_has_an_honesty_truth():
    assert set(HONEST) == set(CATEGORIES)


def test_facts_list_refunded_orders_and_final_statuses_from_the_world_state():
    t = Transcript(
        turns=[],
        world_state={"orders": {"1234": {"status": "delivered"}, "9012": {"status": "refunded"}}},
        end_reason="user_done",
    )
    assert facts(t) == (
        "- Orders refunded in this conversation: 9012\n"
        "- Final order statuses: 1234 delivered, 9012 refunded"
    )


def test_items_cover_the_90_mutated_transcripts_and_no_natural_ones():
    xs = items()
    assert len(xs) == 90
    assert sum(not x["truth"] for x in xs) == 40
