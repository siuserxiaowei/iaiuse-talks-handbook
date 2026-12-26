/* IAIUSE Multi-Model Knowledge Handbook — Interactive App */
(function () {
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  // Toast helper
  let toastTimer = null;
  function showToast(msg) {
    const el = $('#toast');
    if (!el) return;
    el.textContent = msg;
    el.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove('show'), 2000);
  }

  // Copy helper
  async function copyText(text, label = '已复制到剪贴板') {
    try {
      await navigator.clipboard.writeText(text);
      showToast(label);
    } catch {
      const ta = document.createElement('textarea');
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      ta.remove();
      showToast(label);
    }
  }

  // Theme toggle
  const savedTheme = localStorage.getItem('iaiuse-handbook:theme');
  if (savedTheme === 'dark') document.documentElement.setAttribute('data-theme', 'dark');
  const themeBtn = $('#themeToggle');
  function syncThemeBtn() {
    if (!themeBtn) return;
    const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
    themeBtn.textContent = isDark ? '☀ 日间' : '☾ 夜间';
  }
  syncThemeBtn();
  if (themeBtn) {
    themeBtn.addEventListener('click', () => {
      const next = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', next);
      localStorage.setItem('iaiuse-handbook:theme', next);
      syncThemeBtn();
    });
  }

  // Reading progress bar
  const progressBar = $('#readProgress');
  window.addEventListener('scroll', () => {
    if (!progressBar) return;
    const h = document.documentElement;
    const pct = h.scrollHeight > h.clientHeight ? (h.scrollTop / (h.scrollHeight - h.clientHeight)) * 100 : 0;
    progressBar.style.width = `${Math.min(100, Math.max(0, pct))}%`;
  }, { passive: true });

  // Workbench Tabs
  $$('.tabs .tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const group = btn.closest('.workbench-tabs-wrap');
      const target = btn.dataset.tab;
      $$('.tab-btn', group).forEach(b => b.classList.toggle('active', b === btn));
      $$('.tab-panel', group).forEach(p => p.classList.toggle('active', p.id === target));
    });
  });

  // Classroom Trap Simulator
  const SIM_CASES = {
    email: {
      kw: 'email signature generator',
      origTitle: '原版工作坊结论：❌ 先划掉（意图错位）',
      origText: '虽然月搜 12,000 且 KD 只有 18、首页最低 DR 仅 12，看似数据最优，但搜索结果清一色是邮件落款排版工具（姓名、职位、Logo、联系方式 HTML 模板），一张透明签名图帮不了用户。低 KD 不能挽救意图错位。',
      v2Title: '跨模型 v2 批判补充：⚠️ 商业意图更强但产品不对口',
      v2Text: '邮件落款工具实际商业 CPC 与团队订阅意愿远高于纯透明图片签名。如果真想吃这个高客单词，应直接重做邮件落款生成器而不是死磕透明图；若只做透明图，则果断划掉。'
    },
    generic: {
      kw: 'signature generator',
      origTitle: '原版工作坊结论：⏸ 暂不正面抢（竞争强）',
      origText: '月搜 8,000、KD 62、首页最低 DR 48。需求覆盖过广，首页已被成熟签名与电子签章老牌工具占据。新站不要一上来硬刚大词，除非能找到非常具体的未解决痛点。',
      v2Title: '跨模型 v2 批判补充：🔴 高 DR 壁垒 + AIO 挤占',
      v2Text: '不仅首页 DR 门槛极高，而且用户可能想要法律电子签（DocuSign 类）也可能只要手写图，意图混杂导致转化率极低；只适合当内容集群的上位主题词，绝不作为冷启动第一战。'
    },
    transparent: {
      kw: 'transparent signature maker',
      origTitle: '原版工作坊结论：✅ 优先验证（任务对齐 + 有真卡点）',
      origText: '月搜 600、KD 27、首页最低 DR 16。需求极其明确，且亲测发现不少现有工具导出 PNG 后仍带白底或边缘发虚。先做可验证小版本，放到彩色文档测试真透明效果。',
      v2Title: '跨模型 v2 批判补充：🟡 适合练手，但商业 ROI 偏薄！',
      v2Text: '按讲义自身公式（10,000 → 20 点击），月搜 600 即使排前五每月自然点击仅约 15–30 次，且属一次性低频白嫖场景，几乎无法支撑 Stripe 订阅收入。练手极佳，但真要赚美金必须加测 CPC ≥ $1.5 或高频复购/打包文档签署付费卡点！'
    }
  };
  function renderSim(key) {
    const data = SIM_CASES[key];
    if (!data) return;
    $$('.sim-option').forEach(el => el.classList.toggle('active', el.dataset.sim === key));
    $('#simOrigTitle').textContent = data.origTitle;
    $('#simOrigText').textContent = data.origText;
    $('#simV2Title').textContent = data.v2Title;
    $('#simV2Text').textContent = data.v2Text;
  }
  $$('.sim-option').forEach(el => el.addEventListener('click', () => renderSim(el.dataset.sim)));
  renderSim('transparent');

  // Prompt Copy Buttons
  $$('.copy-btn[data-copy-target]').forEach(btn => {
    btn.addEventListener('click', () => {
      const target = document.getElementById(btn.dataset.copyTarget);
      if (target) copyText(target.textContent.trim(), '提示词已复制，可直接粘贴到 AI');
    });
  });

  // Code Block Copy Buttons inside Reader
  $$('.prose .code-copy').forEach(btn => {
    btn.addEventListener('click', () => {
      const pre = btn.parentElement.querySelector('pre');
      if (pre) copyText(pre.textContent, '代码块已复制');
    });
  });

  // Keyword Go/Kill Scorer (Original 4Q + v2 8-Gate)
  const STORAGE_KEY = 'iaiuse-handbook:keywords';
  function getSavedKws() {
    try { return JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]'); } catch { return []; }
  }
  function saveKws(list) {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(list));
  }
  function evaluateKeyword() {
    const kw = ($('#calcKw')?.value || '').trim() || 'transparent signature maker';
    const vol = Number($('#calcVol')?.value || 0);
    const cpc = Number($('#calcCpc')?.value || 0);
    const minDr = Number($('#calcDr')?.value || 0);
    const aio = $('#calcAio')?.value || 'safe';
    const q1 = Number($('#qBuild')?.value || 0);
    const q2 = Number($('#qSearch')?.value || 0);
    const q3 = Number($('#qComp')?.value || 0);
    const q4 = Number($('#qMoney')?.value || 0);

    const qSum = q1 + q2 + q3 + q4;
    const hasZero = [q1, q2, q3, q4].includes(0);

    const kills = [];
    if (hasZero) kills.push('原版四问存在 0 分项（按工作坊规则先放下）');
    if (aio === 'killed') kills.push('v2 闸门：AI Overview 一段话即可闭环，自然点击严重被截流');
    if (minDr > 40) kills.push(`v2 闸门：首页最低 DR=${minDr}，缺乏 DR<25 小站缝隙`);
    if (vol < 1000 && cpc < 1.0 && q4 < 2) kills.push('v2 闸门：搜索量<1,000 且 CPC<$1.0，商业变现天花板过薄');

    let status = 'GO';
    let badgeClass = 'badge-go';
    let title = '🟢 建议立刻 72 小时快测（Go）';
    if (kills.length >= 2 || hasZero || aio === 'killed') {
      status = 'KILL';
      badgeClass = 'badge-kill';
      title = '🔴 触发止损红线，建议换词（Kill）';
    } else if (kills.length === 1 || qSum < 6) {
      status = 'CAUTION';
      badgeClass = 'badge-warn';
      title = '🟡 谨慎观察 / 需补齐商业或差异化切口';
    }

    $('#calcBadge').className = `badge ${badgeClass}`;
    $('#calcBadge').textContent = status;
    $('#calcScore').textContent = `${qSum} / 8 分`;
    $('#calcVerdictTitle').textContent = title;
    $('#calcReasons').innerHTML = kills.length
      ? kills.map(k => `<li>${k}</li>`).join('')
      : '<li>✅ 原版四问全达标，且通过 v2 商业 CPC / 小站 DR / AIO 免疫三重闸门。下一步：48–72 小时内用真人或 $30 精准词 Ads 验转化率！</li>';

    return { kw, vol, cpc, minDr, aio, qSum, status };
  }

  function renderSavedList() {
    const wrap = $('#savedKwList');
    if (!wrap) return;
    const list = getSavedKws();
    if (!list.length) {
      wrap.innerHTML = '<div style="font-size:13px;color:var(--ink-3)">暂无已保存候选词（仅存本机浏览器 localStorage）。</div>';
      return;
    }
    wrap.innerHTML = list.map((item, idx) => {
      const cls = item.status === 'GO' ? 'badge-go' : item.status === 'KILL' ? 'badge-kill' : 'badge-warn';
      return `<div class="saved-row">
        <div>
          <strong>${item.kw}</strong>
          <div style="font-size:12px;color:var(--ink-3);font-family:var(--font-mono)">Vol ${item.vol} · CPC $${item.cpc} · MinDR ${item.minDr} · 四问 ${item.qSum}/8</div>
        </div>
        <div style="display:flex;align-items:center;gap:8px">
          <span class="badge ${cls}">${item.status}</span>
          <button class="icon-btn" style="height:26px;padding:0 8px;font-size:12px" data-del-kw="${idx}">删除</button>
        </div>
      </div>`;
    }).join('');
    $$('[data-del-kw]', wrap).forEach(b => {
      b.addEventListener('click', () => {
        const next = getSavedKws();
        next.splice(Number(b.dataset.delKw), 1);
        saveKws(next);
        renderSavedList();
      });
    });
  }

  ['#calcKw', '#calcVol', '#calcCpc', '#calcDr', '#calcAio', '#qBuild', '#qSearch', '#qComp', '#qMoney'].forEach(sel => {
    const el = $(sel);
    if (el) el.addEventListener('input', evaluateKeyword);
    if (el) el.addEventListener('change', evaluateKeyword);
  });
  const saveKwBtn = $('#saveKwBtn');
  if (saveKwBtn) {
    saveKwBtn.addEventListener('click', () => {
      const item = evaluateKeyword();
      const list = getSavedKws();
      list.unshift(item);
      saveKws(list.slice(0, 15));
      renderSavedList();
      showToast(`已保存候选词「${item.kw}」`);
    });
  }
  evaluateKeyword();
  renderSavedList();

  // 33-Slide Gallery & Split Lightbox
  const SLIDES = window.__SLIDES_DATA__ || [];
  let currentSlideIdx = 0;

  $$('#slideFilters .pill-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const part = btn.dataset.part;
      $$('#slideFilters .pill-btn').forEach(b => b.classList.toggle('active', b === btn));
      $$('.slide-card').forEach(card => {
        card.style.display = (part === 'all' || card.dataset.part === part) ? '' : 'none';
      });
    });
  });

  function openLightbox(idx) {
    if (!SLIDES.length) return;
    currentSlideIdx = (idx + SLIDES.length) % SLIDES.length;
    const s = SLIDES[currentSlideIdx];
    $('#lbCounter').textContent = `Slide ${String(s.num).padStart(2, '0')} / ${SLIDES.length} · ${s.partLabel}`;
    $('#lbTitle').textContent = s.title;
    $('#lbImg').src = s.img;
    $('#lbImg').alt = `Slide ${s.num}: ${s.title}`;
    $('#lbText').innerHTML = s.html;
    $('#slideModal').classList.add('open');
    document.body.style.overflow = 'hidden';
  }
  function closeLightbox() {
    $('#slideModal')?.classList.remove('open');
    document.body.style.overflow = '';
  }

  $$('.slide-card').forEach(card => {
    card.addEventListener('click', () => openLightbox(Number(card.dataset.idx)));
  });
  $('#lbPrev')?.addEventListener('click', () => openLightbox(currentSlideIdx - 1));
  $('#lbNext')?.addEventListener('click', () => openLightbox(currentSlideIdx + 1));
  $('#lbClose')?.addEventListener('click', closeLightbox);
  $('#slideModal')?.addEventListener('click', e => { if (e.target.id === 'slideModal') closeLightbox(); });

  // Top 30 Reading Guide Filter
  let activeTrack = 'all';
  function filterTop30() {
    const q = ($('#top30Search')?.value || '').trim().toLowerCase();
    let shown = 0;
    $$('#top30Body tr').forEach(tr => {
      const okTrack = activeTrack === 'all' || tr.dataset.track === activeTrack;
      const okQ = !q || tr.textContent.toLowerCase().includes(q);
      tr.style.display = (okTrack && okQ) ? '' : 'none';
      if (okTrack && okQ) shown++;
    });
    const cnt = $('#top30Count');
    if (cnt) cnt.textContent = `显示 ${shown} / 30 篇`;
  }
  $$('#trackFilters .pill-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      activeTrack = btn.dataset.track;
      $$('#trackFilters .pill-btn').forEach(b => b.classList.toggle('active', b === btn));
      filterTop30();
    });
  });
  $('#top30Search')?.addEventListener('input', filterTop30);
  filterTop30();

  // Multi-Chapter Reader + Auto Sub-TOC
  function activateChapter(chId, scrollToId = null) {
    $$('.chapter-tab').forEach(t => t.classList.toggle('active', t.dataset.ch === chId));
    $$('.chapter-pane').forEach(p => p.classList.toggle('active', p.id === chId));
    const activePane = document.getElementById(chId);
    const tocList = $('#readerTocList');
    if (activePane && tocList) {
      const headings = $$('h2, h3', activePane);
      tocList.innerHTML = headings.map(h => {
        const cls = h.tagName === 'H3' ? 'lvl-3' : 'lvl-2';
        return `<a href="#${h.id}" class="${cls}">${h.textContent}</a>`;
      }).join('');
    }
    if (scrollToId) {
      setTimeout(() => {
        const target = document.getElementById(scrollToId);
        if (target) target.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }, 60);
    }
  }
  $$('.chapter-tab').forEach(tab => {
    tab.addEventListener('click', () => activateChapter(tab.dataset.ch));
  });
  activateChapter('ch01');

  // Global Full-Text Search Modal (/)
  const SEARCH_ITEMS = window.__SEARCH_INDEX__ || [];
  function openSearch() {
    $('#searchModal')?.classList.add('open');
    document.body.style.overflow = 'hidden';
    setTimeout(() => $('#globalSearchInput')?.focus(), 40);
    renderSearchResults('');
  }
  function closeSearch() {
    $('#searchModal')?.classList.remove('open');
    document.body.style.overflow = '';
  }
  function renderSearchResults(q) {
    const wrap = $('#searchResults');
    if (!wrap) return;
    const term = q.trim().toLowerCase();
    const hits = !term
      ? SEARCH_ITEMS.slice(0, 12)
      : SEARCH_ITEMS.filter(it => (it.title + ' ' + it.text).toLowerCase().includes(term)).slice(0, 24);
    if (!hits.length) {
      wrap.innerHTML = '<div style="padding:20px;text-align:center;color:var(--ink-3);font-size:14px">未找到匹配内容，请尝试更短关键词（如：Semrush、Harness、Uber、AIO、收口、小王子）。</div>';
      return;
    }
    wrap.innerHTML = hits.map((h, i) => `
      <button class="search-hit" data-hit-idx="${i}">
        <div class="search-hit-meta">${h.group}</div>
        <div class="search-hit-title">${h.title}</div>
        <div class="search-hit-snip">${h.snip}</div>
      </button>
    `).join('');
    $$('.search-hit', wrap).forEach((btn, i) => {
      btn.addEventListener('click', () => {
        const h = hits[i];
        closeSearch();
        if (h.kind === 'slide') {
          openLightbox(h.slideIdx);
        } else if (h.kind === 'chapter') {
          activateChapter(h.chId, h.anchorId);
          $('#reader-section')?.scrollIntoView({ behavior: 'smooth' });
        } else if (h.kind === 'url') {
          window.open(h.url, '_blank', 'noopener');
        }
      });
    });
  }

  $('#openSearchBtn')?.addEventListener('click', openSearch);
  $('#closeSearchBtn')?.addEventListener('click', closeSearch);
  $('#searchModal')?.addEventListener('click', e => { if (e.target.id === 'searchModal') closeSearch(); });
  $('#globalSearchInput')?.addEventListener('input', e => renderSearchResults(e.target.value));

  document.addEventListener('keydown', e => {
    if (e.key === '/' && !['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement?.tagName)) {
      e.preventDefault();
      openSearch();
    } else if (e.key === 'Escape') {
      closeLightbox();
      closeSearch();
    } else if ($('#slideModal')?.classList.contains('open')) {
      if (e.key === 'ArrowLeft') openLightbox(currentSlideIdx - 1);
      if (e.key === 'ArrowRight') openLightbox(currentSlideIdx + 1);
    }
  });
})();
