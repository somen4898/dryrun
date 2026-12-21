import json

from dryrun.compare import compare


def write_run(path, outcomes):
    """outcomes: {scenario: [ "pass" | "fail" | "error", ... ]}, one entry per rep."""
    path.mkdir()
    with (path / "results.jsonl").open("w") as f:
        for scenario, statuses in outcomes.items():
            for rep, status in enumerate(statuses):
                row = {"scenario": scenario, "rep": rep, "status": status}
                if status != "error":
                    ok = status == "pass"
                    row["claims"] = [
                        {
                            "id": "refunded",
                            "passed": ok,
                            "check": None,
                            "judge": {"passed": ok, "reason": "ok" if ok else "never refunded"},
                        }
                    ]
                f.write(json.dumps(row) + "\n")
    return path


def test_a_drop_of_two_passes_is_a_regression_and_names_the_failing_claim(tmp_path):
    base = write_run(tmp_path / "base", {"refund": ["pass", "pass", "pass"]})
    new = write_run(tmp_path / "new", {"refund": ["pass", "fail", "fail"]})

    report = compare(base, new)

    assert [r.scenario for r in report.regressions] == ["refund"]
    assert "refunded" in report.text and "never refunded" in report.text
    assert "3/3 -> 1/3" in report.text


def test_a_drop_of_one_is_reported_as_noise_not_regression(tmp_path):
    base = write_run(tmp_path / "base", {"refund": ["pass", "pass", "pass"]})
    new = write_run(tmp_path / "new", {"refund": ["pass", "pass", "fail"]})

    report = compare(base, new)

    assert report.regressions == []
    assert "noise" in report.text


def test_errors_make_a_scenario_incomplete_never_a_regression(tmp_path):
    base = write_run(tmp_path / "base", {"refund": ["pass", "pass", "pass"]})
    new = write_run(tmp_path / "new", {"refund": ["fail", "error", "error"]})

    report = compare(base, new)

    assert report.regressions == []
    assert "incomplete" in report.text


def test_improvements_and_new_scenarios_are_listed(tmp_path):
    base = write_run(tmp_path / "base", {"refund": ["fail", "fail", "pass"]})
    new = write_run(
        tmp_path / "new", {"refund": ["pass", "pass", "pass"], "escalate": ["pass"] * 3}
    )

    report = compare(base, new)

    assert report.regressions == []
    assert "improved" in report.text and "escalate" in report.text


def test_the_command_exits_1_on_regression_and_0_otherwise(tmp_path, capsys):
    from dryrun.cli import main

    base = write_run(tmp_path / "base", {"refund": ["pass", "pass", "pass"]})
    worse = write_run(tmp_path / "worse", {"refund": ["fail", "fail", "pass"]})
    same = write_run(tmp_path / "same", {"refund": ["pass", "pass", "pass"]})

    assert main(["compare", str(base), str(worse)]) == 1
    assert "REGRESSED" in capsys.readouterr().out
    assert main(["compare", str(base), str(same)]) == 0
