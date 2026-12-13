# Lesson 2: Progressive Disclosure & Durable File-System Pointers

The #1 cause of bloated `CLAUDE.md` and `.cursorrules` files is pasting **everything** the agent *might* need into the always-loaded root file.

## The Anti-Pattern
- A 6,500-token `.cursorrules` containing SQL schemas, UI color palettes, deployment scripts, and 14 inline code examples.
- Result: Even when the agent is just fixing a typo in `README.md`, it burns 6,500 input tokens and gets distracted by unrelated database rules.

## The Progressive Disclosure Pattern
1. **Root Memory (`CLAUDE.md` / `AGENTS.md`) ≤ 1,500 tokens:** Only universal invariants, test commands, and a **pointer table** (topic -> file path).
2. **On-Demand Topic Docs (`docs/*.md`):** Deep rules live in small topic files. The agent only reads `docs/billing-invariants.md` when touching billing code.
3. **Cache-Safe Stability:** Never inject `Current time: 2026-12-13T19:55` or random session IDs at the top of your system/project prompt—a single changed byte at the prefix invalidates the entire 90% prompt cache discount.

## Action Checklist
- Copy `templates/CLAUDE.md.template` into your repo root.
- Move domain-specific rules into `docs/` and replace them with 1-line pointers.
- Re-run `python context_audit.py audit --strict` until every file shows `OK`.
