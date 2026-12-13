# Lesson 3: State Snapshotting & Zero-Loss Thread Resets

Every solo developer knows the "turn 35 death spiral":
- Turn 1–10: Agent is sharp, follows your architecture, ships clean diffs.
- Turn 20–35: Thread is full of stack traces, reverted edits, and half-baked ideas. The agent starts undoing changes it made 15 minutes ago and hallucinating deleted functions.

Most developers keep arguing with the poisoned thread because they're afraid of "losing context" if they start a new chat.

## The Fix: Deterministic State Snapshotting
Never rely on a bloated chat history to store project state. Before a thread rots (rule of thumb: **after 15–20 turns, or after any major dead-end**), snapshot the *clean truth* into a tiny file (`SESSION_STATE.md`, < 300 tokens):

```bash
python context_audit.py snapshot \
  --goal "Migrate checkout rounding to Decimal and pass all edge-case tests" \
  --next-step "Update src/checkout.py line 42 and run python -m unittest"
```

Then:
1. Close the bloated chat completely.
2. Open a fresh agent session.
3. Feed **only** `SESSION_STATE.md` + the 1–2 files you are editing right now.

You immediately drop input tokens by **70–90%**, restore peak reasoning accuracy, and keep 100% of your progress.
