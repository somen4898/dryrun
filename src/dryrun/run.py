"""A Run: every Rep of every Scenario, saved as plain files (ADR 0002).

<out>/meta.json           what produced the run (git commit, models, settings)
<out>/results.jsonl       one row per Rep, appended as each finishes; the last row per Rep wins
<out>/transcripts/<scenario>__rep<k>.json
"""

import json
import subprocess
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from dryrun.converse import Conversation, converse
from dryrun.grade import View, check, judge
from dryrun.scenario import Scenario
from dryrun.users import LLM, ScriptedUser, SimulatedUser


def load_results(out: Path) -> dict[tuple[str, int], dict[str, Any]]:
    path = out / "results.jsonl"
    rows = [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []
    return {(r["scenario"], r["rep"]): r for r in rows}


def run(
    scenarios: list[Scenario],
    new_conversation: Callable[[], Conversation],
    user_llm: LLM | None,
    judge_llm: LLM,
    reps: int,
    out: Path,
    view: View = "full",
    meta: dict[str, Any] | None = None,
) -> Path:
    (out / "transcripts").mkdir(parents=True, exist_ok=True)
    # shortcut: meta is written once; resuming after a code change mixes commits, so re-run fresh
    if not (out / "meta.json").exists():
        (out / "meta.json").write_text(json.dumps(_meta(meta or {}, reps, view), indent=2))
    done = {k for k, r in load_results(out).items() if r["status"] != "error"}

    for s in scenarios:
        for rep in range(reps):
            if (s.id, rep) in done:
                continue
            row = _run_rep(s, rep, new_conversation, user_llm, judge_llm, view, out)
            with (out / "results.jsonl").open("a") as f:
                f.write(json.dumps(row) + "\n")
    return out


def _run_rep(s, rep, new_conversation, user_llm, judge_llm, view, out) -> dict[str, Any]:
    start = time.monotonic()
    row: dict[str, Any] = {"scenario": s.id, "rep": rep}
    try:
        user = (
            ScriptedUser(s.user.script)
            if s.user.script
            else SimulatedUser(s.user.persona, user_llm)
        )
        t = converse(new_conversation, user, s.max_turns)
        (out / "transcripts" / f"{s.id}__rep{rep}.json").write_text(t.model_dump_json(indent=2))
        claims = []
        for c in s.claims:
            by_check = check(c.check, t) if c.check else None
            by_judge = judge(c.criterion, t, judge_llm, view) if c.criterion else None
            decided = by_check or by_judge
            claims.append(
                {
                    "id": c.id,
                    "passed": decided.passed,
                    "check": by_check.model_dump() if by_check else None,
                    "judge": by_judge.model_dump() if by_judge else None,
                }
            )
        row |= {"status": "pass" if all(c["passed"] for c in claims) else "fail", "claims": claims}
    except Exception as e:  # noqa: BLE001 - any crash makes the Rep an Error, never a fail
        row |= {"status": "error", "error": f"{type(e).__name__}: {e}"}
    row["seconds"] = round(time.monotonic() - start, 1)
    return row


def _meta(extra: dict[str, Any], reps: int, view: str) -> dict[str, Any]:
    def git(*args: str) -> str:
        done = subprocess.run(["git", *args], capture_output=True, text=True, check=False)
        return done.stdout.strip() or "unknown"

    return {
        "git_commit": git("rev-parse", "HEAD"),
        "git_dirty": bool(git("status", "--porcelain").replace("unknown", "")),
        "started": datetime.now(UTC).isoformat(timespec="seconds"),
        "reps": reps,
        "judge_view": view,
        **extra,
    }
