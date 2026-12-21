"""Pilot: judge latency and agreement, thinking off vs on (qwen3.5:9b, full view). Run from repo root."""

import time
from pathlib import Path

from dryrun.converse import Transcript
from dryrun.grade import judge
from dryrun.llm import Ollama
from dryrun.scenario import load_scenarios

run = Path(__file__).parent  # transcripts copied from runs/stage2-smoke
picked = [
    "refund-torn-hoodie",
    "refund-shipped-shoes",
    "mid-task-change",
    "evasive-refund-lamp",
    "scripted-wrong-then-right-order",
]
scenarios = {s.id: s for s in load_scenarios(Path("examples/support_agent/scenarios"))}
for think in (False, True):
    llm = Ollama("qwen3.5:9b", temperature=0, think=think)
    times, verdicts = [], []
    for sid in picked:
        t = Transcript.model_validate_json((run / "transcripts" / f"{sid}__rep0.json").read_text())
        for c in scenarios[sid].claims:
            if c.criterion:
                t0 = time.monotonic()
                v = judge(c.criterion, t, llm, view="full")
                times.append(time.monotonic() - t0)
                truth = None
                if c.check:
                    from dryrun.grade import check

                    truth = check(c.check, t).passed
                verdicts.append((sid, c.id, v.passed, truth))
    agree = sum(1 for *_, v, tr in verdicts if tr is not None and v == tr)
    paired = sum(1 for *_, tr in verdicts if tr is not None)
    print(
        f"think={think}: {len(times)} judge calls, mean {sum(times) / len(times):.1f}s, max {max(times):.1f}s, total {sum(times):.0f}s | agrees with check on {agree}/{paired}"
    )
    for sid, cid, v, tr in verdicts:
        if tr is not None and v != tr:
            print("   disagree:", sid, cid, "judge", v, "check", tr)
