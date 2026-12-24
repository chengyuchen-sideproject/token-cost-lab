# Lesson 2: The 1-Agent-1-Worktree Pattern + Declarative Ownership Locks

## Step 1: Isolate Every Agent With `git worktree`

Instead of cloning the repo 4 times (wasting disk and losing shared git object cache), use `git worktree`:

```bash
# Spawn isolated directories from main
git worktree add ../wt-agent-auth -b agent/auth-cleanup main
git worktree add ../wt-agent-ui -b agent/ui-pricing main
git worktree add ../wt-agent-tests -b agent/e2e-tests main
```

Each agent gets:
- Its own working tree directory
- Its own staging index (`git add` / `git commit` never leak across agents)
- Its own feature branch

With `tools/worktree_orchestrator.py`, you don't type these manually—it reads `ownership.json` and spawns or tears down all worktrees safely.

## Step 2: Define Non-Overlapping File Ownership (`ownership.json`)

Before starting any parallel session, slice the task by directory or file globs:

```json
{
  "worktree_root": "../worktrees",
  "shared_readonly": ["package.json", "tsconfig.json", "docs/architecture.md"],
  "agents": {
    "agent-auth": {
      "branch": "agent/auth-hardening",
      "owned_paths": ["src/auth/**", "tests/auth/**"],
      "max_usd": 3.0,
      "max_turns": 12
    },
    "agent-ui": {
      "branch": "agent/ui-table",
      "owned_paths": ["src/components/**", "src/styles/**"],
      "max_usd": 2.5,
      "max_turns": 10
    }
  }
}
```

### Golden Rule of Ownership Slicing
If two agents need to edit the same shared file (e.g., `src/types.ts` or `package.json`), **do that shared contract edit first in a 2-minute human or single-agent commit on `main`**, then branch all parallel worktrees from that commit.

## Step 3: Validate Before Launch & Audit Before Merge

Run two checks with `worktree_orchestrator.py`:

```bash
# 1. Catch overlapping rules before spawning agents
python tools/worktree_orchestrator.py check-config --config practice-lab/ownership.json

# 2. Verify a branch only touched its own files
python tools/worktree_orchestrator.py audit-diff --config practice-lab/ownership.json --agent agent-ui --files "src/components/Table.tsx,src/auth/login.ts"
```

If `agent-ui` touched `src/auth/login.ts`, the command exits with code `1` and lists the exact violation.

Proceed to `03-merge-gates-and-budget-breakers.md`.
