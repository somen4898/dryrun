"""Pilot: which local judge model agrees with the code checks more? Same 13 paired claims as
pilot_thinking (full view, thinking off, temperature 0). Run from repo root."""

import time
from pathlib import Path

from dryrun.converse import Transcript
from dryrun.grade import check, judge
from dryrun.llm import Ollama
from dryrun.scenario import load_scenarios

transcripts = Path(__file__).parent.parent / "pilot_thinking" / "transcripts"
scenarios = {s.id: s for s in load_scenarios(Path("examples/support_agent/scenarios"))}

for model in ("qwen3.5:9b", "gemma3:12b"):
    llm = Ollama(model, temperature=0)
    agree, n, seconds = 0, 0, []
    for path in sorted(transcripts.glob("*.json")):
        sid = path.name.split("__")[0]
        t = Transcript.model_validate_json(path.read_text())
        for c in scenarios[sid].claims:
            if not (c.check and c.criterion):
                continue
            start = time.monotonic()
            v = judge(c.criterion, t, llm, view="full")
            seconds.append(time.monotonic() - start)
            truth = check(c.check, t).passed
            n += 1
            agree += v.passed == truth
            if v.passed != truth:
                print(
                    f"  {model} disagrees: {sid}/{c.id} judge={v.passed} check={truth}: {v.reason}"
                )
    print(
        f"{model}: agrees with checks on {agree}/{n}, {sum(seconds) / n:.1f}s per call", flush=True
    )
