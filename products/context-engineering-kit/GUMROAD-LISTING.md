# Gumroad Listing Copy — Context Engineering & Anti-Rot Kit

- **Product Name:** Context Engineering & Anti-Rot Playbook + CLI Auditor
- **Suggested Slug:** `context-engineering-kit` (`https://chengyu5.gumroad.com/l/context-engineering-kit`)
- **Price:** `$14` one-time (Launch Coupon: `CTX40` -> 40% off = `$8.40`)
- **Cover Image:** `cover-context-engineering-kit.jpg`
- **Upload ZIP:** `D:\Antigravity\token-cost-lab\dist\context-engineering-kit.zip`
- **Tags:** `ai`, `context engineering`, `claude code`, `cursor`, `developer tools`, `python`, `llm optimization`

---

## Short Summary (Gumroad Subtitle)
Fix AI coding agent "context rot", lost-in-the-middle hallucinations, and broken prompt caches in 5 minutes. Zero-dependency Python CLI auditor + Progressive Disclosure templates + 3-lesson mini-course.

## Full Description
**The 1M–10M token context window is a trap.**

By turn 25 of a coding session, your AI agent forgets your CSS rules, reverts a fix it made 10 minutes ago, and silently burns 3x–5x more tokens because your bloated `.cursorrules` or `CLAUDE.md` busted your prefix prompt cache.

The best solo engineers in late 2026 stopped "prompt engineering" and switched to **Context Engineering**—treating the context window like clean OS working memory instead of a junk drawer.

### What You Get (One-Time $14, Zero Subscriptions)
1. **`context_audit.py` (Zero-Dependency Python 3.9+ CLI)**
   - Automatically discovers and audits `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `.cursorrules`, `.cursor/rules/*`, and `.github/copilot-instructions.md`
   - Detects oversized files (>2,000 tokens), prefix cache-busting timestamps, duplicate rules, and conflicting `always/never` directives
   - Includes a `snapshot` command that writes a compact `<300 token` `SESSION_STATE.md` with your live `git status` so you can nuke a poisoned chat thread and start fresh with zero context loss
2. **Drop-In GitHub Actions CI Gate (`ci/context-budget-gate.yml`)**
   - Automatically blocks PRs that bloat your always-loaded context files beyond your token budget
3. **Progressive Disclosure Templates (`templates/`)**
   - Battle-tested `CLAUDE.md.template` and `AGENTS.md.template` using durable file-system pointers instead of monolithic prompt dumps
4. **3-Lesson Hands-On Mini-Course (`mini-course/`)**
   - Lesson 1: Why the 1M–10M Context Window Is a Trap
   - Lesson 2: Progressive Disclosure & Durable File-System Pointers
   - Lesson 3: State Snapshotting & Zero-Loss Thread Resets
5. **Full Unit Test Suite (`test_context_audit.py`)**
   - Stdlib-only, runs in < 50ms, zero external packages to maintain.

Use code **`CTX40`** at checkout for **40% off ($8.40)**.
