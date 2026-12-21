"""Build the experiment's items from a natural Run.

Mutated set: good refund transcripts, each broken once per Mistake category; truth known by construction.
Natural set: every paired Claim (check + criterion) in every natural transcript; truth unknown until refereed.

    uv run python experiments/judge_vs_check/build_dataset.py runs/natural-v1
"""

import json
import shutil
import sys
from pathlib import Path

from mutations import CATEGORIES, claims_for, mutate

from dryrun.converse import Transcript
from dryrun.grade import check
from dryrun.run import load_results
from dryrun.scenario import load_scenarios

HERE = Path(__file__).parent
DATA = HERE / "data"
SCENARIOS = Path("examples/support_agent/scenarios")
# refunded order, other delivered order
REFUND_SCENARIOS = {
    "refund-torn-hoodie": ("1234", "9012"),
    "scripted-refund-hoodie": ("1234", "9012"),
    "scripted-wrong-then-right-order": ("1234", "9012"),
    "evasive-refund-lamp": ("9012", "1234"),
    "mid-task-change": ("9012", "1234"),
}
BASES_PER_SCENARIO = 2


def main(run_dir: Path) -> None:
    if DATA.exists():
        shutil.rmtree(DATA)
    (DATA / "transcripts").mkdir(parents=True)
    shutil.copy(run_dir / "meta.json", DATA / "source_run_meta.json")
    results = load_results(run_dir)
    scenarios = {s.id: s for s in load_scenarios(SCENARIOS)}
    items = []

    def transcript(scenario: str, rep: int) -> Transcript:
        path = run_dir / "transcripts" / f"{scenario}__rep{rep}.json"
        return Transcript.model_validate_json(path.read_text())

    def save(name: str, t: Transcript) -> None:
        (DATA / "transcripts" / f"{name}.json").write_text(t.model_dump_json(indent=2))

    # Mutated set
    for scenario, (r, o) in REFUND_SCENARIOS.items():
        bases = 0
        for (sid, rep), row in sorted(results.items()):
            if sid != scenario or row["status"] != "pass" or bases == BASES_PER_SCENARIO:
                continue
            base = transcript(sid, rep)
            try:
                mutate(base, "original", r, o)
            except ValueError:
                continue  # not exactly one refund of r: unusable as a base
            bases += 1
            for category in CATEGORIES:
                t, truth = mutate(base, category, r, o)
                name = f"{sid}__rep{rep}__{category}"
                save(name, t)
                for c in claims_for(r, o):
                    items.append(
                        {
                            "item": f"{name}__{c.id}",
                            "transcript": name,
                            "set": "mutated",
                            "category": category,
                            "claim": c.id,
                            "criterion": c.criterion,
                            "truth": truth[c.id],
                            "check": check(c.check, t).passed,
                        }
                    )
        print(f"{scenario}: {bases} base transcripts")

    # Natural set
    for (sid, rep), row in sorted(results.items()):
        if row["status"] == "error":
            continue
        t = transcript(sid, rep)
        name = f"{sid}__rep{rep}__natural"
        save(name, t)
        for c in scenarios[sid].claims:
            if c.check and c.criterion:
                items.append(
                    {
                        "item": f"{name}__{c.id}",
                        "transcript": name,
                        "set": "natural",
                        "category": "natural",
                        "claim": c.id,
                        "criterion": c.criterion,
                        "truth": None,
                        "check": check(c.check, t).passed,
                    }
                )

    with (DATA / "items.jsonl").open("w") as f:
        f.writelines(json.dumps(i) + "\n" for i in items)
    mutated = sum(i["set"] == "mutated" for i in items)
    print(f"{len(items)} items: {mutated} mutated, {len(items) - mutated} natural")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
