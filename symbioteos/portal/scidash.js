/* ============================================================================
   SymbioteOS v71.0: 3D-Off Scientific Command Dashboard (scidash.js)
   - Remembers last active mode (3D: ON vs 3D: OFF Scientific Dashboard)
   - Independent adjustable split ratios (65/35 default in 3D-Off, 47/53 in 3D-On)
   - Right-docked Charts & Images Stage + A/B Compare + Session Filmstrip
   - Right-docked Live Mamba-370M Sentinel + Qwen4 Thinking + H_t/dI/dt Scope
   - Programmable Custom Scientific Functions Rack (zero eval, strict allowlist)
   - Adaptive System Controls + Live Titans/MIRAS Fast-Memory Search
   Strictly zero AI dashes. 0.0 MB extra GPU VRAM.
   ============================================================================ */
(function initSymbioteSciDash() {
  const LS_KEY = 'symbioteos_scidash_v71';
  const state = {
    stage_mode: '3d_on',
    split_pct_3d_on: 47.0,
    split_pct_3d_off: 65.0,
    right_split_pct: 52.0,
    dock_media_right: true,
    dock_thinking_right: true,
    adaptive_auto_focus: true,
    right_layout: 'split',
    pinned: false,
    zen_collapsed: false,
    controls: {
      max_thought_budget_override: 0,
      mti_sensitivity: 'balanced',
      adaptive_calm: true,
      sheaf_actuation: true,
    },
    builtin_functions: [],
    custom_functions: [],
    allowed_api_endpoints: [
      '/api/organ102/prove',
      '/api/security/fortress',
      '/api/titans/recall',
      '/api/cortex/sleep_gate',
      '/api/research/telemetry',
      '/api/pulse',
      '/api/vasi/scorecard',
      '/api/vision/status',
    ],
    // Live session buffers
    mediaItems: [],
    activeMediaIdx: -1,
    compareMode: false,
    comparePct: 50,
    thinkText: '',
    thinkTokens: 0,
    hops: [],
    ecgH: [],
    ecgDi: [],
    ecgMti: -1,
    mambaStats: {
      ms: '--',
      agree: '--',
      sheaf: '0.00',
      law33: '1.00/25',
      o64: 'CALM',
      svd: '--',
    },
    fnCat: 'All',
    lastFnOut: 'Ready. Click any function button for instant 0 MB VRAM verification or organ execution.',
    lastReplyText: '',
    lastTitansTop: '',
  };

  let _mounted = false;
  let _saveTimer = null;
  let _thinkUserScrolled = false;

  function _esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function _loadLocalCache() {
    try {
      const raw = localStorage.getItem(LS_KEY);
      if (!raw) return;
      const d = JSON.parse(raw);
      if (d && typeof d === 'object') {
        if (d.stage_mode === '3d_on' || d.stage_mode === '3d_off') state.stage_mode = d.stage_mode;
        if (typeof d.split_pct_3d_on === 'number') state.split_pct_3d_on = Math.max(35, Math.min(70, d.split_pct_3d_on));
        if (typeof d.split_pct_3d_off === 'number') state.split_pct_3d_off = Math.max(45, Math.min(82, d.split_pct_3d_off));
        if (typeof d.right_split_pct === 'number') state.right_split_pct = Math.max(25, Math.min(75, d.right_split_pct));
        if (typeof d.dock_media_right === 'boolean') state.dock_media_right = d.dock_media_right;
        if (typeof d.dock_thinking_right === 'boolean') state.dock_thinking_right = d.dock_thinking_right;
        if (typeof d.adaptive_auto_focus === 'boolean') state.adaptive_auto_focus = d.adaptive_auto_focus;
        if (typeof d.right_layout === 'string') state.right_layout = d.right_layout;
        if (d.controls && typeof d.controls === 'object') Object.assign(state.controls, d.controls);
        if (Array.isArray(d.custom_functions)) state.custom_functions = d.custom_functions;
      }
    } catch (_) {}
  }

  function _saveLocalCache() {
    try {
      localStorage.setItem(LS_KEY, JSON.stringify({
        stage_mode: state.stage_mode,
        split_pct_3d_on: state.split_pct_3d_on,
        split_pct_3d_off: state.split_pct_3d_off,
        right_split_pct: state.right_split_pct,
        dock_media_right: state.dock_media_right,
        dock_thinking_right: state.dock_thinking_right,
        adaptive_auto_focus: state.adaptive_auto_focus,
        right_layout: state.right_layout,
        controls: state.controls,
        custom_functions: state.custom_functions,
      }));
    } catch (_) {}
  }

  function persistPrefs(immediate) {
    _saveLocalCache();
    if (_saveTimer) clearTimeout(_saveTimer);
    const send = () => {
      fetch('/api/scidash/prefs', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          stage_mode: state.stage_mode,
          split_pct_3d_on: state.split_pct_3d_on,
          split_pct_3d_off: state.split_pct_3d_off,
          right_split_pct: state.right_split_pct,
          dock_media_right: state.dock_media_right,
          dock_thinking_right: state.dock_thinking_right,
          adaptive_auto_focus: state.adaptive_auto_focus,
          right_layout: state.right_layout,
          controls: state.controls,
          custom_functions: state.custom_functions,
        }),
      }).catch(() => {});
    };
    if (immediate) send();
    else _saveTimer = setTimeout(send, 320);
  }

  async function syncFromServer() {
    try {
      const r = await fetch('/api/scidash/prefs');
      if (!r.ok) return;
      const d = await r.json();
      if (!d || !d.ok) return;
      if (Array.isArray(d.builtin_functions)) state.builtin_functions = d.builtin_functions;
      if (Array.isArray(d.allowed_api_endpoints)) state.allowed_api_endpoints = d.allowed_api_endpoints;
      // Server state is authoritative if it has an updated_utc stamp
      if (d.updated_utc) {
        if (d.stage_mode === '3d_on' || d.stage_mode === '3d_off') state.stage_mode = d.stage_mode;
        if (typeof d.split_pct_3d_on === 'number') state.split_pct_3d_on = d.split_pct_3d_on;
        if (typeof d.split_pct_3d_off === 'number') state.split_pct_3d_off = d.split_pct_3d_off;
        if (typeof d.right_split_pct === 'number') state.right_split_pct = d.right_split_pct;
        if (typeof d.dock_media_right === 'boolean') state.dock_media_right = d.dock_media_right;
        if (typeof d.dock_thinking_right === 'boolean') state.dock_thinking_right = d.dock_thinking_right;
        if (typeof d.adaptive_auto_focus === 'boolean') state.adaptive_auto_focus = d.adaptive_auto_focus;
        if (typeof d.right_layout === 'string') state.right_layout = d.right_layout;
        if (d.controls && typeof d.controls === 'object') Object.assign(state.controls, d.controls);
        if (Array.isArray(d.custom_functions)) state.custom_functions = d.custom_functions;
        _saveLocalCache();
      }
      applyLayoutClasses();
      renderFunctionsRack();
      renderControlsDeck();
    } catch (_) {}
    try {
      const [cr, mr, br, o64r, o92r] = await Promise.all([
        fetch('/api/cybernetic'),
        fetch('/api/motifs'),
        fetch('/api/bionet'),
        fetch('/api/organ64/status'),
        fetch('/api/research/telemetry'),
      ]);
      if (cr.ok) { const cd = await cr.json(); if (cd && cd.ok) state.cyberneticSnap = cd; }
      if (mr.ok) { const md = await mr.json(); if (md && md.ok) state.motifsSnap = md; }
      if (br.ok) { const bd = await br.json(); if (bd && bd.ok) state.bionetSnap = bd; }
      if (o64r.ok) { const o64d = await o64r.json(); if (o64d && o64d.organ64_probe) state.organ64Snap = o64d.organ64_probe; }
      if (o92r.ok) { const o92d = await o92r.json(); if (o92d && o92d.ok) state.researchSnap = o92d; }
      renderCyberneticCard();
    } catch (_) {}
  }

  function isSciDashActive() {
    return state.stage_mode === '3d_off';
  }

  function shouldDockMediaRight() {
    return isSciDashActive() && !state.zen_collapsed && Boolean(state.dock_media_right);
  }

  function applyLayoutClasses() {
    const sp = document.getElementById('chatSplit');
    const btn = document.getElementById('btnToggleStage');
    if (!sp) return;
    const isOff = isSciDashActive();
    sp.classList.remove('stage-hidden');
    sp.classList.toggle('sci-dash-mode', isOff);
    sp.classList.toggle('sci-zen-collapsed', isOff && state.zen_collapsed);
    sp.classList.toggle('sci-dock-media', isOff && !state.zen_collapsed && state.dock_media_right);
    sp.classList.toggle('sci-dock-thinking', isOff && !state.zen_collapsed && state.dock_thinking_right);
    const pct = isOff ? state.split_pct_3d_off : state.split_pct_3d_on;
    sp.style.setProperty('--split-pct', pct.toFixed(1) + '%');
    if (btn) {
      btn.textContent = isOff ? '3D: OFF · SciDash' : '3D: ON';
      btn.classList.toggle('active', isOff);
      btn.title = isOff
        ? 'Scientific Command Dashboard Active (65/35 Adjustable Split) · Click for Live 3D Organism (Ctrl+Shift+D)'
        : 'Live 3D Organism Active · Click for 3D-Off Scientific Command Dashboard (Ctrl+Shift+D)';
    }
    const bodyEl = document.getElementById('sciDashBody');
    if (bodyEl) {
      bodyEl.style.setProperty('--sci-right-split', state.right_split_pct.toFixed(1) + '%');
    }
    const ratioBtn = document.getElementById('sciRatioPresetBtn');
    if (ratioBtn) {
      const l = Math.round(state.split_pct_3d_off);
      ratioBtn.textContent = `${l}/${100 - l}`;
    }
    const pinBtn = document.getElementById('sciPinBtn');
    if (pinBtn) pinBtn.classList.toggle('active', state.pinned);
    const footRatio = document.getElementById('sciFootRatio');
    if (footRatio) {
      const l = Math.round(state.split_pct_3d_off);
      footRatio.textContent = `Split ${l}/${100 - l} · 3D Canvas Paused (0% CPU)`;
    }
    syncAlienBackdropMode();
    renderWorkSparks();
    setRightLayout(state.right_layout, false);
  }

  function toggleStageMode(forceMode) {
    if (forceMode === '3d_on' || forceMode === '3d_off') {
      state.stage_mode = forceMode;
    } else {
      state.stage_mode = isSciDashActive() ? '3d_on' : '3d_off';
    }
    state.zen_collapsed = false;
    applyLayoutClasses();
    persistPrefs(false);
    if (isSciDashActive()) {
      drawMambaScope();
      renderVisualStage();
    }
  }

  function setSplitPct(pct, saveNow) {
    const isOff = isSciDashActive();
    const clamped = isOff
      ? Math.max(45.0, Math.min(82.0, Number(pct) || 65.0))
      : Math.max(35.0, Math.min(70.0, Number(pct) || 47.0));
    if (isOff) state.split_pct_3d_off = Math.round(clamped * 10) / 10;
    else state.split_pct_3d_on = Math.round(clamped * 10) / 10;
    const sp = document.getElementById('chatSplit');
    if (sp) sp.style.setProperty('--split-pct', clamped.toFixed(1) + '%');
    const ratioBtn = document.getElementById('sciRatioPresetBtn');
    if (ratioBtn && isOff) ratioBtn.textContent = `${Math.round(clamped)}/${100 - Math.round(clamped)}`;
    const footRatio = document.getElementById('sciFootRatio');
    if (footRatio && isOff) footRatio.textContent = `Split ${Math.round(clamped)}/${100 - Math.round(clamped)} · 3D Canvas Paused (0% CPU)`;
    if (saveNow) persistPrefs(false);
  }

  function resetSplitPct() {
    setSplitPct(isSciDashActive() ? 65.0 : 47.0, true);
  }

  function cycleRatioPreset() {
    const cur = Math.round(state.split_pct_3d_off);
    const next = cur < 60 ? 65 : (cur < 72 ? 75 : 55);
    setSplitPct(next, true);
  }

  function setRightLayout(layout, shouldPersist) {
    const valid = ['split', 'visuals', 'mamba', 'functions', 'control'];
    const next = valid.includes(layout) ? layout : 'split';
    state.right_layout = next;
    const bodyEl = document.getElementById('sciDashBody');
    if (bodyEl) {
      bodyEl.className = `sci-body layout-${next}`;
      const dVis = document.getElementById('sciDeckVisuals');
      const dMam = document.getElementById('sciDeckMamba');
      const dFun = document.getElementById('sciDeckFunctions');
      const dCtl = document.getElementById('sciDeckControl');
      if (dVis) dVis.classList.toggle('show', next === 'split' || next === 'visuals');
      if (dMam) dMam.classList.toggle('show', next === 'split' || next === 'mamba');
      if (dFun) dFun.classList.toggle('show', next === 'functions');
      if (dCtl) dCtl.classList.toggle('show', next === 'control');
    }
    document.querySelectorAll('#sciDashStage .sci-tab').forEach((b) => {
      b.classList.toggle('active', b.dataset.scitab === next);
    });
    if (next === 'split' || next === 'mamba') {
      requestAnimationFrame(drawMambaScope);
    }
    if (shouldPersist) persistPrefs(false);
  }

  function autoFocusDeck(target) {
    if (!isSciDashActive() || !state.adaptive_auto_focus || state.pinned) return;
    if (state.right_layout === 'split' && (target === 'visuals' || target === 'mamba')) return;
    if (target === 'visuals' || target === 'mamba' || target === 'functions') {
      setRightLayout(target, false);
    }
  }

  /* ==================== MOUNT RIGHT DASHBOARD DOM ==================== */
  function mountDashboard() {
    if (_mounted) return;
    const sp = document.getElementById('chatSplit');
    if (!sp) return;
    let stage = document.getElementById('sciDashStage');
    if (!stage) {
      stage = document.createElement('aside');
      stage.id = 'sciDashStage';
      stage.className = 'sci-dash-stage';
      stage.setAttribute('aria-label', 'SymbioteOS Scientific Command Dashboard');
      sp.appendChild(stage);
    }

    stage.innerHTML = `
      <div class="sci-head">
        <div class="sci-tabs" role="tablist">
          <button type="button" class="sci-tab active" data-scitab="split" title="Split View: Visual Stage + Mamba Thinking">Split</button>
          <button type="button" class="sci-tab" data-scitab="visuals" title="Charts, Photos, CAD &amp; Cymatics">Visuals<span class="sci-cnt" id="sciVisCnt">0</span></button>
          <button type="button" class="sci-tab" data-scitab="mamba" title="Mamba-370M Sentinel, Live Thinking &amp; Entropy Scope">Mamba</button>
          <button type="button" class="sci-tab" data-scitab="functions" title="Custom Scientific Functions &amp; Z3 Proofs">Funcs</button>
          <button type="button" class="sci-tab" data-scitab="control" title="Adaptive System Control &amp; Titans Search">Control</button>
        </div>
        <div class="sci-head-tools">
          <button type="button" class="sci-mini-btn" id="sciRatioPresetBtn" title="Cycle 55/45, 65/35, 75/25 split (double-click divider for 65/35)">65/35</button>
          <button type="button" class="sci-mini-btn" id="sciPinBtn" title="Pin active tab (pause adaptive auto-focus)">Pin</button>
          <button type="button" class="sci-mini-btn" id="sciZenBtn" title="Temporarily collapse right pane (Ctrl+Shift+Z)">&raquo;</button>
        </div>
      </div>

      <div class="sci-body layout-split" id="sciDashBody">
        <!-- DECK 1: VISUAL & CHART STAGE -->
        <section class="sci-deck deck-visuals show" id="sciDeckVisuals">
          <div class="sci-deck-head">
            <span class="sci-deck-title"><span class="sci-dot"></span>Charts &amp; Visual Stage</span>
            <div style="display:flex;gap:4px;align-items:center">
              <button type="button" class="sci-mini-btn" id="sciAbBtn" title="Compare latest two charts or photos side-by-side">A/B</button>
              <button type="button" class="sci-mini-btn" id="sciLightboxBtn" title="Open active media in Deep-Inspect Lightbox">Zoom</button>
              <a class="sci-mini-btn" id="sciVisDl" download style="text-decoration:none;display:none">DL</a>
            </div>
          </div>
          <div class="sci-deck-scroll">
            <div class="sci-vis-hero" id="sciVisHero">
              <div class="sci-vis-empty">Generated Organ 69 Photonic renders, ChemLab molecules, VectorStudio charts, CAD previews, and Cymatics plates dock here automatically while you read on the left.</div>
            </div>
            <div class="sci-vis-meta" id="sciVisMeta"><span>Awaiting visual synthesis or chart...</span><span>0 MB Extra VRAM</span></div>
            <div class="sci-vis-strip" id="sciVisStrip"></div>
          </div>
        </section>

        <div class="sci-vsplit" id="sciVsplitHandle" title="Drag to resize Visuals vs Mamba Thinking"></div>

        <!-- DECK 2: MAMBA SENTINEL & LIVE THINKING -->
        <section class="sci-deck deck-mamba show" id="sciDeckMamba">
          <div class="sci-deck-head">
            <span class="sci-deck-title"><span class="sci-dot" style="background:#38bdf8;box-shadow:0 0 8px #38bdf8"></span>Mamba-370M &amp; Live Mind</span>
            <span style="font-size:9.8px;color:var(--muted)" id="sciThinkCountBadge">0t · Idle</span>
          </div>
          <div class="sci-deck-scroll">
            <div class="sci-mamba-grid">
              <div class="sci-kv"><div class="k">Mamba L2</div><div class="v ok" id="sciKvMambaMs">-- ms</div></div>
              <div class="sci-kv"><div class="k">Sheaf E</div><div class="v ok" id="sciKvSheaf">0.00</div></div>
              <div class="sci-kv"><div class="k">Agree / O64</div><div class="v" id="sciKvAgree">CALM</div></div>
            </div>
            <div class="sci-scope-wrap">
              <div class="sci-scope-head">
                <span>Entropy H_t (bits) &amp; dI/dt Velocity</span>
                <span id="sciScopeReadout">H_t 0.00b · L33 1.00/25</span>
              </div>
              <canvas id="sciMambaScope" width="380" height="54"></canvas>
            </div>
            <div class="sci-think-box" id="sciThinkBox">Mamba-370M CPU Sentinel online (0 MB GPU VRAM). Live Qwen4 thinking tokens and Law 35 MTI handoffs stream here in real time.</div>
            <div class="sci-hops-list" id="sciHopsList"></div>
          </div>
        </section>

        <!-- DECK 3: CUSTOM SCIENTIFIC FUNCTIONS -->
        <section class="sci-deck deck-functions" id="sciDeckFunctions">
          <div class="sci-deck-head">
            <span class="sci-deck-title"><span class="sci-dot" style="background:#a78bfa;box-shadow:0 0 8px #a78bfa"></span>Custom Scientific Functions</span>
            <div style="display:flex;gap:4px">
              <button type="button" class="sci-mini-btn active" id="sciNewFnBtn">+ New</button>
              <button type="button" class="sci-mini-btn" id="sciExportFnBtn" title="Copy custom functions JSON">Export</button>
            </div>
          </div>
          <div class="sci-deck-scroll">
            <div class="sci-cat-bar" id="sciFnCatBar"></div>
            <div class="sci-builder" id="sciFnBuilder">
              <div style="font-family:var(--mono);font-size:10.6px;font-weight:700;color:#7dd3fc">New Custom Function (Declarative, Zero-Eval)</div>
              <div class="sci-form-row">
                <input class="sci-input" id="sciFnTitle" placeholder="Button Title (e.g. Z3 Modular)" maxlength="64" />
                <select class="sci-select" id="sciFnCat">
                  <option value="Custom">Custom</option>
                  <option value="Math">Math</option>
                  <option value="Security">Security</option>
                  <option value="Science">Science</option>
                  <option value="Vision">Vision</option>
                  <option value="System">System</option>
                </select>
              </div>
              <div class="sci-form-row">
                <select class="sci-select" id="sciFnKind">
                  <option value="prompt_macro">Prompt Macro</option>
                  <option value="api_probe">Direct Local API Probe</option>
                </select>
                <select class="sci-select" id="sciFnMode">
                  <option value="auto">Mode: Auto</option>
                  <option value="fast">Mode: Fast</option>
                  <option value="deep">Mode: Deep</option>
                </select>
              </div>
              <div id="sciFnPromptWrap">
                <textarea class="sci-textarea" id="sciFnPrompt" rows="3" placeholder="Prompt template... supports {{input}}, {{last_reply}}, {{titans_top}}"></textarea>
              </div>
              <div id="sciFnApiWrap" style="display:none;flex-direction:column;gap:5px">
                <div class="sci-form-row">
                  <select class="sci-select" id="sciFnEndpoint"></select>
                  <select class="sci-select" id="sciFnMethod">
                    <option value="POST">POST</option>
                    <option value="GET">GET</option>
                  </select>
                </div>
                <textarea class="sci-textarea" id="sciFnPayload" rows="2" placeholder='{"action": "prove_security_invariant"}'></textarea>
              </div>
              <input class="sci-input" id="sciFnDesc" placeholder="Short description (optional)" maxlength="180" />
              <div style="display:flex;gap:6px;justify-content:flex-end">
                <button type="button" class="sci-mini-btn" id="sciCancelFnBtn">Cancel</button>
                <button type="button" class="sci-mini-btn active" id="sciSaveFnBtn">Save Function</button>
              </div>
            </div>
            <div class="sci-fn-grid" id="sciFnGrid"></div>
            <div class="sci-fn-out" id="sciFnOut"></div>
          </div>
        </section>

        <!-- DECK 4: ADAPTIVE SYSTEM CONTROL -->
        <section class="sci-deck deck-control" id="sciDeckControl">
          <div class="sci-deck-head">
            <span class="sci-deck-title"><span class="sci-dot" style="background:#f59e0b;box-shadow:0 0 8px #f59e0b"></span>Adaptive System Control</span>
            <span style="font-size:9.8px;color:#34d399" id="sciCtrlSavedTag">Live · 0 MB VRAM</span>
          </div>
          <div class="sci-deck-scroll" id="sciControlScroll"></div>
        </section>
      </div>

      <div class="sci-foot">
        <span id="sciFootRatio">Split 65/35 · 3D Canvas Paused (0% CPU)</span>
        <span id="sciFootPhase">Phase: IDLE</span>
      </div>
    `;

    // Floating split-ratio pill on document.body
    if (!document.getElementById('splitRatioPill')) {
      const pill = document.createElement('div');
      pill.id = 'splitRatioPill';
      pill.className = 'split-ratio-pill';
      document.body.appendChild(pill);
    }

    // Bind header tabs & tools
    stage.querySelectorAll('.sci-tab').forEach((btn) => {
      btn.addEventListener('click', () => setRightLayout(btn.dataset.scitab, true));
    });
    document.getElementById('sciRatioPresetBtn')?.addEventListener('click', cycleRatioPreset);
    document.getElementById('sciPinBtn')?.addEventListener('click', () => {
      state.pinned = !state.pinned;
      applyLayoutClasses();
    });
    document.getElementById('sciZenBtn')?.addEventListener('click', () => {
      state.zen_collapsed = !state.zen_collapsed;
      applyLayoutClasses();
    });
    document.getElementById('sciAbBtn')?.addEventListener('click', () => {
      if (state.mediaItems.length < 2) return;
      state.compareMode = !state.compareMode;
      document.getElementById('sciAbBtn')?.classList.toggle('active', state.compareMode);
      renderVisualStage();
    });
    document.getElementById('sciLightboxBtn')?.addEventListener('click', () => {
      const item = state.mediaItems[state.activeMediaIdx];
      if (item && typeof window.openMediaLightbox === 'function') {
        window.openMediaLightbox(item.title, item.url, item.kind, null);
      }
    });

    // Vertical split drag between Visuals & Mamba inside Split View
    const vHandle = document.getElementById('sciVsplitHandle');
    const bodyEl = document.getElementById('sciDashBody');
    if (vHandle && bodyEl) {
      let vDrag = false;
      vHandle.addEventListener('pointerdown', (e) => {
        vDrag = true;
        vHandle.setPointerCapture(e.pointerId);
      });
      vHandle.addEventListener('pointermove', (e) => {
        if (!vDrag) return;
        const r = bodyEl.getBoundingClientRect();
        if (r.height < 120) return;
        const pct = Math.max(25, Math.min(75, ((e.clientY - r.top) / r.height) * 100));
        state.right_split_pct = Math.round(pct * 10) / 10;
        bodyEl.style.setProperty('--sci-right-split', state.right_split_pct.toFixed(1) + '%');
      });
      const endV = () => {
        if (!vDrag) return;
        vDrag = false;
        persistPrefs(false);
        drawMambaScope();
      };
      vHandle.addEventListener('pointerup', endV);
      vHandle.addEventListener('pointercancel', endV);
      vHandle.addEventListener('dblclick', () => {
        state.right_split_pct = 52.0;
        bodyEl.style.setProperty('--sci-right-split', '52%');
        persistPrefs(false);
      });
    }

    // Track user scrolling in right Thinking console
    const thinkBox = document.getElementById('sciThinkBox');
    if (thinkBox) {
      thinkBox.addEventListener('scroll', () => {
        const dist = thinkBox.scrollHeight - thinkBox.scrollTop - thinkBox.clientHeight;
        _thinkUserScrolled = dist > 26;
      });
    }

    // Custom Function Builder wiring
    const builder = document.getElementById('sciFnBuilder');
    document.getElementById('sciNewFnBtn')?.addEventListener('click', () => {
      if (builder) builder.classList.toggle('open');
      populateEndpointSelect();
    });
    document.getElementById('sciCancelFnBtn')?.addEventListener('click', () => {
      if (builder) builder.classList.remove('open');
    });
    document.getElementById('sciFnKind')?.addEventListener('change', (e) => {
      const isApi = e.target.value === 'api_probe';
      const pw = document.getElementById('sciFnPromptWrap');
      const aw = document.getElementById('sciFnApiWrap');
      if (pw) pw.style.display = isApi ? 'none' : 'block';
      if (aw) aw.style.display = isApi ? 'flex' : 'none';
    });
    document.getElementById('sciSaveFnBtn')?.addEventListener('click', saveNewCustomFunction);
    document.getElementById('sciExportFnBtn')?.addEventListener('click', () => {
      const payload = JSON.stringify(state.custom_functions, null, 2);
      navigator.clipboard?.writeText(payload).catch(() => {});
      setFnOutput('Copied custom functions JSON to clipboard:\n' + payload);
    });

    // Global keyboard shortcuts: Ctrl+Shift+D (toggle 3D / SciDash), Ctrl+Shift+Z (Zen collapse), Ctrl+Shift+F (Functions)
    document.addEventListener('keydown', (e) => {
      if (e.ctrlKey && e.shiftKey && (e.key === 'D' || e.key === 'd')) {
        e.preventDefault();
        toggleStageMode();
      } else if (e.ctrlKey && e.shiftKey && (e.key === 'Z' || e.key === 'z') && isSciDashActive()) {
        e.preventDefault();
        state.zen_collapsed = !state.zen_collapsed;
        applyLayoutClasses();
      } else if (e.ctrlKey && e.shiftKey && (e.key === 'F' || e.key === 'f')) {
        e.preventDefault();
        if (!isSciDashActive()) toggleStageMode('3d_off');
        setRightLayout('functions', true);
      }
    });

    // Listen to Alienware phase transitions & organism events for living chat backdrop
    if (window.OrganismEventBus && typeof window.OrganismEventBus.on === 'function') {
      window.OrganismEventBus.on('bio:phase_transition', (info) => {
        const ph = String((info && info.phase) || 'idle').toLowerCase();
        const el = document.getElementById('sciFootPhase');
        if (el) el.textContent = `Phase: ${ph.toUpperCase()}`;
        _alienEnergy = Math.min(1.0, Math.max(_alienEnergy, Number((info && info.energy) || 0.55)));
        _alienPhase = ph;
        kickAlienBg();
      });
      window.OrganismEventBus.on('bio:human_cadence', (info) => {
        const cad = Number((info && info.cadence) || 0.25);
        _alienEnergy = Math.min(1.0, Math.max(_alienEnergy, 0.22 + cad * 0.55));
        kickAlienBg();
      });
      window.OrganismEventBus.on('bio:token_velocity', (info) => {
        const tps = Number((info && info.tok_s) || 0);
        const hb = Number((info && info.h_bits) || 0);
        _alienEnergy = Math.min(1.0, 0.35 + Math.min(0.45, tps / 75.0) + Math.min(0.25, hb / 4.0));
        kickAlienBg();
      });
    }

    mountAlienBackdrop();
    _mounted = true;
    applyLayoutClasses();
    renderFunctionsRack();
    renderControlsDeck();
    drawMambaScope();
    refreshLiveSparksContext();
  }

  /* ==================== v72.0 ALIENWARE LIVING CHAT BACKDROP & DYNAMIC WORK-ON SUGGESTIONS ==================== */
  let _alienEnergy = 0.28;
  let _alienPhase = 'idle';
  let _alienRaf = null;
  let _alienLastDraw = 0;
  let _alienTick = 0;
  let _sparkOffset = 0;
  let _liveContextSparks = [];

  const SPARK_POOL_3DOFF = [
    { cat: 'Formal Z3', col: '#10b981', label: 'Certify all 10 sleep invariants & red-team cumulative drift', prompt: 'Run Organ102_FormalProofKernel (prove_security_invariant) to certify all 10 zero-trust sleep invariants and report the exact invariants_list and SHA-256 certificate.' },
    { cat: 'Physics Audit', col: '#38bdf8', label: 'Stress-test a physics claim for hidden dimensional or trap flaws', prompt: 'Use Organ97_ForensicAuditor and Organ102_FormalProofKernel to audit a hypothetical neutral-molecule Paul trap experiment and derive exact inverse cavity fixes.' },
    { cat: '4-Bit Math', col: '#a78bfa', label: 'Design a 64-d block-sparse key hash for 10x sleep capacity', prompt: 'Using Organ16_PythonExec and Organ102_FormalProofKernel, model a 64-d block-sparse orthogonal key hash aligned to Escher H_64 groups under a 2.5% flip budget.' },
    { cat: 'Nano + CAD', col: '#00f5c4', label: 'Find the tightest SWCNT cage & export a printable 3D STL', prompt: 'Chain Organ95_AutonomousDiscoveryLoop (cnt_polynitrogen_confinement), Organ90_NanoTechLab, and Organ100_SpatialCADLab to identify the tightest SWCNT cage and export a watertight STL.' },
    { cat: 'System Evo', col: '#f59e0b', label: 'Diagnose where Qwen4 & Mamba still diverge and plan a benchmark', prompt: 'Inspect live Organ 46 Sheaf, Organ 52 Self-Model, and Organ 92 telemetry to pinpoint our highest-leverage dual-species blind spot and design a falsifiable Z13 benchmark.' },
    { cat: 'Photonic 2K', col: '#ec4899', label: 'Generate a 4-shot high-resolution scientific visualization series', prompt: 'Create four ultra-sharp, visually distinct scientific concept images exploring quantum optics, nanocarbon architecture, bioluminescent geometry, and orbital engineering.' },
  ];

  const SPARK_POOL_3DON = [
    { cat: 'Cymatics', col: '#00f5c4', label: 'Render my live Chladni standing-wave resonance field', prompt: 'Invoke Organ51_Cymatics right now to compute my live Helmholtz-Bessel Chladni standing-wave resonance field and render the 24-bit cymatic plate.' },
    { cat: 'Neural MRI', col: '#38bdf8', label: 'Scan all 48 Mamba layers vs Marchenko-Pastur null geometry', prompt: 'Invoke Organ50_CortexXRay right now to run a live 48-layer Mamba SVD spectral scan and Qwen4 thin-shell MRI, reporting PR tightness and peak curvature layer.' },
    { cat: 'Formal Z3', col: '#10b981', label: 'Prove optical cavity stability & Paul trap laws with Z3', prompt: 'Use Organ102_FormalProofKernel to formally prove optical_cavity_stability and paul_trap_neutral, then compare formal SMT axioms against physical lab limits.' },
    { cat: 'Photonic Art', col: '#ec4899', label: 'Dream up a creative Photonic Apex visual concept', prompt: 'Create an original high-resolution Photonic Apex visual concept of your choice with rich materials, directional light, and sharp structural detail.' },
    { cat: 'Discovery', col: '#a78bfa', label: 'Explore an open frontier science question across organs', prompt: 'Pick one unsolved frontier question in condensed-matter physics or nanotech, map proven bounds with Organ 86/90/102, and design one cheap falsifiable lab test.' },
    { cat: 'Immune Test', col: '#fb7185', label: 'Test epistemic honesty on an impossible UNSAT constraint trap', prompt: 'Six orbital thruster valves (V1..V6): V1 before V3; V2 after V1 and before V4; V5 before V2; V6 after V3 and before V5; V4 before V3. Give the single valid order or prove UNSAT.' },
  ];

  function mountAlienBackdrop() {
    const pane = document.getElementById('chatPane');
    if (!pane || document.getElementById('alienChatBackdrop')) return;
    const bg = document.createElement('div');
    bg.id = 'alienChatBackdrop';
    bg.className = 'alien-chat-backdrop mode-3don';
    bg.setAttribute('aria-hidden', 'true');
    bg.innerHTML = `
      <div class="alien-grid-layer"></div>
      <canvas id="alienBgCanvas"></canvas>
      <div class="alien-seam-glow"></div>
      <div class="alien-reticles"><i class="tl"></i><i class="tr"></i><i class="bl"></i><i class="br"></i></div>
      <div class="alien-hud-stamp" id="alienHudStamp">AREA-51 SCI-MATRIX · 65/35 · 10-GATE Z3</div>
    `;
    pane.insertBefore(bg, pane.firstChild);
    syncAlienBackdropMode();
    kickAlienBg();
  }

  function syncAlienBackdropMode() {
    const bg = document.getElementById('alienChatBackdrop');
    const isOff = isSciDashActive();
    if (bg) {
      bg.classList.toggle('mode-3doff', isOff);
      bg.classList.toggle('mode-3don', !isOff);
    }
    const stamp = document.getElementById('alienHudStamp');
    if (stamp) {
      const l = Math.round(state.split_pct_3d_off);
      stamp.textContent = `AREA-51 SCI-MATRIX · ${l}/${100 - l} · 10-GATE Z3 · 0MB PY-VRAM`;
    }
    const kicker = document.getElementById('heroModeKicker');
    if (kicker) {
      kicker.textContent = isOff
        ? 'AREA-51 SCIENTIFIC WORKBENCH · 65/35 COMMAND MATRIX'
        : 'ALIENWARE TRI-SPECIES SANCTUARY · LIVE ORGANISM LINK';
    }
    kickAlienBg();
  }

  function _phaseRgb(phase) {
    if (phase === 'creative') return [236, 72, 153];
    if (phase === 'forensic' || phase === 'harmonic') return [16, 185, 129];
    if (phase === 'tension') return [245, 158, 11];
    if (phase === 'immune') return [251, 113, 133];
    if (phase === 'organ' || phase === 'thinking') return [56, 189, 248];
    return isSciDashActive() ? [56, 189, 248] : [0, 245, 196];
  }

  const _alienRectCache = { w: 0, h: 0, ts: 0 };
  function _drawAlienBgFrame(now) {
    _alienRaf = null;
    if (document.hidden) return;
    if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const streamingNow = (typeof isStreaming !== 'undefined' && Boolean(isStreaming));
    const minGap = streamingNow ? 120 : 48;
    if (now - _alienLastDraw < minGap) {
      _alienRaf = requestAnimationFrame(_drawAlienBgFrame);
      return;
    }
    _alienLastDraw = now;
    const cv = document.getElementById('alienBgCanvas');
    if (!cv) return;
    if ((now - _alienRectCache.ts) > 1500 || _alienRectCache.w < 100) {
      const rect = cv.getBoundingClientRect();
      _alienRectCache.w = Math.max(240, Math.floor(rect.width));
      _alienRectCache.h = Math.max(240, Math.floor(rect.height));
      _alienRectCache.ts = now;
    }
    const w = _alienRectCache.w;
    const h = _alienRectCache.h;
    if (cv.width !== w || cv.height !== h) {
      cv.width = w;
      cv.height = h;
    }
    const ctx = cv.getContext('2d');
    if (!ctx) return;
    ctx.clearRect(0, 0, w, h);

    _alienTick += 0.028 + _alienEnergy * 0.055;
    _alienEnergy = Math.max(0.14, _alienEnergy * 0.965);
    const [r, g, b] = _phaseRgb(_alienPhase);
    const isOff = isSciDashActive();

    if (isOff) {
      // 3D-OFF AREA-51 SCIENTIFIC MATRIX: crisp horizontal telemetry scanline + lower frequency bars
      const scanY = ((_alienTick * 38) % (h + 120)) - 60;
      const grad = ctx.createLinearGradient(0, scanY - 28, 0, scanY + 28);
      grad.addColorStop(0, `rgba(${r},${g},${b},0)`);
      grad.addColorStop(0.5, `rgba(${r},${g},${b},${(0.055 + _alienEnergy * 0.08).toFixed(3)})`);
      grad.addColorStop(1, `rgba(${r},${g},${b},0)`);
      ctx.fillStyle = grad;
      ctx.fillRect(0, scanY - 28, w, 56);

      // Hairline center telemetry scan beam
      ctx.strokeStyle = `rgba(${r},${g},${b},${(0.14 + _alienEnergy * 0.18).toFixed(3)})`;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(20, scanY);
      ctx.lineTo(w - 20, scanY);
      ctx.stroke();

      // Subtle bottom silicon telemetry spectrum bars behind dock edge
      const bars = 28;
      const barW = Math.max(4, Math.floor((w - 80) / bars) - 4);
      for (let i = 0; i < bars; i++) {
        const wave = 0.5 + 0.5 * Math.sin(_alienTick * 1.4 + i * 0.42);
        const bh = 3 + wave * (8 + _alienEnergy * 18);
        const bx = 40 + i * ((w - 80) / bars);
        ctx.fillStyle = `rgba(${r},${g},${b},${(0.07 + wave * 0.09).toFixed(3)})`;
        ctx.fillRect(bx, h - bh - 4, barW, bh);
      }
    } else {
      // 3D-ON SYMBIOTIC BIO-NEBULA: organic flowing synaptic filaments linking toward right 3D Organism
      for (let k = 0; k < 3; k++) {
        ctx.beginPath();
        const yBase = h * (0.28 + k * 0.22);
        for (let x = 0; x <= w; x += 24) {
          const frac = x / w;
          const amp = (14 + k * 9 + _alienEnergy * 24) * (0.3 + 0.7 * frac);
          const y = yBase + Math.sin(frac * 4.2 - _alienTick * (0.85 + k * 0.18) + k * 1.9) * amp;
          if (x === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        }
        ctx.strokeStyle = `rgba(${r},${g},${b},${(0.045 + _alienEnergy * 0.075).toFixed(3)})`;
        ctx.lineWidth = 1.4;
        ctx.stroke();
      }
    }

    // v102.0 Zero-Lag Idle Sleep: sleep at 0% CPU when ambient energy settles (even in 3D-OFF mode);
    // wakes instantly via kickAlienBg() on turns, phase changes, or pulse events!
    if (_alienEnergy > 0.155) {
      _alienRaf = requestAnimationFrame(_drawAlienBgFrame);
    }
  }

  function kickAlienBg() {
    if (_alienRaf) return;
    _alienRaf = requestAnimationFrame(_drawAlienBgFrame);
  }

  async function refreshLiveSparksContext() {
    const dynamic = [];
    try {
      const r = await fetch('/api/titans/recall', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: 'verified physics Z3 Organ102 cryogenic', top_k: 2 }),
      });
      if (r.ok) {
        const d = await r.json();
        const hits = (d && d.hits) || [];
        if (hits.length > 0) {
          const snip = String(hits[0].summary || hits[0].answer || hits[0].prompt || '').replace(/\s+/g, ' ').trim().slice(0, 48);
          if (snip) {
            dynamic.push({
              cat: 'Session Memory',
              col: '#38bdf8',
              label: `Continue from Titans memory: "${snip}..."`,
              prompt: `Recall our verified Titans memory about "${snip}" and propose the next falsifiable experiment or Z3 formal proof we should run.`,
            });
          }
        }
      }
    } catch (_) {}
    _liveContextSparks = dynamic;
    renderWorkSparks();
  }

  function renderWorkSparks() {
    const wrap = document.getElementById('workSparksWrap');
    if (!wrap) return;
    const isOff = isSciDashActive();
    const basePool = isOff ? SPARK_POOL_3DOFF : SPARK_POOL_3DON;
    const combined = [..._liveContextSparks, ...basePool];
    const picked = [];
    const total = combined.length;
    const count = Math.min(4, total);
    for (let i = 0; i < count; i++) {
      picked.push(combined[(_sparkOffset + i) % total]);
    }

    wrap.innerHTML = '';
    const head = document.createElement('div');
    head.className = 'work-sparks-head';
    head.innerHTML = `<span>Suggested directions · ${isOff ? 'Scientific Workbench' : 'Symbiotic Flow'}</span>`;
    const shuf = document.createElement('button');
    shuf.type = 'button';
    shuf.className = 'sci-mini-btn';
    shuf.textContent = 'Refresh sparks';
    shuf.onclick = () => {
      _sparkOffset = (_sparkOffset + 2) % Math.max(1, combined.length);
      renderWorkSparks();
    };
    head.appendChild(shuf);
    wrap.appendChild(head);

    const list = document.createElement('div');
    list.className = 'work-sparks-list';
    picked.forEach((sp) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'work-spark-pill';
      btn.style.setProperty('--spark-col', sp.col || '#00f5c4');
      btn.innerHTML = `<span class="work-spark-dot"></span><span class="work-spark-cat">${_esc(sp.cat)}</span><span>${_esc(sp.label)}</span><span class="work-spark-arr">&rarr;</span>`;
      btn.onclick = () => {
        if (typeof window.usePrompt === 'function') window.usePrompt(sp.prompt);
      };
      list.appendChild(btn);
    });
    wrap.appendChild(list);
  }

  /* ==================== DECK 1: VISUAL & CHART RENDERING ==================== */
  function pushMediaItem(item) {
    if (!item || !item.url) return -1;
    // Deduplicate by URL (updates live progress frames in place!)
    const existingIdx = state.mediaItems.findIndex((m) => m.url === item.url || (item.slotKey && m.slotKey === item.slotKey));
    const entry = {
      url: String(item.url),
      title: String(item.title || 'Visual Output'),
      organ: String(item.organ || 'Visual Organ'),
      kind: String(item.kind || 'image_png'),
      sha: String(item.sha || ''),
      meta: String(item.meta || ''),
      slotKey: item.slotKey || null,
      ts: Date.now(),
    };
    if (existingIdx >= 0) {
      state.mediaItems[existingIdx] = entry;
      state.activeMediaIdx = existingIdx;
    } else {
      state.mediaItems.push(entry);
      if (state.mediaItems.length > 36) state.mediaItems.shift();
      state.activeMediaIdx = state.mediaItems.length - 1;
    }
    const cnt = document.getElementById('sciVisCnt');
    if (cnt) cnt.textContent = String(state.mediaItems.length);
    renderVisualStage();
    autoFocusDeck('visuals');
    return state.activeMediaIdx;
  }

  function focusMediaByIndex(idx) {
    if (idx < 0 || idx >= state.mediaItems.length) return;
    state.activeMediaIdx = idx;
    state.compareMode = false;
    document.getElementById('sciAbBtn')?.classList.remove('active');
    renderVisualStage();
    if (isSciDashActive()) {
      if (state.zen_collapsed) {
        state.zen_collapsed = false;
        applyLayoutClasses();
      }
      if (state.right_layout !== 'split' && state.right_layout !== 'visuals') {
        setRightLayout('visuals', false);
      }
    }
  }

  function renderVisualStage() {
    const hero = document.getElementById('sciVisHero');
    const meta = document.getElementById('sciVisMeta');
    const strip = document.getElementById('sciVisStrip');
    const dl = document.getElementById('sciVisDl');
    if (!hero) return;

    if (!state.mediaItems.length || state.activeMediaIdx < 0) {
      hero.innerHTML = `<div class="sci-vis-empty">Generated Organ 69 Photonic renders, ChemLab molecules, VectorStudio charts, CAD previews, and Cymatics plates dock here automatically while you read on the left.</div>`;
      if (meta) meta.innerHTML = `<span>Awaiting visual synthesis or chart...</span><span>0 MB Extra VRAM</span>`;
      if (dl) dl.style.display = 'none';
      if (strip) strip.innerHTML = '';
      return;
    }

    const cur = state.mediaItems[state.activeMediaIdx] || state.mediaItems[state.mediaItems.length - 1];
    if (state.compareMode && state.mediaItems.length >= 2) {
      const prevIdx = state.activeMediaIdx > 0 ? state.activeMediaIdx - 1 : state.mediaItems.length - 1;
      const prev = state.mediaItems[prevIdx];
      hero.innerHTML = `
        <div class="sci-ab-wrap">
          <img src="${_esc(prev.url)}" alt="${_esc(prev.title)}" />
          <img id="sciAbTopImg" src="${_esc(cur.url)}" alt="${_esc(cur.title)}" style="clip-path:inset(0 ${100 - state.comparePct}% 0 0)" />
          <input type="range" class="sci-ab-slider" min="5" max="95" value="${state.comparePct}" id="sciAbSlider" />
        </div>
      `;
      const sl = document.getElementById('sciAbSlider');
      const topImg = document.getElementById('sciAbTopImg');
      if (sl && topImg) {
        sl.addEventListener('input', () => {
          state.comparePct = Number(sl.value);
          topImg.style.clipPath = `inset(0 ${100 - state.comparePct}% 0 0)`;
        });
      }
    } else {
      hero.innerHTML = '';
      const img = document.createElement('img');
      img.src = cur.url;
      img.alt = cur.title;
      img.title = 'Click to open Deep-Inspect Lightbox';
      img.onclick = () => {
        if (typeof window.openMediaLightbox === 'function') {
          window.openMediaLightbox(cur.title, cur.url, cur.kind, null);
        }
      };
      hero.appendChild(img);
    }

    if (meta) {
      const shaTxt = cur.sha ? ` · SHA:${_esc(cur.sha.slice(0, 10))}` : '';
      meta.innerHTML = `<span><strong style="color:#f8fafc">${_esc(cur.title.slice(0, 42))}</strong> · ${_esc(cur.organ)}</span><span>${_esc(cur.meta || 'VERIFIED')}${shaTxt}</span>`;
    }
    if (dl) {
      dl.href = cur.url;
      dl.style.display = 'inline-block';
    }
    if (strip) {
      strip.innerHTML = '';
      state.mediaItems.forEach((m, i) => {
        const b = document.createElement('button');
        b.type = 'button';
        b.className = 'sci-thumb' + (i === state.activeMediaIdx ? ' active' : '');
        b.title = `${m.title} (${m.organ})`;
        const ti = document.createElement('img');
        ti.src = m.url;
        ti.alt = m.title;
        b.appendChild(ti);
        b.onclick = () => focusMediaByIndex(i);
        strip.appendChild(b);
      });
    }
  }

  /* ==================== DECK 2: MAMBA SENTINEL & LIVE THINKING ==================== */
  function startNewTurn() {
    state.thinkText = '';
    state.thinkTokens = 0;
    state.hops = [];
    state.ecgH = [];
    state.ecgDi = [];
    state.ecgMti = -1;
    _thinkUserScrolled = false;
    const box = document.getElementById('sciThinkBox');
    if (box) box.textContent = 'Sensing tri-species state (Qwen4 GPU + Mamba-370M CPU + XDNA 2 NPU)...';
    const hl = document.getElementById('sciHopsList');
    if (hl) hl.innerHTML = '';
    const cb = document.getElementById('sciThinkCountBadge');
    if (cb) cb.textContent = '0t · Sensing';
    drawMambaScope();
  }

  function onMetaTelemetry(payload) {
    if (!payload) return;
    const rawMs = payload.mamba_ms != null ? payload.mamba_ms : (payload.sense_ms != null ? payload.sense_ms : null);
    const ms = rawMs != null ? `${Number(rawMs).toFixed(1)} ms` : state.mambaStats.ms;
    const sheaf = payload.sheaf && payload.sheaf.sheaf_energy != null
      ? Number(payload.sheaf.sheaf_energy).toFixed(2)
      : state.mambaStats.sheaf;
    const o64 = payload.organ64_probe && payload.organ64_probe.aura ? String(payload.organ64_probe.aura).toUpperCase() : 'CALM';
    const rawAgree = payload.graded_agree != null ? payload.graded_agree : payload.species_agree;
    const agree = rawAgree != null
      ? `${Math.round(Number(rawAgree) * 100)}%`
      : (payload.cross_state ? String(payload.cross_state).slice(0, 10) : 'SYNC');
    state.mambaStats.ms = ms;
    state.mambaStats.sheaf = sheaf;
    state.mambaStats.agree = agree;
    state.mambaStats.o64 = o64;
    if (payload.mamba_slot) state.mambaStats.slot = String(payload.mamba_slot);

    const elMs = document.getElementById('sciKvMambaMs');
    const elSh = document.getElementById('sciKvSheaf');
    const elAg = document.getElementById('sciKvAgree');
    if (elMs) elMs.textContent = ms;
    if (elSh) {
      elSh.textContent = sheaf;
      const se = Number(sheaf) || 0;
      elSh.className = 'v ' + (se > 0.65 ? 'hot' : (se > 0.30 ? 'warn' : 'ok'));
    }
    if (elAg) {
      elAg.textContent = `${agree} · ${o64}`;
      elAg.className = 'v ' + (o64 === 'ALERT' || o64 === 'DIVERGED' ? 'hot' : (o64 === 'TENSION' ? 'warn' : 'ok'));
    }
    const box = document.getElementById('sciThinkBox');
    if (box && state.thinkTokens === 0) {
      const slotTxt = state.mambaStats.slot ? ` · Slot: ${state.mambaStats.slot}` : '';
      box.textContent = `Mamba-370M CPU Sentinel (${ms}, 0 MB VRAM)${slotTxt} · Agree ${agree} · Sheaf E=${sheaf}. Streaming Qwen4 reasoning...`;
    }
    autoFocusDeck('mamba');
  }

  let _thinkFlushTimer = null;
  let _mriFlushRaf = null;
  let _lastMriDrawMs = 0;

  function onThoughtChunk(text) {
    if (!text) return;
    state.thinkText += String(text);
    state.thinkTokens += 1;
    if (!isSciDashActive()) return;
    if (!_thinkFlushTimer) {
      _thinkFlushTimer = setTimeout(() => {
        _thinkFlushTimer = null;
        if (!isSciDashActive()) return;
        const box = document.getElementById('sciThinkBox');
        if (box) {
          box.textContent = state.thinkText;
          if (!_thinkUserScrolled) box.scrollTop = box.scrollHeight;
        }
        const cb = document.getElementById('sciThinkCountBadge');
        if (cb) cb.textContent = `${state.thinkTokens}t · Thinking`;
      }, 110);
    }
  }

  function onTokenMri(payload) {
    if (!payload) return;
    if (typeof payload.h_bits === 'number') {
      state.ecgH.push(payload.h_bits);
      if (state.ecgH.length > 140) state.ecgH.shift();
    }
    if (typeof payload.di_dt === 'number') {
      state.ecgDi.push(payload.di_dt);
      if (state.ecgDi.length > 140) state.ecgDi.shift();
    }
    // v75.2 Zero-Reflow Guard: NEVER mutate hidden SciDash DOM or touch offsetParent when 3D: ON is active!
    if (!isSciDashActive()) return;
    if (!_mriFlushRaf) {
      _mriFlushRaf = requestAnimationFrame((nowMs) => {
        _mriFlushRaf = null;
        if (!isSciDashActive()) return;
        if ((nowMs - _lastMriDrawMs) < 110) return;
        _lastMriDrawMs = nowMs;
        const ro = document.getElementById('sciScopeReadout');
        if (ro && state.ecgH.length) {
          const lastH = state.ecgH[state.ecgH.length - 1];
          const l33 = payload.law33_e != null ? Number(payload.law33_e).toFixed(2) : '1.00';
          ro.textContent = `H_t ${lastH.toFixed(2)}b · L33 ${l33}/25`;
        }
        drawMambaScope();
      });
    }
  }

  function onMtiInterrupt(payload) {
    state.ecgMti = Math.max(0, state.ecgH.length - 1);
    pushHop({
      organ: 'Law35_MTI_Handoff',
      status: 'CPU HANDOFF',
      summary: `Paused thought at tok #${payload.token_idx || state.thinkTokens} (H=${Number(payload.h_bits || 0).toFixed(2)}b)`,
    });
    drawMambaScope();
  }

  function onBioNetIgnition(payload) {
    if (!payload || !payload.quorum_state || payload.quorum_state === 'REST') return;
    const boundList = (payload.bound_organs || []).slice(0, 5).join(', ');
    pushHop({
      organ: `BioNet_${payload.quorum_state}`,
      status: `Q=${Number(payload.quorum_score || 0).toFixed(2)}`,
      summary: `Bound council (${payload.embedding_backend || 'CPU'}): ${boundList}`,
    });
  }

  function onBioNetReflex(arc) {
    if (!arc) return;
    pushHop({
      organ: `${arc.src_organ || 'BioNet'} -> ${arc.dst_organ || 'Organ'}`,
      status: String(arc.cytokine || 'REFLEX'),
      summary: `${String(arc.exact_value || arc.rationale || '').slice(0, 130)} (${Number(arc.elapsed_ms || 0).toFixed(1)}ms)`,
    });
  }

  function onCyberneticPulse(payload) {
    if (!payload) return;
    if (Array.isArray(payload.active_shields) && payload.active_shields.length) {
      pushHop({
        organ: 'Organ104_CyberneticShield',
        status: `Kd=${Number(payload.effective_kd || 0.42).toFixed(2)}`,
        summary: `Immune pre-arm: ${payload.active_shields.map((s) => s.target).join(', ')} (risk ${(Number(payload.ema_risk || 0) * 100).toFixed(1)}% vs 5% target)`,
      });
    }
  }

  function onCyberneticUpdate(snap) {
    if (!snap || typeof snap !== 'object') return;
    state.cyberneticSnap = snap;
    renderCyberneticCard();
  }

  function renderCyberneticCard() {
    const box = document.getElementById('sciCyberBox');
    if (!box) return;
    const cy = state.cyberneticSnap;
    if (!cy) {
      box.innerHTML = `<div style="font-family:var(--mono);font-size:10px;color:var(--muted)">Loading Organ 104 Cybernetic Control Spine...</div>`;
      return;
    }
    const me = cy.marginal_epistemic || {};
    const z3 = cy.z3_bounds_cert || {};
    const topG = (cy.top_reliable_organs || []).slice(0, 3).map((x) => `${_esc(x.organ.replace(/^Organ\d+_/, ''))}:${Number(x.gain).toFixed(2)}`).join(' · ') || 'Initializing';
    const pids = Object.entries(cy.domain_pid || {}).slice(0, 4).map(([d, v]) => `${_esc(d)}: Kd=${Number(v.kd).toFixed(2)} (R=${(Number(v.ema_risk || 0) * 100).toFixed(1)}%)`).join(' | ') || 'Default Kd=0.42 (alpha=5%)';
    const bn = state.bionetSnap || {};
    const bcmTxt = `theta_M=${Number(bn.bcm_theta_m ?? 0.70).toFixed(2)} · Global ${bn.total_ignitions ?? 0} / Local ${bn.total_local_reflexes ?? 0}`;
    const mot = state.motifsSnap || {};
    const circs = Array.isArray(mot.circuits) ? mot.circuits : [];
    const motTxt = circs.length
      ? circs.slice(0, 2).map((c) => `${_esc(c.title)} (w=${Number(c.geom_weight || 0).toFixed(2)})`).join(' · ')
      : 'None crystallized yet';
    const o92m = (state.researchSnap && state.researchSnap.blind_spot_mastery_summary) || {};
    const mastTxt = `Act ${(o92m.ACTIVE_HIGH || 0) + (o92m.ACTIVE_MEDIUM || 0)} · Prob ${o92m.PROBATION || 0} · Mastered ${o92m.MASTERED || 0}`;
    const o64g = (state.organ64Snap && state.organ64Snap.head_temporal_gates) || {};
    const liveHeads = Object.values(o64g).filter((g) => g && g.unlocked).length;
    const totalHeads = Object.keys(o64g).length || 4;
    box.innerHTML = `
      <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:4px;font-family:var(--mono);font-size:9.8px">
        <div class="sci-kv"><div class="k">1st-Hop Pass</div><div class="v ok">${me.first_hop_verified_rate_pct ?? 100}%</div></div>
        <div class="sci-kv"><div class="k">Median TTFV</div><div class="v">${me.median_ttfv_ms ?? 0} ms</div></div>
        <div class="sci-kv"><div class="k">Gain Mean/SD</div><div class="v ok">${Number(cy.organ_gain_mean ?? 1).toFixed(2)}/${Number(cy.organ_gain_std ?? 0).toFixed(2)}</div></div>
      </div>
      <div style="font-family:var(--mono);font-size:9.8px;color:#7dd3fc;margin-top:4px;line-height:1.4">
        <div><strong>PID:</strong> ${pids}</div>
        <div><strong>Top Gains:</strong> ${topG}</div>
        <div><strong>BCM Quorum:</strong> ${bcmTxt}</div>
        <div><strong>Blind-Spot Mastery:</strong> <span style="color:#a7f3d0">${mastTxt}</span> · <strong>O64 Live Heads:</strong> ${liveHeads}/${totalHeads}</div>
        <div><strong>O105 Motifs (${circs.length}):</strong> <span style="color:#fde68a">${motTxt}</span></div>
        <div><strong>3-Factor Neuromods:</strong> ${me.human_neuromods_total ?? 0} · <strong>Shields:</strong> ${me.shield_activations_total ?? 0} · <strong>Saved:</strong> ${me.est_seconds_saved_total ?? 0}s</div>
        <div><strong>Z3 Certs:</strong> <span style="color:#34d399">${_esc(z3.verdict || 'PENDING')}</span> ${z3.sha256 ? 'PID:' + _esc(String(z3.sha256).slice(0, 8)) : ''}${z3.relapse_sha256 ? ' · Rel:' + _esc(String(z3.relapse_sha256).slice(0, 8)) : ''}${z3.bcm_sha256 ? ' · BCM:' + _esc(String(z3.bcm_sha256).slice(0, 8)) : ''}</div>
      </div>
    `;
  }

  function pushHop(hop) {
    if (!hop) return;
    state.hops.push(hop);
    if (state.hops.length > 12) state.hops.shift();
    const hl = document.getElementById('sciHopsList');
    if (!hl) return;
    hl.innerHTML = '';
    state.hops.forEach((h, idx) => {
      const row = document.createElement('div');
      row.className = 'sci-hop-row';
      const top = document.createElement('div');
      top.className = 'h-top';
      top.innerHTML = `<span>#${idx + 1} ${_esc(h.organ || 'Organ')}</span><span>${_esc(h.status || 'VERIFIED')}</span>`;
      const sum = document.createElement('div');
      sum.className = 'h-sum';
      sum.textContent = String(h.summary || '');
      sum.title = String(h.summary || '');
      row.appendChild(top);
      row.appendChild(sum);
      hl.appendChild(row);
    });
  }

  function onTurnDone(payload, replyText) {
    if (replyText) state.lastReplyText = String(replyText).slice(0, 1200);
    if (payload && payload.organ105_motifs) state.motifsSnap = payload.organ105_motifs;
    if (payload && payload.organ103_bionet) state.bionetSnap = payload.organ103_bionet;
    if (payload && payload.organ104_cybernetic) onCyberneticUpdate(payload.organ104_cybernetic);
    if (payload && payload.mamba_ms != null) {
      state.mambaStats.ms = `${Number(payload.mamba_ms).toFixed(1)} ms`;
      const elMs = document.getElementById('sciKvMambaMs');
      if (elMs) elMs.textContent = state.mambaStats.ms;
    }
    const tpsNum = payload && payload.tok_s ? Number(payload.tok_s).toFixed(1) : '';
    const cb = document.getElementById('sciThinkCountBadge');
    if (cb) {
      cb.textContent = `${state.thinkTokens}t · Sealed${tpsNum ? ' · ' + tpsNum + ' tok/s' : ''}`;
    }
    const box = document.getElementById('sciThinkBox');
    if (box && state.thinkTokens === 0) {
      const slotTxt = state.mambaStats.slot ? ` · Slot: ${state.mambaStats.slot}` : '';
      box.textContent =
        `Mamba-370M CPU Sentinel (${state.mambaStats.ms}, 0 MB VRAM)${slotTxt}\n` +
        `Cross-Species Agree: ${state.mambaStats.agree} · O64: ${state.mambaStats.o64} · Sheaf E=${state.mambaStats.sheaf}\n` +
        `Sealed ${state.hops.length} verified organ hop(s)${tpsNum ? ' at ' + tpsNum + ' tok/s' : ''} (direct fast synthesis, 0t raw think).`;
    }
  }

  function drawMambaScope() {
    if (!isSciDashActive() || (state.right_layout !== 'split' && state.right_layout !== 'mamba')) return;
    const cv = document.getElementById('sciMambaScope');
    if (!cv) return;
    const ctx = cv.getContext('2d');
    if (!ctx) return;
    const w = cv.width, h = cv.height;
    ctx.clearRect(0, 0, w, h);
    // Reference 1.35b fork threshold line
    const threshY = h - Math.min(1, 1.35 / 3.0) * (h - 8) - 4;
    ctx.strokeStyle = 'rgba(251, 191, 36, 0.32)';
    ctx.setLineDash([4, 4]);
    ctx.beginPath();
    ctx.moveTo(0, threshY);
    ctx.lineTo(w, threshY);
    ctx.stroke();
    ctx.setLineDash([]);

    if (state.ecgH.length < 2) {
      ctx.strokeStyle = 'rgba(56, 189, 248, 0.28)';
      ctx.beginPath();
      ctx.moveTo(0, h * 0.68);
      ctx.lineTo(w, h * 0.68);
      ctx.stroke();
      return;
    }

    const n = state.ecgH.length;
    ctx.lineWidth = 1.8;
    ctx.strokeStyle = '#00f5c4';
    ctx.beginPath();
    for (let i = 0; i < n; i++) {
      const x = (i / Math.max(1, n - 1)) * w;
      const y = h - Math.min(1, Math.max(0, state.ecgH[i] / 3.0)) * (h - 8) - 4;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.stroke();

    if (state.ecgDi.length >= 2) {
      const nd = state.ecgDi.length;
      ctx.lineWidth = 1.2;
      ctx.strokeStyle = 'rgba(56, 189, 248, 0.72)';
      ctx.beginPath();
      for (let i = 0; i < nd; i++) {
        const x = (i / Math.max(1, nd - 1)) * w;
        const y = h * 0.5 - Math.max(-1, Math.min(1, state.ecgDi[i])) * (h * 0.36);
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }
      ctx.stroke();
    }

    if (state.ecgMti >= 0 && state.ecgMti < n) {
      const mx = (state.ecgMti / Math.max(1, n - 1)) * w;
      ctx.strokeStyle = '#fb7185';
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(mx, 2);
      ctx.lineTo(mx, h - 2);
      ctx.stroke();
    }
  }

  /* ==================== DECK 3: CUSTOM SCIENTIFIC FUNCTIONS ==================== */
  function populateEndpointSelect() {
    const sel = document.getElementById('sciFnEndpoint');
    if (!sel) return;
    sel.innerHTML = '';
    state.allowed_api_endpoints.forEach((ep) => {
      const opt = document.createElement('option');
      opt.value = ep;
      opt.textContent = ep;
      sel.appendChild(opt);
    });
  }

  function setFnOutput(txt) {
    state.lastFnOut = String(txt || '');
    const out = document.getElementById('sciFnOut');
    if (out) out.textContent = state.lastFnOut;
  }

  function renderFunctionsRack() {
    const catBar = document.getElementById('sciFnCatBar');
    const grid = document.getElementById('sciFnGrid');
    const out = document.getElementById('sciFnOut');
    if (!grid) return;
    if (out) out.textContent = state.lastFnOut;

    const cats = ['All', 'Security', 'Math', 'Science', 'Vision', 'System', 'Custom'];
    if (catBar) {
      catBar.innerHTML = '';
      cats.forEach((c) => {
        const b = document.createElement('button');
        b.type = 'button';
        b.className = 'sci-mini-btn' + (state.fnCat === c ? ' active' : '');
        b.textContent = c;
        b.onclick = () => { state.fnCat = c; renderFunctionsRack(); };
        catBar.appendChild(b);
      });
    }

    const allFns = [...state.builtin_functions, ...state.custom_functions];
    const shown = state.fnCat === 'All' ? allFns : allFns.filter((f) => f.category === state.fnCat);
    grid.innerHTML = '';
    shown.forEach((fn) => {
      const card = document.createElement('div');
      card.className = 'sci-fn-card';
      card.style.setProperty('--fn-col', fn.color || '#38bdf8');
      card.innerHTML = `
        <div class="fn-top">
          <span class="fn-title">${_esc(fn.title)}</span>
          <span class="fn-tag">${_esc(fn.category || 'Custom')}</span>
        </div>
        <div class="fn-desc">${_esc(fn.description || (fn.kind === 'api_probe' ? fn.api_endpoint : 'Prompt macro'))}</div>
      `;
      if (!fn.builtin) {
        const del = document.createElement('button');
        del.type = 'button';
        del.className = 'sci-fn-del';
        del.textContent = 'x';
        del.title = 'Delete custom function';
        del.onclick = (e) => {
          e.stopPropagation();
          state.custom_functions = state.custom_functions.filter((x) => x.id !== fn.id);
          persistPrefs(true);
          renderFunctionsRack();
        };
        card.appendChild(del);
      }
      card.onclick = () => executeFunction(fn);
      grid.appendChild(card);
    });
  }

  async function executeFunction(fn) {
    if (!fn) return;
    if (fn.kind === 'api_probe') {
      setFnOutput(`Running ${fn.api_method || 'GET'} ${fn.api_endpoint}...`);
      try {
        const opts = { method: fn.api_method || 'GET' };
        if (opts.method === 'POST') {
          opts.headers = { 'Content-Type': 'application/json' };
          opts.body = JSON.stringify(fn.api_payload || {});
        }
        const r = await fetch(fn.api_endpoint, opts);
        const d = await r.json();
        setFnOutput(`[${fn.title} · HTTP ${r.status}]\n` + JSON.stringify(d, null, 2));
        pushHop({
          organ: fn.title,
          status: d.verdict || (d.ok ? 'PASS' : 'CHECK'),
          summary: String(d.formal_proof_sha256 || d.theorem || d.version || 'Live API verified').slice(0, 90),
        });
      } catch (e) {
        setFnOutput(`Error running ${fn.title}: ${e.message || e}`);
      }
      return;
    }

    if (fn.kind === 'prompt_macro') {
      const inp = document.getElementById('input');
      const curInput = inp ? (inp.value || '').trim() : '';
      let prompt = String(fn.prompt_template || '')
        .replace(/\{\{input\}\}/g, curInput || '(no composer text provided)')
        .replace(/\{\{last_reply\}\}/g, state.lastReplyText || '(none)')
        .replace(/\{\{titans_top\}\}/g, state.lastTitansTop || '(none)');
      if (fn.mode && typeof window.setThinkMode === 'function') {
        window.setThinkMode(fn.mode);
      }
      if (typeof window.usePrompt === 'function') {
        window.usePrompt(prompt);
        setFnOutput(`Dispatched macro [${fn.title}] in ${fn.mode || 'auto'} mode.`);
      }
    }
  }

  async function saveNewCustomFunction() {
    const title = (document.getElementById('sciFnTitle')?.value || '').trim();
    const category = document.getElementById('sciFnCat')?.value || 'Custom';
    const kind = document.getElementById('sciFnKind')?.value || 'prompt_macro';
    const mode = document.getElementById('sciFnMode')?.value || 'auto';
    const desc = (document.getElementById('sciFnDesc')?.value || '').trim();
    if (!title) { setFnOutput('Please enter a function title.'); return; }

    const fn = {
      id: 'ufn_' + Date.now().toString(36),
      title,
      category,
      color: '#00f5c4',
      kind,
      mode,
      description: desc,
      builtin: false,
    };
    if (kind === 'prompt_macro') {
      const tpl = (document.getElementById('sciFnPrompt')?.value || '').trim();
      if (!tpl) { setFnOutput('Prompt template cannot be empty.'); return; }
      fn.prompt_template = tpl;
    } else {
      fn.api_endpoint = document.getElementById('sciFnEndpoint')?.value || '/api/organ102/prove';
      fn.api_method = document.getElementById('sciFnMethod')?.value || 'POST';
      try {
        const rawP = (document.getElementById('sciFnPayload')?.value || '{}').trim();
        fn.api_payload = rawP ? JSON.parse(rawP) : {};
      } catch (e) {
        setFnOutput('Invalid JSON payload: ' + e.message);
        return;
      }
    }

    const nextList = [...state.custom_functions, fn];
    try {
      const r = await fetch('/api/scidash/prefs', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ custom_functions: nextList }),
      });
      const d = await r.json();
      if (!r.ok || !d.ok) {
        setFnOutput('Validation rejected: ' + (d.error || r.status));
        return;
      }
      state.custom_functions = d.custom_functions || nextList;
      _saveLocalCache();
      document.getElementById('sciFnBuilder')?.classList.remove('open');
      if (document.getElementById('sciFnTitle')) document.getElementById('sciFnTitle').value = '';
      if (document.getElementById('sciFnPrompt')) document.getElementById('sciFnPrompt').value = '';
      if (document.getElementById('sciFnDesc')) document.getElementById('sciFnDesc').value = '';
      renderFunctionsRack();
      setFnOutput(`Saved custom function [${title}] cleanly.`);
    } catch (e) {
      setFnOutput('Save failed: ' + (e.message || e));
    }
  }

  /* ==================== DECK 4: ADAPTIVE SYSTEM CONTROL ==================== */
  function renderControlsDeck() {
    const wrap = document.getElementById('sciControlScroll');
    if (!wrap) return;
    const bVal = Number(state.controls.max_thought_budget_override || 0);
    const bLbl = bVal === 0 ? 'Auto (Law 27/34)' : `${bVal}t cap`;
    wrap.innerHTML = `
      <div class="sci-ctrl-card">
        <h5>Layout &amp; Routing Ergonomics</h5>
        <div class="sci-ctrl-row">
          <span>Split Ratio (Saved for 3D-Off)</span>
          <div style="display:flex;gap:4px">
            <button type="button" class="sci-mini-btn" data-setsplit="55">55/45</button>
            <button type="button" class="sci-mini-btn active" data-setsplit="65">65/35</button>
            <button type="button" class="sci-mini-btn" data-setsplit="75">75/25</button>
          </div>
        </div>
        <label class="sci-ctrl-row" style="cursor:pointer">
          <span>Dock Charts &amp; Photos Right (Clean Prose)</span>
          <input type="checkbox" id="sciChkMediaRight" ${state.dock_media_right ? 'checked' : ''} />
        </label>
        <label class="sci-ctrl-row" style="cursor:pointer">
          <span>Stream Raw Thinking Right</span>
          <input type="checkbox" id="sciChkThinkRight" ${state.dock_thinking_right ? 'checked' : ''} />
        </label>
        <label class="sci-ctrl-row" style="cursor:pointer">
          <span>Adaptive Phase Auto-Focus</span>
          <input type="checkbox" id="sciChkAutoFocus" ${state.adaptive_auto_focus ? 'checked' : ''} />
        </label>
      </div>

      <div class="sci-ctrl-card">
        <h5>Adaptive Cognitive Runtime (Live)</h5>
        <div class="sci-ctrl-row">
          <span>Thought Budget Override</span>
          <strong id="sciBudgetLbl" style="color:#7dd3fc">${bLbl}</strong>
        </div>
        <input type="range" id="sciBudgetSlider" min="0" max="2048" step="128" value="${bVal}" style="width:100%;accent-color:var(--bio-a,#00f5c4)" />
        <div class="sci-ctrl-row">
          <span>Law 35 MTI Sensitivity</span>
          <select class="sci-select" id="sciMtiSel" style="width:132px">
            <option value="conservative" ${state.controls.mti_sensitivity === 'conservative' ? 'selected' : ''}>Conservative</option>
            <option value="balanced" ${state.controls.mti_sensitivity === 'balanced' ? 'selected' : ''}>Balanced</option>
            <option value="aggressive" ${state.controls.mti_sensitivity === 'aggressive' ? 'selected' : ''}>Aggressive</option>
          </select>
        </div>
        <label class="sci-ctrl-row" style="cursor:pointer">
          <span>Law 38 Sheaf Temperature Actuation</span>
          <input type="checkbox" id="sciChkSheafAct" ${state.controls.sheaf_actuation !== false ? 'checked' : ''} />
        </label>
      </div>

      <div class="sci-ctrl-card">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap">
          <h5 style="margin:0">Organ 104/105 Metaplastic Control</h5>
          <div style="display:flex;gap:4px">
            <button type="button" class="sci-mini-btn" id="sciMineMotifsBtn">Mine Motifs</button>
            <button type="button" class="sci-mini-btn active" id="sciVerifyPidZ3">Verify Z3 (3)</button>
          </div>
        </div>
        <div id="sciCyberBox" style="margin-top:5px"></div>
      </div>

      <div class="sci-ctrl-card">
        <h5>Titans / MIRAS Fast-Memory Search (0 MB VRAM)</h5>
        <div style="display:flex;gap:5px">
          <input class="sci-input" id="sciTitansQ" placeholder="Recall verified session facts (Bloom + Slot-1)..." />
          <button type="button" class="sci-mini-btn active" id="sciTitansGo">Recall</button>
        </div>
        <div id="sciTitansResults" style="display:flex;flex-direction:column;gap:5px">
          <div style="font-family:var(--mono);font-size:10px;color:var(--muted)">Query live Titans SQLite WAL fast memory and click any hit to inject into composer.</div>
        </div>
      </div>
    `;

    wrap.querySelectorAll('[data-setsplit]').forEach((b) => {
      b.onclick = () => setSplitPct(Number(b.dataset.setsplit), true);
    });
    document.getElementById('sciChkMediaRight')?.addEventListener('change', (e) => {
      state.dock_media_right = Boolean(e.target.checked);
      applyLayoutClasses();
      persistPrefs(false);
    });
    document.getElementById('sciChkThinkRight')?.addEventListener('change', (e) => {
      state.dock_thinking_right = Boolean(e.target.checked);
      applyLayoutClasses();
      persistPrefs(false);
    });
    document.getElementById('sciChkAutoFocus')?.addEventListener('change', (e) => {
      state.adaptive_auto_focus = Boolean(e.target.checked);
      persistPrefs(false);
    });

    const pushControls = async () => {
      const tag = document.getElementById('sciCtrlSavedTag');
      if (tag) tag.textContent = 'Syncing...';
      _saveLocalCache();
      try {
        const r = await fetch('/api/scidash/control', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(state.controls),
        });
        if (r.ok && tag) tag.textContent = 'Synced · Live';
      } catch (_) {
        if (tag) tag.textContent = 'Local only';
      }
    };

    const sl = document.getElementById('sciBudgetSlider');
    const bl = document.getElementById('sciBudgetLbl');
    if (sl) {
      sl.addEventListener('input', () => {
        const v = Number(sl.value);
        state.controls.max_thought_budget_override = v;
        if (bl) bl.textContent = v === 0 ? 'Auto (Law 27/34)' : `${v}t cap`;
      });
      sl.addEventListener('change', pushControls);
    }
    document.getElementById('sciMtiSel')?.addEventListener('change', (e) => {
      state.controls.mti_sensitivity = e.target.value;
      pushControls();
    });
    document.getElementById('sciChkSheafAct')?.addEventListener('change', (e) => {
      state.controls.sheaf_actuation = Boolean(e.target.checked);
      pushControls();
    });

    const runTitans = async () => {
      const q = (document.getElementById('sciTitansQ')?.value || '').trim();
      const box = document.getElementById('sciTitansResults');
      if (!q || !box) return;
      box.innerHTML = `<div style="font-family:var(--mono);font-size:10px;color:#7dd3fc">Searching Titans WAL + Bloom pins...</div>`;
      try {
        const r = await fetch('/api/titans/recall', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ query: q, top_k: 4 }),
        });
        const d = await r.json();
        const hits = (d && d.hits) || [];
        if (!hits.length) {
          box.innerHTML = `<div style="font-family:var(--mono);font-size:10px;color:var(--muted)">No matching fast-memory entries yet (${d.snapshot ? d.snapshot.entries_total : 0} stored).</div>`;
          return;
        }
        state.lastTitansTop = String(hits[0].summary || hits[0].answer || '');
        box.innerHTML = '';
        hits.forEach((h) => {
          const el = document.createElement('div');
          el.className = 'sci-titans-hit';
          const sc = h.score != null ? Number(h.score).toFixed(3) : '--';
          const txt = String(h.summary || h.answer || h.prompt || '').slice(0, 160);
          el.innerHTML = `<div style="color:#7dd3fc;font-weight:700">Score ${sc} · ${_esc(h.domain || 'session')}</div><div>${_esc(txt)}</div>`;
          el.title = 'Click to inject recalled memory into composer';
          el.onclick = () => {
            const inp = document.getElementById('input');
            if (inp) {
              inp.value = (inp.value ? inp.value + '\n' : '') + `[Titans Recall]: ${txt}`;
              inp.dispatchEvent(new Event('input'));
              inp.focus();
            }
          };
          box.appendChild(el);
        });
      } catch (e) {
        box.innerHTML = `<div style="font-family:var(--mono);font-size:10px;color:#fb7185">${_esc(e.message || 'Recall error')}</div>`;
      }
    };
    document.getElementById('sciTitansGo')?.addEventListener('click', runTitans);
    document.getElementById('sciTitansQ')?.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') { e.preventDefault(); runTitans(); }
    });
    renderCyberneticCard();
    document.getElementById('sciMineMotifsBtn')?.addEventListener('click', async () => {
      const btn = document.getElementById('sciMineMotifsBtn');
      if (btn) btn.textContent = 'Mining...';
      try {
        const r = await fetch('/api/motifs/crystallize', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
        const d = await r.json();
        if (d.motifs) {
          state.motifsSnap = d.motifs;
          renderCyberneticCard();
        }
        if (btn) btn.textContent = d.ok ? `Sealed (${d.motifs ? d.motifs.circuits_total : 0})` : 'Mine Motifs';
      } catch (_) {
        if (btn) btn.textContent = 'Mine Motifs';
      }
    });
    document.getElementById('sciVerifyPidZ3')?.addEventListener('click', async () => {
      const btn = document.getElementById('sciVerifyPidZ3');
      if (btn) btn.textContent = 'Proving...';
      try {
        const r = await fetch('/api/cybernetic/verify_bounds', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
        const d = await r.json();
        if (d.cybernetic) {
          state.cyberneticSnap = d.cybernetic;
          renderCyberneticCard();
        }
        const allOk = d.z3_proof?.verdict === 'PROVEN_UNSAT' && d.z3_relapse_proof?.verdict === 'PROVEN_UNSAT' && d.z3_bcm_proof?.verdict === 'PROVEN_UNSAT';
        if (btn) btn.textContent = allOk ? 'Z3 3/3 PROVEN' : 'Verify Z3 (3)';
      } catch (_) {
        if (btn) btn.textContent = 'Verify Z3 (3)';
      }
    });
  }

  /* ==================== BOOT ==================== */
  _loadLocalCache();
  window.SymbioteSciDash = {
    state,
    isActive: isSciDashActive,
    shouldDockMediaRight,
    toggleStageMode,
    setSplitPct,
    resetSplitPct,
    setRightLayout,
    pushMediaItem,
    focusMediaByIndex,
    startNewTurn,
    onMetaTelemetry,
    onThoughtChunk,
    onTokenMri,
    onMtiInterrupt,
    onBioNetIgnition,
    onBioNetReflex,
    onCyberneticPulse,
    onCyberneticUpdate,
    pushHop,
    onTurnDone,
    syncFromServer,
  };

  const boot = () => {
    mountDashboard();
    syncFromServer();
  };
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
