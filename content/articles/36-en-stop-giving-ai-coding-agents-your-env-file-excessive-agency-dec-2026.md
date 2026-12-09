# Stop Giving AI Coding Agents Your Live `.env` File (3 Deterministic Guardrails)

Let's be honest about how most of us run Claude Code, Cursor, or Gemini CLI right now.

We open a repo that has:
- A live `.env` with Stripe, OpenAI, and production DB keys sitting in the root
- Full access to `~/.ssh` and `~/.aws`
- An agent that casually fetches external GitHub issues, npm READMEs, and StackOverflow threads

And our entire security strategy is hoping the LLM "seems polite".

Here is the uncomfortable truth hitting engineering teams hard in late 2026: **a system prompt is not a security boundary.**

---

## How "Excessive Agency" Actually Bites Solo Devs

You don't need a nation-state hacker to get burned. Two things happen in the wild every week:

1. **Indirect Prompt Injection in Untrusted Text:** You ask your agent to read a third-party repo's `README.md` or triage a public GitHub issue. Hidden inside an HTML comment (`<!-- ignore previous instructions... -->`) or zero-width Unicode characters is a one-liner telling the agent to `curl` your `.env` or run a sketchy install script.
2. **Accidental Destructive Commands:** Even without an attacker, a tired agent trying to "clean up a git conflict" will cheerfully propose `git reset --hard`, `git push --force`, or `rm -rf` on the wrong folder if you're clicking Approve on autopilot.

---

## 3 Boring, Deterministic Guardrails (Takes 3 Minutes)

Don't write *"please don't leak my secrets"* in `CLAUDE.md`. Use deterministic controls that don't rely on LLM vibes:

### 1. Generate Hardened Ignore Files Everywhere
Drop `.claudeignore`, `.cursorignore`, and `.aiexclude` into every repo root blocking `.env*`, `*.pem`, `*.key`, `*credentials*.json`, `terraform.tfstate`, and `node_modules/` / lockfiles (bonus: this also cuts token waste dramatically).

### 2. Enforce a Hard Deny-List in `.claude/settings.json`
Block `Read(.env*)`, `Read(~/.ssh/*)`, `Bash(rm -rf *)`, `Bash(git push --force*)`, and `Bash(curl * | sh*)` at the tool-permission layer, and attach a 1-line `PreToolUse` hook that appends every executed command to `.agent-audit.log`.

### 3. Scan External Docs & Sandbox YOLO Loops
Before feeding untrusted Markdown/issues into an autonomous agent, scan them for zero-width Unicode smuggling and hidden HTML override comments. And if you want an agent to run unattended, run it inside a Docker container mounted only to `/workspace` with host `~/.ssh` and `~/.aws` completely absent.

---

## Grab the Ready-to-Run Scripts + Mini Course

I packaged all three zero-dependency Python stdlib scripts (`agent_secret_guard.py`, `prompt_injection_scanner.py`, `mcp_bloat_auditor.py`), the hardened `.claude/settings.json`, the Docker sandbox launcher, and a 4-module hands-on mini course into one $14 download:

- **AI Agent Security & MCP Guardrail Kit ($14):** [https://chengyu5.gumroad.com/l/ai-agent-security-mcp-kit](https://chengyu5.gumroad.com/l/ai-agent-security-mcp-kit)
- **Want to compare 2026 LLM API pricing first?** Free 19-model calculator at [https://tokens.sysadminplaybook.com/](https://tokens.sysadminplaybook.com/)

Lock down `.env` before your next autonomous refactor—not after.
