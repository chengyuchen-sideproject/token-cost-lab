# Zero-Cost Social Auto-Publisher & AI Auto-Reply Engine Pro (v1.0)
# 零成本全自動社群發文＋AI 真人口語自動回覆引擎（GitHub Actions + Python）

Stop paying $49–$99/month for social media schedulers and engagement SaaS.
Run your entire multi-platform developer & creator distribution engine on **GitHub Actions for $0/month**.

---

## 📦 What's Included

- **`.github/workflows/auto-publish.yml`**: 3x daily cron scheduler (Dev.to, Bluesky, Threads, X-ready) + automatic state commit back to git.
- **`.github/workflows/auto-reply.yml`**: Every-3-hours engagement cron that checks replies/comments and drafts natural, human-style responses.
- **`automation/publish_devto.py`**: Publishes Markdown articles to Dev.to with canonical URL support & rate-limit handling.
- **`automation/publish_bluesky.py`**: Publishes to Bluesky via AT Protocol with automatic clickable URL facets, 300-grapheme safety truncation, and evergreen queue looping.
- **`automation/publish_threads.py`** + **`automation/refresh_threads_token.py`**: Publishes text & meme image posts to Meta Threads + auto-refreshes 60-day long-lived OAuth tokens.
- **`automation/publish_hashnode.py`** & **`automation/publish_x.py`**: Optional extra channels.
- **`automation/reply_llm.py`**, **`reply_bluesky.py`**, **`reply_threads.py`**, **`check_devto_comments.py`**: Multi-provider LLM auto-reply engine (Gemini / Groq / OpenRouter / OpenAI) tuned for authentic, non-robotic developer conversation.
- **`automation/SETUP-API-KEYS.md`**: Step-by-step guide to getting free API keys & configuring GitHub Secrets in 10 minutes.
- **`content/articles/01-en-sample-article.md`** & **`content/social/social_queue.json`**: Clean starter templates ready for your own brand & links.

---

## ⚡ 10-Minute Quickstart

1. Push this folder to a **private or public GitHub repository**.
2. Open `automation/SETUP-API-KEYS.md` and add your desired GitHub Actions Secrets (`DEVTO_API_KEY`, `BSKY_HANDLE`, `BSKY_APP_PASSWORD`, `GEMINI_API_KEY`, `GUMROAD_URL`, etc.).
3. Update `SITE_URL` in `automation/publish_*.py` to your own website URL.
4. Drop your Markdown articles into `content/articles/` and your short posts into `content/social/social_queue.json`.
5. Run the workflow once manually via **GitHub → Actions → Auto Publish Content → Run workflow** to verify!
