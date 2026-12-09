# CLAUDE.md — Token-Disciplined Agentic Engineering Rules
# Keep this file static to maximize Prompt Cache hit rates (75–90% discount).

## 1. Context & Search Discipline
- NEVER read lockfiles (`package-lock.json`, `yarn.lock`, `pnpm-lock.yaml`, `Cargo.lock`, `poetry.lock`), `dist/`, `build/`, `node_modules/`, or minified bundles.
- Before reading a large file (>300 lines), inspect line ranges or grep for the exact symbol first. Read only the relevant slice.
- Never dump entire directories or raw search results into your response; summarize findings in <= 5 bullets with `file:line` references.

## 2. Minimal Diff & Edit Discipline
- Make surgical, minimal edits. Do not reformat unrelated code or rewrite whole files when a 10-line patch suffices.
- Do not restate unchanged code in explanations.

## 3. Compressed Verification Loops
- When running test suites, prefer targeted test files over the full suite during iteration.
- Pipe verbose test commands through `python 03-scripts/test_output_compressor.py -- <test-cmd>` (or pass quiet flags like `pytest -q --tb=short`) so passing logs do not bloat context.
- If a fix fails twice, pause and state your root-cause hypothesis in 3 lines before trying a third edit.

## 4. Reasoning & Response Budget
- Keep status updates and final summaries concise (under 8 lines unless asked for a deep report).
- Skip unnecessary preamble and postamble.
