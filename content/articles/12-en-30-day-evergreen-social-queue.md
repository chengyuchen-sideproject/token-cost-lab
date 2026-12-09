# The 70/30 Rule for Automated Social Posting (Without Getting Throttled by Algorithms)

Most automated social accounts die of zero impressions in their first week—not because automation is banned, but because **every single post has an external buy link**.

Social algorithms (Threads, Bluesky, X, LinkedIn) optimize for keeping users on-platform. If 100% of your posts push people to Gumroad, your reach gets silently throttled.

Here is the **70/30 Evergreen Queue** pattern I use to automate 2x/day posting while keeping engagement healthy.

---

## The 70/30 Content Mix

Instead of posting links daily, tag every entry in your `social_queue.json` with one of three types:

- **50% `value-no-link`**: Saveable checklists, short code tips, or copy-paste AI prompts with **zero external URLs**.
- **20% `engagement-no-link`**: Honest builder questions or contrarian takes designed to trigger replies (e.g., *"How much are you spending per month on AI API credits right now?"*).
- **30% `conversion`**: Direct offer or free-starter-pack posts with your landing page or Gumroad link.

In practice, that creates a natural 4-post rhythm:
> **Value → Value → Conversation → Offer**

Readers who love your link-free posts click your profile bio anyway—and when post #4 drops the direct link, the account already has healthy engagement velocity.

## How the 30-Day Evergreen Loop Works in Python

Store 30 evergreen posts in JSON and track published IDs in `automation/published_state.json`. Once all 30 have gone out, reset the list automatically so your best ideas cycle cleanly every 15–30 days:

```python
published = set(state.get("bluesky", []))
target = next((item for item in ordered if item["id"] not in published), None)

if not target:
    state["bluesky"] = []
    target = ordered[0]
```

Combine that with two off-peak GitHub Actions cron slots (`17 1 * * *` and `17 13 * * *` UTC) and your distribution runs itself while you sleep.

---

## Grab the Complete 30-Post Queue & Auto-Publisher

My bilingual toolkit includes the full 30-day Evergreen JSON queue, working Python auto-publishers for Dev.to / Bluesky / Threads, 20 AI prompts, and 30 viral hooks:

👉 **[AI Solo Creator Toolkit v2.0 — $12 on Gumroad](https://chengyu5.gumroad.com/l/xktnti)**
👉 **[Live Demo & Free Starter Pack](https://chengyuchen-sideproject.github.io/creator-100usd/)**
