/* ==========================================================================
   SymbioteOS v108.0 | Proof-Carrying Adaptive Output Studio & Split-Pane Canvas
   Zero external CDN | Zero dynamic code compilation | Strict DOM & CSP sandboxing
   ========================================================================== */
(function () {
  'use strict';

  const PALETTE = ['#00f5c4', '#38bdf8', '#a78bfa', '#fbbf24', '#fb7185', '#34d399', '#f472b6', '#60a5fa'];
  const CUSTOM_RENDERERS = new Map();
  const BUILTIN_ADAPTIVE_LANGS = new Set([
    'mermaid', 'chart', 'plot', 'symchart', 'svg', 'html', 'widget', 'csv', 'table',
    'sim', 'lab', 'slides', 'deck', 'dashboard', 'bento', 'mindmap',
    'timeline', 'compare', 'matrix', 'quiz', 'flashcards', 'chem',
  ]);
  const ARTIFACT_STORE = new Map();
  const ARTIFACT_ORDER = [];
  let ART_SEQ = 0;
  let MERMAID_SEQ = 0;
  let MERMAID_INIT = false;
  let ACTIVE_CANVAS_ID = null;
  let CANVAS_MODE = 'preview';
  let CANVAS_PANE = null;

  /* ---------- Utilities ---------- */
  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function decodeB64Utf8(b64) {
    try {
      const bin = atob(String(b64 || ''));
      const bytes = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      return new TextDecoder('utf-8').decode(bytes);
    } catch (_) {
      return '';
    }
  }

  function encodeB64Utf8(str) {
    try {
      const bytes = new TextEncoder().encode(String(str || ''));
      let bin = '';
      for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
      return btoa(bin);
    } catch (_) {
      return '';
    }
  }

  function copyStr(text, btn) {
    if (!navigator.clipboard) return;
    navigator.clipboard.writeText(String(text || '')).then(() => {
      if (!btn) return;
      const old = btn.textContent;
      btn.textContent = 'Copied';
      setTimeout(() => { btn.textContent = old; }, 1100);
    }).catch(() => {});
  }

  function downloadBlob(filename, content, mime) {
    const blob = content instanceof Blob ? content : new Blob([content], { type: mime || 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1500);
  }

  function exportSvgAsPng(svgEl, filename) {
    if (!svgEl) return;
    try {
      const clone = svgEl.cloneNode(true);
      if (!clone.getAttribute('xmlns')) clone.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
      const rect = svgEl.getBoundingClientRect();
      const vb = svgEl.viewBox && svgEl.viewBox.baseVal && svgEl.viewBox.baseVal.width > 0
        ? svgEl.viewBox.baseVal
        : { width: Math.max(640, rect.width || 640), height: Math.max(360, rect.height || 360) };
      const w = Math.round(vb.width * 2);
      const h = Math.round(vb.height * 2);
      clone.setAttribute('width', String(w));
      clone.setAttribute('height', String(h));
      const xml = new XMLSerializer().serializeToString(clone);
      const svgBlob = new Blob([xml], { type: 'image/svg+xml;charset=utf-8' });
      const url = URL.createObjectURL(svgBlob);
      const img = new Image();
      img.onload = function () {
        const c = document.createElement('canvas');
        c.width = w;
        c.height = h;
        const ctx = c.getContext('2d');
        ctx.fillStyle = '#050914';
        ctx.fillRect(0, 0, w, h);
        ctx.drawImage(img, 0, 0, w, h);
        URL.revokeObjectURL(url);
        c.toBlob((pngBlob) => {
          if (pngBlob) downloadBlob(filename || 'symbiote_visual.png', pngBlob, 'image/png');
        }, 'image/png');
      };
      img.onerror = function () { URL.revokeObjectURL(url); };
      img.src = url;
    } catch (_) {}
  }

  /* ---------- Pillar 1: Offline KaTeX Math Rendering + SymPy Verification ---------- */
  function fallbackPrettyLatex(tex) {
    return String(tex || '')
      .replace(/\\boxed\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}/g, '$1')
      .replace(/\\text\{([^}]*)\}/g, '$1')
      .replace(/\\mathrm\{([^}]*)\}/g, '$1')
      .replace(/\\frac\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}/g, '($1)/($2)')
      .replace(/\\cdot/g, ' * ')
      .replace(/\\times/g, ' x ')
      .replace(/\\approx/g, ' ~= ')
      .replace(/\\leq?|\\le\b/g, ' <= ')
      .replace(/\\geq?|\\ge\b/g, ' >= ')
      .replace(/\\neq\b/g, ' != ')
      .replace(/\\infty\b/g, 'inf')
      .replace(/\\rightarrow|\\to\b/g, ' -> ')
      .replace(/\\left|\\right/g, '')
      .replace(/\s+/g, ' ')
      .trim();
  }

  function renderMathHtml(latex, displayMode) {
    const src = String(latex || '').trim();
    if (!src) return '';
    if (window.katex && typeof window.katex.renderToString === 'function') {
      try {
        return window.katex.renderToString(src, {
          displayMode: Boolean(displayMode),
          throwOnError: false,
          strict: false,
          trust: false,
          output: 'html',
        });
      } catch (_) {}
    }
    const clean = esc(fallbackPrettyLatex(src));
    return displayMode
      ? `<div class="sym-eq-fallback">${clean}</div>`
      : `<code>${clean}</code>`;
  }

  function buildDisplayEquationHtml(latex) {
    const b64 = encodeB64Utf8(latex);
    const rendered = renderMathHtml(latex, true);
    return (
      `<div class="sym-eq-card" data-latex-b64="${b64}">` +
        `<div class="sym-eq-body">${rendered}</div>` +
        `<div class="sym-eq-bar">` +
          `<span class="sym-eq-status">LaTeX Formula</span>` +
          `<span class="sym-eq-actions">` +
            `<button type="button" class="sym-mini-btn" data-eq-act="copy">Copy LaTeX</button>` +
            `<button type="button" class="sym-mini-btn accent" data-eq-act="verify">Verify (SymPy)</button>` +
          `</span>` +
        `</div>` +
      `</div>`
    );
  }

  function buildInlineEquationHtml(latex) {
    return `<span class="sym-math-inline">${renderMathHtml(latex, false)}</span>`;
  }

  async function verifyEquationCard(cardEl, btnEl) {
    const latex = decodeB64Utf8(cardEl.dataset.latexB64 || '');
    const statusEl = cardEl.querySelector('.sym-eq-status');
    if (!latex || !statusEl) return;
    btnEl.disabled = true;
    const oldLbl = btnEl.textContent;
    btnEl.textContent = 'Checking...';
    statusEl.className = 'sym-eq-status';
    statusEl.textContent = 'Running pure-CPU SymPy check...';
    try {
      const resp = await fetch('/api/canvas/verify_formula', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ latex }),
      });
      const data = await resp.json();
      const verdict = String(data.verdict || 'ERROR');
      const sha = String(data.proof_sha16 || '').slice(0, 12);
      cardEl.classList.remove('verified-pass', 'verified-fail');
      if (
        verdict === 'EXACT_ALGEBRAIC_IDENTITY' ||
        verdict === 'EXACT_NUMERIC_EQUALITY' ||
        verdict === 'EXACT_NUMERIC_EVALUATED' ||
        verdict === 'INEQUALITY_VERIFIED_AT_POINT'
      ) {
        cardEl.classList.add('verified-pass');
        statusEl.className = 'sym-eq-status ok';
        const valNote = data.numeric_value != null ? ` = ${Number(data.numeric_value).toPrecision(6)}` : (data.simplified ? ` => ${data.simplified}` : '');
        statusEl.textContent = `${verdict}${valNote}${sha ? ' | SHA:' + sha : ''}`;
      } else if (
        verdict === 'NUMERIC_MISMATCH' ||
        verdict === 'INEQUALITY_VIOLATED_AT_POINT' ||
        verdict === 'BLOCKED_FORBIDDEN_TOKEN'
      ) {
        cardEl.classList.add('verified-fail');
        statusEl.className = 'sym-eq-status err';
        statusEl.textContent = `${verdict}: ${data.error || data.simplified || 'Mismatch detected'}${sha ? ' | SHA:' + sha : ''}`;
      } else {
        statusEl.className = 'sym-eq-status warn';
        statusEl.textContent = `${verdict}: ${data.simplified || data.error || 'Symbolic check complete'}${sha ? ' | SHA:' + sha : ''}`;
      }
    } catch (err) {
      statusEl.className = 'sym-eq-status err';
      statusEl.textContent = 'Verification request failed: ' + String(err && err.message ? err.message : err);
    } finally {
      btnEl.disabled = false;
      btnEl.textContent = oldLbl;
    }
  }

  function hydrateEquationCards(rootEl) {
    if (!rootEl) return;
    rootEl.querySelectorAll('.sym-eq-card').forEach((card) => {
      if (card.dataset.eqBound === '1') return;
      card.dataset.eqBound = '1';
      const copyBtn = card.querySelector('[data-eq-act="copy"]');
      const verBtn = card.querySelector('[data-eq-act="verify"]');
      if (copyBtn) {
        copyBtn.addEventListener('click', () => {
          copyStr(decodeB64Utf8(card.dataset.latexB64 || ''), copyBtn);
        });
      }
      if (verBtn) {
        verBtn.addEventListener('click', () => {
          verifyEquationCard(card, verBtn);
        });
      }
    });
  }

  /* ---------- Pillar 2A: Strict Inline SVG Sanitizer ---------- */
  const FORBIDDEN_SVG_TAGS = new Set([
    'script', 'foreignobject', 'iframe', 'object', 'embed', 'applet',
    'link', 'meta', 'base', 'form', 'input', 'textarea', 'audio', 'video',
  ]);

  function convertForeignObjectToSvgText(doc, foEl) {
    const SVG_NS = 'http://www.w3.org/2000/svg';
    const rawHtml = foEl.innerHTML || '';
    const pieces = rawHtml
      .replace(/<br\s*\/?>/gi, '\n')
      .replace(/<\/(?:p|div|li|span)>/gi, '\n')
      .replace(/<[^>]+>/g, '')
      .replace(/&amp;/g, '&')
      .replace(/&lt;/g, '<')
      .replace(/&gt;/g, '>')
      .replace(/&quot;/g, '"')
      .replace(/&#39;/g, "'")
      .split(/\r?\n/)
      .map((s) => s.trim())
      .filter(Boolean);
    const lines = pieces.length ? pieces : [(foEl.textContent || '').trim()].filter(Boolean);
    if (!lines.length) return null;
    const x = parseFloat(foEl.getAttribute('x') || '0') || 0;
    const y = parseFloat(foEl.getAttribute('y') || '0') || 0;
    const w = parseFloat(foEl.getAttribute('width') || '0') || 0;
    const h = parseFloat(foEl.getAttribute('height') || '0') || 0;
    const cx = x + (w > 0 ? w / 2 : 0);
    const lineH = 15;
    const startY = y + (h > 0 ? h / 2 : 0) - ((lines.length - 1) * lineH) / 2 + 4;
    const txt = doc.createElementNS(SVG_NS, 'text');
    txt.setAttribute('x', cx.toFixed(1));
    txt.setAttribute('y', startY.toFixed(1));
    txt.setAttribute('text-anchor', 'middle');
    txt.setAttribute('fill', '#f0f9ff');
    txt.setAttribute('font-family', 'ui-monospace, Consolas, monospace');
    txt.setAttribute('font-size', '12.5');
    txt.setAttribute('font-weight', '600');
    lines.forEach((ln, idx) => {
      const ts = doc.createElementNS(SVG_NS, 'tspan');
      ts.setAttribute('x', cx.toFixed(1));
      if (idx > 0) ts.setAttribute('dy', String(lineH));
      ts.textContent = ln;
      txt.appendChild(ts);
    });
    return txt;
  }

  function sanitizeSvgString(rawSvg, opts) {
    const convertForeignText = Boolean(opts && opts.convertForeignText);
    const parser = new DOMParser();
    const doc = parser.parseFromString(String(rawSvg || ''), 'image/svg+xml');
    const root = doc.documentElement;
    if (!root || root.tagName.toLowerCase() !== 'svg' || doc.querySelector('parsererror')) {
      return null;
    }
    const walk = (node) => {
      const children = Array.from(node.children || []);
      for (const ch of children) {
        const tag = String(ch.tagName || '').toLowerCase();
        if (tag === 'foreignobject' && convertForeignText) {
          const replacement = convertForeignObjectToSvgText(doc, ch);
          if (replacement) ch.replaceWith(replacement);
          else ch.remove();
          continue;
        }
        if (FORBIDDEN_SVG_TAGS.has(tag)) {
          ch.remove();
          continue;
        }
        for (const attr of Array.from(ch.attributes || [])) {
          const aname = attr.name.toLowerCase();
          const aval = String(attr.value || '').trim();
          if (aname.startsWith('on')) {
            ch.removeAttribute(attr.name);
          } else if (aname === 'href' || aname === 'xlink:href' || aname === 'src') {
            if (/^\s*(?:javascript:|data:text\/html|https?:\/\/|\/\/)/i.test(aval)) {
              ch.removeAttribute(attr.name);
            }
          } else if (aname === 'style' && /url\s*\(\s*['"]?\s*(?:https?:|javascript:)/i.test(aval)) {
            ch.removeAttribute(attr.name);
          }
        }
        walk(ch);
      }
    };
    for (const attr of Array.from(root.attributes || [])) {
      if (attr.name.toLowerCase().startsWith('on')) root.removeAttribute(attr.name);
    }
    walk(root);
    return new XMLSerializer().serializeToString(root);
  }

  /* ---------- Pillar 2B: Alienware Offline Mermaid + Pure-SVG Cyber Flowchart ---------- */
  function initMermaidOnce() {
    if (MERMAID_INIT || !window.mermaid) return;
    try {
      window.mermaid.initialize({
        startOnLoad: false,
        securityLevel: 'strict',
        htmlLabels: false,
        theme: 'base',
        flowchart: {
          htmlLabels: false,
          useMaxWidth: true,
          curve: 'basis',
          nodeSpacing: 46,
          rankSpacing: 52,
          padding: 16,
          wrappingWidth: 230,
        },
        class: { htmlLabels: false },
        state: { htmlLabels: false },
        sequence: { useMaxWidth: true },
        themeVariables: {
          darkMode: true,
          background: '#040812',
          mainBkg: '#081529',
          primaryColor: '#081529',
          primaryTextColor: '#f0f9ff',
          primaryBorderColor: '#00f5c4',
          secondaryColor: '#0d1d38',
          secondaryTextColor: '#e0f2fe',
          secondaryBorderColor: '#38bdf8',
          tertiaryColor: '#151234',
          tertiaryTextColor: '#ede9fe',
          tertiaryBorderColor: '#a78bfa',
          lineColor: '#00f5c4',
          textColor: '#f0f9ff',
          nodeTextColor: '#f0f9ff',
          nodeBorder: '#00f5c4',
          clusterBkg: '#071022',
          clusterBorder: '#38bdf8',
          edgeLabelBackground: '#050c1b',
          titleColor: '#5eead4',
          actorBkg: '#081529',
          actorBorder: '#00f5c4',
          actorTextColor: '#f0f9ff',
          signalColor: '#38bdf8',
          signalTextColor: '#e0f2fe',
          fontFamily: 'ui-monospace, "Cascadia Code", Consolas, monospace',
          fontSize: '13px',
        },
        themeCSS:
          '.node rect, .node circle, .node ellipse, .node polygon, .node path { fill: #081529 !important; stroke: #00f5c4 !important; stroke-width: 1.65px !important; } ' +
          '.node .label, .node text, .node tspan { fill: #f0f9ff !important; color: #f0f9ff !important; font-weight: 600 !important; } ' +
          '.cluster rect { fill: rgba(7,16,34,0.72) !important; stroke: #38bdf8 !important; stroke-dasharray: 5 3 !important; stroke-width: 1.3px !important; } ' +
          '.cluster text, .cluster-label text, .cluster-label tspan { fill: #7dd3fc !important; font-weight: 700 !important; } ' +
          '.edgeLabel rect, .labelBkg { fill: #050c1b !important; stroke: rgba(56,189,248,0.45) !important; rx: 5px; } ' +
          '.edgeLabel text, .edgeLabel tspan { fill: #5eead4 !important; font-size: 11.5px !important; } ' +
          '.flowchart-link, .edgePath .path { stroke: #00f5c4 !important; stroke-width: 1.9px !important; } ' +
          '.marker, marker path { fill: #00f5c4 !important; stroke: #00f5c4 !important; }',
      });
      MERMAID_INIT = true;
    } catch (_) {}
  }

  function polishAlienwareMermaidSvg(svgEl) {
    if (!svgEl) return;
    const SVG_NS = 'http://www.w3.org/2000/svg';
    let defs = svgEl.querySelector('defs');
    if (!defs) {
      defs = document.createElementNS(SVG_NS, 'defs');
      svgEl.insertBefore(defs, svgEl.firstChild);
    }
    if (!svgEl.querySelector('#symAlienNodeGrad')) {
      defs.insertAdjacentHTML(
        'beforeend',
        '<linearGradient id="symAlienNodeGrad" x1="0%" y1="0%" x2="100%" y2="100%">' +
          '<stop offset="0%" stop-color="#0b1f3b"/>' +
          '<stop offset="100%" stop-color="#061022"/>' +
        '</linearGradient>' +
        '<filter id="symAlienGlow" x="-18%" y="-18%" width="136%" height="136%">' +
          '<feDropShadow dx="0" dy="0" stdDeviation="2.8" flood-color="#00f5c4" flood-opacity="0.32"/>' +
        '</filter>'
      );
    }
    svgEl.querySelectorAll('.node rect, .node polygon, .node circle, .node ellipse').forEach((shape) => {
      shape.setAttribute('fill', 'url(#symAlienNodeGrad)');
      if (!shape.getAttribute('rx') && shape.tagName.toLowerCase() === 'rect') {
        shape.setAttribute('rx', '8');
        shape.setAttribute('ry', '8');
      }
      shape.setAttribute('filter', 'url(#symAlienGlow)');
    });
    svgEl.querySelectorAll('.node text, .node tspan, text.actor, .label text, .label tspan').forEach((t) => {
      t.setAttribute('fill', '#f0f9ff');
      t.style.fill = '#f0f9ff';
    });
    svgEl.querySelectorAll('.edgeLabel text, .edgeLabel tspan').forEach((t) => {
      t.setAttribute('fill', '#5eead4');
      t.style.fill = '#5eead4';
    });
    svgEl.querySelectorAll('.cluster-label text, .cluster-label tspan').forEach((t) => {
      t.setAttribute('fill', '#7dd3fc');
      t.style.fill = '#7dd3fc';
    });
    svgEl.style.maxWidth = '100%';
    svgEl.style.height = 'auto';
  }

  function buildFallbackFlowchartSvg(code) {
    const lines = String(code || '').split(/\r?\n/).map((l) => l.trim()).filter((l) => l && !l.startsWith('%%'));
    const nodes = new Map();
    const edges = [];
    const registerNode = (id, label) => {
      const cleanId = id.trim();
      if (!cleanId) return;
      if (!nodes.has(cleanId)) nodes.set(cleanId, label ? label.trim() : cleanId);
      else if (label && nodes.get(cleanId) === cleanId) nodes.set(cleanId, label.trim());
    };
    const parseToken = (tok) => {
      const m = tok.match(/^([A-Za-z0-9_.-]+)\s*(?:\[(.*?)\]|\((.*?)\)|\{(.*?)\})?$/);
      if (!m) return { id: tok.replace(/[^A-Za-z0-9_.-]/g, '').slice(0, 18) || 'N', label: tok };
      return { id: m[1], label: (m[2] || m[3] || m[4] || m[1]).replace(/^["']|["']$/g, '') };
    };
    for (const ln of lines) {
      if (/^(?:graph|flowchart|sequenceDiagram|stateDiagram|classDiagram|erDiagram)\b/i.test(ln)) continue;
      const mEdge = ln.match(/^(.+?)\s*(?:-->|==>|-.->|->)\s*(?:\|([^|]+)\|\s*)?(.+)$/);
      if (mEdge) {
        const a = parseToken(mEdge[1].trim());
        const b = parseToken(mEdge[3].trim());
        registerNode(a.id, a.label);
        registerNode(b.id, b.label);
        edges.push({ from: a.id, to: b.id, label: (mEdge[2] || '').trim() });
      }
    }
    const ids = Array.from(nodes.keys());
    if (!ids.length) {
      return (
        `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 120">` +
        `<rect x="10" y="10" width="620" height="100" rx="12" fill="#081224" stroke="#38bdf8" stroke-opacity="0.45"/>` +
        `<text x="320" y="64" text-anchor="middle" fill="#7dd3fc" font-family="monospace" font-size="13">Mermaid diagram preview unavailable; switch to Code view to inspect source.</text>` +
        `</svg>`
      );
    }
    const cols = Math.min(3, Math.max(1, ids.length));
    const boxW = 190, boxH = 52, gapX = 56, gapY = 48, padX = 30, padY = 26;
    const rows = Math.ceil(ids.length / cols);
    const svgW = padX * 2 + cols * boxW + (cols - 1) * gapX;
    const svgH = padY * 2 + rows * boxH + (rows - 1) * gapY;
    const pos = new Map();
    ids.forEach((id, idx) => {
      const r = Math.floor(idx / cols);
      const c = idx % cols;
      pos.set(id, { x: padX + c * (boxW + gapX), y: padY + r * (boxH + gapY) });
    });
    let body = `<defs><marker id="symArr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#00f5c4"/></marker></defs>`;
    for (const e of edges) {
      const p1 = pos.get(e.from);
      const p2 = pos.get(e.to);
      if (!p1 || !p2) continue;
      const x1 = p1.x + boxW / 2, y1 = p1.y + boxH / 2;
      const x2 = p2.x + boxW / 2, y2 = p2.y + boxH / 2;
      body += `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="#00f5c4" stroke-width="1.8" stroke-opacity="0.75" marker-end="url(#symArr)"/>`;
      if (e.label) {
        body += `<text x="${(x1 + x2) / 2}" y="${(y1 + y2) / 2 - 5}" text-anchor="middle" fill="#cbd5e1" font-family="monospace" font-size="10">${esc(e.label.slice(0, 22))}</text>`;
      }
    }
    ids.forEach((id) => {
      const p = pos.get(id);
      const lbl = String(nodes.get(id) || id).slice(0, 26);
      body += `<rect x="${p.x}" y="${p.y}" width="${boxW}" height="${boxH}" rx="10" fill="#0b172c" stroke="#38bdf8" stroke-width="1.5"/>`;
      body += `<text x="${p.x + boxW / 2}" y="${p.y + boxH / 2 + 4}" text-anchor="middle" fill="#f1f5f9" font-family="monospace" font-size="12">${esc(lbl)}</text>`;
    });
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${svgW} ${svgH}">${body}</svg>`;
  }

  function _unescapeMermaidEntities(raw) {
    return String(raw || '')
      .replace(/&gt;/g, '>')
      .replace(/&lt;/g, '<')
      .replace(/&amp;/g, '&')
      .trim();
  }

  async function renderMermaidInto(hostEl, code) {
    hostEl.className = 'sym-mermaid-host';
    initMermaidOnce();
    const cleanCode = _unescapeMermaidEntities(code);
    if (window.mermaid && typeof window.mermaid.render === 'function') {
      try {
        MERMAID_SEQ += 1;
        const mid = 'symMmd_' + MERMAID_SEQ + '_' + Math.floor(Math.random() * 9999);
        const res = await window.mermaid.render(mid, cleanCode);
        const svgStr = typeof res === 'string' ? res : (res && res.svg ? res.svg : '');
        const clean = sanitizeSvgString(svgStr, { convertForeignText: true });
        if (clean) {
          hostEl.innerHTML = clean;
          const svgNode = hostEl.querySelector('svg');
          polishAlienwareMermaidSvg(svgNode);
          return;
        }
      } catch (_) {}
    }
    hostEl.innerHTML = buildFallbackFlowchartSvg(cleanCode);
  }

  /* ---------- Pillar 2C: Declarative Interactive SVG Chart Engine ---------- */
  function parseChartSpec(rawCode) {
    let obj = null;
    if (rawCode && typeof rawCode === 'object') obj = Object.assign({}, rawCode);
    else {
      const s = String(rawCode || '').trim();
      try { obj = JSON.parse(s); } catch (_) { return null; }
    }
    if (!obj || typeof obj !== 'object') return null;
    if (!obj.type && obj.chart_type) obj.type = obj.chart_type;
    const refs = Array.isArray(obj.reference_lines) ? obj.reference_lines.slice() : [];
    const pushRef = (r) => {
      if (!r || typeof r !== 'object') return;
      const yv = r.y != null ? Number(r.y) : (r.value != null ? Number(r.value) : NaN);
      if (isFinite(yv)) refs.push({ y: yv, label: r.label || ('Limit ' + yv), color: r.color || '#00f5c4' });
    };
    if (obj.reference_line) pushRef(obj.reference_line);
    if (obj.claimed_line) pushRef(obj.claimed_line);
    obj.reference_lines = refs;
    return obj;
  }

  function chartSpecToCsv(spec) {
    if (!spec) return '';
    const labels = Array.isArray(spec.labels) ? spec.labels : [];
    const series = Array.isArray(spec.series) ? spec.series : [];
    if (!series.length) return '';
    const header = ['label'].concat(series.map((sr, i) => String(sr.name || ('series_' + (i + 1)))));
    const rows = [header.map((c) => '"' + String(c).replace(/"/g, '""') + '"').join(',')];
    const n = Math.max(labels.length, ...series.map((sr) => Array.isArray(sr.values) ? sr.values.length : (Array.isArray(sr.points) ? sr.points.length : 0)));
    for (let i = 0; i < n; i++) {
      const row = [labels[i] != null ? labels[i] : String(i + 1)];
      for (const sr of series) {
        if (Array.isArray(sr.values)) row.push(sr.values[i] != null ? sr.values[i] : '');
        else if (Array.isArray(sr.points) && sr.points[i]) row.push(`${sr.points[i][0]};${sr.points[i][1]}`);
        else row.push('');
      }
      rows.push(row.map((c) => '"' + String(c).replace(/"/g, '""') + '"').join(','));
    }
    return rows.join('\n');
  }

  function renderChartInto(hostEl, rawCode, opts) {
    const spec = parseChartSpec(rawCode);
    const useLog = Boolean(opts && opts.logScale);
    hostEl.innerHTML = '';
    if (!spec || !Array.isArray(spec.series) || !spec.series.length) {
      hostEl.innerHTML = `<div class="sym-eq-fallback">Invalid chart JSON specification. Switch to Code view to inspect.</div>`;
      return;
    }
    const kind = String(spec.type || 'bar').toLowerCase();
    const wrap = document.createElement('div');
    wrap.className = 'sym-chart-wrap';
    const tip = document.createElement('div');
    tip.className = 'sym-chart-tip';
    wrap.appendChild(tip);

    const W = 720, H = 330;
    const padL = 62, padR = 26, padT = 32, padB = 56;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;
    const labels = Array.isArray(spec.labels) ? spec.labels : [];
    const series = spec.series;
    const refs = Array.isArray(spec.reference_lines) ? spec.reference_lines : [];

    const fmtVal = (v) => {
      const n = Number(v);
      if (!isFinite(n)) return String(v);
      if (Math.abs(n) >= 1000) return n.toFixed(1);
      if (Math.abs(n) >= 10) return n.toFixed(2).replace(/\.00$/, '');
      return n.toFixed(4).replace(/0+$/, '').replace(/\.$/, '');
    };

    if (kind === 'radar') {
      const axes = labels.length ? labels : series[0].values.map((_, i) => 'Axis ' + (i + 1));
      const nAx = Math.max(3, axes.length);
      const cx = W / 2, cy = H / 2 + 6, rad = Math.min(plotW, plotH) * 0.42;
      let maxV = 1e-6;
      series.forEach((sr) => (sr.values || []).forEach((v) => { maxV = Math.max(maxV, Math.abs(Number(v) || 0)); }));
      let svgParts = [];
      for (let r = 1; r <= 4; r++) {
        const rr = (rad * r) / 4;
        const pts = [];
        for (let k = 0; k < nAx; k++) {
          const ang = -Math.PI / 2 + (2 * Math.PI * k) / nAx;
          pts.push(`${(cx + rr * Math.cos(ang)).toFixed(1)},${(cy + rr * Math.sin(ang)).toFixed(1)}`);
        }
        svgParts.push(`<polygon points="${pts.join(' ')}" fill="none" stroke="rgba(148,163,184,0.18)" stroke-width="1"/>`);
      }
      for (let k = 0; k < nAx; k++) {
        const ang = -Math.PI / 2 + (2 * Math.PI * k) / nAx;
        const x2 = cx + rad * Math.cos(ang), y2 = cy + rad * Math.sin(ang);
        const lx = cx + (rad + 22) * Math.cos(ang), ly = cy + (rad + 18) * Math.sin(ang);
        svgParts.push(`<line x1="${cx}" y1="${cy}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" stroke="rgba(148,163,184,0.22)" stroke-width="1"/>`);
        svgParts.push(`<text x="${lx.toFixed(1)}" y="${ly.toFixed(1)}" text-anchor="middle" fill="#cbd5e1" font-family="monospace" font-size="11">${esc(String(axes[k]).slice(0, 18))}</text>`);
      }
      series.forEach((sr, sIdx) => {
        const col = sr.color || PALETTE[sIdx % PALETTE.length];
        const pts = [];
        for (let k = 0; k < nAx; k++) {
          const val = Number((sr.values || [])[k] || 0);
          const frac = Math.max(0.04, Math.min(1, Math.abs(val) / maxV));
          const ang = -Math.PI / 2 + (2 * Math.PI * k) / nAx;
          pts.push(`${(cx + rad * frac * Math.cos(ang)).toFixed(1)},${(cy + rad * frac * Math.sin(ang)).toFixed(1)}`);
        }
        svgParts.push(`<polygon points="${pts.join(' ')}" fill="${col}" fill-opacity="0.18" stroke="${col}" stroke-width="2.2"/>`);
      });
      wrap.insertAdjacentHTML('beforeend', `<svg class="sym-chart-svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}">${svgParts.join('')}</svg>`);
      hostEl.appendChild(wrap);
      return;
    }

    // Collect Y range
    const allY = [];
    series.forEach((sr) => {
      if (Array.isArray(sr.values)) sr.values.forEach((v) => { const n = Number(v); if (isFinite(n)) allY.push(n); });
      if (Array.isArray(sr.points)) sr.points.forEach((pt) => { const n = Number(pt[1]); if (isFinite(n)) allY.push(n); });
    });
    refs.forEach((rf) => { const n = Number(rf.y); if (isFinite(n)) allY.push(n); });
    let yMin = kind === 'bar' || kind === 'grouped_bar' ? Math.min(0, ...allY) : Math.min(...allY);
    let yMax = Math.max(...allY);
    if (!isFinite(yMin) || !isFinite(yMax)) { yMin = 0; yMax = 1; }
    if (Math.abs(yMax - yMin) < 1e-9) { yMin -= 1; yMax += 1; }
    const logSafe = useLog && yMax > 0;
    const minPos = Math.max(1e-4, Math.min(...allY.filter((v) => v > 0), yMax / 100));
    const ySpan = (yMax - yMin) || 1;
    const yTopVal = logSafe ? yMax * 1.15 : yMax + ySpan * 0.12;
    const yBotVal = logSafe ? minPos * 0.7 : (yMin < 0 ? yMin - ySpan * 0.08 : 0);

    const mapY = (v) => {
      const n = Number(v);
      if (logSafe) {
        const lv = Math.log10(Math.max(yBotVal, n));
        const l0 = Math.log10(yBotVal);
        const l1 = Math.log10(Math.max(yBotVal * 1.1, yTopVal));
        const frac = (lv - l0) / Math.max(1e-9, l1 - l0);
        return padT + plotH * (1 - Math.max(0, Math.min(1, frac)));
      }
      const frac = (n - yBotVal) / Math.max(1e-9, yTopVal - yBotVal);
      return padT + plotH * (1 - Math.max(0, Math.min(1, frac)));
    };

    const parts = [];
    // Background + grid
    parts.push(`<rect x="${padL}" y="${padT}" width="${plotW}" height="${plotH}" rx="6" fill="rgba(7,14,28,0.72)" stroke="rgba(148,163,184,0.18)"/>`);
    for (let g = 0; g <= 4; g++) {
      const gy = padT + (plotH * g) / 4;
      const gVal = logSafe
        ? Math.pow(10, Math.log10(yTopVal) - (g / 4) * (Math.log10(yTopVal) - Math.log10(yBotVal)))
        : (yTopVal - (g / 4) * (yTopVal - yBotVal));
      parts.push(`<line x1="${padL}" y1="${gy.toFixed(1)}" x2="${W - padR}" y2="${gy.toFixed(1)}" stroke="rgba(148,163,184,0.14)" stroke-dasharray="3 4"/>`);
      parts.push(`<text x="${padL - 8}" y="${(gy + 4).toFixed(1)}" text-anchor="end" fill="#94a3b8" font-family="monospace" font-size="10.5">${esc(fmtVal(gVal))}</text>`);
    }
    if (spec.y_label) {
      parts.push(`<text x="15" y="${padT + plotH / 2}" text-anchor="middle" transform="rotate(-90 15 ${padT + plotH / 2})" fill="#7dd3fc" font-family="monospace" font-size="11">${esc(spec.y_label)}</text>`);
    }
    if (spec.x_label) {
      parts.push(`<text x="${padL + plotW / 2}" y="${H - 8}" text-anchor="middle" fill="#7dd3fc" font-family="monospace" font-size="11">${esc(spec.x_label)}</text>`);
    }

    // Legend
    let legX = padL + 8;
    series.forEach((sr, idx) => {
      const col = sr.color || PALETTE[idx % PALETTE.length];
      const nm = String(sr.name || ('Series ' + (idx + 1))).slice(0, 22);
      parts.push(`<rect x="${legX}" y="10" width="10" height="10" rx="2" fill="${col}"/>`);
      parts.push(`<text x="${legX + 14}" y="19" fill="#e2e8f0" font-family="monospace" font-size="10.5">${esc(nm)}</text>`);
      legX += 24 + nm.length * 6.8;
    });

    // Plot series
    if (kind === 'scatter' || kind === 'pareto') {
      const allX = [];
      series.forEach((sr) => (sr.points || []).forEach((pt) => { const x = Number(pt[0]); if (isFinite(x)) allX.push(x); }));
      const xMin = Math.min(...allX, 0), xMax = Math.max(...allX, 1);
      const mapX = (x) => padL + ((Number(x) - xMin) / Math.max(1e-9, xMax - xMin)) * plotW;
      series.forEach((sr, sIdx) => {
        const col = sr.color || PALETTE[sIdx % PALETTE.length];
        const pts = (sr.points || []).slice().sort((a, b) => Number(a[0]) - Number(b[0]));
        if (kind === 'pareto' && pts.length > 1) {
          const d = pts.map((p, i) => `${i === 0 ? 'M' : 'L'}${mapX(p[0]).toFixed(1)},${mapY(p[1]).toFixed(1)}`).join(' ');
          parts.push(`<path d="${d}" fill="none" stroke="${col}" stroke-width="2" stroke-opacity="0.8"/>`);
        }
        pts.forEach((p, pi) => {
          const cx = mapX(p[0]), cy = mapY(p[1]);
          const ptLbl = p[2] ? `${p[2]} (${fmtVal(p[0])}, ${fmtVal(p[1])})` : `${sr.name || 'Pt'} (${fmtVal(p[0])}, ${fmtVal(p[1])})`;
          parts.push(`<circle class="sym-pt" cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="5.5" fill="${col}" stroke="#050914" stroke-width="1.5" data-tip="${esc(ptLbl)}"/>`);
          if (p[2]) {
            parts.push(`<text x="${cx.toFixed(1)}" y="${(cy - 9).toFixed(1)}" text-anchor="middle" fill="#cbd5e1" font-family="monospace" font-size="9.5">${esc(String(p[2]).slice(0, 14))}</text>`);
          }
        });
      });
    } else if (kind === 'line') {
      const n = Math.max(labels.length, ...series.map((sr) => (sr.values || []).length), 2);
      const mapX = (i) => padL + (n === 1 ? plotW / 2 : (i / (n - 1)) * plotW);
      for (let i = 0; i < n; i++) {
        const lx = mapX(i);
        const lbl = String(labels[i] != null ? labels[i] : (i + 1)).slice(0, 14);
        if (n <= 12 || i % Math.ceil(n / 10) === 0 || i === n - 1) {
          parts.push(`<text x="${lx.toFixed(1)}" y="${H - 28}" text-anchor="middle" fill="#94a3b8" font-family="monospace" font-size="10">${esc(lbl)}</text>`);
        }
      }
      series.forEach((sr, sIdx) => {
        const col = sr.color || PALETTE[sIdx % PALETTE.length];
        const vals = sr.values || [];
        const d = vals.map((v, i) => `${i === 0 ? 'M' : 'L'}${mapX(i).toFixed(1)},${mapY(v).toFixed(1)}`).join(' ');
        if (d) parts.push(`<path d="${d}" fill="none" stroke="${col}" stroke-width="2.4" stroke-linejoin="round"/>`);
        vals.forEach((v, i) => {
          const cx = mapX(i), cy = mapY(v);
          const tStr = `${sr.name || 'Val'} | ${labels[i] != null ? labels[i] : i}: ${fmtVal(v)}`;
          parts.push(`<circle class="sym-pt" cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="4.5" fill="${col}" stroke="#050914" stroke-width="1.4" data-tip="${esc(tStr)}"/>`);
        });
      });
    } else {
      // Bar or grouped_bar
      const n = Math.max(labels.length, ...series.map((sr) => (sr.values || []).length), 1);
      const grpW = plotW / n;
      const innerPad = Math.min(18, grpW * 0.16);
      const barW = Math.max(8, (grpW - innerPad * 2) / Math.max(1, series.length) - 3);
      const baseY = mapY(Math.max(yBotVal, 0));
      for (let i = 0; i < n; i++) {
        const gx = padL + i * grpW;
        const lbl = String(labels[i] != null ? labels[i] : (i + 1));
        const shortLbl = lbl.length > 16 ? lbl.slice(0, 15) + '..' : lbl;
        parts.push(`<text x="${(gx + grpW / 2).toFixed(1)}" y="${H - 28}" text-anchor="middle" fill="#cbd5e1" font-family="monospace" font-size="10">${esc(shortLbl)}</text>`);
        series.forEach((sr, sIdx) => {
          const val = Number((sr.values || [])[i]);
          if (!isFinite(val)) return;
          const col = (Array.isArray(sr.colors) && sr.colors[i]) ? sr.colors[i] : (sr.color || PALETTE[sIdx % PALETTE.length]);
          const bx = gx + innerPad + sIdx * (barW + 3);
          const yv = mapY(val);
          const topY = Math.min(yv, baseY);
          const bh = Math.max(2, Math.abs(baseY - yv));
          const tipTxt = `${lbl} (${sr.name || 'Value'}): ${fmtVal(val)}`;
          parts.push(`<rect class="sym-pt" x="${bx.toFixed(1)}" y="${topY.toFixed(1)}" width="${barW.toFixed(1)}" height="${bh.toFixed(1)}" rx="4" fill="${col}" fill-opacity="0.86" data-tip="${esc(tipTxt)}"/>`);
          parts.push(`<text x="${(bx + barW / 2).toFixed(1)}" y="${(topY - 5).toFixed(1)}" text-anchor="middle" fill="#e2e8f0" font-family="monospace" font-size="10">${esc(fmtVal(val))}</text>`);
        });
      }
    }

    // Reference ceiling / limit lines (Carnot, Betz, PBFT, VRAM budget)
    refs.forEach((rf) => {
      const ry = mapY(rf.y);
      const rcol = rf.color || '#fb7185';
      parts.push(`<line x1="${padL}" y1="${ry.toFixed(1)}" x2="${W - padR}" y2="${ry.toFixed(1)}" stroke="${rcol}" stroke-width="1.8" stroke-dasharray="6 4"/>`);
      parts.push(`<text x="${W - padR - 4}" y="${(ry - 5).toFixed(1)}" text-anchor="end" fill="${rcol}" font-family="monospace" font-size="10.5" font-weight="bold">${esc(String(rf.label || ('Limit ' + fmtVal(rf.y))))}</text>`);
    });

    wrap.insertAdjacentHTML('beforeend', `<svg class="sym-chart-svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}">${parts.join('')}</svg>`);
    wrap.querySelectorAll('.sym-pt').forEach((ptEl) => {
      ptEl.addEventListener('pointerenter', () => {
        tip.textContent = ptEl.dataset.tip || '';
        tip.classList.add('show');
      });
      ptEl.addEventListener('pointermove', (ev) => {
        const b = wrap.getBoundingClientRect();
        tip.style.left = Math.min(b.width - 140, Math.max(8, ev.clientX - b.left + 12)) + 'px';
        tip.style.top = Math.max(6, ev.clientY - b.top - 32) + 'px';
      });
      ptEl.addEventListener('pointerleave', () => tip.classList.remove('show'));
    });
    hostEl.appendChild(wrap);
  }

  /* ---------- Pillar 2D: CSP-Sandboxed Live Widget Iframe + Auto-Repair ---------- */
  function buildSandboxedWidgetSrcdoc(rawHtml, artifactId) {
    const cleanId = String(artifactId || '').replace(/[^A-Za-z0-9_-]/g, '');
    const cspMeta = `<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; font-src data:;">`;
    const baseStyle = `<style>html,body{margin:0;padding:12px;background:#060b16;color:#e2e8f0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;box-sizing:border-box}*{box-sizing:border-box}button,input,select{font-family:inherit}</style>`;
    const errBridge = `<script>(function(){var id='${cleanId}';window.addEventListener('error',function(e){try{parent.postMessage({type:'sym_widget_error',artifactId:id,message:String(e.message||'Runtime error'),line:e.lineno||0},'*');}catch(_){}});window.addEventListener('unhandledrejection',function(e){try{parent.postMessage({type:'sym_widget_error',artifactId:id,message:String((e.reason&&e.reason.message)||e.reason||'Unhandled rejection'),line:0},'*');}catch(_){}});})();<` + `/script>`;
    const src = String(rawHtml || '').trim();
    if (/<html[\s>]/i.test(src)) {
      if (/<head[\s>]/i.test(src)) {
        return src.replace(/<head([^>]*)>/i, `<head$1>${cspMeta}${errBridge}`);
      }
      return src.replace(/<html([^>]*)>/i, `<html$1><head>${cspMeta}${errBridge}</head>`);
    }
    return `<!doctype html><html><head><meta charset="utf-8">${cspMeta}${baseStyle}${errBridge}</head><body>${src}</body></html>`;
  }

  function renderWidgetInto(hostEl, rawHtml, artifactId) {
    hostEl.innerHTML = '';
    const iframe = document.createElement('iframe');
    iframe.className = 'sym-widget-frame';
    iframe.setAttribute('sandbox', 'allow-scripts');
    iframe.setAttribute('referrerpolicy', 'no-referrer');
    iframe.srcdoc = buildSandboxedWidgetSrcdoc(rawHtml, artifactId);
    const errBar = document.createElement('div');
    errBar.className = 'sym-widget-errbar';
    errBar.dataset.widgetErrId = artifactId;
    const msgSpan = document.createElement('span');
    msgSpan.className = 'sym-widget-errmsg';
    const fixBtn = document.createElement('button');
    fixBtn.type = 'button';
    fixBtn.className = 'sym-mini-btn danger';
    fixBtn.textContent = 'Auto-Repair Widget';
    fixBtn.addEventListener('click', () => {
      const errTxt = msgSpan.textContent || 'Runtime error';
      const prompt = `Fix this runtime error in the interactive HTML widget you just generated ("${errTxt}") and output the complete repaired \`\`\`html widget block.`;
      if (typeof window.usePrompt === 'function') window.usePrompt(prompt);
    });
    errBar.appendChild(msgSpan);
    errBar.appendChild(fixBtn);
    hostEl.appendChild(iframe);
    hostEl.appendChild(errBar);
  }

  window.addEventListener('message', (ev) => {
    const d = ev && ev.data;
    if (!d || d.type !== 'sym_widget_error' || !d.artifactId) return;
    document.querySelectorAll(`[data-widget-err-id="${CSS.escape(String(d.artifactId))}"]`).forEach((bar) => {
      const sp = bar.querySelector('.sym-widget-errmsg');
      if (sp) sp.textContent = `Widget Error${d.line ? ' (L' + d.line + ')' : ''}: ${String(d.message || 'Unknown error').slice(0, 180)}`;
      bar.classList.add('show');
    });
  });

  /* ---------- Pillar 2E: Sortable & Filterable CSV / Data Table Engine ---------- */
  function parseCsvRows(csvText) {
    const lines = String(csvText || '').trim().split(/\r?\n/).filter((l) => l.trim().length > 0);
    return lines.map((line) => {
      const cells = [];
      let cur = '', inQ = false;
      for (let i = 0; i < line.length; i++) {
        const ch = line[i];
        if (ch === '"' && inQ && line[i + 1] === '"') { cur += '"'; i += 1; }
        else if (ch === '"') inQ = !inQ;
        else if (ch === ',' && !inQ) { cells.push(cur.trim()); cur = ''; }
        else cur += ch;
      }
      cells.push(cur.trim());
      return cells;
    });
  }

  function renderSortableTableInto(hostEl, headers, rows, filenameBase) {
    hostEl.innerHTML = '';
    const tools = document.createElement('div');
    tools.className = 'sym-table-tools';
    const search = document.createElement('input');
    search.type = 'search';
    search.className = 'sym-table-search';
    search.placeholder = 'Filter rows...';
    const meta = document.createElement('span');
    meta.style.cssText = 'font-family:var(--mono,monospace);font-size:10.5px;color:#94a3b8';
    const dlBtn = document.createElement('button');
    dlBtn.type = 'button';
    dlBtn.className = 'sym-mini-btn';
    dlBtn.textContent = 'Export .CSV';
    dlBtn.addEventListener('click', () => {
      const all = [headers].concat(rows);
      const csv = all.map((r) => r.map((c) => '"' + String(c == null ? '' : c).replace(/"/g, '""') + '"').join(',')).join('\n');
      downloadBlob((filenameBase || 'symbiote_table') + '.csv', csv, 'text/csv;charset=utf-8');
    });
    const rightBox = document.createElement('div');
    rightBox.style.cssText = 'display:inline-flex;align-items:center;gap:8px';
    rightBox.appendChild(meta);
    rightBox.appendChild(dlBtn);
    tools.appendChild(search);
    tools.appendChild(rightBox);

    const tbl = document.createElement('table');
    tbl.className = 'sym-sortable-table';
    const thead = document.createElement('thead');
    const tbody = document.createElement('tbody');
    tbl.appendChild(thead);
    tbl.appendChild(tbody);

    let sortCol = -1, sortAsc = true;
    const draw = () => {
      const q = search.value.trim().toLowerCase();
      let view = rows.filter((r) => !q || r.some((c) => String(c).toLowerCase().includes(q)));
      if (sortCol >= 0) {
        view = view.slice().sort((a, b) => {
          const av = String(a[sortCol] ?? ''), bv = String(b[sortCol] ?? '');
          const an = parseFloat(av.replace(/[,$%]/g, '')), bn = parseFloat(bv.replace(/[,$%]/g, ''));
          if (isFinite(an) && isFinite(bn)) return sortAsc ? (an - bn) : (bn - an);
          return sortAsc ? av.localeCompare(bv) : bv.localeCompare(av);
        });
      }
      meta.textContent = `${view.length} / ${rows.length} rows`;
      tbody.innerHTML = view.map((r) => '<tr>' + r.map((c) => `<td>${esc(c)}</td>`).join('') + '</tr>').join('');
    };

    const hr = document.createElement('tr');
    headers.forEach((h, idx) => {
      const th = document.createElement('th');
      th.textContent = h;
      th.title = 'Click to sort';
      th.addEventListener('click', () => {
        if (sortCol === idx) sortAsc = !sortAsc;
        else { sortCol = idx; sortAsc = true; }
        draw();
      });
      hr.appendChild(th);
    });
    thead.appendChild(hr);
    search.addEventListener('input', draw);
    draw();
    hostEl.appendChild(tools);
    hostEl.appendChild(tbl);
  }

  function enhanceLargeMarkdownTables(rootEl) {
    if (!rootEl) return;
    rootEl.querySelectorAll('table').forEach((tbl) => {
      if (tbl.classList.contains('sym-sortable-table') || tbl.dataset.symEnhanced === '1') return;
      if (tbl.closest('.sym-artifact-card')) return;
      const trs = Array.from(tbl.querySelectorAll('tr'));
      if (trs.length < 5) return; // Keep small compact tables native
      const headers = Array.from(trs[0].children).map((c) => c.textContent.trim());
      const rows = trs.slice(1).map((tr) => Array.from(tr.children).map((c) => c.textContent.trim()));
      if (!headers.length || !rows.length) return;
      const wrap = document.createElement('div');
      wrap.className = 'sym-table-wrap-enhanced';
      tbl.dataset.symEnhanced = '1';
      tbl.replaceWith(wrap);
      renderSortableTableInto(wrap, headers, rows, 'symbiote_data');
    });
  }

  /* ---------- Unified Artifact Registry & Card Renderer ---------- */
  function registerArtifact(info) {
    ART_SEQ += 1;
    const id = info.id || ('art_' + ART_SEQ);
    const rec = {
      id,
      version: ART_SEQ,
      kind: String(info.kind || 'chart').toLowerCase(),
      title: String(info.title || 'Adaptive Visual'),
      subtitle: String(info.subtitle || ''),
      code: typeof info.code === 'string' ? info.code : JSON.stringify(info.code, null, 2),
      specObj: (info.code && typeof info.code === 'object') ? info.code : null,
      proofCarrying: Boolean(info.proofCarrying),
      organ: String(info.organ || ''),
      proofSha: String(info.proofSha || ''),
      logScale: false,
      zoomed: false,
    };
    ARTIFACT_STORE.set(id, rec);
    if (!ARTIFACT_ORDER.includes(id)) ARTIFACT_ORDER.push(id);
    return rec;
  }

  function renderArtifactPayload(stageEl, rec) {
    stageEl.innerHTML = '';
    const customFn = CUSTOM_RENDERERS.get(rec.kind);
    if (typeof customFn === 'function') {
      customFn(stageEl, rec);
      return;
    }
    if (rec.kind === 'mermaid') {
      const host = document.createElement('div');
      stageEl.appendChild(host);
      renderMermaidInto(host, rec.code);
    } else if (rec.kind === 'chart' || rec.kind === 'plot' || rec.kind === 'symchart') {
      renderChartInto(stageEl, rec.specObj || rec.code, { logScale: rec.logScale });
    } else if (rec.kind === 'svg') {
      const host = document.createElement('div');
      host.className = 'sym-svg-host' + (rec.zoomed ? ' zoomed' : '');
      const clean = sanitizeSvgString(rec.code);
      host.innerHTML = clean || '<div class="sym-eq-fallback">Blocked or malformed SVG markup.</div>';
      stageEl.appendChild(host);
    } else if (rec.kind === 'html' || rec.kind === 'widget') {
      renderWidgetInto(stageEl, rec.code, rec.id);
    } else if (rec.kind === 'csv' || rec.kind === 'table') {
      let csvSrc = rec.code;
      if (rec.specObj && typeof rec.specObj.csv === 'string') {
        csvSrc = rec.specObj.csv;
      } else {
        try {
          const obj = JSON.parse(String(rec.code || ''));
          if (obj && typeof obj.csv === 'string') csvSrc = obj.csv;
        } catch (_) {}
      }
      const parsed = parseCsvRows(csvSrc);
      if (parsed.length >= 2) renderSortableTableInto(stageEl, parsed[0], parsed.slice(1), rec.id);
      else stageEl.innerHTML = `<pre class="sym-art-code">${esc(rec.code)}</pre>`;
    } else {
      stageEl.innerHTML = `<pre class="sym-art-code">${esc(rec.code)}</pre>`;
    }
  }

  function buildArtifactCardElement(rec) {
    const card = document.createElement('div');
    card.className = 'sym-artifact-card' + (rec.proofCarrying ? ' proof-carrying' : '');
    card.dataset.artId = rec.id;

    const head = document.createElement('div');
    head.className = 'sym-art-head';

    const titleWrap = document.createElement('div');
    titleWrap.className = 'sym-art-title-wrap';
    const badge = document.createElement('span');
    badge.className = 'sym-art-kind' + (rec.proofCarrying ? ' proof' : '');
    badge.textContent = rec.proofCarrying ? 'VERIFIED RECEIPT VISUAL' : rec.kind.toUpperCase();
    const titleEl = document.createElement('span');
    titleEl.className = 'sym-art-title';
    titleEl.textContent = rec.title;
    titleWrap.appendChild(badge);
    titleWrap.appendChild(titleEl);
    if (rec.proofSha) {
      const shaEl = document.createElement('span');
      shaEl.className = 'sym-art-sha';
      shaEl.textContent = 'SHA:' + rec.proofSha.slice(0, 12);
      titleWrap.appendChild(shaEl);
    }

    const ctrls = document.createElement('div');
    ctrls.className = 'sym-art-controls';

    const stage = document.createElement('div');
    stage.className = 'sym-art-stage';
    const codePre = document.createElement('pre');
    codePre.className = 'sym-art-code';
    codePre.style.display = 'none';
    codePre.textContent = rec.code;

    const btnPrev = document.createElement('button');
    btnPrev.type = 'button';
    btnPrev.className = 'sym-mini-btn active';
    btnPrev.textContent = 'Preview';
    const btnCode = document.createElement('button');
    btnCode.type = 'button';
    btnCode.className = 'sym-mini-btn';
    btnCode.textContent = 'Code';
    btnPrev.addEventListener('click', () => {
      stage.style.display = '';
      codePre.style.display = 'none';
      btnPrev.classList.add('active');
      btnCode.classList.remove('active');
    });
    btnCode.addEventListener('click', () => {
      stage.style.display = 'none';
      codePre.style.display = '';
      btnCode.classList.add('active');
      btnPrev.classList.remove('active');
    });
    ctrls.appendChild(btnPrev);
    ctrls.appendChild(btnCode);

    if (rec.kind === 'chart' || rec.kind === 'plot' || rec.kind === 'symchart') {
      const btnLog = document.createElement('button');
      btnLog.type = 'button';
      btnLog.className = 'sym-mini-btn';
      btnLog.textContent = 'Log Y';
      btnLog.addEventListener('click', () => {
        rec.logScale = !rec.logScale;
        btnLog.classList.toggle('active', rec.logScale);
        renderArtifactPayload(stage, rec);
      });
      ctrls.appendChild(btnLog);
    } else if (rec.kind === 'svg') {
      const btnZoom = document.createElement('button');
      btnZoom.type = 'button';
      btnZoom.className = 'sym-mini-btn';
      btnZoom.textContent = 'Zoom';
      btnZoom.addEventListener('click', () => {
        rec.zoomed = !rec.zoomed;
        btnZoom.classList.toggle('active', rec.zoomed);
        const h = stage.querySelector('.sym-svg-host');
        if (h) h.classList.toggle('zoomed', rec.zoomed);
      });
      ctrls.appendChild(btnZoom);
    }

    const btnCanvas = document.createElement('button');
    btnCanvas.type = 'button';
    btnCanvas.className = 'sym-mini-btn accent';
    btnCanvas.textContent = 'Open in Canvas';
    btnCanvas.addEventListener('click', () => openInCanvas(rec.id));
    ctrls.appendChild(btnCanvas);

    head.appendChild(titleWrap);
    head.appendChild(ctrls);
    card.appendChild(head);

    if (rec.subtitle) {
      const sub = document.createElement('div');
      sub.className = 'sym-art-subtitle';
      sub.textContent = rec.subtitle;
      card.appendChild(sub);
    }

    card.appendChild(stage);
    card.appendChild(codePre);

    const foot = document.createElement('div');
    foot.className = 'sym-art-footer';
    const footLeft = document.createElement('span');
    footLeft.textContent = rec.proofCarrying
      ? `${rec.organ || 'Verified Organ'} | Zero-Token Proof-Carrying Render`
      : `v${rec.version} | Offline Adaptive Canvas`;
    const footRight = document.createElement('span');
    footRight.style.cssText = 'display:inline-flex;gap:5px;flex-wrap:wrap';

    const btnCopy = document.createElement('button');
    btnCopy.type = 'button';
    btnCopy.className = 'sym-mini-btn';
    btnCopy.textContent = 'Copy Source';
    btnCopy.addEventListener('click', () => copyStr(rec.code, btnCopy));
    footRight.appendChild(btnCopy);

    if (rec.kind === 'mermaid' || rec.kind === 'svg' || rec.kind === 'chart' || rec.kind === 'plot' || rec.kind === 'symchart') {
      const btnSvg = document.createElement('button');
      btnSvg.type = 'button';
      btnSvg.className = 'sym-mini-btn';
      btnSvg.textContent = '.SVG';
      btnSvg.addEventListener('click', () => {
        const svg = stage.querySelector('svg');
        if (svg) downloadBlob(rec.id + '.svg', new XMLSerializer().serializeToString(svg), 'image/svg+xml;charset=utf-8');
      });
      const btnPng = document.createElement('button');
      btnPng.type = 'button';
      btnPng.className = 'sym-mini-btn';
      btnPng.textContent = '.PNG';
      btnPng.addEventListener('click', () => {
        const svg = stage.querySelector('svg');
        if (svg) exportSvgAsPng(svg, rec.id + '.png');
      });
      footRight.appendChild(btnSvg);
      footRight.appendChild(btnPng);
    }
    if (rec.kind === 'chart' || rec.kind === 'plot' || rec.kind === 'symchart' || rec.kind === 'table' || rec.kind === 'csv') {
      const btnCsv = document.createElement('button');
      btnCsv.type = 'button';
      btnCsv.className = 'sym-mini-btn';
      btnCsv.textContent = '.CSV';
      btnCsv.addEventListener('click', () => {
        let csv = '';
        if (rec.kind === 'table' || rec.kind === 'csv') {
          if (rec.specObj && typeof rec.specObj.csv === 'string') csv = rec.specObj.csv;
          else {
            try { const o = JSON.parse(String(rec.code || '')); csv = (o && typeof o.csv === 'string') ? o.csv : String(rec.code || ''); }
            catch (_) { csv = String(rec.code || ''); }
          }
        } else {
          const sp = parseChartSpec(rec.specObj || rec.code);
          csv = chartSpecToCsv(sp);
        }
        if (csv) downloadBlob(rec.id + '.csv', csv, 'text/csv;charset=utf-8');
      });
      footRight.appendChild(btnCsv);
    }
    if (rec.kind === 'html' || rec.kind === 'widget') {
      const btnHtml = document.createElement('button');
      btnHtml.type = 'button';
      btnHtml.className = 'sym-mini-btn';
      btnHtml.textContent = '.HTML';
      btnHtml.addEventListener('click', () => {
        downloadBlob(rec.id + '.html', buildSandboxedWidgetSrcdoc(rec.code, rec.id), 'text/html;charset=utf-8');
      });
      footRight.appendChild(btnHtml);
    }

    foot.appendChild(footLeft);
    foot.appendChild(footRight);
    card.appendChild(foot);

    renderArtifactPayload(stage, rec);
    return card;
  }

  /* ---------- Pure-JS Line Diff + Local Offline Dual-Voice Audio Briefing Helper ---------- */
  function computeSimpleLineDiff(oldText, newText) {
    const a = String(oldText || '').split(/\r?\n/);
    const b = String(newText || '').split(/\r?\n/);
    const out = [];
    const maxLen = Math.max(a.length, b.length);
    for (let i = 0; i < maxLen; i++) {
      const la = i < a.length ? a[i] : null;
      const lb = i < b.length ? b[i] : null;
      if (la === lb && la !== null) out.push({ kind: 'eq', text: la });
      else {
        if (la !== null) out.push({ kind: 'del', text: la });
        if (lb !== null) out.push({ kind: 'add', text: lb });
      }
    }
    return out;
  }

  async function requestAudioBriefing(text, hostEl, mode) {
    if (!hostEl) return;
    let deck = hostEl.querySelector('.sym-audio-briefing-bar');
    if (!deck) {
      deck = document.createElement('div');
      deck.className = 'sym-audio-briefing-bar';
      hostEl.appendChild(deck);
    }
    deck.innerHTML = '<span class="sym-pending-dot"></span><span>Synthesizing local offline Dual-Voice Audio Briefing (0 MB GPU VRAM)...</span>';
    try {
      const resp = await fetch('/api/canvas/audio_briefing', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: String(text || '').slice(0, 6000), mode: mode || 'dual' }),
      });
      const data = await resp.json();
      if (!data.ok || !data.url) {
        deck.innerHTML = `<span style="color:#fda4af">Audio briefing unavailable: ${esc(data.error || 'synthesis failed')}</span>`;
        return;
      }
      deck.innerHTML = '';
      const lbl = document.createElement('span');
      lbl.className = 'sym-art-kind proof';
      lbl.textContent = data.mode === 'dual' ? 'DUAL-VOICE BRIEFING' : 'AUDIO BRIEFING';
      const aud = document.createElement('audio');
      aud.controls = true;
      aud.src = data.url;
      aud.className = 'sym-audio-el';
      const dl = document.createElement('a');
      dl.href = data.url;
      dl.download = data.filename || 'symbiote_briefing.wav';
      dl.className = 'sym-mini-btn';
      dl.textContent = '.WAV';
      const meta = document.createElement('span');
      meta.className = 'sym-art-sha';
      meta.textContent = `${data.voices_used || 'SAPI'} | SHA:${String(data.audio_sha16 || '').slice(0, 10)}`;
      deck.appendChild(lbl);
      deck.appendChild(aud);
      deck.appendChild(dl);
      deck.appendChild(meta);
    } catch (err) {
      deck.innerHTML = `<span style="color:#fda4af">Audio error: ${esc(err && err.message ? err.message : err)}</span>`;
    }
  }

  function printCanvasArtifactToPdf(rec, bodyEl) {
    const w = window.open('', '_blank', 'width=960,height=720');
    if (!w) return;
    const svg = bodyEl && bodyEl.querySelector('svg');
    const inner = svg
      ? new XMLSerializer().serializeToString(svg)
      : `<pre style="white-space:pre-wrap;font-family:monospace">${esc(rec.code)}</pre>`;
    w.document.open();
    w.document.write(
      `<!doctype html><html><head><meta charset="utf-8"><title>${esc(rec.title)}</title>` +
      `<style>body{margin:24px;background:#050810;color:#f1f5f9;font-family:system-ui,sans-serif}h1{font-size:20px;color:#5eead4;border-bottom:1px solid #334155;padding-bottom:8px}svg{max-width:100%;height:auto}@media print{body{background:#fff;color:#0f172a}}</style>` +
      `</head><body><h1>${esc(rec.title)}</h1><div>${inner}</div></body></html>`
    );
    w.document.close();
    setTimeout(() => { try { w.print(); } catch (_) {} }, 250);
  }

  /* ---------- Right-Side Resizable Split-Pane Canvas Drawer (v110.0 Co-Edit + Diff + Audio) ---------- */
  function ensureCanvasPane() {
    if (CANVAS_PANE) return CANVAS_PANE;
    const pane = document.createElement('aside');
    pane.id = 'symCanvasPane';
    pane.className = 'sym-canvas-pane';
    pane.setAttribute('aria-label', 'Symbiote Split-Pane Adaptive Canvas');
    pane.innerHTML =
      `<div class="sym-canvas-resizer" id="symCanvasResizer" title="Drag to resize Canvas"></div>` +
      `<div class="sym-canvas-head">` +
        `<div class="sym-canvas-title-col">` +
          `<span class="sym-canvas-eyebrow" id="symCanvasEyebrow">SYMBIOTE ADAPTIVE CANVAS</span>` +
          `<span class="sym-canvas-title" id="symCanvasTitle">Artifact Inspector</span>` +
        `</div>` +
        `<div class="sym-art-controls">` +
          `<button type="button" class="sym-mini-btn" id="symCanvasFsBtn">Fullscreen</button>` +
          `<button type="button" class="sym-mini-btn danger" id="symCanvasCloseBtn">Close</button>` +
        `</div>` +
      `</div>` +
      `<div class="sym-canvas-toolbar">` +
        `<div class="sym-art-controls">` +
          `<button type="button" class="sym-mini-btn active" id="symCanvasPrevBtn">Preview</button>` +
          `<button type="button" class="sym-mini-btn" id="symCanvasCodeBtn">Code</button>` +
          `<button type="button" class="sym-mini-btn" id="symCanvasEditBtn">Edit</button>` +
          `<button type="button" class="sym-mini-btn" id="symCanvasDiffBtn">Diff</button>` +
          `<button type="button" class="sym-mini-btn" id="symCanvasRefineBtn" title="Highlight text in Edit/Code or click to ask Symbiote to refine">Refine Sel</button>` +
          `<button type="button" class="sym-mini-btn" id="symCanvasAudioBtn" title="Generate 100% local offline Dual-Voice Audio Briefing">Audio</button>` +
          `<button type="button" class="sym-mini-btn" id="symCanvasPdfBtn" title="Open clean printable PDF layout">PDF</button>` +
          `<button type="button" class="sym-mini-btn" id="symCanvasCopyBtn">Copy</button>` +
          `<button type="button" class="sym-mini-btn accent" id="symCanvasExportBtn">Export</button>` +
        `</div>` +
        `<div class="sym-canvas-versions" id="symCanvasVersions"></div>` +
      `</div>` +
      `<div class="sym-canvas-body" id="symCanvasBody"></div>` +
      `<div class="sym-canvas-audio-slot" id="symCanvasAudioSlot"></div>` +
      `<div class="sym-canvas-foot">` +
        `<span id="symCanvasFootLeft">Offline Render | 0 MB Extra VRAM</span>` +
        `<span id="symCanvasFootRight">Esc to close</span>` +
      `</div>`;
    document.body.appendChild(pane);
    CANVAS_PANE = pane;

    const closeBtn = pane.querySelector('#symCanvasCloseBtn');
    const fsBtn = pane.querySelector('#symCanvasFsBtn');
    const prevBtn = pane.querySelector('#symCanvasPrevBtn');
    const codeBtn = pane.querySelector('#symCanvasCodeBtn');
    const editBtn = pane.querySelector('#symCanvasEditBtn');
    const diffBtn = pane.querySelector('#symCanvasDiffBtn');
    const refineBtn = pane.querySelector('#symCanvasRefineBtn');
    const audioBtn = pane.querySelector('#symCanvasAudioBtn');
    const pdfBtn = pane.querySelector('#symCanvasPdfBtn');
    const copyBtn = pane.querySelector('#symCanvasCopyBtn');
    const exportBtn = pane.querySelector('#symCanvasExportBtn');
    const resizer = pane.querySelector('#symCanvasResizer');

    closeBtn.addEventListener('click', () => {
      pane.classList.remove('open', 'fullscreen');
    });
    fsBtn.addEventListener('click', () => {
      const isFs = pane.classList.toggle('fullscreen');
      fsBtn.textContent = isFs ? 'Exit Fullscreen' : 'Fullscreen';
    });
    prevBtn.addEventListener('click', () => { CANVAS_MODE = 'preview'; renderActiveCanvas(); });
    codeBtn.addEventListener('click', () => { CANVAS_MODE = 'code'; renderActiveCanvas(); });
    editBtn.addEventListener('click', () => { CANVAS_MODE = 'edit'; renderActiveCanvas(); });
    diffBtn.addEventListener('click', () => { CANVAS_MODE = 'diff'; renderActiveCanvas(); });
    refineBtn.addEventListener('click', () => {
      const rec = ARTIFACT_STORE.get(ACTIVE_CANVAS_ID);
      if (!rec) return;
      const ta = pane.querySelector('.sym-canvas-editor');
      let sel = '';
      if (ta && ta.selectionEnd > ta.selectionStart) {
        sel = ta.value.slice(ta.selectionStart, ta.selectionEnd).trim();
      } else {
        sel = String(window.getSelection ? window.getSelection().toString() : '').trim();
      }
      const prompt = sel
        ? `Refine and verify this exact excerpt from the "${rec.title}" (${rec.kind}) artifact:\n\n\`\`\`\n${sel.slice(0, 600)}\n\`\`\`\n\nReturn the improved \`\`\`${rec.kind} block.`
        : `Upgrade and verify the "${rec.title}" (${rec.kind}) artifact with deeper rigor and output the improved \`\`\`${rec.kind} block.`;
      if (typeof window.usePrompt === 'function') window.usePrompt(prompt);
    });
    audioBtn.addEventListener('click', () => {
      const rec = ARTIFACT_STORE.get(ACTIVE_CANVAS_ID);
      const slot = pane.querySelector('#symCanvasAudioSlot');
      if (rec && slot) requestAudioBriefing(`${rec.title}. ${rec.subtitle || ''} ${rec.code}`, slot, 'dual');
    });
    pdfBtn.addEventListener('click', () => {
      const rec = ARTIFACT_STORE.get(ACTIVE_CANVAS_ID);
      if (rec) printCanvasArtifactToPdf(rec, pane.querySelector('#symCanvasBody'));
    });
    copyBtn.addEventListener('click', () => {
      const rec = ARTIFACT_STORE.get(ACTIVE_CANVAS_ID);
      if (rec) copyStr(rec.code, copyBtn);
    });
    exportBtn.addEventListener('click', () => {
      const rec = ARTIFACT_STORE.get(ACTIVE_CANVAS_ID);
      if (!rec) return;
      const body = pane.querySelector('#symCanvasBody');
      if (rec.kind === 'html' || rec.kind === 'widget') {
        downloadBlob(rec.id + '.html', buildSandboxedWidgetSrcdoc(rec.code, rec.id), 'text/html;charset=utf-8');
      } else if (rec.kind === 'csv') {
        downloadBlob(rec.id + '.csv', rec.code, 'text/csv;charset=utf-8');
      } else if (rec.kind === 'slides' || rec.kind === 'deck') {
        const exp = body && body.querySelector('[data-slides-export="1"]');
        if (exp) exp.click();
        else downloadBlob(rec.id + '.json', rec.code, 'application/json;charset=utf-8');
      } else {
        const svg = body && body.querySelector('svg');
        if (svg) downloadBlob(rec.id + '.svg', new XMLSerializer().serializeToString(svg), 'image/svg+xml;charset=utf-8');
        else downloadBlob(rec.id + '.json', rec.code, 'application/json;charset=utf-8');
      }
    });

    // Drag resize
    let dragging = false;
    resizer.addEventListener('pointerdown', (ev) => {
      dragging = true;
      resizer.setPointerCapture(ev.pointerId);
      ev.preventDefault();
    });
    window.addEventListener('pointermove', (ev) => {
      if (!dragging || pane.classList.contains('fullscreen')) return;
      const w = Math.max(360, Math.min(window.innerWidth * 0.92, window.innerWidth - ev.clientX));
      pane.style.width = w + 'px';
    });
    window.addEventListener('pointerup', () => { dragging = false; });

    document.addEventListener('keydown', (ev) => {
      if (ev.key === 'Escape' && pane.classList.contains('open')) {
        pane.classList.remove('open', 'fullscreen');
      }
    });
    return pane;
  }

  function renderActiveCanvas() {
    const pane = ensureCanvasPane();
    const rec = ARTIFACT_STORE.get(ACTIVE_CANVAS_ID);
    if (!rec) return;
    pane.querySelector('#symCanvasEyebrow').textContent = rec.proofCarrying
      ? `PROOF-CARRYING RECEIPT VISUAL | ${rec.organ || 'EXACT_VERIFIED'}`
      : `SYMBIOTE ADAPTIVE CANVAS | ${rec.kind.toUpperCase()} | v${rec.version}`;
    pane.querySelector('#symCanvasTitle').textContent = rec.title;
    pane.querySelector('#symCanvasPrevBtn').classList.toggle('active', CANVAS_MODE === 'preview');
    pane.querySelector('#symCanvasCodeBtn').classList.toggle('active', CANVAS_MODE === 'code');
    pane.querySelector('#symCanvasEditBtn').classList.toggle('active', CANVAS_MODE === 'edit');
    pane.querySelector('#symCanvasDiffBtn').classList.toggle('active', CANVAS_MODE === 'diff');
    pane.querySelector('#symCanvasFootLeft').textContent = rec.proofSha
      ? `SHA-256: ${rec.proofSha.slice(0, 16)} | Zero External CDN`
      : `Artifact ${rec.id} | Offline Sandboxed Renderer`;

    const verWrap = pane.querySelector('#symCanvasVersions');
    verWrap.innerHTML = '';
    ARTIFACT_ORDER.slice(-8).forEach((aid) => {
      const a = ARTIFACT_STORE.get(aid);
      if (!a) return;
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'sym-mini-btn' + (aid === ACTIVE_CANVAS_ID ? ' active' : '');
      b.textContent = 'v' + a.version;
      b.title = a.title;
      b.addEventListener('click', () => openInCanvas(aid));
      verWrap.appendChild(b);
    });

    const body = pane.querySelector('#symCanvasBody');
    body.innerHTML = '';
    if (CANVAS_MODE === 'code') {
      const pre = document.createElement('pre');
      pre.className = 'sym-art-code';
      pre.style.maxHeight = 'none';
      pre.textContent = rec.code;
      body.appendChild(pre);
    } else if (CANVAS_MODE === 'edit') {
      const bar = document.createElement('div');
      bar.style.cssText = 'display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:8px';
      const hint = document.createElement('span');
      hint.className = 'sym-art-sha';
      hint.textContent = 'Live Co-Edit: edit source below and save as a new Canvas version (or highlight text + click Refine Sel).';
      const saveBtn = document.createElement('button');
      saveBtn.type = 'button';
      saveBtn.className = 'sym-mini-btn accent';
      saveBtn.textContent = 'Apply & Save New Version';
      const ta = document.createElement('textarea');
      ta.className = 'sym-canvas-editor';
      ta.value = rec.code;
      saveBtn.addEventListener('click', () => {
        const nextRec = registerArtifact({
          kind: rec.kind,
          title: rec.title,
          subtitle: rec.subtitle,
          code: ta.value,
          proofCarrying: false,
        });
        nextRec.parentId = rec.id;
        ACTIVE_CANVAS_ID = nextRec.id;
        CANVAS_MODE = 'preview';
        renderActiveCanvas();
      });
      bar.appendChild(hint);
      bar.appendChild(saveBtn);
      body.appendChild(bar);
      body.appendChild(ta);
    } else if (CANVAS_MODE === 'diff') {
      const prevIdx = Math.max(0, ARTIFACT_ORDER.indexOf(rec.id) - 1);
      const baseRec = rec.parentId ? ARTIFACT_STORE.get(rec.parentId) : ARTIFACT_STORE.get(ARTIFACT_ORDER[prevIdx]);
      const baseCode = (baseRec && baseRec.id !== rec.id) ? baseRec.code : rec.code;
      const lines = computeSimpleLineDiff(baseCode, rec.code);
      const hdr = document.createElement('div');
      hdr.className = 'sym-art-sha';
      hdr.style.marginBottom = '8px';
      hdr.textContent = baseRec && baseRec.id !== rec.id
        ? `Comparing v${baseRec.version} -> v${rec.version}`
        : `No prior version to diff yet; edit in Edit mode to create v${rec.version + 1}.`;
      const pre = document.createElement('div');
      pre.className = 'sym-canvas-diff';
      pre.innerHTML = lines.map((ln) => {
        const pfx = ln.kind === 'add' ? '+' : (ln.kind === 'del' ? '-' : ' ');
        return `<div class="sym-diff-ln ${ln.kind}">${pfx} ${esc(ln.text)}</div>`;
      }).join('');
      body.appendChild(hdr);
      body.appendChild(pre);
    } else {
      renderArtifactPayload(body, rec);
    }
  }

  function openInCanvas(artifactId) {
    if (!ARTIFACT_STORE.has(artifactId)) return;
    ACTIVE_CANVAS_ID = artifactId;
    CANVAS_MODE = 'preview';
    const pane = ensureCanvasPane();
    renderActiveCanvas();
    pane.classList.add('open');
  }

  /* ---------- Slot Hydration & Proof-Carrying SSE Handler ---------- */
  function inferTitleFromFence(kind, code) {
    try {
      const parsed = JSON.parse(String(code || '').trim());
      if (parsed && typeof parsed === 'object' && parsed.title) return String(parsed.title);
      if (parsed && typeof parsed === 'object' && parsed.name) return String(parsed.name);
      if (parsed && typeof parsed === 'object' && parsed.label) return String(parsed.label);
    } catch (_) {}
    if (kind === 'chart' || kind === 'plot' || kind === 'symchart') return 'Interactive Chart';
    if (kind === 'mermaid') return 'Mermaid Architecture Diagram';
    if (kind === 'svg') return 'Inline Vector Graphic';
    if (kind === 'html' || kind === 'widget') return 'Interactive Sandboxed Micro-App';
    if (kind === 'csv') return 'Interactive Data Table';
    if (kind === 'sim' || kind === 'lab') return 'Interactive Physics & Math Lab';
    if (kind === 'slides' || kind === 'deck') return 'Alienware Slide Deck';
    if (kind === 'dashboard' || kind === 'bento') return 'Mission Telemetry Dashboard';
    if (kind === 'mindmap') return 'Interactive Neural Mind Map';
    if (kind === 'timeline') return 'Research & Evolution Timeline';
    if (kind === 'compare' || kind === 'matrix') return 'Weighted Decision Matrix';
    if (kind === 'quiz' || kind === 'flashcards') return 'Active Mastery Studio';
    if (kind === 'chem') return 'RDKit Proof-Carrying Molecule';
    return 'Adaptive Artifact';
  }

  function buildArtifactSlotHtml(kind, code) {
    const k = String(kind || 'chart').toLowerCase();
    const b64 = encodeB64Utf8(code);
    return `<div class="sym-artifact-slot" data-art-kind="${esc(k)}" data-art-b64="${b64}"></div>`;
  }

  function hydrateMessageArtifacts(rootEl) {
    if (!rootEl) return;
    hydrateEquationCards(rootEl);
    rootEl.querySelectorAll('.sym-artifact-slot').forEach((slot) => {
      if (slot.dataset.hydrated === '1') return;
      slot.dataset.hydrated = '1';
      const kind = String(slot.dataset.artKind || 'chart').toLowerCase();
      const code = decodeB64Utf8(slot.dataset.artB64 || '');
      const rec = registerArtifact({
        kind,
        title: inferTitleFromFence(kind, code),
        code,
        proofCarrying: false,
      });
      slot.innerHTML = '';
      slot.appendChild(buildArtifactCardElement(rec));
    });
    enhanceLargeMarkdownTables(rootEl);
  }

  function handleAdaptiveVisualEvent(slotEl, visualSpec) {
    if (!slotEl || !visualSpec || typeof visualSpec !== 'object') return;
    const kind = String(visualSpec.kind || 'chart').toLowerCase();
    const payloadCode = visualSpec.spec != null
      ? visualSpec.spec
      : (kind === 'mermaid' ? String(visualSpec.code || '') : visualSpec);
    if (!payloadCode) return;
    const shaVal = String(visualSpec.visual_sha16 || visualSpec.src_sha16 || visualSpec.proof_sha16 || '');
    const dedupKey = String(visualSpec.visual_id || shaVal || visualSpec.title || '');
    if (dedupKey && slotEl.querySelector(`[data-vis-key="${CSS.escape(dedupKey)}"]`)) return;
    const rec = registerArtifact({
      kind,
      title: visualSpec.title || 'Verified Receipt Visual',
      subtitle: visualSpec.subtitle || '',
      code: payloadCode,
      proofCarrying: Boolean(visualSpec.proof_carrying !== false),
      organ: visualSpec.src_organ || visualSpec.organ || 'Verified Organ',
      proofSha: shaVal,
    });
    const card = buildArtifactCardElement(rec);
    if (dedupKey) card.dataset.visKey = dedupKey;
    slotEl.appendChild(card);
  }

  function registerRenderer(kinds, fn) {
    const arr = Array.isArray(kinds) ? kinds : [kinds];
    arr.forEach((k) => {
      const kl = String(k || '').trim().toLowerCase();
      if (kl) {
        CUSTOM_RENDERERS.set(kl, fn);
        BUILTIN_ADAPTIVE_LANGS.add(kl);
      }
    });
  }

  function isAdaptiveLang(lang) {
    return BUILTIN_ADAPTIVE_LANGS.has(String(lang || '').trim().toLowerCase());
  }

  window.SymbioteCanvas = {
    renderMathHtml,
    buildDisplayEquationHtml,
    buildInlineEquationHtml,
    buildArtifactSlotHtml,
    hydrateMessageArtifacts,
    handleAdaptiveVisualEvent,
    openInCanvas,
    sanitizeSvgString,
    parseChartSpec,
    registerRenderer,
    isAdaptiveLang,
    requestAudioBriefing,
    esc,
    downloadBlob,
    exportSvgAsPng,
    copyStr,
    PALETTE,
  };
})();
