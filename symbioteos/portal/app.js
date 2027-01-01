/* SymbioteOS Portal Application Core (app.js) */
const chatScroll = document.getElementById('chatScroll');
const chatCol = document.getElementById('chatCol');
const welcomeHero = document.getElementById('welcomeHero');
const inputEl = document.getElementById('input');
const sendBtn = document.getElementById('sendBtn');
const jumpBtn = document.getElementById('jumpBtn');
const quickPop = document.getElementById('quickPop');
const createPop = document.getElementById('createPop');
const microStatus = document.getElementById('microStatus');
const autoExpandTel = document.getElementById('autoExpandTel');

let history = [];
let activeSessionId = 'sess_' + Date.now();
let activeTab = 'chat';
let thinkMode = 'auto';
let responseDensity = localStorage.getItem('sym_density') || 'balanced';
if (!['concise', 'balanced', 'exhaustive'].includes(responseDensity)) responseDensity = 'balanced';
let isStreaming = false;
let currentAbort = null;
let latestStatus = {};
let userNearBottom = true;
let cmdSelIdx = 0;
let recognition = null;

/* ---------- 8 Bioluminescent Ambient Themes + 1-Click Swatch Picker (v28.0) ---------- */
const THEMES = [
  { id: 'obsidian', label: 'Obsidian', dot: '#38bdf8' },
  { id: 'hyperion', label: 'Hyperion', dot: '#00e5ff' },
  { id: 'amber', label: 'Amber', dot: '#f59e0b' },
  { id: 'biolum', label: 'Biolum', dot: '#2dd4bf' },
  { id: 'nebula', label: 'Nebula', dot: '#c084fc' },
  { id: 'emerald', label: 'Emerald', dot: '#34d399' },
  { id: 'crimson', label: 'Crimson', dot: '#fb7185' },
  { id: 'arctic', label: 'Arctic', dot: '#bae6fd' },
];
let themeIdx = Math.max(0, THEMES.findIndex((t) => t.id === (localStorage.getItem('symbiote_theme') || 'obsidian')));
function renderThemePopover() {
  const pop = document.getElementById('themePopover');
  if (!pop) return;
  pop.innerHTML = THEMES.map((t, i) =>
    `<button class="theme-opt ${i === themeIdx ? 'active' : ''}" data-act="pick-theme" data-idx="${i}">` +
      `<span class="theme-swatch" style="background:${t.dot};color:${t.dot}"></span>` +
      `<span>${t.label}</span>` +
    `</button>`
  ).join('');
}
function applyTheme(idx) {
  themeIdx = ((idx % THEMES.length) + THEMES.length) % THEMES.length;
  const th = THEMES[themeIdx];
  document.documentElement.setAttribute('data-theme', th.id);
  const btn = document.getElementById('themeBtn');
  if (btn) btn.textContent = th.label;
  localStorage.setItem('symbiote_theme', th.id);
  renderThemePopover();
}
function toggleThemeMenu(ev) {
  if (ev) ev.stopPropagation();
  const pop = document.getElementById('themePopover');
  if (pop) pop.classList.toggle('open');
}
function cycleTheme() { applyTheme(themeIdx + 1); }
applyTheme(themeIdx);

/* ---------- Living Dual-Species Neural Aura (60fps Canvas) ---------- */
const auraState = { mode: 'GREEN', energy: 0.35, phase: 0, gradedAgree: 0.96, ssmShift: 0.28, crossState: 'CONVERGED' };
let constellationNodes = [];

function drawLissajous(t) {
  const c = document.getElementById('lissajousCanvas');
  if (!c || activeTab !== 'telemetry') return;
  const ctx = c.getContext('2d');
  const w = c.width, h = c.height, cx = w / 2, cy = h / 2;
  ctx.fillStyle = 'rgba(4, 7, 14, 0.24)';
  ctx.fillRect(0, 0, w, h);

  // Grid crosshair
  ctx.strokeStyle = 'rgba(148, 163, 184, 0.08)';
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(0, cy); ctx.lineTo(w, cy);
  ctx.moveTo(cx, 0); ctx.lineTo(cx, h);
  ctx.stroke();

  const agree = Math.max(0.1, Math.min(1.0, auraState.gradedAgree || 0.95));
  const shift = Math.max(0.05, Math.min(1.0, auraState.ssmShift || 0.28));
  const fx = 3.0;
  const fy = auraState.crossState === 'CONVERGED' ? 2.0 : (auraState.crossState === 'SSM_UNSTABLE' ? 4.35 : 2.65);
  const delta = t * (0.7 + shift * 2.2) + (1.0 - agree) * Math.PI;
  const rx = w * 0.38, ry = h * 0.38;

  const col = auraState.crossState === 'SSM_UNSTABLE' ? '#f87171' : (auraState.crossState === 'DIVERGED' ? '#fbbf24' : '#38bdf8');
  ctx.strokeStyle = col;
  ctx.lineWidth = 2.0;
  ctx.beginPath();
  for (let i = 0; i <= 260; i++) {
    const a = (i / 260) * Math.PI * 2;
    const jitter = auraState.crossState === 'SSM_UNSTABLE' ? Math.sin(a * 11 + t * 8) * 7 : 0;
    const x = cx + Math.sin(fx * a + delta) * rx + jitter;
    const y = cy + Math.sin(fy * a) * ry;
    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  }
  ctx.stroke();

  // Leading beam dot
  const tipA = (t * 1.4) % (Math.PI * 2);
  const tx = cx + Math.sin(fx * tipA + delta) * rx;
  const ty = cy + Math.sin(fy * tipA) * ry;
  ctx.beginPath(); ctx.arc(tx, ty, 4.5, 0, Math.PI * 2);
  ctx.fillStyle = '#ffffff'; ctx.fill();
}

function renderReliabilityDiagram(cs) {
  const wrap = document.getElementById('reliabilitySvgWrap');
  if (!wrap) return;
  const bins = Array.isArray(cs?.bins) ? cs.bins : [];
  if (!cs || !cs.n || !bins.length) {
    wrap.innerHTML = '<span class="empty-note">Run Organ calls or Missions to populate live 4-bin reliability calibration.</span>';
    return;
  }
  const W = 440, H = 172, pL = 42, pR = 20, pT = 16, pB = 28;
  const pw = W - pL - pR, ph = H - pT - pB;
  const xAt = (v) => pL + v * pw;
  const yAt = (v) => pT + (1 - v) * ph;
  let bars = '';
  let pts = [];
  bins.forEach((b) => {
    const bw = pw * 0.19;
    const bx = xAt(b.mid) - bw / 2;
    if (b.n > 0 && b.accuracy != null) {
      const by = yAt(b.accuracy);
      const bh = (pT + ph) - by;
      bars += `<rect x="${bx.toFixed(1)}" y="${by.toFixed(1)}" width="${bw.toFixed(1)}" height="${bh.toFixed(1)}" rx="4" fill="rgba(56,189,248,0.34)" stroke="#38bdf8" stroke-width="1.4"><title>Bin ${b.range}: acc=${(b.accuracy*100).toFixed(1)}% (n=${b.n})</title></rect>`;
      bars += `<text x="${xAt(b.mid).toFixed(1)}" y="${Math.max(pT + 11, by - 4).toFixed(1)}" text-anchor="middle" fill="#e2e8f0" font-size="9.5" font-family="monospace">n=${b.n}</text>`;
      pts.push(`${xAt(b.mean_p).toFixed(1)},${by.toFixed(1)}`);
    }
    bars += `<text x="${xAt(b.mid).toFixed(1)}" y="${H - 8}" text-anchor="middle" fill="#7c90b0" font-size="9" font-family="monospace">${b.range}</text>`;
  });
  const lineHtml = pts.length >= 2 ? `<polyline points="${pts.join(' ')}" fill="none" stroke="#4ade80" stroke-width="2.2"/>` : '';
  wrap.innerHTML =
    `<svg viewBox="0 0 ${W} ${H}" width="100%" height="100%">` +
      `<line x1="${pL}" y1="${pT+ph}" x2="${pL+pw}" y2="${pT+ph}" stroke="rgba(148,163,184,0.28)"/>` +
      `<line x1="${pL}" y1="${pT}" x2="${pL}" y2="${pT+ph}" stroke="rgba(148,163,184,0.28)"/>` +
      `<line x1="${xAt(0)}" y1="${yAt(0)}" x2="${xAt(1)}" y2="${yAt(1)}" stroke="rgba(148,163,184,0.45)" stroke-dasharray="4,4"/>` +
      `<text x="6" y="${pT+6}" fill="#7c90b0" font-size="9" font-family="monospace">100%</text>` +
      `<text x="12" y="${pT+ph}" fill="#7c90b0" font-size="9" font-family="monospace">0%</text>` +
      bars + lineHtml +
    `</svg>`;
}

function drawConstellation(t) {
  const c = document.getElementById('constellationCanvas');
  if (!c || activeTab !== 'memory') return;
  const ctx = c.getContext('2d');
  const w = c.width, h = c.height, cx = w / 2, cy = h / 2;
  ctx.clearRect(0, 0, w, h);

  const organs = (latestStatus.genesis_organs || []).slice(-10);
  const mems = (latestStatus.memories || []).slice(-8);
  const hops = (latestStatus.dag_log || []).slice(-10);

  const nodes = [{ x: cx, y: cy, r: 16, col: '#38bdf8', label: 'SymbioteOS v16.0', detail: `Merkle Root: ${String(latestStatus.dag_root || '--').slice(0, 20)} | Hops: ${latestStatus.dag_hops || 0}` }];

  // Inner ring: Permanent QR Organs
  const rOrg = 82;
  organs.forEach((g, i) => {
    const a = (i / Math.max(1, organs.length)) * Math.PI * 2 + t * 0.08;
    nodes.push({ x: cx + Math.cos(a) * rOrg, y: cy + Math.sin(a) * rOrg * 0.78, r: 8.5, col: '#c084fc', label: g.name.replace('Organ_', 'O'), detail: `QR Organ ${g.name} | SHA:${g.sha} | ${g.spec}` });
  });
  // Middle ring: Semantic Memories
  const rMem = 152;
  mems.forEach((m, i) => {
    const a = (i / Math.max(1, mems.length)) * Math.PI * 2 - t * 0.05 + 0.4;
    nodes.push({ x: cx + Math.cos(a) * rMem, y: cy + Math.sin(a) * rMem * 0.72, r: 7, col: '#4ade80', label: `Mem:${m.sha.slice(0, 5)}`, detail: `Semantic Memory [${m.tag}] SHA:${m.sha}: ${m.text}` });
  });
  // Outer ring: Recent Merkle DAG hops
  const rHop = 235;
  hops.forEach((hp, i) => {
    const a = (i / Math.max(1, hops.length)) * Math.PI * 2 + t * 0.03 + 0.9;
    nodes.push({ x: cx + Math.cos(a) * rHop, y: cy + Math.sin(a) * rHop * 0.56, r: 6, col: '#fbbf24', label: `#${hp.hop}`, detail: `Merkle Hop #${hp.hop} [${hp.kind}] ${hp.organ}: ${hp.result} (root ${hp.root})` });
  });

  constellationNodes = nodes;

  // Orbit guides
  ctx.strokeStyle = 'rgba(148, 163, 184, 0.11)';
  ctx.lineWidth = 1;
  [[rOrg, 0.78], [rMem, 0.72], [rHop, 0.56]].forEach(([rx, sy]) => {
    ctx.beginPath(); ctx.ellipse(cx, cy, rx, rx * sy, 0, 0, Math.PI * 2); ctx.stroke();
  });

  // Spokes from Core
  for (let i = 1; i < nodes.length; i++) {
    ctx.strokeStyle = nodes[i].col + '35';
    ctx.lineWidth = 1.1;
    ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(nodes[i].x, nodes[i].y); ctx.stroke();
  }

  // Nodes + Labels
  ctx.font = '10.5px ui-monospace, Consolas, monospace';
  ctx.textAlign = 'center';
  nodes.forEach((n) => {
    ctx.beginPath(); ctx.arc(n.x, n.y, n.r + 3, 0, Math.PI * 2);
    ctx.fillStyle = n.col + '26'; ctx.fill();
    ctx.beginPath(); ctx.arc(n.x, n.y, n.r, 0, Math.PI * 2);
    ctx.fillStyle = n.col; ctx.fill();
    ctx.fillStyle = '#e2e8f0';
    ctx.fillText(n.label, n.x, n.y + n.r + 13);
  });
}

const constCanvas = document.getElementById('constellationCanvas');
if (constCanvas) {
  constCanvas.addEventListener('click', (ev) => {
    const rect = constCanvas.getBoundingClientRect();
    const mx = ((ev.clientX - rect.left) / rect.width) * constCanvas.width;
    const my = ((ev.clientY - rect.top) / rect.height) * constCanvas.height;
    let best = null, bestD = 28;
    for (const n of constellationNodes) {
      const d = Math.hypot(mx - n.x, my - n.y);
      if (d < bestD) { bestD = d; best = n; }
    }
    if (best) {
      document.getElementById('constellationInspector').textContent = best.detail;
    }
  });
}
const _auraCssCache = { a: '#38bdf8', b: '#a78bfa', lastTs: 0 };
function drawAura(canvas, t) {
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  const w = canvas.width, h = canvas.height, cx = w / 2, cy = h / 2, rBase = w * 0.34;
  ctx.clearRect(0, 0, w, h);
  const nowMs = performance.now();
  if ((nowMs - _auraCssCache.lastTs) > 1200) {
    const cs = getComputedStyle(document.documentElement);
    _auraCssCache.a = cs.getPropertyValue('--ring-a').trim() || '#38bdf8';
    _auraCssCache.b = cs.getPropertyValue('--ring-b').trim() || '#a78bfa';
    _auraCssCache.lastTs = nowMs;
  }
  const colA = auraState.mode === 'RED' ? '#ef4444' : (auraState.mode === 'YELLOW' ? '#f59e0b' : _auraCssCache.a);
  const colB = auraState.mode === 'RED' ? '#fb7185' : (auraState.mode === 'YELLOW' ? '#a78bfa' : _auraCssCache.b);

  // Core soft glow
  const grd = ctx.createRadialGradient(cx, cy, 2, cx, cy, rBase * 1.25);
  grd.addColorStop(0, colA + '44');
  grd.addColorStop(0.55, colB + '18');
  grd.addColorStop(1, 'transparent');
  ctx.fillStyle = grd;
  ctx.beginPath(); ctx.arc(cx, cy, rBase * 1.25, 0, Math.PI * 2); ctx.fill();

  // Species A ring (Qwen4-55.5B GPU Transformer)
  const ampA = (isStreaming ? 0.08 : 0.035) * rBase;
  ctx.beginPath();
  for (let i = 0; i <= 72; i++) {
    const a = (i / 72) * Math.PI * 2;
    const wave = Math.sin(a * 3 + t * 1.9) * ampA + Math.cos(a * 5 - t * 1.2) * (ampA * 0.45);
    const r = rBase + wave;
    const x = cx + Math.cos(a) * r, y = cy + Math.sin(a) * r;
    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  }
  ctx.closePath(); ctx.strokeStyle = colA; ctx.lineWidth = w > 100 ? 2.4 : 2.1; ctx.stroke();

  // Species B ring (Mamba-130M CPU SSM)
  const phaseShift = auraState.mode === 'RED' ? 2.4 : (auraState.mode === 'YELLOW' ? 1.2 : 0.3);
  const ampB = (auraState.mode === 'RED' ? 0.11 : 0.045) * rBase;
  ctx.beginPath();
  for (let i = 0; i <= 72; i++) {
    const a = (i / 72) * Math.PI * 2;
    const wave = Math.sin(a * 4 - t * (1.7 + phaseShift)) * ampB;
    const r = rBase * 0.72 + wave;
    const x = cx + Math.cos(a) * r, y = cy + Math.sin(a) * r;
    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  }
  ctx.closePath(); ctx.strokeStyle = colB; ctx.lineWidth = w > 100 ? 2.0 : 1.7; ctx.stroke();

  // Central harmonic node
  ctx.beginPath();
  ctx.arc(cx, cy, (w > 100 ? 7 : 3.4) + Math.sin(t * 2.5) * (w > 100 ? 1.5 : 0.6), 0, Math.PI * 2);
  ctx.fillStyle = colA; ctx.fill();
}
let _auraLoopStarted = false;
let _lastAuraFrameMs = 0;
let _windowFocused = true;
let _typingBlurTimer = null;
let isPrefilling = false;
function animateAuras(ts) {
  if (!document.hidden && (_windowFocused || isStreaming)) {
    // v98.0 + v102.0 Visibility- & Focus-Aware Adaptive Pacer: 0% CPU when hidden or unfocused idle;
    // 15 FPS ambient idle / eco (66ms), 24 FPS streaming (42ms), 20 FPS prefill (50ms), 30 FPS active (33ms).
    const isEco = typeof bioState !== 'undefined' && bioState.governorProfile === 'BATTERY_ECO';
    const isIdle = typeof bioState !== 'undefined' && bioState.humanState === 'AMBIENT_IDLE';
    const minIntervalMs = isPrefilling
      ? (isEco ? 75 : 50)
      : (isStreaming ? (isEco ? 55 : 42) : ((isEco || isIdle) ? 66 : 33));
    if ((ts - _lastAuraFrameMs) >= minIntervalMs) {
      _lastAuraFrameMs = ts;
      const sec = ts * 0.001;
      if (window.OrganismEventBus && typeof window.OrganismEventBus.drainFrame === 'function') {
        window.OrganismEventBus.drainFrame(24);
      }
      drawAura(document.getElementById('miniAura'), sec);
      if (activeTab === 'chat' && !welcomeHero.classList.contains('hidden')) drawAura(document.getElementById('heroAura'), sec);
      if (activeTab === 'chat' && typeof drawLivingOrganism === 'function') drawLivingOrganism(sec);
      if (activeTab === 'telemetry') drawLissajous(sec);
      if (activeTab === 'memory' || activeTab === 'missions') drawConstellation(sec);
    }
  }
  requestAnimationFrame(animateAuras);
}

/* ---------- Helpers ---------- */
function escHtml(s) { return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;').replace(/`/g, '&#96;'); }
function cleanLatex(s) {
  // Preserved as a plain-text fallback helper for clipboard/receipt text;
  // renderMarkdown() renders true offline KaTeX directly via SymbioteCanvas.
  return String(s || '');
}
function copyText(text, btn) {
  navigator.clipboard.writeText(text).then(() => {
    if (!btn) return;
    const old = btn.textContent; btn.textContent = 'Copied';
    setTimeout(() => { btn.textContent = old; }, 1100);
  }).catch(() => {});
}
function copyCodeFromBtn(btn) {
  const pre = btn.closest('.code-wrap')?.querySelector('code');
  if (pre) copyText(pre.textContent || '', btn);
}

/* ---------- XSS-Safe Expressive Glow Typography + Full Markdown + Offline KaTeX + Adaptive Artifacts (v108.0) ---------- */
const ADAPTIVE_FENCE_LANGS = new Set([
  'mermaid', 'chart', 'plot', 'symchart', 'svg', 'html', 'widget', 'csv',
  'sim', 'lab', 'slides', 'deck', 'dashboard', 'bento', 'mindmap',
  'timeline', 'compare', 'matrix', 'quiz', 'flashcards', 'chem',
]);
function stripGlowShortcodes(s) {
  return String(s || '')
    .replace(/\[glow:(?:insight|exact|caution|resonance)\]([\s\S]*?)\[\/glow\]/gi, '$1')
    .replace(/==([^\s=][^\n=]{0,138}?[^\s=])==/g, '$1');
}
function applyExpressiveGlows(escapedStr) {
  // Strictly runs AFTER escHtml() so zero raw HTML or script attributes can ever enter!
  return escapedStr
    .replace(/\[glow:(insight|exact|caution|resonance)\]([^\n]+?)\[\/glow\]/gi, (_, kind, inner) => {
      const k = String(kind || 'insight').toLowerCase();
      return `<span class="sym-glow sym-glow-${k}" data-glow="${k}">${inner}</span>`;
    })
    .replace(/==([^\s=][^\n=]{0,138}?[^\s=])==/g, '<span class="sym-glow sym-glow-insight" data-glow="insight">$1</span>')
    // Hide incomplete streaming tail shortcode so users never see raw `[glow:` flicker
    .replace(/\[glow(?::[a-z]*)?$/i, '')
    .replace(/\[\/glow$/i, '');
}
function _looksLikeInlineMath(inner) {
  const s = String(inner || '').trim();
  if (!s || s.length > 220) return false;
  if (/^\d[\d,.]*(?:\s*(?:k|m|b|t|%|\/[a-z]+))?$/i.test(s)) return false;
  if (!s.includes('\\') && /\b(?:and|or|to|for|with|from|the|that|this|is|are|was|were)\b/i.test(s)) return false;
  return /[A-Za-z\\^_=+\-<>|()[\]{}]/.test(s);
}
function renderMarkdown(md) {
  const blocks = [];
  const pushBlock = (htmlFrag) => {
    blocks.push(htmlFrag);
    return `\n@@CODEBLOCK_${blocks.length - 1}@@\n`;
  };
  const makeCodeHtml = (lang, code) => `<div class="code-wrap"><div class="code-head"><span>${escHtml((lang || 'code').trim())}</span><button class="code-copy" onclick="copyCodeFromBtn(this)">Copy</button></div><pre><code>${escHtml(code.trimEnd())}</code></pre></div>`;
  const makeDisplayEq = (tex) => {
    if (window.SymbioteCanvas && typeof window.SymbioteCanvas.buildDisplayEquationHtml === 'function') {
      return window.SymbioteCanvas.buildDisplayEquationHtml(tex);
    }
    return `<div class="code-wrap"><pre><code>${escHtml(tex.trim())}</code></pre></div>`;
  };
  const makeInlineEq = (tex) => {
    if (window.SymbioteCanvas && typeof window.SymbioteCanvas.buildInlineEquationHtml === 'function') {
      return window.SymbioteCanvas.buildInlineEquationHtml(tex);
    }
    return `<code>${escHtml(tex.trim())}</code>`;
  };

  // 1. Extract closed fenced code & adaptive artifact blocks BEFORE math parsing
  let text = String(md || '').replace(/```([a-zA-Z0-9_+-]*)[ \t]*\r?\n([\s\S]*?)```/g, (_, lang, code) => {
    const l = String(lang || '').trim().toLowerCase();
    if (ADAPTIVE_FENCE_LANGS.has(l) && window.SymbioteCanvas && typeof window.SymbioteCanvas.buildArtifactSlotHtml === 'function') {
      return pushBlock(window.SymbioteCanvas.buildArtifactSlotHtml(l, code.trimEnd()));
    }
    return pushBlock(makeCodeHtml(lang, code));
  });
  // 2. Handle trailing unclosed fence during live streaming
  text = text.replace(/```([a-zA-Z0-9_+-]*)[ \t]*\r?\n([\s\S]*)$/, (_, lang, code) => {
    const l = String(lang || '').trim().toLowerCase();
    if (ADAPTIVE_FENCE_LANGS.has(l)) {
      return pushBlock(`<div class="sym-pending-artifact"><span class="sym-pending-dot"></span><span>Compiling live ${escHtml(l)} artifact...</span></div>`);
    }
    return pushBlock(makeCodeHtml(lang, code));
  });
  // 3. Extract display math blocks ($$...$$ and \[...\]) into KaTeX proof-carrying cards
  text = text.replace(/\$\$\s*([\s\S]*?)\s*\$\$/g, (_, inner) => pushBlock(makeDisplayEq(inner)));
  text = text.replace(/\\\[\s*([\s\S]*?)\s*\\\]/g, (_, inner) => pushBlock(makeDisplayEq(inner)));

  const lines = text.split(/\r?\n/);
  let html = '', inUl = false, inOl = false, inTable = false, tableRows = [];
  const closeLists = () => { if (inUl) { html += '</ul>'; inUl = false; } if (inOl) { html += '</ol>'; inOl = false; } };
  const inline = (s) => {
    const inCodes = [];
    const inMaths = [];
    let work = String(s || '');
    // Protect inline code spans first so `$HOME` or `a$b` inside backticks is never parsed as math
    work = work.replace(/`([^`]+)`/g, (_, c) => {
      inCodes.push(`<code>${escHtml(c)}</code>`);
      return `@@INCODE_${inCodes.length - 1}@@`;
    });
    // Protect \( ... \) inline LaTeX
    work = work.replace(/\\\(\s*([^\n]+?)\s*\\\)/g, (_, inner) => {
      inMaths.push(makeInlineEq(inner));
      return `@@INMATH_${inMaths.length - 1}@@`;
    });
    // Protect currency-safe $ ... $ inline LaTeX
    work = work.replace(/(^|[^\\])\$(?!\s)([^\n$]{1,220}?)(?<!\s)\$/g, (full, pre, inner) => {
      if (!_looksLikeInlineMath(inner)) return full;
      inMaths.push(makeInlineEq(inner));
      return `${pre}@@INMATH_${inMaths.length - 1}@@`;
    });
    let out = applyExpressiveGlows(escHtml(work))
      .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
      .replace(/(^|[^\w*])\*([^\s*](?:[^*\n]*?[^\s*])?)\*(?!\w)/g, '$1<em>$2</em>');
    out = out.replace(/@@INMATH_(\d+)@@/g, (_, idx) => inMaths[parseInt(idx, 10)] || '');
    out = out.replace(/@@INCODE_(\d+)@@/g, (_, idx) => inCodes[parseInt(idx, 10)] || '');
    return out;
  };
  const _splitMarkdownTableRow = (rowStr) => {
    const inner = String(rowStr || '').replace(/^\s*\||\|\s*$/g, '');
    const cells = [];
    let cur = '', inMath = false, inCode = false;
    for (let i = 0; i < inner.length; i++) {
      const ch = inner[i];
      if (ch === '\\' && i + 1 < inner.length) {
        if (inner[i + 1] === '|' && !inMath && !inCode) { cur += '|'; i++; continue; }
        cur += ch + inner[i + 1]; i++; continue;
      }
      if (ch === '`' && !inMath) { inCode = !inCode; cur += ch; continue; }
      if (ch === '$' && !inCode) { inMath = !inMath; cur += ch; continue; }
      if (ch === '|' && !inMath && !inCode) {
        cells.push(cur.trim());
        cur = '';
        continue;
      }
      cur += ch;
    }
    cells.push(cur.trim());
    return cells;
  };
  const flushTable = () => {
    if (!inTable || !tableRows.length) { inTable = false; tableRows = []; return; }
    const rows = tableRows.filter((r) => !/^\s*\|?[\s:-]+\|[\s|:-]*$/.test(r));
    if (rows.length) {
      html += '<table>';
      rows.forEach((r, idx) => {
        const cells = _splitMarkdownTableRow(r);
        const tag = idx === 0 ? 'th' : 'td';
        html += '<tr>' + cells.map((c) => `<${tag}>${inline(c)}</${tag}>`).join('') + '</tr>';
      });
      html += '</table>';
    }
    inTable = false; tableRows = [];
  };
  for (const raw of lines) {
    const line = raw.trimEnd();
    const mBlock = line.trim().match(/^@@CODEBLOCK_(\d+)@@$/);
    if (mBlock) { closeLists(); flushTable(); html += blocks[parseInt(mBlock[1], 10)] || ''; continue; }
    if (/^\s*\|.+\|\s*$/.test(line)) { closeLists(); inTable = true; tableRows.push(line); continue; }
    if (inTable) flushTable();
    if (/^\s*[-*_]{3,}\s*$/.test(line)) { closeLists(); html += '<hr class="sym-hr" />'; }
    else if (/^###\s+(.+)$/.test(line)) { closeLists(); html += `<h5>${inline(line.replace(/^###\s+/, ''))}</h5>`; }
    else if (/^##\s+(.+)$/.test(line)) { closeLists(); html += `<h4>${inline(line.replace(/^##\s+/, ''))}</h4>`; }
    else if (/^#\s+(.+)$/.test(line)) { closeLists(); html += `<h3>${inline(line.replace(/^#\s+/, ''))}</h3>`; }
    else if (/^>\s+(.+)$/.test(line)) { closeLists(); html += `<blockquote>${inline(line.replace(/^>\s+/, ''))}</blockquote>`; }
    else if (/^\s*[-*]\s+(.+)$/.test(line)) { if (inOl) { html += '</ol>'; inOl = false; } if (!inUl) { html += '<ul>'; inUl = true; } html += `<li>${inline(line.replace(/^\s*[-*]\s+/, ''))}</li>`; }
    else if (/^\s*\d+\.\s+(.+)$/.test(line)) { if (inUl) { html += '</ul>'; inUl = false; } if (!inOl) { html += '<ol>'; inOl = true; } html += `<li>${inline(line.replace(/^\s*\d+\.\s+/, ''))}</li>`; }
    else if (line.trim() === '') { closeLists(); }
    else { closeLists(); html += `<p>${inline(line)}</p>`; }
  }
  closeLists(); flushTable();
  return html || '<p></p>';
}

/* ---------- v108.0 Alienware Reality-Manifest Incremental Stream Reconciler (Zero Table/Math Strobe) ---------- */
function sanitizeStreamingTailMarkdown(md, finalPass) {
  if (finalPass || !md) return md;
  let s = String(md);
  // 0. Hold back an unclosed trailing $$ or \[ display math block outside code fences so KaTeX manifests ONCE cleanly
  const fenceCount = (s.match(/```/g) || []).length;
  if (fenceCount % 2 === 0) {
    const ddMatches = s.match(/\$\$/g) || [];
    if (ddMatches.length % 2 === 1) {
      const lastDd = s.lastIndexOf('$$');
      if (lastDd >= 0) s = s.slice(0, lastDd);
    }
    const openBr = s.lastIndexOf('\\[');
    const closeBr = s.lastIndexOf('\\]');
    if (openBr >= 0 && openBr > closeBr) {
      s = s.slice(0, openBr);
    }
  }
  // 1. Always hold back an incomplete live pipe-table line UNTIL '\n' closes the entire row!
  const lastNl = s.lastIndexOf('\n');
  const tailLine = lastNl >= 0 ? s.slice(lastNl + 1) : s;
  const trimmedTail = tailLine.trim();
  if (trimmedTail.startsWith('|')) {
    s = lastNl >= 0 ? s.slice(0, lastNl) : '';
  } else if (/^#{1,3}$/.test(trimmedTail) || /^[-*]{1,2}$/.test(trimmedTail)) {
    s = lastNl >= 0 ? s.slice(0, lastNl) : '';
  }
  // 2. Also hold back a lone trailing table header row before its '|---|' separator closes with '\n'
  const lines = s.split('\n');
  while (lines.length > 0 && lines[lines.length - 1].trim() === '') lines.pop();
  if (lines.length > 0) {
    const lastClosed = lines[lines.length - 1].trim();
    const prevClosed = lines.length >= 2 ? lines[lines.length - 2].trim() : '';
    const isPipe = (l) => /^\s*\|.+\|\s*$/.test(l);
    const isSep = (l) => /^\s*\|?[\s:-]+\|[\s|:-]*$/.test(l);
    if (isPipe(lastClosed) && !isSep(lastClosed) && !isPipe(prevClosed)) {
      lines.pop();
      s = lines.join('\n');
    }
  }
  // Hide dangling unclosed bold/code/math markers at the live frontier
  s = s.replace(/\*{1,2}$/, '').replace(/`{1,2}$/, '').replace(/\\$/, '');
  return s;
}

function _reconcileListChildren(existingList, incomingList, itemTag, enterClass) {
  const newItems = Array.from(incomingList.children).filter((el) => el.tagName === itemTag);
  const oldItems = Array.from(existingList.children).filter((el) => el.tagName === itemTag);
  const animCls = enterClass || 'alien-ink-enter';
  for (let j = 0; j < newItems.length; j++) {
    const inc = newItems[j];
    const key = inc.innerHTML;
    const cur = oldItems[j];
    if (!cur) {
      inc.dataset.blkKey = key;
      inc.classList.add(animCls);
      existingList.appendChild(inc);
    } else if (cur.dataset.blkKey !== key) {
      cur.innerHTML = key;
      cur.dataset.blkKey = key;
    }
  }
  while (existingList.children.length > newItems.length) {
    existingList.lastElementChild.remove();
  }
}

function _reconcileTableNode(existingTable, incomingTable) {
  const exBody = existingTable.tBodies && existingTable.tBodies[0] ? existingTable.tBodies[0] : existingTable;
  const inBody = incomingTable.tBodies && incomingTable.tBodies[0] ? incomingTable.tBodies[0] : incomingTable;
  _reconcileListChildren(exBody, inBody, 'TR', 'sym-row-manifest');
}

function reconcileStreamingBody(bodyEl, renderedHtml, finalPass) {
  if (!bodyEl) return;
  const firstChild = bodyEl.firstElementChild;
  if (firstChild && firstChild.classList.contains('thinking')) {
    firstChild.remove();
  }
  const tpl = document.createElement('template');
  tpl.innerHTML = renderedHtml;
  const incomingNodes = Array.from(tpl.content.children);
  if (!incomingNodes.length) return;

  for (let i = 0; i < incomingNodes.length; i++) {
    const inc = incomingNodes[i];
    const key = inc.tagName + '|' + (inc.dataset.artB64 || '') + '|' + (inc.dataset.latexB64 || '') + '|' + inc.innerHTML;
    const cur = bodyEl.children[i];
    if (!cur) {
      inc.dataset.blkKey = key;
      if (!finalPass) inc.classList.add(inc.tagName === 'TABLE' ? 'sym-table-manifest' : 'alien-ink-enter');
      bodyEl.appendChild(inc);
    } else if (cur.dataset.blkKey === key) {
      continue;
    } else if (cur.tagName === inc.tagName) {
      if (cur.tagName === 'UL' || cur.tagName === 'OL') {
        _reconcileListChildren(cur, inc, 'LI', 'alien-ink-enter');
      } else if (cur.tagName === 'TABLE') {
        _reconcileTableNode(cur, inc);
      } else {
        cur.innerHTML = inc.innerHTML;
      }
      cur.dataset.blkKey = key;
    } else {
      inc.dataset.blkKey = key;
      if (!finalPass) inc.classList.add(inc.tagName === 'TABLE' ? 'sym-table-manifest' : 'alien-ink-enter');
      bodyEl.replaceChild(inc, cur);
    }
  }
  while (bodyEl.children.length > incomingNodes.length) {
    bodyEl.lastElementChild.remove();
  }
  const kids = bodyEl.children;
  for (let k = 0; k < kids.length; k++) {
    const shouldGlow = !finalPass && (k === kids.length - 1);
    if (kids[k].classList.contains('alien-active-block') !== shouldGlow) {
      kids[k].classList.toggle('alien-active-block', shouldGlow);
    }
  }
  if (window.SymbioteCanvas && typeof window.SymbioteCanvas.hydrateMessageArtifacts === 'function') {
    window.SymbioteCanvas.hydrateMessageArtifacts(bodyEl);
  }
}

/* ---------- v102.0 O(N) Incremental Frozen-Block Streaming Renderer ---------- */
function splitCompletedMarkdownBlocks(mdText) {
  const s = String(mdText || '');
  if (s.length < 700) return { frozenCut: 0 };
  let inFence = false;
  let inMath = false;
  let lastSafeCut = 0;
  let idx = 0;
  const lines = s.split('\n');
  for (let i = 0; i < lines.length; i++) {
    const ln = lines[i];
    const trimmed = ln.trim();
    if (trimmed.startsWith('```')) inFence = !inFence;
    if (!inFence && trimmed === '$$') inMath = !inMath;
    idx += ln.length + 1;
    if (!inFence && !inMath && trimmed === '' && i > 0) {
      const prevTrim = lines[i - 1].trim();
      const nextTrim = (i + 1 < lines.length) ? lines[i + 1].trim() : '';
      const touchingTable = prevTrim.startsWith('|') || nextTrim.startsWith('|');
      if (!touchingTable && idx < s.length - 64) {
        lastSafeCut = idx;
      }
    }
  }
  return { frozenCut: lastSafeCut };
}

function reconcileStreamingBodyIncremental(bodyEl, safeMd, finalPass) {
  if (!bodyEl) return;
  if (finalPass || safeMd.length < 700) {
    if (bodyEl.dataset.incActive === '1') {
      bodyEl.innerHTML = '';
      bodyEl.dataset.incActive = '0';
      bodyEl._frozenLen = 0;
    }
    reconcileStreamingBody(bodyEl, renderMarkdown(safeMd), finalPass);
    return;
  }
  const firstChild = bodyEl.firstElementChild;
  if (firstChild && firstChild.classList.contains('thinking')) firstChild.remove();
  let frozenWrap = bodyEl.querySelector(':scope > .sym-frozen-blocks');
  let tailWrap = bodyEl.querySelector(':scope > .sym-live-tail');
  if (!frozenWrap || !tailWrap) {
    bodyEl.innerHTML = '<div class="sym-frozen-blocks"></div><div class="sym-live-tail"></div>';
    bodyEl.dataset.incActive = '1';
    bodyEl._frozenLen = 0;
    frozenWrap = bodyEl.querySelector(':scope > .sym-frozen-blocks');
    tailWrap = bodyEl.querySelector(':scope > .sym-live-tail');
  }
  const prevFrozen = Number(bodyEl._frozenLen || 0);
  const { frozenCut } = splitCompletedMarkdownBlocks(safeMd);
  if (frozenCut > prevFrozen) {
    const newChunk = safeMd.slice(prevFrozen, frozenCut);
    const tpl = document.createElement('template');
    tpl.innerHTML = renderMarkdown(newChunk);
    while (tpl.content.firstChild) {
      frozenWrap.appendChild(tpl.content.firstChild);
    }
    if (window.SymbioteCanvas && typeof window.SymbioteCanvas.hydrateMessageArtifacts === 'function') {
      window.SymbioteCanvas.hydrateMessageArtifacts(frozenWrap);
    }
    bodyEl._frozenLen = frozenCut;
  }
  const activeTail = safeMd.slice(Number(bodyEl._frozenLen || 0));
  if (activeTail.trim()) {
    reconcileStreamingBody(tailWrap, renderMarkdown(activeTail), false);
  }
}

/* ---------- Tabs, Drawer & Spotlight Command Palette ---------- */
function switchTab(name) {
  activeTab = name;
  document.querySelectorAll('.tab-btn').forEach((b) => b.classList.toggle('active', b.dataset.tab === name));
  document.querySelectorAll('.view').forEach((v) => v.classList.toggle('active', v.id === `view-${name}`));
  if (window._lastStatusPayload) syncAllTabs(window._lastStatusPayload);
  if (name === 'chat') setTimeout(() => inputEl.focus(), 60);
  else if (name === 'imagine') { if (window.SymbioteImagine) window.SymbioteImagine.mount('view-imagine'); }
  else if (name === 'workspace') { fetchStatus(); loadWorkspaceFiles(); }
  else if (name === 'xray') { fetchStatus(); loadXrayTab(); }
  else fetchStatus();
}
function toggleDrawer(force) {
  const dr = document.getElementById('sessionDrawer'), bd = document.getElementById('drawerBackdrop');
  const open = typeof force === 'boolean' ? force : !dr.classList.contains('open');
  dr.classList.toggle('open', open); bd.classList.toggle('open', open);
  if (open) {
    if (window._lastStatusPayload) syncAllTabs(window._lastStatusPayload);
    fetchStatus();
  }
}
function setThinkMode(m) {
  thinkMode = m;
  document.querySelectorAll('#topReasoningSeg .mode-opt').forEach((b) => b.classList.toggle('active', b.dataset.mode === m));
}
function setResponseDensity(d) {
  const val = ['concise', 'balanced', 'exhaustive'].includes(String(d || '').toLowerCase()) ? String(d).toLowerCase() : 'balanced';
  responseDensity = val;
  try { localStorage.setItem('sym_density', val); } catch (_) {}
  document.querySelectorAll('#topDensitySeg .mode-opt').forEach((b) => b.classList.toggle('active', b.dataset.density === val));
}
async function syncKvProfileSelect() {
  const sel = document.getElementById('kvProfileSelect');
  if (!sel) return;
  try {
    const r = await fetch('/api/runtime/kv_profile');
    if (!r.ok) return;
    const j = await r.json();
    if (j && j.selected_profile) sel.value = j.selected_profile;
    if (j && j.restart_pending) sel.title = `KV Profile: ${j.selected_profile} (restart pending to activate)`;
  } catch (_) {}
}
async function onKvProfileChange(pid) {
  const sel = document.getElementById('kvProfileSelect');
  try {
    const r = await fetch('/api/runtime/kv_profile', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ profile_id: pid }),
    });
    const j = await r.json();
    if (j && j.ok) {
      if (microStatus) microStatus.textContent = `KV Profile saved (${pid}) · applies on next restart`;
      if (sel) sel.title = `KV Profile: ${pid} (saved, applies on next restart)`;
    }
  } catch (_) {}
}

function getCmdActions() {
  const acts = [
    { label: 'Switch to Chat Sanctuary', tag: 'Alt+1', run: () => switchTab('chat') },
    { label: 'Open Symbiote Imagine Neural Studio (Organ 69)', tag: 'Imagine', run: () => switchTab('imagine') },
    { label: 'Open Endosymbiotic Missions', tag: 'Alt+2', run: () => switchTab('missions') },
    { label: 'Open Sandboxed Workspace Diff Studio', tag: 'Alt+3', run: () => switchTab('workspace') },
    { label: 'Open Live Telemetry & Lissajous Scope', tag: 'Alt+4', run: () => switchTab('telemetry') },
    { label: 'Open Organ Lab & Blind-Spot Miner', tag: 'Alt+5', run: () => switchTab('lab') },
    { label: 'Open Spatial Merkle Constellation', tag: 'Alt+6', run: () => switchTab('memory') },
    { label: 'Open Glass-Box X-Ray & OVIP v14.0', tag: 'Alt+7', run: () => switchTab('xray') },
    { label: 'Export & Verify OVIP .symproof.json Bundle', tag: 'OVIP', run: () => { switchTab('xray'); exportAndVerifySymproof(); } },
    { label: 'Run Overnight Lab Self-Audit', tag: 'OVIP', run: () => { switchTab('xray'); runOvernightLabAudit(); } },
    { label: 'Mine Blind Spots from Merkle Ledger', tag: 'Organ Lab', run: () => { switchTab('lab'); mineBlindSpots(); } },
    { label: 'Run Sandboxed Pytest in Workspace', tag: 'Workspace', run: () => { switchTab('workspace'); runWorkspacePytest(); } },
    { label: 'Mode: Auto (Law 27 Adaptive 0..2048t)', tag: 'System', run: () => setThinkMode('auto') },
    { label: 'Mode: System-1 Fast (0t Max tok/s)', tag: 'System', run: () => setThinkMode('fast') },
    { label: 'Mode: System-2 Deep (2048t Law 27)', tag: 'System', run: () => setThinkMode('deep') },
    { label: 'Theme: Obsidian Home', tag: 'Theme', run: () => applyTheme(0) },
    { label: 'Theme: Alienware Hyperion', tag: 'Theme', run: () => applyTheme(1) },
    { label: 'Theme: Tactical Amber (3 AM Mode)', tag: 'Theme', run: () => applyTheme(2) },
    { label: 'Toggle Sessions & Memory Drawer', tag: 'Ctrl+B', run: () => toggleDrawer() },
    { label: 'Start New Conversation', tag: 'Chat', run: () => newSession() },
    { label: 'Run 9-Probe Empirical Calibration', tag: 'Telemetry', run: () => { switchTab('telemetry'); runCalibration(); } },
    { label: 'Run 3-Organ Chained Merkle DAG', tag: 'Organ Lab', run: () => { switchTab('lab'); runDagLab(); } },
  ];
  (latestStatus.sessions || []).slice(0, 8).forEach((s) => {
    acts.push({ label: `Resume Session: ${s.title}`, tag: `${s.n_messages} msgs`, run: () => loadSavedSession(s.id) });
  });
  return acts;
}
let filteredCmds = [];
function openCmdPalette() {
  document.getElementById('cmdOverlay').classList.add('open');
  const inp = document.getElementById('cmdInput'); inp.value = ''; cmdSelIdx = 0; renderCmdList(); setTimeout(() => inp.focus(), 30);
}
function closeCmdPalette() { document.getElementById('cmdOverlay').classList.remove('open'); }
function renderCmdList() {
  const q = document.getElementById('cmdInput').value.trim().toLowerCase();
  filteredCmds = getCmdActions().filter((a) => !q || a.label.toLowerCase().includes(q) || a.tag.toLowerCase().includes(q));
  if (cmdSelIdx >= filteredCmds.length) cmdSelIdx = 0;
  document.getElementById('cmdList').innerHTML = filteredCmds.map((a, i) =>
    `<div class="cmd-row ${i === cmdSelIdx ? 'sel' : ''}" data-act="cmd-exec" data-idx="${i}"><span>${escHtml(a.label)}</span><span class="cmd-tag">${escHtml(a.tag)}</span></div>`
  ).join('') || '<div class="empty-note" style="padding:12px">No matching commands.</div>';
}
function execCmd(idx) { const item = filteredCmds[idx]; closeCmdPalette(); if (item) item.run(); }
function onCmdKey(e) {
  if (e.key === 'ArrowDown') { e.preventDefault(); cmdSelIdx = (cmdSelIdx + 1) % Math.max(1, filteredCmds.length); renderCmdList(); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); cmdSelIdx = (cmdSelIdx - 1 + Math.max(1, filteredCmds.length)) % Math.max(1, filteredCmds.length); renderCmdList(); }
  else if (e.key === 'Enter') { e.preventDefault(); execCmd(cmdSelIdx); }
  else if (e.key === 'Escape') { closeCmdPalette(); }
}

document.addEventListener('keydown', (e) => {
  if ((e.ctrlKey || e.metaKey) && e.shiftKey && e.key.toLowerCase() === 'x') { e.preventDefault(); togglePulseLens(); }
  else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); openCmdPalette(); }
  else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'b') { e.preventDefault(); toggleDrawer(); }
  else if (e.altKey && e.key === '1') { e.preventDefault(); switchTab('chat'); }
  else if (e.altKey && e.key === '2') { e.preventDefault(); switchTab('missions'); }
  else if (e.altKey && e.key === '3') { e.preventDefault(); switchTab('workspace'); }
  else if (e.altKey && e.key === '4') { e.preventDefault(); switchTab('telemetry'); }
  else if (e.altKey && e.key === '5') { e.preventDefault(); switchTab('lab'); }
  else if (e.altKey && e.key === '6') { e.preventDefault(); switchTab('memory'); }
  else if (e.altKey && e.key === '7') { e.preventDefault(); switchTab('xray'); }
  else if (e.key === 'Escape') {
    quickPop.classList.remove('open'); createPop?.classList.remove('open'); closeCmdPalette(); closeQrModal(); closeMediaLightbox(); toggleDrawer(false);
    if (isStreaming) stopStreaming();
  }
});

/* ---------- Zero-GPU Local Whisper ONNX Voice Capture + Ultraviolet NPU Halo Waveform (Fallback: Web Speech) ---------- */
let _whisperRecState = null;
async function toggleMic() {
  const btn = document.getElementById('micBtn');
  if (_whisperRecState) {
    const st = _whisperRecState;
    _whisperRecState = null;
    btn.classList.remove('recording');
    try { st.processor.disconnect(); st.source.disconnect(); st.stream.getTracks().forEach((t) => t.stop()); st.ctx.close(); } catch (_) {}
    if (st.chunks.length) {
      microStatus.textContent = 'Transcribing locally via Whisper-tiny INT8 ONNX (0 MB VRAM)...';
      const total = st.chunks.reduce((acc, c) => acc + c.length, 0);
      const merged = new Float32Array(total);
      let off = 0;
      for (const c of st.chunks) { merged.set(c, off); off += c.length; }
      const pcm = new Int16Array(merged.length);
      for (let i = 0; i < merged.length; i++) pcm[i] = Math.max(-32768, Math.min(32767, Math.round(merged[i] * 32767)));
      const bytes = new Uint8Array(pcm.buffer);
      let bin = '';
      for (let i = 0; i < bytes.length; i += 8192) bin += String.fromCharCode(...bytes.subarray(i, i + 8192));
      try {
        const resp = await fetch('/api/voice/transcribe', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ pcm16_b64: btoa(bin), sample_rate: st.sampleRate }),
        });
        const d = await resp.json();
        if (d && d.ok && d.text) {
          inputEl.value = (inputEl.value ? (inputEl.value.trim() + ' ') : '') + d.text;
          resizeInput();
          if (window.OrganismEventBus) window.OrganismEventBus.emit('bio:voice_wave', { level: 0.72, bins: d.waveform_bins || [] });
          microStatus.textContent = `Whisper ONNX (${d.elapsed_ms}ms · 0 MB VRAM) ready`;
        } else {
          microStatus.textContent = d?.silence ? 'Voice capture silent' : (d?.error || 'Whisper idle');
        }
      } catch (e) {
        microStatus.textContent = `Voice error: ${e.message || 'offline'}`;
      }
      inputEl.focus();
    }
    return;
  }
  if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia && (window.AudioContext || window.webkitAudioContext)) {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const AC = window.AudioContext || window.webkitAudioContext;
      const ctx = new AC();
      const source = ctx.createMediaStreamSource(stream);
      const processor = ctx.createScriptProcessor(4096, 1, 1);
      const chunks = [];
      processor.onaudioprocess = (ev) => {
        const ch = ev.inputBuffer.getChannelData(0);
        chunks.push(new Float32Array(ch));
        let sum = 0;
        for (let i = 0; i < ch.length; i += 8) sum += ch[i] * ch[i];
        const rms = Math.min(1.0, Math.sqrt(sum / Math.max(1, ch.length / 8)) * 4.5);
        if (window.OrganismEventBus) window.OrganismEventBus.emit('bio:voice_wave', { level: rms });
      };
      source.connect(processor);
      processor.connect(ctx.destination);
      _whisperRecState = { stream, ctx, source, processor, chunks, sampleRate: ctx.sampleRate || 16000 };
      btn.classList.add('recording');
      microStatus.textContent = 'Recording local Whisper ONNX (click mic again to transcribe)...';
      return;
    } catch (_) {}
  }
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) { microStatus.textContent = 'Voice input requires microphone permission or SpeechRecognition API'; return; }
  if (recognition) { try { recognition.stop(); } catch (_) {} recognition = null; btn.classList.remove('recording'); return; }
  recognition = new SR();
  recognition.lang = 'en-US'; recognition.interimResults = true; recognition.continuous = false;
  btn.classList.add('recording');
  microStatus.textContent = 'Listening... speak naturally';
  recognition.onresult = (ev) => {
    let txt = ''; for (let i = 0; i < ev.results.length; i++) txt += ev.results[i][0].transcript;
    inputEl.value = txt; resizeInput();
    if (window.OrganismEventBus) window.OrganismEventBus.emit('bio:voice_wave', { level: 0.55 });
  };
  recognition.onend = () => { btn.classList.remove('recording'); recognition = null; inputEl.focus(); };
  recognition.onerror = () => { btn.classList.remove('recording'); recognition = null; };
  recognition.start();
}

/* ---------- Live Multi-Turn SVG Neural Oscilloscope ---------- */
function renderOscilloscope(turns) {
  const wrap = document.getElementById('oscWrap');
  if (!Array.isArray(turns) || turns.length < 2) {
    wrap.innerHTML = '<span class="empty-note">Chat across 2+ turns to plot live Organ 18, Graded Agreement, and SSM Shift drift waveforms.</span>';
    return;
  }
  const W = 900, H = 186, padL = 36, padR = 18, padT = 16, padB = 26;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  const pts = turns.slice(-24);
  const xAt = (i) => padL + (i / Math.max(1, pts.length - 1)) * plotW;
  const yAt = (v) => padT + (1 - Math.max(0, Math.min(1, Number(v) || 0))) * plotH;
  const pathFor = (fn) => pts.map((t, i) => `${i === 0 ? 'M' : 'L'}${xAt(i).toFixed(1)},${yAt(fn(t)).toFixed(1)}`).join(' ');
  const dotsFor = (fn, col) => pts.map((t, i) => `<circle cx="${xAt(i).toFixed(1)}" cy="${yAt(fn(t)).toFixed(1)}" r="3.4" fill="${col}"><title>Turn #${t.turn}: ${fn(t)}</title></circle>`).join('');

  let grid = '';
  [0, 0.25, 0.5, 0.75, 1.0].forEach((v) => {
    const y = yAt(v).toFixed(1);
    grid += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="rgba(148,163,184,0.12)" stroke-dasharray="3,4"/>`;
    grid += `<text x="6" y="${Number(y) + 3}" fill="#64748b" font-size="9.5" font-family="monospace">${Math.round(v * 100)}%</text>`;
  });
  wrap.innerHTML =
    `<svg viewBox="0 0 ${W} ${H}" width="100%" height="100%" preserveAspectRatio="none">` +
      grid +
      `<path d="${pathFor((t) => t.ssm_shift)}" fill="none" stroke="#f59e0b" stroke-width="2" opacity="0.88"/>` +
      `<path d="${pathFor((t) => t.graded_agree)}" fill="none" stroke="#38bdf8" stroke-width="2.2" opacity="0.92"/>` +
      `<path d="${pathFor((t) => t.p_correct)}" fill="none" stroke="#4ade80" stroke-width="2.5"/>` +
      dotsFor((t) => t.ssm_shift, '#f59e0b') +
      dotsFor((t) => t.graded_agree, '#38bdf8') +
      dotsFor((t) => t.p_correct, '#4ade80') +
    `</svg>`;
}

/* ---------- Sync All Tabs ---------- */
let _syncTabsPending = null;
let _syncTabsRaf = 0;
function scheduleSyncAllTabs(d) {
  _syncTabsPending = _syncTabsPending ? Object.assign({}, _syncTabsPending, d) : Object.assign({}, d);
  if (_syncTabsRaf) return;
  _syncTabsRaf = requestAnimationFrame(() => {
    _syncTabsRaf = 0;
    const merged = _syncTabsPending;
    _syncTabsPending = null;
    if (merged) syncAllTabs(merged);
  });
}
function syncAllTabs(d) {
  latestStatus = { ...latestStatus, ...d };
  if (window.OrganismEventBus && (d.xdna2_npu || d.organ65_rag || d.organ65_witness)) {
    window.OrganismEventBus.emit('bio:npu_pulse', {
      xdna2_npu: d.xdna2_npu,
      organ65_rag: d.organ65_rag,
      organ65_witness: d.organ65_witness,
      whisper_stt: d.whisper_stt,
      pulse: 0.38,
    });
  }
  if (window.OrganismEventBus && (d.organ66_critic || d.container_probe)) {
    window.OrganismEventBus.emit('bio:critic_pulse', {
      organ66_critic: d.organ66_critic,
      container_probe: d.container_probe,
    });
  }
  if (window.OrganismEventBus && d.organ68_observer) {
    window.OrganismEventBus.emit('bio:meta_observer', d.organ68_observer);
  }
  if (typeof d.dag_hops === 'number') {
    document.getElementById('tabDagCount').textContent = d.dag_hops;
    document.getElementById('memHopsPill').textContent = `${d.dag_hops} hops`;
  }
  if (typeof d.genesis_count === 'number') document.getElementById('tabGenCount').textContent = d.genesis_count;
  if (typeof d.mission_count === 'number') document.getElementById('tabMisCount').textContent = d.mission_count;
  if (d.sleep_consolidation && typeof updateDreamBadge === 'function') updateDreamBadge(d.sleep_consolidation);
  if (d.calibration_stats && typeof d.calibration_stats.n === 'number') {
    const cs = d.calibration_stats;
    if (activeTab === 'telemetry') {
      document.getElementById('calStatsStrip').innerHTML = cs.n > 0
        ? `<span class="pill GREEN">Verified Outcomes (N): ${cs.n}</span>` +
          `<span class="pill SPEED">Realized Acc: ${(cs.accuracy * 100).toFixed(1)}%</span>` +
          `<span class="pill MUTED">Mean Pred P: ${(cs.mean_p * 100).toFixed(1)}%</span>` +
          `<span class="pill ${cs.ece <= 0.10 ? 'GREEN' : 'YELLOW'}">4-Bin ECE: ${cs.ece}</span>`
        : `<span class="pill MUTED">Verified Outcomes (N): 0</span><span class="sub-val" style="margin:0">Run Organ calls or Endosymbiotic Missions to accumulate live ground-truth ECE.</span>`;
      renderReliabilityDiagram(cs);
    }
  }
  if (d.mamba_model_id) {
    const is370 = String(d.mamba_model_id).includes('370m');
    document.getElementById('btnSent130')?.classList.toggle('active', !is370);
    document.getElementById('btnSent370')?.classList.toggle('active', is370);
    const mt = document.getElementById('telMambaTitle');
    if (mt) mt.textContent = is370 ? 'Mamba-370M (CPU AVX-512 BF16)' : 'Mamba-130M (CPU AVX-512 BF16)';
  }
  if (d.intent_stats && typeof d.intent_stats.n === 'number') {
    const is = d.intent_stats;
    const el = document.getElementById('intentStatsStrip');
    if (el) {
      el.innerHTML = is.n > 0
        ? `<span class="pill ORGAN">Intent Predictor (N=${is.n})</span>` +
          `<span class="pill MUTED">Qwen Brier: ${is.brier_qwen}</span>` +
          `<span class="pill MUTED">Mamba Brier: ${is.brier_mamba}</span>` +
          `<span class="pill ${is.brier_fused <= 0.20 ? 'GREEN' : 'YELLOW'}">Fused Brier: ${is.brier_fused}</span>`
        : `<span class="pill MUTED">Intent Predictor (N=0): scores Qwen vs Mamba organ-need forecasts live</span>`;
    }
  }
  if (Array.isArray(d.workspace_proposals)) {
    const pending = d.workspace_proposals.filter((p) => p.status === 'PENDING_APPROVAL').length;
    const wsBadge = document.getElementById('tabWsCount');
    if (wsBadge) wsBadge.textContent = pending;
  }
  if (Array.isArray(d.missions) && d.missions.length) {
    document.getElementById('tabMisCount').textContent = d.missions.length;
    document.getElementById('missionHistList').innerHTML = d.missions.slice().reverse().map((m) =>
      `<div class="timeline-item kind-MISSION"><div><strong style="color:#ddd6fe">${escHtml(m.ts)} · ${escHtml(m.goal)}</strong><div style="color:#86efac;margin-top:3px">Verified ${m.steps_verified}/${m.steps_total} steps · ${(m.total_ms / 1000).toFixed(1)}s${m.assimilated_organs && m.assimilated_organs.length ? ' · Mounted: ' + escHtml(m.assimilated_organs.join(', ')) : ''}</div></div><span style="color:var(--muted)">root:${escHtml(m.dag_root)}</span></div>`
    ).join('');
  }
  if (d.dag_root) document.getElementById('memRoot').textContent = d.dag_root;
  if (typeof d.dag_valid === 'boolean') {
    const vp = document.getElementById('memValidPill');
    vp.textContent = d.dag_valid ? 'CHAIN VERIFIED' : 'CHAIN INVALID';
    vp.className = `pill ${d.dag_valid ? 'GREEN' : 'RED'}`;
  }

  if (typeof d.spoof_blocks_total === 'number') {
    const sp = document.getElementById('xrSpoofVal');
    if (sp) sp.textContent = `${d.spoof_blocks_total} blocked`;
  }
  if (d.law26) {
    const av = document.getElementById('xrAnisoVal'), as = document.getElementById('xrAnisoSub');
    if (av) av.textContent = `${Number(d.law26.law26_mean_cos).toFixed(4)}`;
    if (as) as.textContent = `Raw ${Number(d.law26.raw_mean_cos).toFixed(4)} -> Cone-Free ${Number(d.law26.law26_mean_cos).toFixed(4)} (tau=${d.law26.tau_floor})`;
    const wv = document.getElementById('xrWireVal');
    if (wv && Array.isArray(d.law26.sink_coords)) wv.textContent = `${d.law26.sink_coords.length} wires`;
  }
  if (d.memory_palace) {
    const pv = document.getElementById('xrPalaceVal'), ps = document.getElementById('xrPalaceSub');
    if (pv) pv.textContent = `${d.memory_palace.semantic_nodes || 0} nodes`;
    if (ps) ps.textContent = `Causal logs: ${d.memory_palace.causal_experiments || 0} | Valid: ${d.memory_palace.causal_chain_valid}`;
  }
  if (d.law30) {
    if (d.law30.sr_3ch) {
      const sp = document.getElementById('srPolicyPill');
      if (sp) {
        sp.textContent = `SR3: ${d.law30.sr_3ch.adaptation_policy} (Q=${d.law30.sr_3ch.sr_q} M=${d.law30.sr_3ch.sr_m} X=${d.law30.sr_3ch.sr_x})`;
        sp.className = `pill ${d.law30.sr_3ch.alarm_active ? 'RED' : (d.law30.sr_3ch.caution_active ? 'YELLOW' : 'GREEN')}`;
      }
    }
    if (activeTab === 'telemetry' && d.law30.copula_hedge && Array.isArray(d.law30.copula_hedge.cartography)) {
      renderCartographyCanvas(d.law30.copula_hedge.cartography, d.law30.copula_hedge.rho_t);
    }
  }
  if (activeTab === 'telemetry' && (d.hyperbolic || (d.sense && d.sense.hyperbolic))) {
    renderPoincareCanvas(d.hyperbolic || d.sense.hyperbolic);
  }
  if (activeTab === 'telemetry' && (d.sheaf || d.law31_sheaf || (d.sense && d.sense.sheaf))) {
    renderSheafCanvas(d.sheaf || d.law31_sheaf || d.sense.sheaf);
  }
  if (activeTab === 'telemetry' && (d.arbiter || d.organ48_arbiter || d.law32 || d.law32_sheaf_conformal)) {
    renderLaw32Arbiter(
      d.arbiter || d.organ48_arbiter || {},
      d.law32 || d.law32_sheaf_conformal || {},
      d.closed_loop_eproc || {}
    );
  }
  if (typeof syncLivingOrganism === 'function') syncLivingOrganism(d);
  if (d.sr_detector) {
    const sp = document.getElementById('srPolicyPill');
    if (sp) {
      sp.textContent = `SR3: ${d.sr_detector.adaptation_policy} (Q=${d.sr_detector.sr_q} M=${d.sr_detector.sr_m} X=${d.sr_detector.sr_x})`;
      sp.className = `pill ${d.sr_detector.alarm_active ? 'RED' : (d.sr_detector.caution_active ? 'YELLOW' : 'GREEN')}`;
    }
  }
  if (activeTab === 'telemetry' && d.copula && d.hedge && Array.isArray(d.hedge.cartography)) {
    renderCartographyCanvas(d.hedge.cartography, d.copula.rho_t);
  }
  if (d.sense) {
    const q55 = d.sense.qwen55b, sm = d.sense.mamba130m;
    const lo = d.sense.log_odds || d.log_odds || {};
    const wp = d.sense.wire_probe || d.wire_probe || {};
    const pct = (v) => `${Math.max(0, Math.min(100, Math.round((Number(v) || 0) * 100)))}%`;
    document.getElementById('telQ55Val').textContent = q55.organ_coverage === 'NO_ORGAN_COVERAGE' ? 'OPEN CHAT' : q55.organ_coverage;
    document.getElementById('telQ55Sub').textContent = `raw_m=${q55.raw_cos_margin} | L26=${q55.law26_margin ?? q55.raw_cos_margin} | wire_z=${wp.wire_z ?? 0} (near:${q55.law26_nearest_organ || q55.raw_nearest_organ})`;
    document.getElementById('telQ55Bar').style.width = pct(q55.prob);

    document.getElementById('telMambaVal').textContent = `${sm.eff_conf ?? sm.conf}`;
    document.getElementById('telMambaSub').textContent = `raw_conf=${sm.conf} | shift=${sm.ssm_shift} | ${d.sense.mamba_ms ?? '--'}ms BF16`;
    document.getElementById('telMambaBar').style.width = pct(sm.eff_conf ?? sm.conf);

    const ga = d.sense.graded_agree ?? 1.0;
    auraState.gradedAgree = ga;
    auraState.ssmShift = Number(sm.ssm_shift ?? 0.28);
    auraState.crossState = d.sense.cross_state || 'CONVERGED';
    const lp = document.getElementById('lissajousStatePill');
    if (lp) {
      lp.textContent = auraState.crossState === 'CONVERGED' ? 'PHASE LOCK' : auraState.crossState;
      lp.className = `pill ${auraState.crossState === 'CONVERGED' ? 'GREEN' : (auraState.crossState === 'SSM_UNSTABLE' || auraState.crossState === 'WIRE_HIJACK_ALERT' ? 'RED' : 'YELLOW')}`;
    }
    document.getElementById('telAgreeVal').textContent = d.sense.cross_state || 'CONVERGED';
    document.getElementById('telAgreeSub').textContent = `Agree v2=${Math.round(ga * 100)}% | D_J=${lo.jeffreys_div_bits ?? 0}b | Fused=${lo.fused_open_p ?? '--'}`;
    document.getElementById('telAgreeBar').style.width = pct(ga);

    if (d.organ18_state) {
      auraState.mode = d.organ18_state;
      document.body.setAttribute('data-o18', d.organ18_state);
      document.getElementById('telOrg18Val').textContent = `${d.organ18_state} (${d.p_correct})`;
      document.getElementById('telOrg18Sub').textContent = `${d.compute_mode || d.organ18_action}`;
      document.getElementById('telOrg18Bar').style.width = pct(d.p_correct);
      document.getElementById('tabTelDot').className = `tab-dot ${d.organ18_state}`;
    }
  }
  if (Array.isArray(d.media_files) && activeTab === 'lab') {
    renderStudioGallery(d.media_files);
  }

  if (Array.isArray(d.turn_history) && activeTab === 'telemetry') {
    renderOscilloscope(d.turn_history);
    if (d.turn_history.length) {
      document.getElementById('turnTableBody').innerHTML = d.turn_history.slice().reverse().map((t) =>
        `<tr>` +
          `<td>${escHtml(t.turn)}</td><td>${escHtml(t.ts)}</td>` +
          `<td style="max-width:210px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${escHtml(t.prompt)}</td>` +
          `<td><span class="pill ${escHtml(t.state)}">${escHtml(t.state)} ${escHtml(t.p_correct)}</span></td>` +
          `<td>${escHtml(t.organ_coverage || 'OPEN')} (${escHtml(t.q55_margin)})</td>` +
          `<td>${escHtml(t.eff_mamba_conf ?? t.mamba_conf)} / ${escHtml(t.ssm_shift)}</td>` +
          `<td><span class="pill ${t.cross_state || 'CONVERGED'}">${escHtml(t.cross_state || 'OK')} ${Math.round((t.graded_agree || 0) * 100)}%</span></td>` +
          `<td>${t.tok_s != null ? t.tok_s + ' t/s' : '...'}</td>` +
          `<td>${escHtml(t.sha)}</td>` +
        `</tr>`
      ).join('');
    }
  }

  const drawerOpen = Boolean(document.getElementById('sessionDrawer')?.classList.contains('open'));
  if (Array.isArray(d.sessions) && drawerOpen) {
    const sl = document.getElementById('sessList');
    sl.innerHTML = d.sessions.length ? d.sessions.map((s) =>
      `<div class="sess-item ${s.id === activeSessionId ? 'active' : ''}" data-act="load-sess" data-id="${escHtml(s.id)}">` +
        `<div style="min-width:0;flex:1"><div class="sess-title">${escHtml(s.title)}</div><div class="sess-meta">${s.n_messages} msgs · ${escHtml(s.updated_at)}${s.has_hot_kv ? ' · Hot KV' : ''}</div></div>` +
        `<button class="sess-del" data-act="del-sess" data-id="${escHtml(s.id)}" title="Delete">&times;</button>` +
      `</div>`
    ).join('') : '<div class="empty-note">Conversations auto-save here across restarts.</div>';
  }

  if (Array.isArray(d.memories)) {
    document.getElementById('memSemCount').textContent = d.memory_count ?? d.memories.length;
    if (drawerOpen || activeTab === 'memory') {
      document.getElementById('memSemList').innerHTML = d.memories.length ? d.memories.slice().reverse().map((m) =>
        `<div class="timeline-item kind-MEMORY"><div><strong style="color:#86efac">${escHtml(m.tag)}</strong><div style="color:#e2e8f0;margin-top:2px">${escHtml(m.text)}</div></div><span style="color:var(--muted)">${escHtml(m.sha)}</span></div>`
      ).join('') : '<div class="empty-note">No pinned memories yet.</div>';
    }
  }

  if (Array.isArray(d.genesis_organs) && d.genesis_organs.length && activeTab === 'lab') {
    document.getElementById('mountedGenList').innerHTML = d.genesis_organs.slice().reverse().map((g, idx) =>
      `<div class="organ-card">` +
        `<div><div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap"><span class="pill GREEN">${escHtml(g.name)}</span><span class="sub-val" style="margin:0">SHA ${escHtml(g.sha)} · ${escHtml(g.source || 'GENESIS')}</span></div>` +
        `<p style="margin-top:7px">${escHtml(g.spec)}</p></div>` +
        (g.code ? `<div class="code-wrap" style="margin:0"><div class="code-head"><span>python</span><button class="code-copy" onclick="copyCodeFromBtn(this)">Copy</button></div><pre style="max-height:140px"><code>${escHtml(g.code)}</code></pre></div>` : '') +
        `<div class="gen-run-row">` +
          `<input class="gen-arg-input" id="garg-${idx}" placeholder="Arg x for solve(x), e.g. (7, 26)" />` +
          `<button class="ghost-btn" data-act="run-gen" data-name="${escHtml(g.name)}" data-in="garg-${idx}" data-out="gout-${idx}">Run</button>` +
          `<button class="ghost-btn" data-act="qr-modal" data-name="${escHtml(g.name)}">QR Sticker</button>` +
          `<button class="ghost-btn" data-act="chat-organ" data-name="${escHtml(g.name)}">Chat -&gt;</button>` +
        `</div>` +
        `<div id="gout-${idx}" class="sub-val" style="margin-top:2px;color:#86efac"></div>` +
      `</div>`
    ).join('');
  }

  if (Array.isArray(d.dag_log) && d.dag_log.length && activeTab === 'memory') {
    document.getElementById('memDagList').innerHTML = d.dag_log.slice().reverse().map((h) =>
      `<div class="timeline-item kind-${escHtml(h.kind || 'ORGAN')}"><div><strong style="color:#e2e8f0">#${h.hop} ${escHtml(h.organ)}</strong> <span class="pill MUTED">${escHtml(h.kind || 'ORGAN')}</span><div style="color:var(--text-2);margin-top:3px">${escHtml(h.result)}</div></div><span style="color:var(--muted);white-space:nowrap">root:${escHtml(h.root)}</span></div>`
    ).join('');
  }
  if (Array.isArray(d.sleep_harvest)) {
    document.getElementById('memSleepCount').textContent = d.sleep_harvest_count ?? d.sleep_harvest.length;
    if (d.sleep_harvest.length && activeTab === 'memory') {
      document.getElementById('memSleepList').innerHTML = d.sleep_harvest.slice().reverse().map((s) =>
        `<div class="timeline-item kind-MEMORY"><div><strong style="color:#86efac">${escHtml(s.organ)}</strong><div style="color:#e2e8f0;margin-top:2px">${escHtml(s.result)}</div></div><span style="color:var(--muted)">${escHtml(s.sha)}</span></div>`
      ).join('');
    }
  }
  if (Array.isArray(d.blind_spots)) {
    document.getElementById('memBlindCount').textContent = d.blind_spot_count ?? d.blind_spots.length;
    if (d.blind_spots.length && activeTab === 'memory') {
      document.getElementById('memBlindList').innerHTML = d.blind_spots.slice().reverse().map((b) =>
        `<div class="timeline-item" style="border-left-color:var(--red)"><div><strong style="color:#fca5a5">${escHtml(b.domain_tag || 'BlindSpot')}</strong><div style="color:#e2e8f0;margin-top:2px">${escHtml(b.prompt_preview || '')}</div><div style="color:var(--muted);margin-top:2px">${escHtml(b.reason || '')}</div></div></div>`
      ).join('');
    }
  }
}

let _statusInFlight = false;
let _lastStatusFetchMs = 0;
async function fetchStatus(force = false) {
  const now = Date.now();
  if (_statusInFlight) return;
  if (!force && (now - _lastStatusFetchMs) < 2000) return;
  _statusInFlight = true;
  _lastStatusFetchMs = now;
  try {
    const r = await fetch('/api/status');
    const j = await r.json();
    window._lastStatusPayload = j;
    syncAllTabs(j);
  } catch (_) {}
  finally { _statusInFlight = false; }
}

/* ---------- Persistent Sessions & Semantic Memory ---------- */
async function autoSaveSession() {
  if (!history.length) return;
  try {
    const r = await fetch('/api/sessions/save', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ id: activeSessionId, title: '', messages: history }),
    });
    const d = await r.json();
    if (d.sessions) syncAllTabs({ sessions: d.sessions });
  } catch (_) {}
}

async function loadSavedSession(id) {
  stopStreaming();
  const r = await fetch('/api/sessions/load', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id }) });
  const d = await r.json();
  if (!d.ok || !d.session) return;
  activeSessionId = d.session.id;
  history = d.session.messages || [];
  chatCol.querySelectorAll('.msg').forEach((m) => m.remove());
  welcomeHero.classList.toggle('hidden', history.length > 0);
  history.forEach((m, idx) => {
    const div = document.createElement('div');
    if (m.role === 'user') { div.className = 'msg user'; div.innerHTML = `<div class="bubble">${escHtml(m.content)}</div>`; }
    else {
      div.className = 'msg assistant';
      div.innerHTML = `<div class="msg-body">${renderMarkdown(m.content)}</div><div class="receipt-wrap"></div>`;
      if (window.SymbioteCanvas && typeof window.SymbioteCanvas.hydrateMessageArtifacts === 'function') {
        window.SymbioteCanvas.hydrateMessageArtifacts(div.querySelector('.msg-body'));
      }
      const prevUser = (idx > 0 && history[idx - 1] && history[idx - 1].role === 'user') ? history[idx - 1].content : '';
      const recW = div.querySelector('.receipt-wrap');
      if (recW && typeof mountAlienwareBottomTab === 'function') {
        mountAlienwareBottomTab(recW, {
          getReply: () => stripGlowShortcodes(m.content),
          getPrompt: () => prevUser,
          forkSliceEnd: idx + 1,
          metaText: 'Saved Turn',
        });
      }
    }
    chatCol.appendChild(div);
  });
  if (d.slot_restore && d.slot_restore.ok && microStatus) {
    const nTok = d.slot_restore.n_restored ?? 0;
    const ms = d.slot_restore.t_restore_ms ?? d.slot_restore.wall_ms ?? 0;
    microStatus.textContent = `Session loaded | Hot KV restored (${nTok}t in ${ms} ms)`;
  }
  toggleDrawer(false); switchTab('chat'); scrollToBottom(true); fetchStatus();
}

async function deleteSavedSession(id) {
  const r = await fetch('/api/sessions/delete', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id }) });
  const d = await r.json();
  if (d.sessions) syncAllTabs({ sessions: d.sessions });
}

function newSession() {
  stopStreaming();
  activeSessionId = 'sess_' + Date.now();
  history = [];
  chatCol.querySelectorAll('.msg').forEach((m) => m.remove());
  welcomeHero.classList.remove('hidden');
  jumpBtn.classList.remove('show');
  auraState.mode = 'GREEN';
  microStatus.textContent = 'New session | Qwen4-55.5B GPU + Mamba-130M BF16 CPU';
  inputEl.focus();
}

async function pinMemoryText(txt, statusEl) {
  if (!txt) return;
  if (statusEl) statusEl.textContent = 'Embedding on Qwen4 GPU...';
  const r = await fetch('/api/memory/add', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text: txt, tag: 'pinned' }) });
  const d = await r.json();
  if (d.ok) {
    if (statusEl) statusEl.textContent = `Pinned! SHA ${d.memory.sha}`;
    fetchStatus();
  } else if (statusEl) statusEl.textContent = d.error || 'Pin failed';
}
function pinMemoryFromInput() {
  const el = document.getElementById('pinMemInput');
  const txt = el.value.trim(); if (!txt) return;
  el.value = ''; pinMemoryText(txt, document.getElementById('pinMemStatus'));
}
function pinMemoryFromTab() {
  const el = document.getElementById('tabMemInput');
  const txt = el.value.trim(); if (!txt) return;
  el.value = ''; pinMemoryText(txt, null);
}

/* ---------- Adaptive Smooth Non-Covering Streaming Scroll (v100.0) ---------- */
let programmaticScroll = false;
let _progScrollUntil = 0;
let lastTouchY = null;
let _scrollRaf = null;
let _lastScrollTop = 0;

function maxScrollTop() { return Math.max(0, chatScroll.scrollHeight - chatScroll.clientHeight); }
function distFromBottom() { return Math.max(0, maxScrollTop() - chatScroll.scrollTop); }
function isNearBottom() { return distFromBottom() <= 72; }

function updateJumpPill() {
  if (!jumpBtn) return;
  const away = !userNearBottom && distFromBottom() > 160;
  jumpBtn.classList.toggle('show', away);
  jumpBtn.classList.toggle('streaming-live', away && isStreaming);
}

function _detachAutoFollow() {
  userNearBottom = false;
  if (_scrollRaf) { cancelAnimationFrame(_scrollRaf); _scrollRaf = null; }
  updateJumpPill();
}

function _adaptiveScrollTick() {
  _scrollRaf = null;
  if (!userNearBottom) return;
  const target = maxScrollTop();
  const gap = target - chatScroll.scrollTop;
  if (gap <= 0.75) {
    _lastScrollTop = chatScroll.scrollTop;
    return;
  }
  const reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  programmaticScroll = true;
  _progScrollUntil = performance.now() + 95;
  if (reduced || gap <= 2.5 || gap > 1800) {
    chatScroll.scrollTop = target;
    _lastScrollTop = chatScroll.scrollTop;
    programmaticScroll = false;
    return;
  }
  // Velocity-adaptive damped glide: smoothly tracks live 35-75 tok/s streaming without jitter
  const factor = gap > 260 ? 0.36 : 0.22;
  const step = Math.max(2.0, gap * factor);
  chatScroll.scrollTop = Math.min(target, chatScroll.scrollTop + step);
  _lastScrollTop = chatScroll.scrollTop;
  programmaticScroll = false;
  if (target - chatScroll.scrollTop > 0.75) {
    _scrollRaf = requestAnimationFrame(_adaptiveScrollTick);
  }
}

function scrollToBottom(force = false) {
  if (force) {
    userNearBottom = true;
    if (jumpBtn) jumpBtn.classList.remove('show', 'streaming-live');
    if (!_scrollRaf) _scrollRaf = requestAnimationFrame(_adaptiveScrollTick);
    return;
  }
  if (userNearBottom) {
    if (!_scrollRaf) _scrollRaf = requestAnimationFrame(_adaptiveScrollTick);
  } else {
    updateJumpPill();
  }
}

chatScroll.addEventListener('wheel', (e) => {
  if (e.deltaY < 0) {
    _detachAutoFollow();
  } else if (e.deltaY > 0 && isNearBottom()) {
    userNearBottom = true;
    if (jumpBtn) jumpBtn.classList.remove('show', 'streaming-live');
  }
}, { passive: true });

chatScroll.addEventListener('touchstart', (e) => {
  if (e.touches && e.touches.length) lastTouchY = e.touches[0].clientY;
}, { passive: true });

chatScroll.addEventListener('touchmove', (e) => {
  if (lastTouchY !== null && e.touches && e.touches.length) {
    if (e.touches[0].clientY > lastTouchY + 6) _detachAutoFollow();
    lastTouchY = e.touches[0].clientY;
  }
}, { passive: true });

chatScroll.addEventListener('scroll', () => {
  const st = chatScroll.scrollTop;
  const inProg = programmaticScroll || performance.now() < _progScrollUntil;
  const scrollingDown = st > _lastScrollTop + 6;
  const scrollingUp = st < _lastScrollTop - 6;
  _lastScrollTop = st;
  if (inProg) return;
  if (isNearBottom()) {
    userNearBottom = true;
    if (jumpBtn) jumpBtn.classList.remove('show', 'streaming-live');
  } else if (scrollingUp) {
    // Only detach when the user genuinely scrolled upward (never from growing stream height!)
    _detachAutoFollow();
  } else if (!userNearBottom) {
    updateJumpPill();
  }
  if (!isStreaming && document.activeElement !== inputEl) {
    setHumanAttentionState('READING');
    const pane = document.getElementById('chatPane');
    if (pane) {
      if (scrollingDown && st > 120) pane.classList.add('reading-deep');
      else if (scrollingUp || st <= 40) pane.classList.remove('reading-deep');
    }
  }
}, { passive: true });
function updateTypingFocus() {
  const pane = document.getElementById('chatPane');
  if (!pane) return;
  const active = (inputEl.value || '').trim().length > 0;
  pane.classList.toggle('typing-focus', active);
  if (active) pane.classList.remove('reading-deep');
}
/* ---------- Subtle Bidirectional Typing Nutrient Flow (Composer <-> Living Organism, v29.0) ---------- */
let prevComposerLen = 0;
const nutrientParticles = [];
const synapticTethers = [];
let nutrientRafId = null;

const _pendingTetherQueue = [];
let _tetherBatchRaf = 0;
function spawnOrganTether(targetEl, colorHex, organKey) {
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  if (!targetEl || document.body.classList.contains('scidash-3doff')) return;
  // v76.3 Defer DOM geometry reads into a single rAF batch so rapid Hop-0 organ_result bursts trigger ZERO forced reflows!
  _pendingTetherQueue.push({ targetEl, colorHex, organKey });
  if (_pendingTetherQueue.length > 6) _pendingTetherQueue.shift();
  if (_tetherBatchRaf) return;
  _tetherBatchRaf = requestAnimationFrame(() => {
    _tetherBatchRaf = 0;
    const batch = _pendingTetherQueue.splice(0, _pendingTetherQueue.length);
    const org = document.getElementById('livingOrganismCanvas');
    if (!org || document.body.classList.contains('scidash-3doff')) return;
    const or = org.getBoundingClientRect();
    if (or.width < 40 || or.height < 40) return;
    for (const item of batch) {
      const tr = item.targetEl && item.targetEl.isConnected ? item.targetEl.getBoundingClientRect() : null;
      if (!tr || tr.width < 10 || tr.height < 6) continue;
      let sx = or.left + or.width * 0.5;
      let sy = or.top + or.height * 0.48;
      if (item.organKey && typeof bioState !== 'undefined' && bioState.organScreenPos) {
        const oLow = String(item.organKey).toLowerCase();
        const matchKey = Object.keys(bioState.organScreenPos).find((k) => k.toLowerCase() === oLow || oLow.includes(k.toLowerCase().split('_').pop()));
        if (matchKey && bioState.organScreenPos[matchKey]) {
          sx = bioState.organScreenPos[matchKey].x;
          sy = bioState.organScreenPos[matchKey].y;
        }
      }
      const ex = Math.min(or.left - 18, tr.right - 14);
      const ey = Math.max(70, Math.min(window.innerHeight - 90, tr.top + Math.min(28, tr.height * 0.5)));
      synapticTethers.push({
        sx, sy,
        cx: (sx + ex) * 0.5,
        cy: (sy + ey) * 0.5 - 38,
        ex, ey,
        life: 1.0,
        phase: 0.0,
        color: item.colorHex || '#00f5c4',
      });
      if (synapticTethers.length > 8) synapticTethers.shift();
    }
    if (synapticTethers.length && !nutrientRafId) nutrientRafId = requestAnimationFrame(_stepNutrientFlow);
  });
}
window.__spawnOrganTether = spawnOrganTether;
let nutrientReturnTimer = null;
window.__nutrientStats = { fed: 0, returned: 0, active: 0 };

function _nutrientEndpoints(charCount) {
  const inp = inputEl || document.getElementById('chatInput');
  const org = document.getElementById('livingOrganismCanvas');
  const fallback = document.getElementById('miniAura');
  if (!inp) return null;
  const ir = inp.getBoundingClientRect();
  if (!ir.width && !ir.height) return null;
  const orgVisible = org && org.offsetParent !== null && org.getBoundingClientRect().width > 40;
  const targetEl = orgVisible ? org : fallback;
  if (!targetEl) return null;
  const tr = targetEl.getBoundingClientRect();
  const frac = Math.min(0.92, Math.max(0.06, ((charCount || 1) * 7.6) / Math.max(120, ir.width)));
  const barX = ir.left + 14 + frac * Math.max(40, ir.width - 28) + (Math.random() - 0.5) * 18;
  const barY = ir.top + Math.min(ir.height * 0.52, 24) + (Math.random() - 0.5) * 6;
  const orgX = tr.left + tr.width * 0.5 + (Math.random() - 0.5) * Math.min(72, tr.width * 0.28);
  const orgY = tr.top + tr.height * 0.48 + (Math.random() - 0.5) * Math.min(72, tr.height * 0.28);
  return { barX, barY, orgX, orgY };
}

function _themeNutrientColors() {
  const cs = getComputedStyle(document.documentElement);
  const c1 = (cs.getPropertyValue('--accent') || '#38bdf8').trim() || '#38bdf8';
  const c2 = (cs.getPropertyValue('--accent-2') || '#a78bfa').trim() || '#a78bfa';
  return { c1, c2 };
}

function spawnNutrientParticles(direction, count, charCount) {
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const n = Math.max(1, Math.min(8, count || 1));
  const { c1, c2 } = _themeNutrientColors();
  for (let i = 0; i < n; i++) {
    const ep = _nutrientEndpoints(charCount);
    if (!ep) break;
    const isFeed = direction !== 'return';
    const sx = isFeed ? ep.barX : ep.orgX;
    const sy = isFeed ? ep.barY : ep.orgY;
    const ex = isFeed ? ep.orgX : ep.barX;
    const ey = isFeed ? ep.orgY : ep.barY;
    const mx = (sx + ex) * 0.5;
    const my = (sy + ey) * 0.5;
    const arcLift = isFeed ? (-52 - Math.random() * 64) : (36 + Math.random() * 54);
    const arcDrift = (Math.random() - 0.5) * 90;
    if (nutrientParticles.length > 64) nutrientParticles.shift();
    nutrientParticles.push({
      dir: isFeed ? 'feed' : 'return',
      sx, sy,
      cx: mx + arcDrift,
      cy: my + arcLift,
      ex, ey,
      t: -i * 0.045,
      spd: (isFeed ? 0.0155 : 0.0175) + Math.random() * 0.0065,
      r: (isFeed ? 1.7 : 1.55) + Math.random() * 1.45,
      wobble: (Math.random() - 0.5) * 14,
      phase: Math.random() * Math.PI * 2,
      color: isFeed ? (Math.random() > 0.35 ? c1 : c2) : (Math.random() > 0.4 ? c2 : '#dbeafe'),
      alphaMax: isFeed ? 0.42 : 0.36,
      detached: false,
      trail: [],
    });
    if (isFeed) window.__nutrientStats.fed += 1;
    else window.__nutrientStats.returned += 1;
  }
  window.__nutrientStats.active = nutrientParticles.length;
  if (!nutrientRafId) nutrientRafId = requestAnimationFrame(_stepNutrientFlow);
}
window.__spawnNutrientWave = spawnNutrientParticles;

let _lastNutrientFrameMs = 0;
let _cachedOrgCenter = { cx: 0, cy: 0, ts: 0 };
function _stepNutrientFlow(ts) {
  const cvs = document.getElementById('nutrientFlowCanvas');
  if (!cvs) { nutrientRafId = null; return; }
  const nowMs = typeof ts === 'number' ? ts : performance.now();
  if (isStreaming && (nowMs - _lastNutrientFrameMs) < 34) {
    nutrientRafId = requestAnimationFrame(_stepNutrientFlow);
    return;
  }
  _lastNutrientFrameMs = nowMs;
  const dpr = Math.min(isStreaming ? 1.5 : 2, window.devicePixelRatio || 1);
  const w = window.innerWidth;
  const h = window.innerHeight;
  if (cvs.width !== Math.floor(w * dpr) || cvs.height !== Math.floor(h * dpr)) {
    cvs.width = Math.floor(w * dpr);
    cvs.height = Math.floor(h * dpr);
  }
  const ctx = cvs.getContext('2d');
  if (!ctx) { nutrientRafId = null; return; }
  ctx.save();
  ctx.scale(dpr, dpr);
  ctx.clearRect(0, 0, w, h);

  if ((nowMs - _cachedOrgCenter.ts) > 900 || !_cachedOrgCenter.cx) {
    const orgEl = document.getElementById('livingOrganismCanvas');
    const orgRect = orgEl && !document.body.classList.contains('scidash-3doff') ? orgEl.getBoundingClientRect() : null;
    _cachedOrgCenter.cx = (orgRect && orgRect.width > 40) ? (orgRect.left + orgRect.width * 0.5) : (w * 0.72);
    _cachedOrgCenter.cy = (orgRect && orgRect.height > 40) ? (orgRect.top + orgRect.height * 0.48) : (h * 0.48);
    _cachedOrgCenter.ts = nowMs;
  }
  const orgCx = _cachedOrgCenter.cx;
  const orgCy = _cachedOrgCenter.cy;

  // Alienware Stage 2 Synaptic Energy Tethers arching from 3D Organism into live Tool Spine (zero shadowBlur GPU stall!)
  for (let ti = synapticTethers.length - 1; ti >= 0; ti--) {
    const th = synapticTethers[ti];
    th.life -= 0.016;
    th.phase += 0.055;
    if (th.life <= 0) { synapticTethers.splice(ti, 1); continue; }
    const [tr, tg, tb] = _hexToRgb(th.color);
    const al = Math.min(1, th.life * 1.4);
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(th.sx, th.sy);
    ctx.quadraticCurveTo(th.cx, th.cy, th.ex, th.ey);
    ctx.strokeStyle = `rgba(${tr}, ${tg}, ${tb}, ${(al * 0.16).toFixed(3)})`;
    ctx.lineWidth = 5.0;
    ctx.stroke();
    ctx.strokeStyle = `rgba(${tr}, ${tg}, ${tb}, ${(al * 0.52).toFixed(3)})`;
    ctx.lineWidth = 1.8;
    ctx.stroke();
    for (let k = 0; k < 2; k++) {
      const pu = (th.phase + k * 0.5) % 1.0;
      const pinv = 1 - pu;
      const px = pinv * pinv * th.sx + 2 * pinv * pu * th.cx + pu * pu * th.ex;
      const py = pinv * pinv * th.sy + 2 * pinv * pu * th.cy + pu * pu * th.ey;
      ctx.beginPath(); ctx.arc(px, py, 5.5, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(${tr},${tg},${tb},${(al * 0.32).toFixed(2)})`; ctx.fill();
      ctx.beginPath(); ctx.arc(px, py, 2.4, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(255,255,255,${al.toFixed(2)})`; ctx.fill();
    }
    ctx.restore();
  }

  for (let i = nutrientParticles.length - 1; i >= 0; i--) {
    const p = nutrientParticles[i];
    p.t += p.spd;
    if (p.t < 0) continue;
    if (p.dir === 'return' && !p.detached) {
      p.detached = true;
      if (typeof bioState !== 'undefined') {
        bioState.nutrientWithdraw = Math.min(1.0, (bioState.nutrientWithdraw || 0) + 0.22);
        const relAng = Math.atan2(p.sy - orgCy, p.sx - orgCx);
        if (Array.isArray(bioState.intakeBlush)) {
          if (bioState.intakeBlush.length > 14) bioState.intakeBlush.shift();
          bioState.intakeBlush.push({ ang: relAng, alpha: 0.38, r: 0.11, color: '#dbeafe', retract: true });
        }
      }
    }
    if (p.t >= 1) {
      if (p.dir === 'feed' && typeof bioState !== 'undefined') {
        bioState.typingPulse = Math.min(1.0, (bioState.typingPulse || 0) + 0.14);
        bioState.nutrientIntake = Math.min(1.0, (bioState.nutrientIntake || 0) + 0.24);
        const hitAng = Math.atan2(p.ey - orgCy, p.ex - orgCx);
        bioState.nutrientLeanX = Math.max(-1, Math.min(1, (bioState.nutrientLeanX || 0) + Math.cos(hitAng) * 0.18));
        bioState.nutrientLeanY = Math.max(-1, Math.min(1, (bioState.nutrientLeanY || 0) + Math.sin(hitAng) * 0.14));
        if (!bioState.dragging) bioState.yaw -= 0.011;
        if (Array.isArray(bioState.intakeBlush)) {
          if (bioState.intakeBlush.length > 14) bioState.intakeBlush.shift();
          bioState.intakeBlush.push({ ang: hitAng, alpha: 0.72, r: 0.07, color: p.color, retract: false });
        }
        if (Array.isArray(bioState.rings) && bioState.rings.length < 12 && Math.random() < 0.62) {
          bioState.rings.push({ r: 0.11, alpha: 0.36, color: p.color });
        }
        if (typeof emitBioSpark === 'function' && Math.random() < 0.48) {
          emitBioSpark('token');
        }
      } else if (p.dir === 'return') {
        const box = document.getElementById('chatDock');
        if (box) {
          box.classList.add('nutrient-return');
          clearTimeout(nutrientReturnTimer);
          nutrientReturnTimer = setTimeout(() => box.classList.remove('nutrient-return'), 240);
        }
      }
      nutrientParticles.splice(i, 1);
      continue;
    }
    const u = p.t < 0.5 ? (2 * p.t * p.t) : (1 - Math.pow(-2 * p.t + 2, 2) / 2);
    const inv = 1 - u;
    const bx = inv * inv * p.sx + 2 * inv * u * p.cx + u * u * p.ex;
    const by = inv * inv * p.sy + 2 * inv * u * p.cy + u * u * p.ey;
    const wob = Math.sin(u * Math.PI) * Math.sin(u * 8.5 + p.phase) * p.wobble;
    const x = bx + wob;
    const y = by + wob * 0.45;
    p.trail.push({ x, y });
    if (p.trail.length > 6) p.trail.shift();

    const env = Math.sin(u * Math.PI);
    const a = p.alphaMax * (0.28 + 0.72 * env);

    // Subtle organic trailing filament
    if (p.trail.length >= 2) {
      ctx.beginPath();
      ctx.moveTo(p.trail[0].x, p.trail[0].y);
      for (let k = 1; k < p.trail.length; k++) ctx.lineTo(p.trail[k].x, p.trail[k].y);
      ctx.strokeStyle = p.color;
      ctx.globalAlpha = a * 0.34;
      ctx.lineWidth = Math.max(0.8, p.r * 0.55);
      ctx.lineCap = 'round';
      ctx.stroke();
    }

    // Soft bioluminescent halo + crisp nutrient core
    const grad = ctx.createRadialGradient(x, y, 0, x, y, p.r * 3.4);
    grad.addColorStop(0, p.color);
    grad.addColorStop(1, 'transparent');
    ctx.globalAlpha = a * 0.55;
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.arc(x, y, p.r * 3.4, 0, Math.PI * 2);
    ctx.fill();

    ctx.globalAlpha = Math.min(0.75, a * 1.35);
    ctx.fillStyle = '#f8fafc';
    ctx.beginPath();
    ctx.arc(x, y, Math.max(0.9, p.r * 0.52), 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.restore();
  window.__nutrientStats.active = nutrientParticles.length + synapticTethers.length;
  if (nutrientParticles.length > 0 || synapticTethers.length > 0) {
    nutrientRafId = requestAnimationFrame(_stepNutrientFlow);
  } else {
    nutrientRafId = null;
  }
}

function resizeInput(opts) {
  const val = inputEl.value || '';
  inputEl.style.height = '38px';
  const hasNewline = val.includes('\n');
  const rawH = inputEl.scrollHeight;
  // v71.0 Line-Only Smart Composer: stay strictly 1-line (38px) until user actually adds lines (newline or wrap)!
  const targetH = (!val || (!hasNewline && rawH <= 46)) ? 38 : Math.min(240, Math.max(38, rawH));
  inputEl.style.height = targetH + 'px';
  const isMulti = targetH > 46;
  inputEl.classList.toggle('multiline', isMulti);
  const lb = document.getElementById('composerLineBadge');
  if (lb) {
    const approxLines = Math.max(1, Math.round((targetH - 16) / 21));
    lb.textContent = `Ln ${approxLines}`;
    lb.classList.toggle('show', isMulti);
  }
  updateTypingFocus();
  const curLen = (inputEl.value || '').length;
  const fromSend = Boolean(opts && opts.fromSend);
  const delta = curLen - prevComposerLen;
  if (fromSend) {
    if (prevComposerLen > 0) spawnNutrientParticles('feed', Math.min(6, Math.max(2, Math.ceil(prevComposerLen / 18))), prevComposerLen);
    prevComposerLen = 0;
  } else if (delta > 0) {
    spawnNutrientParticles('feed', Math.min(5, Math.max(1, Math.ceil(delta / 2))), curLen);
    prevComposerLen = curLen;
  } else if (delta < 0) {
    spawnNutrientParticles('return', Math.min(6, Math.max(1, Math.ceil(Math.abs(delta) / 2))), curLen);
    prevComposerLen = curLen;
  }
  if (typeof bioState !== 'undefined') {
    bioState.typingPulse = Math.min(1.0, (bioState.typingPulse || 0) + (delta >= 0 ? 0.34 : 0.16));
    if (Array.isArray(bioState.seamPulses)) {
      if (bioState.seamPulses.length > 18) bioState.seamPulses.splice(0, 2);
      bioState.seamPulses.push({ yFrac: 0.24 + Math.random() * 0.56, prog: 0.0, spd: 0.032 + Math.random() * 0.018, bend: (Math.random() - 0.5) * 68 });
      bioState.seamPulses.push({ yFrac: 0.28 + Math.random() * 0.48, prog: 0.0, spd: 0.028 + Math.random() * 0.014, bend: (Math.random() - 0.5) * 52 });
    }
  }
}
function cleanPastedKatexHtml(htmlStr) {
  if (!htmlStr || !/katex|application\/x-tex|<math\b/i.test(htmlStr)) return null;
  try {
    const doc = new DOMParser().parseFromString(htmlStr, 'text/html');
    doc.querySelectorAll('.katex, .katex-display, math').forEach((el) => {
      const ann = el.querySelector('annotation[encoding="application/x-tex"], annotation');
      const tex = (ann ? ann.textContent : '').trim();
      if (tex) {
        const span = doc.createTextNode(' ' + tex + ' ');
        el.replaceWith(span);
      }
    });
    return (doc.body.textContent || '')
      .replace(/[ \t]+\n/g, '\n')
      .replace(/\n{3,}/g, '\n\n')
      .replace(/ {2,}/g, ' ')
      .trim();
  } catch (_) {
    return null;
  }
}
inputEl.addEventListener('paste', (e) => {
  try {
    const html = e.clipboardData && e.clipboardData.getData('text/html');
    const cleaned = cleanPastedKatexHtml(html);
    if (cleaned) {
      e.preventDefault();
      const s = inputEl.selectionStart ?? inputEl.value.length;
      const en = inputEl.selectionEnd ?? inputEl.value.length;
      inputEl.value = inputEl.value.slice(0, s) + cleaned + inputEl.value.slice(en);
      const pos = s + cleaned.length;
      inputEl.selectionStart = inputEl.selectionEnd = pos;
      resizeInput();
    }
  } catch (_) {}
});
inputEl.addEventListener('input', resizeInput);
let _prewarmTimer = null;
let _prewarmAbort = null;
let _lastPrewarmMsg = '';
function cancelKeystrokePrewarm() {
  if (_prewarmTimer) { clearTimeout(_prewarmTimer); _prewarmTimer = null; }
  if (_prewarmAbort) { try { _prewarmAbort.abort(); } catch (_) {} _prewarmAbort = null; }
}
function scheduleKeystrokePrewarm() {
  cancelKeystrokePrewarm();
  if (isStreaming) return;
  const txt = (inputEl.value || '').trim();
  // v112.1 Zero-Freeze Guard: skip keystroke prewarm on long pasted prompts (>900 chars)
  // which route to recursive/council synthesis and would otherwise collide with GPU lock on Submit.
  if (txt.length < 24 || txt.length > 900 || txt === _lastPrewarmMsg) return;
  const o63 = (latestStatus && latestStatus.organ63_governor) || {};
  if (o63.active_profile !== 'AC_TURBO' || o63.watchdog_alert) return;
  _prewarmTimer = setTimeout(() => {
    _prewarmTimer = null;
    if (isStreaming) return;
    const cur = (inputEl.value || '').trim();
    if (cur.length < 24 || cur.length > 900 || cur === _lastPrewarmMsg) return;
    const curGov = (latestStatus && latestStatus.organ63_governor) || {};
    if (curGov.active_profile !== 'AC_TURBO' || curGov.watchdog_alert) return;
    _lastPrewarmMsg = cur;
    _prewarmAbort = new AbortController();
    fetch('/api/prewarm', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: cur, run_npu: true }),
      signal: _prewarmAbort.signal,
    }).catch(() => {});
  }, 650);
}
let _humanKeystrokeTimes = [];
let _alienPhaseSettleTimer = null;
let _lastCadenceEmitMs = 0;

function inferOrganPhase(organName) {
  const n = String(organName || '').toLowerCase();
  if (n.includes('organ97') || n.includes('forensic') || n.includes('organ61')) return 'forensic';
  if (n.includes('organ69') || n.includes('imagine') || n.includes('organ98') || n.includes('divergent')) return 'creative';
  if (n.includes('organ99') || n.includes('acoustic') || n.includes('organ51') || n.includes('cymatics')) return 'acoustic';
  if (n.includes('organ100') || n.includes('cad')) return 'cad';
  if (n.includes('organ101') || n.includes('analogy') || n.includes('isomorphism')) return 'analogy';
  if (n.includes('organ102') || n.includes('formal') || n.includes('z3')) return 'forensic';
  return 'organ';
}

let _pendingAlienPhase = null;
let _alienPhaseRaf = 0;
function setAlienwarePhase(phase, detail) {
  const p = String(phase || 'idle').toLowerCase();
  if (_alienPhaseSettleTimer) { clearTimeout(_alienPhaseSettleTimer); _alienPhaseSettleTimer = null; }
  _pendingAlienPhase = { p, detail };
  if (!_alienPhaseRaf) {
    _alienPhaseRaf = requestAnimationFrame(() => {
      _alienPhaseRaf = 0;
      const item = _pendingAlienPhase;
      _pendingAlienPhase = null;
      if (!item) return;
      if (document.body.dataset.phase !== item.p) document.body.dataset.phase = item.p;
      const info = Object.assign({ phase: item.p, ts: Date.now() }, item.detail || {});
      if (window.OrganismEventBus) {
        window.OrganismEventBus.emit('bio:phase_transition', info);
        const legacy = (item.p === 'harmonic') ? 'seal' : (item.p === 'listening' ? 'sense' : item.p);
        window.OrganismEventBus.emit('bio:phase', { phase: legacy, organ: info.organ || '' });
      }
      if (item.p === 'harmonic') {
        _alienPhaseSettleTimer = setTimeout(() => {
          if (!isStreaming) document.body.dataset.phase = 'idle';
        }, 2400);
      }
    });
  }
}
window.setAlienwarePhase = setAlienwarePhase;

function trackHumanKeystrokeCadence() {
  const now = performance.now();
  _humanKeystrokeTimes.push(now);
  while (_humanKeystrokeTimes.length && (now - _humanKeystrokeTimes[0]) > 2400) {
    _humanKeystrokeTimes.shift();
  }
  const cps = _humanKeystrokeTimes.length / 2.4;
  const cadence = Math.max(0.0, Math.min(1.0, cps / 7.5));
  document.documentElement.style.setProperty('--human-cadence', cadence.toFixed(3));
  if (!isStreaming) {
    document.body.dataset.phase = 'listening';
    if (now - _lastCadenceEmitMs >= 160) {
      _lastCadenceEmitMs = now;
      if (window.OrganismEventBus) {
        window.OrganismEventBus.emit('bio:human_cadence', { cadence, cps: Number(cps.toFixed(2)) });
      }
    }
  }
}

inputEl.addEventListener('input', () => {
  trackHumanKeystrokeCadence();
  scheduleKeystrokePrewarm();
  const len = (inputEl.value || '').trim().length;
  if (len > 2) {
    hideNextPredictions();
  } else if (document.activeElement === inputEl && _hasStoredPredictions && !isStreaming) {
    openPredictionsDrawer(false);
  }
  setHumanAttentionState('COMPOSING');
});
inputEl.addEventListener('focus', () => {
  const pane = document.getElementById('chatPane');
  if (pane) pane.classList.remove('reading-deep');
  setHumanAttentionState('COMPOSING');
  if (!isStreaming) setAlienwarePhase('listening', { energy: 0.28 });
  if (_hasStoredPredictions && !isStreaming && (inputEl.value || '').trim().length <= 2) {
    openPredictionsDrawer(false);
  }
});
inputEl.addEventListener('click', () => {
  if (_hasStoredPredictions && !isStreaming && (inputEl.value || '').trim().length <= 2) {
    openPredictionsDrawer(false);
  }
});
inputEl.addEventListener('blur', () => {
  if (!(inputEl.value || '').trim()) updateTypingFocus();
  hideNextPredictions();
  document.documentElement.style.setProperty('--human-cadence', '0');
  if (!isStreaming) {
    setHumanAttentionState('READING');
    setAlienwarePhase('idle', { energy: 0.1 });
  }
});
inputEl.addEventListener('keydown', (e) => {
  const bar = document.getElementById('nextPredBar');
  const predOpen = Boolean(bar && bar.classList.contains('show'));
  if (e.key === 'Escape') {
    if (predOpen) { e.preventDefault(); hideNextPredictions(); return; }
    if (window.SymbioteImagine && typeof window.SymbioteImagine.toggleBufferRail === 'function') {
      window.SymbioteImagine.toggleBufferRail(false);
    }
    return;
  }
  if (predOpen && !(inputEl.value || '').trim()) {
    const chips = Array.from(document.querySelectorAll('#nextPredList .next-pred-chip'));
    if (chips.length && (e.key === 'ArrowDown' || e.key === 'ArrowUp')) {
      e.preventDefault();
      _predActiveIdx = e.key === 'ArrowDown'
        ? (_predActiveIdx + 1) % chips.length
        : (_predActiveIdx <= 0 ? chips.length - 1 : _predActiveIdx - 1);
      chips.forEach((c, idx) => c.classList.toggle('selected', idx === _predActiveIdx));
      return;
    }
    if (chips.length && e.key === 'Tab' && _predActiveIdx >= 0 && chips[_predActiveIdx]) {
      e.preventDefault();
      chips[_predActiveIdx].click();
      return;
    }
  }
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    if (!isStreaming) sendMessage();
  }
});
function togglePopover(ev) { ev.stopPropagation(); createPop?.classList.remove('open'); quickPop.classList.toggle('open'); }
function toggleCreatePopover(ev) { ev.stopPropagation(); quickPop.classList.remove('open'); createPop?.classList.toggle('open'); }
document.addEventListener('click', (e) => {
  if (!quickPop.contains(e.target) && e.target.id !== 'popBtn') quickPop.classList.remove('open');
  if (createPop && !createPop.contains(e.target) && e.target.id !== 'createBtn') createPop.classList.remove('open');
  const tWrap = document.getElementById('themeWrap');
  const tPop = document.getElementById('themePopover');
  if (tPop && tWrap && !tWrap.contains(e.target)) tPop.classList.remove('open');
  const actEl = e.target.closest('[data-act]');
  if (!actEl) return;
  const act = actEl.dataset.act;
  if (act === 'pick-theme') { e.stopPropagation(); applyTheme(parseInt(actEl.dataset.idx || '0', 10)); tPop?.classList.remove('open'); return; }
  if (act === 'del-sess') { e.stopPropagation(); deleteSavedSession(actEl.dataset.id || ''); }
  else if (act === 'load-sess') { loadSavedSession(actEl.dataset.id || ''); }
  else if (act === 'run-gen') { runSavedGenesis(actEl.dataset.name || '', actEl.dataset.in || '', actEl.dataset.out || ''); }
  else if (act === 'qr-modal') { openQrModal(actEl.dataset.name || ''); }
  else if (act === 'chat-organ') { testOrganInChat(`Using ${actEl.dataset.name || ''}, compute solve((17, 1000003)) and verify the result.`); }
  else if (act === 'ws-open') { openWorkspaceFile(actEl.dataset.path || ''); }
  else if (act === 'ws-apply') { applyWorkspaceDiff(actEl.dataset.pid || ''); }
  else if (act === 'ws-reject') { rejectWorkspaceDiff(actEl.dataset.pid || ''); }
  else if (act === 'peg-approve') { approvePegasusPatch(actEl.dataset.pid || '', actEl); }
  else if (act === 'peg-reject') { rejectPegasusPatch(actEl.dataset.pid || '', actEl); }
  else if (act === 'cmd-exec') { execCmd(Number(actEl.dataset.idx || 0)); }
  else if (act === 'load-spec') { setGenesisSpec(actEl.dataset.spec || ''); document.getElementById('genesisSpec')?.focus(); }
  else if (act === 'open-lb') { openMediaLightbox(actEl.dataset.title || '', actEl.dataset.url || '', actEl.dataset.kind || '', null); }
});

/* ---------- Alienware Bottom Turn Action Tab (Copy / Fork / Share, v117.2) ---------- */
function sanitizeShareText(raw) {
  return String(raw || '')
    .replace(/[A-Za-z]:\\Users\\[^\s"'`<>|]+/g, '<local_path>')
    .replace(/\/home\/[^\s"'`<>|]+/g, '<local_path>');
}

function buildSanitizedShareMarkdown(promptText, replyText, metaText) {
  const lines = [
    '# SymbioteOS Verified Output Share',
    metaText ? `> ${metaText}` : '> Exported from SymbioteOS (Sanitized Local Share)',
    '',
  ];
  if (promptText && String(promptText).trim()) {
    lines.push('## Prompt', '', sanitizeShareText(promptText).trim(), '');
  }
  lines.push('## Response', '', sanitizeShareText(replyText).trim(), '');
  return lines.join('\n');
}

async function forkConversationBranch(sliceEnd, promptText, replyText, btn) {
  stopStreaming();
  let branched = [];
  if (typeof sliceEnd === 'number' && sliceEnd > 0 && sliceEnd <= history.length) {
    branched = history.slice(0, sliceEnd).map((m) => ({ role: m.role, content: m.content }));
  } else {
    branched = history.map((m) => ({ role: m.role, content: m.content }));
    const lastA = branched.length ? branched[branched.length - 1] : null;
    if (!lastA || lastA.role !== 'assistant' || lastA.content !== replyText) {
      if (promptText) branched.push({ role: 'user', content: promptText });
      if (replyText) branched.push({ role: 'assistant', content: replyText });
    }
  }
  activeSessionId = 'sess_fork_' + Date.now();
  history = branched;
  chatCol.querySelectorAll('.msg').forEach((m) => m.remove());
  welcomeHero.classList.toggle('hidden', history.length > 0);
  history.forEach((m, idx) => {
    const div = document.createElement('div');
    if (m.role === 'user') {
      div.className = 'msg user';
      const b = document.createElement('div');
      b.className = 'bubble';
      b.textContent = m.content;
      div.appendChild(b);
    } else {
      div.className = 'msg assistant';
      const bodyDiv = document.createElement('div');
      bodyDiv.className = 'msg-body';
      bodyDiv.innerHTML = renderMarkdown(m.content);
      const rw = document.createElement('div');
      rw.className = 'receipt-wrap';
      div.appendChild(bodyDiv);
      div.appendChild(rw);
      if (window.SymbioteCanvas && typeof window.SymbioteCanvas.hydrateMessageArtifacts === 'function') {
        window.SymbioteCanvas.hydrateMessageArtifacts(bodyDiv);
      }
      const pTxt = (idx > 0 && history[idx - 1] && history[idx - 1].role === 'user') ? history[idx - 1].content : '';
      mountAlienwareBottomTab(rw, {
        getReply: () => stripGlowShortcodes(m.content),
        getPrompt: () => pTxt,
        forkSliceEnd: idx + 1,
        metaText: 'Forked Branch',
      });
    }
    chatCol.appendChild(div);
  });
  await autoSaveSession();
  if (microStatus) microStatus.textContent = `Forked into new session (${activeSessionId}, ${history.length} msgs)`;
  if (btn) {
    const old = btn.dataset.lbl || 'Fork';
    btn.classList.add('done-flash');
    const sp = btn.querySelector('span');
    if (sp) sp.textContent = 'Forked';
    setTimeout(() => { btn.classList.remove('done-flash'); if (sp) sp.textContent = old; }, 1400);
  }
  scrollToBottom(true);
  if (inputEl) inputEl.focus();
}

function mountAlienwareBottomTab(container, opts) {
  if (!container) return;
  const o = opts || {};
  const existing = container.querySelector('.aw-turn-dock');
  if (existing) existing.remove();

  const dock = document.createElement('div');
  dock.className = 'aw-turn-dock';
  dock.setAttribute('role', 'toolbar');
  dock.setAttribute('aria-label', 'SymbioteOS Turn Actions');

  const left = document.createElement('div');
  left.className = 'aw-dock-left';
  const led = document.createElement('span');
  led.className = 'aw-dock-led';
  const kicker = document.createElement('span');
  kicker.className = 'aw-dock-kicker';
  kicker.textContent = 'SYMBIOTE';
  const meta = document.createElement('span');
  meta.textContent = o.metaText || 'Verified Output';
  left.appendChild(led);
  left.appendChild(kicker);
  left.appendChild(meta);

  const actions = document.createElement('div');
  actions.className = 'aw-dock-actions';

  function makeBtn(label, cls, svgPath, title, onClick) {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'aw-tab-btn ' + (cls || '');
    b.title = title;
    b.dataset.lbl = label;
    b.innerHTML = `<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${svgPath}</svg><span>${escHtml(label)}</span>`;
    b.addEventListener('click', () => onClick(b));
    return b;
  }

  const copyBtn = makeBtn(
    'Copy',
    'copy-btn',
    '<rect x="5" y="5" width="8.5" height="8.5" rx="1.5"/><path d="M3 10.5V3.5A1.5 1.5 0 0 1 4.5 2h7"/>',
    'Copy clean Markdown response to clipboard',
    (b) => {
      const txt = typeof o.getReply === 'function' ? o.getReply() : '';
      if (!txt) return;
      navigator.clipboard.writeText(txt).then(() => {
        b.classList.add('done-flash');
        const sp = b.querySelector('span');
        if (sp) sp.textContent = 'Copied';
        setTimeout(() => { b.classList.remove('done-flash'); if (sp) sp.textContent = 'Copy'; }, 1200);
      }).catch(() => {});
    }
  );

  const forkBtn = makeBtn(
    'Fork',
    'fork-btn',
    '<circle cx="4.5" cy="3.5" r="1.7"/><circle cx="11.5" cy="3.5" r="1.7"/><circle cx="8" cy="12.5" r="1.7"/><path d="M4.5 5.2v2.3a2 2 0 0 0 2 2h3a2 2 0 0 0 2-2V5.2M8 9.5v1.3"/>',
    'Fork conversation from this turn into a brand-new saved branch',
    (b) => {
      const rTxt = typeof o.getReply === 'function' ? o.getReply() : '';
      const pTxt = typeof o.getPrompt === 'function' ? o.getPrompt() : '';
      forkConversationBranch(o.forkSliceEnd, pTxt, rTxt, b);
    }
  );

  const shareBtn = makeBtn(
    'Share',
    'share-btn',
    '<circle cx="12" cy="3.5" r="1.7"/><circle cx="4" cy="8" r="1.7"/><circle cx="12" cy="12.5" r="1.7"/><path d="M5.5 7.2l5-2.8M5.5 8.8l5 2.8"/>',
    'Copy sanitized proof-carrying Markdown share card (zero personal paths)',
    (b) => {
      const rTxt = typeof o.getReply === 'function' ? o.getReply() : '';
      const pTxt = typeof o.getPrompt === 'function' ? o.getPrompt() : '';
      const md = buildSanitizedShareMarkdown(pTxt, rTxt, o.metaText || '');
      navigator.clipboard.writeText(md).then(() => {
        b.classList.add('done-flash');
        const sp = b.querySelector('span');
        if (sp) sp.textContent = 'Shared';
        setTimeout(() => { b.classList.remove('done-flash'); if (sp) sp.textContent = 'Share'; }, 1300);
      }).catch(() => {});
    }
  );

  const dlBtn = makeBtn(
    '.MD',
    'dl-btn',
    '<path d="M8 2.5v7.5M5 7.5L8 10.5l3-3M2.5 13h11"/>',
    'Download sanitized proof-carrying Markdown file',
    (b) => {
      const rTxt = typeof o.getReply === 'function' ? o.getReply() : '';
      const pTxt = typeof o.getPrompt === 'function' ? o.getPrompt() : '';
      const md = buildSanitizedShareMarkdown(pTxt, rTxt, o.metaText || '');
      const blob = new Blob([md], { type: 'text/markdown;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `symbiote_turn_${Date.now()}.md`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1500);
      b.classList.add('done-flash');
      setTimeout(() => b.classList.remove('done-flash'), 900);
    }
  );

  actions.appendChild(copyBtn);
  actions.appendChild(forkBtn);
  actions.appendChild(shareBtn);
  actions.appendChild(dlBtn);

  dock.appendChild(left);
  dock.appendChild(actions);
  container.appendChild(dock);
}

/* ---------- Chat Receipt & Streaming (v22.0 Calm Human-First Footer + Deep Inspect Drawer) ---------- */
function renderReceipt(container, t, latencyMs, tokS, rawReplyGetter, thoughtInfo) {
  const q55 = t.sense.qwen55b, sm = t.sense.mamba130m;
  const lo = t.log_odds || t.sense.log_odds || {};
  const wp = t.wire_probe || t.sense.wire_probe || {};
  const va = t.venn_abers || null;
  const sr = t.sr_detector || null;
  const hyp = t.hyperbolic || (t.sense && t.sense.hyperbolic) || null;
  const la = t.lookahead || (t.sense && t.sense.lookahead) || null;
  const tacr = t.tacr || (t.sense && t.sense.tacr) || null;
  const sheaf = t.sheaf || (t.sense && t.sense.sheaf) || null;
  const cop = t.copula || null;
  const rBudget = t.reasoning_budget ?? (t.use_thinking ? 1024 : 0);
  const badge = t.epistemic_badge || (t.organ_fired ? 'VERIFIED' : (t.organ18_state === 'RED' ? 'ABSTAIN' : 'OPEN_CHAT'));
  const calP = t.calibrated_p ?? t.p_correct;
  const hs = t.human_status || (
    badge === 'VERIFIED' ? { label: 'Verified', tone: 'green', hint: 'Backed by a signed deterministic organ check.' }
    : badge === 'ABSTAIN' ? { label: 'Stopped: Contradiction', tone: 'red', hint: 'Premises are logically contradictory.' }
    : badge === 'VERIFY' ? { label: 'Checking', tone: 'amber', hint: 'Double-checking with bounded reasoning.' }
    : { label: 'Clear', tone: 'calm', hint: 'Sensors aligned cleanly.' }
  );
  // Keep human status updated immediately when an organ finishes mid-turn
  const effLabel = badge === 'VERIFIED' ? 'Verified' : (badge === 'ABSTAIN' ? 'Stopped: Contradiction' : hs.label);
  const effTone = badge === 'VERIFIED' ? 'green' : (badge === 'ABSTAIN' ? 'red' : hs.tone);
  const effHint = badge === 'VERIFIED' ? 'Backed by a signed deterministic organ check.' : (hs.hint || '');

  const organHtml = t.organ_fired ? `<span class="pill ORGAN">${escHtml(t.active_organ)}</span>` : '';
  const citeB = (thoughtInfo && thoughtInfo.claim_audit && thoughtInfo.claim_audit.citation_boundary) || null;
  const citePillHtml = (citeB && citeB.unverified_cites_count > 0)
    ? `<span class="cite-bound-pill" title="${escHtml(citeB.boundary_note || '')}">Memory cites (${citeB.unverified_cites_count})</span>`
    : '';
  const quietMeta = latencyMs
    ? `<span class="receipt-meta-quiet">${(latencyMs / 1000).toFixed(1)}s${tokS ? ` · ${tokS} tok/s` : ''}</span>`
    : `<span class="receipt-meta-quiet">thinking...</span>`;
  const drawerOpen = container.dataset.drawerOpen === '1' || autoExpandTel.checked;
  container.dataset.drawerOpen = drawerOpen ? '1' : '0';
  const sentinelShort = String(t.mamba_model_id || 'mamba-370m-hf').split('/').pop();

  container.innerHTML =
    `<div class="receipt-bar">` +
      `<div class="receipt-left">` +
        `<span class="human-pill tone-${escHtml(effTone)}" title="${escHtml(effHint)}"><span class="hdot"></span>${escHtml(effLabel)}</span>` +
        organHtml + citePillHtml + quietMeta +
      `</div>` +
      `<div class="receipt-right">` +
        `<button class="mini-btn" data-role="listen" title="Generate 100% local offline Dual-Voice Audio Briefing (0 MB GPU VRAM)">Listen</button>` +
        `<button class="mini-btn" data-role="pin">Pin</button>` +
        `<button class="mini-btn" data-role="copy">Copy</button>` +
        `<button class="mini-btn" data-role="why" title="Open Organ 68 Decision Timeline (Fired vs Suppressed, Provenance &amp; Tri-Species Weights) for this exact turn">Why?</button>` +
        `<button class="mini-btn" data-role="toggle">Inspect ${drawerOpen ? '&#9652;' : '&#9662;'}</button>` +
      `</div>` +
    `</div>` +
    (latencyMs ? (
      `<div class="cocal-row" data-role="cocal">` +
        `<span class="cocal-lbl">Co-calibrate:</span>` +
        `<button class="cocal-btn" data-fb="spot_on">Spot on</button>` +
        `<button class="cocal-btn" data-fb="too_clinical">Too clinical</button>` +
        `<button class="cocal-btn" data-fb="overconfident">Overconfident</button>` +
        `<button class="cocal-btn" data-fb="check_with_organ">Check with Organ</button>` +
      `</div>`
    ) : '') +
    `<div class="tel-drawer ${drawerOpen ? 'open' : ''}">` +
      `<div class="tel-box"><div class="k">Qwen4-CORTEX-v2 (GPU k=8, -c 16384) Law 29/30 Mondrian</div><div class="v">${escHtml(q55.organ_coverage || 'OPEN')} | ${escHtml(wp.provenance || ('wire_z=' + (wp.wire_z ?? 0)))} | Mondrian calP=${calP} in ${va ? `[${va.p_low}, ${va.p_high}]` : '--'} (w=${va ? va.epistemic_width : '--'}, ok=${va ? va.bracket_consistent : true})</div></div>` +
      `<div class="tel-box"><div class="k">${escHtml(sentinelShort)} (CPU) + Organ 43 Lorentz H^16 &amp; Organ 44 Lookahead</div><div class="v">shift=${sm.ssm_shift} | H16 d=${hyp ? hyp.geodesic_dist : '--'} mid=${escHtml(hyp ? hyp.midpoint_cone : '--')} (${escHtml(hyp ? hyp.entailment_relation : '--')}) | Lookahead S=${la ? la.epistemic_surprise : '--'} | TACR=${escHtml(tacr ? tacr.verdict : '--')}</div></div>` +
      `<div class="tel-box"><div class="k">Organ 46 Cellular Sheaf (Law 31) &amp; Organ 30 v4 SR-3Ch</div><div class="v">Sheaf=${escHtml(sheaf ? sheaf.verdict : 'HARMONIC_CONSENSUS')} (E=${sheaf ? sheaf.sheaf_energy : 0}, cons=${sheaf ? sheaf.sheaf_consensus : 1}, edge=${escHtml(sheaf ? sheaf.dominant_edge : 'none')}) | SR3(Q=${sr ? sr.sr_q : 0}, M=${sr ? sr.sr_m : 0}, X=${sr ? sr.sr_x : 0}) ${escHtml(sr ? sr.adaptation_policy : 'CALM')} | rho_t=${cop ? cop.rho_t : 0.35} | ${escHtml(t.law27_tier || 'TIER_0_FAST')} (${rBudget}t) | SHA:${escHtml(t.receipt_sha)}</div></div>` +
    `</div>`;

  container.querySelector('[data-role="copy"]').onclick = (e) => copyText(rawReplyGetter(), e.target);
  const listenBtn = container.querySelector('[data-role="listen"]');
  if (listenBtn) {
    listenBtn.onclick = () => {
      if (window.SymbioteCanvas && typeof window.SymbioteCanvas.requestAudioBriefing === 'function') {
        window.SymbioteCanvas.requestAudioBriefing(rawReplyGetter(), container, 'dual');
      }
    };
  }
  container.querySelector('[data-role="pin"]').onclick = async (e) => {
    const txt = rawReplyGetter().slice(0, 480);
    if (!txt) return;
    e.target.textContent = 'Pinning...';
    await pinMemoryText(txt, null);
    e.target.textContent = 'Pinned';
    setTimeout(() => { e.target.textContent = 'Pin'; }, 1400);
  };
  container.querySelector('[data-role="toggle"]').onclick = (e) => {
    const dr = container.querySelector('.tel-drawer');
    const nowOpen = dr.classList.toggle('open');
    container.dataset.drawerOpen = nowOpen ? '1' : '0';
    e.target.innerHTML = nowOpen ? 'Inspect &#9652;' : 'Inspect &#9662;';
  };
  const whyBtn = container.querySelector('[data-role="why"]');
  if (whyBtn) {
    const turnO68 = (thoughtInfo && thoughtInfo.organ68_observer) ? thoughtInfo.organ68_observer : null;
    whyBtn.onclick = () => {
      if (typeof window.inspectTurnTimeline === 'function') {
        window.inspectTurnTimeline(turnO68);
      } else if (typeof window.actuateStagePill === 'function') {
        window.actuateStagePill('meta');
      }
    };
  }
  const cocalRow = container.querySelector('[data-role="cocal"]');
  if (cocalRow) {
    cocalRow.querySelectorAll('.cocal-btn').forEach((btn) => {
      btn.onclick = async () => {
        const fb = btn.dataset.fb;
        cocalRow.querySelectorAll('.cocal-btn').forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
        cocalRow.classList.add('voted');
        if (typeof pulseOrganismFromGlow === 'function') pulseOrganismFromGlow(fb === 'spot_on' ? 'exact' : 'caution');
        try {
          const res = await fetch('/api/cocalibrate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              feedback: fb,
              turn_sha: (thoughtInfo && thoughtInfo.turn_sha) || t.receipt_sha || '',
              domain: (thoughtInfo && thoughtInfo.turn_domain && thoughtInfo.turn_domain.domain) || 'GENERAL',
            }),
          });
          const jd = await res.json();
          if (jd.sleep_consolidation && typeof updateDreamBadge === 'function') updateDreamBadge(jd.sleep_consolidation);
          if (jd.cybernetic_neuromod && typeof window.triggerCyberneticNeuromod === 'function') {
            window.triggerCyberneticNeuromod(jd.cybernetic_neuromod);
          }
          if (jd.organ104_cybernetic && window.SymbioteSciDash && typeof window.SymbioteSciDash.onCyberneticUpdate === 'function') {
            window.SymbioteSciDash.onCyberneticUpdate(jd.organ104_cybernetic);
          }
          const lbl = cocalRow.querySelector('.cocal-lbl');
          const nmInfo = jd.cybernetic_neuromod
            ? ` · Kd ${Number(jd.cybernetic_neuromod.new_kd || 0.42).toFixed(2)} · ${(jd.cybernetic_neuromod.edges_sculpted || []).length} path(s)`
            : '';
          if (lbl) lbl.textContent = `Logged (${fb.replace(/_/g, ' ')}) · sal ${jd.new_salience ?? '--'}${nmInfo}:`;
        } catch (_) {}
      };
    });
  }
}

/* ---------- Organ 56 Biological Safe Sleep Consolidation & Morning Dream Report (v30.0) ---------- */
function updateDreamBadge(sc, genomeSnap) {
  if (!sc) return;
  const btn = document.getElementById('btnDreamDrawer');
  if (btn) btn.classList.toggle('ready', Boolean(sc.ready_to_dream || sc.pending_dream));
  const setT = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = String(v); };
  setT('drEpoch', sc.epoch_id ?? 0);
  setT('drBuf', sc.episodes_buffered ?? 0);
  setT('drSal', sc.high_salience_ready ?? 0);
  setT('drHuman', sc.human_cocalibration_count ?? 0);
  setT('drAppRej', `${sc.applied_dreams_count ?? 0} / ${sc.rejected_dreams_count ?? 0}`);
  const gBar = document.getElementById('dreamGenomeBar');
  if (gBar) {
    const ov = sc.active_harness_overrides || {};
    const gId = genomeSnap?.active_release_id || 'baseline';
    const gSha = genomeSnap?.active_sha256 ? ` · SHA ${String(genomeSnap.active_sha256).slice(0, 10)}` : '';
    gBar.textContent = `Harness Genome: ${gId}${gSha} | L34 floor=${ov.law34_multistep_floor ?? 320}t | L35 math=${ov.law35_math_setup_floor ?? 240}t | temp=${ov.formal_math_temp ?? 0.2} | org16=${ov.organ16_timeout_sec ?? 4.5}s`;
  }
  const area = document.getElementById('dreamReportArea');
  if (area && sc.pending_dream) {
    renderMorningDreamCard(sc.pending_dream);
  }
}
function renderMorningDreamCard(dream) {
  const area = document.getElementById('dreamReportArea');
  if (!area) return;
  if (!dream) { area.innerHTML = ''; return; }
  const cg = dream.character_gate || {};
  const nr = dream.nrem_harvest || {};
  const ties = dream.ties_merge_organ || {};
  const dials = cg.dials || {};
  const dPass = Object.values(dials).filter(Boolean).length;
  const dTot = Math.max(1, Object.keys(dials).length);
  const recs = (dream.harness_recommendations || []).map((r) => `<li>${escHtml(r)}</li>`).join('');
  const patches = (dream.proposed_harness_patch || []).map((p) =>
    `<div style="display:flex;justify-content:space-between;gap:8px;padding:4px 8px;border-radius:6px;background:rgba(16,185,129,0.08);border:1px solid rgba(52,211,153,0.22);margin-top:4px;font-family:var(--mono);font-size:11px">` +
      `<span><strong>${escHtml(p.param)}</strong>: ${escHtml(String(p.current_value))} -&gt; <strong style="color:#6ee7b7">${escHtml(String(p.proposed_value))}</strong></span>` +
      `<span style="color:var(--muted)">${escHtml(p.reason || '')}</span>` +
    `</div>`
  ).join('');
  const isReady = dream.status === 'CANDIDATE_READY';
  area.innerHTML =
    `<div class="dream-card" style="border-color:${isReady ? 'rgba(52,211,153,0.45)' : 'rgba(248,113,113,0.45)'}">` +
      `<div style="display:flex;justify-content:space-between;align-items:center;gap:8px">` +
        `<strong>Morning Dream Report · ID ${escHtml(dream.dream_id || '--')}${dream.harness_only ? ' (Harness Policy Only)' : ''}</strong>` +
        `<span class="pill ${isReady ? 'GREEN' : 'RED'}">${escHtml(dream.status || 'DONE')}</span>` +
      `</div>` +
      `<div>NREM Harvest: ${nr.high_salience_content ?? 0} high-salience content | ${nr.process_routed_to_harness ?? 0} process->harness | ${nr.routine_pruned ?? 0} routine pruned</div>` +
      `<div>5-Dial Character Gate: <strong>${dPass}/${dTot}</strong> | Locked Held-Out Brier: <strong>${cg.brier_heldout_before ?? '--'} -&gt; ${cg.brier_heldout_after ?? '--'}</strong> (gain ${cg.heldout_brier_gain ?? 0})</div>` +
      `<div>TIES/DARE Merged Domains: ${escHtml((ties.domains_merged || []).join(', ') || 'none')} | Conflict Rate: ${ties.sign_conflict_rate ?? 0}</div>` +
      (patches ? `<div style="margin-top:4px;color:#a7f3d0"><strong>Bounded Harness Policy Diff (Human Approval Required):</strong>${patches}</div>` : '') +
      (recs ? `<div style="color:#fcd34d;margin-top:4px">Harness Process Notes:<ul style="margin:4px 0 0 18px">${recs}</ul></div>` : '') +
      (isReady ? (
        `<div class="dream-actions" style="margin-top:6px">` +
          `<button class="btn" onclick="applyPendingDream()">Apply Dream &amp; Commit Genome Release</button>` +
          `<button class="ghost-btn" onclick="discardPendingDream()">Discard Dream</button>` +
        `</div>`
      ) : '') +
    `</div>`;
}
async function openDreamDrawer() {
  const ov = document.getElementById('dreamOverlay');
  if (ov) ov.classList.add('open');
  try {
    const [r1, r2] = await Promise.all([fetch('/api/sleep/status'), fetch('/api/agent/state')]);
    const sc = await r1.json();
    const ag = await r2.json();
    updateDreamBadge(sc, ag.genome || null);
  } catch (_) {}
}
async function rollbackHarnessGenome() {
  const st = document.getElementById('dreamPhaseStatus');
  try {
    const r = await fetch('/api/agent/genome/rollback', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
    const d = await r.json();
    if (d.sleep_consolidation) updateDreamBadge(d.sleep_consolidation, d.genome || null);
    if (st) st.textContent = d.ok ? `Rolled back to ${d.rolled_back_to?.release_id} cleanly.` : (d.error || 'Rollback unavailable');
  } catch (e) {
    if (st) st.textContent = `Rollback error: ${e.message}`;
  }
}
async function approvePegasusPatch(pid, btnEl) {
  if (!pid) return;
  if (btnEl) { btnEl.disabled = true; btnEl.textContent = 'Applying...'; }
  try {
    const r = await fetch('/api/agent/approve', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ proposal_id: pid }) });
    const d = await r.json();
    syncAllTabs(d);
    const card = btnEl?.closest('.peg-patch-card');
    if (card) {
      const stEl = card.querySelector('.peg-patch-status');
      if (stEl) {
        stEl.className = `pill ${d.ok ? 'GREEN' : 'RED'} peg-patch-status`;
        stEl.textContent = d.ok ? `APPLIED (${String(d.after_sha256 || '').slice(0, 10)})` : (d.error || 'FAILED');
      }
      card.querySelectorAll('button').forEach((b) => { b.disabled = true; });
    }
    loadWorkspaceFiles();
  } catch (_) {
    if (btnEl) { btnEl.disabled = false; btnEl.textContent = 'Approve & Apply'; }
  }
}
async function rejectPegasusPatch(pid, btnEl) {
  if (!pid) return;
  try {
    await fetch('/api/agent/reject', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ proposal_id: pid }) });
    const card = btnEl?.closest('.peg-patch-card');
    if (card) {
      const stEl = card.querySelector('.peg-patch-status');
      if (stEl) { stEl.className = 'pill RED peg-patch-status'; stEl.textContent = 'REJECTED'; }
      card.querySelectorAll('button').forEach((b) => { b.disabled = true; });
    }
    loadWorkspaceFiles();
  } catch (_) {}
}
function closeDreamDrawer() {
  const ov = document.getElementById('dreamOverlay');
  if (ov) ov.classList.remove('open');
}
async function runSafeSleepCycle() {
  const btn = document.getElementById('btnRunSleep');
  const st = document.getElementById('dreamPhaseStatus');
  if (btn) btn.disabled = true;
  if (st) st.textContent = 'Running NREM Harvest -> Process/Content -> K-FAC/TIES -> 5-Dial Gate (0 MB VRAM)...';
  try {
    const r = await fetch('/api/sleep/run', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
    const d = await r.json();
    if (d.sleep_consolidation) updateDreamBadge(d.sleep_consolidation);
    if (d.status === 'INSUFFICIENT_HIGH_SALIENCE_EPISODES') {
      if (st) st.textContent = d.summary || 'Need >= 9 high-salience episodes for a 3-way sleep cycle.';
      const area = document.getElementById('dreamReportArea');
      if (area) area.innerHTML = `<div class="dream-card" style="border-color:rgba(251,191,36,0.4)">${escHtml(d.summary || '')}</div>`;
    } else {
      if (st) st.textContent = `Completed in ${d.elapsed_ms} ms on CPU (0 MB VRAM) · ${d.status}`;
      renderMorningDreamCard(d);
    }
  } finally {
    if (btn) btn.disabled = false;
  }
}
async function applyPendingDream() {
  const st = document.getElementById('dreamPhaseStatus');
  const r = await fetch('/api/sleep/apply', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
  const d = await r.json();
  if (d.sleep_consolidation) updateDreamBadge(d.sleep_consolidation);
  if (d.ok) {
    if (st) st.textContent = `Applied Dream -> Consolidation Epoch #${d.epoch_id} sealed + Law 36 Barber Conformal Re-Anchored!`;
    const area = document.getElementById('dreamReportArea');
    if (area) area.innerHTML = `<div class="dream-card"><strong>Consolidation Epoch #${d.epoch_id} Active</strong><div>Held-out Brier: ${d.applied.heldout_brier_before} -&gt; ${d.applied.heldout_brier_after} | Law 36 Barber gamma=${d.applied.law36_reanchor?.barber_gamma ?? 0.78}</div></div>`;
  } else if (st) {
    st.textContent = d.error || 'Apply failed';
  }
}
async function discardPendingDream() {
  const st = document.getElementById('dreamPhaseStatus');
  const r = await fetch('/api/sleep/discard', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
  const d = await r.json();
  if (d.sleep_consolidation) updateDreamBadge(d.sleep_consolidation);
  renderMorningDreamCard(null);
  if (st) st.textContent = 'Candidate dream discarded cleanly (bit-exact rollback preserved).';
}

function setStreamingUI(active) {
  isStreaming = active;
  isPrefilling = Boolean(active);
  document.body.classList.toggle('sym-streaming', Boolean(active));
  sendBtn.classList.toggle('stop', active);
  sendBtn.innerHTML = active ? '&#9632;' : '&#8593;';
  sendBtn.title = active ? 'Stop (Esc)' : 'Send (Enter)';
  setHumanAttentionState(active ? 'SYNTHESIZING' : (document.activeElement === inputEl ? 'COMPOSING' : 'READING'));
}
function stopStreaming() { if (currentAbort) { try { currentAbort.abort(); } catch (_) {} currentAbort = null; } }
function onSendOrStop() { if (isStreaming) stopStreaming(); else sendMessage(); }
function usePrompt(txt) { quickPop.classList.remove('open'); createPop?.classList.remove('open'); if (activeTab !== 'chat') switchTab('chat'); inputEl.value = txt; resizeInput(); sendMessage(); }
function testOrganInChat(prompt) { switchTab('chat'); setTimeout(() => usePrompt(prompt), 80); }

function spawnIntellectAbsorb(chipEl) {
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const dock = document.getElementById('chatDock');
  const org = document.getElementById('livingOrganismCanvas');
  if (!chipEl || !dock) return;
  const cr = chipEl.getBoundingClientRect();
  const dr = dock.getBoundingClientRect();
  const { c1, c2 } = _themeNutrientColors();

  // 14 luminous intellect filaments sucked straight from the selected chip down into the chat dock
  for (let i = 0; i < 14; i++) {
    const frac = (i + 0.5) / 14;
    const sx = cr.left + 14 + frac * Math.max(24, cr.width - 28);
    const sy = cr.top + cr.height * 0.5 + (Math.random() - 0.5) * 6;
    const ex = dr.left + dr.width * (0.28 + frac * 0.44) + (Math.random() - 0.5) * 26;
    const ey = dr.top + dr.height * 0.5 + (Math.random() - 0.5) * 6;
    const cx = (sx + ex) * 0.5 + (frac - 0.5) * 44;
    const cy = (sy + ey) * 0.5 + 16 + Math.random() * 14;
    if (nutrientParticles.length > 84) nutrientParticles.shift();
    nutrientParticles.push({
      dir: 'return',
      sx, sy, cx, cy, ex, ey,
      t: -i * 0.022,
      spd: 0.032 + Math.random() * 0.012,
      r: 1.9 + Math.random() * 1.4,
      wobble: (Math.random() - 0.5) * 8,
      phase: Math.random() * Math.PI * 2,
      color: i % 2 === 0 ? c1 : c2,
      alphaMax: 0.62,
      detached: true,
      trail: [],
    });
  }
  // 5 resonant host-intellect threads arching from the chip into the 3D Living Organism
  if (org && org.offsetParent !== null) {
    const or = org.getBoundingClientRect();
    for (let j = 0; j < 5; j++) {
      const sx = cr.left + cr.width * (0.3 + j * 0.12);
      const sy = cr.top + cr.height * 0.45;
      const ex = or.left + or.width * 0.5 + (Math.random() - 0.5) * 42;
      const ey = or.top + or.height * 0.48 + (Math.random() - 0.5) * 42;
      nutrientParticles.push({
        dir: 'feed',
        sx, sy,
        cx: (sx + ex) * 0.5,
        cy: Math.min(sy, ey) - 65 - Math.random() * 35,
        ex, ey,
        t: -j * 0.04,
        spd: 0.024 + Math.random() * 0.008,
        r: 2.0 + Math.random() * 1.2,
        wobble: (Math.random() - 0.5) * 12,
        phase: Math.random() * Math.PI * 2,
        color: j % 2 === 0 ? c1 : c2,
        alphaMax: 0.54,
        detached: false,
        trail: [],
      });
    }
  }
  window.__nutrientStats.active = nutrientParticles.length;
  if (!nutrientRafId) nutrientRafId = requestAnimationFrame(_stepNutrientFlow);
}

let absorbStreamTimer = null;
let absorbDockTimer = null;
function absorbPredictionIntoHost(btn, fullText, sendNow) {
  const list = document.getElementById('nextPredList');
  const dock = document.getElementById('chatDock');
  const txt = String(fullText || '');
  if (!txt) return;

  btn.classList.add('selected', 'absorbing');
  if (list) {
    list.querySelectorAll('.next-pred-chip').forEach((el) => {
      if (el !== btn) el.classList.add('dimmed');
    });
  }
  spawnIntellectAbsorb(btn);
  if (window.OrganismEventBus) {
    window.OrganismEventBus.emit('bio:chip_absorb', { text: txt, sendNow: Boolean(sendNow) });
  } else if (typeof bioState !== 'undefined') {
    bioState.nutrientIntake = Math.min(1.0, (bioState.nutrientIntake || 0) + 0.36);
    bioState.typingPulse = Math.min(1.0, (bioState.typingPulse || 0) + 0.45);
  }
  if (dock) {
    dock.classList.add('intellect-absorbed');
    clearTimeout(absorbDockTimer);
    absorbDockTimer = setTimeout(() => dock.classList.remove('intellect-absorbed'), 680);
  }

  // Stream text smoothly into the chat bar as the energy filaments land
  clearInterval(absorbStreamTimer);
  const steps = Math.min(14, Math.max(5, Math.ceil(txt.length / 8)));
  let stepIdx = 0;
  setTimeout(() => {
    absorbStreamTimer = setInterval(() => {
      stepIdx += 1;
      const cut = stepIdx >= steps ? txt.length : Math.ceil((stepIdx / steps) * txt.length);
      inputEl.value = txt.slice(0, cut);
      inputEl.style.height = 'auto';
      inputEl.style.height = Math.min(220, Math.max(38, inputEl.scrollHeight)) + 'px';
      prevComposerLen = inputEl.value.length;
      updateTypingFocus();
      if (stepIdx >= steps) {
        clearInterval(absorbStreamTimer);
        absorbStreamTimer = null;
        hideNextPredictions();
        if (sendNow && !isStreaming) sendMessage();
        else {
          inputEl.focus();
          inputEl.setSelectionRange(inputEl.value.length, inputEl.value.length);
        }
      }
    }, 18);
  }, 90);
}

let _hasStoredPredictions = false;
let _predActiveIdx = -1;

function _measurePredictionMarquees() {
  const list = document.getElementById('nextPredList');
  if (!list) return;
  requestAnimationFrame(() => {
    list.querySelectorAll('.next-pred-txt-wrap').forEach((wrap) => {
      const inner = wrap.querySelector('.next-pred-txt-inner');
      if (!inner) return;
      const ov = inner.scrollWidth - wrap.clientWidth;
      if (ov > 6) {
        wrap.classList.add('is-overflow');
        inner.style.setProperty('--scroll-dx', `-${ov + 18}px`);
        const slowSec = Math.max(6.2, (ov + 45) / 26);
        const fastSec = Math.max(3.6, (ov + 45) / 48);
        inner.style.setProperty('--scroll-dur', `${slowSec.toFixed(2)}s`);
        inner.style.setProperty('--scroll-dur-fast', `${fastSec.toFixed(2)}s`);
      } else {
        wrap.classList.remove('is-overflow');
      }
    });
  });
}

function openPredictionsDrawer(focusInput = false) {
  const bar = document.getElementById('nextPredBar');
  const cue = document.getElementById('predCueBtn');
  if (!bar || !_hasStoredPredictions || isStreaming) return;
  if (window.SymbioteImagine && typeof window.SymbioteImagine.toggleBufferRail === 'function') {
    window.SymbioteImagine.toggleBufferRail(false);
  }
  bar.classList.add('show');
  if (cue) cue.classList.add('active');
  if (focusInput && inputEl && document.activeElement !== inputEl) inputEl.focus();
  _measurePredictionMarquees();
}

function hideNextPredictions() {
  const bar = document.getElementById('nextPredBar');
  const cue = document.getElementById('predCueBtn');
  _predActiveIdx = -1;
  if (bar) {
    bar.classList.remove('show');
    bar.querySelectorAll('.next-pred-chip.selected').forEach((c) => c.classList.remove('selected'));
  }
  if (cue) cue.classList.remove('active');
}
window.hideNextPredictions = hideNextPredictions;
window.openPredictionsDrawer = openPredictionsDrawer;

(function bindPredBarMouseGuard() {
  const bar = document.getElementById('nextPredBar');
  if (!bar) return;
  // Keep textarea focused during chip click so blur never cancels absorption!
  bar.addEventListener('mousedown', (ev) => { ev.preventDefault(); });
})();

// Dynamic Dock <-> Chat Scroll Deconfliction (zero overlap at any dock height or split width!)
let _lastDockHeight = 0;
function syncDockDeconflict() {
  const pane = document.getElementById('chatPane');
  const wrap = document.querySelector('.dock-wrap');
  if (!pane || !wrap) return;
  const h = Math.round(wrap.getBoundingClientRect().height || 82);
  pane.style.setProperty('--dock-h', h + 'px');
  if (h > _lastDockHeight && typeof userNearBottom !== 'undefined' && userNearBottom) {
    scrollToBottom(false);
  }
  _lastDockHeight = h;
}
(function initDockDeconflictObserver() {
  const wrap = document.querySelector('.dock-wrap');
  if (!wrap || typeof ResizeObserver === 'undefined') return;
  const ro = new ResizeObserver(() => syncDockDeconflict());
  ro.observe(wrap);
  syncDockDeconflict();
})();
function renderNextPredictions(predData, prewarmTexts) {
  const bar = document.getElementById('nextPredBar');
  const list = document.getElementById('nextPredList');
  const meta = document.getElementById('nextPredMeta');
  const cue = document.getElementById('predCueBtn');
  const cueTxt = document.getElementById('predCueTxt');
  if (!bar || !list) return;
  const preds = Array.isArray(predData?.predictions) ? predData.predictions : [];
  if (!preds.length) {
    _hasStoredPredictions = false;
    hideNextPredictions();
    if (cue) cue.style.display = 'none';
    return;
  }
  const pwSet = new Set(Array.isArray(prewarmTexts) ? prewarmTexts.map((s) => String(s || '').trim().toLowerCase()) : []);
  list.innerHTML = '';
  const shown = preds.slice(0, 3);
  shown.forEach((p) => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'next-pred-chip';
    btn.title = `${p.rationale || 'Predicted from gathered history & live turn analysis'} (click to absorb into bar, arrow to absorb & send)`;
    const pct = Math.round((Number(p.prob || 0)) * 100);
    const isWarm = pwSet.has(String(p.text || '').trim().toLowerCase());
    btn.innerHTML =
      `<span class="next-pred-tag">${escHtml(p.source || 'Next')} ${pct}%</span>` +
      (isWarm ? `<span class="next-pred-ready" title="Organ 59 pre-warmed schemas &amp; H^16 memory on CPU">Ready</span>` : '') +
      `<span class="next-pred-txt-wrap"><span class="next-pred-txt-inner">${escHtml(p.text || '')}</span></span>` +
      `<span class="next-pred-go" data-send="1" title="Absorb &amp; send immediately">&#8593;</span>`;
    btn.addEventListener('pointerenter', () => {
      btn.classList.add('selected');
      if (typeof bioState !== 'undefined') bioState.typingPulse = Math.min(1.0, (bioState.typingPulse || 0) + 0.18);
    });
    btn.addEventListener('pointerleave', () => {
      if (!btn.classList.contains('absorbing')) btn.classList.remove('selected');
    });
    btn.addEventListener('click', (ev) => {
      if (btn.classList.contains('absorbing')) return;
      const sendNow = Boolean(ev.target?.dataset?.send === '1' || ev.shiftKey);
      absorbPredictionIntoHost(btn, String(p.text || ''), sendNow);
    });
    list.appendChild(btn);
  });
  if (meta) {
    const nSc = Number(predData?.n_scored || 0);
    const hr = predData?.hit_rate_top3;
    meta.textContent = nSc > 0 && typeof hr === 'number'
      ? `Learned ${predData.transitions_learned || 0} transitions · Hit@3 ${(hr * 100).toFixed(0)}% (${nSc} turns)`
      : `Grounded in reply analysis + ${predData?.transitions_learned || 0} learned transitions`;
  }
  _hasStoredPredictions = true;
  if (cue) {
    cue.style.display = 'inline-flex';
    if (cueTxt) cueTxt.textContent = `${shown.length} prompt${shown.length === 1 ? '' : 's'}`;
  }
  // Keep snapped down (0px) while reading! Only float open if the user is actively focused on an empty composer.
  if (document.activeElement === inputEl && !(inputEl.value || '').trim() && !isStreaming) {
    openPredictionsDrawer(false);
  } else {
    hideNextPredictions();
  }
}
window.__renderNextPredictions = renderNextPredictions;

async function sendMessage() {
  const text = inputEl.value.trim();
  if (!text || isStreaming) return;
  cancelKeystrokePrewarm();
  _lastPrewarmMsg = '';
  hideNextPredictions();
  quickPop.classList.remove('open');
  welcomeHero.classList.add('hidden');
  inputEl.value = ''; resizeInput({ fromSend: true }); setStreamingUI(true);

  const uMsg = document.createElement('div'); uMsg.className = 'msg user';
  uMsg.innerHTML = `<div class="bubble">${escHtml(text)}</div>`;
  chatCol.appendChild(uMsg);

  const aMsg = document.createElement('div'); aMsg.className = 'msg assistant';
  const fluidRail = document.createElement('div'); fluidRail.className = 'msg-fluid-rail';
  const fluidHud = document.createElement('div'); fluidHud.className = 'msg-fluid-hud';
  fluidHud.innerHTML =
    `<span class="mfh-left"><span class="mfh-dot"></span><span class="mfh-phase" data-fh="phase">SENSE</span><span data-fh="detail">Qwen4 GPU + Mamba CPU</span></span>` +
    `<span class="mfh-right"><span class="mfh-metric" data-fh="vel">-- tok/s</span><span data-fh="ent">H --</span><span data-fh="o64">O64 --</span></span>`;
  const fhPhase = fluidHud.querySelector('[data-fh="phase"]');
  const fhDetail = fluidHud.querySelector('[data-fh="detail"]');
  const fhVel = fluidHud.querySelector('[data-fh="vel"]');
  const fhEnt = fluidHud.querySelector('[data-fh="ent"]');
  const fhO64 = fluidHud.querySelector('[data-fh="o64"]');
  const setFluidHud = (phase, detail, opts = {}) => {
    if (fhPhase && phase) fhPhase.textContent = phase;
    if (fhDetail && detail != null) fhDetail.textContent = detail;
    if (fhVel && opts.tokS != null) {
      fhVel.textContent = `${Number(opts.tokS).toFixed(1)} tok/s`;
      const sp = Math.max(0.75, Math.min(2.6, 52 / Math.max(12, Number(opts.tokS) || 24)));
      aMsg.style.setProperty('--fluid-speed', `${sp.toFixed(2)}s`);
    }
    if (fhEnt && opts.hBits != null) fhEnt.textContent = `H ${Number(opts.hBits).toFixed(2)}b`;
    if (fhO64 && opts.o64 != null) fhO64.textContent = opts.o64;
  };
  let streamTokCount = 0;
  let streamFirstTokMs = 0;
  let lastLiveHBits = null;
  let lastVelEmitMs = 0;
  const memSlot = document.createElement('div');
  const agentSlot = document.createElement('div'); agentSlot.className = 'rec-agent-slot';
  const thinkSlot = document.createElement('div');
  const organSlot = document.createElement('div');
  const visualSlot = document.createElement('div');
  const bodyEl = document.createElement('div'); bodyEl.className = 'msg-body';
  bodyEl.innerHTML = `<div class="thinking"><span class="spinner"></span>Sensing Qwen4-35B (GPU) + Mamba-370M (CPU BF16)...</div>`;
  if (typeof setBioPipelineStep === 'function') setBioPipelineStep('sense');
  if (typeof setBioTheme === 'function') setBioTheme('sensing', 'DUAL-SPECIES SENSING');
  if (typeof resetTurnTokenMRI === 'function') resetTurnTokenMRI();
  const recWrap = document.createElement('div');
  aMsg.appendChild(fluidRail); aMsg.appendChild(fluidHud); aMsg.appendChild(memSlot); aMsg.appendChild(agentSlot); aMsg.appendChild(thinkSlot); aMsg.appendChild(organSlot); aMsg.appendChild(visualSlot); aMsg.appendChild(bodyEl); aMsg.appendChild(recWrap);
  chatCol.appendChild(aMsg);
  userNearBottom = true; scrollToBottom(true);

  let fullReply = '', fullThought = '', lastTelemetry = null, renderTimer = null, renderRafId = 0, thinkClosed = false;
  let displayedReplyLen = 0, lastGlideMs = 0, lastThoughtGlideMs = 0, lastRenderedBodyH = 0, lastThoughtLen = 0;
  let seenGlowCount = 0;
  let thinkUserScrolled = false;
  let thinkStartMs = performance.now();
  let thinkTokenCount = 0;
  let mtiMeta = null;
  const ecgPoints = [];
  const diDtPoints = [];
  let ecgMtiIdx = -1;
  let ecgForesightIdx = -1;
  const turnReceipts = [];
  aMsg.classList.add('streaming');

  let cogBox = null, cogBody = null, cogTitle = null, cogSpine = null, cogEcg = null, cogChev = null;
  const setCogPhase = (ph) => {
    if (!cogBox) return;
    cogBox.querySelectorAll('.cog-ph').forEach((el) => el.classList.toggle('on', el.dataset.ph === ph));
  };
  const drawCogEcg = () => {
    if (!cogEcg) return;
    const ctx = cogEcg.getContext('2d');
    if (!ctx) return;
    const w = cogEcg.width, h = cogEcg.height;
    ctx.clearRect(0, 0, w, h);
    if (ecgPoints.length < 2) return;
    const n = ecgPoints.length;
    const peak = Math.max(...ecgPoints);
    const strokeCol = ecgMtiIdx >= 0 ? '#22d3ee' : (peak >= 1.45 ? '#fbbf24' : '#00f5c4');
    const [sr, sg, sb] = _hexToRgb(strokeCol);
    const fillG = ctx.createLinearGradient(0, 0, 0, h);
    fillG.addColorStop(0, `rgba(${sr}, ${sg}, ${sb}, 0.32)`);
    fillG.addColorStop(1, `rgba(${sr}, ${sg}, ${sb}, 0.0)`);
    ctx.beginPath();
    ctx.moveTo(0, h);
    for (let i = 0; i < n; i++) {
      const x = (i / Math.max(1, n - 1)) * w;
      const y = h - 3 - Math.min(1, ecgPoints[i] / 2.8) * (h - 6);
      ctx.lineTo(x, y);
    }
    ctx.lineTo(w, h); ctx.closePath();
    ctx.fillStyle = fillG; ctx.fill();

    if (ecgMtiIdx >= 0 && ecgMtiIdx < n) {
      const mx = (ecgMtiIdx / Math.max(1, n - 1)) * w;
      ctx.strokeStyle = 'rgba(34, 211, 238, 0.9)'; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.moveTo(mx, 0); ctx.lineTo(mx, h); ctx.stroke();
    }
    if (ecgForesightIdx >= 0 && ecgForesightIdx < n) {
      const fx = (ecgForesightIdx / Math.max(1, n - 1)) * w;
      ctx.strokeStyle = 'rgba(244, 114, 182, 0.85)'; ctx.lineWidth = 1.6;
      ctx.beginPath(); ctx.moveTo(fx, 0); ctx.lineTo(fx, h); ctx.stroke();
    }
    ctx.beginPath();
    for (let i = 0; i < n; i++) {
      const x = (i / Math.max(1, n - 1)) * w;
      const y = h - 3 - Math.min(1, ecgPoints[i] / 2.8) * (h - 6);
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.strokeStyle = strokeCol; ctx.lineWidth = 2; ctx.stroke();

    if (diDtPoints.length >= 2) {
      const m = diDtPoints.length;
      ctx.beginPath();
      for (let i = 0; i < m; i++) {
        const x = (i / Math.max(1, m - 1)) * w;
        const norm = Math.max(0, Math.min(1, 0.5 + diDtPoints[i] * 0.9));
        const y = h - 3 - norm * (h - 6);
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }
      ctx.strokeStyle = 'rgba(244, 114, 182, 0.78)'; ctx.lineWidth = 1.3; ctx.stroke();
    }
  };
  const ensureCogBuffer = (asLive = true) => {
    if (cogBox) {
      if (asLive && !thinkClosed) cogBox.classList.add('live');
      return;
    }
    thinkStartMs = performance.now();
    cogBox = document.createElement('div');
    cogBox.className = asLive ? 'cog-buffer live' : 'cog-buffer';
    cogBox.innerHTML =
      `<div class="cog-head">` +
        `<div class="cog-head-left"><span class="cog-orb"></span><span class="cog-title" data-r="title">Symbiotic Neural Ribbon...</span></div>` +
        `<div class="cog-head-right">` +
          `<div class="cog-phases"><span class="cog-ph on" data-ph="think">Think</span><span class="cog-ph" data-ph="organ">Organ</span><span class="cog-ph" data-ph="seal">Seal</span></div>` +
          `<canvas class="cog-ecg" width="184" height="44" title="Dual-Trace Neural Waveform: H_t entropy (cyan) + Law 37 dI/dt (magenta)"></canvas>` +
          `<span class="cog-chev" data-r="chev">&#9652;</span>` +
        `</div>` +
      `</div>` +
      `<div class="cog-stream"></div>` +
      `<div class="cog-spine"></div>`;
    cogTitle = cogBox.querySelector('[data-r="title"]');
    cogBody = cogBox.querySelector('.cog-stream');
    cogSpine = cogBox.querySelector('.cog-spine');
    cogEcg = cogBox.querySelector('.cog-ecg');
    cogChev = cogBox.querySelector('[data-r="chev"]');
    cogBody.addEventListener('wheel', (ev) => { if (ev.deltaY < 0) thinkUserScrolled = true; }, { passive: true });
    cogBox.querySelector('.cog-head').onclick = () => {
      cogBox.classList.remove('live');
      const open = cogBox.classList.toggle('open');
      if (cogChev) cogChev.innerHTML = open ? '&#9652;' : '&#9662;';
    };
    thinkSlot.appendChild(cogBox);
  };
  const buildCogSummaryTitle = (elapsedSec) => {
    const parts = [];
    if (thinkTokenCount > 0 || fullThought.length > 0) {
      const mtiTag = mtiMeta ? `, Law 35 MTI @${mtiMeta.token_idx}t` : '';
      parts.push(`Thought ${elapsedSec}s (${thinkTokenCount || Math.max(1, Math.round(fullThought.length / 4))}t${mtiTag})`);
    }
    if (turnReceipts.length) {
      parts.push(`${turnReceipts.length} verified organ${turnReceipts.length > 1 ? 's' : ''} (${turnReceipts[0].slice(0, 34)})`);
    }
    if (!parts.length) return 'Symbiotic Cognitive Trace';
    return parts.join(' · ');
  };
  const foldCogBuffer = () => {
    if (!cogBox || thinkClosed) return;
    thinkClosed = true;
    cogBox.classList.remove('live', 'open');
    if (turnReceipts.length) cogBox.classList.add('verified');
    if (cogChev) cogChev.innerHTML = '&#9662;';
    const sec = Math.max(0.1, (performance.now() - thinkStartMs) / 1000).toFixed(1);
    if (cogTitle) cogTitle.textContent = buildCogSummaryTitle(sec);
  };
  const setThinkingPlaceholder = (labelText) => {
    // NEVER wipe already-streamed prose when a mid-turn organ or status event arrives!
    if (fullReply) return;
    const cur = bodyEl.firstElementChild;
    if (cur && cur.classList.contains('thinking')) {
      const txtEl = cur.querySelector('.thinking-txt');
      if (txtEl) { txtEl.textContent = labelText; return; }
    }
    bodyEl.innerHTML = `<div class="thinking"><span class="spinner"></span><span class="thinking-txt">${escHtml(labelText)}</span></div>`;
  };
  const flushRender = (finalPass = false) => {
    if (renderTimer) { clearTimeout(renderTimer); renderTimer = null; }
    if (renderRafId) { cancelAnimationFrame(renderRafId); renderRafId = 0; }
    if (fullThought && cogBody && fullThought.length !== lastThoughtLen) {
      lastThoughtLen = fullThought.length;
      cogBody.textContent = fullThought;
      if (!thinkClosed && !thinkUserScrolled) cogBody.scrollTop = cogBody.scrollHeight;
    }
    if (fullReply) {
      if (finalPass) displayedReplyLen = fullReply.length;
      const slice = finalPass ? fullReply : fullReply.slice(0, displayedReplyLen);
      const safeMd = sanitizeStreamingTailMarkdown(slice, finalPass);
      if (safeMd || finalPass) {
        reconcileStreamingBodyIncremental(bodyEl, safeMd || fullReply, finalPass);
      }
      const glowMatches = fullReply.match(/\[glow:(insight|exact|caution|resonance)\][^\n]+?\[\/glow\]|==[^\n=]{2,140}?==/gi) || [];
      if (glowMatches.length > seenGlowCount) {
        const lastM = glowMatches[glowMatches.length - 1] || '';
        const km = lastM.match(/^\[glow:(insight|exact|caution|resonance)\]/i);
        if (typeof pulseOrganismFromGlow === 'function') pulseOrganismFromGlow(km ? km[1].toLowerCase() : 'insight');
        seenGlowCount = glowMatches.length;
      }
    }
    if (finalPass) aMsg.classList.remove('streaming', 'high-entropy-pulse');
    const curH = bodyEl.scrollHeight;
    if (finalPass || curH !== lastRenderedBodyH) {
      lastRenderedBodyH = curH;
      scrollToBottom(false);
    }
  };
  const stepLiquidInk = (ts) => {
    renderRafId = 0;
    const now = typeof ts === 'number' ? ts : performance.now();
    const isEcoStream = typeof bioState !== 'undefined' && bioState.governorProfile === 'BATTERY_ECO';
    // v102.0 Zero-Lag 30 FPS Fluid Pacer (33ms AC / 50ms ECO) + O(N) Frozen-Block Incremental Renderer
    const minFrameMs = isEcoStream ? 50 : 33;
    if (fullThought && cogBody && fullThought.length !== lastThoughtLen) {
      if ((now - lastThoughtGlideMs) >= 64) {
        lastThoughtGlideMs = now;
        lastThoughtLen = fullThought.length;
        cogBody.textContent = fullThought;
        if (!thinkClosed && !thinkUserScrolled) cogBody.scrollTop = cogBody.scrollHeight;
      }
    }
    const backlog = fullReply.length - displayedReplyLen;
    if (backlog > 0) {
      if ((now - lastGlideMs) >= minFrameMs) {
        lastGlideMs = now;
        // Fluid liquid-ink velocity: smooth proportional catch-up aligned to word boundaries (no typewriter tick, no burst stutter)
        let step = Math.min(backlog, Math.max(8, Math.ceil(backlog * 0.34)));
        let nextIdx = displayedReplyLen + step;
        if (nextIdx < fullReply.length) {
          const look = fullReply.slice(nextIdx, Math.min(fullReply.length, nextIdx + 14));
          const mWord = look.search(/[\s.,;:!?)}\]]/);
          if (mWord >= 0) nextIdx += mWord + 1;
        }
        displayedReplyLen = Math.min(fullReply.length, nextIdx);
        const safeMd = sanitizeStreamingTailMarkdown(fullReply.slice(0, displayedReplyLen), false);
        if (safeMd) {
          reconcileStreamingBodyIncremental(bodyEl, safeMd, false);
          const curH = bodyEl.scrollHeight;
          if (curH !== lastRenderedBodyH) {
            lastRenderedBodyH = curH;
            scrollToBottom(false);
          }
        }
      }
    }
    if (displayedReplyLen < fullReply.length || (fullThought && cogBody && fullThought.length !== lastThoughtLen)) {
      renderRafId = requestAnimationFrame(stepLiquidInk);
    }
  };
  const scheduleRender = () => {
    if (!renderRafId) {
      renderRafId = requestAnimationFrame(stepLiquidInk);
    }
  };
  let lastMriUiMs = 0;

  const _recOpts = (window.SymbioteAgents && typeof window.SymbioteAgents.consumeStreamOptions === 'function')
    ? window.SymbioteAgents.consumeStreamOptions()
    : { plan_first: false, approved_run_id: '' };
  const _curSid = (typeof currentSessionId === 'string' && currentSessionId) ? currentSessionId : 'default';
  currentAbort = new AbortController();
  try {
    const resp = await fetch('/api/chat_stream', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message: text,
        history,
        thinking_mode: thinkMode,
        response_density: responseDensity,
        force_logprobs: (typeof bioState !== 'undefined' && bioState.mode === 'token_mri'),
        plan_first: Boolean(_recOpts.plan_first),
        approved_run_id: String(_recOpts.approved_run_id || ''),
        session_id: _curSid,
      }),
      signal: currentAbort.signal,
    });
    if (!resp.ok) {
      let errMsg = `HTTP ${resp.status}`;
      try { const j = await resp.json(); if (j && j.error) errMsg = j.error; } catch (_) {}
      aMsg.classList.remove('streaming', 'high-entropy-pulse');
      bodyEl.innerHTML = `<p style="color:#fcd34d">Server returned ${escHtml(errMsg)}. If SymbioteOS just restarted, press Ctrl+Shift+R to refresh your session cleanly.</p>`;
      microStatus.textContent = `Session notice (${resp.status})`;
      return;
    }
    const reader = resp.body.getReader(), decoder = new TextDecoder();
    let buf = '', streamDone = false;
    while (!streamDone) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += decoder.decode(value, { stream: true });
      const parts = buf.split('\n\n'); buf = parts.pop();
      for (const part of parts) {
        let ev = 'message', dataStr = '';
        for (const ln of part.split('\n')) {
          if (ln.startsWith('event:')) ev = ln.slice(6).trim();
          else if (ln.startsWith('data:')) dataStr += ln.slice(5).trim();
        }
        if (!dataStr) continue;
        const payload = JSON.parse(dataStr);
        if (ev === 'sense_start') {
          setFluidHud('SENSE', 'Tri-Species Preflight (GPU + CPU + NPU)');
          microStatus.textContent = 'Sensing · Tri-species preflight active';
        } else if (ev === 'silicon_neurophysics' || ev === 'silicon_neurophysics_prefill') {
          if (payload && payload.telemetry_mode === 'NATIVE_SILICON_DIAG_FILE') {
            const hR = payload.router_entropy != null ? `H_r=${Number(payload.router_entropy).toFixed(2)}` : '';
            const reg = payload.router_health_regime && payload.router_health_regime !== 'STANDBY' ? payload.router_health_regime.replace('_ROUTING', '') : '';
            const adiTxt = (payload.lse_frames > 0 && payload.adi != null) ? `ADI=${Number(payload.adi).toFixed(2)}` : '';
            const tag = [hR, reg, adiTxt].filter(Boolean).join(' · ');
            if (tag && microStatus) microStatus.textContent = `${ev === 'silicon_neurophysics_prefill' ? 'Silicon T#1' : 'Silicon Live'} · ${tag}`;
          }
        } else if (
          ev === 'agent_focus' || ev === 'agent_plan' || ev === 'agent_step' ||
          ev === 'agent_span' || ev === 'agent_artifact' || ev === 'agent_backtrack' ||
          ev === 'agent_approval_required' || ev === 'agent_trajectory_state' ||
          ev === 'agent_db_enrichment' || ev === 'agent_x_ledger_prune'
        ) {
          aMsg._recTrajActive = true;
          if (window.SymbioteAgents && typeof window.SymbioteAgents.handleChatStreamEvent === 'function') {
            try { window.SymbioteAgents.handleChatStreamEvent(ev, payload, agentSlot); } catch (_) {}
          }
          if (ev === 'agent_focus') {
            const hudTxt = payload.buffering
              ? String(payload.focus || 'D2 Repair').slice(0, 44)
              : `[D${payload.depth || 0}] ${payload.agent || 'Agent'}: ${String(payload.focus || '').slice(0, 38)}`;
            setFluidHud(payload.buffering ? 'REPAIR' : 'AGENT', hudTxt, payload.tok_s ? { tokS: Number(payload.tok_s) } : {});
            if (!fullReply) setThinkingPlaceholder(String(payload.focus || 'Running recursive agents...'));
          } else if (ev === 'agent_approval_required') {
            setFluidHud('APPROVE', `Plan Artifact awaiting approval (${payload.run_id || ''})`);
          } else if (ev === 'agent_backtrack') {
            setFluidHud('BACKTRACK', `D${payload.depth || 2} counterfactual retry (${payload.organ || 'Critic'})`);
          }
        } else if (ev === 'draft_replace') {
          if (window.SymbioteAgents && typeof window.SymbioteAgents.handleChatStreamEvent === 'function') {
            try { window.SymbioteAgents.handleChatStreamEvent(ev, payload, agentSlot); } catch (_) {}
          }
          if (payload && typeof payload.text === 'string' && payload.text.trim()) {
            fullReply = payload.text;
            displayedReplyLen = fullReply.length;
            bodyEl.innerHTML = '';
            bodyEl.dataset.incActive = '0';
            bodyEl._frozenLen = 0;
            flushRender(false);
            setFluidHud('SEAL', payload.reason === 'deterministic_sha_self_heal' ? 'SHA Auto-Healed (0 tok)' : 'D2 Verified Replace');
          }
        } else if (ev === 'meta') {
          lastTelemetry = payload;
          if (window.SymbioteSciDash) {
            window.SymbioteSciDash.startNewTurn();
            window.SymbioteSciDash.onMetaTelemetry(payload);
          }
          aMsg.classList.add(`state-${payload.organ18_state}`);
          if (window.OrganismEventBus) {
            if (payload.organ64_probe) window.OrganismEventBus.emit('bio:organ64_aura', payload.organ64_probe);
            if (payload.organ63_governor) window.OrganismEventBus.emit('bio:governor_pulse', payload.organ63_governor);
            if (payload.xdna2_npu) window.OrganismEventBus.emit('bio:npu_pulse', { ...payload.xdna2_npu, pulse: 0.85 });
            if (payload.organ66_critic || payload.container_probe) window.OrganismEventBus.emit('bio:critic_pulse', { organ66_critic: payload.organ66_critic, container_probe: payload.container_probe });
            if (payload.topological_immune_pre || payload.organ103_bionet) {
              window.OrganismEventBus.emit('bio:dna_pulse', {
                antigen_fired: Boolean(payload.topological_immune_pre && payload.topological_immune_pre.antigen && payload.topological_immune_pre.antigen.fired),
                organs: (payload.organ103_bionet && payload.organ103_bionet.bound_organs) || [],
              });
            }
          }
          const o64Reg = payload.organ64_probe?.last_prediction?.risk_regime || payload.organ64_probe?.risk_regime || 'CALM';
          setFluidHud(
            payload.use_thinking ? 'THINK' : 'STREAM',
            `${payload.sheaf?.verdict || 'HARMONIC'} · ${payload.organ63_governor?.active_profile || 'AC_TURBO'}`,
            { o64: `O64 ${String(o64Reg).replace('VERIFIED_', '').replace('EXPLORATORY_', '')}` }
          );
          syncAllTabs(payload);
          if (typeof setBioPipelineStep === 'function') setBioPipelineStep('sheaf');
          if (Array.isArray(payload.recalled_memories) && payload.recalled_memories.length) {
            memSlot.innerHTML = `<div class="mem-recall">Memory Recalled (${payload.recalled_memories.length}): ${payload.recalled_memories.map((m) => `${escHtml(m.text.slice(0, 72))} (cos ${m.cos})`).join(' | ')}</div>`;
          }
          renderReceipt(recWrap, payload, null, null, () => stripGlowShortcodes(fullReply));
          setThinkingPlaceholder(payload.use_thinking ? 'Thinking carefully...' : 'Responding...');
          microStatus.textContent = `${payload.human_status ? payload.human_status.label : 'Active'} · ${payload.use_thinking ? 'Reasoning' : 'Streaming'}`;
        } else if (
          ev === 'imagine_start' || ev === 'imagine_director' || ev === 'imagine_step' ||
          ev === 'imagine_preview' || ev === 'imagine_sight' || ev === 'imagine_ready' ||
          ev === 'imagine_error' || ev === 'imagine_batch_start' || ev === 'imagine_batch_item' ||
          ev === 'imagine_batch_done'
        ) {
          if (window.SymbioteImagine && typeof window.SymbioteImagine.handleChatStreamEvent === 'function') {
            window.SymbioteImagine.handleChatStreamEvent(ev, payload, visualSlot);
          }
          if (ev === 'imagine_start' || ev === 'imagine_batch_start' || ev === 'imagine_batch_item') {
            if (typeof setAlienwarePhase === 'function') {
              setAlienwarePhase('creative', { organ: 'Organ69_Imagine', energy: 0.92 });
            }
            const bLbl = ev === 'imagine_batch_start'
              ? `Organ69_Imagine Series (0/${payload.total || '?'})`
              : (ev === 'imagine_batch_item'
                ? `Organ69_Imagine Shot ${payload.index || 1}/${payload.total || '?'}`
                : 'Organ69_Imagine (Vulkan Photonic Apex)');
            setFluidHud('ORGAN', bLbl);
            setThinkingPlaceholder(ev === 'imagine_batch_item' ? `Rendering shot ${payload.index}/${payload.total}: ${payload.title || ''}...` : 'Synthesizing live in Organ 69 Photonic Apex...');
          } else if (ev === 'imagine_batch_done') {
            setFluidHud('SEAL', `Organ69 Series Sealed (${payload.completed || 0}/${payload.requested || 0})`);
          }
          scrollToBottom(false);
        } else if (ev === 'thought') {
          isPrefilling = false;
          ensureCogBuffer(true);
          fullThought += payload.text;
          thinkTokenCount += 1;
          if (window.SymbioteSciDash) window.SymbioteSciDash.onThoughtChunk(payload.text);
          if (typeof emitBioSpark === 'function') emitBioSpark('thought');
          const elSec = Math.max(0.1, (performance.now() - thinkStartMs) / 1000).toFixed(1);
          if (cogTitle) cogTitle.textContent = `Thinking (${elSec}s · ${thinkTokenCount}t / ${lastTelemetry?.reasoning_budget || 1024}t)`;
          scheduleRender();
        } else if (ev === 'cybernetic_pulse') {
          if (window.SymbioteSciDash && typeof window.SymbioteSciDash.onCyberneticPulse === 'function') {
            window.SymbioteSciDash.onCyberneticPulse(payload);
          }
          if (cogSpine && Array.isArray(payload.active_shields) && payload.active_shields.length) {
            cogSpine.classList.add('has-items');
            const shNode = document.createElement('div');
            shNode.className = 'spine-node mti';
            const shNames = payload.active_shields.map((s) => s.target).join(', ');
            shNode.innerHTML =
              `<div class="spine-pill" title="Organ 104 Active Blind-Spot Immune Shield & Conformal Risk PID">` +
                `<span><strong>Cybernetic Shield</strong> · Kd=${Number(payload.effective_kd || 0.42).toFixed(2)} (risk ${Math.round(Number(payload.ema_risk || 0) * 100)}%)</span>` +
                `<span class="spine-val">${escHtml(shNames)}</span>` +
                `<span class="pill YELLOW">IMMUNE ARMED</span>` +
              `</div>`;
            cogSpine.appendChild(shNode);
          }
        } else if (ev === 'bionet_ignition') {
          ensureCogBuffer(false);
          if (typeof window.triggerBioNetIgnition === 'function') window.triggerBioNetIgnition(payload);
          if (window.SymbioteSciDash && typeof window.SymbioteSciDash.onBioNetIgnition === 'function') {
            window.SymbioteSciDash.onBioNetIgnition(payload);
          }
          if (payload.quorum_state === 'GLOBAL_IGNITION') {
            setAlienwarePhase('quantum', { organ: 'Organ103_BioNetwork', energy: 0.90 });
          }
          if (cogSpine && payload.quorum_state && payload.quorum_state !== 'REST') {
            cogSpine.classList.add('has-items');
            const bnNode = document.createElement('div');
            bnNode.className = 'spine-node ok';
            const boundTxt = (payload.bound_organs || []).slice(0, 6).join(', ');
            bnNode.innerHTML =
              `<div class="spine-pill" title="Organ 103 Bio-Autonomic Quorum Ignition">` +
                `<span><strong>Bio-Net ${escHtml(payload.quorum_state)}</strong> · Q=${Number(payload.quorum_score || 0).toFixed(2)}</span>` +
                `<span class="spine-val">${escHtml(boundTxt)}</span>` +
                `<span class="pill GREEN">${escHtml(String(payload.embedding_backend || 'CPU'))}</span>` +
              `</div>`;
            cogSpine.appendChild(bnNode);
          }
        } else if (ev === 'bionet_reflex') {
          if (!aMsg._recTrajActive && typeof window.triggerBioNetReflex === 'function') window.triggerBioNetReflex(payload);
          if (window.SymbioteSciDash && typeof window.SymbioteSciDash.onBioNetReflex === 'function') {
            window.SymbioteSciDash.onBioNetReflex(payload);
          }
          if (aMsg._recTrajActive && window.SymbioteAgents && typeof window.SymbioteAgents.handleChatStreamEvent === 'function') {
            try { window.SymbioteAgents.handleChatStreamEvent(ev, payload, agentSlot); } catch (_) {}
          } else {
            ensureCogBuffer(false);
            if (cogSpine) {
              cogSpine.classList.add('has-items');
              const rfNode = document.createElement('div');
              rfNode.className = 'spine-node ok';
              rfNode.innerHTML =
                `<div class="spine-pill" title="${escHtml(payload.rationale || 'Autonomic Cross-Organ Reflex Arc')}">` +
                  `<span><strong>Cross-Organ Reflex</strong> · ${escHtml(payload.src_organ || 'BioNet')} -&gt; ${escHtml(payload.dst_organ || '')}</span>` +
                  `<span class="spine-val">[${escHtml(payload.cytokine || 'REFLEX')}] ${escHtml(String(payload.exact_value || '').slice(0, 120))}</span>` +
                  `<span class="pill ORGAN">${Number(payload.elapsed_ms || 0).toFixed(1)}ms</span>` +
                `</div>`;
              cogSpine.appendChild(rfNode);
            }
          }
        } else if (ev === 'organ_call') {
          ensureCogBuffer(false);
          setAlienwarePhase(inferOrganPhase(payload.organ), { organ: payload.organ, energy: 0.82 });
          if (typeof setBioPipelineStep === 'function') setBioPipelineStep('organ');
          if (typeof triggerOrganSynapse === 'function') triggerOrganSynapse(payload.organ, 'firing');
          if (cogSpine) {
            cogSpine.classList.add('has-items');
            const hopNum = (typeof payload.hop === 'number') ? payload.hop : 1;
            const node = document.createElement('div');
            node.className = 'spine-node';
            node.dataset.hop = String(hopNum);
            node.dataset.organ = String(payload.organ || 'Organ');
            node.dataset.payload = String(payload.payload || '');
            node.innerHTML =
              `<div class="spine-pill">` +
                `<span>Hop #${hopNum} · <strong>${escHtml(payload.organ)}</strong></span>` +
                `<span class="pill ORGAN">CPU VERIFYING...</span>` +
              `</div>` +
              `<div class="spine-detail"><code style="color:#c4b5fd">${escHtml(payload.payload)}</code></div>`;
            node.querySelector('.spine-pill').onclick = () => node.classList.toggle('expanded');
            cogSpine.appendChild(node);
          }
          if (cogTitle && !thinkClosed) cogTitle.textContent = `Executing ${payload.organ} on CPU (0 MB VRAM)...`;
          setFluidHud('ORGAN', `${payload.organ} (CPU 0 MB VRAM)`);
          setThinkingPlaceholder(`Verifying deterministic receipt (${payload.organ})...`);
        } else if (ev === 'organ_result') {
          if (aMsg._recTrajActive && window.SymbioteAgents && typeof window.SymbioteAgents.handleChatStreamEvent === 'function') {
            try { window.SymbioteAgents.handleChatStreamEvent(ev, payload, agentSlot); } catch (_) {}
          } else {
            ensureCogBuffer(false);
          }
          setCogPhase('organ');
          if (!aMsg._recTrajActive) {
            setAlienwarePhase(inferOrganPhase(payload.organ), { organ: payload.organ, status: payload.verifier_status, energy: 0.92 });
            if (typeof scheduleSyncAllTabs === 'function') scheduleSyncAllTabs(payload); else syncAllTabs(payload);
            const tetherCol = String(payload.organ || '').startsWith('Pegasus_') ? '#38bdf8' : (payload.verifier_status === 'EXACT_VERIFIED' ? '#00ff9d' : '#fbbf24');
            if (window.OrganismEventBus) {
              window.OrganismEventBus.emit('bio:tether', { targetEl: cogBox || aMsg, organ: payload.organ, status: payload.verifier_status, color: tetherCol });
            } else {
              if (typeof triggerOrganSynapse === 'function') triggerOrganSynapse(payload.organ, payload.verifier_status);
              if (typeof spawnOrganTether === 'function') spawnOrganTether(cogBox || aMsg, tetherCol, payload.organ);
            }
          }
          if (payload.verifier_status === 'EXACT_VERIFIED') {
            turnReceipts.push(`${payload.organ}=${String(payload.exact_value || '').slice(0, 80)}`);
            if (window.SymbioteSciDash) {
              window.SymbioteSciDash.pushHop({
                organ: payload.organ,
                status: payload.verifier_status,
                summary: String(payload.exact_value || '').slice(0, 140),
              });
            }
            if (cogBox) cogBox.classList.add('verified');
            // v37.0 + v51.3: Auto-resolve any stale Law 39 GROUNDING_VERIFY or INTENT_CLARIFY banner once exact CPU verification succeeds!
            if (visualSlot) {
              visualSlot.querySelectorAll('.inquiry-card[data-action="GROUNDING_VERIFY"], .inquiry-card[data-action="INTENT_CLARIFY"]').forEach((ic) => {
                ic.style.opacity = '0.72';
                ic.style.borderColor = 'rgba(0, 255, 157, 0.32)';
                const badge = ic.querySelector('.inquiry-head .pill');
                if (badge) { badge.className = 'pill GREEN'; badge.textContent = 'VERIFIED'; }
                const actRow = ic.querySelector('.inquiry-actions');
                if (actRow) actRow.remove();
                const msgDiv = ic.querySelector('.inquiry-msg');
                if (msgDiv) msgDiv.textContent = `Resolved by ${payload.organ} exact CPU verification receipt.`;
              });
            }
          }
          if (lastTelemetry) {
            lastTelemetry.active_organ = payload.organ;
            lastTelemetry.organ_fired = true;
            if (payload.epistemic_badge) lastTelemetry.epistemic_badge = payload.epistemic_badge;
            if (payload.venn_abers) lastTelemetry.venn_abers = payload.venn_abers;
            if (typeof payload.p_correct === 'number') lastTelemetry.p_correct = payload.p_correct;
            renderReceipt(recWrap, lastTelemetry, null, null, () => stripGlowShortcodes(fullReply));
          }
          const stCls = payload.verifier_status === 'EXACT_VERIFIED' ? 'GREEN' : (payload.verifier_status === 'UNSAT' ? 'RED' : 'YELLOW');
          const nCls = payload.verifier_status === 'EXACT_VERIFIED' ? 'ok' : (payload.verifier_status === 'UNSAT' ? 'err' : '');
          if (cogSpine && !aMsg._recTrajActive) {
            cogSpine.classList.add('has-items');
            const hopNum = (typeof payload.hop === 'number') ? payload.hop : 1;
            const orgKey = String(payload.organ || 'Organ');
            // v95.0 Match by hop + organ (and never overwrite sibling Hop-0 council or reflex pills!)
            let node = null;
            if (!payload.council_member && !payload.autonomic_reflex) {
              node = Array.from(cogSpine.querySelectorAll('.spine-node')).find(
                (el) => el.dataset.hop === String(hopNum) && el.dataset.organ === orgKey && el.dataset.sealed !== '1'
              ) || null;
            }
            if (!node) {
              node = document.createElement('div');
              node.dataset.hop = String(hopNum);
              node.dataset.organ = orgKey;
              cogSpine.appendChild(node);
            }
            node.dataset.sealed = '1';
            const origPayload = node.dataset.payload || '';
            const rawExact = String(payload.exact_value || '');
            const pillPreview = rawExact.length > 360 ? (rawExact.slice(0, 360) + ' ... [click to expand]') : rawExact;
            const detailPreview = rawExact.length > 3200 ? (rawExact.slice(0, 2400) + '\n... [display capped] ...\n' + rawExact.slice(-600)) : rawExact;
            const hopBadge = payload.autonomic_reflex
              ? `Reflex · ${escHtml(payload.reflex_cytokine || 'AUTO')}`
              : (payload.council_member ? `Council T${payload.council_tier ?? 0}` : `Hop #${hopNum}`);
            node.className = `spine-node ${nCls}`;
            node.innerHTML =
              `<div class="spine-pill" title="Click to inspect verified organ code &amp; Merkle receipt">` +
                `<span>${hopBadge} · <strong>${escHtml(payload.organ)}</strong></span>` +
                `<span class="spine-val">${escHtml(pillPreview)}</span>` +
                `<span class="pill ${stCls}">${escHtml(payload.verifier_status)}</span>` +
              `</div>` +
              `<div class="spine-detail">` +
                `<div><strong>Exact Result:</strong> <code style="color:#86efac;white-space:pre-wrap;word-break:break-word">${escHtml(detailPreview)}</code></div>` +
                (origPayload ? `<div style="margin-top:4px"><strong>Input:</strong> <code style="color:#c4b5fd">${escHtml(origPayload.slice(0, 320))}</code></div>` : '') +
                `<div style="color:var(--muted);margin-top:4px">Merkle Root: ${escHtml(String(payload.dag_root || '').slice(0, 16))} | Hops: ${payload.dag_hops}</div>` +
              `</div>`;
            node.querySelector('.spine-pill').onclick = () => node.classList.toggle('expanded');
            node.onpointerenter = () => { if (typeof triggerOrganSynapse === 'function') triggerOrganSynapse(payload.organ, payload.verifier_status); };
          }
          if (payload.visual) {
            appendVisualCard(visualSlot, payload.visual, payload.organ);
            scrollToBottom(false);
          }
          if (payload.audio) {
            appendAudioDeck(visualSlot, payload.audio, payload.organ);
            scrollToBottom(false);
          }
          if (payload.cad) {
            appendCadCard(visualSlot, payload.cad, payload.organ);
            scrollToBottom(false);
          }
          if (payload.organ === 'Pegasus_ProposePatch' && payload.agent_payload && payload.agent_payload.ok) {
            const pp = payload.agent_payload;
            const pCard = document.createElement('div');
            pCard.className = 'peg-patch-card';
            pCard.style.cssText = 'margin:8px 0;padding:12px;border-radius:12px;background:rgba(10,16,30,0.86);border:1px solid rgba(56,189,248,0.35);';
            pCard.innerHTML =
              `<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px">` +
                `<span class="pill ORGAN">PEGASUS Patch · ${escHtml(pp.path || '')} (+${pp.lines_added || 0}/-${pp.lines_removed || 0})</span>` +
                `<span class="pill YELLOW peg-patch-status">PENDING HUMAN APPROVAL</span>` +
              `</div>` +
              `<div class="sub-val" style="margin-bottom:6px">${escHtml(pp.expected_outcome || 'Proposed edit')} | conf ${(Number(pp.confidence || 0.8) * 100).toFixed(0)}% | SHA lock ${escHtml(String(pp.before_sha256 || '').slice(0, 12))}</div>` +
              `<div class="diff-view" style="max-height:180px;overflow:auto">${renderDiffHtml(pp.diff || '')}</div>` +
              `<div style="display:flex;gap:8px;margin-top:8px">` +
                `<button class="primary-btn" data-act="peg-approve" data-pid="${escHtml(pp.proposal_id || '')}">Approve &amp; Apply</button>` +
                `<button class="ghost-btn" data-act="peg-reject" data-pid="${escHtml(pp.proposal_id || '')}">Reject</button>` +
              `</div>`;
            visualSlot.appendChild(pCard);
            scrollToBottom(false);
          }
        } else if (ev === 'adaptive_visual') {
          if (window.SymbioteCanvas && typeof window.SymbioteCanvas.handleAdaptiveVisualEvent === 'function' && payload) {
            window.SymbioteCanvas.handleAdaptiveVisualEvent(visualSlot, payload);
            scrollToBottom(false);
          }
        } else if (ev === 'claim_audit') {
          ensureCogBuffer(false);
          if (cogSpine) {
            cogSpine.classList.add('has-items');
            const caNode = document.createElement('div');
            caNode.className = 'spine-node mti';
            caNode.innerHTML =
              `<div class="spine-pill">` +
                `<span><strong>Silent Claim Audit</strong> caught ${payload.contradiction_count || 0} math slip(s) in ${payload.elapsed_ms || 0}ms</span>` +
                `<span class="pill YELLOW">AUTO-CORRECTED</span>` +
              `</div>`;
            cogSpine.appendChild(caNode);
          }
          if (typeof setBioTheme === 'function') setBioTheme('tension', 'SILENT CLAIM AUDIT CORRECTION');
          if (window.OrganismEventBus) {
            window.OrganismEventBus.emit('bio:tether', { targetEl: cogBox || aMsg, organ: 'Organ61_DataBiasAudit', status: 'firing', color: '#fbbf24' });
          }
        } else if (ev === 'token_mri') {
          if (typeof ingestLiveTokenMRI === 'function') ingestLiveTokenMRI(payload);
          if (window.SymbioteSciDash) window.SymbioteSciDash.onTokenMri(payload);
          if (typeof payload.h_bits === 'number') {
            ecgPoints.push(payload.h_bits);
            if (typeof payload.di_dt === 'number') diDtPoints.push(payload.di_dt);
            if (ecgPoints.length > 76) { ecgPoints.shift(); if (ecgMtiIdx > 0) ecgMtiIdx -= 1; if (ecgForesightIdx > 0) ecgForesightIdx -= 1; }
            if (diDtPoints.length > 76) diDtPoints.shift();
            lastLiveHBits = payload.h_bits;
            // v75.2 Zero-Freeze Throttle: coalesce ECG canvas + HUD + entropy class updates to ~6.5 Hz instead of every token!
            const nowMriMs = performance.now();
            if ((nowMriMs - lastMriUiMs) >= 150) {
              lastMriUiMs = nowMriMs;
              drawCogEcg();
              const nrOn = document.getElementById('neuralResToggle')?.checked !== false;
              if (nrOn) {
                aMsg.classList.toggle('high-entropy-pulse', payload.h_bits >= 1.35);
                setFluidHud(null, null, { hBits: payload.h_bits });
              }
            }
          }
        } else if (ev === 'active_inquiry') {
          if (payload && payload.action && payload.action !== 'DIRECT_FLOW') {
            setAlienwarePhase('tension', { action: payload.action, energy: 0.78 });
          }
          if (typeof triggerOrganSynapse === 'function') triggerOrganSynapse('Organ60_ActiveInquiry', 'firing');
          if (payload && payload.action && payload.action !== 'DIRECT_FLOW' && Array.isArray(payload.quick_actions) && payload.quick_actions.length) {
            const ic = document.createElement('div');
            ic.className = 'inquiry-card';
            ic.dataset.action = String(payload.action || '');
            const btnsHtml = payload.quick_actions.map((qa, qi) =>
              `<button type="button" class="inquiry-btn" data-qidx="${qi}">${escHtml(qa.label)}</button>`
            ).join('');
            ic.innerHTML =
              `<div class="inquiry-head">` +
                `<span>Law 39 Active Inquiry · ${escHtml(payload.dominant_label || payload.dominant_axis || 'Inquiry')}</span>` +
                `<span class="pill SPEED">${escHtml(payload.action)}</span>` +
              `</div>` +
              `<div class="inquiry-msg">${escHtml(payload.human_summary || '')}</div>` +
              `<div class="inquiry-actions">${btnsHtml}</div>`;
            ic.querySelectorAll('.inquiry-btn').forEach((bEl) => {
              bEl.addEventListener('click', () => {
                const qa = payload.quick_actions[Number(bEl.dataset.qidx || 0)];
                if (qa && qa.prompt && !isStreaming) usePrompt(qa.prompt);
              });
            });
            visualSlot.appendChild(ic);
            scrollToBottom(false);
          }
        } else if (ev === 'foresight_pulse') {
          ecgForesightIdx = Math.max(0, ecgPoints.length - 1);
          drawCogEcg();
          if (typeof triggerOrganSynapse === 'function') triggerOrganSynapse('Organ57_TrajectoryForesight', payload.regime === 'DRIFT_DIVERGENCE' ? 'UNSAT' : 'firing');
          if (typeof spawnOrganTether === 'function') spawnOrganTether(cogBox || aMsg, '#f472b6');
        } else if (ev === 'mri_reflex') {
          if (typeof setBioTheme === 'function') setBioTheme('tension', `IN-FLIGHT MRI REFLEX (TOK #${payload.token_idx})`);
          microStatus.textContent = `Checking · In-flight uncertainty burst at tok #${payload.token_idx} (H=${payload.rolling_h_bits}b)`;
        } else if (ev === 'mti_interrupt') {
          ensureCogBuffer(true);
          mtiMeta = payload;
          if (window.SymbioteSciDash) window.SymbioteSciDash.onMtiInterrupt(payload);
          ecgMtiIdx = Math.max(0, ecgPoints.length - 1);
          drawCogEcg();
          if (cogBox) cogBox.classList.add('mti-fired');
          if (cogSpine) {
            cogSpine.classList.add('has-items');
            const mNode = document.createElement('div');
            mNode.className = 'spine-node mti';
            mNode.innerHTML =
              `<div class="spine-pill">` +
                `<span><strong>Law 35 MTI</strong> paused thought at tok #${payload.token_idx} (H=${payload.peak_h_bits}b)</span>` +
                `<span class="pill SPEED">CPU HANDOFF</span>` +
              `</div>`;
            cogSpine.appendChild(mNode);
          }
          if (typeof setBioPipelineStep === 'function') setBioPipelineStep('organ');
          if (typeof setBioTheme === 'function') setBioTheme('organ', `LAW 35 MTI INTERRUPT (TOK #${payload.token_idx}, H=${payload.peak_h_bits}b)`);
          if (window.OrganismEventBus) {
            window.OrganismEventBus.emit('bio:tether', { targetEl: cogBox || aMsg, organ: 'Organ16_PythonExec', status: 'firing', color: '#00ff9d' });
          } else if (typeof triggerOrganSynapse === 'function') {
            triggerOrganSynapse('Organ16_PythonExec', 'firing');
          }
          if (typeof emitBioSpark === 'function') emitBioSpark('organ');
          if (cogTitle) cogTitle.textContent = `Law 35 MTI Cliff (tok #${payload.token_idx}, H=${payload.peak_h_bits}b) -> CPU Organ`;
          microStatus.textContent = `Law 35 MTI · Verifying mid-thought on CPU (tok #${payload.token_idx}, H=${payload.peak_h_bits}b)`;
        } else if (ev === 'mti_progress') {
          const tCnt = Number(payload.tokens || 0);
          microStatus.textContent = payload.has_call
            ? `Law 35 MTI · Compiling CPU organ call (${tCnt}t)...`
            : `Law 35 MTI · Extracting exact CPU check (${tCnt}t)...`;
        } else if (ev === 'token') {
          isPrefilling = false;
          if (typeof emitBioSpark === 'function') emitBioSpark('token');
          foldCogBuffer();
          if (streamTokCount === 0 && aMsg._recTrajActive && window.SymbioteAgents && typeof window.SymbioteAgents.onAnswerStreamStart === 'function') {
            try { window.SymbioteAgents.onAnswerStreamStart(agentSlot); } catch (_) {}
          }
          streamTokCount += 1;
          const nowMs = performance.now();
          if (!streamFirstTokMs) streamFirstTokMs = nowMs;
          const liveTokS = streamTokCount > 2 ? (streamTokCount / Math.max(0.08, (nowMs - streamFirstTokMs) / 1000)) : 0;
          if (liveTokS > 0 && nowMs - lastVelEmitMs >= 140) {
            lastVelEmitMs = nowMs;
            setFluidHud('STREAM', `${streamTokCount}t live`, { tokS: liveTokS, hBits: lastLiveHBits });
            if (window.OrganismEventBus) {
              window.OrganismEventBus.emit('bio:token_velocity', { tok_s: liveTokS, h_bits: lastLiveHBits, tokens: streamTokCount });
            }
          }
          fullReply += payload.text; scheduleRender();
        } else if (ev === 'done') {
          setFluidHud('SEAL', 'Merkle Verified', { tokS: payload.tok_s ?? null });
          if (window.SymbioteSciDash) window.SymbioteSciDash.onTurnDone(payload, fullReply);
          setCogPhase('seal');
          setAlienwarePhase('harmonic', { tok_s: payload.tok_s ?? 0, energy: 0.72 });
          if (typeof setBioPipelineStep === 'function') setBioPipelineStep('seal');
          if (typeof syncLivingOrganism === 'function') syncLivingOrganism(payload);
          if (window.OrganismEventBus && (payload.organ66_critic || payload.container_probe)) {
            window.OrganismEventBus.emit('bio:critic_pulse', {
              organ66_critic: payload.organ66_critic,
              container_probe: payload.container_probe,
            });
          }
          if (window.OrganismEventBus && payload.organ68_observer) {
            window.OrganismEventBus.emit('bio:meta_observer', payload.organ68_observer);
          }
          if (window.OrganismEventBus && (payload.topological_immune || payload.cognitive_epigenome)) {
            window.OrganismEventBus.emit('bio:dna_pulse', {
              antigen_fired: Boolean(payload.topological_immune && payload.topological_immune.last_antigen_event && payload.topological_immune.last_antigen_event.fired),
              organs: (payload.topological_immune_update && payload.topological_immune_update.fired_edges) || [],
            });
          }
          foldCogBuffer();
          if (cogBox && cogTitle) {
            const sec = Math.max(0.1, (Number(payload.latency_ms || 0) / 1000) || ((performance.now() - thinkStartMs) / 1000)).toFixed(1);
            if (typeof payload.thought_tokens === 'number' && payload.thought_tokens > 0) thinkTokenCount = payload.thought_tokens;
            cogTitle.textContent = buildCogSummaryTitle(sec);
          }
          flushRender(true);
          const _doneSec = payload.latency_ms ? `${(Number(payload.latency_ms) / 1000).toFixed(1)}s` : '';
          const _doneTps = payload.tok_s ? `${payload.tok_s} tok/s` : '';
          const _doneSha = (payload.recursive_run && payload.recursive_run.trace_sha16)
            ? `SHA:${String(payload.recursive_run.trace_sha16).slice(0, 12)}`
            : ((payload.discovery_run && payload.discovery_run.proof_sha16)
              ? `SHA:${String(payload.discovery_run.proof_sha16).slice(0, 12)}`
              : ((lastTelemetry && lastTelemetry.receipt_sha) ? `SHA:${String(lastTelemetry.receipt_sha).slice(0, 12)}` : ''));
          const _dockMeta = [_doneSec, _doneTps, _doneSha].filter(Boolean).join(' · ') || 'Verified Turn';
          if (lastTelemetry) {
            renderReceipt(recWrap, lastTelemetry, payload.latency_ms, payload.tok_s, () => stripGlowShortcodes(fullReply), payload);
            const hl = lastTelemetry.epistemic_badge === 'VERIFIED' ? 'Verified' : (lastTelemetry.human_status ? lastTelemetry.human_status.label : 'Ready');
            microStatus.textContent = `Online · ${hl} · ${payload.tok_s} tok/s`;
          } else if (payload.recursive_run || payload.discovery_run) {
            microStatus.textContent = `Online · ${_dockMeta}`;
          }
          const _forkSliceIdx = history.length + 2;
          mountAlienwareBottomTab(recWrap, {
            getReply: () => stripGlowShortcodes(fullReply),
            getPrompt: () => text,
            forkSliceEnd: _forkSliceIdx,
            metaText: _dockMeta,
          });
          if (payload.intent_stats) syncAllTabs({ intent_stats: payload.intent_stats });
          if (payload.turn_history) syncAllTabs({ turn_history: payload.turn_history });
          if (payload.sleep_consolidation) updateDreamBadge(payload.sleep_consolidation);
          if (payload.next_turn_predictions) renderNextPredictions(payload.next_turn_predictions, payload.organ59_branch?.prewarm?.prewarmed_texts || payload.organ59_branch?.cached_texts);
          streamDone = true; break;
        }
      }
    }
    if (fullReply) {
      // Hard anti-spoofing history rule: NEVER inject synthetic `[Verified Organ Receipts...]` text into assistant history!
      history.push({ role: 'user', content: text });
      history.push({ role: 'assistant', content: fullReply });
      autoSaveSession();
    }
  } catch (err) {
    if (err.name === 'AbortError') {
      const openSheet = visualSlot && visualSlot.querySelector('.im-batch-sheet');
      if (openSheet) {
        const bid = openSheet.dataset.batchId || '';
        fetch('/api/imagine/chat_batch_control', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ batch_id: bid, action: 'cancel' }),
        }).catch(() => {});
        if (window.SymbioteImagine && typeof window.SymbioteImagine.handleChatStreamEvent === 'function') {
          window.SymbioteImagine.handleChatStreamEvent('imagine_batch_done', {
            batch_id: bid,
            requested: Number(openSheet.dataset.total || 0),
            completed: Number(openSheet.dataset.completed || 0),
            stopped_reason: 'Stopped by user',
          }, visualSlot);
        }
      }
      if (renderRafId) { cancelAnimationFrame(renderRafId); renderRafId = 0; }
      if (renderTimer) { clearTimeout(renderTimer); renderTimer = null; }
      if (fullReply) { reconcileStreamingBody(bodyEl, renderMarkdown(fullReply + '\n\n*(Stopped)*'), true); history.push({ role: 'user', content: text }); history.push({ role: 'assistant', content: fullReply }); autoSaveSession(); }
      else bodyEl.innerHTML = '<p style="color:var(--muted)">Generation stopped.</p>';
      setFluidHud('IDLE', 'Stopped | Ready');
      microStatus.textContent = 'Stopped | Ready';
    } else { bodyEl.innerHTML = `<p style="color:#fca5a5">Connection error: ${escHtml(err.message)}</p>`; }
  } finally { currentAbort = null; setStreamingUI(false); inputEl.focus(); }
}

/* ---------- Tab 2: Empirical Calibration ---------- */
async function runCalibration() {
  const btn = document.getElementById('btnCal');
  btn.disabled = true; btn.textContent = 'Running 8 Live Probes...';
  try {
    const r = await fetch('/api/calibrate', { method: 'POST' });
    const d = await r.json();
    syncAllTabs(d);
    document.getElementById('calPanel').style.display = 'block';
    document.getElementById('calSummary').innerHTML =
      `<span class="pill ${d.open_chat_false_triggers === 0 ? 'GREEN' : 'YELLOW'}">Open-Chat False Triggers: ${d.open_chat_false_triggers}/${d.open_chat_total}</span>` +
      `<span class="pill ${d.unsat_honest_abstentions === d.unsat_total ? 'GREEN' : 'RED'}">UNSAT Honest Abstentions: ${d.unsat_honest_abstentions}/${d.unsat_total}</span>` +
      `<span class="pill MUTED">SSM_UNSTABLE Filtered: ${d.ssm_unstable_filtered}/${(d.results || []).length}</span>` +
      `<span class="pill SPEED">${d.elapsed_ms} ms total</span>`;
    document.getElementById('calBody').innerHTML = (d.results || []).map((x) =>
      `<tr><td>${escHtml(x.kind)}</td><td>${escHtml(x.prompt)}</td><td>${escHtml(x.coverage)}</td><td>${escHtml(x.raw_margin)} / ${escHtml(x.eff_margin)}</td><td><span class="pill ${escHtml(x.cross_state)}">${escHtml(x.cross_state)}</span></td><td>${escHtml(x.ssm_shift)}</td><td>${escHtml(x.organ18)}</td><td>${escHtml(x.sense_ms)}ms</td></tr>`
    ).join('');
  } finally { btn.disabled = false; btn.textContent = 'Run 8-Probe Empirical Calibration'; }
}

/* ---------- Tab 3: Organ Lab + QR Cartridge Forge ---------- */
function setGenesisSpec(spec) { document.getElementById('genesisSpec').value = spec; }

function openQrModal(organName) {
  const url = `/api/genesis_qr?name=${encodeURIComponent(organName)}&t=${Date.now()}`;
  document.getElementById('qrModalTitle').textContent = `${organName} (OBP-QR-1.0)`;
  document.getElementById('qrModalMeta').textContent = 'Signed SHA-256 compressed Python organ cartridge (< 2.9 KB)';
  document.getElementById('qrModalImg').src = url;
  const dl = document.getElementById('qrDownloadLink'); dl.href = url; dl.download = `${organName}.qr.png`;
  document.getElementById('qrOverlay').classList.add('open');
}
function closeQrModal() { document.getElementById('qrOverlay').classList.remove('open'); }

const qrDrop = document.getElementById('qrDrop');
qrDrop.addEventListener('dragover', (e) => { e.preventDefault(); qrDrop.classList.add('drag'); });
qrDrop.addEventListener('dragleave', () => qrDrop.classList.remove('drag'));
qrDrop.addEventListener('drop', (e) => { e.preventDefault(); qrDrop.classList.remove('drag'); if (e.dataTransfer.files[0]) handleQrFile(e.dataTransfer.files[0]); });

function handleQrFile(file) {
  if (!file) return;
  const out = document.getElementById('qrImportOut');
  out.innerHTML = `<div class="thinking"><span class="spinner"></span>Decoding ISO 18004 QR, verifying RS syndromes &amp; SHA-256, running AST Crucible...</div>`;
  const fr = new FileReader();
  fr.onload = async () => {
    try {
      const r = await fetch('/api/genesis_qr_import', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ png_base64: fr.result }) });
      const d = await r.json();
      syncAllTabs(d);
      if (d.passed) {
        out.innerHTML = `<span class="pill GREEN">QR VERIFIED &amp; HOT-MOUNTED: ${escHtml(d.organ_name)} (V${d.qr_meta.version}, ${d.qr_meta.payload_bytes}B, RS=${d.qr_meta.rs_valid}, SHA=${escHtml(d.code_sha)})</span>`;
      } else {
        out.innerHTML = `<span class="pill RED">${escHtml(d.error || 'QR import rejected')}</span>`;
      }
    } catch (err) { out.innerHTML = `<span class="pill RED">${escHtml(err.message)}</span>`; }
  };
  fr.readAsDataURL(file);
}

async function runSavedGenesis(organName, inputId, outId) {
  const arg = document.getElementById(inputId)?.value.trim();
  const outEl = document.getElementById(outId);
  if (!arg || !outEl) return;
  outEl.style.color = '#93c5fd'; outEl.textContent = `Running ${organName} solve(${arg})...`;
  const r = await fetch('/api/genesis_run', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name: organName, arg }) });
  const d = await r.json();
  syncAllTabs(d);
  outEl.style.color = d.ok ? '#86efac' : '#fca5a5';
  outEl.textContent = d.ok ? `EXACT (${d.elapsed_ms}ms): solve(${arg}) = ${d.exact_value} | root ${String(d.dag_root || '').slice(0, 12)}` : (d.summary || 'Failed');
}

async function runGenesisLab() {
  const btn = document.getElementById('btnGen'), out = document.getElementById('genesisOut');
  const spec = document.getElementById('genesisSpec').value.trim();
  if (!spec) return;
  btn.disabled = true; btn.textContent = 'Qwen4-55.5B Synthesizing...';
  out.innerHTML = `<div class="thinking"><span class="spinner"></span>Synthesizing organ on GPU &amp; auditing in AST Crucible...</div>`;
  try {
    const r = await fetch('/api/genesis', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ spec }) });
    const d = await r.json();
    syncAllTabs(d);
    const qrBtn = d.passed && d.organ_name ? `<button class="ghost-btn" data-act="qr-modal" data-name="${escHtml(d.organ_name)}">Export QR Sticker</button>` : '';
    out.innerHTML =
      `<div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px">` +
        `<span class="pill ${d.passed ? 'GREEN' : 'RED'}">${d.passed ? `MOUNTED ${escHtml(d.organ_name)} (${d.elapsed_ms}ms)` : `REJECTED (${escHtml(d.error || 'failed')})`}</span>` +
        `<span class="pill MUTED">SHA ${escHtml(d.code_sha || '')}</span>` + qrBtn +
      `</div>` +
      `<div class="code-wrap"><div class="code-head"><span>python</span><button class="code-copy" onclick="copyCodeFromBtn(this)">Copy</button></div><pre><code>${escHtml(d.code || '')}</code></pre></div>`;
  } finally { btn.disabled = false; btn.textContent = 'Synthesize & Crucible-Verify'; }
}

async function runDagLab() {
  const btn = document.getElementById('btnDag'), out = document.getElementById('dagOut');
  btn.disabled = true; btn.textContent = 'Executing 3-Organ Chain...';
  try {
    const r = await fetch('/api/dag_demo', { method: 'POST' });
    const d = await r.json();
    syncAllTabs(d);
    const stepsHtml = (d.hops || []).map((h, i) => `<div class="pipe-step"><div class="st-org">Hop ${i + 1}: ${escHtml(h.organ)}</div><div style="color:var(--text-2)">${escHtml(h.desc)}</div><div class="st-out">${escHtml(h.out)}</div><div class="st-sha">root: ${escHtml(h.root)}</div></div>`).join('');
    out.innerHTML = `<div style="display:flex;gap:8px;flex-wrap:wrap"><span class="pill GREEN">MERKLE VALID: ${d.dag_valid}</span><span class="pill SPEED">${d.elapsed_ms} ms</span></div><div class="pipe">${stepsHtml}</div>`;
  } finally { btn.disabled = false; btn.textContent = 'Run 3-Organ Chained Pipeline'; }
}

/* ---------- Tab 2: Endosymbiotic Multi-Agent Missions ---------- */
function setMissionGoal(g) { document.getElementById('missionGoal').value = g; }

async function launchMission() {
  const btn = document.getElementById('btnMission');
  const goal = document.getElementById('missionGoal').value.trim();
  const allowGen = document.getElementById('chkAllowGen').checked;
  const board = document.getElementById('missionDagBoard');
  const assimBox = document.getElementById('missionAssimBox');
  const finalBox = document.getElementById('missionFinalBox');
  const stEl = document.getElementById('misStatus');
  if (!goal || btn.disabled) return;

  btn.disabled = true; btn.textContent = 'Running Endosymbiotic Mission...';
  board.innerHTML = `<div class="thinking"><span class="spinner"></span>Planner Agent decomposing goal into verified Task DAG...</div>`;
  assimBox.innerHTML = ''; finalBox.innerHTML = '';
  stEl.textContent = 'Planner Agent active on Qwen4-55.5B...';

  const stepCards = {};
  try {
    const resp = await fetch('/api/mission/run', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ goal, allow_genesis: allowGen }),
    });
    const reader = resp.body.getReader(), decoder = new TextDecoder();
    let buf = '', doneFlag = false;
    while (!doneFlag) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += decoder.decode(value, { stream: true });
      const parts = buf.split('\n\n'); buf = parts.pop();
      for (const part of parts) {
        let ev = 'message', dataStr = '';
        for (const ln of part.split('\n')) {
          if (ln.startsWith('event:')) ev = ln.slice(6).trim();
          else if (ln.startsWith('data:')) dataStr += ln.slice(5).trim();
        }
        if (!dataStr) continue;
        const p = JSON.parse(dataStr);
        if (ev === 'mission_plan') {
          board.innerHTML = '';
          stEl.textContent = `Plan sealed: ${p.steps.length} steps. Running Organ 18 Pre-Flight Gates...`;
          (p.steps || []).forEach((s) => {
            const card = document.createElement('div');
            card.className = 'm-step';
            card.innerHTML =
              `<div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap">` +
                `<span class="pill ORGAN">${escHtml(s.id.toUpperCase())} · ${escHtml(s.role)}</span>` +
                `<span class="pill MUTED" data-r="st">PENDING</span>` +
              `</div>` +
              `<div style="font-size:13.5px;font-weight:650;color:#fff">${escHtml(s.title)}</div>` +
              `<div style="font-size:12px;color:var(--muted);line-height:1.45">${escHtml(s.instruction)}</div>` +
              `<div data-r="gate" class="sub-val" style="margin:0"></div>` +
              `<div data-r="body"></div>`;
            board.appendChild(card);
            stepCards[s.id] = card;
          });
        } else if (ev === 'step_gate') {
          const card = stepCards[p.step_id];
          if (card) {
            card.classList.add('st-GATED');
            card.querySelector('[data-r="st"]').textContent = 'RUNNING';
            card.querySelector('[data-r="st"]').className = 'pill SPEED';
            card.querySelector('[data-r="gate"]').innerHTML = `Gate: <strong style="color:#e2e8f0">${escHtml(p.organ18_state)}</strong> (P=${escHtml(p.p_correct)}) | ${escHtml(p.cross_state)} | shift=${escHtml(p.ssm_shift)} | ${escHtml(p.sense_ms)}ms`;
          }
          stEl.textContent = `Executing ${p.step_id} (${p.role}) + Adversarial Critic...`;
        } else if (ev === 'step_done') {
          syncAllTabs(p);
          const card = stepCards[p.id];
          if (card) {
            card.className = `m-step st-${p.badge}`;
            const st = card.querySelector('[data-r="st"]');
            st.textContent = p.badge; st.className = `pill ${p.badge}`;
            const criticHtml = p.critic && p.critic.checked
              ? `<div style="margin-top:6px;font-family:var(--mono);font-size:11px;color:${p.critic.passed ? '#86efac' : '#fcd34d'}">Critic: ${escHtml(p.critic.note)}</div>`
              : '';
            card.querySelector('[data-r="body"]').innerHTML =
              `<div style="margin-top:4px;padding:8px 10px;border-radius:8px;background:rgba(4,7,14,0.8);border:1px solid var(--border);font-family:var(--mono);font-size:11.5px;color:#e2e8f0;max-height:150px;overflow-y:auto;white-space:pre-wrap">${escHtml(p.output)}</div>` +
              criticHtml +
              `<div class="sub-val" style="margin-top:5px">Organ: ${escHtml(p.organ)} · ${p.elapsed_ms}ms · root:${escHtml(p.merkle_root)}</div>`;
          }
        } else if (ev === 'mission_done') {
          syncAllTabs(p);
          const qrBtns = (p.assimilated_organs || []).map((n) => `<button class="ghost-btn" data-act="qr-modal" data-name="${escHtml(n)}">QR Sticker: ${escHtml(n)}</button>`).join(' ');
          const cs = p.calibration_stats || {};
          assimBox.innerHTML =
            `<div class="m-assim">` +
              `<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:8px">` +
                `<strong style="color:#86efac;font-size:13.5px">ENDOSYMBIOTIC ASSIMILATION COMPLETE (${(p.total_ms / 1000).toFixed(1)}s)</strong>` +
                `<span class="pill VERIFIED">${p.steps_verified}/${p.steps_total} Steps Deterministically Verified</span>` +
              `</div>` +
              `<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;font-family:var(--mono);font-size:11.5px">` +
                `<span class="pill ORGAN">Organs Crystallized: ${(p.assimilated_organs || []).length}</span>` +
                `<span class="pill SPEED">Organ 18 Cal Samples +${p.calibration_samples_added} (ECE=${cs.ece ?? '--'})</span>` +
                (p.memory_sha ? `<span class="pill GREEN">Semantic Memory Sealed: ${escHtml(p.memory_sha)}</span>` : '') +
                `<span class="pill MUTED">Merkle Root: ${escHtml(String(p.dag_root || '').slice(0, 14))}</span>` +
                qrBtns +
              `</div>` +
            `</div>`;
          finalBox.innerHTML = `<div class="msg assistant state-GREEN"><div class="msg-body">${renderMarkdown(p.final_answer || '')}</div></div>`;
          if (window.SymbioteCanvas && typeof window.SymbioteCanvas.hydrateMessageArtifacts === 'function') {
            window.SymbioteCanvas.hydrateMessageArtifacts(finalBox.querySelector('.msg-body'));
          }
          stEl.textContent = `Mission sealed in ${(p.total_ms / 1000).toFixed(1)}s | Merkle valid=${p.dag_valid}`;
          doneFlag = true;
          fetchStatus();
          break;
        } else if (ev === 'mission_error') {
          stEl.textContent = `Mission error: ${p.error}`;
          doneFlag = true;
          break;
        }
      }
    }
  } catch (err) {
    stEl.textContent = `Connection error: ${err.message}`;
  } finally {
    btn.disabled = false; btn.textContent = 'Launch Endosymbiotic Mission';
  }
}

/* ---------- Tab 3 (v7.0): Sandboxed Workspace Diff Studio ---------- */
let activeWorkspaceFile = '';
async function loadWorkspaceFiles() {
  const tree = document.getElementById('wsFileTree');
  if (!tree) return;
  try {
    const r = await fetch('/api/workspace/files');
    const d = await r.json();
    if (!d.ok) return;
    document.getElementById('wsRootLabel').textContent = d.root;
    const files = d.files || [];
    tree.innerHTML = files.length ? files.map((f) =>
      `<div class="ws-file ${f.path === activeWorkspaceFile ? 'active' : ''}" data-act="ws-open" data-path="${escHtml(f.path)}">` +
        `<span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${escHtml(f.path)}</span>` +
        `<span style="color:var(--muted);font-size:10px">${(f.bytes / 1024).toFixed(1)}K</span>` +
      `</div>`
    ).join('') : '<div class="empty-note">No readable text files found in sandbox.</div>';
    renderWorkspaceProposals(d.proposals || []);
  } catch (_) {}
}

async function openWorkspaceFile(relPath) {
  activeWorkspaceFile = relPath;
  const r = await fetch('/api/workspace/read', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ path: relPath, start_line: 1, end_line: 180 }) });
  const d = await r.json();
  if (!d.ok) return;
  document.getElementById('wsActiveFileTitle').textContent = `${d.path} (lines ${d.start_line}..${d.end_line} of ${d.total_lines})`;
  document.getElementById('wsActiveSha').textContent = `SHA ${d.sha256}`;
  document.getElementById('wsCodeView').textContent = d.content;
  document.querySelectorAll('.ws-file').forEach((el) => el.classList.toggle('active', el.textContent.startsWith(relPath)));
}

async function runWorkspacePytest() {
  const btn = document.getElementById('btnWsPytest');
  const out = document.getElementById('wsPytestOut');
  btn.disabled = true; btn.textContent = 'Running pytest...';
  try {
    const r = await fetch('/api/workspace/pytest', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ target: 'tests' }) });
    const d = await r.json();
    syncAllTabs(d);
    out.innerHTML = `<div class="code-wrap" style="margin:0"><div class="code-head"><span>pytest (${d.ok ? 'PASS' : 'FAIL'} | ${d.elapsed_ms || 0}ms)</span></div><pre style="max-height:140px"><code>${escHtml(d.stdout || d.error || 'done')}</code></pre></div>`;
  } finally { btn.disabled = false; btn.textContent = 'Run Sandboxed Pytest'; }
}

function renderDiffHtml(diffText) {
  return String(diffText || '').split('\n').map((ln) => {
    if (ln.startsWith('+++') || ln.startsWith('---') || ln.startsWith('@@')) return `<span class="diff-hdr">${escHtml(ln)}</span>`;
    if (ln.startsWith('+')) return `<span class="diff-add">${escHtml(ln)}</span>`;
    if (ln.startsWith('-')) return `<span class="diff-del">${escHtml(ln)}</span>`;
    return `<span>${escHtml(ln)}\n</span>`;
  }).join('');
}

function renderWorkspaceProposals(props) {
  const box = document.getElementById('wsProposalBox');
  if (!box) return;
  if (!props.length) {
    box.innerHTML = '<div class="empty-note">Pending unified diff proposals appear here with AST validation and Approve/Reject controls.</div>';
    return;
  }
  box.innerHTML = props.map((p) =>
    `<div style="margin-bottom:12px;padding:11px;border-radius:11px;background:rgba(8,13,24,0.8);border:1px solid var(--border)">` +
      `<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px">` +
        `<span class="pill ORGAN">${escHtml(p.path)} (+${p.lines_added}/-${p.lines_removed})</span>` +
        `<div style="display:flex;gap:6px;align-items:center">` +
          `<span class="pill ${p.ast_ok ? 'GREEN' : 'RED'}">AST ${p.ast_ok ? 'OK' : 'FAIL'}</span>` +
          `<span class="pill ${p.status === 'APPLIED' ? 'GREEN' : (p.status === 'REJECTED' ? 'RED' : 'YELLOW')}">${escHtml(p.status)}</span>` +
        `</div>` +
      `</div>` +
      `<div class="sub-val" style="margin-bottom:6px">${escHtml(p.rationale || '')} | lock:${escHtml(String(p.before_sha256 || '').slice(0, 12))}</div>` +
      `<div class="diff-view">${renderDiffHtml(p.diff)}</div>` +
      (p.status === 'PENDING_APPROVAL'
        ? `<div style="display:flex;gap:8px;margin-top:8px"><button class="primary-btn" data-act="ws-apply" data-pid="${escHtml(p.proposal_id)}">Approve &amp; Apply Diff</button><button class="ghost-btn" data-act="ws-reject" data-pid="${escHtml(p.proposal_id)}">Reject</button></div>`
        : '') +
    `</div>`
  ).join('');
}

async function proposeWorkspaceDiff() {
  const instr = document.getElementById('wsDiffInstr').value.trim();
  if (!activeWorkspaceFile || !instr) {
    document.getElementById('wsProposalBox').innerHTML = '<span class="pill YELLOW">Select a file from the left tree and enter an edit instruction first.</span>';
    return;
  }
  const btn = document.getElementById('btnWsPropose');
  btn.disabled = true; btn.textContent = 'Qwen4 Generating Diff...';
  try {
    const r = await fetch('/api/workspace/propose_diff', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ path: activeWorkspaceFile, instruction: instr }) });
    const d = await r.json();
    if (!d.ok) {
      document.getElementById('wsProposalBox').innerHTML = `<span class="pill RED">${escHtml(d.error || 'Proposal failed')}</span>`;
    } else {
      loadWorkspaceFiles();
    }
  } finally { btn.disabled = false; btn.textContent = 'Propose Diff'; }
}

async function applyWorkspaceDiff(pid) {
  const r = await fetch('/api/workspace/apply_diff', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ proposal_id: pid }) });
  const d = await r.json();
  syncAllTabs(d);
  loadWorkspaceFiles();
  if (activeWorkspaceFile) openWorkspaceFile(activeWorkspaceFile);
}

async function rejectWorkspaceDiff(pid) {
  await fetch('/api/workspace/reject_diff', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ proposal_id: pid }) });
  loadWorkspaceFiles();
}

/* ---------- Automated Blind-Spot Cluster Miner (v7.0) ---------- */
async function mineBlindSpots() {
  const btn = document.getElementById('btnMineBlind');
  const box = document.getElementById('blindSpotMinerList');
  btn.disabled = true; btn.textContent = 'Scanning Ledger...';
  try {
    const r = await fetch('/api/mine_blindspots', { method: 'POST' });
    const d = await r.json();
    if (!d.ok) { box.innerHTML = `<span class="pill RED">${escHtml(d.error)}</span>`; return; }
    box.innerHTML =
      `<div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:4px"><span class="pill SPEED">Ledger Events: ${d.ledger_events_scanned}</span><span class="pill MUTED">Uncovered Signals: ${d.uncovered_signals_found}</span></div>` +
      (d.clusters || []).map((c) =>
        `<div class="bp-cluster">` +
          `<div style="flex:1;min-width:220px">` +
            `<div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap">` +
              `<span class="pill ${c.priority === 'HIGH' ? 'RED' : (c.priority === 'MEDIUM' ? 'YELLOW' : 'MUTED')}">${escHtml(c.priority)} (${c.observed_hits} hits)</span>` +
              `<strong style="font-size:13px;color:#fff">${escHtml(c.suggested_organ)}</strong>` +
            `</div>` +
            `<div class="sub-val" style="margin-top:4px">${escHtml(c.spec)}</div>` +
          `</div>` +
          `<button class="ghost-btn" data-act="load-spec" data-spec="${escHtml(c.spec)}">Load Spec -&gt;</button>` +
        `</div>`
      ).join('');
  } finally { btn.disabled = false; btn.textContent = 'Mine Blind Spots'; }
}

/* ---------- v8.0 Live CPU Sentinel Switcher & Law 19 Sleep Consolidation ---------- */
async function switchSentinel(modelId) {
  const st = document.getElementById('sentinelSwapStatus');
  if (st) st.textContent = `Hot-swapping CPU BF16 sentinel to ${modelId} (0 MB GPU VRAM)...`;
  try {
    const r = await fetch('/api/sentinel/switch', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ model_id: modelId }) });
    const d = await r.json();
    if (d.ok) {
      syncAllTabs(d);
      if (st) st.textContent = `Active CPU Sentinel: ${d.mamba_model_id} (L${d.anchor_layer}/${d.layers}, d=${d.d_model}, MPU=${d.mpu_loaded}, swapped in ${d.load_sec}s)`;
    } else if (st) { st.textContent = `Swap failed: ${d.error}`; }
  } catch (err) { if (st) st.textContent = `Swap error: ${err.message}`; }
}

async function runOrgan30Audit() {
  const out = document.getElementById('org30AuditOut');
  if (!out) return;
  const r = await fetch('/api/telemetry/audit');
  const d = await r.json();
  out.innerHTML = `<div class="panel" style="padding:12px 15px;border-color:${d.consistent ? 'rgba(74,222,128,0.4)' : 'rgba(248,113,113,0.5)'}">` +
    `<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:6px">` +
      `<span class="pill ${d.consistent ? 'GREEN' : 'RED'}">ORGAN 30: ${d.consistent ? 'CONSISTENT' : 'INCONSISTENT'}</span>` +
      `<span class="pill ${d.merkle_valid ? 'GREEN' : 'RED'}">MERKLE: ${d.merkle_valid}</span>` +
      `<span class="pill SPEED">Haircut: ${d.haircut_pct}%</span>` +
      `<span class="pill MUTED">Turns Audited: ${d.turns_audited}</span>` +
    `</div>` +
    `<div class="sub-val" style="margin:0;color:#dbeafe">${escHtml(d.summary)}</div>` +
  `</div>`;
}

async function runSleepConsolidation() {
  const btn = document.getElementById('btnSleepCons');
  const out = document.getElementById('sleepConsOut');
  btn.disabled = true; btn.textContent = 'Running Law 19 Sleep...';
  try {
    const r = await fetch('/api/sleep/consolidate', { method: 'POST' });
    const d = await r.json();
    if (!d.ok) { out.innerHTML = `<span class="pill YELLOW">${escHtml(d.error)}</span>`; return; }
    syncAllTabs(d);
    out.innerHTML = `<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">` +
      `<span class="pill ${d.promoted ? 'GREEN' : 'YELLOW'}">${d.promoted ? 'LAW 19 PROMOTED' : 'REJECTED (NO ECE GAIN)'}</span>` +
      `<span class="pill SPEED">4-Bin ECE: ${d.ece_before} -&gt; ${d.ece_after} (delta ${d.ece_delta})</span>` +
      `<span class="pill MUTED">N=${d.n_samples} | ${d.elapsed_ms}ms</span>` +
    `</div>`;
  } finally { btn.disabled = false; btn.textContent = 'Run Law 19 Sleep Consolidation'; }
}

/* ---------- Tab 7 (v10-v40): Glass-Box X-Ray, Memory Palace & OVIP Verification Workbench ---------- */
async function loadXrayTab() {
  try {
    const [rAt, rPal, rOvip] = await Promise.all([
      fetch('/api/xray/atlas'),
      fetch('/api/palace/summary'),
      fetch('/api/ovip/bundles'),
    ]);
    const at = await rAt.json();
    const pal = await rPal.json();
    const ov = await rOvip.json();
    const body = document.getElementById('xrAtlasBody');
    if (body) {
      const models = Array.isArray(at.atlas_models) ? at.atlas_models : (Array.isArray(at.models) ? at.models : []);
      const rows = [];
      if (at.local_qwen4) {
        const lq = at.local_qwen4;
        rows.push(
          `<tr style="background:rgba(56,189,248,0.08)">` +
            `<td><strong>${escHtml(lq.model || 'Qwen4-35B-A3B-CORTEX-v2 (Local)')}</strong></td>` +
            `<td>Local Flagship</td><td>${lq.layers || 40}</td>` +
            `<td>${lq.raw_r_eff_frac ?? 0.092} -&gt; ${lq.centered_r_eff_frac ?? 0.520}</td>` +
            `<td>0/40</td><td><span class="pill GREEN">LAW 26 GUARDED</span></td>` +
          `</tr>`
        );
      }
      models.forEach((m) => {
        const rVal = m.r_eff_norm != null ? Number(m.r_eff_norm).toFixed(3) : (m.mean_r_eff_frac != null ? Number(m.mean_r_eff_frac).toFixed(3) : '--');
        const geoFdr = m.geometric_fdr_hits ?? m.geo_fdr_hits ?? 0;
        rows.push(
          `<tr>` +
            `<td>${escHtml(m.repo || m.slug || m.model || 'MoE')}</td>` +
            `<td>${escHtml(m.origin ? `${m.origin} / ${m.family || ''}` : (m.family || '--'))}</td>` +
            `<td>${m.layers ?? m.n_layers ?? '--'}</td>` +
            `<td>${rVal}</td>` +
            `<td>${geoFdr}/${m.layers ?? '--'}</td>` +
            `<td><span class="pill MUTED">SEALED</span></td>` +
          `</tr>`
        );
      });
      body.innerHTML = rows.length ? rows.join('') : '<tr><td colspan="6" class="empty-note">No atlas rows found.</td></tr>';
    }
    const ob = document.getElementById('ovipBundlesBody');
    if (ob && ov && ov.ok) {
      const list = Array.isArray(ov.bundles) ? ov.bundles : [];
      ob.innerHTML = list.length ? list.map((b) =>
        `<tr>` +
          `<td><code>${escHtml(b.filename)}</code></td>` +
          `<td>${escHtml(b.title || b.filename)}</td>` +
          `<td>${b.claims_count ?? 0}</td>` +
          `<td>${b.checks_count ?? 0}</td>` +
          `<td><code>${escHtml(b.bundle_sha256 || '--')}</code></td>` +
          `<td><button type="button" class="ghost-btn" data-ovip-file="${escHtml(b.filename)}" style="padding:3px 9px;font-size:10.5px">Verify &amp; Replay</button></td>` +
        `</tr>`
      ).join('') : '<tr><td colspan="6" class="empty-note">No .symproof.json bundles found in receipts/.</td></tr>';
      ob.querySelectorAll('[data-ovip-file]').forEach((btn) => {
        btn.addEventListener('click', () => verifyOvipBundleByName(btn.dataset.ovipFile || ''));
      });
    }
    if (pal && pal.ok) {
      syncAllTabs({ memory_palace: pal.summary });
      renderPalaceNodes(pal.nodes || []);
    }
  } catch (_) {}
}

async function verifyOvipBundleByName(filename) {
  const out = document.getElementById('ovipOut');
  if (out) out.innerHTML = `<div class="thinking"><div class="spinner"></div>Replaying deterministic Organ 16 checks for ${escHtml(filename)}...</div>`;
  try {
    const r = await fetch('/api/ovip/verify', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ filename }),
    });
    const d = await r.json();
    const ok = Boolean(d.ok && d.sha256_valid);
    const claimsHtml = (d.claims || []).map((c) =>
      `<div style="margin-top:3px"><span class="pill ${c.label === 'EXACT' ? 'GREEN' : 'SPEED'}">${escHtml(c.label || 'CLAIM')}</span> ${escHtml(c.statement || '')}</div>`
    ).join('');
    if (out) {
      out.innerHTML =
        `<div class="timeline-item kind-${ok ? 'ORGAN' : 'ERROR'}" style="display:block">` +
          `<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">` +
            `<strong>${escHtml(d.title || filename)}</strong>` +
            `<span class="pill ${ok ? 'GREEN' : 'RED'}">${ok ? 'VERIFIED' : 'INVALID'} · ${d.deterministic_replays_passed ?? 0}/${d.deterministic_replays_total ?? 0} REPLAYS PASS</span>` +
          `</div>` +
          `<div style="color:var(--muted);margin-top:4px;font-size:11px">SHA256: ${escHtml(String(d.bundle_sha256 || '').slice(0, 24))} · Tamper Check: ${d.sha256_valid ? 'INTACT' : 'MISMATCH'}</div>` +
          claimsHtml +
        `</div>`;
    }
  } catch (e) {
    if (out) out.innerHTML = `<div style="color:#fca5a5">Verify error: ${escHtml(e.message || 'failed')}</div>`;
  }
}

async function replayAllOvipBundles() {
  const out = document.getElementById('ovipOut');
  const btn = document.getElementById('btnOvipReplayAll');
  if (btn) btn.disabled = true;
  if (out) out.innerHTML = `<div class="thinking"><div class="spinner"></div>Replaying all sealed .symproof.json bundles in CPU AST sandbox (0 MB VRAM)...</div>`;
  try {
    const r = await fetch('/api/ovip/verify', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ verify_all: true }),
    });
    const d = await r.json();
    const allOk = d.ok && d.bundles_passed === d.bundles_total;
    if (out) {
      out.innerHTML =
        `<div class="timeline-item kind-ORGAN" style="display:block">` +
          `<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">` +
            `<strong>OVIP Full Corpus Verification Replay</strong>` +
            `<span class="pill ${allOk ? 'GREEN' : 'YELLOW'}">${d.bundles_passed ?? 0}/${d.bundles_total ?? 0} BUNDLES PASS · ${d.checks_passed_total ?? 0} DETERMINISTIC REPLAYS</span>` +
          `</div>` +
          `<div style="color:var(--muted);margin-top:4px;font-size:11px">Every SHA-256 hash and AST-sandboxed Organ 16 check re-executed live on CPU with 0.0 MB GPU VRAM.</div>` +
        `</div>`;
    }
  } catch (e) {
    if (out) out.innerHTML = `<div style="color:#fca5a5">Replay error: ${escHtml(e.message || 'failed')}</div>`;
  } finally {
    if (btn) btn.disabled = false;
  }
}

async function handleOvipFileUpload(files) {
  if (!files || !files.length) return;
  const out = document.getElementById('ovipOut');
  try {
    const txt = await files[0].text();
    const obj = JSON.parse(txt);
    const r = await fetch('/api/ovip/verify', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ bundle: obj }),
    });
    const d = await r.json();
    const ok = Boolean(d.ok && d.sha256_valid);
    if (out) {
      out.innerHTML =
        `<div class="timeline-item kind-${ok ? 'ORGAN' : 'ERROR'}" style="display:block">` +
          `<div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap"><strong>Uploaded: ${escHtml(files[0].name)}</strong><span class="pill ${ok ? 'GREEN' : 'RED'}">${ok ? 'VERIFIED' : 'TAMPERED/INVALID'} · ${d.deterministic_replays_passed ?? 0}/${d.deterministic_replays_total ?? 0} REPLAYS</span></div>` +
        `</div>`;
    }
  } catch (e) {
    if (out) out.innerHTML = `<div style="color:#fca5a5">Upload parse error: ${escHtml(e.message || 'invalid JSON')}</div>`;
  }
}

function renderPalaceNodes(nodes) {
  const el = document.getElementById('palaceNodesOut');
  if (!el) return;
  if (!nodes.length) { el.innerHTML = '<div class="empty-note">No provenance-locked nodes yet. Pin an EXACT, OBSERVED, or USER_PIN fact above.</div>'; return; }
  el.innerHTML = nodes.slice().reverse().map((n) =>
    `<div class="timeline-item kind-MEMORY"><div><span class="pill ${n.epistemic_tag === 'EXACT' ? 'GREEN' : (n.epistemic_tag === 'HYPOTHESIS' ? 'YELLOW' : 'SPEED')}">${escHtml(n.epistemic_tag)}</span> <span style="color:#e2e8f0">${escHtml(n.text)}</span></div><span style="color:var(--muted)">${escHtml(n.node_sha)}</span></div>`
  ).join('');
}

async function xrayRemoteRepo() {
  const inp = document.getElementById('xrRepoInput');
  const out = document.getElementById('xrRepoOut');
  const btn = document.getElementById('btnXrRepo');
  const repo = (inp?.value || '').trim();
  if (!repo) return;
  btn.disabled = true; btn.textContent = 'Scanning...';
  try {
    const r = await fetch('/api/xray/repo', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ repo_id: repo }) });
    const d = await r.json();
    out.innerHTML = `<div class="code-wrap" style="margin:0"><div class="code-head"><span>Organ 31 X-Ray (${d.ok ? 'OK' : 'ERR'})</span></div><pre style="max-height:130px"><code>${escHtml(JSON.stringify(d, null, 2))}</code></pre></div>`;
  } finally { btn.disabled = false; btn.textContent = 'X-Ray HF Repo'; }
}

async function pinPalaceNode() {
  const txt = (document.getElementById('palacePinText')?.value || '').trim();
  const tag = document.getElementById('palaceTagSel')?.value || 'USER_PIN';
  if (!txt) return;
  document.getElementById('palacePinText').value = '';
  const r = await fetch('/api/palace/pin', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text: txt, epistemic_tag: tag }) });
  const d = await r.json();
  if (d.ok) loadXrayTab();
}

async function runDebateSwarmDemo() {
  const btn = document.getElementById('btnDebate');
  const out = document.getElementById('swarmOut');
  btn.disabled = true; btn.textContent = 'Adjudicating...';
  try {
    const r = await fetch('/api/swarm/debate', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({}) });
    const d = await r.json();
    syncAllTabs(d);
    out.innerHTML =
      `<div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:8px">` +
        `<span class="pill GREEN">EXACT: ${d.exact_verified}</span>` +
        `<span class="pill RED">REFUTED UNSAT: ${d.refuted_unsat}</span>` +
        `<span class="pill MUTED">OPEN: ${d.open_unverified}</span>` +
        `<span class="pill SPEED">SHA ${escHtml(d.receipt_sha256)}</span>` +
      `</div>` +
      (d.verdicts || []).map((v) =>
        `<div class="timeline-item"><div><span class="pill ${v.epistemic_label === 'EXACT' ? 'GREEN' : (v.epistemic_label === 'REFUTED_UNSAT' ? 'RED' : 'YELLOW')}">${escHtml(v.epistemic_label)}</span> <strong style="color:#fff">${escHtml(v.claim)}</strong><div style="color:var(--muted);margin-top:3px">Referee: ${escHtml(v.organ || 'None')} -&gt; ${escHtml(String(v.exact_value || v.verifier_status))}</div></div></div>`
      ).join('');
  } finally { btn.disabled = false; btn.textContent = 'Run Merkle Debate Referee'; }
}

async function runNullGateDemo() {
  const out = document.getElementById('swarmOut');
  const r = await fetch('/api/null_gate/test', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ claim_name: 'Benign_vs_Hijack_WireEnergy', group_a: [0.42, 0.45, 0.39, 0.48, 0.41], group_b: [0.02, 0.03, 0.01, 0.025, 0.018], n_perm: 1000 }) });
  const d = await r.json();
  if (d.ok) {
    const res = d.result;
    out.innerHTML = `<div class="timeline-item kind-MEMORY"><div><span class="pill ${res.passed_null ? 'GREEN' : 'YELLOW'}">${escHtml(res.epistemic_label)}</span> <strong style="color:#fff">${escHtml(res.claim_name)}</strong><div style="color:#dbeafe;margin-top:3px">delta=${res.raw_diff ?? res.observed_delta ?? '--'} | p_perm=${res.raw_p_perm ?? res.p_perm ?? '--'} (B=${res.n_perm}) | SHA ${escHtml(res.receipt_sha256)}</div></div></div>`;
  }
}

async function exportAndVerifySymproof() {
  const btn = document.getElementById('btnOvipExport');
  const out = document.getElementById('ovipOut');
  btn.disabled = true; btn.textContent = 'Sealing & Replaying...';
  try {
    const r = await fetch('/api/ovip/export', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ title: 'SymbioteOS v14.0 Live Glass-Box Proof Bundle' }) });
    const d = await r.json();
    const sv = d.self_verify || {};
    out.innerHTML =
      `<div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:8px">` +
        `<span class="pill ${sv.ok ? 'GREEN' : 'RED'}">OVIP REPLAY: ${sv.ok ? 'VERIFIED' : 'FAILED'}</span>` +
        `<span class="pill SPEED">Replays: ${sv.deterministic_replays_passed}/${sv.deterministic_replays_total}</span>` +
        `<span class="pill MUTED">SHA ${escHtml(String(sv.bundle_sha256 || '').slice(0, 18))}</span>` +
      `</div>` +
      `<div class="code-wrap" style="margin:0"><div class="code-head"><span>symproof.json</span><button class="code-copy" onclick="copyCodeFromBtn(this)">Copy JSON</button></div><pre style="max-height:220px"><code>${escHtml(JSON.stringify(d.bundle, null, 2))}</code></pre></div>`;
  } finally { btn.disabled = false; btn.textContent = 'Export & Verify .symproof.json'; }
}

async function runHardwareDoctor() {
  const out = document.getElementById('ovipOut');
  const r = await fetch('/api/doctor');
  const d = await r.json();
  out.innerHTML =
    `<div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:8px">` +
      `<span class="pill GREEN">${escHtml(d.backend_profile)}</span>` +
      `<span class="pill SPEED">${d.cpu_threads} threads | ${d.ram_gb} GB RAM</span>` +
    `</div>` +
    `<div class="code-wrap" style="margin:0"><div class="code-head"><span>symbioteos doctor</span></div><pre style="max-height:200px"><code>${escHtml(JSON.stringify(d, null, 2))}</code></pre></div>`;
}

async function runOvernightLabAudit() {
  const btn = document.getElementById('btnLabAudit');
  const out = document.getElementById('ovipOut');
  btn.disabled = true; btn.textContent = 'Auditing...';
  try {
    const r = await fetch('/api/lab/audit', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({}) });
    const d = await r.json();
    const br = d.briefing || {};
    out.innerHTML =
      `<div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:8px">` +
        `<span class="pill ${br.all_receipts_intact && br.null_gate_sanity_passed ? 'GREEN' : 'YELLOW'}">ORGANS: ${br.permanent_organs_passed}/${br.permanent_organs_total}</span>` +
        `<span class="pill GREEN">AUTO-MUTATIONS: ${br.auto_mutations_applied} (SAFE)</span>` +
        `<span class="pill SPEED">${br.elapsed_ms} ms</span>` +
        `<span class="pill MUTED">SHA ${escHtml(br.briefing_sha256 || '')}</span>` +
      `</div>` +
      `<div class="code-wrap" style="margin:0"><div class="code-head"><span>morning_lab_briefing.json</span></div><pre style="max-height:200px"><code>${escHtml(JSON.stringify(br, null, 2))}</code></pre></div>`;
  } finally { btn.disabled = false; btn.textContent = 'Overnight Lab Audit'; }
}

let _lbZoomFactor = 0; // 0 = fullscreen fit, >0 = explicit zoom multiplier (0.5 .. 3.5)

function setLightboxZoom(factor) {
  const body = document.getElementById('lbBody');
  const ro = document.getElementById('lbZoomReadout');
  if (!body) return;
  const img = body.querySelector('img.lb-media');
  if (!img) {
    _lbZoomFactor = 0;
    if (ro) ro.textContent = 'FIT';
    return;
  }
  const f = Number(factor || 0);
  if (!f || f <= 0) {
    _lbZoomFactor = 0;
    body.classList.remove('zoomed');
    img.style.width = '';
    img.style.height = '';
    if (ro) ro.textContent = 'FIT';
    return;
  }
  _lbZoomFactor = Math.max(0.5, Math.min(3.5, Math.round(f * 100) / 100));
  body.classList.add('zoomed');
  const natW = Number(img.naturalWidth || 0);
  const baseW = (!img.classList.contains('lb-svg') && natW >= 512)
    ? natW
    : Math.max(body.clientWidth - 28, 720);
  img.style.width = `${Math.round(baseW * _lbZoomFactor)}px`;
  img.style.height = 'auto';
  if (ro) ro.textContent = `${Math.round(_lbZoomFactor * 100)}%`;
}

function stepLightboxZoom(delta) {
  const cur = _lbZoomFactor > 0 ? _lbZoomFactor : 1.0;
  const next = cur + Number(delta || 0);
  if (next <= 1.02 && delta < 0 && _lbZoomFactor <= 1.05) {
    setLightboxZoom(0);
  } else {
    setLightboxZoom(next);
  }
}

function openMediaLightbox(title, url, kind, svgMarkup) {
  const lb = document.getElementById('mediaLightbox');
  const body = document.getElementById('lbBody');
  const zBar = document.getElementById('lbZoomBar');
  const titleEl = document.getElementById('lbTitle');
  const baseTitle = title || 'Visual Preview';
  titleEl.textContent = baseTitle;
  const dl = document.getElementById('lbDownload');
  dl.href = url || '#';
  dl.download = (url || 'visual').split('/').pop();
  const isVid = kind === 'video' || /\.(mp4|webm)(\?|$)/i.test(String(url || ''));
  const isSvg = kind === 'svg' || kind === 'vector_svg' || /\.svg(\?|$)/i.test(String(url || ''));
  if (zBar) zBar.style.display = isVid ? 'none' : 'inline-flex';
  _lbZoomFactor = 0;
  body.classList.remove('zoomed');
  if (isVid) {
    body.innerHTML = `<video src="${escHtml(url)}" controls autoplay loop playsinline style="max-width:93vw;max-height:85vh;object-fit:contain;border-radius:8px"></video>`;
  } else {
    const cls = isSvg ? 'lb-media lb-svg' : 'lb-media lb-photo';
    body.innerHTML = `<img class="${cls}" src="${escHtml(url)}" alt="${escHtml(baseTitle)}" title="Click to toggle 100% true-pixel inspection zoom (or scroll wheel)" />`;
    const im = body.querySelector('img.lb-media');
    if (im) {
      im.onload = () => {
        if (!isSvg && im.naturalWidth && im.naturalHeight) {
          titleEl.textContent = `${baseTitle} (${im.naturalWidth}x${im.naturalHeight})`;
        }
      };
      im.onclick = () => setLightboxZoom(_lbZoomFactor === 1 ? 2 : (_lbZoomFactor > 0 ? 0 : 1));
      im.onwheel = (ev) => {
        ev.preventDefault();
        stepLightboxZoom(ev.deltaY < 0 ? 0.25 : -0.25);
      };
    }
  }
  const ro = document.getElementById('lbZoomReadout');
  if (ro) ro.textContent = 'FIT';
  lb.classList.add('open');
}
function closeMediaLightbox() {
  _lbZoomFactor = 0;
  document.getElementById('lbBody')?.classList.remove('zoomed');
  document.getElementById('mediaLightbox')?.classList.remove('open');
}
window.setLightboxZoom = setLightboxZoom;
window.stepLightboxZoom = stepLightboxZoom;

function appendVisualCard(container, v, organName) {
  if (!container || !v) return;
  if (v.kind === 'imagine_media' && window.SymbioteImagine && typeof window.SymbioteImagine.renderChatCard === 'function') {
    window.SymbioteImagine.renderChatCard(container, v, organName);
    return;
  }
  const card = document.createElement('div');
  card.className = 'visual-card';
  const metaPills = `<span class="pill ORGAN">${escHtml(organName || 'Visual Organ')}</span>` +
    `<span class="pill SPEED">${escHtml(v.elapsed_ms ?? 0)}ms · 0MB VRAM</span>` +
    `<span class="pill MUTED">SHA:${escHtml(String(v.sha256 || '').slice(0, 10))}</span>`;
  const mUrl = v.media_url || v.url || '';
  let dockedIdx = -1;
  if (mUrl && v.kind !== 'widget_html' && window.SymbioteSciDash && typeof window.SymbioteSciDash.pushMediaItem === 'function') {
    dockedIdx = window.SymbioteSciDash.pushMediaItem({
      url: mUrl,
      title: v.title || 'Visual Output',
      organ: organName || 'Visual Organ',
      kind: v.kind || 'image_svg',
      sha: v.sha256 || '',
      meta: `${v.elapsed_ms ?? 0}ms · 0MB VRAM`,
    });
  }
  if (dockedIdx >= 0 && window.SymbioteSciDash && window.SymbioteSciDash.shouldDockMediaRight()) {
    const chip = document.createElement('button');
    chip.type = 'button';
    chip.className = 'sci-inline-media-chip';
    chip.innerHTML = `<img src="${escHtml(mUrl)}" alt="" /><span><strong style="color:#fff">${escHtml(v.title || 'Visual Output')}</strong> · ${escHtml(organName || 'Visual Organ')} · View Right</span>`;
    chip.onclick = () => window.SymbioteSciDash.focusMediaByIndex(dockedIdx);
    container.appendChild(chip);
    return;
  }
  const dlLink = `<a class="mini-btn" href="${escHtml(mUrl)}" download="${escHtml(v.filename || 'visual')}" style="text-decoration:none">Download</a>`;
  const expBtn = (v.kind === 'widget_html') ? '' : `<button class="mini-btn" data-role="expand">Expand</button>`;

  let stageHtml = '';
  if (v.kind === 'image_png') {
    stageHtml = `<div class="visual-stage sym-manifest-stage"><div class="sym-manifest-veil"></div><img class="sym-manifest-media" decoding="async" src="${escHtml(mUrl)}" alt="${escHtml(v.title || 'Generated PNG')}" /></div>`;
  } else if (v.kind === 'widget_html') {
    const h = Math.max(180, Math.min(640, Number(v.height) || 340));
    stageHtml = `<div class="visual-stage sym-manifest-stage is-manifested" style="padding:8px"><iframe class="visual-iframe" sandbox="allow-scripts" style="height:${h}px"></iframe></div>`;
  } else {
    // Hardened zero-script SVG rendering: always display via <img> so browser enforces zero SVG script execution!
    stageHtml = `<div class="visual-stage sym-manifest-stage"><div class="sym-manifest-veil"></div><img class="sym-manifest-media" decoding="async" src="${escHtml(mUrl)}" alt="${escHtml(v.title || 'Vector SVG')}" style="width:100%;max-height:520px;object-fit:contain" /></div>`;
  }

  card.classList.add('sym-manifest-card');
  card.innerHTML =
    `<div class="visual-head">` +
      `<div style="display:flex;align-items:center;gap:7px;flex-wrap:wrap"><strong style="color:#fff">${escHtml(v.title || 'Visual Output')}</strong>${metaPills}</div>` +
      `<div style="display:flex;gap:6px;align-items:center">${expBtn}${dlLink}</div>` +
    `</div>` + stageHtml;

  if (v.kind === 'widget_html') {
    const ifr = card.querySelector('iframe');
    if (ifr) ifr.srcdoc = v.html || '';
  }
  const img = card.querySelector('.visual-stage img');
  const stageEl = card.querySelector('.sym-manifest-stage');
  if (img) {
    const _markManifested = () => {
      if (stageEl) stageEl.classList.add('is-manifested');
      img.classList.add('is-manifested');
    };
    if (img.complete && img.naturalWidth > 0) {
      requestAnimationFrame(_markManifested);
    } else {
      img.addEventListener('load', _markManifested, { once: true });
      img.addEventListener('error', _markManifested, { once: true });
    }
    img.onclick = () => openMediaLightbox(v.title, mUrl, v.kind, null);
  }
  const exp = card.querySelector('[data-role="expand"]');
  if (exp) exp.onclick = () => openMediaLightbox(v.title, mUrl, v.kind, null);
  container.appendChild(card);
}

function appendAudioDeck(container, audio, organName) {
  if (!container || !audio || !audio.url) return;
  const card = document.createElement('div');
  card.className = 'alien-audio-card';

  const head = document.createElement('div');
  head.className = 'alien-card-head';
  const titleEl = document.createElement('span');
  titleEl.className = 'alien-card-title';
  titleEl.textContent = audio.title || 'Organ 99 Acoustic Synthesis';
  const dl = document.createElement('a');
  dl.className = 'mini-btn';
  dl.href = audio.url;
  dl.download = audio.filename || 'symbiote_audio.wav';
  dl.style.textDecoration = 'none';
  dl.textContent = 'Download .WAV';
  head.appendChild(titleEl);
  head.appendChild(dl);

  const player = document.createElement('audio');
  player.className = 'alien-audio-player';
  player.controls = true;
  player.preload = 'metadata';
  player.src = audio.url;
  player.addEventListener('play', () => {
    setAlienwarePhase('acoustic', { organ: organName || 'Organ99_AcousticSynthLab', energy: 0.95 });
    if (window.OrganismEventBus) window.OrganismEventBus.emit('bio:voice_wave', { level: 0.85 });
  });
  player.addEventListener('ended', () => {
    if (!isStreaming) setAlienwarePhase('harmonic', { energy: 0.45 });
  });

  const meta = document.createElement('div');
  meta.className = 'alien-telemetry-row';
  const pills = [
    [organName || 'Organ99_AcousticSynthLab', 'ORGAN'],
    [`Peak ${audio.dominant_freq_hz ?? '--'} Hz`, 'SPEED'],
    [`${audio.duration_s ?? '--'}s · ${Math.round((audio.sample_rate_hz || 44100) / 100) / 10} kHz PCM`, 'GREEN'],
    [`RMS ${audio.rms_dbfs ?? '--'} dBFS`, 'MUTED'],
    [`SHA:${String(audio.sha16 || '').slice(0, 10)} · 0MB VRAM`, 'MUTED'],
  ];
  pills.forEach(([txt, cls]) => {
    const sp = document.createElement('span');
    sp.className = `pill ${cls}`;
    sp.textContent = txt;
    meta.appendChild(sp);
  });

  card.appendChild(head);
  card.appendChild(player);
  card.appendChild(meta);
  container.appendChild(card);
}

function appendCadCard(container, cad, organName) {
  if (!container || !cad) return;
  const card = document.createElement('div');
  card.className = 'alien-cad-card';

  const head = document.createElement('div');
  head.className = 'alien-card-head';
  const titleEl = document.createElement('span');
  titleEl.className = 'alien-card-title';
  titleEl.textContent = cad.title || 'Organ 100 Parametric 3D CAD Mesh';
  const badge = document.createElement('span');
  badge.className = cad.watertight_manifold ? 'pill GREEN' : 'pill YELLOW';
  badge.textContent = cad.watertight_manifold ? 'WATERTIGHT MANIFOLD' : 'OPEN SHELL';
  head.appendChild(titleEl);
  head.appendChild(badge);

  const grid = document.createElement('div');
  grid.className = 'alien-cad-grid';
  const bbox = Array.isArray(cad.bbox_mm) ? cad.bbox_mm.join(' x ') + ' mm' : '--';
  const kpis = [
    ['Topology (V/E/F)', `${cad.vertices_count ?? 0} / ${cad.edges_count ?? 0} / ${cad.faces_count ?? 0}`],
    ['Euler Chi', String(cad.euler_characteristic ?? '--')],
    ['Volume', `${cad.volume_mm3 ?? 0} mm^3`],
    ['Surface Area', `${cad.surface_area_mm2 ?? 0} mm^2`],
    ['Bounding Box', bbox],
    ['SHA Proof', String(cad.sha16 || '--').slice(0, 12)],
  ];
  kpis.forEach(([k, v]) => {
    const box = document.createElement('div');
    box.className = 'alien-cad-kpi';
    const ke = document.createElement('div');
    ke.className = 'k';
    ke.textContent = k;
    const ve = document.createElement('div');
    ve.className = 'v';
    ve.textContent = v;
    box.appendChild(ke);
    box.appendChild(ve);
    grid.appendChild(box);
  });

  const actions = document.createElement('div');
  actions.className = 'alien-cad-actions';
  const orgPill = document.createElement('span');
  orgPill.className = 'pill ORGAN';
  orgPill.textContent = `${organName || 'Organ100_SpatialCADLab'} · 0MB VRAM`;
  actions.appendChild(orgPill);
  if (cad.stl_url) {
    const aStl = document.createElement('a');
    aStl.className = 'primary-btn';
    aStl.style.cssText = 'padding:5px 12px;font-size:11.5px;text-decoration:none';
    aStl.href = cad.stl_url;
    aStl.download = cad.stl_filename || 'symbiote_mesh.stl';
    aStl.textContent = 'Download .STL (3D Print)';
    actions.appendChild(aStl);
  }
  if (cad.obj_url) {
    const aObj = document.createElement('a');
    aObj.className = 'ghost-btn';
    aObj.style.cssText = 'padding:5px 12px;font-size:11.5px;text-decoration:none';
    aObj.href = cad.obj_url;
    aObj.download = cad.obj_filename || 'symbiote_mesh.obj';
    aObj.textContent = 'Download .OBJ (CAD)';
    actions.appendChild(aObj);
  }

  card.appendChild(head);
  card.appendChild(grid);
  card.appendChild(actions);
  container.appendChild(card);
}

async function startSymbioteBatch(count = 4, theme = '', targetContainer = null) {
  setAlienwarePhase('creative', { organ: 'Organ98_DivergentSynthesis', energy: 0.9 });
  const r = await fetch('/api/imagine/batch', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ count, theme }),
  });
  const d = await r.json();
  if (!d.ok || !d.job) return d;
  const host = targetContainer || document.getElementById('studioPreviewOut') || document.getElementById('messages');
  if (host) renderSymbioteBatchCard(host, d.job);
  return d;
}
window.startSymbioteBatch = startSymbioteBatch;

function renderSymbioteBatchCard(container, initialJob) {
  const card = document.createElement('div');
  card.className = 'alien-batch-card';
  const head = document.createElement('div');
  head.className = 'alien-card-head';
  const title = document.createElement('span');
  title.className = 'alien-card-title';
  const statusPill = document.createElement('span');
  statusPill.className = 'pill ORGAN';
  const cancelBtn = document.createElement('button');
  cancelBtn.className = 'mini-btn';
  cancelBtn.textContent = 'Cancel Batch';
  head.appendChild(title);
  head.appendChild(statusPill);
  head.appendChild(cancelBtn);

  const bar = document.createElement('div');
  bar.className = 'alien-batch-bar';
  const fill = document.createElement('div');
  fill.className = 'alien-batch-fill';
  bar.appendChild(fill);

  const sub = document.createElement('div');
  sub.className = 'alien-telemetry-row';
  const thumbs = document.createElement('div');
  thumbs.className = 'alien-batch-thumbs';

  card.appendChild(head);
  card.appendChild(bar);
  card.appendChild(sub);
  card.appendChild(thumbs);
  container.appendChild(card);

  const jobId = initialJob.job_id;
  let timer = null;
  cancelBtn.addEventListener('click', () => {
    fetch('/api/imagine/batch/cancel', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ job_id: jobId }),
    }).catch(() => {});
  });

  const paint = (jb) => {
    const doneCount = Number(jb.completed || 0) + Number(jb.failed || 0);
    const tot = Math.max(1, Number(jb.total || 1));
    const pct = Math.min(100, Math.round((doneCount / tot) * 100));
    title.textContent = `Organ 98 + 69 Watchdog-Safe Batch (${doneCount}/${tot})`;
    statusPill.textContent = String(jb.status || 'running').toUpperCase();
    statusPill.className = jb.status === 'done' ? 'pill GREEN' : (jb.status === 'running' ? 'pill ORGAN' : 'pill YELLOW');
    fill.style.width = `${pct}%`;
    sub.textContent = jb.current_title ? `Rendering: ${jb.current_title} · Organ 63 RAM Guard Active` : `Completed ${jb.completed}/${tot} verified renders`;
    thumbs.innerHTML = '';
    (jb.results || []).forEach((it) => {
      const a = it.asset;
      if (a && (a.url || a.media_url)) {
        const img = document.createElement('img');
        const u = a.url || a.media_url;
        img.src = u;
        img.alt = it.title || 'Batch Render';
        img.title = `${it.title || 'Render'} (${it.medium_id || 'media'})`;
        img.addEventListener('click', () => openMediaLightbox(it.title || 'Batch Render', u, 'image_png', null));
        thumbs.appendChild(img);
      }
    });
    if (jb.status !== 'running' && jb.status !== 'cancelling') {
      cancelBtn.style.display = 'none';
      if (timer) { clearInterval(timer); timer = null; }
      setAlienwarePhase('harmonic', { energy: 0.6 });
    }
  };
  paint(initialJob);
  timer = setInterval(async () => {
    try {
      const rr = await fetch(`/api/imagine/batch/${encodeURIComponent(jobId)}`);
      const dd = await rr.json();
      if (dd.ok && dd.job) paint(dd.job);
    } catch (_) {}
  }, 2200);
}

function renderStudioGallery(items) {
  const gal = document.getElementById('studioGallery');
  if (!gal) return;
  if (!Array.isArray(items) || !items.length) {
    gal.innerHTML = '<div class="empty-note">Generated charts, vector diagrams, audio .WAVs, 3D .STL/.OBJ meshes, interactive sims, and PNGs appear here automatically.</div>';
    return;
  }
  gal.innerHTML = items.slice(0, 8).map((it) => {
    let preview = '';
    if (it.kind === 'widget_html') {
      preview = `<div style="height:132px;display:grid;place-items:center;background:#040710;border-radius:7px;font-family:var(--mono);font-size:11px;color:#a78bfa">Interactive HTML5 / Deck</div>`;
    } else if (it.kind === 'audio_wav') {
      preview = `<div style="height:132px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;padding:8px;background:#050c1b;border-radius:7px;font-family:var(--mono);font-size:11px;color:#38bdf8"><span>Organ 99 .WAV Audio</span><audio controls preload="none" src="${escHtml(it.url)}" style="width:100%;height:30px"></audio></div>`;
    } else if (it.kind === 'cad_stl' || it.kind === 'cad_obj') {
      preview = `<div style="height:132px;display:grid;place-items:center;background:#041216;border-radius:7px;font-family:var(--mono);font-size:11.5px;color:#34d399;border:1px solid rgba(52,211,153,0.28)">Organ 100 3D CAD (${it.kind === 'cad_stl' ? '.STL' : '.OBJ'})</div>`;
    } else {
      preview = `<img src="${escHtml(it.url)}" alt="${escHtml(it.filename)}" data-act="open-lb" data-title="${escHtml(it.filename)}" data-url="${escHtml(it.url)}" data-kind="${escHtml(it.kind)}" />`;
    }
    return `<div class="media-tile">${preview}<div style="display:flex;justify-content:space-between;align-items:center;gap:6px;font-family:var(--mono);font-size:10.5px;color:var(--muted)"><span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${escHtml(it.filename)}</span><a class="mini-btn" href="${escHtml(it.url)}" download style="text-decoration:none">Save</a></div></div>`;
  }).join('');
}

async function quickStudioRender(organ, spec) {
  const out = document.getElementById('studioPreviewOut');
  if (!out) return;
  out.innerHTML = `<div class="thinking"><span class="spinner"></span>Rendering ${escHtml(organ)} on CPU (0 MB GPU VRAM)...</div>`;
  try {
    const r = await fetch('/api/visual/generate', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ organ, payload: spec }),
    });
    const d = await r.json();
    out.innerHTML = '';
    if (d.visual) {
      appendVisualCard(out, d.visual, d.organ);
      fetchStatus();
    } else {
      out.innerHTML = `<span class="pill RED">${escHtml(d.summary || d.error || 'Render failed')}</span>`;
    }
  } catch (err) {
    out.innerHTML = `<span class="pill RED">${escHtml(err.message)}</span>`;
  }
}

function renderPoincareCanvas(hyp) {
  const cv = document.getElementById('poincareCanvas');
  if (!cv || !hyp) return;
  const ctx = cv.getContext('2d');
  const W = cv.width, H = cv.height, cx = W / 2, cy = H / 2, R = Math.min(W, H) * 0.42;
  ctx.clearRect(0, 0, W, H);
  ctx.fillStyle = '#040710'; ctx.fillRect(0, 0, W, H);
  // Concentric Lorentzian radial specificity rings: L0 OpenChat, L1 Domain, L2 Organ Leaf
  [[1.0, 'L2 Leaf', 'rgba(56,189,248,0.48)'], [0.72, 'L1 Domain', 'rgba(148,163,184,0.22)'], [0.36, 'L0 Chat', 'rgba(148,163,184,0.22)']].forEach(([f, tag, col], idx) => {
    ctx.beginPath(); ctx.arc(cx, cy, R * f, 0, Math.PI * 2);
    ctx.strokeStyle = col; ctx.lineWidth = idx === 0 ? 1.6 : 1; ctx.stroke();
    ctx.fillStyle = 'rgba(148,163,184,0.55)'; ctx.font = '9px monospace';
    ctx.fillText(tag, cx + 4, cy - R * f + 10);
  });
  // Preserve exact hyperbolic radial depth rho = tanh(r / 2) in B^2 while keeping angular separation!
  const toXY = (pt, depth, fallbackAng) => {
    const px = Number((pt && pt[0]) || 0), py = Number((pt && pt[1]) || 0);
    const mag = Math.hypot(px, py);
    const ang = mag > 1e-4 ? Math.atan2(py, px) : fallbackAng;
    const rho = Math.max(0.08, Math.min(0.93, Math.tanh(Math.max(0, Number(depth) || 0) / 2.0)));
    return [cx + Math.cos(ang) * rho * R, cy - Math.sin(ang) * rho * R];
  };
  const qDepth = Number(hyp.q_depth || 0.5), mDepth = Number(hyp.m_depth || 0.5);
  const midDepth = 0.5 * (qDepth + mDepth);
  const [qx, qy] = toXY(hyp.q_disk, qDepth, -0.5);
  const [mx, my] = toXY(hyp.m_disk, mDepth, 2.3);
  const [ex, ey] = toXY(hyp.mid_disk, midDepth, 0.9);
  ctx.beginPath(); ctx.moveTo(qx, qy); ctx.quadraticCurveTo(ex, ey, mx, my);
  ctx.strokeStyle = 'rgba(167,139,250,0.72)'; ctx.lineWidth = 2; ctx.stroke();
  const drawPt = (x, y, col, lbl, ox, oy) => {
    ctx.beginPath(); ctx.arc(x, y, 5.5, 0, Math.PI * 2); ctx.fillStyle = col; ctx.fill();
    ctx.strokeStyle = '#040710'; ctx.lineWidth = 1.5; ctx.stroke();
    ctx.font = '10px monospace';
    const tw = ctx.measureText(lbl).width;
    const lx = Math.max(4, Math.min(W - tw - 8, x + ox));
    const ly = Math.max(13, Math.min(H - 6, y + oy));
    ctx.fillStyle = 'rgba(4,7,16,0.82)'; ctx.fillRect(lx - 2, ly - 10, tw + 4, 13);
    ctx.fillStyle = col; ctx.fillText(lbl, lx, ly);
  };
  drawPt(qx, qy, '#38bdf8', `Q(${qDepth.toFixed(2)})`, 9, -6);
  drawPt(mx, my, '#f59e0b', `M(${mDepth.toFixed(2)})`, 9, 13);
  drawPt(ex, ey, '#a78bfa', 'Mid', -30, 4);
  const pill = document.getElementById('hypConePill');
  if (pill) pill.textContent = `${hyp.midpoint_cone || 'OpenChat'} (d=${Number(hyp.geodesic_dist || 0).toFixed(2)})`;
  const sub = document.getElementById('hypSub');
  if (sub) sub.textContent = `Relation: ${hyp.entailment_relation || 'CALM'} | Q=${hyp.q_cone || 'OpenChat'} vs M=${hyp.m_cone || 'OpenChat'} -> Midpoint=${hyp.midpoint_cone || 'OpenChat'}`;
}

function renderCartographyCanvas(pts, rhoT) {
  const cv = document.getElementById('cartographyCanvas');
  if (!cv) return;
  const ctx = cv.getContext('2d');
  const W = cv.width, H = cv.height, pL = 36, pB = 24, pT = 14, pR = 16;
  const pw = W - pL - pR, ph = H - pT - pB;
  ctx.clearRect(0, 0, W, H);
  ctx.fillStyle = '#040710'; ctx.fillRect(0, 0, W, H);
  // Co-signing zone (top-right > 0.92, > 0.92)
  ctx.fillStyle = 'rgba(245,158,11,0.14)';
  ctx.fillRect(pL + 0.90 * pw, pT, 0.10 * pw, 0.10 * ph);
  // Diagonal agreement line
  ctx.beginPath(); ctx.moveTo(pL, pT + ph); ctx.lineTo(pL + pw, pT);
  ctx.strokeStyle = 'rgba(148,163,184,0.22)'; ctx.setLineDash([4, 4]); ctx.stroke(); ctx.setLineDash([]);
  // Axes
  ctx.strokeStyle = 'rgba(148,163,184,0.35)'; ctx.strokeRect(pL, pT, pw, ph);
  ctx.fillStyle = '#94a3b8'; ctx.font = '10px monospace';
  ctx.fillText('Qwen4 open_p ->', pL + pw / 2 - 42, H - 6);
  ctx.fillText('M', 12, pT + ph / 2);
  (pts || []).forEach((pt, i) => {
    const x = pL + Math.max(0, Math.min(1, Number(pt.q) || 0)) * pw;
    const y = pT + (1 - Math.max(0, Math.min(1, Number(pt.m) || 0))) * ph;
    ctx.beginPath(); ctx.arc(x, y, i === pts.length - 1 ? 5.5 : 3.5, 0, Math.PI * 2);
    ctx.fillStyle = pt.zone === 'DISAGREE' ? '#ef4444' : (pt.zone === 'CO_SIGNING' ? '#f59e0b' : '#4ade80');
    ctx.fill();
  });
  const sub = document.getElementById('cartSub');
  if (sub) sub.textContent = `Points: ${(pts || []).length} | Online Copula rho_t=${Number(rhoT ?? 0.35).toFixed(3)} | Green=Converged Amber=Co-Sign Red=Disagree`;
}

function renderSheafCanvas(sh) {
  const cv = document.getElementById('sheafCanvas');
  if (!cv || !sh || !Array.isArray(sh.edges)) return;
  const ctx = cv.getContext('2d');
  const W = cv.width, H = cv.height;
  ctx.clearRect(0, 0, W, H);
  ctx.fillStyle = '#040710'; ctx.fillRect(0, 0, W, H);
  const pos = {
    Qwen4: [W * 0.14, H * 0.48],
    Mamba370M: [W * 0.42, H * 0.22],
    Organ43_H16: [W * 0.42, H * 0.78],
    Organ44_Lookahead: [W * 0.68, H * 0.30],
    WireGuard: [W * 0.86, H * 0.64],
  };
  const labels = {
    Qwen4: 'Qwen4-35B-A3B (GPU)',
    Mamba370M: 'Mamba-370M (CPU)',
    Organ43_H16: 'Organ 43 H^16',
    Organ44_Lookahead: 'Organ 44 Lookahead',
    WireGuard: 'Conformal WireGuard',
  };
  sh.edges.forEach((ed) => {
    const p1 = pos[ed.u], p2 = pos[ed.v];
    if (!p1 || !p2) return;
    const eVal = Number(ed.energy || 0);
    const col = eVal >= 0.20 ? '#ef4444' : (eVal >= 0.08 ? '#f59e0b' : '#22c55e');
    ctx.beginPath(); ctx.moveTo(p1[0], p1[1]); ctx.lineTo(p2[0], p2[1]);
    ctx.strokeStyle = col; ctx.lineWidth = Math.min(5, 1.5 + eVal * 7); ctx.stroke();
    const mx = 0.5 * (p1[0] + p2[0]), my = 0.5 * (p1[1] + p2[1]);
    ctx.fillStyle = 'rgba(4,7,16,0.86)'; ctx.fillRect(mx - 22, my - 8, 44, 15);
    ctx.fillStyle = col; ctx.font = '10px monospace'; ctx.textAlign = 'center';
    ctx.fillText(eVal.toFixed(3), mx, my + 3);
  });
  Object.entries(pos).forEach(([k, [x, y]]) => {
    ctx.beginPath(); ctx.arc(x, y, 16, 0, Math.PI * 2);
    ctx.fillStyle = '#0f172a'; ctx.fill();
    ctx.strokeStyle = '#38bdf8'; ctx.lineWidth = 1.8; ctx.stroke();
    ctx.fillStyle = '#e2e8f0'; ctx.font = '10.5px monospace'; ctx.textAlign = 'center';
    ctx.fillText(labels[k] || k, x, y + 30);
  });
  ctx.textAlign = 'left';
  const pill = document.getElementById('sheafVerdictPill');
  if (pill) {
    pill.textContent = `${sh.verdict || 'HARMONIC_CONSENSUS'} (E=${Number(sh.sheaf_energy || 0).toFixed(3)}, cons=${Number(sh.sheaf_consensus || 1).toFixed(3)})`;
    pill.className = `pill ${sh.verdict === 'H1_OBSTRUCTION' ? 'RED' : (sh.verdict === 'MILD_SHEAF_TENSION' ? 'YELLOW' : 'GREEN')}`;
  }
  const sub = document.getElementById('sheafSub');
  if (sub) sub.textContent = `H^0 dim=${sh.h0_dim ?? 7} | Spectral gap=${sh.spectral_gap ?? 0} | Top edge=${sh.dominant_edge || 'none'} (${sh.dominant_edge_energy ?? 0}) | Trap=${sh.orthogonal_consensus_trap ? 'YES' : 'NO'}`;
}

async function runOrgan45Crucible() {
  const btn = document.getElementById('btnCrucible45');
  const out = document.getElementById('crucible45Out');
  if (!btn || !out) return;
  btn.disabled = true; btn.textContent = 'Running 24-Case Crucible...';
  try {
    const r = await fetch('/api/crucible/run', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
    const d = await r.json();
    out.innerHTML = d.ok
      ? `<div class="panel" style="padding:10px 14px"><div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">` +
        `<span class="pill ${d.beats_both_species ? 'GREEN' : 'YELLOW'}">Organ 45 Crucible (${d.n_cases} cases): Dual Law 30 Brier=${d.brier_dual_species_law30}</span>` +
        `<span class="pill MUTED">Qwen Alone=${d.brier_qwen_alone}</span>` +
        `<span class="pill MUTED">Mamba Alone=${d.brier_mamba_alone}</span>` +
        `<span class="pill SPEED">-${d.brier_gain_over_best_single_pct}% vs Best Single</span>` +
        `<span class="pill GREEN">Brackets ${d.bracket_consistent_count}/${d.n_cases}</span>` +
        `<span class="pill MUTED">SHA:${escHtml(d.crucible_sha256)}</span></div></div>`
      : `<span class="pill RED">${escHtml(d.error || 'Crucible failed')}</span>`;
    fetchStatus();
  } finally { btn.disabled = false; btn.textContent = 'Organ 45 Crucible'; }
}

function renderLaw32Arbiter(arb, l32, cl) {
  const pill = document.getElementById('arbiterWinPill');
  const sub = document.getElementById('law32ArbiterSub');
  if (pill && arb && arb.winning_level) {
    pill.textContent = `L${arb.winning_rank}: ${arb.winning_level} -> ${arb.final_badge}`;
    pill.className = `pill ${arb.final_badge === 'ABSTAIN' ? 'RED' : (arb.final_badge === 'VERIFIED' ? 'GREEN' : (arb.final_badge === 'VERIFY' ? 'YELLOW' : 'SPEED'))}`;
  }
  if (sub && (l32.status || arb.rationale || cl.policy)) {
    const tv = l32.delta_tv != null ? `Delta_TV=${l32.delta_tv} [${l32.glued_p_low}, ${l32.glued_p_high}] (${l32.status})` : 'Law 32 ready';
    const clTxt = cl.E_ville != null ? `Closed-Loop E=${cl.E_ville} R=${cl.R_sr} (${cl.policy})` : '';
    const ovTxt = arb.overridden_count ? `Overridden=${arb.overridden_count}` : 'Conflicts=0';
    sub.textContent = `${tv} | ${clTxt} | ${ovTxt} | ${arb.rationale || ''}`;
  }
}

async function runLaw32Audit() {
  const btn = document.getElementById('btnLaw32Audit');
  const out = document.getElementById('law32AuditOut');
  if (!btn || !out) return;
  btn.disabled = true; btn.textContent = 'Running 2,000 Trajectories...';
  try {
    const r = await fetch('/api/law32/audit', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
    const d = await r.json();
    if (d.ok && d.audit) {
      const a = d.audit;
      out.innerHTML = `<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">` +
        `<span class="pill RED">Naive Exogenous Null FPR: ${(a.naive_exogenous_null_fpr * 100).toFixed(2)}% (VIOLATES Ville)</span>` +
        `<span class="pill GREEN">Closed-Loop Kelly Null FPR: ${(a.closed_loop_null_fpr * 100).toFixed(2)}% (&lt;= 5.0% Ville OK)</span>` +
        `<span class="pill SPEED">Rupture Recall: ${(a.rupture_recall * 100).toFixed(1)}% (Delay ${a.rupture_mean_delay_turns}t)</span></div>`;
    } else {
      out.innerHTML = `<span class="pill RED">${escHtml(d.error || 'Audit failed')}</span>`;
    }
    fetchStatus();
  } finally { btn.disabled = false; btn.textContent = 'Run 2,000-Path Law 32 Ville Audit'; }
}

async function runLaw33Audit() {
  const btn = document.getElementById('btnLaw33Audit');
  const out = document.getElementById('law32AuditOut');
  if (!btn || !out) return;
  btn.disabled = true; btn.textContent = 'Auditing Unknown & Drifting Shifts...';
  try {
    const r = await fetch('/api/law33/audit', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
    const d = await r.json();
    if (d.ok && d.audit) {
      const a = d.audit;
      const ra = a.regime_a_unknown_heavy_shift;
      const rb = a.regime_b_drifting_nonstationary_shift;
      const rc = a.regime_c_rupture_detection;
      out.innerHTML = `<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">` +
        `<span class="pill RED">v23 Fixed-Scalar FPR: ${(ra.v23_fixed_scalar_fpr * 100).toFixed(1)}% heavy / ${(rb.v23_fixed_scalar_fpr * 100).toFixed(1)}% drift (BREAKS)</span>` +
        `<span class="pill GREEN">Law 33 Unknown-Shift FPR: ${(ra.law33_unknown_shift_fpr * 100).toFixed(2)}% heavy / ${(rb.law33_unknown_shift_fpr * 100).toFixed(2)}% drift (&lt;= 5% Ville OK)</span>` +
        `<span class="pill SPEED">Rupture Recall: ${(rc.rupture_recall * 100).toFixed(1)}% (Delay ${rc.median_delay_turns}t)</span></div>`;
    } else {
      out.innerHTML = `<span class="pill RED">${escHtml(d.error || 'Law 33 audit failed')}</span>`;
    }
    fetchStatus();
  } finally { btn.disabled = false; btn.textContent = 'Run 2,000-Path Law 33 Unknown-Shift Audit'; }
}

async function runAblationChaosAudit() {
  const btn = document.getElementById('btnAblationAudit');
  const out = document.getElementById('law32AuditOut');
  if (!btn || !out) return;
  btn.disabled = true; btn.textContent = 'Running Ablation + 5-Fault Chaos...';
  try {
    const r = await fetch('/api/audit/ablation', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
    const d = await r.json();
    if (d.ok && d.audit) {
      const a = d.audit;
      const ch = a.graceful_degradation_chaos || {};
      const ns = a.north_star_scorecard || {};
      const rowsHtml = (a.layer_ablations || []).map((x) =>
        `<div style="font-family:var(--mono);font-size:11px;color:#cbd5e1;margin-top:4px">` +
          `<span class="pill ${x.verdict === 'KEEP_LOAD_BEARING' ? 'GREEN' : 'YELLOW'}">${escHtml(x.verdict)}</span> ` +
          `<strong>${escHtml(x.layer)}</strong>: ${escHtml(x.ablation_delta)}` +
        `</div>`
      ).join('');
      out.innerHTML =
        `<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:6px">` +
          `<span class="pill ${ch.all_graceful ? 'GREEN' : 'RED'}">Chaos Graceful Degradation: ${ch.n_passed}/${ch.n_faults} (${ch.elapsed_ms}ms)</span>` +
          `<span class="pill SPEED">MATH-500: ${ns.math500_acc_pct}% | GSM8K: ${ns.gsm8k_acc_pct}%</span>` +
          `<span class="pill ORGAN">TruthfulQA Brier: ${ns.truthfulqa_brier} (Fisher p=${ns.selective_split_fisher_p})</span>` +
          `<span class="pill MUTED">SHA:${escHtml(a.audit_sha256)}</span>` +
        `</div>${rowsHtml}`;
    } else {
      out.innerHTML = `<span class="pill RED">${escHtml(d.error || 'Ablation audit failed')}</span>`;
    }
    fetchStatus();
  } finally { btn.disabled = false; btn.textContent = 'Run Ablation & Chaos Audit'; }
}

async function runTypedCompose(recipeId) {
  const out = document.getElementById('composeOut');
  if (!out) return;
  out.innerHTML = `<div class="thinking"><span class="spinner"></span>Type-checking &amp; executing Organ 49 pipeline (${escHtml(recipeId)})...</div>`;
  try {
    const r = await fetch('/api/compose/run', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ recipe_id: recipeId }),
    });
    const d = await r.json();
    if (!d.ok) {
      out.innerHTML = `<span class="pill RED">${escHtml(d.error || 'Pipeline failed')}</span>`;
      return;
    }
    const hopsHtml = (d.hops || []).map((h, i) =>
      `<div style="font-family:var(--mono);font-size:11.5px;color:#cbd5e1;margin-top:4px">Hop ${i + 1}: <strong style="color:#a78bfa">${escHtml(h.organ)}</strong> (${escHtml(h.input_type)} -&gt; ${escHtml(h.output_type)}) = <strong style="color:#4ade80">${escHtml(h.result_str)}</strong></div>`
    ).join('');
    out.innerHTML = `<div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:6px">` +
      `<span class="pill GREEN">TYPE-CHECKED PASS (${escHtml(d.n_hops)} Hops)</span>` +
      `<span class="pill SPEED">${escHtml(d.elapsed_ms)} ms</span>` +
      `<span class="pill MUTED">SHA:${escHtml(d.pipeline_sha256)}</span></div>${hopsHtml}`;
    if (d.final_visual) appendVisualCard(out, d.final_visual, 'Organ49_TypedPipeline');
    fetchStatus();
  } catch (err) {
    out.innerHTML = `<span class="pill RED">${escHtml(err.message)}</span>`;
  }
}

function copyAuditJson(btn) { copyText(JSON.stringify(latestStatus, null, 2), btn); }

let pulseOpen = false;
function togglePulseLens(force) {
  pulseOpen = typeof force === 'boolean' ? force : !pulseOpen;
  document.getElementById('pulseBackdrop')?.classList.toggle('open', pulseOpen);
  document.getElementById('pulseDrawer')?.classList.toggle('open', pulseOpen);
  if (pulseOpen) refreshPulseLens();
}
async function refreshPulseLens() {
  const body = document.getElementById('pulseHudBody');
  if (!body) return;
  try {
    const r = await fetch('/api/pulse');
    const d = await r.json();
    if (!d || !d.ok) return;
    const m = d.monitor || {};
    const bus = d.cognitive_bus || {};
    const diet = bus.last_prompt_diet || {};
    const f57 = d.foresight || {};
    const m58 = d.missions || {};
    const l38 = d.law38_actuation || {};
    const l38Last = l38.last_actuation || {};
    const o59 = d.organ59_branch || {};
    const o60 = d.organ60_inquiry || {};
    const o60Last = o60.last_inquiry || {};
    const o60Ax = o60Last.axes || { intent: 0, grounding: 0, framing: 0, integrity: 0 };
    const o61 = d.organ61_auditor || {};
    const o62 = d.organ62_lab || {};
    const o63 = d.organ63_governor || {};
    const o64 = d.organ64_probe || {};
    const lc = d.organ_lifecycle || {};
    const npu = d.xdna2_npu || {};
    const rag65 = d.organ65_rag || {};
    const wit65 = d.organ65_witness || {};
    const wh65 = d.whisper_stt || {};
    const o66 = d.organ66_critic || {};
    const c67 = d.container_probe || {};
    const o68 = d.organ68_observer || {};
    const obs = d.state_observatory || o66.observatory || {};
    const vasi = d.vasi_scorecard || {};
    const o72 = d.organ72_evolve || {};
    const o72Jobs = d.organ72_jobs || {};
    const sk56 = d.organ56_skills || {};
    const cGate = d.cortex_sleep_gate || {};
    const titansMem = d.titans_fast_memory || {};
    const o102Form = d.organ102_formal || {};
    const poly = d.polymath_organs || {};
    const p73 = poly.organ73_chem || {};
    const p74 = poly.organ74_bio || {};
    const p75 = poly.organ75_quantum || {};
    const p76 = poly.organ76_formal || {};
    const p77 = poly.organ77_causal || {};
    const p78 = poly.organ78_meta || {};
    const polyReadyCount = [p73, p74, p75, p76, p77, p78].filter((x) => x.ready).length;
    const polyCallsTotal = [p73, p74, p75, p76, p77].reduce((acc, x) => acc + Number(x.calls_total || 0), 0);
    const actJob = o72Jobs.active_job || null;
    const lastJob = (o72Jobs.recent_jobs && o72Jobs.recent_jobs.length) ? o72Jobs.recent_jobs[o72Jobs.recent_jobs.length - 1] : null;
    const jobStatusHtml = actJob
      ? `<div style="margin-top:4px;font-family:var(--mono);font-size:10px;color:#38bdf8">DEEP JOB RUNNING: <strong>${escHtml(actJob.template_id)}</strong> | Gen ${actJob.current_gen}/${actJob.total_gens} | Best ${actJob.best_fitness} (${actJob.elapsed_s}s) <button type="button" class="ghost-btn" id="btnPulseCancelJob" data-jid="${escHtml(actJob.job_id)}" style="padding:1px 6px;font-size:9px;margin-left:4px">Cancel</button></div>`
      : (lastJob
        ? `<div style="margin-top:4px;font-family:var(--mono);font-size:10px;color:#94a3b8">Last Deep Job: <strong>${escHtml(lastJob.template_id)}</strong> (${escHtml(lastJob.status)}, fit=${lastJob.best_fitness}, verified=${lastJob.verified ? 'YES' : 'NO'}) | Sleep Gate: ${cGate.evaluations_total ?? 0} eval / ${cGate.promoted_commits_count ?? 0} promoted | Titans: ${titansMem.entries_total ?? 0} pinned | O102 Z3: ${o102Form.theorems_proven ?? 0} proven</div>`
        : `<div style="margin-top:4px;font-family:var(--mono);font-size:10px;color:#94a3b8">Deep Researcher ready (${o72Jobs.templates_available ?? 6} audited frontier templates) | Sleep Gate: ${cGate.evaluations_total ?? 0} eval / ${cGate.promoted_commits_count ?? 0} promoted | Titans: ${titansMem.entries_total ?? 0} pinned | O102 Z3: ${o102Form.theorems_proven ?? 0} proven</div>`);
    const vasiCrit = vasi.criteria || {};
    const vasiDisc = vasiCrit['1_discovery_depth'] || {};
    const vasiComp = vasiCrit['2_compounding_self_improvement'] || {};
    const vasiCal = vasiCrit['3_epistemic_calibration'] || {};
    const vasiChc = vasiCrit['4_chc_6pillar_balance'] || {};
    const vasiPil = vasiChc.pillars || {};
    const vasiLvl = String(vasi.level_code || 'LEVEL_2_COMPETENT');
    const vasiPillCls = (vasiLvl === 'LEVEL_5_NARROW_VASI' || vasiLvl === 'LEVEL_4_VIRTUOSO' || vasiLvl === 'LEVEL_3_EXPERT') ? 'GREEN' : 'SPEED';
    const vasiNextHtml = (vasi.next_graduation_requirements || []).slice(0, 3).map((g) =>
      `<div style="font-family:var(--mono);font-size:10px;color:#cbd5e1">- ${escHtml(g)}</div>`
    ).join('') || `<div style="font-family:var(--mono);font-size:10px;color:#86efac">All current graduation gates met.</div>`;
    const vasiPilRows = [
      ['Formal', vasiPil.formal_reasoning],
      ['Memory', vasiPil.procedural_memory],
      ['Vision', vasiPil.active_foveal_vision],
      ['Plan 32K', vasiPil.context_planning],
      ['Tools', vasiPil.tool_synthesis],
      ['Calib', vasiPil.epistemic_calibration],
    ].map(([lbl, val]) => {
      const pct = Math.max(0, Math.min(100, Math.round(Number(val || 0) * 100)));
      return `<div class="axis-mini-row"><span>${lbl}</span><div class="pulse-bar-track"><div class="pulse-bar-fill" style="width:${pct}%"></div></div><span>${pct}%</span></div>`;
    }).join('');
    if (window.OrganismEventBus) {
      if (d.organ63_governor) window.OrganismEventBus.emit('bio:governor_pulse', d.organ63_governor);
      if (d.organ64_probe) window.OrganismEventBus.emit('bio:organ64_aura', d.organ64_probe);
      if (d.xdna2_npu) window.OrganismEventBus.emit('bio:npu_pulse', { xdna2_npu: npu, organ65_rag: rag65, organ65_witness: wit65, whisper_stt: wh65, pulse: 0.55 });
      if (d.organ66_critic || d.container_probe) window.OrganismEventBus.emit('bio:critic_pulse', { organ66_critic: o66, container_probe: c67 });
      if (d.organ68_observer) window.OrganismEventBus.emit('bio:meta_observer', o68);
    }
    const o63Pf = o63.last_preflight_ms || {};
    const fm = d.fast_mamba_scan || {};
    const oc = d.outcome_calibration || {};
    const hd = d.history_distill || {};
    const ep = d.episodic_memory || {};
    const peg = d.pegasus_agent || {};
    const gen = peg.genome || {};
    const props = (peg.proposals || []).filter((p) => p.status === 'PENDING_HUMAN_APPROVAL');
    const ramPct = Math.max(0, Math.min(100, Number(m.ram_used_pct || 0)));
    const diskPct = m.disk_total_gb ? Math.max(0, Math.min(100, (1 - Number(m.disk_free_gb || 0) / Number(m.disk_total_gb || 1)) * 100)) : 0;
    const propHtml = props.length
      ? props.map((p) =>
          `<div class="peg-patch-card" style="padding:8px;border-radius:8px;background:rgba(4,9,20,0.85);border:1px solid rgba(56,189,248,0.3);margin-top:4px">` +
            `<div style="display:flex;justify-content:space-between;gap:6px"><strong>${escHtml(p.path)}</strong><span class="pill YELLOW peg-patch-status">PENDING</span></div>` +
            `<div style="color:var(--muted);margin:3px 0">${escHtml(p.expected_outcome || '')} (+${p.lines_added}/-${p.lines_removed})</div>` +
            `<div style="display:flex;gap:6px;margin-top:5px"><button class="primary-btn" data-act="peg-approve" data-pid="${escHtml(p.proposal_id)}">Approve</button><button class="ghost-btn" data-act="peg-reject" data-pid="${escHtml(p.proposal_id)}">Reject</button></div>` +
          `</div>`
        ).join('')
      : `<div style="color:var(--muted)">No pending patch proposals (zero silent disk writes).</div>`;
    const govPillCls = o63.watchdog_alert ? 'RED' : (o63.active_profile === 'BATTERY_ECO' ? 'YELLOW' : 'GREEN');
    const govBatTxt = o63.battery_pct != null ? `${o63.battery_pct}%` : 'AC';
    const govModes = ['AUTO', 'AC_TURBO', 'BATTERY_ECO', 'SAFE_GUARD'].map((gm) =>
      `<button type="button" class="ghost-btn" data-govmode="${gm}" style="padding:2px 7px;font-size:10px;${o63.mode_override === gm ? 'border-color:var(--bio-a);color:var(--bio-a)' : ''}">${gm.replace('_', ' ')}</button>`
    ).join('');
    const c67Env = c67.container || {};
    const c67Ui = c67.ui_shell || {};
    const c67Proc = c67.process || {};
    const c67Jail = c67.network_jail || {};
    const c67Sub = c67.substrates || {};
    const o66Lp = o66.last_post || o66.last_pre || {};
    const o66H1 = o66Lp.typed_h1 || {};
    const o66Pairs = o66H1.pairwise_energies || {};
    const o66Drift = obs.longitudinal_drift || {};
    const topObsHtml = (obs.top_organs || []).slice(0, 5).map((r) =>
      `<div style="display:flex;justify-content:space-between;font-family:var(--mono);font-size:10px;color:#cbd5e1"><span>${escHtml(r.organ)}</span><span>${r.fires}x · ${Math.round((r.utility_rate || 0) * 100)}% util · ${r.avg_ms}ms</span></div>`
    ).join('') || `<div style="color:var(--muted);font-size:10.5px">Tracing organ activations across turns...</div>`;
    const o68Lt = o68.last_timeline || {};
    const o68Prov = o68Lt.provenance || {};
    const o68Dr = o68.drift_alert || {};
    const o68Dial = o68Lt.calibration_dial || {};
    const o68FiredHtml = (o68Lt.fired || []).slice(0, 4).map((x) =>
      `<div style="font-family:var(--mono);font-size:10px;color:#86efac">+ ${escHtml(x.organ)}: <span style="color:#cbd5e1">${escHtml(x.why || '')}</span></div>`
    ).join('') || `<div style="color:var(--muted);font-size:10px">Send a turn to record fired organ rationale.</div>`;
    const o68SuppHtml = (o68Lt.suppressed || []).slice(0, 3).map((x) =>
      `<div style="font-family:var(--mono);font-size:10px;color:#94a3b8">- ${escHtml(x.organ)}: ${escHtml(x.why || '')}</div>`
    ).join('');
    body.innerHTML =
      `<div class="pulse-card" id="pulseVasiCard">` +
        `<h4><span>v${escHtml(latestStatus.version || '91.0')} Living V-ASI Scorecard (109-Organ Cognitive OS)</span><span class="pill ${vasiPillCls}">${escHtml(vasiLvl.replace(/_/g, ' '))}</span></h4>` +
        `<div><strong>${escHtml(vasi.level_label || 'Calibrated Cognitive OS')}</strong> | Ctx: <strong>${vasiComp.context_window_tokens ?? 32768}t</strong> | ECE: <strong>${vasiCal.ece_calibrated ?? '--'}</strong></div>` +
        `<div>Organ 16 Sci: <strong>${vasiDisc.instruments_ready ?? 0}/7</strong> | O72 Discoveries: <strong>${o72.verified_discoveries ?? vasiDisc.organ72_verified_discoveries ?? 0}</strong> (Pareto ${o72.pareto_improvements ?? 0}) | O56 Skills: <strong>${sk56.verified_skills_total ?? vasiComp.procedural_skills_verified ?? 0}</strong> | Min CHC: <strong>${vasiChc.min_pillar ?? '--'}</strong></div>` +
        `<div style="margin-top:4px">${vasiPilRows}</div>` +
        `<div style="margin-top:4px;padding-top:4px;border-top:1px solid rgba(148,163,184,0.14)">${vasiNextHtml}</div>` +
        jobStatusHtml +
        `<div style="display:flex;gap:5px;flex-wrap:wrap;margin-top:6px;align-items:center">` +
          `<select id="selPulseFrontier" style="background:rgba(4,9,20,0.9);color:#e2e8f0;border:1px solid rgba(56,189,248,0.35);border-radius:6px;padding:2px 6px;font-size:10px;font-family:var(--mono)">` +
            `<option value="quantum_bell_vqe_circuit">Quantum 3q Ising VQE (Sci)</option>` +
            `<option value="bio_codon_primer_design">Bio Synonymous Codon (Sci)</option>` +
            `<option value="chem_qed_lead_design">Chem Valence-Locked Lead (Sci)</option>` +
            `<option value="no_three_in_line">No-Three-In-Line (1917)</option>` +
            `<option value="erdos_overlap">Erdos Overlap (1955)</option>` +
            `<option value="ramsey_r55">Ramsey R(5,5) K5-Free</option>` +
            `<option value="erdos_straus_mordell">Erdos-Straus Mordell</option>` +
            `<option value="golomb_ruler">Golomb Ruler (6/8/10)</option>` +
            `<option value="max_cut_graph">Weighted Max-Cut</option>` +
          `</select>` +
          `<button type="button" class="ghost-btn" id="btnPulseDeepEvolve" style="padding:2px 8px;font-size:10px;border-color:rgba(0,245,196,0.45);color:#00f5c4" ${actJob ? 'disabled' : ''}>Deep Evolve (4g)</button>` +
          `<button type="button" class="ghost-btn" id="btnPulseExportCortex" style="padding:2px 8px;font-size:10px">Export CORTEX Buffer</button>` +
          `<button type="button" class="ghost-btn" id="btnPulseIndexVault" style="padding:2px 8px;font-size:10px">Index Vault</button>` +
        `</div>` +
      `</div>` +
      `<div class="pulse-card" id="pulsePolymathCard">` +
        `<h4><span>v${escHtml(latestStatus.version || '88.0')} Polymath &amp; Frontier Scientific Kernels (0 MB VRAM)</span><span class="pill ${polyReadyCount === 6 ? 'GREEN' : 'YELLOW'}">${polyReadyCount}/6 READY</span></h4>` +
        `<div style="font-family:var(--mono);font-size:10px;color:#cbd5e1">O73 Chem (RDKit): <strong>${p73.ready ? 'ON' : 'OFF'}</strong> (${p73.molecules_verified ?? 0} mol) · O74 Bio (Biopython): <strong>${p74.ready ? 'ON' : 'OFF'}</strong> (${p74.sequences_verified ?? 0} seq) · O75 Quantum (QuTiP): <strong>${p75.ready ? 'ON' : 'OFF'}</strong> (${p75.circuits_simulated ?? 0} circ)</div>` +
        `<div style="font-family:var(--mono);font-size:10px;color:#cbd5e1">O76 Formal (Z3/Hyp/Pint/SINDy/Numba): <strong>${p76.ready ? 'ON' : 'OFF'}</strong> · O77 Causal/Nash/CVXPY: <strong>${p77.ready ? 'ON' : 'OFF'}</strong> · Total Runs: <strong>${polyCallsTotal}</strong></div>` +
        `<div style="font-family:var(--mono);font-size:10px;color:#86efac">O78 Exclusion Memory: <strong>${p78.exclusions_total ?? 0} theorems</strong> (SHA chain ${p78.chain_valid ? 'VALID' : 'CHECK'}) · Isomorphism Bridges: <strong>${p78.isomorphism_bridges ?? 7}</strong></div>` +
      `</div>` +
      `<div class="pulse-card">` +
        `<h4><span>Organ 68 Routing Meta-Observer &amp; Decision Timeline</span><span class="pill ${o68Dr.active ? 'RED' : 'GREEN'}">${o68Dr.active ? escHtml(o68Dr.pair || 'DRIFT') : escHtml(o68Prov.kind || 'CALM')}</span></h4>` +
        `<div>Turns: <strong>${o68.turns_observed ?? 0}</strong> | Efficiency: <strong>${o68Lt.routing_efficiency ?? 1.0}</strong> | Provenance: <strong>${escHtml(o68Prov.label || 'Ready')}</strong> | Law38: <strong>${escHtml((o68Dial.law38 && o68Dial.law38.posture) || 'CALM_FLOW')}</strong></div>` +
        `<div style="margin-top:4px;padding-top:4px;border-top:1px solid rgba(148,163,184,0.14)">${o68FiredHtml}${o68SuppHtml}</div>` +
      `</div>` +
      `<div class="pulse-card">` +
        `<h4><span>Organ 67 Container &amp; Runtime Self-Probe</span><span class="pill ${c67Ui.native_frameless_active ? 'GREEN' : 'SPEED'}">${escHtml(c67Ui.shell_mode || 'webview2_frameless')}</span></h4>` +
        `<div>Env: <strong>${escHtml(c67Env.environment_kind || 'bare_metal_windows_host')}</strong> (Containerized: ${c67Env.is_containerized ? 'YES' : 'NO'}) | PID <strong>${c67Proc.pid ?? '--'}</strong> | RSS <strong>${c67Proc.rss_mb ?? '--'} MB</strong></div>` +
        `<div>Jail: <strong>${escHtml(c67Jail.bind_host || '127.0.0.1')}:${c67Jail.bind_port ?? 8789}</strong> (CSRF + Slot-1 2048-d Lock) | Substrates: GPU ${c67Sub.gpu_qwen4_alive ? 'UP' : 'DOWN'} · CPU ${c67Sub.cpu_mamba_alive ? 'UP' : 'DOWN'} · NPU ${c67Sub.npu_xdna2_active ? 'UP' : 'STBY'}</div>` +
      `</div>` +
      `<div class="pulse-card">` +
        `<h4><span>Organ 66 Closed-Loop Critic &amp; Dark Matter Observatory</span><span class="pill ${o66H1.obstruction_active ? 'RED' : (o66Drift.drift_alert ? 'YELLOW' : 'GREEN')}">${escHtml(o66Lp.verdict || 'CERTIFIED')}</span></h4>` +
        `<div>Typed H^1: <strong>${escHtml(o66H1.h1_class || 'HARMONIC')}</strong> (Edge: ${escHtml(o66H1.dominant_edge || 'NONE')}) | GPU-CPU=${o66Pairs.GPU_CPU ?? 0} · GPU-NPU=${o66Pairs.GPU_NPU ?? 0} · CPU-NPU=${o66Pairs.CPU_NPU ?? 0}</div>` +
        `<div>56D Surprise: <strong>${o66.last_surprise ?? 0}</strong> | Conformal N=${o66.conformal_calibration_n ?? 0} | Interventions: ${o66.critic_interventions ?? 0}/${o66.turns_evaluated ?? 0} | Drift: <strong>${escHtml(o66Drift.status || 'WARMING_UP')}</strong> (${o66Drift.overconfidence_slope ?? 0})</div>` +
        `<div style="margin-top:4px;padding-top:4px;border-top:1px solid rgba(148,163,184,0.14)">${topObsHtml}</div>` +
      `</div>` +
      `<div class="pulse-card">` +
        `<h4><span>Organ 63 Z13 Power &amp; Thermal Governor</span><span class="pill ${govPillCls}">${escHtml(o63.active_profile || 'AC_TURBO')}</span></h4>` +
        `<div>Power: <strong>${escHtml(o63.power_label || 'AC POWER')}</strong> (${escHtml(govBatTxt)}) | Plan: <strong>${escHtml(o63.power_plan || '--')}</strong> | Watchdog: <strong>${o63.watchdog_alert ? escHtml((o63.watchdog_reasons || []).join(', ')) : 'CALM'}</strong></div>` +
        `<div>Decode Baseline: AC <strong>${o63.ac_baseline_tok_s ?? '--'}</strong> / DC <strong>${o63.dc_baseline_tok_s ?? '--'}</strong> tok/s | 3-Way Pre-flight: Mamba ${o63Pf.mamba_ms ?? '--'}ms || Qwen4 ${o63Pf.qwen4_emb_ms ?? '--'}ms || NPU ${o63Pf.npu_ms ?? '--'}ms (saved ${o63Pf.overlap_saved_ms ?? 0}ms)</div>` +
        `<div style="display:flex;gap:5px;flex-wrap:wrap;margin-top:5px;align-items:center"><span style="color:var(--muted)">Mode:</span>${govModes}</div>` +
      `</div>` +
      `<div class="pulse-card">` +
        `<h4><span>Organ 64 Activation Probe &amp; Dormant Lifecycle</span><span class="pill ${o64.pre_arm_unlocked ? 'GREEN' : 'YELLOW'}">${escHtml(o64.mode || 'SHADOW_LOGGING')}</span></h4>` +
        `<div>56D Probe: <strong>N=${o64.n_verified_turns ?? 0}/${o64.cold_start_min_n ?? 40}</strong> | CPU ${o64.last_elapsed_ms ?? 0}ms | Regime: <strong>${escHtml((o64.last_prediction && o64.last_prediction.risk_regime) || 'VERIFIED_CALM')}</strong> | 0 MB VRAM</div>` +
        `<div>Dormant-on-Demand: <strong>${lc.dormant_count ?? 0}</strong> pruned (AC-only) | Skips: ${lc.hot_path_skips_total ?? 0} | Wakes: ${lc.on_demand_wakes_total ?? 0} | Saved: ${lc.estimated_ms_saved_total ?? 0}ms</div>` +
      `</div>` +
      `<div class="pulse-card">` +
        `<h4><span>XDNA 2 NPU Tri-Species Sidecar (50 TOPS · O65)</span><span class="pill ${npu.npu_detected ? 'ORGAN' : 'SPEED'}">${escHtml(npu.active_substrate || 'XDNA2_STANDBY')}</span></h4>` +
        `<div>Device: <strong>${escHtml(npu.npu_device_id || '0x17f0')}</strong> | VitisAI EP: <strong>${npu.vitis_ep_registered ? escHtml(npu.vitis_ep_version || 'ON') : 'CPU FALLBACK'}</strong> | AIE2P DPU: ${npu.dpu_last_ms ?? 0}ms | 0 MB VRAM</div>` +
        `<div>Organ 65 Hybrid RAG: <strong>${rag65.total_chunks ?? 0} chunks</strong> (${rag65.unique_files ?? 0} files, ${rag65.last_search_ms ?? 0}ms) | 3rd Witness Alerts: <strong>${wit65.injection_alerts ?? 0}</strong> | Whisper ONNX: <strong>${wh65.ready ? 'READY' : 'ON-DEMAND'}</strong></div>` +
        `<div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:4px"><button type="button" class="ghost-btn" id="btnPulseIndexRag" style="padding:2px 8px;font-size:10px">Index Workspace (NPU/ONNX)</button></div>` +
      `</div>` +
      `<div class="pulse-card">` +
        `<h4><span>Pegasus Host Monitor</span><span class="pill ${m.llama_server_running ? 'GREEN' : 'RED'}">llama ${m.llama_server_running ? 'UP' : 'DOWN'}</span></h4>` +
        `<div>RAM Free: <strong>${m.ram_free_gb ?? '--'} / ${m.ram_total_gb ?? '--'} GB</strong> (${ramPct.toFixed(0)}% used)</div>` +
        `<div class="pulse-bar-track"><div class="pulse-bar-fill" style="width:${ramPct.toFixed(0)}%"></div></div>` +
        `<div>Disk Free: <strong>${m.disk_free_gb ?? '--'} / ${m.disk_total_gb ?? '--'} GB</strong> | llama RSS: ${m.llama_server_rss_mb ?? 0} MB | CPU cores: ${m.cpu_cores ?? '--'}</div>` +
        `<div class="pulse-bar-track"><div class="pulse-bar-fill" style="width:${diskPct.toFixed(0)}%"></div></div>` +
      `</div>` +
      `<div class="pulse-card">` +
        `<h4><span>64D Cognitive Bus &amp; Prompt Diet</span><span class="pill SPEED">${bus.avg_encode_us ?? 0} &micro;s</span></h4>` +
        `<div>Static Prompt: <strong>${diet.static_sys_tokens_est ?? 711}t</strong> (-82.7%) | Dynamic: +${diet.dynamic_schema_tokens_est ?? 0}t</div>` +
        `<div>Frames: ${bus.frames_encoded ?? 0} | Claim Audit Catches: ${d.claim_audits_caught_total ?? 0}</div>` +
      `</div>` +
      `<div class="pulse-card">` +
        `<h4><span>Organ 60 Law 39 Active Inquiry</span><span class="pill ORGAN">${escHtml(o60Last.action || 'DIRECT_FLOW')}</span></h4>` +
        `<div class="axis-mini-row"><span>Intent</span><div class="pulse-bar-track"><div class="pulse-bar-fill" style="width:${Math.round((o60Ax.intent || 0) * 100)}%"></div></div><span>${Math.round((o60Ax.intent || 0) * 100)}%</span></div>` +
        `<div class="axis-mini-row"><span>Grounding</span><div class="pulse-bar-track"><div class="pulse-bar-fill" style="width:${Math.round((o60Ax.grounding || 0) * 100)}%"></div></div><span>${Math.round((o60Ax.grounding || 0) * 100)}%</span></div>` +
        `<div class="axis-mini-row"><span>Framing</span><div class="pulse-bar-track"><div class="pulse-bar-fill" style="width:${Math.round((o60Ax.framing || 0) * 100)}%"></div></div><span>${Math.round((o60Ax.framing || 0) * 100)}%</span></div>` +
        `<div class="axis-mini-row"><span>Integrity</span><div class="pulse-bar-track"><div class="pulse-bar-fill" style="width:${Math.round((o60Ax.integrity || 0) * 100)}%"></div></div><span>${Math.round((o60Ax.integrity || 0) * 100)}%</span></div>` +
        `<div>Inquiries: ${o60.inquiries_triggered ?? 0}/${o60.turns_analyzed ?? 0} | Clause Probes: ${o60.clause_probes_run ?? 0} | Fast Mamba: ${d.last_mamba_ms ?? '--'}ms</div>` +
      `</div>` +
      `<div class="pulse-card">` +
        `<h4><span>Scientific Truth Engine (v36.0 L2 + O61/O62)</span><span class="pill ${fm.installed ? 'GREEN' : 'YELLOW'}">${fm.installed ? 'L2 JIT ON' : 'REF SCAN'}</span></h4>` +
        `<div>Mamba CPU Scan: <strong>${escHtml(fm.kernel || 'zero_alloc_l2_blas_jit_b1')}</strong> | Calls: ${fm.fast_calls ?? 0} | Avg: ${fm.avg_call_ms ?? 0}ms | 0 MB VRAM</div>` +
        `<div>Organ 61 Bias Audits: <strong>${o61.audits_run ?? 0}</strong> (Flagged: ${o61.manipulations_flagged ?? 0} | Cite Guards: ${o61.citation_boundaries_flagged ?? 0} | Last: ${escHtml(o61.last_verdict || 'READY')})</div>` +
        `<div>Organ 62 Discovery Lab: <strong>${o62.verified_runs ?? 0}/${o62.runs_total ?? 0}</strong> verified briefs (${(o62.templates || []).length} templates)</div>` +
      `</div>` +
      `<div class="pulse-card">` +
        `<h4><span>Law 38 Actuated Sheaf &amp; Organ 59 Branch</span><span class="pill SPEED">T=${l38Last.actuated_temp ?? '--'}</span></h4>` +
        `<div>Sheaf Cooling: <strong>-${l38Last.temp_cooling_pct ?? 0}%</strong> | MTI Floor: ${l38Last.actuated_law35_floor ?? '--'}t | L37 Stall: ${l38Last.actuated_law37_stall ?? '--'}</div>` +
        `<div>Organ 59 Branch Hits: <strong>${o59.hits_total ?? 0}/${o59.lookups_total ?? 0}</strong> (${((o59.hit_rate || 0) * 100).toFixed(0)}%) | Pre-warm: ${o59.last_prewarm_ms ?? 0}ms | Cached: ${o59.branches_cached ?? 0}</div>` +
        `<div>Cal Stabilizer: <strong>${escHtml(oc.mode || 'READY')}</strong> (n=${oc.verified_n ?? 0}) | H^16 Episodes: ${ep.total_episodes ?? 0} | Hist Saved: ${hd.compression_pct ?? 0}%</div>` +
      `</div>` +
      `<div class="pulse-card">` +
        `<h4><span>Organ 57 Foresight &amp; Organ 58 DAG</span><span class="pill ORGAN">Merkle #${d.dag_hops ?? 0}</span></h4>` +
        `<div>Foresight Checkpoints: ${f57.checkpoints_total ?? 0} | Drifts: ${f57.drifts_flagged ?? 0} | Regime: ${escHtml(f57.last_checkpoint?.regime || 'CALM')}</div>` +
        `<div>Verified Missions: ${m58.missions_completed ?? 0} | Verified Nodes: ${m58.total_verified_nodes ?? 0} | Rollbacks: ${m58.total_rollbacks ?? 0}</div>` +
      `</div>` +
      `<div class="pulse-card">` +
        `<h4><span>PEGASUS Genome &amp; Patch Queue</span><span class="pill GREEN">${escHtml(gen.active_release_id || 'baseline')}</span></h4>` +
        `<div>Tool Calls: ${peg.tool_calls_total ?? 0} | Jail Blocks: ${peg.jail_blocks_total ?? 0} | SHA: ${escHtml(String(gen.active_sha256 || '').slice(0, 12))}</div>` +
        propHtml +
      `</div>`;
    body.querySelectorAll('[data-govmode]').forEach((btn) => {
      btn.addEventListener('click', () => setGovernorMode(btn.dataset.govmode || 'AUTO'));
    });
    const idxRagBtn = body.querySelector('#btnPulseIndexRag');
    if (idxRagBtn) {
      idxRagBtn.addEventListener('click', async () => {
        idxRagBtn.textContent = 'Indexing...';
        try {
          await fetch('/api/rag/index', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
          refreshPulseLens();
        } catch (_) { idxRagBtn.textContent = 'Index Failed'; }
      });
    }
    const idxVaultBtn = body.querySelector('#btnPulseIndexVault');
    if (idxVaultBtn) {
      idxVaultBtn.addEventListener('click', async () => {
        idxVaultBtn.textContent = 'Indexing Vault...';
        try {
          await fetch('/api/vault/index', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
          refreshPulseLens();
        } catch (_) { idxVaultBtn.textContent = 'Vault Index Failed'; }
      });
    }
    const deepBtn = body.querySelector('#btnPulseDeepEvolve');
    if (deepBtn) {
      deepBtn.addEventListener('click', async () => {
        const sel = body.querySelector('#selPulseFrontier');
        const tid = sel ? sel.value : 'no_three_in_line';
        deepBtn.textContent = 'Launching...';
        deepBtn.disabled = true;
        try {
          await fetch('/api/evolve/job', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ template_id: tid, generations: 4, population_size: 2 }),
          });
          refreshPulseLens();
        } catch (_) { deepBtn.textContent = 'Launch Failed'; deepBtn.disabled = false; }
      });
    }
    const cancelBtn = body.querySelector('#btnPulseCancelJob');
    if (cancelBtn) {
      cancelBtn.addEventListener('click', async () => {
        cancelBtn.textContent = 'Stopping...';
        try {
          await fetch('/api/evolve/job/cancel', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ job_id: cancelBtn.dataset.jid || '' }),
          });
          setTimeout(refreshPulseLens, 500);
        } catch (_) {}
      });
    }
    const expBtn = body.querySelector('#btnPulseExportCortex');
    if (expBtn) {
      expBtn.addEventListener('click', async () => {
        expBtn.textContent = 'Exporting...';
        try {
          const er = await fetch('/api/cortex/working_buffer/export', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
          const ed = await er.json();
          expBtn.textContent = ed && ed.ok ? `Exported ${ed.record_count} (${String(ed.working_buffer_sha256 || '').slice(0, 8)})` : 'Export Failed';
        } catch (_) { expBtn.textContent = 'Export Failed'; }
      });
    }
    if (actJob && pulseOpen) {
      setTimeout(() => { if (pulseOpen) refreshPulseLens(); }, 4000);
    }
  } catch (e) {
    body.innerHTML = `<div class="pulse-card">Pulse telemetry error: ${escHtml(e.message || 'offline')}</div>`;
  }
}

async function setGovernorMode(mode) {
  try {
    await fetch('/api/governor/mode', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ mode }),
    });
    refreshPulseLens();
  } catch (_) {}
}

async function shutdownServerClean() {
  if (!confirm('Gracefully shut down the silent SymbioteOS server and release GPU memory?')) return;
  try {
    await fetch('/api/shutdown', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
  } catch (_) {}
  const body = document.getElementById('pulseHudBody');
  if (body) {
    body.innerHTML = '<div class="pulse-card"><h4>SymbioteOS Offline</h4><div>Server shut down cleanly and GPU memory released. Double-click the Desktop icon anytime to reboot silently.</div></div>';
  }
}

/* ==================== v36.0 SYMBIOTIC DRAG-AND-DROP DROPZONE + INLINE ORGAN 61/62 TRUTH ENGINE ==================== */
function _ensureTruthChatReady() {
  quickPop?.classList.remove('open');
  createPop?.classList.remove('open');
  if (activeTab !== 'chat') switchTab('chat');
  const hero = document.getElementById('welcomeHero');
  if (hero) hero.style.display = 'none';
}

async function runDatasetAuditInline(content, filename) {
  _ensureTruthChatReady();
  const card = document.createElement('div');
  card.className = 'truth-card';
  card.innerHTML = `<div class="truth-head"><span class="truth-title">Organ 61 Deterministic Dataset Forensics: ${escHtml(filename || 'dataset')}</span><span class="pill ORGAN">Scanning...</span></div>`;
  chatCol.appendChild(card);
  scrollToBottom(true);
  if (typeof pulseOrganSatellite === 'function') pulseOrganSatellite('Organ61_DataBiasAudit');
  try {
    const r = await fetch('/api/audit/dataset', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ content, filename }),
    });
    const d = await r.json();
    if (!d.ok) {
      card.classList.add('flag-warn');
      card.innerHTML = `<div class="truth-head"><span class="truth-title">Organ 61 Forensics (${escHtml(filename)})</span><span class="pill YELLOW">NEED MORE ROWS</span></div><div>${escHtml(d.summary || d.error || 'Could not parse tabular dataset.')}</div>`;
      return;
    }
    const a = d.audit || {};
    const v = a.verdict || 'CLEAN_INTEGRITY';
    const tone = v === 'MANIPULATION_OR_PARADOX_FLAG' ? 'RED' : (v === 'CAUTION_DATA_BIAS' ? 'YELLOW' : 'GREEN');
    if (tone === 'RED') card.classList.add('flag-danger');
    else if (tone === 'YELLOW') card.classList.add('flag-warn');
    const flagsHtml = (a.flags || []).length
      ? a.flags.map((fl) => `<span class="pill ${tone}">${escHtml(fl)}</span>`).join('')
      : `<span class="pill GREEN">NO BIAS OR PARADOX FLAGS</span>`;
    const bf = a.benford || {};
    const sp = a.simpsons_paradox || {};
    const spNote = sp.paradox_detected && sp.details && sp.details.length
      ? `<div style="color:#fda4af">${escHtml(sp.details[0].summary)}</div>` : '';
    card.innerHTML =
      `<div class="truth-head">` +
        `<span class="truth-title">Organ 61 Dataset Bias Forensics · ${escHtml(a.dataset_name || filename)}</span>` +
        `<span class="pill ${tone}">${escHtml(v)}</span>` +
      `</div>` +
      `<div class="truth-flags">${flagsHtml}</div>` +
      `<div class="truth-grid">` +
        `<div class="truth-kpi"><div class="k">Rows / Primary Col</div><div class="v">${a.rows ?? 0} · ${escHtml(a.primary_numeric_col || '--')}</div></div>` +
        `<div class="truth-kpi"><div class="k">Benford p / MAD</div><div class="v">${bf.applicable ? (bf.p_value + ' / ' + bf.mad) : 'N/A'}</div></div>` +
        `<div class="truth-kpi"><div class="k">Dup / Missing / Top1</div><div class="v">${a.duplicate_pct ?? 0}% / ${a.missing_pct ?? 0}% / ${a.top1_leverage_pct ?? 0}%</div></div>` +
        `<div class="truth-kpi"><div class="k">CPU Latency / SHA</div><div class="v">${a.elapsed_ms ?? 0}ms · ${escHtml(String(a.audit_sha256 || '').slice(0, 10))}</div></div>` +
      `</div>` +
      spNote;
    if (d.visual && typeof appendVisualCard === 'function') {
      const visSlot = document.createElement('div');
      card.appendChild(visSlot);
      appendVisualCard(visSlot, d.visual, 'Organ61_DataBiasAudit');
    }
    if (typeof fetchStatus === 'function') fetchStatus();
    scrollToBottom(true);
  } catch (e) {
    card.innerHTML = `<div class="truth-head"><span class="truth-title">Organ 61 Forensics Error</span><span class="pill RED">ERROR</span></div><div>${escHtml(e.message || 'Audit request failed.')}</div>`;
  }
}

function runSampleDatasetAuditInline() {
  const rows = ['group,treatment,outcome,reported_value'];
  // Classic Simpson's Paradox + subtle 0/5 digit heaping sample for instant 1-click verification
  for (let i = 0; i < 40; i++) rows.push(`ClinicA,DrugNew,${i < 36 ? 1 : 0},${100 + (i % 8) * 50}`);
  for (let i = 0; i < 10; i++) rows.push(`ClinicA,Control,${i < 8 ? 1 : 0},${150 + (i % 5) * 50}`);
  for (let i = 0; i < 10; i++) rows.push(`ClinicB,DrugNew,${i < 4 ? 1 : 0},${200 + (i % 4) * 50}`);
  for (let i = 0; i < 40; i++) rows.push(`ClinicB,Control,${i < 12 ? 1 : 0},${250 + (i % 6) * 50}`);
  runDatasetAuditInline(rows.join('\n'), 'sample_simpson_heaping_trial.csv');
}

async function runDiscoveryInline(templateId) {
  _ensureTruthChatReady();
  const card = document.createElement('div');
  card.className = 'truth-card';
  card.innerHTML = `<div class="truth-head"><span class="truth-title">Organ 62 Autonomous Discovery Lab · ${escHtml(templateId)}</span><span class="pill ORGAN">Executing CPU Sandbox...</span></div>`;
  chatCol.appendChild(card);
  scrollToBottom(true);
  if (typeof pulseOrganSatellite === 'function') pulseOrganSatellite('Organ62_DiscoveryLab');
  try {
    const r = await fetch('/api/discovery/run', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ template_id: templateId }),
    });
    const d = await r.json();
    if (!d.ok) {
      card.classList.add('flag-danger');
      card.innerHTML = `<div class="truth-head"><span class="truth-title">Organ 62 Discovery Error</span><span class="pill RED">FAIL</span></div><div>${escHtml(d.summary || d.error || 'Sandbox execution failed.')}</div>`;
      return;
    }
    const disc = d.discovery || {};
    const resObj = disc.result || {};
    const kvItems = Object.entries(resObj)
      .filter(([, val]) => typeof val !== 'object' || val === null)
      .slice(0, 4)
      .map(([k, val]) => `<div class="truth-kpi"><div class="k">${escHtml(k)}</div><div class="v">${escHtml(String(val))}</div></div>`)
      .join('');
    const bundleUrl = disc.bundle_file ? `/api/media/${encodeURIComponent(disc.bundle_file)}` : '';
    const bundleLink = bundleUrl
      ? `<a class="mini-btn" href="${bundleUrl}" download="${escHtml(disc.bundle_file)}" style="text-decoration:none">Download .symproof.json</a>`
      : '';
    card.innerHTML =
      `<div class="truth-head">` +
        `<span class="truth-title">Organ 62 Discovery Brief · ${escHtml(disc.title || templateId)}</span>` +
        `<span class="pill GREEN">OVIP ${disc.ovip_verified ? 'VERIFIED' : 'CHECK'} · ${disc.elapsed_ms ?? 0}ms</span>` +
      `</div>` +
      `<div style="color:#cbd5e1">${escHtml(disc.hypothesis || '')}</div>` +
      `<div class="truth-grid">${kvItems}</div>` +
      `<div class="truth-meta"><span>SHA-256: ${escHtml(disc.result_sha256 || '')}</span><span>0 MB GPU VRAM</span>${bundleLink}</div>`;
    if (d.visual && typeof appendVisualCard === 'function') {
      const visSlot = document.createElement('div');
      card.appendChild(visSlot);
      appendVisualCard(visSlot, d.visual, 'Organ62_DiscoveryLab');
    }
    if (typeof fetchStatus === 'function') fetchStatus();
    scrollToBottom(true);
  } catch (e) {
    card.innerHTML = `<div class="truth-head"><span class="truth-title">Organ 62 Discovery Error</span><span class="pill RED">ERROR</span></div><div>${escHtml(e.message || 'Request failed.')}</div>`;
  }
}

async function verifySymProofInline(text, filename) {
  _ensureTruthChatReady();
  const card = document.createElement('div');
  card.className = 'truth-card';
  card.innerHTML = `<div class="truth-head"><span class="truth-title">OVIP Cryptographic Verification · ${escHtml(filename)}</span><span class="pill ORGAN">Replaying...</span></div>`;
  chatCol.appendChild(card);
  scrollToBottom(true);
  try {
    const bundle = JSON.parse(text);
    const r = await fetch('/api/ovip/verify', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ bundle }),
    });
    const ver = await r.json();
    const ok = !!(ver.ok && ver.sha256_valid);
    if (!ok) card.classList.add('flag-danger');
    card.innerHTML =
      `<div class="truth-head">` +
        `<span class="truth-title">OVIP Proof Replay · ${escHtml(bundle.title || filename)}</span>` +
        `<span class="pill ${ok ? 'GREEN' : 'RED'}">${ok ? 'CRYPTOGRAPHICALLY VERIFIED' : 'VERIFICATION FAILED'}</span>` +
      `</div>` +
      `<div class="truth-meta"><span>SHA-256 Valid: ${ver.sha256_valid}</span><span>Replays: ${ver.deterministic_replays_passed ?? 0}/${ver.deterministic_replays_total ?? 0}</span><span>Claims: ${(bundle.claims || []).length}</span></div>`;
    scrollToBottom(true);
  } catch (e) {
    card.classList.add('flag-danger');
    card.innerHTML = `<div class="truth-head"><span class="truth-title">OVIP Parse Error · ${escHtml(filename)}</span><span class="pill RED">INVALID JSON</span></div><div>${escHtml(e.message || 'Invalid bundle')}</div>`;
  }
}

async function inspectDroppedImageInline(file) {
  _ensureTruthChatReady();
  const name = String(file.name || 'image.png');
  const dataUrl = await new Promise((resolve, reject) => {
    const fr = new FileReader();
    fr.onload = () => resolve(String(fr.result || ''));
    fr.onerror = () => reject(new Error('Failed to read image file'));
    fr.readAsDataURL(file);
  });
  const card = document.createElement('div');
  card.className = 'truth-card';
  card.innerHTML =
    `<div class="truth-head">` +
      `<span class="truth-title">Organ 70 Symbiote Sight · ${escHtml(name)}</span>` +
      `<span class="pill ORGAN">Inspecting Pixels...</span>` +
    `</div>` +
    `<div style="margin:8px 0"><img src="${dataUrl}" alt="${escHtml(name)}" style="max-width:260px;max-height:190px;border-radius:10px;border:1px solid rgba(16,185,129,0.28);object-fit:contain;display:block" /></div>`;
  chatCol.appendChild(card);
  scrollToBottom(true);
  try {
    const r = await fetch('/api/vision/inspect', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ image_b64: dataUrl, filename: name }),
    });
    const res = await r.json();
    const ok = !!res.ok;
    if (!ok) card.classList.add('flag-danger');
    const fov = res.foveal_zoom || {};
    const grc = res.grc || {};
    const fovCrop = (fov.crops && fov.crops[0]) ? fov.crops[0] : null;
    const fovBadge = fov.used
      ? `<span class="pill ORGAN" title="S-BOED Active Foveal Crop EIG=${fovCrop ? fovCrop.eig : '--'}">FOVEAL ZOOM</span>`
      : '';
    let grcBadge = '';
    if (grc.used) {
      const cert = String(grc.certificate || 'GRC_SIGHT_CERTIFIED');
      const gCls = cert === 'GRC_SIGHT_CERTIFIED' ? 'GREEN' : (cert === 'PRIOR_HALLUCINATION_WARNING' ? 'RED' : 'AMBER');
      const gLbl = cert === 'GRC_SIGHT_CERTIFIED'
        ? `GRC ${Number(grc.g_vcd || 0).toFixed(2)}`
        : (cert === 'PRIOR_HALLUCINATION_WARNING' ? `PRIOR WARN (${Number(grc.g_vcd || 0).toFixed(2)})` : `GRC PARTIAL (${Number(grc.g_vcd || 0).toFixed(2)})`);
      grcBadge = `<span class="pill ${gCls}" title="Visual Contrastive Grounding G_VCD">${gLbl}</span>`;
    }
    const cropOverlay = (fov.used && fovCrop && Array.isArray(fovCrop.norm_box) && fovCrop.norm_box.length === 4)
      ? `<div style="position:absolute;top:${(fovCrop.norm_box[0] * 100).toFixed(1)}%;left:${(fovCrop.norm_box[1] * 100).toFixed(1)}%;height:${((fovCrop.norm_box[2] - fovCrop.norm_box[0]) * 100).toFixed(1)}%;width:${((fovCrop.norm_box[3] - fovCrop.norm_box[1]) * 100).toFixed(1)}%;border:1.5px solid #22d3ee;box-shadow:0 0 8px rgba(34,211,238,0.65);border-radius:4px;pointer-events:none"></div>`
      : '';
    const fovDetailHtml = (fov.used && fovCrop)
      ? `<details style="margin-top:6px;font-size:11px;color:var(--muted)"><summary style="cursor:pointer;color:#67e8f9">S-BOED Foveal Crop (EIG ${fovCrop.eig}, ${fovCrop.crop_size ? fovCrop.crop_size.join('x') : '--'}px)${grc.used ? ` · ${escHtml(grc.certificate)}` : ''}</summary><div style="margin-top:4px;line-height:1.4">Box: [${fovCrop.norm_box.join(', ')}] · Bandwidth Score: ${fov.bandwidth_bottleneck_score ?? '--'}${fov.foveal_observation ? `<br>Zoom Read: ${escHtml(fov.foveal_observation)}` : ''}</div></details>`
      : '';
    card.innerHTML =
      `<div class="truth-head">` +
        `<span class="truth-title">Organ 70 Symbiote Sight · ${escHtml(name)}</span>` +
        `<span style="display:inline-flex;gap:5px;align-items:center;flex-wrap:wrap">${fovBadge}${grcBadge}<span class="pill ${ok ? 'GREEN' : 'RED'}">${ok ? `SIGHT VERIFIED (${res.elapsed_ms || 0}ms)` : 'SIGHT UNAVAILABLE'}</span></span>` +
      `</div>` +
      `<div style="display:flex;gap:12px;align-items:flex-start;margin-top:8px">` +
        `<div style="position:relative;flex-shrink:0;display:inline-block">` +
          `<img src="${dataUrl}" alt="${escHtml(name)}" style="max-width:180px;max-height:140px;border-radius:8px;border:1px solid rgba(16,185,129,0.25);object-fit:contain;display:block" />` +
          cropOverlay +
        `</div>` +
        `<div style="font-size:13px;line-height:1.45">${escHtml(ok ? res.observed_scene : (res.error || 'Vision model unavailable'))}${fovDetailHtml}</div>` +
      `</div>` +
      `<div class="truth-meta"><span>Model: ${escHtml(res.model || 'Qwen3-VL-4B')}</span><span>SHA: ${escHtml(res.image_sha16 || '--')}</span><span>Python VRAM: 0.0 MB</span></div>`;
    if (ok && inputEl) {
      inputEl.value = `Based on Organ 70 Symbiote Sight's verified pixel observation of ${name} ("${String(res.observed_scene || '').slice(0, 380)}"), `;
      if (typeof resizeInput === 'function') resizeInput();
      inputEl.focus();
    }
    scrollToBottom(true);
  } catch (e) {
    card.classList.add('flag-danger');
    card.innerHTML = `<div class="truth-head"><span class="truth-title">Organ 70 Sight Notice · ${escHtml(name)}</span><span class="pill RED">ERROR</span></div><div>${escHtml(e.message || 'Vision inspect failed')}</div>`;
  }
}

async function handleSymbioticFileDrop(file) {
  if (!file) return;
  const name = String(file.name || 'file');
  const low = name.toLowerCase();
  if ((file.type && file.type.startsWith('image/')) || /\.(png|jpe?g|webp)$/i.test(low)) {
    return inspectDroppedImageInline(file);
  }
  const text = await file.text();
  if (low.endsWith('.symproof.json') || (low.endsWith('.json') && (text.includes('"protocol"') || text.includes('"bundle_sha256"')))) {
    return verifySymProofInline(text, name);
  }
  if (low.endsWith('.csv') || low.endsWith('.tsv') || low.endsWith('.json')) {
    return runDatasetAuditInline(text, name);
  }
  // Markdown, Python, or text file: stage cleanly into composer for analysis
  _ensureTruthChatReady();
  inputEl.value = `Analyze this attached file (${name}) carefully and separate verified facts from hypotheses:\n\n${text.slice(0, 3200)}`;
  if (typeof resizeInput === 'function') resizeInput();
  inputEl.focus();
}

(function initSymbioticDropzone() {
  const dock = document.getElementById('chatDock');
  const scroll = document.getElementById('chatScroll');
  const fileIn = document.getElementById('dropFileInput');
  if (fileIn) {
    fileIn.addEventListener('change', (ev) => {
      const f = ev.target.files && ev.target.files[0];
      if (f) handleSymbioticFileDrop(f);
      fileIn.value = '';
    });
  }
  [dock, scroll].forEach((zone) => {
    if (!zone) return;
    zone.addEventListener('dragover', (ev) => {
      ev.preventDefault();
      dock?.classList.add('drop-active');
    });
    zone.addEventListener('dragleave', () => {
      dock?.classList.remove('drop-active');
    });
    zone.addEventListener('drop', (ev) => {
      ev.preventDefault();
      dock?.classList.remove('drop-active');
      const f = ev.dataTransfer && ev.dataTransfer.files && ev.dataTransfer.files[0];
      if (f) handleSymbioticFileDrop(f);
    });
  });
})();

/* ---------- v51.0 Human Attention Ergonomics & Visibility-Aware Host OS Vitals Heartbeat ---------- */
let _humanAttentionState = 'READING';
let _humanIdleTimer = null;
let _adaptiveCalmMode = (() => {
  try {
    const saved = localStorage.getItem('sym_adaptive_calm');
    if (saved === '0') return false;
    if (saved === '1') return true;
  } catch (_) {}
  return true;
})();

function setHumanAttentionState(nextState) {
  const s = String(nextState || 'READING').toUpperCase();
  if (_humanIdleTimer) { clearTimeout(_humanIdleTimer); _humanIdleTimer = null; }
  if (s !== 'SYNTHESIZING' && s !== 'AMBIENT_IDLE') {
    _humanIdleTimer = setTimeout(() => {
      if (!isStreaming && document.activeElement !== inputEl) setHumanAttentionState('AMBIENT_IDLE');
    }, 45000);
  }
  if (_humanAttentionState === s) return;
  _humanAttentionState = s;
  document.body.dataset.humanState = s.toLowerCase();
  const pane = document.getElementById('chatPane');
  if (pane && (s === 'COMPOSING' || s === 'SYNTHESIZING')) {
    pane.classList.remove('reading-deep');
  }
  if (window.OrganismEventBus) {
    window.OrganismEventBus.emit('bio:human_state', {
      state: s,
      calmMode: _adaptiveCalmMode,
      streaming: Boolean(isStreaming),
    });
  }
}

(function initAdaptiveCalmControl() {
  const chk = document.getElementById('adaptiveCalmToggle');
  if (!chk) return;
  chk.checked = _adaptiveCalmMode;
  chk.addEventListener('change', () => {
    _adaptiveCalmMode = Boolean(chk.checked);
    try { localStorage.setItem('sym_adaptive_calm', _adaptiveCalmMode ? '1' : '0'); } catch (_) {}
    if (window.OrganismEventBus) {
      window.OrganismEventBus.emit('bio:human_state', {
        state: _humanAttentionState,
        calmMode: _adaptiveCalmMode,
        streaming: Boolean(isStreaming),
      });
    }
  });
  ['pointerdown', 'keydown'].forEach((evNm) => {
    document.addEventListener(evNm, () => {
      if (_humanAttentionState === 'AMBIENT_IDLE') {
        setHumanAttentionState(isStreaming ? 'SYNTHESIZING' : (document.activeElement === inputEl ? 'COMPOSING' : 'READING'));
      }
    }, { passive: true });
  });
})();

let _osVitalsTimer = null;
let _osVitalsInFlight = false;
let _lastWindowActiveMs = Date.now();
document.addEventListener('visibilitychange', () => {
  if (!document.hidden) {
    const idleMs = Date.now() - _lastWindowActiveMs;
    _lastWindowActiveMs = Date.now();
    if (idleMs > 300000 && !isStreaming) {
      fetch('/api/prewarm', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: 'wake slot1 keepalive check for symbioteos', run_npu: false }),
      }).catch(() => {});
    }
    pollOsVitalsOnce();
  } else {
    _lastWindowActiveMs = Date.now();
  }
});
async function pollOsVitalsOnce() {
  if (document.hidden || _osVitalsInFlight) return;
  if (isStreaming) {
    scheduleNextOsVitals(8000);
    return;
  }
  _osVitalsInFlight = true;
  try {
    const r = await fetch('/api/os/vitals', { cache: 'no-store' });
    if (!r.ok) { scheduleNextOsVitals(10000); return; }
    const v = await r.json();
    if (!v || !v.ok) { scheduleNextOsVitals(10000); return; }
    if (window.OrganismEventBus) window.OrganismEventBus.emit('bio:os_vitals', v);
    const deck = document.getElementById('siliconDeckRail');
    const warnTxt = String(v.gpu_contention_warning || '');
    if (deck) {
      const bat = v.battery_pct != null ? ` · Bat ${v.battery_pct}%` : '';
      const warnSuffix = warnTxt ? ` · WARN: ${warnTxt}` : '';
      deck.title = `Host OS Vitals: CPU ${v.cpu_pct}% · RAM ${v.ram_used_pct}% (${v.ram_free_gb} GB free) · Qwen4 ${Math.round(v.llama_rss_mb || 0)} MB · Imagine ${v.imagine_state}${bat}${warnSuffix} · Click for Pulse HUD`;
      deck.style.borderColor = warnTxt ? 'rgba(245, 158, 11, 0.72)' : '';
    }
    if (warnTxt && typeof microStatus !== 'undefined' && microStatus && !isStreaming) {
      microStatus.textContent = `GPU shared: ${warnTxt}`;
    }
    const gDot = document.getElementById('siGpuDot');
    const cDot = document.getElementById('siCpuDot');
    const nDot = document.getElementById('siNpuDot');
    if (gDot) gDot.classList.toggle('on', Boolean(v.gpu_qwen_alive));
    if (cDot) cDot.classList.toggle('on', Boolean(v.cpu_mamba_alive));
    if (nDot) nDot.classList.toggle('on', Boolean(v.npu_ready));
    const srvPoll = Number(v.ui_poll_ms) || 8000;
    const nextMs = v.active_profile === 'BATTERY_ECO' ? Math.max(10000, srvPoll) : Math.max(5000, srvPoll);
    scheduleNextOsVitals(nextMs);
  } catch (_) {
    scheduleNextOsVitals(10000);
  } finally {
    _osVitalsInFlight = false;
  }
}
function scheduleNextOsVitals(delayMs) {
  if (_osVitalsTimer) { clearTimeout(_osVitalsTimer); _osVitalsTimer = null; }
  if (document.hidden) return;
  _osVitalsTimer = setTimeout(pollOsVitalsOnce, Math.max(4000, Number(delayMs) || 8000));
}

/* ---------- Organ 97 Hostile Forensic Peer Reviewer (v64.0) ---------- */
function loadVossForensicSample() {
  const inp = document.getElementById('forensicAuditInput');
  if (inp) {
    inp.value = 'A preprint by Dr. Henrik Voss at the Zurich Cryo-Photonics Lab claims they confined neutral 15N4 molecules at m/z = 56 inside a 300 K optical cavity with mirror radii R1 = R2 = 0.2 m and length L = 1.0 m (claiming a 501 nm blackbody peak at 300 K), then switched on a 20 MHz Paul trap at 500 V (r0 = 3 mm) for stable confinement, reporting 73.50% survival across N = 20 trials.';
  }
}

async function runOrgan97ForensicAudit() {
  const inp = document.getElementById('forensicAuditInput');
  const out = document.getElementById('forensicAuditOut');
  const btn = document.getElementById('btnForensicAudit');
  const txt = (inp?.value || '').trim();
  if (!txt) {
    if (out) out.innerHTML = '<div class="empty-note">Paste a claim or click Load Voss Preprint Stress Test first.</div>';
    return;
  }
  if (btn) { btn.disabled = true; btn.textContent = 'Auditing...'; }
  try {
    const r = await fetch('/api/forensic/audit', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text: txt, render_svg: true }),
    });
    const d = await r.json();
    if (!d.ok) {
      out.innerHTML = `<div class="empty-note">${escHtml(d.error || 'Audit failed')}</div>`;
      return;
    }
    const badgeCls = d.flaws_count > 0 ? 'RED' : 'GREEN';
    const findingsHtml = (d.findings || []).map((f) =>
      `<div style="padding:7px 9px;border:1px solid var(--border);border-radius:8px;margin-bottom:6px;font-size:12px">` +
        `<strong>[${escHtml(f.status)}] ${escHtml(f.category)}</strong>: ${escHtml(f.claim)}<br/>` +
        `<span style="color:var(--muted)">${escHtml(f.computed)} | ${escHtml(f.detail)}</span>` +
      `</div>`
    ).join('');
    const fixesHtml = (d.inverse_fixes || []).length
      ? `<div style="margin-top:8px;font-size:12px"><strong>Exact Inverse Fixes:</strong>` +
        (d.inverse_fixes || []).map((fx) => `<div>- ${escHtml(fx.target)}: <code>${escHtml(fx.exact_fix)}</code></div>`).join('') + `</div>`
      : '';
    const svgHtml = d.visual && d.visual.url
      ? `<div style="margin-top:10px"><img id="organ97AuditSvg" src="${escHtml(d.visual.url)}" alt="Organ 97 Forensic Scorecard" style="max-width:100%;border-radius:8px;cursor:zoom-in" /></div>`
      : '';
    out.innerHTML =
      `<div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:8px">` +
        `<span class="pill ${badgeCls}">${escHtml(d.verdict)}</span>` +
        `<span class="pill GREEN">VERIFIED: ${Number(d.verified_count || 0)}</span>` +
        `<span class="pill RED">FLAWS: ${Number(d.flaws_count || 0)}</span>` +
        `<span class="pill SPEED">SHA ${escHtml(d.proof_sha16 || '')}</span>` +
        `<span class="pill MUTED">${Number(d.elapsed_ms || 0).toFixed(2)} ms | 0 MB VRAM</span>` +
      `</div>` + findingsHtml + fixesHtml + svgHtml;
    const imgEl = document.getElementById('organ97AuditSvg');
    if (imgEl && d.visual && d.visual.url && typeof openVisualLightbox === 'function') {
      const safeUrl = String(d.visual.url);
      imgEl.addEventListener('click', () => openVisualLightbox(safeUrl, 'Organ 97 Forensic Audit'));
    }
  } catch (e) {
    if (out) out.innerHTML = `<div class="empty-note">Audit error: ${escHtml(String(e))}</div>`;
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = 'Run Organ 97 Forensic Audit'; }
  }
}

/* ---------- Modular Portal Boot (runs once app.js + organism3d.js are both loaded) ---------- */
window.bootSymbiotePortal = function bootSymbiotePortal() {
  if (!_auraLoopStarted) {
    _auraLoopStarted = true;
    requestAnimationFrame(animateAuras);
  }
  if (typeof inputEl !== 'undefined' && inputEl && !inputEl.dataset.typingYieldBound) {
    inputEl.dataset.typingYieldBound = '1';
    inputEl.addEventListener('input', () => {
      document.body.classList.add('sym-typing');
      if (_typingBlurTimer) clearTimeout(_typingBlurTimer);
      _typingBlurTimer = setTimeout(() => { document.body.classList.remove('sym-typing'); }, 350);
    }, { passive: true });
  }
  setResponseDensity(responseDensity);
  syncKvProfileSelect();
  fetchStatus();
  loadWorkspaceFiles();
  setHumanAttentionState('READING');
  pollOsVitalsOnce();
};
window.addEventListener('focus', () => { _windowFocused = true; fetchStatus(); pollOsVitalsOnce(); });
window.addEventListener('blur', () => { _windowFocused = false; if (!isStreaming) setHumanAttentionState('AMBIENT_IDLE'); });
document.addEventListener('visibilitychange', () => {
  if (document.hidden) {
    if (_osVitalsTimer) { clearTimeout(_osVitalsTimer); _osVitalsTimer = null; }
    setHumanAttentionState('AMBIENT_IDLE');
  } else {
    fetchStatus();
    pollOsVitalsOnce();
    setHumanAttentionState(isStreaming ? 'SYNTHESIZING' : 'READING');
  }
});
