/* ==========================================================================
   SymbioteOS v110.0 | Universal Proof-Carrying Output Studio Pack
   8 Declarative Offline Alienware Primitives:
     1. sim / lab        - Desmos-grade interactive parameter explorer (pure-JS math parser)
     2. slides / deck    - Widescreen Alienware presentation studio + HTML export
     3. dashboard / bento- Mission-control KPI + sparklines + radial gauges
     4. mindmap          - Interactive collapsible SVG neural concept map
     5. timeline         - Chronological milestone & evolution roadmap
     6. compare / matrix - Live weighted decision scorecard with priority sliders
     7. quiz / flashcards- Active mastery flip cards & scored self-checks
     8. chem             - Proof-carrying RDKit 2D molecule & drug-likeness card
   Zero dynamic code compilation | Zero external CDN | Zero AI dashes
   ========================================================================== */
(function () {
  'use strict';

  const C = window.SymbioteCanvas;
  if (!C || typeof C.registerRenderer !== 'function') return;

  const esc = C.esc;
  const PALETTE = C.PALETTE || ['#00f5c4', '#38bdf8', '#a78bfa', '#fbbf24', '#fb7185', '#34d399'];

  function tryParseJson(raw) {
    if (raw && typeof raw === 'object') return raw;
    try { return JSON.parse(String(raw || '').trim()); } catch (_) { return null; }
  }

  /* ---------- Safe Pure-JS Recursive-Descent Math Evaluator (Zero Dynamic Eval) ---------- */
  const MATH_FUNCS = {
    sin: Math.sin, cos: Math.cos, tan: Math.tan,
    asin: Math.asin, acos: Math.acos, atan: Math.atan,
    exp: Math.exp, ln: Math.log, log: Math.log, log10: Math.log10,
    sqrt: Math.sqrt, abs: Math.abs, floor: Math.floor, ceil: Math.ceil, round: Math.round,
    min: Math.min, max: Math.max,
    clamp: (v, lo, hi) => Math.max(lo, Math.min(hi, v)),
  };

  function safeEvalMathExpr(expr, env) {
    const src = String(expr || '').replace(/\*\*/g, '^').trim();
    if (!src || src.length > 260) return NaN;
    const tokens = [];
    let i = 0;
    while (i < src.length) {
      const ch = src[i];
      if (/\s/.test(ch)) { i += 1; continue; }
      if (/[0-9.]/.test(ch)) {
        let num = '';
        while (i < src.length && /[0-9.eE]/.test(src[i])) {
          if ((src[i] === 'e' || src[i] === 'E') && (src[i + 1] === '+' || src[i + 1] === '-')) {
            num += src[i] + src[i + 1];
            i += 2;
            continue;
          }
          num += src[i];
          i += 1;
        }
        tokens.push({ t: 'num', v: parseFloat(num) });
        continue;
      }
      if (/[A-Za-z_]/.test(ch)) {
        let id = '';
        while (i < src.length && /[A-Za-z0-9_]/.test(src[i])) { id += src[i]; i += 1; }
        tokens.push({ t: 'id', v: id });
        continue;
      }
      if ('+-*/^(),'.indexOf(ch) >= 0) {
        tokens.push({ t: 'op', v: ch });
        i += 1;
        continue;
      }
      return NaN;
    }

    let pos = 0;
    const peek = () => tokens[pos] || null;
    const take = () => tokens[pos++] || null;

    function parseAdd() {
      let left = parseMul();
      while (peek() && peek().t === 'op' && (peek().v === '+' || peek().v === '-')) {
        const op = take().v;
        const right = parseMul();
        left = op === '+' ? (left + right) : (left - right);
      }
      return left;
    }
    function parseMul() {
      let left = parsePow();
      while (peek() && peek().t === 'op' && (peek().v === '*' || peek().v === '/')) {
        const op = take().v;
        const right = parsePow();
        left = op === '*' ? (left * right) : (right === 0 ? NaN : left / right);
      }
      return left;
    }
    function parsePow() {
      let base = parseUnary();
      if (peek() && peek().t === 'op' && peek().v === '^') {
        take();
        const exp = parsePow();
        return Math.pow(base, exp);
      }
      return base;
    }
    function parseUnary() {
      if (peek() && peek().t === 'op' && (peek().v === '+' || peek().v === '-')) {
        const op = take().v;
        const v = parseUnary();
        return op === '-' ? -v : v;
      }
      return parsePrimary();
    }
    function parsePrimary() {
      const tk = take();
      if (!tk) return NaN;
      if (tk.t === 'num') return tk.v;
      if (tk.t === 'op' && tk.v === '(') {
        const v = parseAdd();
        if (peek() && peek().t === 'op' && peek().v === ')') take();
        return v;
      }
      if (tk.t === 'id') {
        if (peek() && peek().t === 'op' && peek().v === '(') {
          take();
          const args = [];
          if (!(peek() && peek().t === 'op' && peek().v === ')')) {
            args.push(parseAdd());
            while (peek() && peek().t === 'op' && peek().v === ',') {
              take();
              args.push(parseAdd());
            }
          }
          if (peek() && peek().t === 'op' && peek().v === ')') take();
          const fn = Object.prototype.hasOwnProperty.call(MATH_FUNCS, tk.v) ? MATH_FUNCS[tk.v] : null;
          return fn ? fn.apply(null, args) : NaN;
        }
        if (env && Object.prototype.hasOwnProperty.call(env, tk.v)) return Number(env[tk.v]);
        if (tk.v === 'pi' || tk.v === 'PI') return Math.PI;
        if (tk.v === 'e' || tk.v === 'E') return Math.E;
        return NaN;
      }
      return NaN;
    }
    try {
      const out = parseAdd();
      return isFinite(out) ? out : NaN;
    } catch (_) {
      return NaN;
    }
  }

  /* ---------- 1. Desmos-Grade Interactive Physics & Math Simulator (sim / lab) ---------- */
  function renderSimLab(stageEl, rec) {
    const spec = tryParseJson(rec.specObj || rec.code);
    if (!spec || (!Array.isArray(spec.sliders) && !spec.plot)) {
      stageEl.innerHTML = '<div class="sym-eq-fallback">Invalid simulator JSON spec. Switch to Code view to inspect.</div>';
      return;
    }
    const sliders = Array.isArray(spec.sliders) ? spec.sliders : [];
    const readouts = Array.isArray(spec.readouts) ? spec.readouts : [];
    const plotSpec = spec.plot || null;
    const state = {};
    sliders.forEach((s) => { state[s.id] = Number(s.value != null ? s.value : ((Number(s.min || 0) + Number(s.max || 1)) / 2)); });

    const root = document.createElement('div');
    root.className = 'sym-sim-root';
    const readoutGrid = document.createElement('div');
    readoutGrid.className = 'sym-sim-readouts';
    const plotHost = document.createElement('div');
    plotHost.className = 'sym-sim-plot';
    const controls = document.createElement('div');
    controls.className = 'sym-sim-sliders';

    root.appendChild(readoutGrid);
    if (plotSpec) root.appendChild(plotHost);
    root.appendChild(controls);
    stageEl.appendChild(root);

    const fmt = (v) => {
      if (!isFinite(v)) return '--';
      if (Math.abs(v) >= 1000) return v.toFixed(1);
      if (Math.abs(v) >= 10) return v.toFixed(2);
      return v.toFixed(4).replace(/0+$/, '').replace(/\.$/, '');
    };

    const draw = () => {
      readoutGrid.innerHTML = '';
      readouts.forEach((ro) => {
        const val = safeEvalMathExpr(ro.expr, state);
        const tile = document.createElement('div');
        let bad = false;
        if (ro.limit != null && isFinite(val)) {
          const lim = Number(ro.limit);
          bad = ro.limit_op === '<' ? (val < lim) : (val > lim);
        }
        tile.className = 'sym-kpi-tile' + (bad ? ' alert' : '');
        tile.innerHTML =
          `<div class="sym-kpi-lbl">${esc(ro.label || 'Output')}</div>` +
          `<div class="sym-kpi-val">${esc(fmt(val))}<span>${esc(ro.unit || '')}</span></div>` +
          `<div class="sym-kpi-sub">${esc(ro.expr || '')}</div>`;
        readoutGrid.appendChild(tile);
      });

      if (plotSpec && Array.isArray(plotSpec.series) && plotSpec.series.length) {
        const xVar = String(plotSpec.x_var || 'x');
        const xMin = Number(plotSpec.x_min != null ? plotSpec.x_min : 0);
        const xMax = Number(plotSpec.x_max != null ? plotSpec.x_max : 1);
        const steps = 64;
        const W = 680, H = 260, pL = 58, pR = 22, pT = 24, pB = 40;
        const pW = W - pL - pR, pH = H - pT - pB;
        const sampled = plotSpec.series.map((sr, idx) => {
          const pts = [];
          for (let k = 0; k <= steps; k++) {
            const xv = xMin + ((xMax - xMin) * k) / steps;
            const env = Object.assign({}, state);
            env[xVar] = xv;
            const yv = safeEvalMathExpr(sr.expr, env);
            if (isFinite(yv)) pts.push([xv, yv]);
          }
          return { name: sr.name || ('Curve ' + (idx + 1)), color: sr.color || PALETTE[idx % PALETTE.length], pts };
        });
        const refs = (Array.isArray(plotSpec.reference_lines) ? plotSpec.reference_lines : []).map((rf) => {
          const rv = rf.y_expr ? safeEvalMathExpr(rf.y_expr, state) : Number(rf.y);
          return { y: rv, label: rf.label || 'Ceiling', color: rf.color || '#fb7185' };
        }).filter((r) => isFinite(r.y));

        const ys = [];
        sampled.forEach((s) => s.pts.forEach((pt) => ys.push(pt[1])));
        refs.forEach((r) => ys.push(r.y));
        let yMin = ys.length ? Math.min(0, ...ys) : 0;
        let yMax = ys.length ? Math.max(...ys) : 1;
        if (Math.abs(yMax - yMin) < 1e-6) { yMin -= 1; yMax += 1; }
        const yPad = (yMax - yMin) * 0.1;
        yMax += yPad;
        if (yMin < 0) yMin -= yPad;

        const mx = (x) => pL + ((x - xMin) / Math.max(1e-9, xMax - xMin)) * pW;
        const my = (y) => pT + pH * (1 - (y - yMin) / Math.max(1e-9, yMax - yMin));
        const parts = [`<rect x="${pL}" y="${pT}" width="${pW}" height="${pH}" rx="6" fill="rgba(5,11,22,0.8)" stroke="rgba(56,189,248,0.22)"/>`];
        for (let g = 0; g <= 4; g++) {
          const gy = pT + (pH * g) / 4;
          const gv = yMax - ((yMax - yMin) * g) / 4;
          parts.push(`<line x1="${pL}" y1="${gy.toFixed(1)}" x2="${W - pR}" y2="${gy.toFixed(1)}" stroke="rgba(148,163,184,0.14)" stroke-dasharray="3 4"/>`);
          parts.push(`<text x="${pL - 7}" y="${(gy + 3.5).toFixed(1)}" text-anchor="end" fill="#94a3b8" font-family="monospace" font-size="10">${esc(fmt(gv))}</text>`);
        }
        sampled.forEach((s) => {
          if (s.pts.length < 2) return;
          const d = s.pts.map((pt, idx) => `${idx === 0 ? 'M' : 'L'}${mx(pt[0]).toFixed(1)},${my(pt[1]).toFixed(1)}`).join(' ');
          parts.push(`<path d="${d}" fill="none" stroke="${s.color}" stroke-width="2.4" stroke-linejoin="round"/>`);
        });
        refs.forEach((r) => {
          const ry = my(r.y);
          parts.push(`<line x1="${pL}" y1="${ry.toFixed(1)}" x2="${W - pR}" y2="${ry.toFixed(1)}" stroke="${r.color}" stroke-width="1.6" stroke-dasharray="6 4"/>`);
          parts.push(`<text x="${W - pR - 4}" y="${(ry - 5).toFixed(1)}" text-anchor="end" fill="${r.color}" font-family="monospace" font-size="10.5" font-weight="bold">${esc(r.label)} (${esc(fmt(r.y))})</text>`);
        });
        if (plotSpec.marker_x_var && Object.prototype.hasOwnProperty.call(state, plotSpec.marker_x_var) && sampled[0]) {
          const mv = Number(state[plotSpec.marker_x_var]);
          const env = Object.assign({}, state);
          env[xVar] = mv;
          const myv = safeEvalMathExpr(plotSpec.series[0].expr, env);
          if (isFinite(myv)) {
            parts.push(`<circle cx="${mx(mv).toFixed(1)}" cy="${my(myv).toFixed(1)}" r="6" fill="#00f5c4" stroke="#040812" stroke-width="2"/>`);
          }
        }
        if (plotSpec.x_label) parts.push(`<text x="${pL + pW / 2}" y="${H - 8}" text-anchor="middle" fill="#7dd3fc" font-family="monospace" font-size="10.5">${esc(plotSpec.x_label)}</text>`);
        if (plotSpec.y_label) parts.push(`<text x="14" y="${pT + pH / 2}" text-anchor="middle" transform="rotate(-90 14 ${pT + pH / 2})" fill="#7dd3fc" font-family="monospace" font-size="10.5">${esc(plotSpec.y_label)}</text>`);
        plotHost.innerHTML = `<svg class="sym-chart-svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}">${parts.join('')}</svg>`;
      }
    };

    sliders.forEach((s) => {
      const row = document.createElement('div');
      row.className = 'sym-slider-row';
      const top = document.createElement('div');
      top.className = 'sym-slider-head';
      const lbl = document.createElement('span');
      lbl.textContent = s.label || s.id;
      const valSpan = document.createElement('strong');
      valSpan.className = 'sym-slider-val';
      valSpan.textContent = `${state[s.id]} ${s.unit || ''}`.trim();
      top.appendChild(lbl);
      top.appendChild(valSpan);
      const inp = document.createElement('input');
      inp.type = 'range';
      inp.className = 'sym-range-input';
      inp.min = String(s.min != null ? s.min : 0);
      inp.max = String(s.max != null ? s.max : 100);
      inp.step = String(s.step != null ? s.step : 0.01);
      inp.value = String(state[s.id]);
      inp.addEventListener('input', () => {
        state[s.id] = parseFloat(inp.value);
        valSpan.textContent = `${state[s.id]} ${s.unit || ''}`.trim();
        draw();
      });
      row.appendChild(top);
      row.appendChild(inp);
      controls.appendChild(row);
    });
    draw();
  }

  /* ---------- 2. Alienware Slide Deck Studio (slides / deck) ---------- */
  function parseSlidesSpec(raw) {
    const obj = tryParseJson(raw);
    if (obj && Array.isArray(obj.slides)) return obj;
    const chunks = String(raw || '').split(/\r?\n---\r?\n/).map((c) => c.trim()).filter(Boolean);
    return {
      title: 'Alienware Presentation Deck',
      slides: chunks.map((ch, idx) => {
        const lines = ch.split(/\r?\n/);
        const title = (lines[0] || ('Slide ' + (idx + 1))).replace(/^#+\s*/, '');
        const bullets = lines.slice(1).filter((l) => /^\s*[-*]\s+/.test(l)).map((l) => l.replace(/^\s*[-*]\s+/, ''));
        const body = lines.slice(1).filter((l) => !/^\s*[-*]\s+/.test(l)).join(' ').trim();
        return { kicker: `SLIDE ${idx + 1}`, title, bullets, body };
      }),
    };
  }

  function renderSlidesDeck(stageEl, rec) {
    const deck = parseSlidesSpec(rec.specObj || rec.code);
    const slides = (deck && deck.slides && deck.slides.length) ? deck.slides : [{ title: 'Empty Deck', body: 'No slides provided.' }];
    let idx = 0;

    const wrap = document.createElement('div');
    wrap.className = 'sym-deck-wrap';
    wrap.tabIndex = 0;
    const frame = document.createElement('div');
    frame.className = 'sym-slide-stage';
    const notesBox = document.createElement('div');
    notesBox.className = 'sym-slide-notes';
    notesBox.style.display = 'none';
    const nav = document.createElement('div');
    nav.className = 'sym-deck-nav';

    const btnPrev = document.createElement('button');
    btnPrev.type = 'button';
    btnPrev.className = 'sym-mini-btn';
    btnPrev.textContent = 'Prev';
    const dots = document.createElement('div');
    dots.className = 'sym-deck-dots';
    const counter = document.createElement('span');
    counter.className = 'sym-art-sha';
    const btnNotes = document.createElement('button');
    btnNotes.type = 'button';
    btnNotes.className = 'sym-mini-btn';
    btnNotes.textContent = 'Notes';
    const btnExport = document.createElement('button');
    btnExport.type = 'button';
    btnExport.className = 'sym-mini-btn accent';
    btnExport.dataset.slidesExport = '1';
    btnExport.textContent = 'Export Deck .HTML';
    const btnNext = document.createElement('button');
    btnNext.type = 'button';
    btnNext.className = 'sym-mini-btn';
    btnNext.textContent = 'Next';

    const paint = () => {
      const sl = slides[idx] || {};
      const bulletsHtml = Array.isArray(sl.bullets) && sl.bullets.length
        ? `<ul class="sym-slide-list">${sl.bullets.map((b) => `<li>${esc(b)}</li>`).join('')}</ul>`
        : '';
      const eqHtml = sl.equation ? `<div class="sym-slide-eq">${C.renderMathHtml(sl.equation, true)}</div>` : '';
      const metricHtml = sl.metric ? `<div class="sym-slide-metric">${esc(sl.metric)}</div>` : '';
      frame.innerHTML =
        `<div class="sym-slide-kicker">${esc(sl.kicker || ('SLIDE ' + (idx + 1) + ' / ' + slides.length))}</div>` +
        `<h3 class="sym-slide-title">${esc(sl.title || '')}</h3>` +
        metricHtml +
        (sl.body ? `<p class="sym-slide-body">${esc(sl.body)}</p>` : '') +
        eqHtml +
        bulletsHtml;
      notesBox.textContent = sl.notes ? ('Presenter Notes: ' + sl.notes) : 'No presenter notes on this slide.';
      counter.textContent = `${idx + 1} / ${slides.length}`;
      dots.innerHTML = '';
      slides.forEach((_, si) => {
        const d = document.createElement('button');
        d.type = 'button';
        d.className = 'sym-deck-dot' + (si === idx ? ' active' : '');
        d.addEventListener('click', () => { idx = si; paint(); });
        dots.appendChild(d);
      });
    };

    btnPrev.addEventListener('click', () => { idx = (idx - 1 + slides.length) % slides.length; paint(); });
    btnNext.addEventListener('click', () => { idx = (idx + 1) % slides.length; paint(); });
    btnNotes.addEventListener('click', () => {
      notesBox.style.display = notesBox.style.display === 'none' ? '' : 'none';
      btnNotes.classList.toggle('active', notesBox.style.display !== 'none');
    });
    btnExport.addEventListener('click', () => {
      const sections = slides.map((sl, si) =>
        `<section class="sl"><div class="k">${esc(sl.kicker || ('SLIDE ' + (si + 1)))}</div><h2>${esc(sl.title || '')}</h2>` +
        (sl.metric ? `<div class="m">${esc(sl.metric)}</div>` : '') +
        (sl.body ? `<p>${esc(sl.body)}</p>` : '') +
        (Array.isArray(sl.bullets) ? `<ul>${sl.bullets.map((b) => `<li>${esc(b)}</li>`).join('')}</ul>` : '') +
        `</section>`
      ).join('');
      const html = `<!doctype html><html><head><meta charset="utf-8"><title>${esc(deck.title || rec.title)}</title><style>body{margin:0;background:#050810;color:#f1f5f9;font-family:system-ui,sans-serif;padding:24px}.sl{max-width:920px;margin:0 auto 24px;padding:36px;border-radius:16px;background:#091326;border:1px solid #38bdf8;page-break-after:always}.k{font-family:monospace;color:#00f5c4;font-size:12px;letter-spacing:1px}h2{margin:8px 0 14px;font-size:28px}.m{font-size:32px;font-weight:800;color:#00f5c4;margin:8px 0}ul{line-height:1.7;font-size:16px}</style></head><body>${sections}</body></html>`;
      C.downloadBlob((rec.id || 'symbiote_deck') + '.html', html, 'text/html;charset=utf-8');
    });
    wrap.addEventListener('keydown', (ev) => {
      if (ev.key === 'ArrowRight') { idx = (idx + 1) % slides.length; paint(); }
      else if (ev.key === 'ArrowLeft') { idx = (idx - 1 + slides.length) % slides.length; paint(); }
    });

    nav.appendChild(btnPrev);
    nav.appendChild(dots);
    nav.appendChild(counter);
    nav.appendChild(btnNotes);
    nav.appendChild(btnExport);
    nav.appendChild(btnNext);
    wrap.appendChild(frame);
    wrap.appendChild(notesBox);
    wrap.appendChild(nav);
    stageEl.appendChild(wrap);
    paint();
  }

  /* ---------- 3. Mission-Control Telemetry Bento Dashboard (dashboard / bento) ---------- */
  function renderBentoDashboard(stageEl, rec) {
    const spec = tryParseJson(rec.specObj || rec.code);
    if (!spec) {
      stageEl.innerHTML = '<div class="sym-eq-fallback">Invalid dashboard JSON spec.</div>';
      return;
    }
    const wrap = document.createElement('div');
    wrap.className = 'sym-bento-wrap';

    if (Array.isArray(spec.alerts) && spec.alerts.length) {
      spec.alerts.forEach((al) => {
        const div = document.createElement('div');
        div.className = 'sym-bento-alert ' + esc(String(al.level || 'info').toLowerCase());
        div.textContent = String(al.text || al);
        wrap.appendChild(div);
      });
    }

    if (Array.isArray(spec.kpis) && spec.kpis.length) {
      const grid = document.createElement('div');
      grid.className = 'sym-bento-grid';
      spec.kpis.forEach((k, idx) => {
        const col = k.color || PALETTE[idx % PALETTE.length];
        let sparkHtml = '';
        if (Array.isArray(k.sparkline) && k.sparkline.length >= 2) {
          const vals = k.sparkline.map(Number).filter(isFinite);
          const mn = Math.min(...vals), mx = Math.max(...vals);
          const sp = Math.max(1e-9, mx - mn);
          const pts = vals.map((v, i) => `${((i / (vals.length - 1)) * 116 + 2).toFixed(1)},${(26 - ((v - mn) / sp) * 22).toFixed(1)}`).join(' ');
          sparkHtml = `<svg class="sym-spark" viewBox="0 0 120 28"><polyline fill="none" stroke="${col}" stroke-width="2" points="${pts}"/></svg>`;
        }
        const tile = document.createElement('div');
        tile.className = 'sym-kpi-tile';
        tile.style.borderColor = col + '55';
        tile.innerHTML =
          `<div class="sym-kpi-lbl">${esc(k.label || 'KPI')}</div>` +
          `<div class="sym-kpi-val" style="color:${esc(col)}">${esc(k.value ?? '--')}<span>${esc(k.unit || '')}</span></div>` +
          (k.delta ? `<div class="sym-kpi-delta">${esc(k.delta)}</div>` : '') +
          sparkHtml;
        grid.appendChild(tile);
      });
      wrap.appendChild(grid);
    }

    if (Array.isArray(spec.gauges) && spec.gauges.length) {
      const gRow = document.createElement('div');
      gRow.className = 'sym-gauge-row';
      spec.gauges.forEach((g, idx) => {
        const val = Number(g.value || 0);
        const mx = Math.max(1e-6, Number(g.max || 100));
        const pct = Math.max(0, Math.min(1, val / mx));
        const col = g.color || PALETTE[idx % PALETTE.length];
        const dash = (125.6 * (1 - pct)).toFixed(1);
        const card = document.createElement('div');
        card.className = 'sym-gauge-card';
        card.innerHTML =
          `<svg viewBox="0 0 100 60" class="sym-gauge-svg">` +
            `<path d="M 10 50 A 40 40 0 0 1 90 50" fill="none" stroke="rgba(148,163,184,0.2)" stroke-width="8" stroke-linecap="round"/>` +
            `<path d="M 10 50 A 40 40 0 0 1 90 50" fill="none" stroke="${esc(col)}" stroke-width="8" stroke-linecap="round" stroke-dasharray="125.6" stroke-dashoffset="${dash}"/>` +
            `<text x="50" y="48" text-anchor="middle" fill="#f8fafc" font-family="monospace" font-size="13" font-weight="bold">${esc(val)}${esc(g.unit || '')}</text>` +
          `</svg>` +
          `<div class="sym-kpi-lbl">${esc(g.label || 'Gauge')}</div>`;
        gRow.appendChild(card);
      });
      wrap.appendChild(gRow);
    }
    stageEl.appendChild(wrap);
  }

  /* ---------- 4. Interactive Neural Mind Map (mindmap) ---------- */
  function parseMindmapSpec(raw) {
    const obj = tryParseJson(raw);
    if (obj && (obj.label || obj.title)) return { label: obj.label || obj.title, detail: obj.detail || '', children: obj.children || [] };
    const lines = String(raw || '').split(/\r?\n/).filter((l) => l.trim().length > 0);
    if (!lines.length) return { label: 'Concept Map', children: [] };
    const root = { label: lines[0].replace(/^[-*#]+\s*/, '').trim(), children: [] };
    const stack = [{ indent: -1, node: root }];
    for (let i = 1; i < lines.length; i++) {
      const m = lines[i].match(/^(\s*)[-*]?\s*(.+)$/);
      if (!m) continue;
      const ind = m[1].length;
      const nd = { label: m[2].trim(), children: [] };
      while (stack.length > 1 && stack[stack.length - 1].indent >= ind) stack.pop();
      stack[stack.length - 1].node.children.push(nd);
      stack.push({ indent: ind, node: nd });
    }
    return root;
  }

  function renderMindmap(stageEl, rec) {
    const tree = parseMindmapSpec(rec.specObj || rec.code);
    const nodes = [];
    const edges = [];
    let rowCursor = 0;

    function layout(node, depth, parentIdx) {
      const myIdx = nodes.length;
      nodes.push({ label: String(node.label || ''), detail: String(node.detail || ''), depth, y: 0 });
      if (parentIdx >= 0) edges.push([parentIdx, myIdx]);
      const kids = Array.isArray(node.children) ? node.children : [];
      if (!kids.length) {
        nodes[myIdx].y = rowCursor * 54 + 36;
        rowCursor += 1;
      } else {
        const startY = rowCursor * 54 + 36;
        kids.forEach((k) => layout(k, depth + 1, myIdx));
        const endY = (rowCursor - 1) * 54 + 36;
        nodes[myIdx].y = (startY + endY) / 2;
      }
    }
    layout(tree, 0, -1);

    const maxDepth = Math.max(1, ...nodes.map((n) => n.depth));
    const colW = 215, boxW = 168, boxH = 36;
    const W = (maxDepth + 1) * colW + 40;
    const H = Math.max(160, rowCursor * 54 + 36);
    const parts = [];
    edges.forEach(([pi, ci]) => {
      const p = nodes[pi], c = nodes[ci];
      const x1 = 20 + p.depth * colW + boxW, y1 = p.y;
      const x2 = 20 + c.depth * colW, y2 = c.y;
      const cx = (x1 + x2) / 2;
      parts.push(`<path d="M${x1},${y1} C${cx},${y1} ${cx},${y2} ${x2},${y2}" fill="none" stroke="#00f5c4" stroke-opacity="0.65" stroke-width="1.8"/>`);
    });
    nodes.forEach((n, idx) => {
      const x = 20 + n.depth * colW, y = n.y - boxH / 2;
      const col = PALETTE[n.depth % PALETTE.length];
      parts.push(
        `<g class="sym-mm-node" data-mm-idx="${idx}" style="cursor:pointer">` +
          `<rect x="${x}" y="${y}" width="${boxW}" height="${boxH}" rx="9" fill="#071529" stroke="${col}" stroke-width="1.6"/>` +
          `<text x="${x + boxW / 2}" y="${y + boxH / 2 + 4}" text-anchor="middle" fill="#f0f9ff" font-family="monospace" font-size="11.5">${esc(n.label.slice(0, 22))}</text>` +
        `</g>`
      );
    });

    const detailBar = document.createElement('div');
    detailBar.className = 'sym-mm-detail';
    detailBar.textContent = 'Click any node in the neural mind map to inspect full label and notes.';
    stageEl.innerHTML = `<svg class="sym-chart-svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}">${parts.join('')}</svg>`;
    stageEl.appendChild(detailBar);
    stageEl.querySelectorAll('.sym-mm-node').forEach((g) => {
      g.addEventListener('click', () => {
        const nd = nodes[Number(g.dataset.mmIdx || 0)];
        if (nd) detailBar.textContent = nd.detail ? `${nd.label}: ${nd.detail}` : nd.label;
      });
    });
  }

  /* ---------- 5. Chronological Roadmap & Evolution Timeline (timeline) ---------- */
  function renderTimeline(stageEl, rec) {
    const spec = tryParseJson(rec.specObj || rec.code);
    const items = (spec && Array.isArray(spec.items)) ? spec.items : (Array.isArray(spec) ? spec : []);
    if (!items.length) {
      stageEl.innerHTML = '<div class="sym-eq-fallback">Invalid timeline JSON spec.</div>';
      return;
    }
    const list = document.createElement('div');
    list.className = 'sym-timeline';
    items.forEach((it) => {
      const st = String(it.status || 'VERIFIED').toUpperCase();
      const row = document.createElement('div');
      row.className = 'sym-tl-item';
      row.innerHTML =
        `<div class="sym-tl-dot ${st === 'FALSIFIED' ? 'err' : (st === 'ACTIVE' ? 'warn' : 'ok')}"></div>` +
        `<div class="sym-tl-card">` +
          `<div class="sym-tl-head">` +
            `<span class="sym-tl-date">${esc(it.date || it.phase || '')}</span>` +
            `<strong class="sym-tl-title">${esc(it.title || '')}</strong>` +
            `<span class="sym-art-kind ${st === 'VERIFIED' ? 'proof' : ''}">${esc(st)}</span>` +
          `</div>` +
          (it.detail ? `<div class="sym-tl-detail">${esc(it.detail)}</div>` : '') +
          (it.sha ? `<div class="sym-art-sha">SHA:${esc(String(it.sha).slice(0, 16))}</div>` : '') +
        `</div>`;
      list.appendChild(row);
    });
    stageEl.appendChild(list);
  }

  /* ---------- 6. Live Weighted Decision Scorecard (compare / matrix) ---------- */
  function renderCompareMatrix(stageEl, rec) {
    const spec = tryParseJson(rec.specObj || rec.code);
    if (!spec || !Array.isArray(spec.criteria) || !Array.isArray(spec.options)) {
      stageEl.innerHTML = '<div class="sym-eq-fallback">Invalid compare/matrix JSON spec.</div>';
      return;
    }
    const weights = {};
    spec.criteria.forEach((cr) => { weights[cr.id] = Number(cr.weight != null ? cr.weight : 5); });

    const root = document.createElement('div');
    root.className = 'sym-cmp-root';
    const slidersWrap = document.createElement('div');
    slidersWrap.className = 'sym-sim-sliders';
    const board = document.createElement('div');
    board.className = 'sym-cmp-board';
    root.appendChild(slidersWrap);
    root.appendChild(board);
    stageEl.appendChild(root);

    const draw = () => {
      const wSum = Math.max(1e-6, Object.values(weights).reduce((a, b) => a + b, 0));
      const ranked = spec.options.map((opt) => {
        let total = 0;
        spec.criteria.forEach((cr) => {
          const sc = Number((opt.scores && opt.scores[cr.id]) || 0);
          total += sc * (weights[cr.id] / wSum);
        });
        return { opt, score: total };
      }).sort((a, b) => b.score - a.score);

      board.innerHTML = '';
      ranked.forEach((item, rankIdx) => {
        const pct = Math.max(0, Math.min(100, (item.score / 10) * 100));
        const row = document.createElement('div');
        row.className = 'sym-cmp-row' + (rankIdx === 0 ? ' leader' : '');
        row.innerHTML =
          `<div class="sym-cmp-top">` +
            `<span><strong>#${rankIdx + 1} ${esc(item.opt.name)}</strong> ${item.opt.tagline ? '<small>' + esc(item.opt.tagline) + '</small>' : ''}</span>` +
            `<span class="sym-cmp-score">${item.score.toFixed(2)} / 10</span>` +
          `</div>` +
          `<div class="sym-cmp-track"><div class="sym-cmp-fill" style="width:${pct.toFixed(1)}%"></div></div>`;
        board.appendChild(row);
      });
    };

    spec.criteria.forEach((cr) => {
      const row = document.createElement('div');
      row.className = 'sym-slider-row';
      const top = document.createElement('div');
      top.className = 'sym-slider-head';
      const lbl = document.createElement('span');
      lbl.textContent = cr.label || cr.id;
      const vsp = document.createElement('strong');
      vsp.className = 'sym-slider-val';
      vsp.textContent = 'w=' + weights[cr.id];
      top.appendChild(lbl);
      top.appendChild(vsp);
      const inp = document.createElement('input');
      inp.type = 'range';
      inp.className = 'sym-range-input';
      inp.min = '0'; inp.max = '10'; inp.step = '1';
      inp.value = String(weights[cr.id]);
      inp.addEventListener('input', () => {
        weights[cr.id] = Number(inp.value);
        vsp.textContent = 'w=' + weights[cr.id];
        draw();
      });
      row.appendChild(top);
      row.appendChild(inp);
      slidersWrap.appendChild(row);
    });
    draw();
  }

  /* ---------- 7. Active Mastery Flashcards & Quiz Studio (quiz / flashcards) ---------- */
  function renderQuizFlashcards(stageEl, rec) {
    const spec = tryParseJson(rec.specObj || rec.code);
    if (!spec) {
      stageEl.innerHTML = '<div class="sym-eq-fallback">Invalid quiz/flashcards JSON spec.</div>';
      return;
    }
    const wrap = document.createElement('div');
    wrap.className = 'sym-quiz-wrap';

    if (Array.isArray(spec.cards) && spec.cards.length) {
      const grid = document.createElement('div');
      grid.className = 'sym-fc-grid';
      spec.cards.forEach((cd, i) => {
        const card = document.createElement('button');
        card.type = 'button';
        card.className = 'sym-fc-card';
        let flipped = false;
        const paint = () => {
          card.classList.toggle('flipped', flipped);
          card.innerHTML =
            `<div class="sym-fc-tag">${flipped ? 'ANSWER' : ('CARD ' + (i + 1) + ' (CLICK TO FLIP)')}</div>` +
            `<div class="sym-fc-body">${esc(flipped ? (cd.a || '') : (cd.q || ''))}</div>`;
        };
        card.addEventListener('click', () => { flipped = !flipped; paint(); });
        paint();
        grid.appendChild(card);
      });
      wrap.appendChild(grid);
    }

    if (Array.isArray(spec.questions) && spec.questions.length) {
      let correct = 0, answered = 0;
      const scoreEl = document.createElement('div');
      scoreEl.className = 'sym-art-sha';
      scoreEl.textContent = `Score: 0 / ${spec.questions.length}`;
      wrap.appendChild(scoreEl);

      spec.questions.forEach((q, qi) => {
        const box = document.createElement('div');
        box.className = 'sym-q-box';
        const p = document.createElement('div');
        p.className = 'sym-q-prompt';
        p.textContent = `${qi + 1}. ${q.prompt || ''}`;
        const opts = document.createElement('div');
        opts.className = 'sym-q-opts';
        const exp = document.createElement('div');
        exp.className = 'sym-q-exp';
        let locked = false;
        (q.options || []).forEach((optTxt, oi) => {
          const b = document.createElement('button');
          b.type = 'button';
          b.className = 'sym-mini-btn';
          b.textContent = optTxt;
          b.addEventListener('click', () => {
            if (locked) return;
            locked = true;
            answered += 1;
            const ok = oi === Number(q.answer_index);
            if (ok) correct += 1;
            b.classList.add(ok ? 'accent' : 'danger');
            exp.textContent = (ok ? 'Correct. ' : 'Incorrect. ') + String(q.explanation || '');
            scoreEl.textContent = `Score: ${correct} / ${spec.questions.length} (${answered} answered)`;
          });
          opts.appendChild(b);
        });
        box.appendChild(p);
        box.appendChild(opts);
        box.appendChild(exp);
        wrap.appendChild(box);
      });
    }
    stageEl.appendChild(wrap);
  }

  /* ---------- 8. Proof-Carrying RDKit 2D Molecule Card (chem) ---------- */
  async function renderChemMolecule(stageEl, rec) {
    const parsed = tryParseJson(rec.specObj || rec.code);
    const smiles = (parsed && parsed.smiles) ? String(parsed.smiles).trim() : String(rec.code || '').trim().split(/\r?\n/)[0].trim();
    const label = (parsed && (parsed.name || parsed.title)) ? String(parsed.name || parsed.title) : smiles;
    stageEl.innerHTML = `<div class="sym-pending-artifact"><span class="sym-pending-dot"></span><span>Computing exact Organ 73 RDKit 2D structure for ${esc(label)} (0 MB VRAM)...</span></div>`;
    try {
      const resp = await fetch('/api/canvas/render_chem', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ smiles, name: label }),
      });
      const d = await resp.json();
      if (!d.ok) {
        stageEl.innerHTML = `<div class="sym-eq-fallback">RDKit verification failed: ${esc(d.error || 'invalid SMILES')}</div>`;
        return;
      }
      stageEl.innerHTML = '';
      const wrap = document.createElement('div');
      wrap.className = 'sym-chem-wrap';
      if (d.svg) {
        const svgHost = document.createElement('div');
        svgHost.className = 'sym-svg-host';
        svgHost.innerHTML = C.sanitizeSvgString(d.svg) || '';
        wrap.appendChild(svgHost);
      }
      const p = d.properties || {};
      const pills = document.createElement('div');
      pills.className = 'sym-chem-pills';
      const items = [
        ['Formula', p.formula],
        ['MW', p.mw != null ? (Number(p.mw).toFixed(2) + ' Da') : null],
        ['LogP', p.logp != null ? Number(p.logp).toFixed(2) : null],
        ['TPSA', p.tpsa != null ? (Number(p.tpsa).toFixed(1) + ' A^2') : null],
        ['QED', p.qed != null ? Number(p.qed).toFixed(3) : null],
        ['Lipinski', p.lipinski_pass != null ? (p.lipinski_pass ? 'PASS' : 'VIOLATION') : null],
        ['SHA', d.proof_sha16 ? String(d.proof_sha16).slice(0, 12) : null],
      ].filter((x) => x[1] != null);
      pills.innerHTML = items.map(([k, v]) => `<span class="sym-chem-pill"><b>${esc(k)}:</b> ${esc(v)}</span>`).join('');
      wrap.appendChild(pills);
      stageEl.appendChild(wrap);
    } catch (err) {
      stageEl.innerHTML = `<div class="sym-eq-fallback">RDKit API error: ${esc(err && err.message ? err.message : err)}</div>`;
    }
  }

  /* Register all 8 declarative Alienware output primitives */
  C.registerRenderer(['sim', 'lab'], renderSimLab);
  C.registerRenderer(['slides', 'deck'], renderSlidesDeck);
  C.registerRenderer(['dashboard', 'bento'], renderBentoDashboard);
  C.registerRenderer(['mindmap'], renderMindmap);
  C.registerRenderer(['timeline'], renderTimeline);
  C.registerRenderer(['compare', 'matrix'], renderCompareMatrix);
  C.registerRenderer(['quiz', 'flashcards'], renderQuizFlashcards);
  C.registerRenderer(['chem'], renderChemMolecule);
  C.safeEvalMathExpr = safeEvalMathExpr;
})();
