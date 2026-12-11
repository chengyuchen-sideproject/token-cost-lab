# Lesson 4: Production FinOps Checklist (Cut API Spend 70%+)

Run this 10-minute checklist before deploying any AI feature or coding agent workflow:

- [ ] **Audit Last 7 Days of Logs:** Run `python reasoning_audit.py your_logs.jsonl` to find your hidden reasoning tax percentage.
- [ ] **Disable Thinking on Tier 1:** Never pay reasoning tokens for classification, JSON extraction, translation, or lint fixes.
- [ ] **Cap Escalations:** Only escalate to Tier 3 after a Tier 2 attempt fails (`--retries >= 1`) or when hard architectural keywords match.
- [ ] **Set Per-Task Dollar Caps:** Enforce `default_task_budget_usd` (e.g., `$0.25`) in `routing_rules.json` so a stuck loop cannot drain your balance overnight.
- [ ] **Track Effective Cost per Visible Token:** Review your weekly `reasoning_to_visible_ratio` alongside [TokenCostLab](https://tokens.sysadminplaybook.com/) pricing updates whenever providers adjust rates.
