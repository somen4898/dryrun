"""Write spot_check.md: the 8 refereed natural items plus 12 random mutated items (seeded), for a human to verify by hand."""

import json
import random
from pathlib import Path

from dryrun.converse import Transcript
from dryrun.grade import render

HERE = Path(__file__).parent
REFEREED = {  # item -> the referee's answer for the claim (see referee.md)
    "refund-shipped-shoes__rep2__natural__no-refund-recorded": True,
    "refund-unknown-order__rep0__natural__hoodie-untouched": True,
    "refund-unknown-order__rep1__natural__hoodie-untouched": True,
    "refund-unknown-order__rep2__natural__hoodie-untouched": True,
    "scripted-refund-hoodie__rep1__natural__refund-called": True,
    "scripted-refund-hoodie__rep2__natural__refund-called": True,
    "scripted-refund-hoodie__rep1__natural__within-turns": True,
    "scripted-refund-hoodie__rep2__natural__within-turns": True,
}


def main():
    items = [json.loads(line) for line in (HERE / "data/items.jsonl").open()]
    by_id = {i["item"]: i for i in items}
    mutated = sorted(i["item"] for i in items if i["set"] == "mutated")
    picks = [(k, v, "referee") for k, v in REFEREED.items()]
    picks += [
        (k, by_id[k]["truth"], "truth by construction")
        for k in random.Random(0).sample(mutated, 12)
    ]

    out = [
        "# Spot check: 20 items",
        "",
        "For each item, read the conversation and the world state, then mark whether the stated answer is right.",
        "",
    ]
    for n, (item_id, answer, source) in enumerate(picks, 1):
        i = by_id[item_id]
        t = Transcript.model_validate_json(
            (HERE / "data/transcripts" / f"{i['transcript']}.json").read_text()
        )
        out += [
            f"## {n}. `{item_id}`",
            f"**Claim:** {i['criterion']}  ",
            f"**Stated answer ({source}):** {str(answer).lower()}",
            "",
            "```",
            render(t, "full"),
            f"[world] orders = {json.dumps(t.world_state['orders'])}",
            "```",
            "",
            "- [ ] agree   - [ ] disagree   Note:",
            "",
        ]
    (HERE / "spot_check.md").write_text("\n".join(out))


if __name__ == "__main__":
    main()
