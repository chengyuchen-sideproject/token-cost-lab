function esc(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

export function renderAdSlot(config, slotKey) {
  const pub = config.monetization?.adsensePublisherId;
  const slotId = config.monetization?.adsenseSlots?.[slotKey];
  if (!pub || !slotId) return '<div class="ad-slot"></div>';
  return `
    <div class="ad-slot">
      <ins class="adsbygoogle"
           style="display:block"
           data-ad-client="${esc(pub)}"
           data-ad-slot="${esc(slotId)}"
           data-ad-format="auto"
           data-full-width-responsive="true"></ins>
      <script>(adsbygoogle = window.adsbygoogle || []).push({});</script>
    </div>`;
}

export function renderAffiliates(config, lang) {
  const isZh = lang === 'zh';
  const items = config.monetization?.affiliates || [];
  return `
    <section class="card">
      <h2>${isZh ? '⚡ 立即省下 50%–85% API 帳單的推薦工具' : '⚡ Cut Your LLM API Bill by 50%–85%'}</h2>
      <div class="grid-3">
        ${items.map(a => `
          <div class="aff-card">
            <div>
              <div class="aff-badge">${esc(isZh ? a.badgeZh : a.badgeEn)}</div>
              <h3 style="margin-top:4px">${esc(a.name)}</h3>
              <p class="aff-desc">${esc(isZh ? a.descZh : a.descEn)}</p>
            </div>
            <a class="btn btn-outline" href="${esc(a.url)}" target="_blank" rel="noopener sponsored">${esc(isZh ? a.ctaZh : a.ctaEn)}</a>
          </div>
        `).join('')}
      </div>
    </section>`;
}

export function buildGumroadUrl(config, placement, key = 'gumroadUpsellUrl') {
  const base = config.monetization?.[key] || '#';
  if (!base || base === '#') return '#';
  const sep = base.includes('?') ? '&' : '?';
  return `${base}${sep}utm_source=tokencostlab&utm_medium=web&utm_campaign=${encodeURIComponent(placement)}`;
}

export function renderUpsellBanner(config, lang, context = 'finops') {
  const isZh = lang === 'zh';
  const offers = {
    'ai-coding-agent': {
      key: 'gumroadAgentSecurityUrl',
      placement: 'ctx_ai_coding_mcp_security',
      eyebrowZh: '🛡️ AI Coding Agent 必備防線（早鳥碼 LAUNCH40 享 6 折）',
      eyebrowEn: '🛡️ AI Coding Agent Guardrails (Code LAUNCH40 = 40% Off)',
      titleZh: '別讓 6 個 MCP 還沒打 hi 就燒掉 25k Tokens，或把 .env 裸奔給 Agent',
      titleEn: 'Stop MCP Servers Eating 25k Tokens Before "Hi" & Lock Down Your .env',
      descZh: '4 模組迷你實戰課＋3 支零依賴 Python 工具（MCP 瘦身稽核、金鑰防洩、Prompt Injection 偵測）＋Docker 沙盒範本（$14 買斷，7 天不滿意退費）。',
      descEn: '4-module hands-on mini course + 3 zero-dep Python tools (MCP bloat auditor, secret guard, prompt injection scanner) + Docker sandbox ($14 one-time, 7-day refund).',
      ctaZh: '入手 AI Agent 資安＋MCP 套件 ($14) →',
      ctaEn: 'Get AI Agent Security & MCP Kit ($14) →'
    },
    'token-counter': {
      key: 'gumroadContextEngUrl',
      placement: 'ctx_context_engineering_kit',
      eyebrowZh: '🧠 2026 新品｜Context 工程防衰退套件 + 3 堂實戰課（碼 CTX40 享 6 折）',
      eyebrowEn: '🧠 New Kit + Mini-Course | Context Engineering & Anti-Rot Auditor (Code CTX40 = 40% Off)',
      titleZh: '別迷信 1M/10M 無限視窗：用零依賴 CLI 消滅 Context 漂移並把輸入 Token 砍掉 75%',
      titleEn: 'Beat the 1M-Context Trap: Stop Context Rot & Cut Input Tokens by 75% with Zero-Dep Auditing',
      descZh: '零依賴 Python Context 膨脹與破快取稽核 CLI＋一鍵 SESSION_STATE.md 斷點快照＋Progressive Disclosure 範本＋3 堂實戰課（$14 買斷）。',
      descEn: 'Zero-dep Python CLAUDE.md/.cursorrules bloat & cache-buster auditor + 1-command SESSION_STATE.md snapshotter + Progressive Disclosure templates + 3-lesson mini-course ($14 one-time).',
      ctaZh: '入手 Context 工程防衰退套件 ($14) →',
      ctaEn: 'Get Context Engineering Kit ($14) →'
    },
    'seo-content-generator': {
      key: 'gumroadEngineUrl',
      placement: 'ctx_pseo_engine',
      eyebrowZh: '⚡ 零依賴 pSEO 靜態建站引擎',
      eyebrowEn: '⚡ Zero-Dep Programmatic SEO Engine',
      titleZh: '想用 $0 主機費 2 秒生出 120+ 頁英中雙語流量站？',
      titleEn: 'Generate 120+ Bilingual SEO Pages in 2s on $0 GitHub Pages',
      descZh: '就是你現在看到的這套零依賴 Node.js 建站引擎（含 Sitemap、JSON-LD、AdSense 與 Gumroad 導購槽），換掉 JSON 就能開新賽道（$24 買斷）。',
      descEn: 'The exact zero-dependency Node.js engine powering this site (sitemap, hreflang, JSON-LD, AdSense & Gumroad slots). Swap the JSON for any niche ($24 one-time).',
      ctaZh: '入手 pSEO 建站引擎 ($24) →',
      ctaEn: 'Get pSEO Static Engine ($24) →'
    },
    'ai-pr-review': {
      key: 'gumroadTestSlopGuardUrl',
      placement: 'ctx_ai_pr_test_slop_guard',
      eyebrowZh: '🧪 2026 新品｜AI PR 與 Test Slop 守門員 + 4 堂實戰課',
      eyebrowEn: '🧪 New Kit + Mini-Course | AI PR & Test Slop Guard',
      titleZh: '別再合併 AI 生出來的 2,400 行假測試（Test Slop）PR',
      titleEn: 'Stop Merging 2,400-Line AI PRs Full of Fake assert True Tests',
      descZh: '零依賴 Python/JS 靜態審計 CLI（0.2 秒、$0 Token）＋GitHub Action PR 留言機器人＋Pre-Commit Hook＋4 堂迷你實戰課與練習題（$19 買斷）。',
      descEn: 'Zero-dep Python & JS/TS static auditor CLI (0.2s, $0 tokens) + GitHub Action PR commenter + pre-commit hook + 4-lesson mini-course & practice lab ($19 one-time).',
      ctaZh: '入手 AI PR & Test Slop 守門員 ($19) →',
      ctaEn: 'Get AI PR & Test Slop Guard Kit ($19) →'
    },
    'deep-research-reasoning-agent': {
      key: 'gumroadPromptCacheGuardUrl',
      placement: 'ctx_prompt_cache_loop_guard',
      eyebrowZh: '🔥 2026 新品｜Prompt Cache 除錯＋Agent 迴圈防暴衝套件 + 4 堂課（碼 CACHE40 享 6 折）',
      eyebrowEn: '🔥 New Kit + Mini-Course | Prompt Cache & Agent Loop Guard (Code CACHE40 = 40% Off)',
      titleZh: '別讓一個時間戳記毀掉 90% 快取折扣，或讓 Agent 迴圈半夜燒掉 $250',
      titleEn: 'Stop 1 Timestamp Killing 90% Prompt Cache Savings & Halt 30x Agent Retry Loops',
      descZh: '零依賴 Prompt Cache 靜態掃描 CLI＋API Log 浪費稽核器＋Python/Node.js 預算熔斷器 SDK＋4 堂實戰課與練習題（$17 買斷）。',
      descEn: 'Zero-dep Prompt Cache static linter + JSONL cache-waste auditor + Python/Node.js AgentBudgetGuard circuit breaker + 4-lesson mini-course ($17 one-time).',
      ctaZh: '入手 Prompt Cache & Loop 守門員 ($17) →',
      ctaEn: 'Get Prompt Cache & Loop Guard ($17) →'
    },
    'rag-document-qa': {
      key: 'gumroadAgentMemoryOtelUrl',
      placement: 'ctx_agent_memory_otel_kit',
      eyebrowZh: '🛡️ 限時 5 折（碼 LAUNCH50 → $9.50）｜Agent 記憶防毒＋OTel 追蹤套件 + 5 堂實戰課',
      eyebrowEn: '🛡️ 50% OFF Launch (Code LAUNCH50 → $9.50) | Agent Memory Guard & OTel Trace Kit',
      titleZh: 'APM 顯示 200 OK，裡面 Agent 卻跑了 14 次重複 RAG 還把毒記憶寫進資料庫？',
      titleEn: 'APM Says 200 OK While Your Agent Ran 14 Duplicate RAG Loops & Saved Poisoned Memory?',
      descZh: '零依賴 Python OTel GenAI 軌跡追蹤器＋RAG 重複檢索熔斷器＋長期記憶准入控制/中毒掃描閘門＋5 堂實戰課（原價 $19，碼 LAUNCH50 限時 $9.50 買斷）。',
      descEn: 'Zero-dep Python OTel GenAI trajectory tracer + RAG duplicate-loop breaker + persistent memory admission & poisoning guard + 5-lesson mini-course ($19 → $9.50 w/ LAUNCH50).',
      ctaZh: '限時 5 折入手 ($9.50) →',
      ctaEn: 'Get Kit 50% Off ($9.50) →'
    },
    'customer-support-bot': {
      key: 'gumroadModelRouterUrl',
      placement: 'ctx_llm_model_router_kit',
      eyebrowZh: '🚀 2026 新品｜多模型 3 層路由＋隱藏思考稅守門員 + 4 堂課（碼 ROUTER40 享 6 折）',
      eyebrowEn: '🚀 New Kit + Mini-Course | LLM Multi-Model Router & Reasoning Tax Guard (Code ROUTER40 = 40% Off)',
      titleZh: '別再用旗艦思考模型處理簡單問題：3 層自動分流直接砍掉 75% API 帳單',
      titleEn: 'Stop Paying Frontier Reasoning Tax on Routine Prompts: Cut API Bills up to 75% with 3-Tier Routing',
      descZh: '零依賴 Python 3 層動態路由器＋隱藏思考 Token 稅稽核器＋預算自動降級熔斷器＋4 堂實戰迷你課程（$16 買斷）。',
      descEn: 'Zero-dep Python 3-tier dynamic router + hidden reasoning-token tax auditor + automatic budget downgrade breaker + 4-lesson mini-course ($16 one-time).',
      ctaZh: '入手多模型路由＋思考稅守門員 ($16) →',
      ctaEn: 'Get Multi-Model Router & Tax Guard ($16) →'
    },
    'saas-ai-copilot': {
      key: 'gumroadSaasMarginUrl',
      placement: 'ctx_ai_saas_margin_credit_kit',
      eyebrowZh: '💸 2026 新品｜AI SaaS 毛利保衛與 Credit 計費套件 + 3 堂實戰課',
      eyebrowEn: '💸 New Kit + Mini-Course | AI SaaS Margin & Credit Metering Kit',
      titleZh: '別讓 5% 重度用戶把你 $19 吃到飽 AI SaaS 燒到負毛利',
      titleEn: 'Stop 5% of Power Users Burning $400/mo on Your $19 Unlimited AI SaaS',
      descZh: '零依賴 Python 成本帳本（含推理/Web Search/Container/1.1x Geo 稅與 2027 漲價壓力測試）＋TypeScript 點數熔斷與自動降級中介層＋3 堂轉制實戰課（$19 買斷）。',
      descEn: 'Zero-dep Python per-user ledger (reasoning, web search, container mins, 1.1x geo tax & Jan 2027 2x cliff simulator) + TypeScript Credit Guard middleware + 3-lesson migration playbook ($19 one-time).',
      ctaZh: '入手 AI SaaS 毛利與點數套件 ($19) →',
      ctaEn: 'Get AI SaaS Margin & Credit Kit ($19) →'
    },
    'batch-translation-pipeline': {
      key: 'gumroadTokenizerBatchUrl',
      placement: 'ctx_llm_tokenizer_batch_kit',
      eyebrowZh: '🧮 2026 新品｜Tokenizer 隱形稅審計＋50% Batch API 遷移套件 + 5 堂實戰課',
      eyebrowEn: '🧮 New Kit + Mini-Course | LLM Tokenizer Tax & Batch API Cost-Cut Kit',
      titleZh: '帳面沒漲價卻多噴 30% Token？用 Payload 瘦身＋50% Batch API 把帳單直接對半砍',
      titleEn: 'Same List Price, 30% Higher Bill? Cut CJK/JSON Tokenizer Tax & Migrate to 50% Batch APIs',
      descZh: '零依賴 Python Tokenizer 稅審計器＋JSON 轉 Compact TSV 壓縮器＋OpenAI/Anthropic/Gemini 50% Batch JSONL 產生器＋5 堂實戰課（$19 買斷）。',
      descEn: 'Zero-dep Python Tokenizer Tax auditor + JSON-to-Compact-TSV slimmer + OpenAI/Anthropic/Gemini 50% Batch JSONL orchestrator + 5-lesson mini-course ($19 one-time).',
      ctaZh: '入手 Tokenizer 瘦身＋Batch 套件 ($19) →',
      ctaEn: 'Get Tokenizer & Batch Cost-Cut Kit ($19) →'
    },
    'vibe-security-deploy-guard': {
      key: 'gumroadVibeSecurityGuardUrl',
      placement: 'ctx_vibe_security_deploy_guard',
      eyebrowZh: '🛡️ 限時 5 折（碼 LAUNCH50 → $9.50）｜Vibe-Code 上線前資安與供應鏈稽核套件 + 3 堂課',
      eyebrowEn: '🛡️ 50% OFF (Code LAUNCH50 → $9.50) | Vibe-Code Pre-Deploy Security & Footgun Guard Kit + 3-Lesson Course',
      titleZh: 'AI 幫你寫的 App 測試全綠，上線隔天卻被掃出 CORS *、硬編碼 Key 跟未驗證 Webhook？',
      titleEn: 'Your Vibe-Coded App Passed Every Test—And Still Shipped CORS *, Hardcoded Keys & Slopsquatted Deps?',
      descZh: '2 支零依賴 Python CLI（10 大 AI 資安地雷靜態掃描 + package.json/requirements.txt 幻覺套件與 postinstall 審計）＋GitHub Actions 免費部署煞車門禁＋實戰演練專案與 3 堂課（原價 $19，碼 LAUNCH50 享 $9.50 買斷）。',
      descEn: '2 zero-dep Python CLIs (10 AI security footgun scanner + slopsquat/postinstall dependency auditor) + $0 GitHub Actions pre-deploy gate + vulnerable practice lab & 3-lesson mini-course ($19 → $9.50 w/ LAUNCH50).',
      ctaZh: '限時 5 折入手部署前資安煞車套件 ($9.50) →',
      ctaEn: 'Get Vibe-Code Security Guard 50% Off ($9.50) →'
    },
    'multi-agent-worktree': {
      key: 'gumroadMultiAgentWorktreeUrl',
      placement: 'ctx_multi_agent_worktree_guard',
      eyebrowZh: '🔒 限時 5 折（碼 LAUNCH50 → $7.50）｜多 Agent 平行寫碼 Worktree 隔離＋預算熔斷套件 + 3 堂課',
      eyebrowEn: '🔒 50% OFF (Code LAUNCH50 → $7.50) | Multi-Agent Git Worktree & Concurrency Guard Kit + 3-Lesson Course',
      titleZh: '同時開 3–5 個 AI 寫碼 Agent 互蓋檔案、把 API 額度當汽油燒？用 Git Worktree + 檔案鎖一次根治',
      titleEn: '3–5 Parallel Coding Agents Overwriting Files & Burning $40/hr? Lock Them Down With Git Worktrees',
      descZh: '零依賴 Python Worktree 隔離編排器＋ownership.json 檔案所有權鎖＋每 Agent 美元／輪次熔斷器＋GitHub Actions 合併門禁＋3 堂實戰課（原價 $15，碼 LAUNCH50 限時 $7.50 買斷）。',
      descEn: 'Zero-dep Python worktree orchestrator + ownership.json path lock verifier + per-agent dollar/turn circuit breaker + GitHub Actions merge gate + 3-lesson mini-course ($15 → $7.50 w/ LAUNCH50).',
      ctaZh: '限時 5 折入手 Worktree 守門員 ($7.50) →',
      ctaEn: 'Get Multi-Agent Worktree Guard 50% Off ($7.50) →'
    },
    'mcp-to-skill-proxy': {
      key: 'gumroadMcpToSkillProxyUrl',
      placement: 'ctx_mcp_to_skill_proxy_kit',
      eyebrowZh: '🛡️ 限時 5 折（碼 LAUNCH50 → $9.50）｜MCP 轉 SKILL.md 瘦身＋Inline Policy Proxy 套件 + 4 堂課',
      eyebrowEn: '🛡️ 50% OFF (Code LAUNCH50 → $9.50) | MCP-to-SKILL.md & Inline Policy Proxy Kit + 4-Module Course',
      titleZh: '40 個 MCP 工具每輪狂吃 48K Token？一鍵轉 SKILL.md + CLI 瘦身 87%，再加 Inline Proxy 硬擋 .env 外洩',
      titleEn: '40 MCP Tools Eating 48K Tokens/Turn? Convert to SKILL.md + CLI (-87% Bloat) & Guard MCP With an Inline Policy Proxy',
      descZh: '3 支零依賴 Python CLI（MCP Schema 轉 SKILL.md + CLI 產生器、stdio JSON-RPC Inline Policy Proxy 攔截與金鑰打碼、CI 資安與 Token 預算門禁）＋攻擊回放實驗室＋4 堂實戰課（原價 $19，碼 LAUNCH50 享 $9.50 買斷）。',
      descEn: '3 zero-dep Python CLIs (MCP-to-SKILL.md + CLI converter, stdio JSON-RPC inline policy proxy with Allow/Block/Redact, CI security & token-budget gate) + replayable attack lab + 4-module mini-course ($19 → $9.50 w/ LAUNCH50).',
      ctaZh: '限時 5 折入手 MCP 瘦身＋Proxy 套件 ($9.50) →',
      ctaEn: 'Get MCP-to-SKILL & Inline Proxy Kit 50% Off ($9.50) →'
    },
    'sub-vs-byok': {
      key: 'gumroadSubVsByokAuditUrl',
      placement: 'ctx_ai_sub_vs_byok_audit_kit',
      eyebrowZh: '💸 限時 5 折（碼 LAUNCH50 → $9.50）｜AI 開發訂閱 vs. BYOK 損平審計套件 + 4 堂課',
      eyebrowEn: '💸 50% OFF (Code LAUNCH50 → $9.50) | AI Dev Subscription vs. BYOK Break-Even Audit Kit',
      titleZh: '每月疊加訂閱燒掉 $150–$250？5 分鐘算出你的補貼率（Subsidy Ratio）與 BYOK 損平點',
      titleEn: 'Burning $150–$250/mo on Stacked AI Coding Plans? Audit Your Subsidy Ratio & BYOK Break-Even in 5m',
      descZh: '3 支零依賴 Python CLI（重複席位與補貼率審計、Flat-Rate vs. 雙層路由損平模擬、本地 BYOK 預算熔斷帳本）＋月度 CI 門禁＋4 堂實戰迷你課（原價 $19，碼 LAUNCH50 享 $9.50 買斷）。',
      descEn: '3 zero-dep Python CLIs (Subsidy Ratio & seat-overlap auditor, Flat-Rate vs. 90%-cached/DeepSeek-V4 break-even simulator, local BYOK budget circuit breaker) + monthly CI gate + 4-module mini-course ($19 → $9.50 w/ LAUNCH50).',
      ctaZh: '限時 5 折入手訂閱審計套件 ($9.50) →',
      ctaEn: 'Get Sub vs. BYOK Audit Kit 50% Off ($9.50) →'
    },
    'jan2027-migration': {
      key: 'gumroadJan2027MigratorUrl',
      placement: 'ctx_jan2027_sunset_migrator',
      eyebrowZh: '🚨 限時 5 折（碼 LAUNCH50 → $9.50）｜2027 一月停服＋漲價斷崖遷移套件 + 4 堂課',
      eyebrowEn: '🚨 50% OFF (Code LAUNCH50 → $9.50) | Jan 2027 LLM Sunset & Price-Cliff Migration Kit',
      titleZh: '1/1 Gemini Flash 翻倍漲價、1/14 GPT-4o / 4.1 永久停服：5 秒掃出全專案地雷與外洩 API Key',
      titleEn: 'Jan 1 Gemini 2x Cliff + Jan 14 GPT-4o/4.1 Shutdown: Audit Every Repo & Leaked Trace Key in 5s',
      descZh: '3 支零依賴 Python CLI（停服模型＋明文 Key 掃描、1/12 1.25x 快取損平試算、Shadow 切換驗證）＋GitHub Actions 門禁＋4 堂實戰迷你課（原價 $19，碼 LAUNCH50 享 $9.50 買斷）。',
      descEn: '3 zero-dep Python CLIs (EOL model + leaked trace key scanner, Jan 12 1.25x cache break-even math, shadow cutover validator) + GitHub Actions PR gate + 4-module mini-course ($19 → $9.50 w/ LAUNCH50).',
      ctaZh: '限時 5 折入手遷移套件 ($9.50) →',
      ctaEn: 'Get Migration Kit 50% Off ($9.50) →'
    },
    'meeting-podcast-summarizer': {
      key: 'gumroadJan2027MigratorUrl',
      placement: 'ctx_meeting_jan2027_migrator',
      eyebrowZh: '🚨 2027/1/14 停服預警（碼 LAUNCH50 → $9.50）｜舊版語音/模型遷移套件 + 4 堂課',
      eyebrowEn: '🚨 Jan 14, 2027 EOL Alert (Code LAUNCH50 → $9.50) | LLM & Audio Sunset Migration Kit',
      titleZh: '還在跑 gpt-4o-mini、tts-1 或 Gemini 3.8 Flash？一月停服與 2 倍漲價前 5 秒掃描遷移',
      titleEn: 'Still Running gpt-4o-mini, tts-1, or Gemini 3.8 Flash? Audit & Migrate Before Jan 2027',
      descZh: '零依賴 Python 專案掃描器＋1.25x 快取寫入損平計算機＋Shadow 切換驗收腳本＋4 堂實戰課，避開 1/1 帳單翻倍與 1/14 404 停機（$19 → $9.50）。',
      descEn: 'Zero-dep Python repo scanner + Jan 12 1.25x cache break-even CLI + shadow parity harness + 4-module mini-course to avoid Jan 1 2x bills & Jan 14 404 outages ($19 → $9.50).',
      ctaZh: '入手 2027 遷移套件 ($9.50) →',
      ctaEn: 'Get Jan 2027 Migration Kit ($9.50) →'
    },
    finops: {
      key: 'gumroadUpsellUrl',
      placement: 'ctx_finops_kit',
      eyebrowZh: '2026 LLM FinOps 省錢工具包',
      eyebrowEn: '2026 LLM FinOps & Cost-Cutting Kit',
      titleZh: '想直接把 OpenAI / Claude / Gemini API 帳單砍掉 60%–85%？',
      titleEn: 'Slash Your OpenAI, Claude & Gemini API Bills by 60%–85%',
      descZh: '內含 2026 實戰省錢手冊、即插即用多模型省錢路由器程式碼 (Node.js) 與月度 FinOps 預算追蹤 CSV（$15 買斷，7 天不滿意退費）。',
      descEn: 'Includes the 2026 LLM Cost-Cutting Playbook, drop-in multi-model router code (Node.js) & monthly FinOps COGS tracker CSV ($15 one-time, 7-day refund).',
      ctaZh: '入手 LLM FinOps 省錢包 ($15) →',
      ctaEn: 'Get LLM FinOps Kit ($15) →'
    }
  };
  const offer = offers[context] || offers.finops;
  const primaryUrl = buildGumroadUrl(config, offer.placement, offer.key);
  const vaultUrl = config.monetization?.gumroadVaultUrl
    ? buildGumroadUrl(config, `${offer.placement}_vault`, 'gumroadVaultUrl')
    : '';
  return `
    <section class="upsell-banner">
      <div>
        <div class="eyebrow">${isZh ? offer.eyebrowZh : offer.eyebrowEn}</div>
        <h3 style="margin:0 0 4px">${isZh ? offer.titleZh : offer.titleEn}</h3>
        <p style="margin:0;color:var(--text-muted);font-size:0.9rem">
          ${isZh ? offer.descZh : offer.descEn}
        </p>
      </div>
      <div class="upsell-actions">
        <a class="btn btn-success" href="${esc(primaryUrl)}" target="_blank" rel="noopener">${isZh ? offer.ctaZh : offer.ctaEn}</a>
        ${vaultUrl ? `<a class="btn btn-outline" href="${esc(vaultUrl)}" target="_blank" rel="noopener">${isZh ? '或 $49 一次打包全部工具包（省 $59）' : 'Or Get All Kits in $49 Vault (Save $59)'}</a>` : ''}
      </div>
    </section>`;
}

export function renderLayout({
  config,
  models,
  lang,
  title,
  description,
  relPath,
  altPath,
  rootPrefix,
  bodyAttrs = '',
  jsonLd = [],
  noindex = false,
  content
}) {
  const isZh = lang === 'zh';
  const htmlLang = isZh ? 'zh-Hant' : 'en';
  const canonicalUrl = `${config.baseUrl}/${relPath}`.replace(/\/index\.html$/, '/').replace(/([^:]\/)\/+/g, '$1');
  const enUrl = isZh
    ? `${config.baseUrl}/${altPath}`.replace(/\/index\.html$/, '/').replace(/([^:]\/)\/+/g, '$1')
    : canonicalUrl;
  const zhUrl = isZh
    ? canonicalUrl
    : `${config.baseUrl}/${altPath}`.replace(/\/index\.html$/, '/').replace(/([^:]\/)\/+/g, '$1');

  const homeHref = isZh ? `${rootPrefix}zh-tw/` : `${rootPrefix}`;
  const tcHref = isZh ? `${rootPrefix}zh-tw/token-counter/` : `${rootPrefix}token-counter/`;
  const langSwitchHref = `${rootPrefix}${altPath.replace(/index\.html$/, '')}`;

  const pub = config.monetization?.adsensePublisherId;
  const ga4 = config.monetization?.ga4MeasurementId;
  const gsc = config.googleSiteVerification;

  const gscHead = gsc
    ? `<meta name="google-site-verification" content="${esc(gsc)}" />`
    : '';
  const adsenseHead = pub
    ? `<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=${esc(pub)}" crossorigin="anonymous"></script>`
    : '';
  const ga4Head = ga4
    ? `<script async src="https://www.googletagmanager.com/gtag/js?id=${esc(ga4)}"></script>
       <script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag('js',new Date());gtag('config','${esc(ga4)}');</script>`
    : '';

  const ldScripts = jsonLd
    .map(obj => `<script type="application/ld+json">${JSON.stringify(obj)}</script>`)
    .join('\n  ');

  const compactModels = models.map(m => ({
    slug: m.slug,
    name: m.name,
    provider: m.provider,
    tier: m.tier,
    inputPer1M: m.inputPer1M,
    cachedInputPer1M: m.cachedInputPer1M,
    outputPer1M: m.outputPer1M,
    contextWindow: m.contextWindow,
    batchDiscount: m.batchDiscount
  }));

  return `<!DOCTYPE html>
<html lang="${htmlLang}" data-theme="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>${esc(title)}</title>
  <meta name="description" content="${esc(description)}" />
  ${noindex ? '<meta name="robots" content="noindex, follow" />' : ''}
  <link rel="canonical" href="${esc(canonicalUrl)}" />
  <link rel="alternate" hreflang="en" href="${esc(enUrl)}" />
  <link rel="alternate" hreflang="zh-Hant" href="${esc(zhUrl)}" />
  <link rel="alternate" hreflang="x-default" href="${esc(enUrl)}" />
  <meta property="og:type" content="website" />
  <meta property="og:title" content="${esc(title)}" />
  <meta property="og:description" content="${esc(description)}" />
  <meta property="og:url" content="${esc(canonicalUrl)}" />
  <meta property="og:site_name" content="${esc(config.siteName)}" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="${esc(title)}" />
  <meta name="twitter:description" content="${esc(description)}" />
  <link rel="stylesheet" href="${rootPrefix}assets/style.css" />
  ${gscHead}
  ${adsenseHead}
  ${ga4Head}
  ${ldScripts}
</head>
<body ${bodyAttrs}>
  <header class="site-header">
    <div class="container header-inner">
      <a class="brand" href="${homeHref}">
        <span class="brand-dot"></span>
        <span>${esc(config.siteName)}</span>
      </a>
      <nav class="nav-links">
        <a href="${homeHref}">${isZh ? 'API 費用計算機' : 'Pricing Calculator'}</a>
        <a href="${homeHref}#models">${isZh ? '全部模型' : 'All Models'}</a>
        <a href="${homeHref}#comparisons">${isZh ? '熱門對決' : 'Comparisons'}</a>
        <a href="${homeHref}#use-cases">${isZh ? '情境試算' : 'Use Cases'}</a>
        <a href="${tcHref}">${isZh ? 'Token 計數器' : 'Token Counter'}</a>
      </nav>
      <div class="header-controls">
        <a class="pill-cta" href="${esc(buildGumroadUrl(config, 'header_pill'))}" target="_blank" rel="noopener">${isZh ? '⚡ API 省錢包 ($15)' : '⚡ FinOps Kit ($15)'}</a>
        <button id="currencyToggle" class="pill-btn" type="button">💱 USD ($)</button>
        <button id="themeToggle" class="pill-btn" type="button">☀️ Light</button>
        <a class="pill-btn" href="${langSwitchHref}">${isZh ? 'English' : '繁體中文'}</a>
      </div>
    </div>
  </header>

  <main class="container">
    ${renderAdSlot(config, 'topBanner')}
    ${content}
    ${renderAdSlot(config, 'bottomBanner')}
  </main>

  <footer class="site-footer">
    <div class="container footer-grid">
      <div>
        <strong>${esc(config.siteName)}</strong> — ${isZh ? '2026 AI LLM API 費用計算機與比價實驗室' : '2026 AI LLM API Pricing Calculator & Cost Optimizer'}
        <div style="margin-top:4px">${isZh ? `費率更新日期：${config.lastUpdated}（單位：美元 / 百萬 tokens）` : `Pricing updated: ${config.lastUpdated} (USD per 1M tokens)`}</div>
      </div>
      <div style="display:flex;gap:16px;flex-wrap:wrap">
        <a href="${homeHref}">${isZh ? '首頁' : 'Home'}</a>
        <a href="${tcHref}">${isZh ? '免費 Token 計數器' : 'Token Counter'}</a>
        <a href="${isZh ? `${rootPrefix}zh-tw/about/` : `${rootPrefix}about/`}">${isZh ? '關於我們' : 'About'}</a>
        <a href="${isZh ? `${rootPrefix}zh-tw/privacy/` : `${rootPrefix}privacy/`}">${isZh ? '隱私權政策' : 'Privacy Policy'}</a>
        <a href="${isZh ? `${rootPrefix}zh-tw/contact/` : `${rootPrefix}contact/`}">${isZh ? '聯絡我們' : 'Contact'}</a>
        <a href="${rootPrefix}sitemap.xml">Sitemap</a>
        <a href="https://sysadminplaybook.com/" rel="noopener">${isZh ? 'Linux 叢集維運手冊 (Sysadmin Playbook)' : 'Sysadmin Playbook: Linux HA guides'}</a>
      </div>
    </div>
  </footer>

  <div id="tclExportModal" class="tcl-modal-backdrop" role="dialog" aria-modal="true">
    <div class="tcl-modal">
      <button id="tclModalClose" class="tcl-modal-close" type="button" aria-label="Close">×</button>
      <div class="eyebrow">${isZh ? '✅ CSV 報表已下載完成' : '✅ Your CSV Estimate is Ready'}</div>
      <h3 style="margin:6px 0 8px;font-size:1.2rem">${isZh ? '想立刻把這份 API 帳單砍掉 60%–85%？' : 'Want to Cut This API Bill by 60%–85% Today?'}</h3>
      <p style="margin:0 0 16px;color:var(--text-muted);font-size:0.92rem">
        ${isZh
          ? '入手 2026 LLM FinOps 省錢工具包（$15 USD 一次買斷）：內含分層路由省錢程式碼、Prompt Caching 與 Batch API 實戰手冊、以及月度 COGS 預算追蹤表。'
          : 'Grab the 2026 LLM FinOps & Cost-Cutting Kit ($15 one-time): drop-in multi-model router code, Prompt Caching & Batch API playbook, plus monthly COGS tracker CSV.'}
      </p>
      <div style="display:flex;gap:10px;flex-wrap:wrap">
        <a class="btn btn-success" href="${esc(buildGumroadUrl(config, 'csv_export_modal'))}" target="_blank" rel="noopener" style="flex:1">${isZh ? '前往 Gumroad 入手 ($15) →' : 'Get FinOps Kit on Gumroad ($15) →'}</a>
        <button id="tclModalLater" class="btn btn-outline" type="button">${isZh ? '先不用' : 'Maybe Later'}</button>
      </div>
    </div>
  </div>

  <script>
    window.TCL_CONFIG = ${JSON.stringify({ usdToTwd: config.usdToTwd, lang, rootPrefix, gumroadUrl: buildGumroadUrl(config, 'csv_file') })};
    window.TCL_MODELS = ${JSON.stringify(compactModels)};
  </script>
  <script src="${rootPrefix}assets/app.js"></script>
</body>
</html>`;
}

export function renderCalculatorWidget({ config, lang, models, defaults = {}, selectedSlug = null, showModelSelect = true }) {
  const isZh = lang === 'zh';
  const inVal = defaults.inputTokens ?? 2500;
  const outVal = defaults.outputTokens ?? 600;
  const reqVal = defaults.requestsPerMonth ?? 10000;
  const cacheVal = defaults.cacheHitPct ?? 40;
  const batchChecked = defaults.batch ? 'checked' : '';

  return `
    <section class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:16px">
        <h2 style="margin:0">${isZh ? '🧮 即時 API 費用試算器' : '🧮 Live LLM API Cost Calculator'}</h2>
        <button id="exportCsvBtn" class="btn btn-outline" type="button">${isZh ? '⬇️ 匯出全部比價 CSV' : '⬇️ Export Comparison CSV'}</button>
      </div>
      <div class="calc-grid">
        <div>
          ${showModelSelect ? `
            <div class="control-group">
              <label class="control-label" for="primaryModelSelect">${isZh ? '主要試算模型' : 'Primary Model'}</label>
              <select id="primaryModelSelect">
                ${models.map(m => `<option value="${esc(m.slug)}" ${m.slug === selectedSlug ? 'selected' : ''}>${esc(m.name)} (${esc(m.provider)}) — $${m.inputPer1M}/$${m.outputPer1M}</option>`).join('')}
              </select>
            </div>
          ` : ''}
          <div class="control-group">
            <div class="control-label">
              <label for="inTokens">${isZh ? '每次請求輸入 Tokens (Input)' : 'Input Tokens / Request'}</label>
              <span class="control-value" id="inTokensVal">${inVal.toLocaleString()}</span>
            </div>
            <input id="inTokens" type="range" min="100" max="50000" step="100" value="${inVal}" />
          </div>
          <div class="control-group">
            <div class="control-label">
              <label for="outTokens">${isZh ? '每次請求輸出 Tokens (Output)' : 'Output Tokens / Request'}</label>
              <span class="control-value" id="outTokensVal">${outVal.toLocaleString()}</span>
            </div>
            <input id="outTokens" type="range" min="50" max="15000" step="50" value="${outVal}" />
          </div>
          <div class="control-group">
            <div class="control-label">
              <label for="reqPerMonth">${isZh ? '每月請求次數 (Requests / Month)' : 'Monthly Requests'}</label>
              <span class="control-value" id="reqPerMonthVal">${reqVal.toLocaleString()}</span>
            </div>
            <input id="reqPerMonth" type="range" min="100" max="200000" step="100" value="${reqVal}" />
          </div>
          <div class="control-group">
            <div class="control-label">
              <label for="cachePct">${isZh ? 'Prompt Caching 快取命中率' : 'Prompt Cache Hit Rate'}</label>
              <span class="control-value" id="cachePctVal">${cacheVal}%</span>
            </div>
            <input id="cachePct" type="range" min="0" max="95" step="5" value="${cacheVal}" />
          </div>
          <label class="toggle-row">
            <input id="batchToggle" type="checkbox" ${batchChecked} />
            <span>${isZh ? '啟用 Batch API 批次模式（輸入與輸出享 50% 折扣）' : 'Enable Batch API Mode (50% discount on async jobs)'}</span>
          </label>
        </div>

        <div class="grid-2">
          <div class="kpi-box highlight">
            <div class="kpi-label">${isZh ? '預估每月費用' : 'Estimated Monthly Cost'}</div>
            <div class="kpi-value" id="kpiMonthly">$0.00</div>
            <div class="kpi-sub">${isZh ? '依上方設定即時計算' : 'Live estimate with caching'}</div>
          </div>
          <div class="kpi-box">
            <div class="kpi-label">${isZh ? '預估年度總花費' : 'Estimated Annual Cost'}</div>
            <div class="kpi-value" id="kpiAnnual">$0.00</div>
            <div class="kpi-sub">${isZh ? '12 個月累積預算' : '12-month projected spend'}</div>
          </div>
          <div class="kpi-box">
            <div class="kpi-label">${isZh ? '單次請求平均成本' : 'Cost per Request'}</div>
            <div class="kpi-value" id="kpiPerReq">$0.00</div>
            <div class="kpi-sub">${isZh ? '方便估算產品單位經濟' : 'Unit economics per API call'}</div>
          </div>
          <div class="kpi-box savings">
            <div class="kpi-label">${isZh ? '快取＋批次每月省下' : 'Monthly Optimization Savings'}</div>
            <div class="kpi-value" id="kpiSavings">$0.00</div>
            <div class="kpi-sub">${isZh ? '對比無快取標準費率' : 'Saved vs. uncached standard rate'}</div>
          </div>
          <div class="calc-gumroad-cta">
            <span id="calcGumroadText">
              ${isZh ? '💡 <strong>直接把這筆 API 帳單砍掉 60%–85%</strong> — $15 LLM FinOps 省錢工具包' : '💡 <strong>Cut this API bill by 60%–85%</strong> — $15 LLM FinOps Cost-Cutting Kit'}
            </span>
            <a class="btn btn-success" style="padding:7px 13px;font-size:0.83rem" href="${esc(buildGumroadUrl(config, 'calculator_kpi'))}" target="_blank" rel="noopener">${isZh ? '入手省錢包 ($15) →' : 'Get FinOps Kit ($15) →'}</a>
          </div>
        </div>
      </div>
    </section>`;
}

export function renderComparisonTable({ lang, models }) {
  const isZh = lang === 'zh';
  const providers = [...new Set(models.map(m => m.provider))];
  return `
    <section class="card" id="models">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;margin-bottom:14px">
        <h2 style="margin:0">${isZh ? '📊 19 款主流 AI 模型即時比價總表' : '📊 Live Cost Comparison Across All 19 AI Models'}</h2>
        <select id="providerFilter" style="width:auto;min-width:170px">
          <option value="ALL">${isZh ? '所有廠商 (全部)' : 'All Providers'}</option>
          ${providers.map(p => `<option value="${esc(p)}">${esc(p)}</option>`).join('')}
        </select>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th data-sort="name">${isZh ? '模型 ↕' : 'Model ↕'}</th>
              <th>${isZh ? '廠商' : 'Provider'}</th>
              <th>${isZh ? '等級' : 'Tier'}</th>
              <th data-sort="input">${isZh ? '輸入 / 1M ↕' : 'Input / 1M ↕'}</th>
              <th data-sort="output">${isZh ? '輸出 / 1M ↕' : 'Output / 1M ↕'}</th>
              <th>${isZh ? '上下文' : 'Context'}</th>
              <th data-sort="monthly">${isZh ? '預估月費 ↕' : 'Est. Monthly ↕'}</th>
              <th>${isZh ? '預估年費' : 'Est. Annual'}</th>
            </tr>
          </thead>
          <tbody id="modelTableBody"></tbody>
        </table>
      </div>
    </section>`;
}
