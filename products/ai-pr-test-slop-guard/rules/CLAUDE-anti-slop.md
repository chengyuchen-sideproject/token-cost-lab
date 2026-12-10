# Anti-Test-Slop Contract (Drop into CLAUDE.md / AGENTS.md / .cursorrules)

When writing or modifying tests in this repository, you MUST obey these non-negotiable rules:

1. **Red-Green First**: Before fixing a bug, write a failing test that reproduces the exact bug against real code. Never write tests solely to inflate coverage numbers.
2. **Zero Tautological Assertions**: NEVER write `assert True`, `assert x == x`, `expect(true).toBe(true)`, or assertions that only verify hardcoded mock return values.
3. **Mock Budget (Max 2 per Test)**: Only mock external network/clock/payment boundaries. NEVER mock the module under test or core domain logic.
4. **No Swallowed Exceptions**: NEVER wrap test assertions in `try/except: pass` or empty `catch {}` blocks. Let unexpected exceptions fail the test loudly.
5. **No Flaky Sleeps**: NEVER use `time.sleep()` or `setTimeout()` for synchronization. Use deterministic clocks, events, or injected stubs.
6. **Every Test Must Assert Behavior**: Every `test_*` / `it()` block must contain at least one meaningful behavioral assertion on return value, state mutation, or raised exception.
7. **Small, Reviewable PRs**: Keep test files under 400 LOC and split unrelated refactors into separate PRs.
8. **Self-Audit Before Finishing**: Run `python tools/slop_guard.py . --strict --max-score 20` and fix every finding before declaring the task done.
