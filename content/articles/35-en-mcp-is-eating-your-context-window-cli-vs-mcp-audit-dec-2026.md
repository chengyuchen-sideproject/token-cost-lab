# I Installed 6 MCP Servers "Just in Case" — And Burned 24,800 Tokens Before Typing "Hi"

Last Tuesday I felt like a 10x engineer.

I connected GitHub MCP, Jira MCP, Postgres MCP, Playwright MCP, Filesystem MCP, and a Notion MCP to my coding agent. "Now it has full context on everything," I told myself.

Twenty minutes later I asked it to rename a single TypeScript helper function.

It stalled for 12 seconds, hallucinated a tool argument, and quietly burned **nearly 25,000 input tokens on Turn 1** before reading a single line of my repo.

Turns out, I didn't give my agent superpowers. I strapped a 40-pound JSON-schema backpack onto it and asked it to sprint.

---

## The Hidden "MCP Token Tax" Nobody Mentions in Demos

Every active MCP server dumps its entire tool catalog—tool names, verbose descriptions, nested JSON schemas—straight into the system prompt on every turn (unless your host enforces strict lazy-loading).

Here is what a "typical" 5-server setup actually costs before you even ask a question:
- **GitHub MCP** (~38 tools): ~6,200 tokens / turn
- **Jira MCP** (~32 tools): ~5,700 tokens / turn
- **Playwright MCP** (~28 tools): ~4,300 tokens / turn
- **Filesystem + Postgres MCP** (~22 tools): ~3,000 tokens / turn

That's **~19,000–25,000 tokens per turn**. Run a 30-turn debugging loop and you just paid for **~600,000+ tokens of boilerplate tool schemas**—and degraded the model's tool-selection accuracy along the way.

---

## The Boring Rule That Fixed It: CLI First, MCP Last

After auditing my own configs, I adopted a dead-simple rule:

1. **If a native CLI already exists (`gh`, `psql`, `aws`, `stripe`, `curl`), delete the MCP server.** A CLI costs **0 schema tokens** until the agent actually runs a command.
2. **Keep ≤ 3 active MCP servers per workspace.** Reserve MCP for genuinely stateful or complex tools (like a live browser/DevTools session or a tightly scoped internal data bridge).
3. **Never embed plaintext API tokens or `prod` DB URLs inside `mcp.json`.** Half the configs I've seen on GitHub pass `postgres://admin:pass@prod...` straight in `args`, which is visible in `ps aux` and one prompt injection away from a bad day.

---

## Audit Your Own Setup in 10 Seconds

If you want to see how much your current `claude_desktop_config.json` or `.cursor/mcp.json` is costing you—and estimate what that turns into across 19 different 2026 LLM APIs:

- **Free 19-model LLM API cost calculator (no login):** [TokenCostLab](https://tokens.sysadminplaybook.com/)
- **AI Agent Security & MCP Guardrail Kit ($14 one-time):** I packaged my 4-module hands-on mini course + 3 zero-dependency Python stdlib tools (`mcp_bloat_auditor.py`, `agent_secret_guard.py`, `prompt_injection_scanner.py`) + drop-in `.claude/settings.json` deny-lists and Docker sandbox script here: [Get the Kit on Gumroad](https://chengyu5.gumroad.com/l/ai-agent-security-mcp-kit)

Delete three unnecessary MCP servers today. Your context window—and your credit card—will thank you.
