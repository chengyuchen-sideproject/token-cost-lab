# Lesson 2: Converting Bloated MCP Servers into Progressive-Disclosure `SKILL.md` + CLI

## Why `SKILL.md` + CLI Beats 40 JSON Schemas
Instead of force-feeding 24–60 JSON schemas on turn 1, **progressive disclosure** loads only a 2-line metadata entry (~90 tokens) in the agent's system prompt. The full `SKILL.md` (~700–1,200 tokens) is only read on the 10–15% of turns when the task actually touches that domain.

Even better: your coding agent already knows how to run `gh`, `curl`, `psql`, and `kubectl` via bash. Wrapping your internal endpoints in a thin `./bin/skill_cli.sh` gives you:
1. **Zero JSON schema bloat** (typically 75%–92% token reduction).
2. **Trivial local debugging** (you can run the exact same shell command your agent ran).
3. **Zero vendor lock-in** (works identically in Claude Code, Cursor/Grok Build, Windsurf, OpenCode, and CI runners).

## Migration Checklist
1. Export your MCP server's `tools/list` JSON response.
2. Run `python3 tools/mcp_to_skill_converter.py --input <tools.json> --out-dir ./skills/my-tool`.
3. Inspect the generated `SKILL.md` and `savings_report.json`.
4. Replace the `# TODO` stubs in `bin/skill_cli.sh` with real `curl` / `gh` / `psql` commands (reading credentials from environment variables, never hardcoded).
5. Disable the redundant MCP server in `.mcp.json`.
