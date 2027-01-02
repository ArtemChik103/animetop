(() => {
  const SITE_BASE = 'https://artemchik103.github.io/animetop';
  const PAGE_HOST_ID = 'animetop-honest-cqi-overlay-host';
  const TOOLTIP_HOST_ID = 'animetop-honest-cqi-tooltip-host';
  const SORT_BTN_ID = 'animetop-cqi-sort-top-btn';
  const LIST_BAR_ID = 'animetop-cqi-list-bar';
  const BADGE_ATTR = 'data-cqi-badged';
  const CARD_BADGE_ATTR = 'data-cqi-badged-card';
  const LIST_ROW_ATTR = 'data-cqi-list-row';
  const CARD_CONTAINER_SEL = 'article.c-anime, .b-catalog_entry, .media-card, .entry-card, .seasonal-anime';
  const LIST_PAGE_RE = /\/(animelist|list\/anime)(?:\/|$|\?)/i;
  const PRESET_LABELS = { c: 'Curator', cr: 'Critics', rf: 'Reviews', hf: 'HoF' };
  const SUBROUTE_RE = /\/(reviews|characters|stats|episodes|videos|pics|clubs|forum|recommendations|social|staff|watch|news|ep|persons|relations|edit|mark)/i;
  let gemsHighlighted = false;

  let lastUrl = '';
  let cachedLookup = null;
  let cachedAlLookup = null;
  let cachedEastLookup = { bangumi: {}, anidb: {}, filmarks: {} };
  let cachedReadingLookup = { mal: {}, anilist: {}, mangadex: {} };
  let cachedWinterLookup = { mal: {}, anilist: {} };
  let cachedArbLookup = {};
  let cachedDecayLookup = {};
  let activePreset = 'c';
  let activeLang = 'en';
  let hideLowConf = false;
  let hideMv = false;
  let minDelta = 0;
  let isEnabled = true;
  let hoverTimer = null;
  let tooltipShadow = null;
  let tooltipHost = null;
  let activeAnchor = null;
  let originalMalOrder = null;
  let malSorted = false;
  const detailCache = new Map();

  function detectSite(host) {
    const h = (host || '').toLowerCase();
    if (h.includes('myanimelist.net')) return 'mal';
    if (h.includes('shikimori.') || h === 'shiki.one' || h.endsWith('.shiki.one')) return 'shikimori';
    if (h.includes('anilist.co')) return 'anilist';
    if (h.includes('bangumi.tv') || h.includes('bgm.tv') || h.includes('chii.in')) return 'bangumi';
    if (h.includes('anidb.net')) return 'anidb';
    if (h.includes('filmarks.com')) return 'filmarks';
    if (h.includes('mangadex.org')) return 'mangadex';
    if (h.includes('ranobedb.org')) return 'ranobedb';
    if (h.includes('novelupdates.com')) return 'novelupdates';
    return null;
  }

  function parseAnimeIdFromUrl(urlStr) {
    try {
      const u = new URL(urlStr, location.origin);
      const site = detectSite(u.hostname);
      if (!site) return null;
      const path = u.pathname;
      if (site === 'mal') {
        const m = path.match(/^\/anime\/(\d+)(?:\/|$)/);
        return m ? { source: 'mal', id: m[1], path } : null;
      }
      if (site === 'shikimori') {
        const m = path.match(/^\/animes\/[a-z]?(\d+)(?:[-/]|$)/i);
        return m ? { source: 'shikimori', id: m[1], path } : null;
      }
      if (site === 'anilist') {
        const m = path.match(/^\/anime\/(\d+)(?:\/|$)/);
        return m ? { source: 'anilist', id: m[1], path } : null;
      }
      if (site === 'bangumi') {
        const m = path.match(/^\/subject\/(\d+)(?:\/|$)/);
        return m ? { source: 'bangumi', id: m[1], path } : null;
      }
      if (site === 'anidb') {
        const m = path.match(/^\/(?:anime\/|a)(\d+)(?:\/|$)/);
        return m ? { source: 'anidb', id: m[1], path } : null;
      }
      if (site === 'filmarks') {
        const m = path.match(/^\/((?:animes|movies)\/[0-9]+(?:\/[0-9]+)?)(?:\/|$)/);
        return m ? { source: 'filmarks', id: m[1].replace(/\/+$/, ''), path } : null;
      }
      return null;
    } catch {
      return null;
    }
  }

  function resolveEntry(parsed) {
    if (!parsed || !cachedLookup) return null;
    let malId = parsed.id;
    if (parsed.source === 'anilist') {
      malId = (cachedAlLookup && cachedAlLookup[parsed.id]) || parsed.id;
    } else if (parsed.source === 'bangumi') {
      malId = cachedEastLookup?.bangumi?.[parsed.id] || '';
    } else if (parsed.source === 'anidb') {
      malId = cachedEastLookup?.anidb?.[parsed.id] || '';
    } else if (parsed.source === 'filmarks') {
      malId = cachedEastLookup?.filmarks?.[parsed.id] || '';
    }
    if (!malId) return null;
    const entry = cachedLookup[malId];
    return entry ? { malId, entry } : null;
  }

  function getScore(entry) {
    const ps = entry?.ps;
    if (ps && ps[activePreset] != null) return Number(ps[activePreset]);
    return Number(entry?.cqi ?? 0);
  }

  function removePageCard() {
    const prev = document.getElementById(PAGE_HOST_ID);
    if (prev) prev.remove();
  }

  function clearInlineBadges() {
    document.querySelectorAll('.animetop-cqi-inline-chip').forEach((el) => el.remove());
    document.querySelectorAll(`[${BADGE_ATTR}]`).forEach((el) => el.removeAttribute(BADGE_ATTR));
    document.querySelectorAll(`[${CARD_BADGE_ATTR}]`).forEach((el) => el.removeAttribute(CARD_BADGE_ATTR));
  }

  function mkEl(tag, attrs, children) {
    const node = document.createElement(tag);
    if (attrs) {
      for (const [k, v] of Object.entries(attrs)) {
        if (v == null || v === false) continue;
        if (k === 'class') node.className = String(v);
        else if (k === 'text') node.textContent = String(v);
        else if (k === 'style') node.style.cssText = String(v);
        else node.setAttribute(k, String(v));
      }
    }
    if (children) {
      for (const ch of children) {
        if (ch == null || ch === false) continue;
        node.appendChild(typeof ch === 'string' ? document.createTextNode(ch) : ch);
      }
    }
    return node;
  }

  function encodeSqlHash(sql) {
    try {
      const bytes = new TextEncoder().encode(sql);
      let bin = '';
      for (const b of bytes) bin += String.fromCharCode(b);
      return btoa(bin).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
    } catch {
      return '';
    }
  }

  function appendDetailExtraNodes(card, detail) {
    if (!detail) return;
    const cult = detail.cultural || {};
    const extraPills = [];
    // v2.28 eastern_combo transparency pill (merged Bangumi IDs flagged honestly)
    const obsArr = Array.isArray(cult.observed_platforms) ? cult.observed_platforms : [];
    if (obsArr.length > 0) {
      const eParts = [];
      if (obsArr.includes('bangumi')) eParts.push('BGM');
      if (obsArr.includes('filmarks')) eParts.push('FM');
      if (obsArr.includes('anidb')) eParts.push('ADB');
      const mergedBgmIds = { '11741': 1, '10863': 1, '37095': 1, '50360': 1 };
      const isMerged = Boolean(mergedBgmIds[String(detail.mal_id || detail.id || '')]);
      const comboLbl = isMerged ? 'Merged BGM' : (eParts.length ? eParts.join('+') : 'WEST ONLY');
      extraPills.push(mkEl('a', {
        class: `pill ${isMerged ? 'dis' : (eParts.length ? (obsArr.includes('bangumi') ? 'gem' : 'zg') : 'cn')}`,
        style: 'text-decoration:none',
        href: `${SITE_BASE}/lab/#v2-rfc`,
        target: '_blank',
        rel: 'noopener noreferrer',
        title: isMerged
          ? 'Verified parent-merged Bangumi subject (never duplicated). See v2.0 RFC.'
          : (eParts.length ? `Observed Eastern platforms: ${comboLbl}` : 'No active Eastern platform observed (WEST_ONLY). Bangumi presence shifts CQI−MAL +0.384*.'),
        text: comboLbl,
      }));
    }
    // v2.29 read-only v2-shadow (half_under_6) delta pill for recent cohorts (age < 6, |Δ| >= 0.03)
    const dYr = Number(detail.year || 0);
    const dAge = dYr > 0 ? Math.max(0, 2027 - dYr) : 10;
    const dRev = Number(detail.rev_adj || 0);
    if (dAge < 6 && Number.isFinite(dRev) && Math.abs(-0.5 * dRev) >= 0.03) {
      const v2d = -0.5 * dRev;
      extraPills.push(mkEl('a', {
        class: 'pill zg',
        style: 'text-decoration:none',
        href: `${SITE_BASE}/lab/#v2-rfc`,
        target: '_blank',
        rel: 'noopener noreferrer',
        title: 'Read-only v2.0 shadow (half_under_6): on 0–5y hits both sort=suggested and sort=newest run lower than MAL headline; v1.x stays frozen until Winter 2027 T+30.',
        text: `v2-shadow ${v2d >= 0 ? '+' : ''}${v2d.toFixed(2)}`,
      }));
    }
    // v2.31 rev_source provenance pill (lazy-loaded /api/v1/rev-source-map.json, safe DOM)
    const rsmId = String(detail.mal_id || detail.id || '');
    if (rsmId && window.__animetopRevSrc !== null) {
      const applyRevSrc = (m) => {
        if (!m || !card.isConnected) return;
        const c = m[rsmId] || '';
        const lbl = c === 'N' ? 'Rev: Newest' : c === 'B' ? 'Rev: Mixed' : c === 'S' ? 'Rev: Jikan' : '';
        if (!lbl) return;
        const pill = mkEl('a', {
          class: `pill ${c === 'N' ? 'dis' : (c === 'B' ? 'zg' : 'gem')}`,
          style: 'text-decoration:none',
          href: `${SITE_BASE}/methodology/#jikan-confound`,
          target: '_blank',
          rel: 'noopener noreferrer',
          title: c === 'N'
            ? 'Live MAL HTML sort=newest only (zero legacy Jikan archive).'
            : c === 'B'
              ? 'Both legacy Jikan archive and live MAL sort=newest cache present.'
              : 'Legacy Jikan archive only (warmer than live HTML sort=suggested; see v1.82–v1.83 confound audit).',
          text: lbl,
        });
        const row = card.querySelector('.pills');
        if (row && !row.querySelector('[href$="#jikan-confound"]')) row.appendChild(pill);
      };
      if (window.__animetopRevSrcMap) {
        applyRevSrc(window.__animetopRevSrcMap);
      } else if (!window.__animetopRevSrcPromise) {
        window.__animetopRevSrcPromise = fetch(`${SITE_BASE}/api/v1/rev-source-map.json`)
          .then((r) => (r.ok ? r.json() : null))
          .then((m) => { window.__animetopRevSrcMap = m || {}; return window.__animetopRevSrcMap; })
          .catch(() => { window.__animetopRevSrc = null; return null; });
        window.__animetopRevSrcPromise.then(applyRevSrc);
      } else {
        window.__animetopRevSrcPromise.then(applyRevSrc);
      }
    }
    const zgVal = detail.genre_z ?? null;
    if (zgVal != null) {
      extraPills.push(mkEl('span', { class: 'pill zg', text: `z_genre ${Number(zgVal) >= 0 ? '+' : ''}${Number(zgVal).toFixed(2)}` }));
    }
    const ewVal = (cult.z_east != null && cult.z_west != null) ? (Number(cult.z_east) - Number(cult.z_west)) : null;
    if (ewVal != null && Number.isFinite(ewVal)) {
      extraPills.push(mkEl('span', { class: 'pill zg', title: 'East vs West Z-score gap', text: `E−W ${ewVal >= 0 ? '+' : ''}${ewVal.toFixed(2)}` }));
      if (Math.abs(ewVal) >= 0.6) {
        const isEast = ewVal >= 0.6;
        extraPills.push(mkEl('span', {
          class: `pill ${isEast ? 'gem' : 'cn'}`,
          title: isEast ? 'Strong East preference (|E−W| ≥ 0.6)' : 'Strong West preference (|E−W| ≥ 0.6)',
          text: isEast ? 'East Cult' : 'West Fav',
        }));
      }
    }
    const si = detail.sequel_info;
    if (si && si.is_sequel) {
      const sDepth = Math.max(1, Number(si.depth || 1));
      const disc = Number(si.discount || 0);
      const sTip = `Within-IP sequel audit (n=560): MAL +0.080 vs CQI −0.207 (ex-funnel −0.132)${disc > 0 ? `; funnel disc −${disc.toFixed(3)}` : ''}`;
      extraPills.push(mkEl('span', { class: 'pill dis', title: sTip, text: `Sequel S${sDepth + 1}` }));
    }
    const revVal = detail.rev_adj ?? null;
    if (revVal != null && Number.isFinite(Number(revVal))) {
      const revNum = Number(revVal);
      const yrNum = Number(detail.year || 0);
      const is2020sDrift = yrNum >= 2020 && revNum < -0.05;
      extraPills.push(mkEl('span', {
        class: `pill ${revNum >= 0 ? 'gem' : 'cn'}`,
        title: is2020sDrift
          ? 'Mean-centered review lift. Caution: in 2020s titles rev_adj flips weakly against East consensus (see /story/).'
          : 'Mean-centered review sentiment lift',
        text: `rev ${revNum >= 0 ? '+' : ''}${revNum.toFixed(2)}`,
      }));
      if (is2020sDrift) {
        extraPills.push(mkEl('a', {
          class: 'pill dis',
          style: 'text-decoration:none',
          href: 'https://artemchik103.github.io/animetop/story/',
          target: '_blank',
          rel: 'noopener noreferrer',
          title: '2020s rev_adj drift: negative recent review lift reduces agreement with East consensus. Toggle rev_adj OFF on / or /catalog/.',
          text: '⚠ 2020s drift · Story ↗',
        }));
      }
    }
    const ebW = detail.rev_shrink_w ?? null;
    const ebRaw = detail.rev_adj_raw ?? null;
    if (ebW != null && Number.isFinite(Number(ebW)) && Number(ebW) < 0.999) {
      const ebTip = `EB shrinkage weight (eb_log_members k=3.0)${ebRaw != null ? `: ${Number(ebRaw) >= 0 ? '+' : ''}${Number(ebRaw).toFixed(3)} → ${Number(revVal || 0) >= 0 ? '+' : ''}${Number(revVal || 0).toFixed(3)}` : ''}`;
      extraPills.push(mkEl('span', { class: 'pill zg', title: ebTip, text: `EB ${Math.round(Number(ebW) * 100)}%` }));
    }
    const mr = detail.mal_reactions;
    if (mr && Number(mr.overall || 0) > 0) {
      const ov = Number(mr.overall);
      const ovTxt = ov >= 1000 ? `${(ov / 1000).toFixed(1)}k` : String(ov);
      const mf = Number(mr.meme_filtered || 0);
      const bks = mr.buckets || {};
      const topEntry = Object.entries(bks).filter(([, c]) => Number(c) > 0).sort((a, b) => Number(b[1]) - Number(a[1]))[0];
      const topLbl = topEntry ? ` · top: ${topEntry[0]}` : '';
      extraPills.push(mkEl('span', {
        class: `pill ${mf > 0 ? 'dis' : 'zg'}`,
        title: `MAL review reactions (${mr.reviews_with_rx || 0} revs${topLbl})${mf > 0 ? `; anti-meme damped: ${mf}` : ''}`,
        text: `RX ${ovTxt}${mf > 0 ? ` · -${mf}m` : ''}`,
      }));
    }
    const disVal = detail.absa_disagreement ?? null;
    const modelCnt = Array.isArray(detail.absa_models) ? detail.absa_models.length : 0;
    const disNum = disVal != null && Number.isFinite(Number(disVal)) ? Number(disVal) : null;
    if (disNum != null) {
      extraPills.push(mkEl('span', {
        class: `pill ${disNum > 1.5 ? 'cn' : 'dis'}`,
        title: `${disNum > 1.5 ? 'High inter-model disagreement (>1.5): Qwen and Gemini diverge sharply on review tone' : 'Inter-model 5D ABSA disagreement'}${modelCnt >= 2 ? ' (2 blind models)' : ''}`,
        text: `${disNum > 1.5 ? '⚠ 2M disagree ' : ''}±${disNum.toFixed(2)}${modelCnt >= 2 && disNum <= 1.5 ? ' · 2M' : ''}`,
      }));
    }
    const ctNorm = String(detail.confidence_tier || 'medium').toLowerCase();
    const mBand = ctNorm === 'high' ? 0.43 : ctNorm === 'low' ? 0.46 : 0.52;
    extraPills.push(mkEl('span', {
      class: 'pill zg',
      title: '5-fold OOF Mondrian 90% cross-platform interval (EB-smoothed low tier)',
      text: `conf90 ±${mBand.toFixed(2)}`,
    }));
    const decInfo = cachedDecayLookup?.[String(detail.mal_id || detail.id || '')] || null;
    if (decInfo && decInfo.drift != null) {
      extraPills.push(mkEl('span', {
        class: `pill ${decInfo.band === 'decay_risk' ? 'dis' : decInfo.band === 'sleeper_rise' ? 'gem' : 'zg'}`,
        title: 'OOT 2–4y aging / mean-reversion forecast (clean 2006–2019 Ridge)',
        text: `2–4Y ${Number(decInfo.drift) >= 0 ? '+' : ''}${Number(decInfo.drift).toFixed(2)}`,
      }));
    }
    const arbInfo = cachedArbLookup?.[String(detail.mal_id || detail.id || '')] || null;
    if (arbInfo) {
      const arbLbl = arbInfo.v === 'gemini' ? 'Gemini' : arbInfo.v === 'qwen' ? 'Qwen' : 'Tie';
      extraPills.push(mkEl('a', {
        class: 'pill cn',
        style: 'text-decoration:none',
        href: 'https://artemchik103.github.io/animetop/lab/#guess-who-agreed',
        target: '_blank',
        rel: 'noopener noreferrer',
        title: `3rd-model blind arbitration (${arbInfo.m || 'gpt-oss-120b'}): Qwen ${arbInfo.q} / Gemini ${arbInfo.g} / Arb ${arbInfo.a} — click to play quiz`,
        text: `3M Arb → ${arbLbl} ↗`,
      }));
    }
    if (extraPills.length) {
      card.appendChild(mkEl('div', { class: 'pills' }, extraPills));
    }

    const plats = [
      ['BGM', cult.bangumi],
      ['ADB', cult.anidb],
      ['FM', cult.filmarks],
    ].filter(([, v]) => v != null);
    if (plats.length) {
      card.appendChild(mkEl('div', { class: 'plats' }, plats.map(([k, v]) => mkEl('span', null, [mkEl('b', { text: k }), ` ${Number(v).toFixed(2)}`]))));
    }

    const asp = detail.aspects || {};
    const dims = [
      ['Plot', asp.plot],
      ['Anim', asp.animation],
      ['Sound', asp.sound],
      ['Cast', asp.characters],
      ['Pace', asp.pacing],
    ];
    if (dims.some(([, v]) => v != null)) {
      card.appendChild(mkEl('div', { class: 'asp' }, dims.map(([lbl, v]) => {
        const fv = typeof v === 'object' && v != null ? v.score : v;
        const pct = fv != null ? Math.max(8, Math.min(100, ((Number(fv) - 4) / 6) * 100)) : 0;
        return mkEl('div', { class: 'arow' }, [
          mkEl('span', { text: lbl }),
          mkEl('div', { class: 'bar' }, [mkEl('i', { style: `width:${pct}%` })]),
          mkEl('b', { text: fv != null ? Number(fv).toFixed(1) : '—' }),
        ]);
      })));
    }

    const rawWhy = activeLang === 'en'
      ? (detail.why_loved_en || detail.why_loved || '')
      : (detail.why_loved || detail.why_loved_en || '');
    if (rawWhy) card.appendChild(mkEl('div', { class: 'why', text: rawWhy }));

    const rawMc = activeLang === 'en'
      ? (detail.main_complaint_en || '')
      : (detail.main_complaint || detail.main_complaint_en || '');
    if (rawMc) {
      card.appendChild(mkEl('div', {
        class: 'why',
        style: 'border-left-color:#fb7185;color:#fecdd3;margin-top:4px',
        text: `${activeLang === 'en' ? 'Flaw: ' : 'Минус: '}${rawMc}`,
      }));
    }
  }

  function renderCardInto(card, malId, entry, compact = false, detail = null) {
    card.replaceChildren();
    const cqi = getScore(entry);
    const mal = Number(entry.m ?? 0);
    const delta = Number((cqi - mal).toFixed(2));
    const deltaSign = delta >= 0 ? '+' : '';
    const presetTag = PRESET_LABELS[activePreset] || 'Curator';

    const topKids = [mkEl('span', { class: 'brand', text: `Honest CQI · ${presetTag}` })];
    if (!compact) {
      topKids.push(mkEl('button', { class: 'close', type: 'button', 'aria-label': 'Close', text: '×' }));
    }
    card.appendChild(mkEl('div', { class: 'top' }, topKids));

    if (compact && entry.en) {
      card.appendChild(mkEl('div', { class: 'title', text: entry.en }));
    }
    card.appendChild(mkEl('div', { class: 'row' }, [
      mkEl('span', { class: 'score', text: cqi.toFixed(2) }),
      mkEl('span', { class: 'delta', style: `color:${delta >= 0 ? '#34d399' : '#fb7185'}`, text: `${deltaSign}${delta.toFixed(2)} vs MAL` }),
    ]));
    card.appendChild(mkEl('div', { class: 'meta', text: `MAL ${mal.toFixed(2)}${entry.r ? ` • Archive #${entry.r}` : ''}` }));

    const basePills = [];
    const ctRaw = String(detail?.confidence_tier || entry.ct || '').toLowerCase();
    if (ctRaw === 'high') basePills.push(mkEl('span', { class: 'pill conf-hi', text: 'HIGH CONF' }));
    else if (ctRaw === 'low') basePills.push(mkEl('span', { class: 'pill conf-lo', text: 'LOW CONF' }));
    else if (ctRaw === 'medium') basePills.push(mkEl('span', { class: 'pill conf-md', text: 'MED CONF' }));

    const yrNum = Number(detail?.year || entry.y || 0);
    if (yrNum >= 1960 && yrNum <= 2026) {
      const eraLbl = yrNum < 2001 ? 'PRE-2001 +0.50' : yrNum <= 2009 ? '2001–09 +0.37' : yrNum <= 2019 ? '2010–19 +0.21' : '2020–26 −0.14';
      const eraTip = `Era calibration cohort mean (Honest CQI − MAL) across 3,838 titles`;
      basePills.push(mkEl('span', { class: `pill ${yrNum >= 2020 ? 'cn' : 'zg'}`, title: eraTip, text: eraLbl }));
      // v2.27 offline era-equivalent MAL (real decade means from decade_inflation_report.json)
      // BEGIN_SYNCED_DEC_MEANS
      const DEC_MEANS = { 1960: 6.443, 1970: 7.113, 1980: 6.734, 1990: 6.844, 2000: 7.356, 2010: 7.756, 2020: 7.968 };
      // END_SYNCED_DEC_MEANS
      const srcDec = Math.min(2020, Math.max(1960, Math.floor(yrNum / 10) * 10));
      const tgtDec = srcDec >= 2010 ? 1990 : 2020;
      if (mal > 0 && DEC_MEANS[srcDec] != null && DEC_MEANS[tgtDec] != null) {
        const eqMal = Math.max(1, Math.min(10, mal + (DEC_MEANS[tgtDec] - DEC_MEANS[srcDec])));
        basePills.push(mkEl('span', {
          class: 'pill zg',
          title: `MAL ${mal.toFixed(2)} in the ${srcDec}s maps to ~${eqMal.toFixed(2)} in the ${tgtDec}s (observed decade means). Click Story for interactive slider.`,
          text: `≈${eqMal.toFixed(2)} in ${tgtDec}s`,
        }));
      }
    }
    // v2.27 offline paired Remake vs Original pill (16 verified pairs from remake_comparison_audit.json)
    // BEGIN_SYNCED_REMAKE_INDEX
    const REMAKE_INDEX = {
      '2252': ['35120', 'remake', +1.03, +1.06], '35120': ['2252', 'orig', -1.03, -1.06],
      '270': ['777', 'remake', +0.84, +0.84], '777': ['270', 'orig', -0.84, -0.84],
      '144': ['1530', 'remake', +0.75, +0.88], '1530': ['144', 'orig', -0.75, -0.88],
      '121': ['5114', 'remake', +0.60, +0.99], '5114': ['121', 'orig', -0.60, -0.99],
      '5760': ['37520', 'remake', +0.52, +0.96], '37520': ['5760', 'orig', -0.52, -0.96],
      '136': ['11061', 'remake', +0.40, +0.60], '11061': ['136', 'orig', -0.40, -0.60],
      '2229': ['40906', 'remake', +0.20, +0.13], '40906': ['2229', 'orig', -0.20, -0.13],
      '120': ['38680', 'remake', +0.05, +0.51], '38680': ['120', 'orig', -0.05, -0.51],
      '2966': ['51122', 'remake', -0.13, -0.08], '51122': ['2966', 'orig', +0.13, +0.08],
      '210': ['59145', 'remake', -0.32, +0.17], '59145': ['210', 'orig', +0.32, -0.17],
      '486': ['35079', 'remake', -0.60, -0.98], '35079': ['486', 'orig', +0.60, +0.98],
      '33': ['52976', 'remake', -0.67, -0.71], '52976': ['33', 'orig', +0.67, +0.71],
      '6': ['52093', 'remake', -0.72, -0.39], '52093': ['6', 'orig', +0.72, +0.39],
      '30': ['2759', 'remake', -0.73, -0.37], '2759': ['30', 'orig', +0.73, +0.37],
      '45': ['50613', 'remake', -0.78, -0.64], '50613': ['45', 'orig', +0.78, +0.64],
      '820': ['31433', 'remake', -1.04, -1.52], '31433': ['820', 'orig', +1.04, +1.52],
    };
    // END_SYNCED_REMAKE_INDEX
    const rmHit = REMAKE_INDEX[String(malId)];
    if (rmHit) {
      const [otherId, kind, dCqi, dMal] = rmHit;
      const lbl = `${kind === 'remake' ? 'vs Remake' : 'vs Orig'} ${dCqi >= 0 ? '+' : ''}${dCqi.toFixed(2)} CQI`;
      basePills.push(mkEl('a', {
        class: `pill ${dCqi >= 0 ? 'gem' : 'dis'}`,
        style: 'text-decoration:none',
        href: `${SITE_BASE}/versus/?a=${encodeURIComponent(malId)}&b=${encodeURIComponent(otherId)}`,
        target: '_blank',
        rel: 'noopener noreferrer',
        title: `Paired remake audit: ${kind} ΔCQI=${dCqi >= 0 ? '+' : ''}${dCqi.toFixed(2)} vs ΔMAL=${dMal >= 0 ? '+' : ''}${dMal.toFixed(2)}. Click to open 1v1.`,
        text: lbl,
      }));
    }

    const badges = Array.isArray(entry.b) ? entry.b : [];
    for (const b of badges) {
      basePills.push(mkEl('span', { class: `pill ${b === 'GEM' ? 'gem' : 'cn'}`, text: b === 'GEM' ? 'HIDDEN GEM' : 'DONGHUA' }));
    }
    if (!detail && entry.zg != null) {
      basePills.push(mkEl('span', { class: 'pill zg', text: `z_genre ${Number(entry.zg) >= 0 ? '+' : ''}${Number(entry.zg).toFixed(2)}` }));
    }
    if (basePills.length) card.appendChild(mkEl('div', { class: 'pills' }, basePills));

    appendDetailExtraNodes(card, detail);

    if (!compact) {
      const sqlHash = encodeSqlHash(`SELECT global_rank, title_en, year, studio, ROUND(mal_score, 2) AS mal, ROUND(cqi_rank, 2) AS cqi, ROUND(delta_vs_mal, 2) AS delta FROM anime WHERE mal_id = ${Number(malId)};`);
      const lp = activeLang === 'ru' ? '/ru' : '';
      card.appendChild(mkEl('div', { class: 'actions' }, [
        mkEl('a', { class: 'link', href: `${SITE_BASE}${lp}/anime/${encodeURIComponent(malId)}/`, target: '_blank', rel: 'noopener noreferrer', text: 'Audit →' }),
        mkEl('a', { class: 'link cmp', href: `${SITE_BASE}${lp}/versus/?a=${encodeURIComponent(malId)}`, target: '_blank', rel: 'noopener noreferrer', text: '1v1 ⚔' }),
        mkEl('a', { class: 'link ins', href: `${SITE_BASE}${lp}/catalog/?backlog=${encodeURIComponent(malId)}`, target: '_blank', rel: 'noopener noreferrer', text: '+ Backlog' }),
        sqlHash ? mkEl('a', { class: 'link', href: `${SITE_BASE}${lp}/developers/#sql=${sqlHash}`, target: '_blank', rel: 'noopener noreferrer', text: 'SQL' }) : null,
        mkEl('a', { class: 'link', href: `${SITE_BASE}${lp}/franchises/`, target: '_blank', rel: 'noopener noreferrer', text: 'Order' }),
      ]));
    }
  }

  const CARD_CSS = `
    .card {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: rgba(9, 13, 22, 0.97);
      color: #f1f5f9;
      border: 1px solid #334155;
      border-left: 3px solid #6366f1;
      border-radius: 14px;
      padding: 11px 13px;
      min-width: 224px;
      max-width: 292px;
      box-shadow: 0 18px 40px rgba(0,0,0,0.48);
      backdrop-filter: blur(8px);
      line-height: 1.3;
    }
    .top { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 4px; }
    .brand { font-size: 10px; font-weight: 800; letter-spacing: 0.05em; color: #818cf8; text-transform: uppercase; }
    .title { font-size: 12px; font-weight: 700; color: #f8fafc; margin-bottom: 4px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .close { background: transparent; border: none; color: #64748b; font-size: 16px; line-height: 1; cursor: pointer; padding: 0 2px; }
    .close:hover { color: #f8fafc; }
    .row { display: flex; align-items: baseline; gap: 9px; font-variant-numeric: tabular-nums; }
    .score { font-size: 23px; font-weight: 900; color: #34d399; }
    .delta { font-size: 12px; font-weight: 700; }
    .meta { font-size: 11px; color: #94a3b8; margin-top: 2px; }
    .pills { display: flex; gap: 5px; margin-top: 6px; flex-wrap: wrap; }
    .pill { font-size: 9px; font-weight: 800; padding: 2px 6px; border-radius: 6px; letter-spacing: 0.04em; }
    .gem { background: rgba(16,185,129,0.2); color: #6ee7b7; border: 1px solid rgba(16,185,129,0.4); }
    .cn { background: rgba(244,63,94,0.2); color: #fda4af; border: 1px solid rgba(244,63,94,0.4); }
    .zg { background: rgba(99,102,241,0.18); color: #c7d2fe; border: 1px solid rgba(99,102,241,0.4); }
    .dis { background: rgba(245,158,11,0.18); color: #fcd34d; border: 1px solid rgba(245,158,11,0.4); }
    .conf-hi { background: rgba(16,185,129,0.18); color: #6ee7b7; border: 1px solid rgba(16,185,129,0.4); }
    .conf-md { background: rgba(245,158,11,0.14); color: #fcd34d; border: 1px solid rgba(245,158,11,0.35); }
    .conf-lo { background: rgba(244,63,94,0.16); color: #fda4af; border: 1px solid rgba(244,63,94,0.38); }
    .plats { display: flex; gap: 8px; margin-top: 7px; padding-top: 6px; border-top: 1px solid #1e293b; font-size: 10px; color: #cbd5e1; font-variant-numeric: tabular-nums; }
    .plats b { color: #818cf8; margin-right: 2px; }
    .asp { margin-top: 6px; display: flex; flex-direction: column; gap: 3px; }
    .arow { display: grid; grid-template-columns: 36px 1fr 24px; align-items: center; gap: 6px; font-size: 9.5px; color: #94a3b8; }
    .arow b { color: #e2e8f0; text-align: right; font-variant-numeric: tabular-nums; }
    .bar { height: 5px; border-radius: 4px; background: #1e293b; overflow: hidden; }
    .bar i { display: block; height: 100%; border-radius: 4px; background: linear-gradient(90deg, #6366f1, #34d399); }
    .why { margin-top: 6px; font-size: 10px; color: #cbd5e1; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
    .actions { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-top: 8px; }
    .link { display: inline-block; font-size: 11px; font-weight: 700; color: #a5b4fc; text-decoration: none; }
    .link:hover { color: #e0e7ff; text-decoration: underline; }
    .link.cmp { color: #6ee7b7; }
    .link.ins { color: #67e8f9; }
  `;

  async function fetchDetail(malId) {
    if (detailCache.has(malId)) return detailCache.get(malId);
    try {
      const resp = await chrome.runtime.sendMessage({ type: 'GET_DETAIL', malId });
      if (resp?.ok && resp.detail) {
        detailCache.set(malId, resp.detail);
        return resp.detail;
      }
    } catch {
      // ignore detail fetch failure
    }
    return null;
  }

  async function renderPageCard(malId, entry) {
    removePageCard();
    const host = document.createElement('div');
    host.id = PAGE_HOST_ID;
    host.style.cssText = 'position:fixed;bottom:18px;right:18px;z-index:2147483640;';
    const shadow = host.attachShadow({ mode: 'open' });
    const style = document.createElement('style');
    style.textContent = CARD_CSS;
    const card = document.createElement('div');
    card.className = 'card';
    renderCardInto(card, malId, entry, false, detailCache.get(malId) || null);
    card.querySelector('.close')?.addEventListener('click', () => host.remove());
    shadow.appendChild(style);
    shadow.appendChild(card);
    document.body.appendChild(host);

    if (!detailCache.has(malId)) {
      const detail = await fetchDetail(malId);
      if (detail && document.body.contains(host)) {
        renderCardInto(card, malId, entry, false, detail);
        card.querySelector('.close')?.addEventListener('click', () => host.remove());
      }
    }
    const detYear = Number(detailCache.get(malId)?.year || entry?.y || 0);
    if (detYear >= 1970 && detYear <= 2026 && cachedLookup && document.body.contains(host)) {
      const dec0 = Math.floor(detYear / 10) * 10;
      const decScores = Object.values(cachedLookup)
        .filter((e) => e && Number(e.y || 0) >= dec0 && Number(e.y || 0) <= dec0 + 9 && Number(e.cqi || 0) > 0)
        .map((e) => Number(e.cqi));
      const myScore = Number(entry?.cqi || 0);
      if (decScores.length >= 10 && myScore > 0) {
        const beat = decScores.filter((v) => v <= myScore).length;
        const pct = Math.max(1, Math.min(99, Math.round((1 - beat / decScores.length) * 100)));
        const eBadge = document.createElement('div');
        eBadge.textContent = activeLang === 'en' ? `Top ${pct}% of ${dec0}s (n=${decScores.length})` : `Топ-${pct}% ${dec0}-х (n=${decScores.length})`;
        eBadge.style.cssText = 'margin-top:6px;display:inline-block;padding:2px 7px;border-radius:999px;background:#1e1b4b;border:1px solid #6366f1;color:#c7d2fe;font-size:10px;font-weight:700;';
        card.appendChild(eBadge);
      }
    }
    const srcInfo = cachedReadingLookup?.by_anime?.[String(malId)];
    if (srcInfo && document.body.contains(host)) {
      const sBox = document.createElement('a');
      sBox.href = `${SITE_BASE}/${activeLang === 'ru' ? 'ru/' : ''}reading/${srcInfo.id}/`;
      sBox.target = '_blank';
      sBox.rel = 'noopener noreferrer';
      const diffTxt = Number(srcInfo.d || 0) < 0 ? `${Math.abs(Number(srcInfo.d)).toFixed(2)} higher` : `CQI ${Number(srcInfo.cqi).toFixed(2)}`;
      sBox.textContent = activeLang === 'en'
        ? `→ Compare with Source (${srcInfo.cat}): ${diffTxt}`
        : `→ Сравнить с первоисточником (${srcInfo.cat}): ${Number(srcInfo.d || 0) < 0 ? `выше на +${Math.abs(Number(srcInfo.d)).toFixed(2)}` : `CQI ${Number(srcInfo.cqi).toFixed(2)}`}`;
      sBox.style.cssText = 'display:block;margin-top:6px;padding:4px 8px;border-radius:8px;background:#451a03;border:1px solid #f59e0b;color:#fde68a;font-size:10px;font-weight:700;text-decoration:none;';
      card.appendChild(sBox);
    }
    if (document.body.contains(host)) {
      const mdBtn = document.createElement('button');
      mdBtn.type = 'button';
      mdBtn.textContent = activeLang === 'en' ? 'Copy MD Badge' : 'Копировать MD-бейдж';
      mdBtn.style.cssText = 'margin-top:6px;padding:3px 8px;border-radius:7px;background:#0f172a;border:1px solid #475569;color:#cbd5e1;font-size:10px;font-weight:700;cursor:pointer;';
      mdBtn.addEventListener('click', async () => {
        const md = `[![Honest CQI](${SITE_BASE}/badge/${encodeURIComponent(malId)}.svg)](${SITE_BASE}/anime/${encodeURIComponent(malId)}/)`;
        try {
          await navigator.clipboard.writeText(md);
          mdBtn.textContent = activeLang === 'en' ? 'Copied!' : 'Скопировано!';
          setTimeout(() => { mdBtn.textContent = activeLang === 'en' ? 'Copy MD Badge' : 'Копировать MD-бейдж'; }, 1800);
        } catch {
          mdBtn.textContent = 'Copy unavailable';
        }
      });
      card.appendChild(mdBtn);
    }
  }

  function ensureTooltip() {
    if (tooltipHost && document.body.contains(tooltipHost)) return;
    tooltipHost = document.createElement('div');
    tooltipHost.id = TOOLTIP_HOST_ID;
    tooltipHost.style.cssText = 'position:fixed;z-index:2147483645;pointer-events:none;display:none;';
    tooltipShadow = tooltipHost.attachShadow({ mode: 'open' });
    const style = document.createElement('style');
    style.textContent = CARD_CSS;
    const card = document.createElement('div');
    card.className = 'card';
    tooltipShadow.appendChild(style);
    tooltipShadow.appendChild(card);
    document.body.appendChild(tooltipHost);
  }

  function hideTooltip() {
    clearTimeout(hoverTimer);
    activeAnchor = null;
    if (tooltipHost) tooltipHost.style.display = 'none';
  }

  function positionTooltip(clientX, clientY) {
    if (!tooltipHost) return;
    const pad = 16;
    const maxW = 295;
    const maxH = 220;
    const left = Math.min(window.innerWidth - maxW - pad, Math.max(pad, clientX + pad));
    const top = clientY + maxH + pad > window.innerHeight ? Math.max(pad, clientY - maxH - pad) : clientY + pad;
    tooltipHost.style.left = `${left}px`;
    tooltipHost.style.top = `${top}px`;
  }

  function buildReadingTooltipInto(card, row) {
    card.replaceChildren();
    const cqi = Number(row.cqi || 0).toFixed(2);
    const meta = [`conf: ${row.conf || 'low'}`];
    if (row.ref != null) meta.push(`ref ${Number(row.ref).toFixed(2)}`);
    if (row.drop != null) meta.push(`drop ${(Number(row.drop) * 100).toFixed(1)}%`);
    if (row.anime != null) meta.push(`anime ${Number(row.anime).toFixed(2)}`);
    const methPath = activeLang === 'ru' ? '/ru/methodology/#sort-bias' : '/methodology/#sort-bias';
    card.appendChild(mkEl('div', { class: 'top' }, [
      mkEl('span', { class: 'brand', style: 'color:#fbbf24', text: `Reading CQI · ${row.cat || 'manga'}` }),
      mkEl('a', {
        href: `https://artemchik103.github.io/animetop${methPath}`,
        target: '_blank',
        rel: 'noopener',
        style: 'color:#94a3b8;font-size:10px;text-decoration:underline',
        text: activeLang === 'en' ? 'Why sort=newest?' : 'Почему sort=newest?',
      }),
    ]));
    card.appendChild(mkEl('div', { class: 'row' }, [mkEl('span', { class: 'score', style: 'color:#34d399', text: cqi })]));
    card.appendChild(mkEl('div', { class: 'meta', text: meta.join(' • ') }));

    const extraPills = [];
    if (row.am != null) {
      const mLbl = Number(row.am) >= 2 ? '2M' : Number(row.am) === 1 ? '1M' : 'prose';
      extraPills.push(mkEl('span', { class: `pill ${Number(row.am) >= 2 ? 'zg' : 'dis'}`, text: `ABSA ${mLbl}` }));
    }
    if (row.ars === 'bgm') {
      const zhTip = activeLang === 'en' ? 'Bangumi ZH comments (raw; n=60 within-title shift +0.555, KW p=0.714)' : 'Комментарии Bangumi ZH (сырые; сдвиг +0.555, n=60, KW p=0.714)';
      extraPills.push(mkEl('span', { class: 'pill dis', title: zhTip, text: 'ZH +0.555' }));
    }
    if (row.mae != null) {
      const d = Number(row.mae);
      extraPills.push(mkEl('span', { class: `pill ${d < 0.5 ? 'zg' : 'dis'}`, text: `MAE ${d.toFixed(2)}` }));
    }
    if (row.rx && Number(row.rx.o || 0) > 0) {
      const ov = Number(row.rx.o);
      const ovTxt = ov >= 1000 ? `${(ov / 1000).toFixed(1)}k` : String(ov);
      const mf = Number(row.rx.m || 0);
      extraPills.push(mkEl('span', {
        class: `pill ${mf > 0 ? 'dis' : 'zg'}`,
        text: `RX ${ovTxt}${row.rx.t ? ` · ${row.rx.t}` : ''}${mf > 0 ? ` · -${mf}m` : ''}`,
      }));
    }
    if (extraPills.length) card.appendChild(mkEl('div', { class: 'pills' }, extraPills));

    const asp = row.asp && typeof row.asp === 'object' ? row.asp : null;
    if (asp) {
      const aItems = [['Plot', asp.plot], ['Art', asp.art], ['World', asp.worldbuilding], ['Cast', asp.characters], ['Pace', asp.pacing]].filter(([, v]) => v != null);
      if (aItems.length) {
        card.appendChild(mkEl('div', { class: 'asp' }, aItems.map(([lbl, v]) => {
          const pct = Math.max(8, Math.min(100, ((Number(v) - 4) / 6) * 100));
          return mkEl('div', { class: 'arow' }, [
            mkEl('span', { text: lbl }),
            mkEl('div', { class: 'bar' }, [mkEl('i', { style: `width:${pct}%` })]),
            mkEl('b', { text: Number(v).toFixed(1) }),
          ]);
        })));
      }
    }
    const rawWhy = activeLang === 'en' ? (row.why_en || row.why || '') : (row.why || row.why_en || '');
    if (rawWhy) card.appendChild(mkEl('div', { class: 'why', text: String(rawWhy).slice(0, 140) }));
    const rawMc = row.mc_en || '';
    if (rawMc) {
      card.appendChild(mkEl('div', {
        class: 'why',
        style: 'border-left-color:#fb7185;color:#fecdd3;margin-top:4px',
        text: `${activeLang === 'en' ? 'Flaw: ' : 'Минус: '}${String(rawMc).slice(0, 140)}`,
      }));
    }
  }

  function setupHoverListener() {
    document.addEventListener(
      'mouseover',
      (e) => {
        if (!isEnabled || !cachedLookup) return;
        const rawA = e.target?.closest?.('a[href]');
        const cardA = !rawA ? e.target?.closest?.(CARD_CONTAINER_SEL)?.querySelector?.('a[href]') : null;
        const a = rawA || cardA;
        if (!a || a === activeAnchor) return;
        const parsed = parseAnimeIdFromUrl(a.href);
        if (!parsed || SUBROUTE_RE.test(parsed.path || '')) {
          const rParsed = parseReadingIdFromUrl(a.href);
          const rRow = resolveReadingRow(rParsed);
          if (!rRow || Number(rRow.cqi || 0) <= 0) return;
          activeAnchor = a;
          const cx = e.clientX;
          const cy = e.clientY;
          clearTimeout(hoverTimer);
          hoverTimer = setTimeout(() => {
            ensureTooltip();
            const card = tooltipShadow.querySelector('.card');
            if (!card) return;
            buildReadingTooltipInto(card, rRow);
            positionTooltip(cx, cy);
            tooltipHost.style.display = 'block';
          }, 120);
          return;
        }
        const resolved = resolveEntry(parsed);
        if (!resolved) return;
        activeAnchor = a;
        const cx = e.clientX;
        const cy = e.clientY;
        clearTimeout(hoverTimer);
        hoverTimer = setTimeout(async () => {
          ensureTooltip();
          const card = tooltipShadow.querySelector('.card');
          if (!card) return;
          renderCardInto(card, resolved.malId, resolved.entry, true, detailCache.get(resolved.malId) || null);
          positionTooltip(cx, cy);
          tooltipHost.style.display = 'block';
          if (!detailCache.has(resolved.malId)) {
            const detail = await fetchDetail(resolved.malId);
            if (detail && activeAnchor === a && tooltipHost.style.display === 'block') {
              renderCardInto(card, resolved.malId, resolved.entry, true, detail);
            }
          }
        }, 120);
      },
      { passive: true }
    );
    document.addEventListener('mousemove', (e) => {
      if (tooltipHost && tooltipHost.style.display === 'block') positionTooltip(e.clientX, e.clientY);
    }, { passive: true });
    document.addEventListener('mouseout', (e) => {
      if (activeAnchor && (!e.relatedTarget || !activeAnchor.contains(e.relatedTarget))) hideTooltip();
    }, { passive: true });
  }

  function passesChipFilters(entry) {
    if (!entry) return false;
    if (hideLowConf && String(entry.ct || '').toLowerCase() === 'low') return false;
    if (hideMv && Number(entry.mv || 0) === 1) return false;
    if (minDelta > 0) {
      const delta = getScore(entry) - Number(entry.m ?? 0);
      if (delta < minDelta) return false;
    }
    return true;
  }

  function isListPage() {
    const site = detectSite(location.hostname);
    return (site === 'mal' || site === 'anilist' || site === 'shikimori') && LIST_PAGE_RE.test(location.pathname || '');
  }

  function appendListMetaPills(container, resolved) {
    if (!container || container.querySelector('.animetop-cqi-meta-group')) return;
    const entry = resolved.entry || {};
    const isGem = Array.isArray(entry.b) && entry.b.includes('GEM');
    const ctLow = String(entry.ct || '').toLowerCase();
    const isLow = ctLow === 'low';
    const isHigh = ctLow === 'high';
    const srcInfo = cachedReadingLookup?.by_anime?.[String(resolved.malId)];
    const wrap = document.createElement('span');
    wrap.className = 'animetop-cqi-inline-chip animetop-cqi-meta-group';
    wrap.style.cssText = 'display:inline-flex;align-items:center;gap:4px;margin-left:4px;vertical-align:middle;';
    if (isGem) {
      const gem = document.createElement('span');
      gem.textContent = 'GEM';
      gem.title = 'Hidden niche gem (Honest CQI)';
      gem.style.cssText = 'padding:1px 4px;border-radius:4px;font-size:9px;font-weight:800;background:rgba(16,185,129,0.22);color:#34d399;border:1px solid rgba(52,211,153,0.45);';
      wrap.appendChild(gem);
    }
    if (isHigh) {
      const hi = document.createElement('span');
      hi.textContent = 'HIGH';
      hi.title = 'High cross-platform confidence (multi-platform verified)';
      hi.style.cssText = 'padding:1px 4px;border-radius:4px;font-size:9px;font-weight:800;background:rgba(16,185,129,0.14);color:#6ee7b7;border:1px solid rgba(16,185,129,0.38);';
      wrap.appendChild(hi);
    } else if (isLow) {
      const low = document.createElement('span');
      low.textContent = 'LOW';
      low.title = 'Low cross-platform confidence (few observed platforms)';
      low.style.cssText = 'padding:1px 4px;border-radius:4px;font-size:9px;font-weight:800;background:rgba(245,158,11,0.2);color:#fbbf24;border:1px solid rgba(251,191,36,0.45);';
      wrap.appendChild(low);
    }
    if (srcInfo && srcInfo.id) {
      const srcLink = document.createElement('a');
      srcLink.href = `${SITE_BASE}/${activeLang === 'ru' ? 'ru/' : ''}reading/${encodeURIComponent(String(srcInfo.id))}/`;
      srcLink.target = '_blank';
      srcLink.rel = 'noopener noreferrer';
      const adVal = Number(srcInfo.d || 0);
      srcLink.textContent = `SRC ${adVal >= 0 ? '+' : ''}${adVal.toFixed(1)}`;
      srcLink.title = activeLang === 'ru'
        ? `Первоисточник (${srcInfo.cat || 'manga'}): R-CQI ${Number(srcInfo.cqi || 0).toFixed(2)}, Δ адаптации ${adVal >= 0 ? '+' : ''}${adVal.toFixed(2)}`
        : `Source (${srcInfo.cat || 'manga'}): R-CQI ${Number(srcInfo.cqi || 0).toFixed(2)}, adaptation Δ ${adVal >= 0 ? '+' : ''}${adVal.toFixed(2)}`;
      srcLink.style.cssText = 'padding:1px 4px;border-radius:4px;font-size:9px;font-weight:700;text-decoration:none;background:rgba(245,158,11,0.16);color:#fcd34d;border:1px solid rgba(245,158,11,0.4);';
      srcLink.addEventListener('click', (e) => e.stopPropagation());
      wrap.appendChild(srcLink);
    }
    const cmp = document.createElement('a');
    cmp.href = `${SITE_BASE}/versus/?a=${encodeURIComponent(resolved.malId)}`;
    cmp.target = '_blank';
    cmp.rel = 'noopener noreferrer';
    cmp.textContent = '1v1';
    cmp.title = 'Compare in AnimeTop 1v1 Arena';
    cmp.style.cssText = 'padding:1px 4px;border-radius:4px;font-size:9px;font-weight:700;text-decoration:none;background:rgba(99,102,241,0.2);color:#a5b4fc;border:1px solid rgba(129,140,248,0.4);';
    cmp.addEventListener('click', (e) => e.stopPropagation());
    const blLink = document.createElement('a');
    blLink.href = `${SITE_BASE}/catalog/?backlog=${encodeURIComponent(resolved.malId)}`;
    blLink.target = '_blank';
    blLink.rel = 'noopener noreferrer';
    blLink.textContent = '+BL';
    blLink.title = 'Save to AnimeTop Plan to Watch backlog';
    blLink.style.cssText = 'padding:1px 4px;border-radius:4px;font-size:9px;font-weight:700;text-decoration:none;background:rgba(16,185,129,0.16);color:#6ee7b7;border:1px solid rgba(52,211,153,0.4);';
    blLink.addEventListener('click', (e) => e.stopPropagation());
    wrap.append(cmp, blLink);
    container.appendChild(wrap);
  }

  function maybeInjectListBar() {
    const prev = document.getElementById(LIST_BAR_ID);
    if (!isListPage() || !isEnabled || !cachedLookup) {
      if (prev) prev.remove();
      return;
    }
    if (prev) return;
    const bar = document.createElement('div');
    bar.id = LIST_BAR_ID;
    bar.style.cssText = 'position:fixed;bottom:16px;right:16px;z-index:2147483640;display:flex;align-items:center;gap:6px;padding:7px 10px;border-radius:12px;background:rgba(9,13,22,0.94);border:1px solid rgba(99,102,241,0.45);box-shadow:0 8px 24px rgba(0,0,0,0.45);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;font-size:11px;color:#e2e8f0;';
    const title = document.createElement('span');
    title.textContent = 'Honest CQI';
    title.style.cssText = 'font-weight:800;color:#818cf8;margin-right:2px;';
    const gemBtn = document.createElement('button');
    gemBtn.type = 'button';
    gemBtn.textContent = 'Highlight GEMs';
    gemBtn.style.cssText = 'padding:4px 8px;border-radius:7px;border:1px solid rgba(52,211,153,0.45);background:rgba(6,78,59,0.55);color:#6ee7b7;font-size:11px;font-weight:700;cursor:pointer;';
    gemBtn.addEventListener('click', () => {
      gemsHighlighted = !gemsHighlighted;
      gemBtn.textContent = gemsHighlighted ? 'Clear GEMs' : 'Highlight GEMs';
      document.querySelectorAll(`[${LIST_ROW_ATTR}]`).forEach((row) => {
        const isGemRow = row.getAttribute(LIST_ROW_ATTR) === 'gem';
        row.style.outline = gemsHighlighted && isGemRow ? '2px solid rgba(52,211,153,0.85)' : '';
        row.style.opacity = gemsHighlighted && !isGemRow ? '0.42' : '';
      });
    });
    const link = document.createElement('a');
    link.href = `${SITE_BASE}/catalog/`;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    link.textContent = 'Catalog ↗';
    link.style.cssText = 'padding:4px 8px;border-radius:7px;border:1px solid rgba(148,163,184,0.35);background:rgba(30,41,59,0.8);color:#cbd5e1;font-size:11px;font-weight:600;text-decoration:none;';
    const site = detectSite(location.hostname);
    if (site === 'anilist' || site === 'shikimori') {
      const mUser = site === 'anilist'
        ? (location.pathname || '').match(/^\/user\/([^/]+)\/animelist/i)
        : (location.pathname || '').match(/^\/([^/]+)\/list\/anime/i);
      if (mUser && mUser[1]) {
        const dnaBtn = document.createElement('a');
        dnaBtn.href = `${SITE_BASE}/dna/?sync=${site}&user=${encodeURIComponent(decodeURIComponent(mUser[1]))}`;
        dnaBtn.target = '_blank';
        dnaBtn.rel = 'noopener noreferrer';
        dnaBtn.textContent = 'Sync → DNA';
        dnaBtn.style.cssText = 'padding:4px 8px;border-radius:7px;border:1px solid rgba(232,121,249,0.5);background:rgba(112,26,117,0.45);color:#f5d0fe;font-size:11px;font-weight:700;text-decoration:none;';
        bar.append(title, gemBtn, dnaBtn, link);
        document.body.appendChild(bar);
        return;
      }
    }
    bar.append(title, gemBtn, link);
    document.body.appendChild(bar);
  }

  function makeChipElement(resolved, overlay = false) {
    const cqi = getScore(resolved.entry);
    const delta = Number((cqi - Number(resolved.entry.m ?? 0)).toFixed(2));
    const chip = document.createElement('span');
    chip.className = overlay ? 'animetop-cqi-inline-chip animetop-cqi-cover-chip' : 'animetop-cqi-inline-chip';
    chip.textContent = `CQI ${cqi.toFixed(2)}`;
    chip.title = `Honest CQI (${PRESET_LABELS[activePreset] || 'Curator'}) ${cqi.toFixed(2)} (${delta >= 0 ? '+' : ''}${delta.toFixed(2)} vs MAL)${resolved.entry.r ? ` • #${resolved.entry.r}` : ''}`;
    const colorCss = overlay
      ? (delta >= 0.05
          ? 'background:rgba(6,78,59,0.92);color:#6ee7b7;border:1px solid rgba(52,211,153,0.65)'
          : delta <= -0.05
            ? 'background:rgba(136,19,55,0.92);color:#fda4af;border:1px solid rgba(251,113,133,0.65)'
            : 'background:rgba(30,27,75,0.92);color:#c7d2fe;border:1px solid rgba(129,140,248,0.65)')
      : (delta >= 0.05
          ? 'background:rgba(16,185,129,0.18);color:#10b981;border:1px solid rgba(16,185,129,0.38)'
          : delta <= -0.05
            ? 'background:rgba(244,63,94,0.16);color:#f43f5e;border:1px solid rgba(244,63,94,0.35)'
            : 'background:rgba(99,102,241,0.18);color:#818cf8;border:1px solid rgba(99,102,241,0.35)');
    chip.style.cssText = (overlay
      ? [
          'position:absolute',
          'top:6px',
          'left:6px',
          'z-index:20',
          'pointer-events:none',
          'padding:2px 6px',
          'border-radius:6px',
          'font-size:10px',
          'font-weight:800',
          'line-height:1.25',
          'font-variant-numeric:tabular-nums',
          'box-shadow:0 2px 8px rgba(0,0,0,0.45)',
          colorCss,
        ]
      : [
          'display:inline-block',
          'margin-left:5px',
          'padding:1px 5px',
          'border-radius:5px',
          'font-size:10px',
          'font-weight:800',
          'line-height:1.3',
          'vertical-align:middle',
          'font-variant-numeric:tabular-nums',
          colorCss,
        ]
    ).join(';');
    return chip;
  }

  async function annotateVisibleLinks() {
    if (!isEnabled || !cachedLookup) return;
    // Pass 1: Cover-image cards on Shikimori & AniList (and catalog card grids)
    const coverAnchors = Array.from(document.querySelectorAll(`a.cover[href]:not([${BADGE_ATTR}]), article.c-anime a[href]:not([${BADGE_ATTR}]), .b-catalog_entry a[href]:not([${BADGE_ATTR}]), .media-card a[href]:not([${BADGE_ATTR}]), .entry-card a[href]:not([${BADGE_ATTR}]), .seasonal-anime a[href]:not([${BADGE_ATTR}])`));
    for (const a of coverAnchors) {
      if (a.closest(`#${PAGE_HOST_ID}`)) {
        a.setAttribute(BADGE_ATTR, '1');
        continue;
      }
      const isCover = a.classList.contains('cover') || Boolean(a.querySelector('img'));
      if (!isCover) continue;
      a.setAttribute(BADGE_ATTR, '1');
      const card = a.closest(CARD_CONTAINER_SEL) || a;
      if (card.getAttribute(CARD_BADGE_ATTR) === '1') continue;
      const parsed = parseAnimeIdFromUrl(a.href);
      if (!parsed || SUBROUTE_RE.test(parsed.path || '')) continue;
      const resolved = resolveEntry(parsed);
      if (!resolved || !passesChipFilters(resolved.entry)) continue;
      card.setAttribute(CARD_BADGE_ATTR, '1');
      const cs = window.getComputedStyle(a);
      if (cs.position === 'static') a.style.position = 'relative';
      if (cs.display === 'inline') a.style.display = 'inline-block';
      a.appendChild(makeChipElement(resolved, true));
    }

    // Pass 2: Text links (MAL ranking rows, forums, wiki, relation lists, Plan to Watch / animelist rows)
    const listMode = isListPage();
    const anchors = Array.from(document.querySelectorAll(`a[href]:not([${BADGE_ATTR}])`));
    const BATCH = 30;
    for (let i = 0; i < anchors.length; i += BATCH) {
      await new Promise((resolve) =>
        requestAnimationFrame(() => {
          for (const a of anchors.slice(i, i + BATCH)) {
            if (a.getAttribute(BADGE_ATTR) === '1' || a.querySelector('.animetop-cqi-inline-chip')) continue;
            a.setAttribute(BADGE_ATTR, '1');
            if (a.closest(`#${PAGE_HOST_ID}`) || a.closest(`#${LIST_BAR_ID}`) || a.querySelector('img')) continue;
            if (a.closest(`[${CARD_BADGE_ATTR}="1"]`)) continue;
            const txt = (a.textContent || '').trim();
            if (txt.length < 2 || txt.length > 140) continue;
            const parsed = parseAnimeIdFromUrl(a.href);
            if (!parsed || SUBROUTE_RE.test(parsed.path || '')) {
              const rParsed = parseReadingIdFromUrl(a.href);
              const rRow = resolveReadingRow(rParsed);
              if (rRow && Number(rRow.cqi || 0) > 0) {
                const rChip = document.createElement('span');
                rChip.className = 'animetop-cqi-inline-chip animetop-rcqi-chip';
                rChip.textContent = `R-CQI ${Number(rRow.cqi).toFixed(2)}`;
                rChip.title = `AnimeTop Reading Edition (${rRow.cat || 'manga'}) • conf: ${rRow.conf || 'low'}`;
                rChip.style.cssText = 'display:inline-block;margin-left:5px;padding:1px 5px;border-radius:5px;font-size:10px;font-weight:800;line-height:1.3;vertical-align:middle;font-variant-numeric:tabular-nums;background:rgba(245,158,11,0.18);color:#fbbf24;border:1px solid rgba(245,158,11,0.42);';
                a.appendChild(rChip);
              }
              continue;
            }
            const resolved = resolveEntry(parsed);
            if (!resolved || !passesChipFilters(resolved.entry)) continue;
            a.appendChild(makeChipElement(resolved, false));
            if (listMode) {
              const row = a.closest('tr, .list-table-data, .entry, .entry-row, .list-group-item, .user_rate') || a.parentElement;
              const isGem = Array.isArray(resolved.entry.b) && resolved.entry.b.includes('GEM');
              if (row && !row.getAttribute(LIST_ROW_ATTR)) {
                row.setAttribute(LIST_ROW_ATTR, isGem ? 'gem' : 'norm');
              }
              appendListMetaPills(a.parentElement, resolved);
            }
          }
          resolve();
        })
      );
    }
    maybeInjectListBar();
  }

  function updateMalTopButtonLabel() {
    const btn = document.getElementById(SORT_BTN_ID);
    if (!btn) return;
    btn.textContent = malSorted
      ? '↩ Restore original MAL order'
      : `↑↓ Sort visible rows by Honest CQI (${PRESET_LABELS[activePreset] || 'Curator'})`;
  }

  function maybeInjectMalTopSortButton() {
    if (detectSite(location.hostname) !== 'mal') return;
    if (!location.pathname.includes('/topanime.php')) return;
    if (document.getElementById(SORT_BTN_ID)) {
      updateMalTopButtonLabel();
      return;
    }
    const table = document.querySelector('table.top-ranking-table');
    if (!table) return;
    const btn = document.createElement('button');
    btn.id = SORT_BTN_ID;
    btn.type = 'button';
    btn.style.cssText = 'margin:8px 0;padding:7px 14px;border-radius:8px;border:1px solid #4f46e5;background:#1e1b4b;color:#e0e7ff;font-size:12px;font-weight:700;cursor:pointer;';
    updateMalTopButtonLabel();
    btn.textContent = `↑↓ Sort visible rows by Honest CQI (${PRESET_LABELS[activePreset] || 'Curator'})`;
    btn.addEventListener('click', () => {
      const tbody = table.tBodies[0] || table;
      if (!originalMalOrder) {
        originalMalOrder = Array.from(table.querySelectorAll('tr.ranking-list'));
      }
      if (malSorted) {
        for (const r of originalMalOrder) tbody.appendChild(r);
        malSorted = false;
      } else {
        const rows = [...originalMalOrder];
        rows.sort((ra, rb) => {
          const la = ra.querySelector('a[href*="/anime/"]');
          const lb = rb.querySelector('a[href*="/anime/"]');
          const ea = la ? resolveEntry(parseAnimeIdFromUrl(la.href)) : null;
          const eb = lb ? resolveEntry(parseAnimeIdFromUrl(lb.href)) : null;
          const sa = ea ? getScore(ea.entry) : -1;
          const sb = eb ? getScore(eb.entry) : -1;
          return sb - sa;
        });
        for (const r of rows) tbody.appendChild(r);
        malSorted = true;
      }
      updateMalTopButtonLabel();
    });
    table.parentNode.insertBefore(btn, table);
  }

  async function loadData() {
    try {
      const resp = await chrome.runtime.sendMessage({ type: 'GET_CQI_DATA' });
      if (!resp?.ok || !resp.enabled) {
        isEnabled = false;
        removePageCard();
        hideTooltip();
        clearInlineBadges();
        return false;
      }
      isEnabled = true;
      cachedLookup = resp.lookup || {};
      cachedAlLookup = resp.alLookup || {};
      cachedEastLookup = resp.eastLookup || { bangumi: {}, anidb: {}, filmarks: {} };
      cachedReadingLookup = resp.readingLookup || { mal: {}, anilist: {} };
      cachedWinterLookup = resp.winterLookup || { mal: {}, anilist: {} };
      cachedArbLookup = resp.arbLookup || {};
      cachedDecayLookup = resp.decayLookup || {};
      activePreset = resp.preset || 'c';
      activeLang = resp.lang === 'ru' ? 'ru' : 'en';
      hideLowConf = Boolean(resp.hideLowConf);
      hideMv = Boolean(resp.hideMv);
      minDelta = Number(resp.minDelta || 0);
      return true;
    } catch {
      return false;
    }
  }

  function parseReadingIdFromUrl(urlStr) {
    try {
      const u = new URL(urlStr, location.origin);
      const site = detectSite(u.hostname);
      if (!site) return null;
      const path = u.pathname;
      if (site === 'mal') {
        const m = path.match(/^\/manga\/(\d+)(?:\/|$)/);
        return m ? { source: 'mal', id: m[1], path } : null;
      }
      if (site === 'anilist') {
        const m = path.match(/^\/manga\/(\d+)(?:\/|$)/);
        return m ? { source: 'anilist', id: m[1], path } : null;
      }
      if (site === 'shikimori') {
        const m = path.match(/^\/(?:mangas|ranobe)\/[a-z]?(\d+)(?:[-/]|$)/i);
        return m ? { source: 'mal', id: m[1], path } : null;
      }
      if (site === 'mangadex') {
        const m = path.match(/^\/title\/([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})(?:\/|$)/i);
        return m ? { source: 'mangadex', id: m[1].toLowerCase(), path } : null;
      }
      if (site === 'novelupdates') {
        const m = path.match(/^\/series\/([a-z0-9-]+)(?:\/|$)/i);
        return m ? { source: 'slug', id: m[1].toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''), path } : null;
      }
      if (site === 'ranobedb') {
        const m = path.match(/^\/(?:series|book)\/\d+/i);
        if (m) {
          const h1 = (typeof document !== 'undefined' && document.querySelector('h1')?.textContent) || '';
          const sl = h1.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
          return sl.length >= 4 ? { source: 'slug', id: sl, path } : null;
        }
      }
      return null;
    } catch {
      return null;
    }
  }

  function resolveReadingRow(rParsed) {
    if (!rParsed || SUBROUTE_RE.test(rParsed.path || '')) return null;
    const raw = rParsed.source === 'anilist'
      ? cachedReadingLookup?.anilist?.[rParsed.id]
      : rParsed.source === 'mangadex'
        ? cachedReadingLookup?.mangadex?.[rParsed.id]
        : rParsed.source === 'slug'
          ? cachedReadingLookup?.by_slug?.[rParsed.id]
          : cachedReadingLookup?.mal?.[rParsed.id];
    if (typeof raw === 'number' && Array.isArray(cachedReadingLookup?.items)) {
      return cachedReadingLookup.items[raw] || null;
    }
    return raw && typeof raw === 'object' ? raw : null;
  }

  function renderReadingCard(row) {
    removePageCard();
    const host = document.createElement('div');
    host.id = PAGE_HOST_ID;
    host.style.cssText = 'position:fixed;right:18px;bottom:18px;z-index:2147483640;font-family:system-ui,-apple-system,sans-serif;';
    const sh = host.attachShadow({ mode: 'open' });
    const wrap = document.createElement('div');
    wrap.style.cssText = 'background:#0f172a;color:#f8fafc;border:1px solid #f59e0b;border-radius:14px;padding:12px 14px;min-width:220px;box-shadow:0 12px 30px rgba(0,0,0,0.45);font-size:12px;';
    const top = document.createElement('div');
    top.style.cssText = 'display:flex;justify-content:space-between;align-items:center;gap:8px;font-weight:800;color:#fbbf24;text-transform:uppercase;font-size:10px;letter-spacing:0.06em;';
    top.textContent = `Reading CQI • ${row.cat || 'manga'}`;
    const score = document.createElement('div');
    score.style.cssText = 'font-size:24px;font-weight:900;color:#34d399;margin-top:4px;font-family:monospace;';
    score.textContent = Number(row.cqi || 0).toFixed(2);
    const meta = document.createElement('div');
    meta.style.cssText = 'color:#cbd5e1;font-size:11px;margin-top:3px;font-family:monospace;';
    const parts = [`conf: ${row.conf || 'low'}`];
    if (row.ref != null) parts.push(`ref: ${Number(row.ref).toFixed(2)}`);
    if (row.drop != null) parts.push(`drop: ${(Number(row.drop) * 100).toFixed(1)}%`);
    if (row.anime != null) {
      const ad = Number(row.anime) - Number(row.cqi || 0);
      parts.push(`anime: ${Number(row.anime).toFixed(2)} (${ad >= 0 ? '+' : ''}${ad.toFixed(2)})`);
    }
    meta.textContent = parts.join(' • ');
    const adaptBadge = row.anime != null ? document.createElement('div') : null;
    if (adaptBadge) {
      const ad = Number(row.anime) - Number(row.cqi || 0);
      adaptBadge.style.cssText = `display:inline-flex;align-items:center;gap:4px;margin-top:6px;padding:2px 7px;border-radius:6px;font-size:10px;font-weight:800;font-family:monospace;background:${ad >= 0.05 ? 'rgba(16,185,129,0.18);color:#6ee7b7;border:1px solid rgba(16,185,129,0.4);' : ad <= -0.05 ? 'rgba(245,158,11,0.18);color:#fcd34d;border:1px solid rgba(245,158,11,0.4);' : 'rgba(99,102,241,0.18);color:#c7d2fe;border:1px solid rgba(99,102,241,0.4);'}`;
      adaptBadge.textContent = activeLang === 'en'
        ? `Adaptation Δ ${ad >= 0 ? '+' : ''}${ad.toFixed(2)} (${ad >= 0.05 ? 'Anime ≥ Source' : ad <= -0.05 ? 'Read Source First' : 'Parity'})`
        : `Адаптация Δ ${ad >= 0 ? '+' : ''}${ad.toFixed(2)} (${ad >= 0.05 ? 'Аниме ≥ Источник' : ad <= -0.05 ? 'Лучше читать' : 'Паритет'})`;
    }
    const link = document.createElement('a');
    link.href = `${SITE_BASE}/${activeLang === 'ru' ? 'ru/' : ''}reading/${row.id}/`;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    link.textContent = activeLang === 'en' ? 'Open Reading Profile →' : 'Открыть профиль Reading →';
    link.style.cssText = 'display:inline-block;margin-top:8px;color:#38bdf8;font-weight:700;font-size:11px;text-decoration:none;';
    const btnRow = document.createElement('div');
    btnRow.style.cssText = 'display:flex;gap:6px;margin-top:8px;align-items:center;';
    const addBtn = document.createElement('a');
    addBtn.href = `${SITE_BASE}/${activeLang === 'ru' ? 'ru/' : ''}reading/${row.id}/?action=plan`;
    addBtn.target = '_blank';
    addBtn.rel = 'noopener noreferrer';
    addBtn.textContent = activeLang === 'en' ? '+ Reading List' : '+ В список чтения';
    addBtn.style.cssText = 'padding:3px 8px;border-radius:7px;background:#1e293b;border:1px solid #f59e0b;color:#fde68a;font-weight:700;font-size:10px;text-decoration:none;';
    btnRow.append(addBtn);
    wrap.append(top, score, meta);
    if (adaptBadge) wrap.appendChild(adaptBadge);
    if (row.ars === 'bgm') {
      const zhEl = document.createElement('div');
      zhEl.style.cssText = 'display:inline-flex;align-items:center;gap:4px;margin-top:5px;margin-right:4px;padding:2px 6px;border-radius:6px;font-size:9px;font-weight:800;font-family:monospace;background:rgba(245,158,11,0.18);color:#fcd34d;border:1px solid rgba(245,158,11,0.45);';
      zhEl.textContent = 'Bangumi ZH · +0.584 shift';
      zhEl.title = activeLang === 'en'
        ? 'Raw blind Bangumi Chinese comments ABSA; validated 40-title within-title shift is -0.584 vs MAL/AL'
        : 'Слепой ABSA по комментариям Bangumi (ZH); внутритайтловый сдвиг -0.584 к MAL/AL';
      wrap.appendChild(zhEl);
    }
    if (row.rx && Number(row.rx.o || 0) > 0) {
      const ov = Number(row.rx.o);
      const ovTxt = ov >= 1000 ? `${(ov / 1000).toFixed(1)}k` : String(ov);
      const mf = Number(row.rx.m || 0);
      const rxEl = document.createElement('div');
      rxEl.style.cssText = 'display:inline-flex;align-items:center;gap:4px;margin-top:5px;padding:2px 6px;border-radius:6px;font-size:9px;font-weight:800;font-family:monospace;background:' + (mf > 0 ? 'rgba(245,158,11,0.18);color:#fcd34d;border:1px solid rgba(245,158,11,0.4);' : 'rgba(99,102,241,0.18);color:#c7d2fe;border:1px solid rgba(99,102,241,0.4);');
      rxEl.textContent = `RX ${ovTxt}${row.rx.t ? ` · ${row.rx.t}` : ''}${mf > 0 ? ` · -${mf}m` : ''}`;
      rxEl.title = `MAL reactions (${row.rx.n || 0} revs)${mf > 0 ? `; anti-meme damped: ${mf}` : ''}`;
      wrap.appendChild(rxEl);
    }
    if (row.asp && typeof row.asp === 'object') {
      const bars = document.createElement('div');
      bars.style.cssText = 'display:grid;grid-template-columns:repeat(5,1fr);gap:3px;margin-top:7px;';
      for (const [k, lbl] of [['plot', 'P'], ['art', 'Art'], ['worldbuilding', 'W'], ['characters', 'Ch'], ['pacing', 'Pa']]) {
        const col = document.createElement('div');
        const track = document.createElement('div');
        track.style.cssText = 'height:4px;border-radius:4px;background:#1e293b;overflow:hidden;';
        const fv = row.asp[k];
        if (fv != null) {
          const fill = document.createElement('div');
          const pct = Math.max(10, Math.min(100, ((Number(fv) - 4) / 6) * 100));
          fill.style.cssText = `height:100%;width:${pct}%;background:linear-gradient(90deg,#f59e0b,#34d399);`;
          track.appendChild(fill);
        }
        const cap = document.createElement('div');
        cap.style.cssText = 'font-size:8px;color:#94a3b8;text-align:center;font-family:monospace;margin-top:1px;';
        cap.textContent = fv != null ? `${lbl} ${Number(fv).toFixed(1)}` : lbl;
        col.append(track, cap);
        bars.appendChild(col);
      }
      wrap.appendChild(bars);
    }
    const whyTxt = activeLang === 'en' ? (row.why_en || row.why || '') : (row.why || row.why_en || '');
    if (whyTxt) {
      const qEl = document.createElement('div');
      qEl.style.cssText = 'margin-top:6px;font-size:10px;line-height:1.35;color:#cbd5e1;max-width:240px;';
      qEl.textContent = String(whyTxt).slice(0, 125);
      wrap.appendChild(qEl);
    }
    wrap.append(link, btnRow);
    sh.appendChild(wrap);
    document.documentElement.appendChild(host);
  }

  function renderWinter2027Card(wRow) {
    removePageCard();
    const host = document.createElement('div');
    host.id = PAGE_HOST_ID;
    host.style.cssText = 'position:fixed;right:18px;bottom:18px;z-index:2147483646;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;';
    const sh = host.attachShadow({ mode: 'open' });
    const wrap = document.createElement('div');
    wrap.style.cssText = 'background:#090d16;border:1px solid #6366f1;border-radius:14px;padding:12px 14px;color:#f1f5f9;box-shadow:0 12px 30px rgba(0,0,0,.55);max-width:255px;font-size:12px;';
    const hdr = document.createElement('div');
    hdr.style.cssText = 'font-size:10px;font-weight:800;letter-spacing:.04em;text-transform:uppercase;color:#a5b4fc;';
    hdr.textContent = activeLang === 'en' ? 'Winter 2027 Forecast' : 'Прогноз Зима 2027';
    const title = document.createElement('div');
    title.style.cssText = 'font-weight:800;margin-top:3px;color:#fff;';
    title.textContent = String(wRow.en || 'Winter 2027 Title');
    const score = document.createElement('div');
    score.style.cssText = 'margin-top:6px;font-family:monospace;font-size:13px;font-weight:800;color:#6ee7b7;';
    const t0Txt = wRow.t0 != null ? Number(wRow.t0).toFixed(2) : '—';
    const v2Txt = wRow.v2 != null ? Number(wRow.v2).toFixed(2) : '—';
    score.textContent = `t0 ${t0Txt} → v2 ${v2Txt}`;
    const meta = document.createElement('div');
    meta.style.cssText = 'margin-top:3px;font-size:10px;color:#94a3b8;font-family:monospace;';
    meta.textContent = `${wRow.studio || 'Unknown'} • ${wRow.risk || 'tracked'}`;
    const lnk = document.createElement('a');
    lnk.href = `${SITE_BASE}/${activeLang === 'ru' ? 'ru/' : ''}winter-2027/`;
    lnk.target = '_blank';
    lnk.rel = 'noopener noreferrer';
    lnk.textContent = activeLang === 'en' ? 'Open Forecast vs Reality →' : 'Открыть трекер Зимы 2027 →';
    lnk.style.cssText = 'display:inline-block;margin-top:7px;font-size:10px;font-weight:700;color:#38bdf8;text-decoration:none;';
    wrap.append(hdr, title, score, meta, lnk);
    sh.appendChild(wrap);
    document.documentElement.appendChild(host);
  }

  function maybeInjectMalReviewSortBiasPill() {
    const BIAS_PILL_ID = 'animetop-mal-sort-bias-pill';
    const existing = document.getElementById(BIAS_PILL_ID);
    const isMalReviews = location.hostname.includes('myanimelist.net') && /^\/(anime|manga)\/\d+\/[^/]+\/reviews(?:\/|$)/i.test(location.pathname);
    if (!isMalReviews) {
      if (existing) existing.remove();
      return;
    }
    if (existing) return;
    const isManga = /^\/manga\//i.test(location.pathname);
    const pill = document.createElement('a');
    pill.id = BIAS_PILL_ID;
    pill.href = `${SITE_BASE}/${activeLang === 'ru' ? 'ru/' : ''}methodology/#sort-bias`;
    pill.target = '_blank';
    pill.rel = 'noopener noreferrer';
    pill.style.cssText = 'position:fixed;right:18px;bottom:18px;z-index:2147483641;display:inline-flex;align-items:center;gap:6px;padding:7px 11px;border-radius:10px;background:#1e1b4b;border:1px solid #f59e0b;color:#fde68a;font:700 11px/1.25 system-ui,-apple-system,sans-serif;text-decoration:none;box-shadow:0 8px 24px rgba(0,0,0,0.45);';
    const stdTxt = isManga ? '−32.2%' : '−17.8%';
    const nTxt = isManga ? 'n=155' : 'n=892';
    pill.textContent = activeLang === 'en'
      ? `⚠ MAL Sort Bias: suggested→newest std ${stdTxt} (${nTxt}) · Audit →`
      : `⚠ Смещение MAL: suggested→newest std ${stdTxt} (${nTxt}) · Разбор →`;
    document.documentElement.appendChild(pill);
  }

  async function inspectCurrentPage(force = false) {
    const url = location.href;
    if (!force && url === lastUrl) return;
    lastUrl = url;
    hideTooltip();
    if (!cachedLookup) {
      const ok = await loadData();
      if (!ok) return;
    }
    const parsed = parseAnimeIdFromUrl(url);
    const resolved = parsed && !SUBROUTE_RE.test(parsed.path || '') ? resolveEntry(parsed) : null;
    if (resolved) {
      await new Promise((resolve) => requestAnimationFrame(resolve));
      renderPageCard(resolved.malId, resolved.entry);
    } else {
      const wRow = parsed && !SUBROUTE_RE.test(parsed.path || '')
        ? (parsed.source === 'anilist'
            ? cachedWinterLookup?.anilist?.[parsed.id]
            : (parsed.source === 'mal' || parsed.source === 'shikimori' ? cachedWinterLookup?.mal?.[parsed.id] : null))
        : null;
      const rParsed = parseReadingIdFromUrl(url);
      const rRow = resolveReadingRow(rParsed);
      if (wRow) {
        renderWinter2027Card(wRow);
      } else if (rRow) {
        renderReadingCard(rRow);
      } else {
        removePageCard();
      }
    }
    maybeInjectMalTopSortButton();
    maybeInjectMalReviewSortBiasPill();
    annotateVisibleLinks();
  }

  // Live preset & enable/disable updates across open tabs without reloading
  try {
    chrome.storage?.onChanged?.addListener((changes, area) => {
      if (area !== 'local') return;
      if (changes.preset) {
        activePreset = changes.preset.newValue || 'c';
        clearInlineBadges();
        updateMalTopButtonLabel();
        inspectCurrentPage(true);
      }
      if (changes.lang) {
        activeLang = changes.lang.newValue === 'ru' ? 'ru' : 'en';
        inspectCurrentPage(true);
      }
      if (changes.hideLowConf || changes.hideMv || changes.minDelta) {
        if (changes.hideLowConf) hideLowConf = Boolean(changes.hideLowConf.newValue);
        if (changes.hideMv) hideMv = Boolean(changes.hideMv.newValue);
        if (changes.minDelta) minDelta = Number(changes.minDelta.newValue || 0);
        clearInlineBadges();
        annotateVisibleLinks();
      }
      if (changes.enabled) {
        isEnabled = Boolean(changes.enabled.newValue);
        if (!isEnabled) {
          removePageCard();
          hideTooltip();
          clearInlineBadges();
        } else {
          inspectCurrentPage(true);
        }
      }
    });
  } catch {
    // ignore if storage.onChanged unavailable
  }

  setupHoverListener();
  inspectCurrentPage(true);

  let mutTimer = null;
  new MutationObserver(() => {
    clearTimeout(mutTimer);
    mutTimer = setTimeout(() => {
      if (location.href !== lastUrl) inspectCurrentPage(false);
      else annotateVisibleLinks();
    }, 300);
  }).observe(document.documentElement, { childList: true, subtree: true });

  window.addEventListener('popstate', () => inspectCurrentPage(false));
  window.addEventListener('hashchange', () => inspectCurrentPage(false));
})();
