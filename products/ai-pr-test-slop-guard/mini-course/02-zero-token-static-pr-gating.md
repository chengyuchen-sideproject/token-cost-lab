# Lesson 02: Why Static Gates Beat "LLM-as-a-Judge" for PRs

## The Trap of Using AI to Review AI
Many teams try to solve AI PR bloat by adding an AI PR-review bot on top. The result:
- **$50–$200/month in extra review tokens**
- **Non-deterministic nits** that change every time you push a commit
- **Latency**: waiting 90 seconds per push for an LLM to comment "looks good!"

## The Deterministic First Line of Defense
Static AST and pattern auditing (`slop_guard.py`) runs in **~200ms**, costs **$0.00**, and is **100% deterministic**:
- **Layer 1 (Local Pre-Commit)**: Catch `assert True`, `except: pass`, and `time.sleep()` before code ever leaves the laptop.
- **Layer 2 (CI PR Comment + Gate)**: Post a transparent Markdown table showing exact file/line violations and a **Slop Score (0–100)**.
- **Layer 3 (Human Review)**: Senior engineers only spend brainpower on architecture and business logic—never on pointing out mock-only tests again.
