"""Compare a Run against a Baseline: which Scenarios regressed, and which Claims explain it."""

from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from dryrun.run import load_results

REGRESSION_DROP = 2  # passes lost (out of the same number of reps); a drop of 1 is within noise


@dataclass
class Regression:
    scenario: str
    before: str
    after: str


@dataclass
class Report:
    regressions: list[Regression] = field(default_factory=list)
    lines: list[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n".join(self.lines)


def _by_scenario(run: Path) -> dict[str, list[dict]]:
    rows: dict[str, list[dict]] = {}
    for (scenario, _), row in sorted(load_results(run).items()):
        rows.setdefault(scenario, []).append(row)
    return rows


def _failing_claims(rows: list[dict]) -> Counter:
    reasons: Counter = Counter()
    for row in rows:
        for c in row.get("claims", []):
            if not c["passed"]:
                v = c["check"] or c["judge"]
                reasons[(c["id"], v["reason"])] += 1
    return reasons


def compare(baseline: Path, run: Path) -> Report:
    report = Report()
    before, after = _by_scenario(baseline), _by_scenario(run)
    for scenario in sorted(before.keys() | after.keys()):
        if scenario not in before:
            report.lines.append(f"new        {scenario}")
            continue
        if scenario not in after:
            report.lines.append(f"missing    {scenario}")
            continue
        b, a = before[scenario], after[scenario]
        if any(r["status"] == "error" for r in a + b):
            report.lines.append(f"incomplete {scenario} (errors; re-run to resume)")
            continue
        b_pass, a_pass = (sum(r["status"] == "pass" for r in rows) for rows in (b, a))
        change = f"{b_pass}/{len(b)} -> {a_pass}/{len(a)}"
        # Compare as counts out of the baseline's reps, so different rep counts stay comparable.
        drop = b_pass - a_pass * len(b) / len(a)
        if drop >= REGRESSION_DROP:
            report.regressions.append(
                Regression(scenario, f"{b_pass}/{len(b)}", f"{a_pass}/{len(a)}")
            )
            report.lines.append(f"REGRESSED  {scenario}  {change}")
            newly = _failing_claims(a) - _failing_claims(b)
            for (claim, reason), n in newly.most_common():
                report.lines.append(f"    {claim} failed {n}x: {reason}")
        elif drop > 0:
            report.lines.append(f"noise?     {scenario}  {change}")
        elif drop < 0:
            report.lines.append(f"improved   {scenario}  {change}")
        else:
            report.lines.append(f"same       {scenario}  {change}")
    verdict = f"{len(report.regressions)} regression(s)" if report.regressions else "no regressions"
    report.lines.append(f"\n{verdict}")
    return report
