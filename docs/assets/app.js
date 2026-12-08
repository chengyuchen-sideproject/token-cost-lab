(function () {
  const state = {
    currency: localStorage.getItem('tcl_currency') || 'USD',
    theme: localStorage.getItem('tcl_theme') || 'dark',
    sortKey: 'monthly',
    sortAsc: true
  };

  const CFG = window.TCL_CONFIG || { usdToTwd: 32.2, lang: 'en' };
  const MODELS = window.TCL_MODELS || [];

  function applyTheme() {
    document.documentElement.setAttribute('data-theme', state.theme);
    const btn = document.getElementById('themeToggle');
    if (btn) btn.textContent = state.theme === 'dark' ? '☀️ Light' : '🌙 Dark';
  }

  function formatMoney(usd) {
    const val = state.currency === 'TWD' ? usd * CFG.usdToTwd : usd;
    const prefix = state.currency === 'TWD' ? 'NT$' : '$';
    if (val === 0) return prefix + '0.00';
    if (val < 0.01) return prefix + val.toFixed(5);
    if (val < 1) return prefix + val.toFixed(3);
    if (val < 1000) return prefix + val.toFixed(2);
    return prefix + val.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }

  function calcModelMonthlyCost(model, inputTokens, outputTokens, requests, cacheHitPct, useBatch) {
    const batchMult = useBatch ? (model.batchDiscount || 0.5) : 1.0;
    const cacheFrac = Math.max(0, Math.min(1, cacheHitPct / 100));
    const totalInputM = (inputTokens * requests) / 1_000_000;
    const totalOutputM = (outputTokens * requests) / 1_000_000;

    const freshInputCost = totalInputM * (1 - cacheFrac) * model.inputPer1M;
    const cachedInputCost = totalInputM * cacheFrac * (model.cachedInputPer1M ?? model.inputPer1M);
    const outputCost = totalOutputM * model.outputPer1M;

    const rawCost = (freshInputCost + cachedInputCost + outputCost) * batchMult;
    const uncachedRawCost = ((totalInputM * model.inputPer1M) + outputCost);
    const savings = Math.max(0, uncachedRawCost - rawCost);
    return { monthly: rawCost, perReq: requests > 0 ? rawCost / requests : 0, savings };
  }

  function updateCurrencyBtn() {
    const btn = document.getElementById('currencyToggle');
    if (btn) btn.textContent = state.currency === 'USD' ? '💱 USD ($)' : '💱 TWD (NT$)';
  }

  // Main Calculator (Hub, Model page, Compare page, Use-case page)
  function initCalculator() {
    const inSlider = document.getElementById('inTokens');
    const outSlider = document.getElementById('outTokens');
    const reqSlider = document.getElementById('reqPerMonth');
    const cacheSlider = document.getElementById('cachePct');
    const batchCheck = document.getElementById('batchToggle');
    const modelSelect = document.getElementById('primaryModelSelect');
    const providerFilter = document.getElementById('providerFilter');

    if (!inSlider || !outSlider || !reqSlider) return;

    function recalc() {
      const inputTokens = Number(inSlider.value) || 0;
      const outputTokens = Number(outSlider.value) || 0;
      const requests = Number(reqSlider.value) || 0;
      const cachePct = cacheSlider ? Number(cacheSlider.value) : 0;
      const useBatch = batchCheck ? batchCheck.checked : false;

      const setTxt = (id, txt) => { const el = document.getElementById(id); if (el) el.textContent = txt; };
      setTxt('inTokensVal', inputTokens.toLocaleString());
      setTxt('outTokensVal', outputTokens.toLocaleString());
      setTxt('reqPerMonthVal', requests.toLocaleString());
      setTxt('cachePctVal', cachePct + '%');

      // Single model KPIs
      const primarySlug = modelSelect ? modelSelect.value : (document.body.dataset.modelSlug || MODELS[0]?.slug);
      const primaryModel = MODELS.find(m => m.slug === primarySlug) || MODELS[0];
      if (primaryModel) {
        const res = calcModelMonthlyCost(primaryModel, inputTokens, outputTokens, requests, cachePct, useBatch);
        setTxt('kpiMonthly', formatMoney(res.monthly));
        setTxt('kpiAnnual', formatMoney(res.monthly * 12));
        setTxt('kpiPerReq', formatMoney(res.perReq));
        setTxt('kpiSavings', formatMoney(res.savings));
        const gEl = document.getElementById('calcGumroadText');
        if (gEl) {
          gEl.innerHTML = CFG.lang === 'zh'
            ? `💡 預估月費 <strong>${formatMoney(res.monthly)}</strong> — 用 $15 LLM FinOps 省錢工具包直接砍掉 60%–85% 帳單`
            : `💡 Est. bill <strong>${formatMoney(res.monthly)}/mo</strong> — slash it 60%–85% with the $15 LLM FinOps Kit`;
        }
      }

      // Head-to-head comparison KPIs
      const slugA = document.body.dataset.compareA;
      const slugB = document.body.dataset.compareB;
      if (slugA && slugB) {
        const mA = MODELS.find(m => m.slug === slugA);
        const mB = MODELS.find(m => m.slug === slugB);
        if (mA && mB) {
          const rA = calcModelMonthlyCost(mA, inputTokens, outputTokens, requests, cachePct, useBatch);
          const rB = calcModelMonthlyCost(mB, inputTokens, outputTokens, requests, cachePct, useBatch);
          setTxt('cmpCostA', formatMoney(rA.monthly));
          setTxt('cmpCostB', formatMoney(rB.monthly));
          setTxt('cmpAnnualA', formatMoney(rA.monthly * 12));
          setTxt('cmpAnnualB', formatMoney(rB.monthly * 12));
          const diff = Math.abs(rA.monthly - rB.monthly);
          const cheaper = rA.monthly <= rB.monthly ? mA.name : mB.name;
          const pct = Math.max(rA.monthly, rB.monthly) > 0
            ? Math.round((diff / Math.max(rA.monthly, rB.monthly)) * 100)
            : 0;
          setTxt('cmpDiff', formatMoney(diff));
          setTxt('cmpWinnerText', CFG.lang === 'zh'
            ? `${cheaper} 每月便宜 ${formatMoney(diff)}（省 ${pct}%）`
            : `${cheaper} saves ${formatMoney(diff)}/mo (${pct}% cheaper)`);
        }
      }

      // Full comparison table
      const tbody = document.getElementById('modelTableBody');
      if (tbody) {
        const filterVal = providerFilter ? providerFilter.value : 'ALL';
        const rows = MODELS
          .filter(m => filterVal === 'ALL' || m.provider === filterVal)
          .map(m => ({ ...m, calc: calcModelMonthlyCost(m, inputTokens, outputTokens, requests, cachePct, useBatch) }));

        rows.sort((a, b) => {
          let va, vb;
          if (state.sortKey === 'name') { va = a.name; vb = b.name; return state.sortAsc ? va.localeCompare(vb) : vb.localeCompare(va); }
          if (state.sortKey === 'input') { va = a.inputPer1M; vb = b.inputPer1M; }
          else if (state.sortKey === 'output') { va = a.outputPer1M; vb = b.outputPer1M; }
          else { va = a.calc.monthly; vb = b.calc.monthly; }
          return state.sortAsc ? va - vb : vb - va;
        });

        const basePrefix = CFG.lang === 'zh' ? CFG.rootPrefix + 'zh-tw/' : CFG.rootPrefix;
        tbody.innerHTML = rows.map((m, idx) => `
          <tr>
            <td>
              <a href="${basePrefix}models/${m.slug}/" style="font-weight:700">${m.name}</a>
              ${idx === 0 && state.sortKey === 'monthly' && state.sortAsc ? `<span class="badge badge-winner" style="margin-left:6px">${CFG.lang === 'zh' ? '最省' : 'Lowest'}</span>` : ''}
            </td>
            <td>${m.provider}</td>
            <td><span class="badge badge-${m.tier}">${m.tier}</span></td>
            <td class="num">$${m.inputPer1M.toFixed(2)}</td>
            <td class="num">$${m.outputPer1M.toFixed(2)}</td>
            <td class="num">${m.contextWindow}</td>
            <td class="num" style="color:var(--accent)">${formatMoney(m.calc.monthly)}</td>
            <td class="num">${formatMoney(m.calc.monthly * 12)}</td>
          </tr>
        `).join('');
      }
    }

    [inSlider, outSlider, reqSlider, cacheSlider, batchCheck, modelSelect, providerFilter]
      .filter(Boolean)
      .forEach(el => el.addEventListener('input', recalc));
    if (batchCheck) batchCheck.addEventListener('change', recalc);

    // Table sorting
    document.querySelectorAll('th[data-sort]').forEach(th => {
      th.addEventListener('click', () => {
        const key = th.dataset.sort;
        if (state.sortKey === key) state.sortAsc = !state.sortAsc;
        else { state.sortKey = key; state.sortAsc = true; }
        recalc();
      });
    });

    // CSV Export
    const csvBtn = document.getElementById('exportCsvBtn');
    if (csvBtn) {
      csvBtn.addEventListener('click', () => {
        const inputTokens = Number(inSlider.value) || 0;
        const outputTokens = Number(outSlider.value) || 0;
        const requests = Number(reqSlider.value) || 0;
        const cachePct = cacheSlider ? Number(cacheSlider.value) : 0;
        const useBatch = batchCheck ? batchCheck.checked : false;
        const header = 'Model,Provider,Tier,InputPer1M_USD,OutputPer1M_USD,MonthlyCost_USD,AnnualCost_USD\n';
        const lines = MODELS.map(m => {
          const r = calcModelMonthlyCost(m, inputTokens, outputTokens, requests, cachePct, useBatch);
          return `"${m.name}","${m.provider}","${m.tier}",${m.inputPer1M},${m.outputPer1M},${r.monthly.toFixed(4)},${(r.monthly * 12).toFixed(2)}`;
        }).join('\n');
        const footer = `\n\n"Generated by TokenCostLab","Make your AI bill pay for itself (${CFG.gumroadUrl || 'https://chengyu5.gumroad.com/l/xktnti'})"`;
        const blob = new Blob([header + lines + footer], { type: 'text/csv;charset=utf-8;' });
        const a = document.createElement('a');
        a.href = URL.createObjectURL(blob);
        a.download = 'tokencostlab-estimate.csv';
        a.click();
        const modal = document.getElementById('tclExportModal');
        if (modal) modal.classList.add('open');
      });
    }

    const modal = document.getElementById('tclExportModal');
    if (modal) {
      const closeModal = () => modal.classList.remove('open');
      document.getElementById('tclModalClose')?.addEventListener('click', closeModal);
      document.getElementById('tclModalLater')?.addEventListener('click', closeModal);
      modal.addEventListener('click', e => { if (e.target === modal) closeModal(); });
    }

    window._tclRecalc = recalc;
    recalc();
  }

  // Standalone Live Text-to-Token Counter
  function initTokenCounter() {
    const textarea = document.getElementById('tokenInputText');
    if (!textarea) return;

    function countTokens() {
      const text = textarea.value || '';
      const chars = text.length;
      const words = text.trim() ? text.trim().split(/\s+/).length : 0;
      // Accurate hybrid heuristic: CJK characters ~1.4 tokens each, Latin/ASCII ~0.26 tokens per char
      const cjkMatches = text.match(/[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]/g) || [];
      const cjkCount = cjkMatches.length;
      const nonCjkCount = chars - cjkCount;
      const estTokens = Math.max(0, Math.ceil(cjkCount * 1.45 + nonCjkCount * 0.26));

      const setTxt = (id, txt) => { const el = document.getElementById(id); if (el) el.textContent = txt; };
      setTxt('tcTokens', estTokens.toLocaleString());
      setTxt('tcChars', chars.toLocaleString());
      setTxt('tcWords', words.toLocaleString());

      const tbody = document.getElementById('tcTableBody');
      if (tbody) {
        const mult = Number(document.getElementById('tcMultiplier')?.value || 1000);
        tbody.innerHTML = MODELS.map(m => {
          const oneCall = (estTokens / 1_000_000) * m.inputPer1M;
          const batchCall = oneCall * mult;
          return `
            <tr>
              <td style="font-weight:700">${m.name}</td>
              <td>${m.provider}</td>
              <td class="num">${formatMoney(oneCall)}</td>
              <td class="num" style="color:var(--accent)">${formatMoney(batchCall)}</td>
            </tr>
          `;
        }).join('');
      }
    }

    textarea.addEventListener('input', countTokens);
    const multEl = document.getElementById('tcMultiplier');
    if (multEl) multEl.addEventListener('input', countTokens);
    window._tclCountTokens = countTokens;
    countTokens();
  }

  document.addEventListener('DOMContentLoaded', () => {
    applyTheme();
    updateCurrencyBtn();

    const themeBtn = document.getElementById('themeToggle');
    if (themeBtn) {
      themeBtn.addEventListener('click', () => {
        state.theme = state.theme === 'dark' ? 'light' : 'dark';
        localStorage.setItem('tcl_theme', state.theme);
        applyTheme();
      });
    }

    const curBtn = document.getElementById('currencyToggle');
    if (curBtn) {
      curBtn.addEventListener('click', () => {
        state.currency = state.currency === 'USD' ? 'TWD' : 'USD';
        localStorage.setItem('tcl_currency', state.currency);
        updateCurrencyBtn();
        if (window._tclRecalc) window._tclRecalc();
        if (window._tclCountTokens) window._tclCountTokens();
      });
    }

    initCalculator();
    initTokenCounter();
  });
})();
