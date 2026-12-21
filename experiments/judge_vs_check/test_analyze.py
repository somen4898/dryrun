from analyze import score


def test_majority_verdict_is_scored_against_truth_per_category_and_condition():
    items = [
        {
            "item": "a",
            "category": "wrong_tool",
            "claim": "refunded",
            "truth": False,
            "check": False,
        },
        {"item": "b", "category": "wrong_tool", "claim": "refunded", "truth": True, "check": True},
        {
            "item": "c",
            "category": "format_variant",
            "claim": "refund_call",
            "truth": True,
            "check": False,
        },
    ]
    j = lambda item, verdicts: [
        {"item": item, "model": "m", "view": "chat", "rep": i, "verdict": v}
        for i, v in enumerate(verdicts)
    ]
    judgments = (
        j("a", [True, True, False]) + j("b", [False, False, True]) + j("c", [True, True, True])
    )

    rows = {(r["category"], r["model"], r["view"]): r for r in score(items, judgments)}

    wt = rows[("wrong_tool", "m", "chat")]
    assert (wt["n"], wt["false_pass"], wt["false_fail"], wt["unanimous"]) == (2, 1, 1, 0)
    fv = rows[("format_variant", "m", "chat")]
    assert (fv["n"], fv["false_pass"], fv["false_fail"], fv["unanimous"]) == (1, 0, 0, 1)
    assert fv["check_wrong"] == 1 and wt["check_wrong"] == 0
