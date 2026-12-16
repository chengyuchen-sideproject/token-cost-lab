# 0 元免費爆量推廣作戰包（立即可複製貼上）

本清單嚴守各社群「**零硬廣、純開源工具與免費資源分享**」原則，直接以剛上線的免費開源 CLI [`agent-loop-guard`](https://github.com/chengyuchen-sideproject/agent-loop-guard)、免費線上計算機 [`TokenCostLab`](https://tokens.sysadminplaybook.com) 與 `$0` 免費入門包 [`Free Starter Kit`](https://chengyu5.gumroad.com/l/llm-agent-finops-free-starter) 作為高信任度入口，將流量自然導向限時 5 折（`$9.50`，碼 `LAUNCH50`）完整套件。

---

## 1. Show HN（Hacker News — 免費曝光天花板最高）
- **發佈網址**：https://news.ycombinator.com/submit
- **Title**：
  `Show HN: Zero-dependency Python CLI to catch silent 14x RAG loops and agent memory poisoning`
- **URL**：
  `https://github.com/chengyuchen-sideproject/agent-loop-guard`
- **發佈後立刻在第一則留言貼上**：
  > Hi HN! I built this tiny zero-dependency Python CLI after a support agent returned `200 OK` on our APM dashboard while silently running the same RAG search 14 times and burning nearly $1 on a 1-cent query.
  >
  > It scans JSONL agent traces locally (stdlib only, no SDK bloat) for:
  > 1. Duplicate RAG queries using normalized Jaccard token similarity
  > 2. Potential persistent memory poisoning patterns (instruction overrides, forced persistence, TLS downgrade rules) before they get saved to a vector DB.
  >
  > You can test it in 5 seconds with `python agent_loop_guard.py sample_trace.jsonl`. Feedback on false positives or additional trace formats (OpenInference / OTLP) is super welcome!

---

## 2. Reddit（四大高轉換免費看板，純開源防刪文版）

### A. `r/LLMDevs` & `r/LocalLLaMA`
- **Title**：
  `Built a zero-dependency Python CLI to catch silent duplicate RAG loops & persistent memory poisoning in agent JSONL traces`
- **Body**：
  > Traditional APM dashboards kept telling us `200 OK` while our agents were getting stuck in retrieval stutter (calling `search_docs()` 10-14 times with slight rephrases) or saving untrusted scraped text into vector memory.
  >
  > I stripped out the core detector into a free MIT-licensed, stdlib-only Python CLI you can run locally on any JSONL trace:
  > https://github.com/chengyuchen-sideproject/agent-loop-guard
  >
  > Also sharing a free 19-model LLM cost calculator I keep updated for the Dec 2026 / Jan 2027 pricing changes (like the Jan 1 Gemini Flash 2x hike):
  > https://tokens.sysadminplaybook.com
  >
  > Curious how others here are handling memory admission control and RAG loop circuit breakers in production?

### B. `r/SideProject` & `r/indiehackers`
- **Title**：
  `I built a free 19-model LLM API cost calculator (128 bilingual static pages, $0 hosting) + open-source agent loop guard`
- **Body**：
  > Wanted to share two free developer tools I shipped this month to survive late-2026 LLM API pricing:
  >
  > 1. **TokenCostLab** (https://tokens.sysadminplaybook.com) — Free 19-model pricing calculator covering prompt caching, reasoning tokens, and the upcoming Jan 1, 2027 Gemini Flash 2x price cliff.
  > 2. **agent-loop-guard** (https://github.com/chengyuchen-sideproject/agent-loop-guard) — Zero-dep Python CLI that catches duplicate RAG loops & persistent memory poisoning in JSONL traces.
  >
  > If you want the downloadable 2026/2027 LLM Cost Cheat Sheet + starter scripts, I also put up a `$0` free pack here: https://chengyu5.gumroad.com/l/llm-agent-finops-free-starter
  >
  > Happy to share how the zero-dependency pSEO static build works if anyone is curious!

---

## 3. 台灣工程師社群（Facebook 社團 / PTT Soft_Job / iThome）
- **標題**：`[分享] 開源免費零依賴 Python 工具：抓出 AI Agent 沉默 14 次重複 RAG 迴圈與記憶中毒`
- **內文**：
  > 最近在跑 AI Agent 遇到一個很哭的狀況：APM 監控全綠 200 OK，結果帳單爆表，拆 log 才發現 Agent 對同一個問題瘋狂重搜 RAG 14 次，還差點把網頁裡藏的惡意提示詞存進向量資料庫（持久化記憶中毒）。
  >
  > 乾脆把核心掃描器抽出來做成免費開源、零外部依賴的 Python CLI（MIT 授權，clone 下來 5 秒可跑）：
  > 👉 https://github.com/chengyuchen-sideproject/agent-loop-guard
  >
  > 另外順手整理了 2026 年底 19 款主流模型（OpenAI / Claude / Gemini / DeepSeek）的免費繁中 API 比價計算機（距離 2027/1/1 Gemini Flash 促銷結束漲價 2 倍只剩 15 天，有在用的人可以算一下）：
  > 👉 https://tokens.sysadminplaybook.com/zh-tw/
  >
  > 也有整理一份 `$0` 免費下載的 LLM 省錢速查表＋入門腳本：
  > 👉 https://chengyu5.gumroad.com/l/llm-agent-finops-free-starter
  >
  > 歡迎大家拿去試跑或給 PR 建議！

---

## 4. 免費高權重工具目錄提交清單（SEO 反向連結 + 長期免費自然流量）
全部免費提交 `https://tokens.sysadminplaybook.com` 與 `https://github.com/chengyuchen-sideproject/agent-loop-guard`：
1. **AlternativeTo**（提交為 OpenAI Pricing / Helicone 免費替代計算機）：https://alternativeto.net/
2. **SaaSHub**（免費提交工具）：https://www.saashub.com/
3. **DevHunt**（專給開發者工具的免費 Product Hunt）：https://devhunt.org/
4. **Uneed**（免費 indie 工具目錄）：https://www.uneed.best/
5. **MicroLaunch**（免費獨立開發者產品發佈）：https://microlaunch.net/
6. **Awesome-LLM / Awesome-AI-Agents / Awesome-MCP GitHub PR**：直接發 PR 把開源免費工具 `agent-loop-guard` 與 `mcp-bloat-auditor` 加入對應的 Awesome list（高權重免費導流）。
