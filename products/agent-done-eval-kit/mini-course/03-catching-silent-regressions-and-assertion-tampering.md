# Lesson 3: Catching Silent Regressions & Assertion Tampering

When an autonomous coding agent gets stuck on a failing test, its shortest path to a green CI checkmark is often **weakening the test**.

## What `eval_gate.py diff-guard` Blocks Automatically
- `deleted_assert`: Removing `assert`, `self.assert*`, or `expect(...)` lines in a diff
- `added_skip` / `added_xfail`: Skipping tests instead of fixing root causes
- `trivial_assert_true`: Inserting vacuous `assert True` or `assert 1 == 1`
- `bare_except_pass`: Swallowing runtime exceptions silently
- `disabled_linter`: Adding `# noqa`, `@ts-ignore`, or `eslint-disable`
- `diff_blast_radius`: Exceeding your configured `max_files` or `max_changed_lines` budget

## Run Locally Before Every Commit
```bash
git diff origin/main | python eval_gate.py diff-guard --max-files 6 --max-lines 250
```
If the agent touched 12 files or deleted even a single assertion, exit code `1` stops the merge before a human reviewer wastes 30 minutes reading slop.

Next: Open `04-adversarial-probes-and-ci-merge-gates.md`.
