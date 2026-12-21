# Zero-cost, terms-compliant model stack: local Ollama models for every scripted LLM call

Running Dry Run must never cost money per use and must stay within Anthropic's terms. Every LLM call that code makes (the agent, the simulated user, the judges) goes to a local Ollama model, with thinking switched off (`think: false` / `reasoning=False`; about 10x faster). Claude is used only interactively, in a normal Claude Code session, for example to referee disagreements.

## Considered Options

- **`claude -p` on the claude.ai subscription as judge:** rejected. The Consumer Terms (Section 3, item 7) forbid access "through automated or non-human means, whether through a bot, script, or otherwise" except "via an Anthropic API Key or where we otherwise explicitly permit it", and subscription limits assume "ordinary, individual usage". A script making about 1,800 judge calls is not that.
- **Anthropic API key:** allowed, but it costs money per call. Claude-as-judge goes in the findings note as future work.

## Consequences

- The agent runs on `qwen3.5:9b`. The judges run on `qwen3.5:9b` and a second model family, `gemma3:12b`, which also tests whether a judge rates its own model family's output more kindly.
- No paid API SDKs, no DSPy, no LiteLLM.
