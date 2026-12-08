# TokenCostLab — 2026 AI LLM API Pricing Calculator & Programmatic SEO Engine

[![Live Site (EN)](https://img.shields.io/badge/Live_Site-English-38bdf8?style=for-the-badge)](https://chengyuchen-sideproject.github.io/token-cost-lab/)
[![Live Site (繁中)](https://img.shields.io/badge/線上工具-繁體中文-34d399?style=for-the-badge)](https://chengyuchen-sideproject.github.io/token-cost-lab/zh-tw/)

**$0 hosting, 122 pre-rendered bilingual (EN + 繁體中文) Programmatic SEO pages, built to generate $100+ USD/month passive income via Google AdSense + AI/Cloud Affiliate Links + Digital Product Cross-Sell.**

---

## 1. 變現數學模型（如何達到 $100 USD / 月）

AI / 開發者工具屬於 **高 CPC（每次點擊 $2–$8+ USD）與高商業意圖** 的黃金賽道：

| 變現管道 | 預估流量 / 轉換 | 預估月收 (USD) | 設定位置 |
| :--- | :--- | :---: | :--- |
| **Google AdSense 展示廣告** | 月自然流量 15,000–25,000 PV（開發者領域 RPM ~$3–$5） | $50 – $90 | `data/site-config.json` → `adsensePublisherId` |
| **AI / 雲端聯盟分潤 (Affiliate)** | OpenRouter / Groq / Cloudflare / DigitalOcean / Together AI 推薦分潤 | $30 – $60 | `data/site-config.json` → `affiliates` |
| **數位工具包導購 (Cross-Sell)** | 每月導流 2–3 份 Gumroad $12 工具包 | $24 – $36 | `data/site-config.json` → `gumroadUpsellUrl` |
| **合計** | **全靜態、$0 主機費、上線後免天天發文** | **$104 – $186 / 月** | — |

---

## 2. 已自動生成的 122 個高價值 SEO 頁面

執行 `npm run build` 即會從 `data/models.json` 與 `data/use-cases.json` 自動生成：

- **2 個雙語主頁**：全 19 款主流模型即時試算機＋可排序比價總表＋CSV 匯出
- **38 個單一模型計算機頁**（19 款模型 × 英/中）：涵蓋 OpenAI GPT-6、Anthropic Claude 5.5 / Fable、Google Gemini 3.5 / 3.8 / 4、DeepSeek V4、xAI Grok 4、Meta Llama 4、Mistral 4，皆含 `FAQPage` JSON-LD 結構化資料
- **64 個熱門一對一對決頁**（32 組高搜尋量組合 × 英/中）：例如 `Claude Sonnet 5.5 vs GPT-6.2 Sol`、`DeepSeek V4-Pro vs Claude Sonnet 5.5`
- **16 個真實商業情境頁**（8 大情境 × 英/中）：AI 客服機器人、企業 RAG、寫碼 Agent、大量批次翻譯、會議摘要、SEO 生成等
- **2 個免費線上 Token 計數器頁**（英/中）：100% 本地即時計算中英文 Token 數與 19 模型費用
- **完整技術 SEO**：`canonical`、`hreflang (en ↔ zh-Hant)`、`sitemap.xml`、`robots.txt`、Open Graph

---

## 3. 上線後只需做 3 件事就能啟動收錢

1. **提交 Sitemap 給 Google Search Console（最關鍵，5 分鐘）**
   - 登入 [Google Search Console](https://search.google.com/search-console) → 新增資源 `https://chengyuchen-sideproject.github.io/token-cost-lab/`
   - 到「Sitemap」提交 `https://chengyuchen-sideproject.github.io/token-cost-lab/sitemap.xml`（讓 Google 一次收錄全部 122 頁）。
2. **填入你的收款／聯盟 ID（2 分鐘）**
   - 編輯 [`data/site-config.json`](./data/site-config.json)：
     - 通過 Google AdSense 審核後，填入 `adsensePublisherId`（`ca-pub-...`）與 3 個 `adsenseSlots` ID，全站 122 頁會自動啟用廣告位。
     - 將 `affiliates` 中的 URL 換成你的聯盟分潤連結（推薦申請：DigitalOcean / Vultr / RunPod / Together AI / Cursor / Perplexity Affiliate）。
   - `git push` 後，GitHub Actions 會自動重新建置並部署！
3. **初期冷啟動外鏈（只需做一次，10 分鐘）**
   - 將網站免費提交到 **Hacker News (Show HN)**、**Reddit (`r/LocalLLaMA`, `r/SaaS`, `r/SideProject`)**、**Product Hunt** 與 **V2EX / PTT / Threads**，帶入第一批反向連結加速 Google 排名。

---

## 4. 本地開發與更新費率

```bash
# 重新生成 122 個靜態 SEO 頁面到 docs/
npm run build

# 本地預覽
npm run preview
```
