# Module 2: Zero-Downtime `gpt-4o` & `gpt-4.1` Cutover Matrix

## Drop-In Replacement Matrix (Late 2026 / Jan 2027)

Do NOT blindly replace every `gpt-4o` call with a heavyweight reasoning model — that is how teams accidentally 3x their API invoice while fixing a deprecation. Match by workload tier:

| Retiring Model (EOL Jan 14) | Workload Type | Best Drop-In Replacement | Expected Cost Delta |
| :--- | :--- | :--- | :--- |
| `gpt-4o-mini` | Classification, routing, JSON extraction | `gpt-6-luna` or `deepseek-v4-1-flash` | Flat to -40% |
| `gpt-4o-mini` | High-volume async cron / summarization | `gemini-3-5-flash-lite` or 50% Batch API | -35% to -60% |
| `gpt-4o` / `gpt-4.1` | Production app chat, tool calling | `gpt-6-2-sol` or `claude-sonnet-5-5` | -15% to -30% |
| `gpt-4.1-mini` | Support bots with cached system prompts | `claude-haiku-5-5` (90% cache read) or `gpt-6-luna` | -20% to -50% |
| `tts-1` / `tts-1-hd` | Voice notifications / audio generation | `gpt-audio-mini` / streaming audio API | Verify voice ID mapping |

## The 3 Hidden Gotchas When Leaving `gpt-4o` / `gpt-4.1`

1. **Stricter JSON Schema & `additionalProperties: false`**: Newer structured-output endpoints reject loose schemas that `gpt-4o` silently forgave. Always validate with `tools/shadow_migrator.py` on 20–50 real production prompts before flipping.
2. **Verbose Output Drift**: Newer flagship models often emit 1.5x–2.5x more output tokens unless you explicitly cap `max_tokens` and enforce `"Return compact JSON only, no markdown fences."`
3. **Hardcoded Provider Coupling**: Replace literal model strings with a single config dictionary (`MODEL_ROUTES = {"fast": ..., "standard": ..., "reasoning": ...}`) so you never have to touch 14 files during the next deprecation cycle.

## Running Your Shadow Parity Gate

Before changing production traffic:
1. Capture 20 real inputs + `gpt-4o` outputs into a JSONL file.
2. Replay those 20 inputs against your candidate replacement (`gpt-6-luna` or `gpt-6-2-sol`).
3. Run:
   ```bash
   python tools/shadow_migrator.py practice-lab/golden_evals.jsonl --max-latency-ratio 1.35
   ```
4. Flip traffic only when the harness prints `SHADOW PARITY VERDICT : GO FOR CUTOVER`.
