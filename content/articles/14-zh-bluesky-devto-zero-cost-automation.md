# 月費 $0 打造跨平台自動發文機：用 GitHub Actions + Python 同步推播 Dev.to 與 Bluesky 的實戰踩坑紀錄

很多工程師想做副業內容變現（目標先賺回每月 $100 美金的 AI 訂閱費），最後卻都敗在「下班好累，懶得手動去每個平台複製貼上」。

所以我把整套內容分發直接當成 **CI/CD 管線** 來做：內容全部存成 Git 裡的 Markdown 與 JSON，交給 **GitHub Actions + Python** 每天早晚自動發到 Dev.to、Bluesky 與 Threads，**每月伺服器成本 $0**。

這篇文章分享我實際上線跑了一週後，親身踩過、而且幾乎沒人提醒的 **4 個實戰地雷與解法**。

---

## 地雷 1：GitHub Actions 排程千萬別設在「整點 00 分」

一開始我把 `cron` 設在 `0 1 * * *`（台灣早上 9:00）和 `0 13 * * *`（台灣晚上 9:00）。結果實測發現：**整點是全球最多 repo 同時排隊的時間，GitHub 免費版常會延遲 8 到 15 小時才跑！**

**解法**：改成非整點分鐘，例如 `17 1 * * *`（台灣 09:17）與 `17 13 * * *`（台灣 21:17），排隊延遲立刻大幅縮短。

## 地雷 2：Bluesky 超過 300 字直接報錯 400，還會卡死整個佇列

Bluesky 的 AT Protocol 對單篇貼文有嚴格的 **300 grapheme 上限**。只要某篇貼文把 `{{SITE_URL}}` 替換成完整網址後變成 305 字，API 就會直接回傳 `400 grapheme too big`，如果腳本沒做防呆，接下來每天都會卡在同一篇動彈不得。

**解法**：
1. 文案階段就嚴格控制在 280 字內。
2. 在 Python 發文腳本加上 `truncate_for_bluesky()` 安全截斷函式，超長時自動截斷內文但**保留文末導流連結**。
3. 連結位置要用 UTF-8 byte offset 建立 `facets`，否則包含 Emoji 或中文字時，Bluesky 連結會點不到。

## 地雷 3：Token 不要一天 Refresh 兩次

Threads 的長效 Token 有效期長達 60 天，原本每次排程都呼叫 `refresh_access_token` 其實完全沒必要，反而容易觸發平台風控。改成**每週日才 Refresh 一次**最穩妥。

## 地雷 4：`continue-on-error: true` 會讓你誤以為全部成功

當一個 Workflow 同時發 3 個平台時，加上 `continue-on-error: true` 可以避免某個平台 API 掛掉就連累其他平台不存檔；但請務必在各平台失敗時執行 `sys.exit(1)`，這樣在 GitHub Actions 介面才會跳出醒目警告，不會綠勾勾一整排卻沒發現某個平台卡住了。

---

## 想直接套用這套 $0 自動發文系統？

我把這套完整可執行的 GitHub Actions + Python 自動發文腳本、30 天常青貼文佇列、20 組中英雙語 AI Prompt 與 30 個高點擊開頭鉤子，全部整理進工具包裡了：

👉 **[立即取得《AI 一人創作者變現工具包 v2.0》（$12 USD・Gumroad）](https://chengyu5.gumroad.com/l/xktnti)**
👉 **[免費試用包（$0 直接下載）＋$100 月收試算機](https://chengyuchen-sideproject.github.io/creator-100usd/)**
