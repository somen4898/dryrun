"""Judge every item under every condition (model x view x rep). Resumable; shows in scripts/watch.

uv run python experiments/judge_vs_check/judge_grid.py
"""

import json
import time
from pathlib import Path

from dryrun.converse import Transcript
from dryrun.grade import judge
from dryrun.llm import Ollama

HERE = Path(__file__).parent
DATA = HERE / "data"
OUT = HERE / "results" / "judgments.jsonl"
LIVE = Path("runs/judge-grid/live.log")
MODELS = ["qwen3.5:9b", "gemma3:12b"]  # different families; qwen is also the agent (ADR 0003)
VIEWS = ["chat", "full"]
REPS = 3
TEMPERATURE = 0.7  # repeats must be able to differ (ADR 0003)


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    LIVE.parent.mkdir(parents=True, exist_ok=True)
    items = [json.loads(line) for line in (DATA / "items.jsonl").read_text().splitlines()]
    done = set()
    if OUT.exists():
        for line in OUT.read_text().splitlines():
            r = json.loads(line)
            if "verdict" in r:
                done.add((r["item"], r["model"], r["view"], r["rep"]))
    transcripts: dict[str, Transcript] = {}
    total = len(items) * len(MODELS) * len(VIEWS) * REPS

    for model in MODELS:  # model outermost: swapping models in Ollama is slow
        llm = Ollama(model, temperature=TEMPERATURE)
        for view in VIEWS:
            for rep in range(REPS):
                for item in items:
                    key = (item["item"], model, view, rep)
                    if key in done:
                        continue
                    name = item["transcript"]
                    if name not in transcripts:
                        path = DATA / "transcripts" / f"{name}.json"
                        transcripts[name] = Transcript.model_validate_json(path.read_text())
                    row = dict(zip(("item", "model", "view", "rep"), key))
                    start = time.monotonic()
                    try:
                        v = judge(item["criterion"], transcripts[name], llm, view)
                        row |= {"verdict": v.passed, "reason": v.reason}
                    except Exception as e:  # noqa: BLE001 - recorded and retried on resume
                        row["error"] = f"{type(e).__name__}: {e}"
                    row["seconds"] = round(time.monotonic() - start, 2)
                    with OUT.open("a") as f:
                        f.write(json.dumps(row) + "\n")
                    done.add(key)
                    truth = item["truth"] if item["truth"] is not None else item["check"]
                    mark = (
                        "error"
                        if "error" in row
                        else ("ok  " if row["verdict"] == truth else "MISS")
                    )
                    with LIVE.open("a") as f:
                        f.write(
                            f"[{len(done)}/{total}] {mark} {model} {view} r{rep} "
                            f"{item['category']:<16} {item['claim']:<16} {name}\n"
                        )


if __name__ == "__main__":
    main()
