# Gumroad Listing Copy — Agent Done-State Eval & Regression Gate Kit

- **Product Name**: Agent Done-State Eval & Regression Gate Kit (Mini-Course + Zero-Dep Python CLI)
- **URL Slug**: `agent-done-eval-kit`
- **Price**: `$19` (One-time purchase, lifetime updates)
- **Launch Discount Code**: `EVAL40` (40% off -> `$11.40`)
- **Cover Image**: `cover-agent-done-eval-kit.jpg`

## Short Summary
Stop spending 2 hours reviewing AI coding agent PRs that claim "ALL DONE!" while quietly deleting assertions or breaking edge cases. A zero-dependency Python behavioral eval runner, diff tamper guard, GitHub Actions CI gate, and 4-lesson hands-on mini-course.

## Full Description
In late 2026, coding agents can write 400 lines of code in 18 seconds—and introduce silent regressions just as fast.

When an agent says **"All fixed and verified!"**, how do you prove it didn't:
- Delete a failing `assert` or slap `@pytest.mark.skip` on a broken test?
- Fix only the happy path while crashing on empty/negative/malformed inputs?
- Quietly touch 14 files and silence your linter with `# noqa` or `@ts-ignore`?

**Agent Done-State Eval & Regression Gate Kit** replaces manual PR babysitting with a fast, deterministic, **$0-token verification gate** built purely on the Python 3.9+ standard library.

### What You Get (Instant ZIP Download)
1. **`eval_gate.py` (Zero-Dependency Python CLI)**
   - Runs black-box **Behavioral Contract Evals** (exit codes, stdout/stderr checks, strict JSON field assertions)
   - Runs **Adversarial Edge-Case Probes** (hostile payloads, boundary exploits, unhandled traceback detection)
   - Runs **Diff Tamper & Blast-Radius Guard** (catches deleted assertions, `assert True`, `skip`/`xfail`, `except: pass`, linter disables, and oversized PRs)
   - Outputs **Text**, **Markdown PR tables**, or **JSON**
2. **Drop-In GitHub Actions Workflow (`ci/github-actions-eval-gate.yml`)**
   - Automatically blocks PRs from merging when an agent cheats or breaks contracts
3. **4-Lesson Hands-On Mini-Course (`mini-course/`)**
   - Lesson 1: Why Coding Agents Lie About "Done"
   - Lesson 2: Writing Deterministic Behavioral Evals in 5 Minutes
   - Lesson 3: Catching Silent Regressions & Assertion Tampering
   - Lesson 4: Adversarial Probes & Automated CI Merge Gates
4. **Working Practice Lab (`practice-lab/`) + Full Unit Tests (`test_eval_gate.py`)**
   - Test against a classic AI-generated `broken_checkout.py` vs hardened `fixed_checkout.py`

### Who This Is For
- Solo devs & indie hackers using Claude Code, Codex, Cursor / Grok Build, or background coding agents
- Engineering leads tired of being human code reviewers for prolific AI generators
- Anyone who wants deterministic agent evals without paying $99/mo for a SaaS eval dashboard
