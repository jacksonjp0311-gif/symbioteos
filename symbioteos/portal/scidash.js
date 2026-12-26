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

    // Listen to Alienware phase transitions
    if (window.OrganismEventBus && typeof window.OrganismEventBus.on === 'function') {
      window.OrganismEventBus.on('bio:phase_transition', (info) => {
        const ph = String((info && info.phase) || 'idle').toUpperCase();
        const el = document.getElementById('sciFootPhase');
        if (el) el.textContent = `Phase: ${ph}`;
      });
    }

    _mounted = true;
    applyLayoutClasses();
    renderFunctionsRack();
    renderControlsDeck();
    drawMambaScope();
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

  function onThoughtChunk(text) {
    if (!text) return;
    state.thinkText += String(text);
    state.thinkTokens += 1;
    const box = document.getElementById('sciThinkBox');
    if (box) {
      box.textContent = state.thinkText;
      if (!_thinkUserScrolled) box.scrollTop = box.scrollHeight;
    }
    const cb = document.getElementById('sciThinkCountBadge');
    if (cb) cb.textContent = `${state.thinkTokens}t · Thinking`;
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
    const ro = document.getElementById('sciScopeReadout');
    if (ro && typeof payload.h_bits === 'number') {
      const l33 = payload.law33_e != null ? Number(payload.law33_e).toFixed(2) : '1.00';
      ro.textContent = `H_t ${payload.h_bits.toFixed(2)}b · L33 ${l33}/25`;
    }
    drawMambaScope();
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
    const cv = document.getElementById('sciMambaScope');
    if (!cv || cv.offsetParent === null) return;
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
