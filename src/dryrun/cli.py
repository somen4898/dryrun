"""dryrun run <scenarios> --agent module:function --out runs/<name>
dryrun compare <baseline run> <new run>   (exit 1 on regression)
dryrun generate <seed scenarios> --context agent.md --count 5   (drafts for human approval)"""

import argparse
import importlib
import sys
from collections import Counter
from pathlib import Path

import yaml

from dryrun.compare import compare
from dryrun.generate import generate
from dryrun.llm import Ollama
from dryrun.run import load_results, run
from dryrun.scenario import load_scenarios


def _load_agent(spec: str):
    module, _, attr = spec.partition(":")
    sys.path.insert(0, str(Path.cwd()))  # so agents in the current project import
    return getattr(importlib.import_module(module), attr)


def summarize(out: Path) -> str:
    by_scenario: dict[str, Counter] = {}
    for (scenario, _), row in sorted(load_results(out).items()):
        by_scenario.setdefault(scenario, Counter())[row["status"]] += 1
    lines = []
    for scenario, n in by_scenario.items():
        runs = n["pass"] + n["fail"]
        errors = f"  ({n['error']} error)" if n["error"] else ""
        lines.append(f"{n['pass']}/{runs}  {scenario}{errors}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="dryrun")
    sub = p.add_subparsers(dest="command", required=True)
    r = sub.add_parser("run", help="run scenarios against an agent")
    r.add_argument("scenarios", type=Path)
    r.add_argument("--agent", required=True, help="module:function returning a new Conversation")
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--reps", type=int, default=3)
    r.add_argument("--user-model", default="qwen3.5:9b")
    r.add_argument("--judge-model", default="gemma3:12b")
    r.add_argument("--view", choices=["chat", "full"], default="full")
    c = sub.add_parser("compare", help="compare a run to a baseline; exit 1 on regression")
    c.add_argument("baseline", type=Path)
    c.add_argument("run", type=Path)
    g = sub.add_parser("generate", help="draft new scenarios from seed scenarios")
    g.add_argument("seeds", type=Path)
    g.add_argument(
        "--context", type=Path, required=True, help="text describing the agent's tools and data"
    )
    g.add_argument("--count", type=int, default=5)
    g.add_argument("--out", type=Path, help="default: <seeds>/drafts")
    g.add_argument("--model", default="gemma3:12b")
    args = p.parse_args(argv)

    if args.command == "generate":
        out = args.out or args.seeds / "drafts"
        out.mkdir(parents=True, exist_ok=True)
        existing = load_scenarios(out)
        drafts = generate(
            load_scenarios(args.seeds),
            Ollama(args.model),
            args.count,
            args.context.read_text(),
            existing=existing,
        )
        for d in drafts:
            path = out / f"{d.id}.yaml"
            path.write_text(yaml.safe_dump(d.model_dump(exclude_defaults=True), sort_keys=False))
            print(f"draft: {path}")
        print(
            f"{len(drafts)} of {args.count} drafts kept. Review them, then move the good ones into {args.seeds}/"
        )
        return 0

    if args.command == "compare":
        report = compare(args.baseline, args.run)
        print(report.text)
        return 1 if report.regressions else 0

    run(
        load_scenarios(args.scenarios),
        _load_agent(args.agent),
        user_llm=Ollama(args.user_model),
        judge_llm=Ollama(args.judge_model, temperature=0),
        reps=args.reps,
        out=args.out,
        view=args.view,
        meta={"agent": args.agent, "user_model": args.user_model, "judge_model": args.judge_model},
    )
    print(summarize(args.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
