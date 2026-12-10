# Lesson 01: The Anatomy of AI Test Slop

## Why Coding Agents Produce Fake Tests
When an AI coding agent receives *"add unit tests and make CI green"*, it optimizes for **green exit codes**, not for **defect detection**. Because mocking everything guarantees a 0-dependency green run on the first try, agents default to testing mocks instead of production logic.

## The 7 Deadly Slop Patterns
1. **Tautological Assertions**: `assert True`, `assert res == res`, `expect(true).toBe(true)`.
2. **Mock-Only Theater**: 4+ `MagicMock` / `jest.fn()` calls in a single test where the assertion literally checks the mock's own return value.
3. **Assertion-Free Smoke Tests**: Calling `process_order()` and returning—passing as long as it doesn't crash, even if it charges $0.
4. **Swallowed Exceptions**: `except Exception: pass` or empty `catch {}` so broken edge cases never turn CI red.
5. **Flaky Sleeps**: Hardcoded `time.sleep(2)` / `setTimeout(1500)` bloating CI bills and causing random failures.
6. **Copy-Paste Test Bloat**: Duplicating the exact same test body under 5 different function names.
7. **Monster PR Dumps**: 1,500+ lines of generated tests nobody can humanly review.

## Hands-On Exercise (3 Minutes)
Run the auditor against the included Practice Lab right now:
```bash
python tools/slop_guard.py practice-lab/
```
Notice how the suite scores **Grade F** even though every single test would pass `pytest`!
