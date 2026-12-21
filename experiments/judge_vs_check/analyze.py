"""Turn judgments into the tables for the findings note. Every number traces to data/ and results/.

uv run python experiments/judge_vs_check/analyze.py
"""

import json
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).parent


def _majorities(judgments: list[dict]) -> dict[tuple, tuple[bool, bool]]:
    """(item, model, view) -> (majority verdict, all reps agreed)."""
    votes: dict[tuple, list[bool]] = defaultdict(list)
    for j in judgments:
        if "verdict" in j:
            votes[(j["item"], j["model"], j["view"])].append(j["verdict"])
    return {k: (sum(v) * 2 > len(v), len(set(v)) == 1) for k, v in votes.items()}


def score(items: list[dict], judgments: list[dict], by: str = "category") -> list[dict]:
    """False pass / false fail of the majority verdict against the truth, per group and condition."""
    by_item = {i["item"]: i for i in items}
    rows: dict[tuple, Counter] = defaultdict(Counter)
    for (item_id, model, view), (verdict, unanimous) in _majorities(judgments).items():
        item = by_item[item_id]
        if item["truth"] is None:
            continue
        r = rows[(item[by], model, view)]
        r["n"] += 1
        r["false_pass"] += verdict and not item["truth"]
        r["false_fail"] += item["truth"] and not verdict
        r["unanimous"] += unanimous
        r["check_wrong"] += item["check"] != item["truth"]
    return [{by: g, "model": m, "view": v, **c} for (g, m, v), c in sorted(rows.items())]


def triage(items: list[dict], judgments: list[dict], model: str, view: str) -> Counter:
    """Count (agreement or disagreement direction, who was right) over items with a known truth."""
    by_item = {i["item"]: i for i in items}
    out: Counter = Counter()
    for (item_id, m, v), (verdict, _) in _majorities(judgments).items():
        item = by_item[item_id]
        if (m, v) != (model, view) or item["truth"] is None:
            continue
        if verdict == item["check"]:
            out["agree", "both right" if verdict == item["truth"] else "both wrong"] += 1
        else:
            direction = "code fail, judge pass" if verdict else "code pass, judge fail"
            out[direction, "judge right" if verdict == item["truth"] else "code right"] += 1
    return out


def _table(rows: list[dict], by: str) -> str:
    conditions = sorted({(r["model"], r["view"]) for r in rows})
    groups = sorted({r[by] for r in rows}, key=lambda g: [r[by] for r in rows].index(g))
    cell = {(r[by], r["model"], r["view"]): r for r in rows}
    head = f"| {by} | " + " | ".join(f"{m} {v}" for m, v in conditions) + " |"
    lines = [head, "|" + "---|" * (len(conditions) + 1)]
    for g in groups:
        cells = []
        for m, v in conditions:
            r = cell.get((g, m, v))
            cells.append(f"{r['false_pass']} FP / {r['false_fail']} FN of {r['n']}" if r else "")
        lines.append(f"| {g} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main() -> None:
    items = [json.loads(x) for x in (HERE / "data/items.jsonl").read_text().splitlines()]
    judgments = [json.loads(x) for x in (HERE / "results/judgments.jsonl").read_text().splitlines()]
    errors = sum("error" in j for j in judgments)
    by_category = score(items, judgments, "category")
    by_claim = score(items, judgments, "claim")

    out = ["# Judge vs check: results", ""]
    out += [
        f"{len(items)} items, {len(judgments)} judge calls, {errors} judge errors (retried, not scored).",
        "",
    ]
    out += [
        "FP = false pass (judge said true, claim false). FN = false fail (judge said false, claim true).",
        "",
    ]
    out += [
        "## By mistake category (mutated set, majority of 3)",
        "",
        _table(by_category, "category"),
        "",
    ]
    out += ["## By claim (mutated set)", "", _table(by_claim, "claim"), ""]

    out += ["## Consistency: items where all 3 repeats agreed", ""]
    totals: dict[tuple, Counter] = defaultdict(Counter)
    for r in by_category:
        totals[(r["model"], r["view"])].update({"n": r["n"], "unanimous": r["unanimous"]})
    out += [f"- {m} {v}: {c['unanimous']}/{c['n']}" for (m, v), c in sorted(totals.items())]

    out += ["", "## Triage: who was right when code and judge disagreed (mutated set)", ""]
    for model, view in sorted(totals):
        counts = triage(items, judgments, model, view)
        out += [
            f"- {model} {view}: "
            + "; ".join(f"{d}, {w}: {n}" for (d, w), n in sorted(counts.items()))
        ]

    wrong = {r["category"]: r["check_wrong"] for r in by_category}
    out += ["", "## Code checks against the truth", ""]
    out += [f"- {cat}: check wrong on {n} item(s)" for cat, n in wrong.items() if n]

    natural = {i["item"]: i for i in items if i["set"] == "natural"}
    flagged = defaultdict(list)
    for (item_id, model, view), (verdict, _) in _majorities(judgments).items():
        if item_id in natural and verdict != natural[item_id]["check"]:
            flagged[item_id].append(f"{model} {view}")
    out += [
        "",
        f"## Natural set: {len(flagged)} of {len(natural)} items where a judge disagreed with the check",
        "",
    ]
    out += [
        f"- {i} (check={natural[i]['check']}): {', '.join(c)}" for i, c in sorted(flagged.items())
    ]

    (HERE / "results/summary.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
