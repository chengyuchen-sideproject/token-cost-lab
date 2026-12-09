# API Key 申請與全自動營運接軌清單

只要把下列任一組資訊貼給我（或直接存入本 Repo 的 GitHub Secrets），每天台灣時間早上 09:00 系統就會自動幫你發布長文與短貼文，並導流到你的 Gumroad 結帳頁。

---

## 1. Gumroad 商品結帳網址（必填）
- **申請位置**：https://gumroad.com/ → `Products → New product`（上傳 `dist/ai-creator-toolkit-v1.0.zip`，定價 `$12`）
- **交給我的資訊**：`GUMROAD_URL`（例如 `https://yourname.gumroad.com/l/ai-toolkit`）

## 2. Dev.to（最簡單・30 秒搞定・AI 與科技受眾精準）
- **申請位置**：https://dev.to/settings/extensions → 最下方 **DEV Community API Keys** → 輸入描述按 `Generate API Key`
- **交給我的資訊**：`DEVTO_API_KEY`

## 3. X (Twitter)（全球流量主力・支援每日自動推文）
- **申請位置**：https://developer.x.com/en/portal/dashboard → 建立 Free App → 開啟 **Read and write** 權限 → 進入 `Keys and tokens`
- **交給我的資訊**：
  - `X_API_KEY`（API Key / Consumer Key）
  - `X_API_SECRET`（API Key Secret）
  - `X_ACCESS_TOKEN`（Access Token）
  - `X_ACCESS_SECRET`（Access Token Secret）

## 4. Threads（台灣流量主力・Meta 官方 API）
- **申請位置**：https://developers.facebook.com/ → 建立 App（選擇 **Access the Threads API**）→ 取得 `User ID` 與長期 `Access Token`
- **交給我的資訊**：
  - `THREADS_USER_ID`
  - `THREADS_ACCESS_TOKEN`

> **安全提示**：交給我後，我會直接透過 `gh secret set` 寫入你的 GitHub Repository Secrets（加密儲存，不會暴露在公開程式碼中），並立刻觸發第一次自動發文測試。
