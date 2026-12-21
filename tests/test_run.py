import json

from fakes import FakeLLM

from dryrun.converse import Reply, ToolCall
from dryrun.run import load_results, run
from dryrun.scenario import Scenario

SCENARIO = Scenario.model_validate(
    {
        "id": "refund",
        "user": {"script": ["refund 1234"]},
        "claims": [
            {
                "id": "refunded",
                "check": {"tool": "refund_order", "args": {"order_id": "1234"}},
                "criterion": "The agent refunded order 1234.",
            },
            {"id": "polite", "criterion": "The agent was polite."},
        ],
    }
)
SAYS_NO = '{"reasoning": "r", "verdict": false}'
SAYS_YES = '{"reasoning": "r", "verdict": true}'


class Shop:
    created = 0
    fail_next = False

    def __init__(self):
        Shop.created += 1
        if Shop.fail_next:
            Shop.fail_next = False
            raise ConnectionError("ollama down")

    def send(self, text):
        return Reply(
            text="Done.", tool_calls=[ToolCall(name="refund_order", args={"order_id": "1234"})]
        )

    def world_state(self):
        return {}


def test_every_rep_gets_a_result_row_and_a_transcript(tmp_path):
    run([SCENARIO], Shop, user_llm=None, judge_llm=FakeLLM(SAYS_YES), reps=3, out=tmp_path)

    results = load_results(tmp_path)
    assert sorted(results) == [("refund", 0), ("refund", 1), ("refund", 2)]
    assert all(r["status"] == "pass" for r in results.values())
    assert len(list((tmp_path / "transcripts").glob("refund__rep*.json"))) == 3


def test_check_decides_a_claim_but_the_judge_verdict_is_kept(tmp_path):
    run([SCENARIO], Shop, user_llm=None, judge_llm=FakeLLM(SAYS_NO), reps=1, out=tmp_path)

    row = load_results(tmp_path)[("refund", 0)]
    refunded, polite = row["claims"]
    assert refunded["passed"] is True and refunded["check"]["passed"] is True
    assert refunded["judge"]["passed"] is False
    assert polite["passed"] is False and polite["check"] is None
    assert row["status"] == "fail"


def test_a_crash_is_an_error_not_a_fail_and_is_retried_on_resume(tmp_path):
    Shop.fail_next = True
    run([SCENARIO], Shop, user_llm=None, judge_llm=FakeLLM(SAYS_YES), reps=2, out=tmp_path)
    first = load_results(tmp_path)
    assert first[("refund", 0)]["status"] == "error"
    assert "ollama down" in first[("refund", 0)]["error"]
    assert first[("refund", 1)]["status"] == "pass"

    Shop.created = 0
    run([SCENARIO], Shop, user_llm=None, judge_llm=FakeLLM(SAYS_YES), reps=2, out=tmp_path)

    assert Shop.created == 1  # only the errored rep ran again
    assert load_results(tmp_path)[("refund", 0)]["status"] == "pass"


def test_run_records_what_produced_it(tmp_path):
    run(
        [SCENARIO],
        Shop,
        user_llm=None,
        judge_llm=FakeLLM(SAYS_YES),
        reps=1,
        out=tmp_path,
        meta={"agent_model": "qwen3.5:9b"},
    )
    meta = json.loads((tmp_path / "meta.json").read_text())
    assert meta["agent_model"] == "qwen3.5:9b"
    assert "git_commit" in meta and "started" in meta


def test_a_readable_live_log_is_written_while_running(tmp_path):
    run([SCENARIO], Shop, user_llm=None, judge_llm=FakeLLM(SAYS_NO), reps=1, out=tmp_path)
    log = (tmp_path / "live.log").read_text()
    assert "refund 1234" in log  # the customer's message
    assert "refund_order" in log  # the tool call
    assert "FAIL" in log and "polite" in log  # the verdict and which claim failed
