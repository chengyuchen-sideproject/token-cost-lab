# Module 4: The 15-Minute Monthly Stack Cleanup & Team Budget Gate

## The 1st-of-the-Month Solo Dev Ritual

Set a recurring 15-minute calendar block on the 1st of every month:
1. Export or update your active monthly AI subscriptions in `subscriptions.json`.
2. Drop your past 30 days of coding-agent usage into `sessions.jsonl`.
3. Run `sub_stack_auditor.py --fail-on-waste 40`.
4. **Enforce the 1-Primary + 1-BYOK Rule**:
   - Keep **at most ONE** flat-rate coding subscription (whichever has the highest Subsidy Ratio >= 1.5x).
   - Route every secondary IDE, CLI, and side-project script through **ONE BYOK provider** (e.g., OpenRouter / direct DeepSeek + Anthropic) guarded by `quota_guard_wrapper.py`.

## Preventing Runaway BYOK Loops

The #1 fear with BYOK is leaving an autonomous agent running in a retry loop overnight and waking up to a $120 API invoice.

Solve it locally with `quota_guard_wrapper.py`:
- Set `--daily-cap 8.00` and `--monthly-cap 60.00`.
- At **80%**, you get a warning to downgrade the current session to DeepSeek V4 / Qwen3 Coder.
- At **100%**, the wrapper exits with code `2` so your local runner script halts immediately.

## Automating Team Audits in GitHub Actions

Drop `ci/monthly-sub-audit.yml` into your internal ops repo to run on the 1st of every month. If team seat waste exceeds your policy threshold in `practice-lab/team_budget_policy.json`, the workflow flags the exact idle or overlapping seats before renewal invoices hit the company card.
