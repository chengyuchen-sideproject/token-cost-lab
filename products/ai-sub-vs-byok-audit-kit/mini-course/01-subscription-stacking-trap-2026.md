# Module 1: The 2026 Subscription-Stacking Trap & Subsidy Ratio Framework

## How Solo Devs Quietly Drift to $150–$250/mo

Nobody wakes up intending to pay $219/month for AI coding tools. It happens one urgent deadline at a time:
1. You start with **Cursor Pro ($20/mo)** or **GitHub Copilot ($10–$39/mo)** for IDE autocomplete.
2. You hit rate limits on a big refactor, so you add **Claude Code Max ($100/mo)** for terminal agent loops.
3. You keep **ChatGPT Plus ($20/mo)** for quick architecture chats and mobile voice notes.
4. You top up **OpenRouter ($40/mo)** to test DeepSeek V4 or run a side-project cron job.

Suddenly you are paying **$219/month ($2,628/year)** — and three of those tools overlap on the exact same coding workflow.

## Why "Cancel Everything and Go BYOK" Is Often Wrong

Here is the counterintuitive truth of late-2026 AI pricing:
- **Flat-rate plans are heavily cross-subsidized.** Heavy autonomous coding-agent users regularly burn **$350 to $900 of raw API token value** inside a $100 flat-rate plan. Canceling that specific plan to go raw frontier BYOK would *triple* your bill.
- **Lightly used stacked plans are pure waste.** A $39 Copilot Pro+ seat or $20 IDE plan you only touch 4 times a month produces $6 of raw API value — a **0.15x–0.30x Subsidy Ratio**.

## The Subsidy Ratio Formula

```text
Subsidy Ratio = (Equivalent Cached API Cost of Your Actual Sessions) / (Monthly Subscription Price)
```

- **>= 1.50x (`KEEP_SUBSIDIZED_WINNER`)**: The vendor is subsidizing your compute. Keep it!
- **0.85x – 1.49x (`KEEP_BORDERLINE`)**: Roughly break-even. Keep only if it has zero category overlap.
- **< 0.85x (`DOWNGRADE_OR_SWITCH_BYOK`)**: You are subsidizing *other* power users. Downgrade or move those turns to BYOK.
- **0 sessions (`CANCEL_IDLE_SEAT`)**: Immediate cancellation candidate.

## Hands-On Exercise
Run `sub_stack_auditor.py` against the practice lab to see this formula expose **$79+/mo ($948+/yr)** in immediate waste on a realistic $219/mo stack:
```bash
python tools/sub_stack_auditor.py --subs practice-lab/subscriptions.json --sessions practice-lab/sessions.jsonl
```
