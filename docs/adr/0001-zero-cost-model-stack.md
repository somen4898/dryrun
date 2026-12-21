# Zero-cost model stack: local Ollama for the agent and simulated user, Claude CLI on the subscription for judging

Running Dry Run must never cost money per use. So the agent and the simulated user run on a local Ollama model (`qwen3.5:9b`, thinking off), reached through Ollama's OpenAI-compatible endpoint. The judge shells out to `claude -p`, which draws on the developer's claude.ai subscription instead of per-token API billing. One config line switches the judge back to Ollama.

## Consequences

- The judge must strip `ANTHROPIC_API_KEY` and `ANTHROPIC_AUTH_TOKEN` from the subprocess environment, because in `-p` mode a present key overrides the subscription login. It must also never pass `--bare`, which ignores the claude.ai login.
- Claude Code usage credits must stay switched off. That setting is outside the code.
- Subscription-backed judging is for personal use only. If the tool is ever distributed, the default judge becomes Ollama.
- No paid API SDKs, no DSPy, no LiteLLM.
