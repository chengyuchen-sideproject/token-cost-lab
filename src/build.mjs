import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  renderLayout,
  renderCalculatorWidget,
  renderComparisonTable,
  renderAffiliates,
  renderUpsellBanner,
  renderAdSlot
} from './templates.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const OUT = path.join(ROOT, 'docs');

const config = JSON.parse(fs.readFileSync(path.join(ROOT, 'data/site-config.json'), 'utf8'));
const models = JSON.parse(fs.readFileSync(path.join(ROOT, 'data/models.json'), 'utf8'));
const useCases = JSON.parse(fs.readFileSync(path.join(ROOT, 'data/use-cases.json'), 'utf8'));

const modelMap = new Map(models.map(m => [m.slug, m]));

// 32 high-search-volume head-to-head model pairs
const comparisonPairs = [
  ['claude-sonnet-5-5', 'gpt-6-2-sol'],
  ['claude-sonnet-5-5', 'gemini-3-1-pro'],
  ['claude-sonnet-5-5', 'deepseek-v4-pro'],
  ['claude-sonnet-5-5', 'grok-4-7'],
  ['claude-sonnet-5-5', 'claude-opus-5-5'],
  ['claude-sonnet-5-5', 'mistral-large-4'],
  ['gpt-6-2-sol', 'gemini-3-1-pro'],
  ['gpt-6-2-sol', 'deepseek-v4-pro'],
  ['gpt-6-2-sol', 'grok-4-7'],
  ['gpt-6-2-sol', 'gpt-6-luna'],
  ['gpt-6-2-astra', 'claude-opus-5-5'],
  ['gpt-6-2-astra', 'gemini-4-argon'],
  ['gpt-6-2-astra', 'claude-fable-5-2'],
  ['gpt-6-2-astra', 'deepseek-v4-pro'],
  ['claude-opus-5-5', 'gemini-4-argon'],
  ['claude-opus-5-5', 'grok-4-7'],
  ['claude-haiku-5-5', 'gpt-6-luna'],
  ['claude-haiku-5-5', 'gemini-3-5-flash-lite'],
  ['claude-haiku-5-5', 'deepseek-v4-1-flash'],
  ['claude-haiku-5-5', 'llama-4-scout'],
  ['gpt-6-luna', 'gemini-3-5-flash-lite'],
  ['gpt-6-luna', 'deepseek-v4-1-flash'],
  ['gpt-6-luna', 'llama-4-maverick'],
  ['gpt-6-luna', 'mistral-small-4'],
  ['gemini-3-8-flash', 'deepseek-v4-pro'],
  ['gemini-3-8-flash', 'mistral-large-4'],
  ['gemini-3-8-flash', 'llama-4-maverick'],
  ['gemini-3-1-pro', 'grok-4-7'],
  ['deepseek-v4-pro', 'llama-4-maverick'],
  ['deepseek-v4-pro', 'mistral-large-4'],
  ['grok-4-7', 'grok-4-3'],
  ['llama-4-maverick', 'llama-4-scout']
];

function ensureDir(dir) {
  fs.mkdirSync(dir, { recursive: true });
}

function writePage(relPath, html) {
  const fullPath = path.join(OUT, relPath);
  ensureDir(path.dirname(fullPath));
  fs.writeFileSync(fullPath, html, 'utf8');
}

function fmtUsd(n) {
  if (n < 0.01) return `$${n.toFixed(4)}`;
  if (n < 1) return `$${n.toFixed(3)}`;
  return `$${n.toFixed(2)}`;
}

function calcScenario(m, inTok, outTok, reqs, cachePct = 0) {
  const inM = (inTok * reqs) / 1_000_000;
  const outM = (outTok * reqs) / 1_000_000;
  const cf = cachePct / 100;
  return inM * (1 - cf) * m.inputPer1M + inM * cf * m.cachedInputPer1M + outM * m.outputPer1M;
}

// Clean & copy assets
if (fs.existsSync(OUT)) {
  fs.rmSync(OUT, { recursive: true, force: true });
}
ensureDir(path.join(OUT, 'assets'));
fs.copyFileSync(path.join(ROOT, 'src/assets/style.css'), path.join(OUT, 'assets/style.css'));
fs.copyFileSync(path.join(ROOT, 'src/assets/app.js'), path.join(OUT, 'assets/app.js'));
fs.writeFileSync(path.join(OUT, '.nojekyll'), '', 'utf8');
if (config.customDomain) {
  fs.writeFileSync(path.join(OUT, 'CNAME'), `${config.customDomain}\n`, 'utf8');
}
if (config.monetization?.adsensePublisherId) {
  const pubId = config.monetization.adsensePublisherId.replace(/^ca-/, '');
  fs.writeFileSync(path.join(OUT, 'ads.txt'), `google.com, ${pubId}, DIRECT, f08c47fec0942fa0\n`, 'utf8');
}
const CREATOR_SITE = path.join(ROOT, 'creator-site');
if (fs.existsSync(CREATOR_SITE)) {
  fs.cpSync(CREATOR_SITE, path.join(OUT, 'creator-100usd'), { recursive: true });
}

const sitemapEntries = [];
function registerRoute(enRel, zhRel, priority = '0.8') {
  const toUrl = rel => `${config.baseUrl}/${rel}`.replace(/\/index\.html$/, '/').replace(/([^:]\/)\/+/g, '$1');
  sitemapEntries.push({ en: toUrl(enRel), zh: toUrl(zhRel), priority });
}

// 1. HUB PAGES (EN + ZH-TW)
for (const lang of ['en', 'zh']) {
  const isZh = lang === 'zh';
  const relPath = isZh ? 'zh-tw/index.html' : 'index.html';
  const altPath = isZh ? 'index.html' : 'zh-tw/index.html';
  const rootPrefix = isZh ? '../' : './';
  const linkBase = isZh ? './' : './';

  const title = isZh
    ? 'AI API 費用計算機 (2026) — GPT-6、Claude 5.5、Gemini 4、DeepSeek 即時比價 | TokenCostLab'
    : 'LLM API Pricing Calculator (2026) — Compare OpenAI, Claude, Gemini & DeepSeek | TokenCostLab';
  const description = isZh
    ? '免費 2026 AI LLM API 費用試算與比價工具。一次比較 OpenAI GPT-6、Claude 5.5、Gemini 4、DeepSeek V4、Grok 4 與 Llama 4 的輸入、輸出、快取與批次 API 月費。'
    : 'Free 2026 LLM API pricing calculator. Instantly compare monthly token costs, prompt caching savings, and Batch API rates across 19 models from OpenAI, Anthropic, Google, DeepSeek, xAI, Meta & Mistral.';

  const content = `
    <section class="hero">
      <div class="eyebrow">${isZh ? '2026 最新 AI API 費率庫 • 免費即時試算' : 'Updated 2026 Pricing Database • Free FinOps Tool'}</div>
      <h1>${isZh ? 'AI LLM API 費用計算機與全模型即時比價' : 'AI LLM API Pricing Calculator & Cost Optimizer'}</h1>
      <p class="subtitle">
        ${isZh
          ? '輸入你的每月請求數、Token 用量與 Prompt Caching 命中率，一秒算出 OpenAI、Anthropic Claude、Google Gemini、DeepSeek、Grok、Llama 4 與 Mistral 的真實月帳單。'
          : 'Simulate monthly API spend across 19 leading models with prompt caching, Batch API 50% discounts, and instant USD/TWD conversion.'}
      </p>
    </section>

    ${renderCalculatorWidget({ config, lang, models, selectedSlug: 'claude-sonnet-5-5' })}
    ${renderComparisonTable({ lang, models })}
    ${renderAdSlot(config, 'midContent')}
    ${renderAffiliates(config, lang)}

    <section class="card" id="comparisons">
      <h2>${isZh ? '⚔️ 熱門 AI 模型 API 費用對決' : '⚔️ Popular Head-to-Head Model Cost Comparisons'}</h2>
      <div class="chip-list">
        ${comparisonPairs.map(([a, b]) => {
          const mA = modelMap.get(a);
          const mB = modelMap.get(b);
          return `<a class="chip" href="${linkBase}compare/${a}-vs-${b}/">${mA.name} vs ${mB.name}</a>`;
        }).join('')}
      </div>
    </section>

    <section class="card" id="use-cases">
      <h2>${isZh ? '🚀 依真實商業情境試算 API 預算' : '🚀 Estimate Costs by Real-World AI Use Case'}</h2>
      <div class="grid-2">
        ${useCases.map(uc => `
          <a class="aff-card" href="${linkBase}use-cases/${uc.slug}/" style="color:inherit;text-decoration:none">
            <div>
              <div class="aff-badge">${uc.requestsPerMonth.toLocaleString()} ${isZh ? '次請求/月' : 'req/mo'} • ${uc.cacheHitPct}% ${isZh ? '快取' : 'cache'}</div>
              <h3 style="margin-top:4px;color:var(--accent)">${isZh ? uc.titleZh : uc.titleEn}</h3>
              <p class="aff-desc">${isZh ? uc.descZh : uc.descEn}</p>
            </div>
          </a>
        `).join('')}
      </div>
    </section>

    ${renderUpsellBanner(config, lang, 'mcp-to-skill-proxy')}

    ${renderUpsellBanner(config, lang, 'sub-vs-byok')}

    <section class="card">
      <h2>${isZh ? '❓ 常見問題 (FAQ)' : '❓ Frequently Asked Questions'}</h2>
      <details>
        <summary>${isZh ? '100 萬個 Token 大約等於多少英文單字或中文字？' : 'How many words or characters is 1 million tokens?'}</summary>
        <p>${isZh ? '在英文中，100 萬個 tokens 大約等於 75 萬個英文單字；在繁體中文中，每個中文字通常佔約 1.3–1.6 個 tokens，因此 100 萬個 tokens 約等於 65 萬個中文字。你可以使用我們的免費 Token 計數器直接貼上文字精算。' : 'In English, 1 million tokens is roughly 750,000 words (~4 characters per token). For Traditional Chinese and Japanese, each character averages ~1.3–1.6 tokens. Use our free Token Counter tool to measure your exact prompt.'}</p>
      </details>
      <details>
        <summary>${isZh ? 'Prompt Caching 與 Batch API 最多能省下多少錢？' : 'How much can Prompt Caching and Batch API save?'}</summary>
        <p>${isZh ? 'Anthropic Claude 與 DeepSeek 的快取讀取最高可省 90%–96% 輸入費用；若任務不需要即時回覆（例如大量翻譯或夜間報表），改用 Batch API 可再直接打 5 折。' : 'Prompt caching cuts repeated system prompt and RAG context input costs by 75%–96% (especially on Claude and DeepSeek). Combining caching with async Batch APIs (50% off) routinely slashes monthly bills by 60%–85%.'}</p>
      </details>
      <details>
        <summary>${isZh ? '獨立開發者或中小企業該如何挑選最省錢的模型？' : 'Which LLM API gives the best ROI for indie hackers and SaaS startups?'}</summary>
        <p>${isZh ? '最推薦「分層路由策略」：80% 的簡單分類、抽取與客服交給 GPT-6 Luna、Claude Haiku 5.5 或 DeepSeek V4.1-Flash，剩下 20% 複雜推理才交給 Claude Sonnet 5.5 或 Gemini 3.1 Pro。' : 'Use tiered routing: send 80% of routine extraction, classification, and support queries to budget models like GPT-6 Luna, Claude Haiku 5.5, or Llama 4 Maverick, and reserve mid-tier/flagship models only for complex reasoning.'}</p>
      </details>
    </section>
  `;

  const jsonLd = [
    {
      '@context': 'https://schema.org',
      '@type': 'WebApplication',
      name: config.siteName,
      url: `${config.baseUrl}/${isZh ? 'zh-tw/' : ''}`,
      applicationCategory: 'DeveloperApplication',
      operatingSystem: 'All',
      offers: { '@type': 'Offer', price: '0', priceCurrency: 'USD' }
    }
  ];

  writePage(relPath, renderLayout({
    config, models, lang, title, description, relPath, altPath, rootPrefix, jsonLd, content
  }));
}
registerRoute('index.html', 'zh-tw/index.html', '1.0');

// 2. INDIVIDUAL MODEL PAGES (19 x 2 = 38 pages)
for (const m of models) {
  const enRel = `models/${m.slug}/index.html`;
  const zhRel = `zh-tw/models/${m.slug}/index.html`;
  registerRoute(enRel, zhRel, '0.9');

  const relatedComparisons = comparisonPairs.filter(([a, b]) => a === m.slug || b === m.slug).slice(0, 6);
  const cheaperPeers = models
    .filter(x => x.slug !== m.slug && (x.inputPer1M + x.outputPer1M) < (m.inputPer1M + m.outputPer1M))
    .slice(0, 4);

  for (const lang of ['en', 'zh']) {
    const isZh = lang === 'zh';
    const relPath = isZh ? zhRel : enRel;
    const altPath = isZh ? enRel : zhRel;
    const rootPrefix = isZh ? '../../../' : '../../';
    const basePrefix = isZh ? '../../' : '../../';
    const homeHref = isZh ? `${rootPrefix}zh-tw/` : rootPrefix;

    const title = isZh
      ? `${m.name} API 費用計算機 (2026) — 輸入 $${m.inputPer1M} / 輸出 $${m.outputPer1M} | ${config.siteName}`
      : `${m.name} API Pricing Calculator (2026) — $${m.inputPer1M}/$${m.outputPer1M} per 1M Tokens | ${config.siteName}`;
    const description = isZh
      ? `精算 ${m.provider} ${m.name} API 每月 token 費用。輸入 $${m.inputPer1M}/1M、快取 $${m.cachedInputPer1M}/1M、輸出 $${m.outputPer1M}/1M，支援 ${m.contextWindow} 上下文與 Batch 5 折試算。`
      : `Calculate ${m.provider} ${m.name} API costs instantly. Input $${m.inputPer1M}/1M, cached input $${m.cachedInputPer1M}/1M, output $${m.outputPer1M}/1M (${m.contextWindow} context).`;

    const s1 = calcScenario(m, 1500, 400, 10000, 50);
    const s2 = calcScenario(m, 4000, 800, 50000, 60);
    const s3 = calcScenario(m, 10000, 1500, 100000, 70);

    const faqLd = {
      '@context': 'https://schema.org',
      '@type': 'FAQPage',
      mainEntity: [
        {
          '@type': 'Question',
          name: isZh ? `${m.name} 的 API 定價是多少？` : `How much does the ${m.name} API cost?`,
          acceptedAnswer: {
            '@type': 'Answer',
            text: isZh
              ? `${m.name} 每百萬 tokens 輸入費用為 $${m.inputPer1M} USD，快取輸入為 $${m.cachedInputPer1M} USD，輸出費用為 $${m.outputPer1M} USD，支援 ${m.contextWindow} 上下文視窗。`
              : `${m.name} costs $${m.inputPer1M} per 1M input tokens ($${m.cachedInputPer1M} cached) and $${m.outputPer1M} per 1M output tokens with a ${m.contextWindow} context window.`
          }
        },
        {
          '@type': 'Question',
          name: isZh ? `${m.name} 最適合哪些應用場景？` : `What is ${m.name} best used for?`,
          acceptedAnswer: {
            '@type': 'Answer',
            text: isZh ? m.bestForZh : m.bestForEn
          }
        }
      ]
    };

    const content = `
      <section class="hero">
        <div class="breadcrumb"><a href="${homeHref}">${isZh ? '首頁' : 'Home'}</a> / ${isZh ? '模型費用計算機' : 'Model Calculators'} / ${m.name}</div>
        <div class="eyebrow">${m.provider} • ${m.tier.toUpperCase()} • ${m.contextWindow} Context</div>
        <h1>${isZh ? `${m.name} API 費用計算機 (2026)` : `${m.name} API Pricing Calculator (2026)`}</h1>
        <p class="subtitle">${isZh ? m.summaryZh : m.summaryEn}</p>
      </section>

      <section class="grid-4" style="margin-bottom:22px">
        <div class="kpi-box">
          <div class="kpi-label">${isZh ? '輸入費率 / 1M Tokens' : 'Input / 1M Tokens'}</div>
          <div class="kpi-value">$${m.inputPer1M.toFixed(2)}</div>
        </div>
        <div class="kpi-box savings">
          <div class="kpi-label">${isZh ? '快取輸入 / 1M Tokens' : 'Cached Input / 1M'}</div>
          <div class="kpi-value">$${m.cachedInputPer1M}</div>
        </div>
        <div class="kpi-box">
          <div class="kpi-label">${isZh ? '輸出費率 / 1M Tokens' : 'Output / 1M Tokens'}</div>
          <div class="kpi-value">$${m.outputPer1M.toFixed(2)}</div>
        </div>
        <div class="kpi-box">
          <div class="kpi-label">${isZh ? '上下文視窗' : 'Context Window'}</div>
          <div class="kpi-value">${m.contextWindow}</div>
        </div>
      </section>

      ${renderCalculatorWidget({ config, lang, models, selectedSlug: m.slug, showModelSelect: false })}

      <section class="card">
        <h2>${isZh ? `📌 ${m.name} 常見流量月費速查表` : `📌 ${m.name} Monthly Cost Scenarios`}</h2>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>${isZh ? '規模等級' : 'Traffic Tier'}</th>
                <th>${isZh ? '假設用量' : 'Assumed Usage'}</th>
                <th>${isZh ? '預估月費 (USD)' : 'Est. Monthly (USD)'}</th>
                <th>${isZh ? '預估年費 (USD)' : 'Est. Annual (USD)'}</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>${isZh ? '獨立開發者 / MVP' : 'Indie / MVP'}</strong></td>
                <td>10K req/mo (1.5K in / 400 out, 50% cache)</td>
                <td class="num" style="color:var(--accent)">${fmtUsd(s1)}</td>
                <td class="num">${fmtUsd(s1 * 12)}</td>
              </tr>
              <tr>
                <td><strong>${isZh ? '成長期 SaaS' : 'Growing SaaS'}</strong></td>
                <td>50K req/mo (4K in / 800 out, 60% cache)</td>
                <td class="num" style="color:var(--accent)">${fmtUsd(s2)}</td>
                <td class="num">${fmtUsd(s2 * 12)}</td>
              </tr>
              <tr>
                <td><strong>${isZh ? '高併發商業規模' : 'Production Scale'}</strong></td>
                <td>100K req/mo (10K in / 1.5K out, 70% cache)</td>
                <td class="num" style="color:var(--accent)">${fmtUsd(s3)}</td>
                <td class="num">${fmtUsd(s3 * 12)}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      ${renderAdSlot(config, 'midContent')}
      ${renderAffiliates(config, lang)}

      ${relatedComparisons.length ? `
        <section class="card">
          <h2>${isZh ? `⚔️ ${m.name} 熱門模型比價對決` : `⚔️ Compare ${m.name} vs Other Models`}</h2>
          <div class="chip-list">
            ${relatedComparisons.map(([a, b]) => {
              const mA = modelMap.get(a);
              const mB = modelMap.get(b);
              return `<a class="chip" href="${basePrefix}compare/${a}-vs-${b}/">${mA.name} vs ${mB.name}</a>`;
            }).join('')}
          </div>
        </section>
      ` : ''}

      ${cheaperPeers.length ? `
        <section class="card">
          <h2>${isZh ? `💡 比 ${m.name} 更省錢的替代模型` : `💡 Lower-Cost Alternatives to ${m.name}`}</h2>
          <div class="chip-list">
            ${cheaperPeers.map(p => `<a class="chip" href="${basePrefix}models/${p.slug}/">${p.name} ($${p.inputPer1M}/$${p.outputPer1M})</a>`).join('')}
          </div>
        </section>
      ` : ''}

      ${renderComparisonTable({ lang, models })}
      ${renderUpsellBanner(config, lang, 'jan2027-migration')}
    `;

    writePage(relPath, renderLayout({
      config,
      models,
      lang,
      title,
      description,
      relPath,
      altPath,
      rootPrefix,
      bodyAttrs: `data-model-slug="${m.slug}"`,
      jsonLd: [faqLd],
      content
    }));
  }
}

// 3. HEAD-TO-HEAD COMPARISON PAGES (32 x 2 = 64 pages)
for (const [slugA, slugB] of comparisonPairs) {
  const mA = modelMap.get(slugA);
  const mB = modelMap.get(slugB);
  const pairSlug = `${slugA}-vs-${slugB}`;
  const enRel = `compare/${pairSlug}/index.html`;
  const zhRel = `zh-tw/compare/${pairSlug}/index.html`;
  // Near-identical template pages: kept for visitors, but noindex and left out of the sitemap.

  for (const lang of ['en', 'zh']) {
    const isZh = lang === 'zh';
    const relPath = isZh ? zhRel : enRel;
    const altPath = isZh ? enRel : zhRel;
    const rootPrefix = isZh ? '../../../' : '../../';
    const basePrefix = isZh ? '../../' : '../../';
    const homeHref = isZh ? `${rootPrefix}zh-tw/` : rootPrefix;

    const title = isZh
      ? `${mA.name} vs ${mB.name} API 費用比較 (2026) — 哪個更划算？ | ${config.siteName}`
      : `${mA.name} vs ${mB.name} API Pricing Comparison (2026) — Cost Calculator | ${config.siteName}`;
    const description = isZh
      ? `詳細比較 ${mA.name} ($${mA.inputPer1M}/$${mA.outputPer1M}) 與 ${mB.name} ($${mB.inputPer1M}/$${mB.outputPer1M}) 的 API 費率、快取折扣、上下文視窗與每月實際花費。`
      : `Side-by-side API pricing comparison of ${mA.name} ($${mA.inputPer1M}/$${mA.outputPer1M}) vs ${mB.name} ($${mB.inputPer1M}/$${mB.outputPer1M}). Simulate monthly spend with prompt caching.`;

    const content = `
      <section class="hero">
        <div class="breadcrumb"><a href="${homeHref}">${isZh ? '首頁' : 'Home'}</a> / ${isZh ? '模型比價' : 'Comparisons'} / ${mA.name} vs ${mB.name}</div>
        <div class="eyebrow">${isZh ? '2026 一對一 API 費率對決' : '2026 Head-to-Head API Cost Breakdown'}</div>
        <h1>${isZh ? `${mA.name} vs ${mB.name}：API 費用完整比較` : `${mA.name} vs ${mB.name} API Pricing Comparison`}</h1>
        <p class="subtitle">
          ${isZh
            ? `拖動下方滑桿模擬你的實際業務流量，立刻看出 ${mA.name} 與 ${mB.name} 每月價差多少。`
            : `Adjust your token volume and cache hit rate below to see exact monthly and annual cost differences between ${mA.name} and ${mB.name}.`}
        </p>
      </section>

      <section class="card">
        <div style="text-align:center;margin-bottom:16px">
          <span class="badge badge-winner" id="cmpWinnerText" style="font-size:0.95rem;padding:6px 14px">...</span>
        </div>
        <div class="grid-2">
          <div class="kpi-box highlight">
            <div class="kpi-label">${mA.name} (${mA.provider})</div>
            <div class="kpi-value" id="cmpCostA">$0.00</div>
            <div class="kpi-sub">${isZh ? '預估年費：' : 'Annual: '}<strong id="cmpAnnualA">$0.00</strong> • In $${mA.inputPer1M} / Out $${mA.outputPer1M}</div>
          </div>
          <div class="kpi-box highlight">
            <div class="kpi-label">${mB.name} (${mB.provider})</div>
            <div class="kpi-value" id="cmpCostB">$0.00</div>
            <div class="kpi-sub">${isZh ? '預估年費：' : 'Annual: '}<strong id="cmpAnnualB">$0.00</strong> • In $${mB.inputPer1M} / Out $${mB.outputPer1M}</div>
          </div>
        </div>
      </section>

      ${renderCalculatorWidget({ config, lang, models, selectedSlug: mA.slug, showModelSelect: false })}

      <section class="card">
        <h2>${isZh ? '📋 規格與費率逐項對照表' : '📋 Side-by-Side Specs & Pricing Table'}</h2>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>${isZh ? '項目' : 'Metric'}</th>
                <th><a href="${basePrefix}models/${mA.slug}/">${mA.name}</a></th>
                <th><a href="${basePrefix}models/${mB.slug}/">${mB.name}</a></th>
              </tr>
            </thead>
            <tbody>
              <tr><td>${isZh ? '廠商' : 'Provider'}</td><td>${mA.provider}</td><td>${mB.provider}</td></tr>
              <tr><td>${isZh ? '輸入費率 / 1M Tokens' : 'Input / 1M Tokens'}</td><td class="num">$${mA.inputPer1M.toFixed(2)}</td><td class="num">$${mB.inputPer1M.toFixed(2)}</td></tr>
              <tr><td>${isZh ? '快取輸入 / 1M Tokens' : 'Cached Input / 1M'}</td><td class="num">$${mA.cachedInputPer1M}</td><td class="num">$${mB.cachedInputPer1M}</td></tr>
              <tr><td>${isZh ? '輸出費率 / 1M Tokens' : 'Output / 1M Tokens'}</td><td class="num">$${mA.outputPer1M.toFixed(2)}</td><td class="num">$${mB.outputPer1M.toFixed(2)}</td></tr>
              <tr><td>${isZh ? '上下文視窗' : 'Context Window'}</td><td class="num">${mA.contextWindow}</td><td class="num">${mB.contextWindow}</td></tr>
              <tr><td>${isZh ? '最適合場景' : 'Best For'}</td><td>${isZh ? mA.bestForZh : mA.bestForEn}</td><td>${isZh ? mB.bestForZh : mB.bestForEn}</td></tr>
            </tbody>
          </table>
        </div>
      </section>

      ${renderAdSlot(config, 'midContent')}
      ${renderAffiliates(config, lang)}

      <section class="card">
        <h2>${isZh ? '🔗 更多熱門對決' : '🔗 More Popular Comparisons'}</h2>
        <div class="chip-list">
          ${comparisonPairs.filter(([a, b]) => `${a}-vs-${b}` !== pairSlug).slice(0, 10).map(([a, b]) => {
            const x = modelMap.get(a);
            const y = modelMap.get(b);
            return `<a class="chip" href="${basePrefix}compare/${a}-vs-${b}/">${x.name} vs ${y.name}</a>`;
          }).join('')}
        </div>
      </section>

      ${renderUpsellBanner(config, lang, 'jan2027-migration')}
    `;

    writePage(relPath, renderLayout({
      config,
      models,
      lang,
      title,
      description,
      relPath,
      noindex: true,
      altPath,
      rootPrefix,
      bodyAttrs: `data-model-slug="${mA.slug}" data-compare-a="${mA.slug}" data-compare-b="${mB.slug}"`,
      content
    }));
  }
}

// 4. USE-CASE COST ESTIMATOR PAGES (8 x 2 = 16 pages)
for (const uc of useCases) {
  const enRel = `use-cases/${uc.slug}/index.html`;
  const zhRel = `zh-tw/use-cases/${uc.slug}/index.html`;
  registerRoute(enRel, zhRel, '0.85');

  for (const lang of ['en', 'zh']) {
    const isZh = lang === 'zh';
    const relPath = isZh ? zhRel : enRel;
    const altPath = isZh ? enRel : zhRel;
    const rootPrefix = isZh ? '../../../' : '../../';
    const basePrefix = isZh ? '../../' : '../../';
    const homeHref = isZh ? `${rootPrefix}zh-tw/` : rootPrefix;

    const title = `${isZh ? uc.titleZh : uc.titleEn} (2026) | ${config.siteName}`;
    const description = isZh ? uc.descZh : uc.descEn;

    const recCards = uc.recommendedModels.map(slug => {
      const m = modelMap.get(slug);
      const est = calcScenario(m, uc.inputTokens, uc.outputTokens, uc.requestsPerMonth, uc.cacheHitPct) * (uc.batch ? 0.5 : 1);
      return `
        <a class="aff-card" href="${basePrefix}models/${m.slug}/" style="color:inherit;text-decoration:none">
          <div>
            <div class="aff-badge">${m.provider} • ${m.tier.toUpperCase()}</div>
            <h3 style="margin-top:4px;color:var(--accent)">${m.name}</h3>
            <div style="font-size:1.4rem;font-weight:800;margin:6px 0">${fmtUsd(est)}<span style="font-size:0.8rem;color:var(--text-muted)">/mo</span></div>
            <p class="aff-desc">${isZh ? m.bestForZh : m.bestForEn}</p>
          </div>
        </a>`;
    }).join('');

    const content = `
      <section class="hero">
        <div class="breadcrumb"><a href="${homeHref}">${isZh ? '首頁' : 'Home'}</a> / ${isZh ? '情境試算' : 'Use Cases'} / ${isZh ? uc.titleZh : uc.titleEn}</div>
        <div class="eyebrow">${isZh ? '預設真實商業參數 • 可自由微調' : 'Pre-Configured Production Workload'}</div>
        <h1>${isZh ? uc.titleZh : uc.titleEn}</h1>
        <p class="subtitle">${description}</p>
      </section>

      <section class="card">
        <h2>${isZh ? '🏆 此情境最推薦的 4 款模型預估月費' : '🏆 Top 4 Recommended Models for This Workload'}</h2>
        <div class="grid-4">${recCards}</div>
      </section>

      ${renderCalculatorWidget({
        config,
        lang,
        models,
        selectedSlug: uc.recommendedModels[0],
        defaults: {
          inputTokens: uc.inputTokens,
          outputTokens: uc.outputTokens,
          requestsPerMonth: uc.requestsPerMonth,
          cacheHitPct: uc.cacheHitPct,
          batch: uc.batch
        }
      })}

      ${renderComparisonTable({ lang, models })}
      ${renderAdSlot(config, 'midContent')}
      ${renderAffiliates(config, lang)}
      ${renderUpsellBanner(config, lang, uc.slug)}
    `;

    writePage(relPath, renderLayout({
      config, models, lang, title, description, relPath, altPath, rootPrefix, content
    }));
  }
}

// 5. BONUS STANDALONE TOOL: FREE LIVE TOKEN COUNTER (EN + ZH-TW)
for (const lang of ['en', 'zh']) {
  const isZh = lang === 'zh';
  const enRel = 'token-counter/index.html';
  const zhRel = 'zh-tw/token-counter/index.html';
  const relPath = isZh ? zhRel : enRel;
  const altPath = isZh ? enRel : zhRel;
  const rootPrefix = isZh ? '../../' : '../';
  const homeHref = isZh ? `${rootPrefix}zh-tw/` : rootPrefix;

  const title = isZh
    ? `免費 AI Token 計算機與中英文 Prompt 費用估算 | ${config.siteName}`
    : `Free LLM Token Counter & Prompt Cost Estimator (EN + CJK) | ${config.siteName}`;
  const description = isZh
    ? '直接貼上中文或英文 Prompt，立即計算預估 Token 數量，並同步比對 19 款主流 LLM API（GPT-6、Claude 5.5、Gemini 4、DeepSeek）的單次與千次呼叫費用。'
    : 'Paste any English, code, or Chinese/Japanese prompt to count tokens live and estimate exact API input costs across 19 LLMs.';

  const sampleText = isZh
    ? '你是一位資深產品經理，請幫我分析這份 SaaS 訂閱產品的定價策略，並提出 3 個能提升月經常性收入 (MRR) 的具體實驗方案。'
    : 'You are a senior SaaS FinOps engineer. Analyze the prompt caching strategy below and recommend 3 concrete changes to cut our monthly LLM API bill by 50%.';

  const content = `
    <section class="hero">
      <div class="breadcrumb"><a href="${homeHref}">${isZh ? '首頁' : 'Home'}</a> / ${isZh ? '免費 Token 計數器' : 'Token Counter'}</div>
      <div class="eyebrow">${isZh ? '100% 瀏覽器本地運算 • 不上傳你的 Prompt' : '100% Client-Side • Private & Instant'}</div>
      <h1>${isZh ? '免費 AI Token 計數器與 Prompt 費用估算' : 'Free LLM Token Counter & Cost Estimator'}</h1>
      <p class="subtitle">${description}</p>
    </section>

    <section class="card">
      <div class="control-group">
        <label class="control-label" for="tokenInputText">${isZh ? '貼上你的 Prompt、文章或程式碼：' : 'Paste your prompt, document, or code:'}</label>
        <textarea id="tokenInputText">${sampleText}</textarea>
      </div>
      <div class="grid-4" style="margin-top:14px">
        <div class="kpi-box highlight">
          <div class="kpi-label">${isZh ? '預估 Tokens 數' : 'Estimated Tokens'}</div>
          <div class="kpi-value" id="tcTokens">0</div>
        </div>
        <div class="kpi-box">
          <div class="kpi-label">${isZh ? '總字元數 (Chars)' : 'Characters'}</div>
          <div class="kpi-value" id="tcChars">0</div>
        </div>
        <div class="kpi-box">
          <div class="kpi-label">${isZh ? '空白分隔詞數 (Words)' : 'Words'}</div>
          <div class="kpi-value" id="tcWords">0</div>
        </div>
        <div class="kpi-box">
          <label class="kpi-label" for="tcMultiplier">${isZh ? '批次呼叫次數倍率' : 'Batch Multiplier (Calls)'}</label>
          <input id="tcMultiplier" type="number" value="1000" min="1" max="10000000" style="margin-top:6px" />
        </div>
      </div>
    </section>

    <section class="card">
      <h2>${isZh ? '💰 此段 Prompt 在 19 款模型的輸入費用對照' : '💰 Input Cost of This Prompt Across 19 Models'}</h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>${isZh ? '模型' : 'Model'}</th>
              <th>${isZh ? '廠商' : 'Provider'}</th>
              <th>${isZh ? '單次呼叫費用' : 'Cost / 1 Call'}</th>
              <th>${isZh ? '依上方倍率總費用' : 'Batch Total Cost'}</th>
            </tr>
          </thead>
          <tbody id="tcTableBody"></tbody>
        </table>
      </div>
    </section>

    ${renderAffiliates(config, lang)}
    ${renderUpsellBanner(config, lang, 'token-counter')}
  `;

  writePage(relPath, renderLayout({
    config, models, lang, title, description, relPath, altPath, rootPrefix, content
  }));
}
registerRoute('token-counter/index.html', 'zh-tw/token-counter/index.html', '0.9');

// 5B. ADSENSE COMPLIANCE TRUST PAGES: ABOUT, PRIVACY POLICY, CONTACT (EN + ZH-TW)
const trustPages = [
  {
    slug: 'about',
    titleEn: `About ${config.siteName} — AI FinOps & Infrastructure Tools`,
    titleZh: `關於 ${config.siteName} — AI 成本優化與系統維運工具`,
    descEn: 'Learn how SysAdminPlaybook and TokenCostLab maintain accurate, transparent 2026 LLM API pricing calculators and developer FinOps tools.',
    descZh: '了解 SysAdminPlaybook 與 TokenCostLab 如何維護 2026 最新 AI API 費率庫與系統工程師 FinOps 免費工具。',
    bodyEn: `<p><strong>SysAdminPlaybook / TokenCostLab</strong> is an independent engineering resource dedicated to cloud infrastructure cost optimization, LLM API FinOps, and zero-overhead automation tools for developers, sysadmins, and indie SaaS founders.</p><p>All pricing calculators run 100% client-side in your browser. We regularly track official API rate cards across OpenAI, Anthropic, Google Gemini, DeepSeek, xAI, Meta Llama hosted providers, and Mistral AI so teams can accurately forecast monthly COGS, prompt caching savings, and Batch API discounts.</p>`,
    bodyZh: `<p><strong>SysAdminPlaybook / TokenCostLab</strong> 是一個專注於雲端基礎設施成本優化、LLM API FinOps 精算與開發者自動化工具的獨立技術網站。</p><p>本站所有計算機與 Token 計數器皆 100% 在你的瀏覽器本地運算，不會將任何 Prompt 或商業資料傳送到伺服器。我們持續追蹤 OpenAI、Anthropic、Google Gemini、DeepSeek、xAI、Meta Llama 與 Mistral 官方費率，協助工程師與 SaaS 創業者精準控管每月 AI 帳單。</p>`
  },
  {
    slug: 'privacy',
    titleEn: `Privacy Policy | ${config.siteName}`,
    titleZh: `隱私權政策 (Privacy Policy) | ${config.siteName}`,
    descEn: 'Privacy Policy for sysadminplaybook.com including client-side calculation guarantees, cookies, Google AdSense, and analytics disclosures.',
    descZh: 'sysadminplaybook.com 隱私權政策，說明本地端運算原則、Cookie、Google AdSense 與網站流量分析揭露。',
    bodyEn: `<p><strong>Last Updated:</strong> ${config.lastUpdated}</p><h3>1. Client-Side Privacy</h3><p>All token counts, cost simulations, and pasted prompts in our calculators are processed locally in your browser. We do not store, log, or transmit your pasted prompt text to any backend server.</p><h3>2. Cookies & Third-Party Advertising (Google AdSense)</h3><p>We may display third-party advertisements (including Google AdSense) to keep these tools free. Third-party vendors, including Google, use cookies to serve ads based on a user's prior visits to this website or other websites. You may opt out of personalized advertising by visiting <a href="https://www.google.com/settings/ads" target="_blank" rel="noopener">Google Ads Settings</a>.</p><h3>3. Affiliate Links</h3><p>Some outbound links to cloud providers, API routers, or digital toolkits may be affiliate or referral links. Clicking these links helps support this site at no extra cost to you.</p><h3>4. Contact</h3><p>For any privacy questions, please reach out via our <a href="../contact/">Contact page</a>.</p>`,
    bodyZh: `<p><strong>最後更新日期：</strong>${config.lastUpdated}</p><h3>1. 本地運算隱私保證</h3><p>你在本站輸入的 Token 試算數據與貼上的 Prompt 文字皆完全在瀏覽器本機端計算，本站不會上傳、記錄或儲存你的文字內容。</p><h3>2. Cookie 與第三方廣告（Google AdSense）</h3><p>為維持免費工具長期維運，本站可能刊登 Google AdSense 等第三方廣告。Google 等第三方供應商可能會使用 Cookie 根據使用者過往造訪紀錄放送相關廣告；你可以隨時前往 <a href="https://www.google.com/settings/ads" target="_blank" rel="noopener">Google 廣告設定</a> 停用個人化廣告。</p><h3>3. 聯盟推薦連結揭露</h3><p>本站部分雲端服務、API 路由或工具包連結可能包含聯盟推薦碼（Affiliate Links），透過連結註冊不會增加你的費用，但能支持本站持續更新費率庫。</p><h3>4. 聯絡方式</h3><p>若對本政策有任何疑問，請透過<a href="../contact/">聯絡我們頁面</a>與我們聯繫。</p>`
  },
  {
    slug: 'contact',
    titleEn: `Contact Us | ${config.siteName}`,
    titleZh: `聯絡我們 | ${config.siteName}`,
    descEn: 'Report an LLM API pricing change, request a new model or calculator, or reach the SysAdminPlaybook team.',
    descZh: '回報最新 AI 模型 API 費率異動、許願新增計算工具，或與 SysAdminPlaybook 團隊聯繫。',
    bodyEn: `<p>Spotted a recent API price change from OpenAI, Anthropic, Google, or DeepSeek? Want us to add a new model or cloud FinOps calculator?</p><ul><li><strong>GitHub Issues / Pull Requests:</strong> <a href="${config.repoUrl}/issues" target="_blank" rel="noopener">${config.repoUrl}/issues</a></li><li><strong>Email:</strong> contact@sysadminplaybook.com</li></ul><p>We review pricing updates weekly and welcome community contributions.</p>`,
    bodyZh: `<p>發現 OpenAI、Anthropic、Google 或 DeepSeek 調整最新 API 費率，或想許願新增雲端／AI 計算工具嗎？歡迎透過以下方式聯繫我們：</p><ul><li><strong>GitHub Issues 回報與建議：</strong><a href="${config.repoUrl}/issues" target="_blank" rel="noopener">${config.repoUrl}/issues</a></li><li><strong>電子郵件：</strong>contact@sysadminplaybook.com</li></ul><p>我們每週都會檢視並更新費率庫，感謝你的回饋！</p>`
  }
];

for (const tp of trustPages) {
  const enRel = `${tp.slug}/index.html`;
  const zhRel = `zh-tw/${tp.slug}/index.html`;
  registerRoute(enRel, zhRel, '0.4');
  for (const lang of ['en', 'zh']) {
    const isZh = lang === 'zh';
    const relPath = isZh ? zhRel : enRel;
    const altPath = isZh ? enRel : zhRel;
    const rootPrefix = isZh ? '../../' : '../';
    const homeHref = isZh ? `${rootPrefix}zh-tw/` : rootPrefix;
    const content = `
      <section class="hero">
        <div class="breadcrumb"><a href="${homeHref}">${isZh ? '首頁' : 'Home'}</a> / ${isZh ? tp.titleZh.split('|')[0].trim() : tp.titleEn.split('|')[0].trim()}</div>
        <h1>${isZh ? tp.titleZh.split('|')[0].trim() : tp.titleEn.split('|')[0].trim()}</h1>
      </section>
      <section class="card">${isZh ? tp.bodyZh : tp.bodyEn}</section>
    `;
    writePage(relPath, renderLayout({
      config, models, lang,
      title: isZh ? tp.titleZh : tp.titleEn,
      description: isZh ? tp.descZh : tp.descEn,
      relPath, altPath, rootPrefix, content
    }));
  }
}

// 6. SITEMAP.XML (with xhtml:link hreflang) & ROBOTS.TXT
const sitemapXml = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"
        xmlns:xhtml="http://www.w3.org/1999/xhtml">
${sitemapEntries.flatMap(e => [
  `  <url>
    <loc>${e.en}</loc>
    <lastmod>${config.lastUpdated}</lastmod>
    <priority>${e.priority}</priority>
    <xhtml:link rel="alternate" hreflang="en" href="${e.en}" />
    <xhtml:link rel="alternate" hreflang="zh-Hant" href="${e.zh}" />
  </url>`,
  `  <url>
    <loc>${e.zh}</loc>
    <lastmod>${config.lastUpdated}</lastmod>
    <priority>${e.priority}</priority>
    <xhtml:link rel="alternate" hreflang="en" href="${e.en}" />
    <xhtml:link rel="alternate" hreflang="zh-Hant" href="${e.zh}" />
  </url>`
]).join('\n')}
</urlset>
`;
fs.writeFileSync(path.join(OUT, 'sitemap.xml'), sitemapXml, 'utf8');

const robotsTxt = `User-agent: *
Allow: /

Sitemap: ${config.baseUrl}/sitemap.xml
`;
fs.writeFileSync(path.join(OUT, 'robots.txt'), robotsTxt, 'utf8');

console.log(`✅ Built ${sitemapEntries.length * 2} bilingual SEO pages into ${OUT}`);
