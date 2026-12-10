# Lesson 03: Writing Anti-Slop Agent Contracts

## Fix the Problem at Turn 1
Blocking slop in CI saves your repo, but preventing the agent from writing it in the first place saves your **tokens and time**.

## Step-by-Step Setup
1. Copy `rules/CLAUDE-anti-slop.md` into your repo's `CLAUDE.md`, `AGENTS.md`, or `.cursorrules`.
2. Add the **Self-Audit Command** to your agent instructions:
   ```text
   Before concluding any task that touches test files, run:
   python tools/slop_guard.py . --strict --max-score 20
   ```
3. Enforce **Mutation Sanity Check**: Ask your agent *"If I flip `>` to `<` in the function you tested, which specific test fails?"* If none fail, delete the test.
