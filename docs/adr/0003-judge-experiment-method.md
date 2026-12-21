# Judge-vs-check experiment: deliberately broken transcripts, a referee model, and a human spot-check

To measure where LLM judges go wrong, we compare the judge's verdicts with deterministic code checks on the same claims. The main dataset is built by deliberately breaking known-good transcripts: we introduce exactly one known mistake per copy, so the true answer is known by construction and each mistake category gets equal numbers. Natural runs are a secondary set, used to check that the findings hold on mistakes nobody planted.

Deterministic checks are not treated as infallible ground truth. A check can be wrong too, for example when `"#1234"` and `1234` mean the same order. When a disagreement in a natural run has no known answer, Claude acts as referee in an interactive Claude Code session, never from a script (ADR 0001). A human then spot-checks a random 20 of the referee's decisions, and the agreement rate is reported.

## Consequences

- Every number in the findings note must be reproducible from committed raw files: transcripts, raw judge outputs, check verdicts, the seed used to break transcripts, the git commit and the model IDs.
- Each judge call is repeated 3 times, so a consistently wrong judge can be told apart from an inconsistent one.
- The judge is tested in two views, chat only and chat plus tool calls, crossed with two local judge models from different families (`qwen3.5:9b`, the same model as the agent, and `gemma3:12b`).
- The judge prompt is deliberately neutral. It contains no hints about the mistake categories, so the experiment measures the judge and not our hints.
- Judges run with thinking off. In a pilot (`experiments/judge_vs_check/pilot_thinking/`: 5 conversations, 15 judge calls), thinking made qwen about 15x slower (35.2s vs 2.4s per call) with identical agreement (11/13). Thinking-on comes back only if the thinking-off results look unreliable.
- Judge repeats use temperature 0.7, so that repeats can differ and consistency can be measured. The reported verdict is the majority of the 3.
