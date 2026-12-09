# High-Conversion Launch Copy Pack — Show HN & Reddit (Dec 2026)

> **Golden Rule:** Never post a bare Gumroad link on HN or Reddit—it gets downvoted or removed immediately.  
> Always lead with the **100% free, zero-dependency open-source GitHub repo** (`https://github.com/chengyuchen-sideproject/mcp-bloat-auditor`) + the real terminal screenshot (`dist/screenshot-mcp-auditor-demo.png`). The repo README and terminal footer naturally convert interested builders to the full $14 kit (`LAUNCH40` = 40% off = $8.40).

---

## 1. Hacker News (`Show HN`)

- **URL:** `https://github.com/chengyuchen-sideproject/mcp-bloat-auditor`
- **Title:** `Show HN: Zero-dep Python CLI to measure MCP context token bloat before you type "hi"`
- **First Comment (post right after submitting):**

```text
Hi HN,

Last week I noticed my coding agent felt sluggish and was chewing through my quota even on trivial 1-file edits. I had 6 MCP servers enabled "just in case" (GitHub, Jira, Postgres, Playwright, Filesystem, Notion).

When I actually measured the tool schemas being injected on Turn 1, they were eating ~19k–25k input tokens per turn—before I even typed a prompt. Over a 30-turn debugging loop, that's ~600k tokens of boilerplate JSON schemas, plus degraded tool selection.

I wrote a tiny zero-dependency Python 3.8+ script (`mcp_bloat_auditor.py`) to audit `claude_desktop_config.json` or `.cursor/mcp.json`. It:
- Estimates per-turn & 30-turn schema token tax
- Flags "Excessive Agency" risks (plaintext API keys in env/args, `prod` DB strings, filesystem mounts scoped to `/`)
- Suggests where a 0-token-overhead native CLI (`gh`, `psql`, `sqlite3`, `curl`) is a better fit than a thin MCP wrapper

You can try it with `python3 mcp_bloat_auditor.py --demo` or point `--config` at your real MCP JSON. Runs 100% locally, MIT licensed, no pip installs.

Curious how many active MCP servers folks here actually keep enabled day-to-day vs. replacing with CLIs?
```

---

## 2. Reddit — `r/ClaudeAI`

- **Post Type:** Image + Text (attach `D:\Antigravity\token-cost-lab\dist\screenshot-mcp-auditor-demo.png`)
- **Title:** `I audited my 5 MCP servers and found they were burning ~19,300 tokens per turn BEFORE I even typed "hi" — built a free zero-dep Python script to check yours`
- **Body:**

```text
Felt like my Claude Code / Claude Desktop sessions were hitting rate limits way faster than usual this month.

Turns out having 5–6 MCP servers enabled globally (GitHub, Jira, Playwright, Postgres, Filesystem) dumps ~120 tool JSON schemas into every single turn. Across a 30-turn debugging session that's nearly 600k wasted input tokens before you even count repo files.

I threw together a tiny zero-dependency Python script (MIT, no pip install) to audit any `claude_desktop_config.json` or `.cursor/mcp.json`:
- Estimates per-turn & 30-turn token tax
- Flags plaintext secrets in `env`/CLI `args` and risky mounts (like `/` or `prod` DBs)
- Recommends which servers to delete in favor of native CLIs (`gh`, `psql`, etc.)

Free open-source repo here if anyone wants to audit their own config:
https://github.com/chengyuchen-sideproject/mcp-bloat-auditor

Just run `python3 mcp_bloat_auditor.py --demo` or `--config /path/to/your/config.json`.

Deleting 3 thin-wrapper MCP servers and switching back to `gh` + `psql` cut my turn-1 overhead by ~75% and honestly made tool selection way sharper.
```

---

## 3. Reddit — `r/cursor` or `r/vibecoding`

- **Post Type:** Image + Text (attach `D:\Antigravity\token-cost-lab\dist\screenshot-mcp-auditor-demo.png`)
- **Title:** `PSA: Check how many tokens your .cursor/mcp.json is burning on Turn 1 (free local auditor script)`
- **Body:**

```text
If your "$20/mo" AI coding setup has been quietly creeping into overage bills or losing track of your codebase halfway through a refactor, check your active MCP servers.

I was running 5 MCP servers in `.cursor/mcp.json` and didn't realize they were injecting ~19k–25k tokens of JSON schemas on *every single turn*.

Wrote a zero-dependency Python script you can run locally in 5 seconds:
`python3 mcp_bloat_auditor.py --config ~/.cursor/mcp.json`

It prints your per-turn token tax, flags hardcoded secrets/risky permissions, and tells you which servers are better replaced by native terminal CLIs (`gh`, `psql`, `curl`).

Repo (MIT, 1 file, zero pip installs):
https://github.com/chengyuchen-sideproject/mcp-bloat-auditor

How many MCP servers are you guys actually keeping turned on right now?
```

---

## 4. Reddit — `r/selfhosted` or `r/sysadmin`

- **Post Type:** Text (or Image + Text with `screenshot-mcp-auditor-demo.png`)
- **Title:** `Built a zero-dependency Python auditor for AI coding agent MCP configs (flags root mounts, prod DB creds in ps aux, and token bloat)`
- **Body:**

```text
Seeing a lot of devs spin up local MCP servers with:
- `postgres://admin:pass@prod-db` passed directly in CLI `args` (visible in `ps aux`)
- Filesystem MCP scoped to `/` instead of the project directory
- Plaintext GitHub/Jira tokens sitting in JSON configs
- 100+ exposed tools bloating every LLM turn

Put together a quick zero-dependency Python 3.8+ CLI (`mcp_bloat_auditor.py`, MIT) to scan `mcp.json` / `claude_desktop_config.json` and flag excessive-agency configs + schema token overhead:
https://github.com/chengyuchen-sideproject/mcp-bloat-auditor

Runs 100% offline with stdlib only. If you're letting devs run Claude Code / Cursor on workstations, pairing an audit like this with a read-only DB role + `.claudeignore`/`.cursorignore` saves a lot of headaches.
```
