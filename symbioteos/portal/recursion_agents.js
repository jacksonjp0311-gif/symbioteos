/* SymbioteOS v98.0 In-Chat Deep Recursive Multi-Agent Console (Google ADK/A2A + Artifacts + Public Traces) */
(function initSymbioteRecursiveAgents() {
  const state = {
    planFirst: false,
    pendingApprovedRunId: '',
    drawerOpen: false,
    drawerTab: 'traces',
    lastState: null,
    activeCardBySlot: new WeakMap(),
  };

  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  let _lastBioEmitMs = 0;
  function emitBio(ev, payload, { force = false } = {}) {
    const now = performance.now();
    if (!force && (now - _lastBioEmitMs) < 220) return;
    _lastBioEmitMs = now;
    if (window.OrganismEventBus && typeof window.OrganismEventBus.emit === 'function') {
      try { window.OrganismEventBus.emit(ev, payload); } catch (_) {}
    }
  }

  function ensureCard(slotEl) {
    if (!slotEl) return null;
    let rec = state.activeCardBySlot.get(slotEl);
    if (rec && rec.root && rec.root.isConnected) return rec;
    const root = document.createElement('div');
    root.className = 'rec-plan-card rec-traj-shell collapsed';
    root.innerHTML =
      '<div class="rec-plan-head" data-r="head" title="Click to toggle Alienware Neural Telemetry Deck">' +
        '<div class="rec-plan-title-wrap">' +
          '<span class="rec-plan-orb" data-r="orb"></span>' +
          '<span class="rec-aw-kicker" data-r="kicker">AGENT</span>' +
          '<span class="rec-plan-title" data-r="title">Neural Trajectory · Initializing...</span>' +
        '</div>' +
        '<div class="rec-head-right">' +
          '<div class="rec-aw-gauge" data-r="gauge" title="PLN · VRF · SLV · CRT · SEL">' +
            '<span class="rec-aw-seg in_progress"></span><span class="rec-aw-seg"></span><span class="rec-aw-seg"></span><span class="rec-aw-seg"></span><span class="rec-aw-seg"></span>' +
          '</div>' +
          '<span class="rec-depth-pill" data-r="meta">D0</span>' +
          '<span class="rec-traj-chev" data-r="chev">&#9662;</span>' +
        '</div>' +
      '</div>' +
      '<div class="rec-aw-plasma-track active" data-r="plasma"><div class="rec-aw-plasma-beam"></div></div>' +
      '<div class="rec-traj-body" data-r="body">' +
        '<div class="rec-focus-line" data-r="focus">Decomposing task constraints...</div>' +
        '<div class="rec-evidence-strip" data-r="evidence" style="display:none"></div>' +
        '<div class="rec-steps-list" data-r="steps"></div>' +
        '<div data-r="backtracks"></div>' +
        '<div data-r="approval"></div>' +
        '<div class="rec-artifacts-row" data-r="artifacts" style="display:none"></div>' +
      '</div>';
    slotEl.innerHTML = '';
    slotEl.appendChild(root);
    rec = {
      root,
      head: root.querySelector('[data-r="head"]'),
      chev: root.querySelector('[data-r="chev"]'),
      orb: root.querySelector('[data-r="orb"]'),
      kicker: root.querySelector('[data-r="kicker"]'),
      title: root.querySelector('[data-r="title"]'),
      gaugeEl: root.querySelector('[data-r="gauge"]'),
      plasmaEl: root.querySelector('[data-r="plasma"]'),
      meta: root.querySelector('[data-r="meta"]'),
      focus: root.querySelector('[data-r="focus"]'),
      evidenceEl: root.querySelector('[data-r="evidence"]'),
      stepsEl: root.querySelector('[data-r="steps"]'),
      btEl: root.querySelector('[data-r="backtracks"]'),
      apprEl: root.querySelector('[data-r="approval"]'),
      artEl: root.querySelector('[data-r="artifacts"]'),
      traceId: '',
      artifacts: [],
      seenArtIds: new Set(),
      organs: [],
      seenOrgans: new Set(),
      z3Proofs: [],
      seenZ3: new Set(),
      dbChips: [],
      xChips: [],
      latestSteps: [],
      maxDepth: 0,
      backtracks: 0,
      shaHeals: 0,
      userToggled: false,
      startedMs: performance.now(),
      walkthroughId: '',
      completed: false,
      rafId: 0,
      dirtySteps: false,
      dirtyEvidence: false,
      dirtyArtifacts: false,
    };
    if (rec.head) {
      rec.head.onclick = () => {
        rec.userToggled = true;
        const isCol = rec.root.classList.toggle('collapsed');
        if (rec.chev) rec.chev.innerHTML = isCol ? '&#9662;' : '&#9652;';
        if (!isCol) flushCardNow(rec);
      };
    }
    state.activeCardBySlot.set(slotEl, rec);
    return rec;
  }

  function setAlienState(rec, cls) {
    if (!rec || !rec.root) return;
    rec.root.classList.remove('state-proving', 'state-repair', 'state-approval', 'state-sealed');
    if (cls) rec.root.classList.add(cls);
  }

  function updateRailSummary(rec, liveLabel) {
    if (!rec || rec.completed) return;
    const parts = [];
    if (liveLabel) parts.push(liveLabel);
    if (rec.organs.length) parts.push(`${rec.organs.length} organ${rec.organs.length > 1 ? 's' : ''}`);
    if (rec.z3Proofs.length) parts.push(`${rec.z3Proofs.length} Z3 PROVEN`);
    if (rec.dbChips.length) parts.push('DB Hub');
    if (rec.xChips.length) parts.push('X-Pruned');
    if (parts.length) rec.title.textContent = parts.join(' · ');
  }

  function flushCardNow(rec) {
    if (!rec) return;
    rec.rafId = 0;
    if (rec.dirtySteps) {
      rec.dirtySteps = false;
      renderSteps(rec, rec.latestSteps);
    }
    if (rec.dirtyEvidence) {
      rec.dirtyEvidence = false;
      renderEvidenceStrip(rec);
    }
    if (rec.dirtyArtifacts) {
      rec.dirtyArtifacts = false;
      renderArtifactsBar(rec);
    }
  }

  function schedulePaint(rec) {
    if (!rec || rec.rafId) return;
    rec.rafId = requestAnimationFrame(() => flushCardNow(rec));
  }

  function setCollapsed(rec, collapsed, { force = false } = {}) {
    if (!rec || (!force && rec.userToggled)) return;
    rec.root.classList.toggle('collapsed', Boolean(collapsed));
    if (rec.chev) rec.chev.innerHTML = collapsed ? '&#9662;' : '&#9652;';
    if (!collapsed) schedulePaint(rec);
  }

  function renderEvidenceStrip(rec) {
    if (!rec || !rec.evidenceEl) return;
    const pills = [];
    for (const d of rec.dbChips) {
      pills.push(`<span class="rec-ev-pill db">${esc(d)}</span>`);
    }
    for (const x of rec.xChips) {
      pills.push(`<span class="rec-ev-pill xprune">${esc(x)}</span>`);
    }
    for (const o of rec.organs) {
      pills.push(`<span class="rec-ev-pill" title="${esc(o.preview || '')}">${esc(o.short)}</span>`);
    }
    for (const z of rec.z3Proofs) {
      pills.push(`<span class="rec-ev-pill z3" title="${esc(z.detail || '')}">Z3 ${esc(z.cytokine)}${z.sha ? ' · ' + esc(z.sha.slice(0, 8)) : ''}</span>`);
    }
    if (!pills.length) {
      rec.evidenceEl.style.display = 'none';
      return;
    }
    rec.evidenceEl.style.display = 'flex';
    rec.evidenceEl.innerHTML = pills.join('');
  }

  function renderSteps(rec, steps) {
    if (!rec || !Array.isArray(steps)) return;
    if (rec.gaugeEl && steps.length) {
      rec.gaugeEl.innerHTML = steps.slice(0, 5).map((st) => {
        const sCls = esc(st.status || 'pending');
        return `<span class="rec-aw-seg ${sCls}" title="${esc(st.agent || '')}: ${esc(st.title || '')}"></span>`;
      }).join('');
    }
    if (rec.root.classList.contains('collapsed')) return;
    rec.stepsEl.innerHTML = steps.map((st) => {
      const sCls = esc(st.status || 'pending');
      const dNum = Number(st.depth || 0);
      return (
        `<div class="rec-step-row ${sCls}">` +
          `<div class="rec-step-left">` +
            `<span class="rec-step-dot"></span>` +
            `<span class="rec-step-txt">${esc(st.title || st.id)}</span>` +
          `</div>` +
          `<div class="rec-step-badges">` +
            `<span class="rec-depth-pill">D${dNum}</span>` +
            `<span class="rec-agent-pill">${esc(st.agent || 'Agent')}</span>` +
          `</div>` +
        `</div>`
      );
    }).join('');
  }

  function renderArtifactsBar(rec) {
    if (!rec) return;
    const chips = rec.artifacts.map((a) =>
      `<button type="button" class="rec-art-chip" data-art-id="${esc(a.artifact_id)}">${esc(String(a.kind || 'art').toUpperCase())} v${Number(a.version || 1)} · ${esc(String(a.sha16 || '').slice(0, 8))}</button>`
    );
    if (rec.traceId) {
      chips.push(`<button type="button" class="rec-art-chip trace" data-trace-id="${esc(rec.traceId)}">Public Trace · ${esc(rec.traceId.slice(-8))}</button>`);
    }
    if (rec.walkthroughId) {
      chips.push(`<button type="button" class="rec-art-chip compile" data-compile-walk="${esc(rec.walkthroughId)}">Compile Knowledge</button>`);
    }
    if (!chips.length) {
      rec.artEl.style.display = 'none';
      return;
    }
    rec.artEl.style.display = 'flex';
    rec.artEl.innerHTML = chips.join('');
    rec.artEl.querySelectorAll('[data-art-id]').forEach((btn) => {
      btn.onclick = () => openArtifactInspector(btn.getAttribute('data-art-id'));
    });
    rec.artEl.querySelectorAll('[data-trace-id]').forEach((btn) => {
      btn.onclick = () => openPublicTraceInspector(btn.getAttribute('data-trace-id'));
    });
    rec.artEl.querySelectorAll('[data-compile-walk]').forEach((btn) => {
      btn.onclick = async () => {
        const aid = btn.getAttribute('data-compile-walk');
        btn.disabled = true;
        btn.textContent = 'Compiling...';
        try {
          const r = await fetch('/api/agents/knowledge/compile', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ artifact_id: aid }),
          });
          const j = await r.json();
          if (j && j.ok) {
            btn.textContent = j.deduplicated ? `Compiled (${String(j.card?.card_sha16 || '').slice(0, 6)})` : `Sealed to Vault · ${String(j.card?.card_sha16 || '').slice(0, 6)}`;
          } else {
            btn.textContent = j?.verdict === 'REJECTED_UNVERIFIED' ? 'Unverified (Blocked)' : 'Compile Err';
            setTimeout(() => { btn.disabled = false; btn.textContent = 'Compile Knowledge'; }, 2000);
          }
        } catch (_) {
          btn.disabled = false;
          btn.textContent = 'Compile Knowledge';
        }
      };
    });
  }

  function handleChatStreamEvent(ev, payload, slotEl) {
    if (!slotEl || !payload) return;
    const rec = ensureCard(slotEl);
    if (!rec) return;
    if (payload.trace_id) rec.traceId = String(payload.trace_id);

    if (ev === 'agent_focus') {
      const d = Number(payload.depth || 0);
      rec.maxDepth = Math.max(rec.maxDepth, d);
      const focTxt = String(payload.focus || '');
      rec.focus.textContent = `[D${d} · ${payload.agent || 'Agent'}] ${focTxt}`;
      rec.meta.textContent = `D0..D${rec.maxDepth}${rec.backtracks ? ` · ${rec.backtracks} BT` : ''}`;
      if (payload.buffering) {
        setAlienState(rec, 'state-repair');
        if (rec.kicker) rec.kicker.textContent = 'D2 REPAIR';
        if (rec.plasmaEl) rec.plasmaEl.classList.add('active');
        rec.title.textContent = focTxt;
      } else {
        updateRailSummary(rec, focTxt.slice(0, 42));
      }
      emitBio('bio:agent_span', { depth: d, agent: payload.agent || 'Agent', status: 'in_progress' });
    } else if (ev === 'agent_plan') {
      const plan = payload.plan || {};
      rec.latestSteps = Array.isArray(plan.steps) ? plan.steps : [];
      if (rec.kicker) rec.kicker.textContent = 'NEURAL';
      updateRailSummary(rec, `Plan (${rec.latestSteps.length} stages)`);
      rec.dirtySteps = true;
      rec.dirtyArtifacts = true;
      schedulePaint(rec);
      emitBio('bio:agent_plan', { steps: rec.latestSteps.length, maxDepth: Number(plan.max_depth || 3) }, { force: true });
    } else if (ev === 'agent_step') {
      if (Array.isArray(payload.steps)) {
        rec.latestSteps = payload.steps;
        rec.dirtySteps = true;
        schedulePaint(rec);
      }
      const d = Number(payload.depth || 0);
      rec.maxDepth = Math.max(rec.maxDepth, d);
      rec.meta.textContent = `D0..D${rec.maxDepth}${rec.backtracks ? ` · ${rec.backtracks} BT` : ''}`;
      emitBio('bio:agent_span', { depth: d, agent: payload.agent || 'Agent', status: payload.status || 'done' });
    } else if (ev === 'agent_span') {
      const d = Number(payload.depth || 0);
      rec.maxDepth = Math.max(rec.maxDepth, d);
      rec.meta.textContent = `D0..D${rec.maxDepth}${rec.backtracks ? ` · ${rec.backtracks} BT` : ''}`;
      rec.dirtyArtifacts = true;
      schedulePaint(rec);
    } else if (ev === 'agent_artifact') {
      const aid = String(payload.artifact_id || '');
      if (aid && !rec.seenArtIds.has(aid)) {
        rec.seenArtIds.add(aid);
        rec.artifacts.push(payload);
        if (String(payload.kind || '').toLowerCase() === 'walkthrough') {
          rec.walkthroughId = aid;
        }
        rec.dirtyArtifacts = true;
        schedulePaint(rec);
        emitBio('bio:artifact_seal', { kind: payload.kind || 'artifact', sha16: payload.sha16 || '' });
      }
    } else if (ev === 'organ_result') {
      const org = String(payload.organ || (payload.result && payload.result.organ) || 'Organ');
      const short = org.replace(/^Organ(\d+)_/, 'O$1 ');
      const ex = String(payload.exact_value || (payload.result && payload.result.exact_value) || '');
      const key = `${org}:${ex.slice(0, 32)}`;
      if (!rec.seenOrgans.has(key)) {
        rec.seenOrgans.add(key);
        rec.organs.push({ organ: org, short: short.slice(0, 24), preview: ex.slice(0, 240) });
        rec.dirtyEvidence = true;
        updateRailSummary(rec, 'Verifying');
        rec.meta.textContent = `${rec.organs.length}O${rec.z3Proofs.length ? `·${rec.z3Proofs.length}Z3` : ''} · D${rec.maxDepth}`;
        schedulePaint(rec);
      }
    } else if (ev === 'bionet_reflex') {
      const cy = String(payload.cytokine || 'Z3_PROOF');
      const sha = String(payload.proof_sha16 || (payload.receipt && (payload.receipt.formal_proof_sha256 || payload.receipt.proof_sha16)) || '');
      const key = `${cy}:${sha.slice(0, 12)}`;
      if (!rec.seenZ3.has(key)) {
        rec.seenZ3.add(key);
        rec.z3Proofs.push({ cytokine: cy, sha, detail: String(payload.exact_value || payload.rationale || '') });
        setAlienState(rec, 'state-proving');
        if (rec.kicker) rec.kicker.textContent = 'Z3 PROVEN';
        rec.dirtyEvidence = true;
        updateRailSummary(rec, 'Formal Proofs');
        rec.meta.textContent = `${rec.organs.length}O·${rec.z3Proofs.length}Z3 · D${rec.maxDepth}`;
        schedulePaint(rec);
      }
    } else if (ev === 'draft_replace') {
      const isSha = String(payload.reason || '') === 'deterministic_sha_self_heal';
      if (isSha) rec.shaHeals += 1;
      const note = document.createElement('div');
      note.className = 'rec-heal-note';
      note.textContent = isSha
        ? `SHA Auto-Healed cleanly in-place (${String(payload.summary || '0 extra GPU tokens')})`
        : `Atomic D2 Swap: ${String(payload.summary || 'Verified repair swapped in-place')}`;
      rec.btEl.appendChild(note);
    } else if (ev === 'agent_trajectory_state') {
      rec.completed = true;
      setAlienState(rec, 'state-sealed');
      if (rec.kicker) rec.kicker.textContent = 'SEALED';
      if (rec.plasmaEl) rec.plasmaEl.classList.remove('active');
      const sec = payload.elapsed_ms ? (Number(payload.elapsed_ms) / 1000).toFixed(1) : Math.max(0.1, (performance.now() - rec.startedMs) / 1000).toFixed(1);
      const oCnt = Math.max(rec.organs.length, Number(payload.organs_count || 0));
      const zCnt = Math.max(rec.z3Proofs.length, Number(payload.z3_count || 0));
      const btCnt = Math.max(rec.backtracks, Number(payload.backtracks || 0));
      const shCnt = Math.max(rec.shaHeals, Number(payload.sha_heals || 0));
      if (payload.walkthrough_id) {
        rec.walkthroughId = String(payload.walkthrough_id);
        rec.dirtyArtifacts = true;
      }
      const bits = [`${sec}s`];
      if (oCnt) bits.push(`${oCnt} organ${oCnt > 1 ? 's' : ''}`);
      if (zCnt) bits.push(`${zCnt} Z3 PROVEN`);
      if (rec.dbChips.length) bits.push('DB Hub');
      if (shCnt) bits.push(`${shCnt} SHA heal`);
      if (btCnt) bits.push(`${btCnt} D2 repair`);
      rec.title.textContent = bits.join(' · ');
      rec.meta.textContent = `D0..D${rec.maxDepth}`;
      if (payload.auto_collapse) {
        setCollapsed(rec, true);
      }
      schedulePaint(rec);
    } else if (ev === 'agent_backtrack') {
      rec.backtracks += 1;
      rec.maxDepth = Math.max(rec.maxDepth, Number(payload.depth || 2));
      setAlienState(rec, 'state-repair');
      if (rec.kicker) rec.kicker.textContent = 'BACKTRACK';
      rec.meta.textContent = `D0..D${rec.maxDepth} · ${rec.backtracks} BT`;
      const note = document.createElement('div');
      note.className = 'rec-bt-note';
      note.textContent = `LATS Backtrack (D${payload.depth || 2} · ${payload.organ || 'Critic'}): ${String(payload.reason || '').slice(0, 180)}`;
      rec.btEl.appendChild(note);
      emitBio('bio:agent_backtrack', { depth: Number(payload.depth || 2), organ: payload.organ || 'Critic' });
    } else if (ev === 'agent_db_enrichment') {
      const joins = Array.isArray(payload.joins) ? payload.joins.join(', ') : 'local_db';
      const label = `DB Hub (${joins})`;
      if (!rec.dbChips.includes(label)) {
        rec.dbChips.push(label);
        rec.dirtyEvidence = true;
        updateRailSummary(rec, 'DB Cross-Join');
        schedulePaint(rec);
      }
    } else if (ev === 'agent_x_ledger_prune') {
      const label = `${String(payload.x_id || 'X')} dead-end recalled`;
      if (!rec.xChips.includes(label)) {
        rec.xChips.push(label);
        rec.dirtyEvidence = true;
        schedulePaint(rec);
      }
    } else if (ev === 'agent_approval_required') {
      const runId = String(payload.run_id || '');
      const mut = Boolean(payload.mutating_detected);
      setAlienState(rec, 'state-approval');
      if (rec.kicker) rec.kicker.textContent = 'APPROVAL';
      setCollapsed(rec, false, { force: true });
      rec.orb.classList.add('paused');
      rec.focus.textContent = mut
        ? 'A2A INPUT_REQUIRED · Human Sovereignty Gate armed (mutating plan detected)'
        : 'A2A INPUT_REQUIRED · Plan First mode awaiting your approval';
      rec.apprEl.innerHTML =
        `<div class="rec-approval-bar">` +
          `<span class="rec-approval-msg">Approve Plan Artifact before executing (${esc(runId)})?</span>` +
          `<div class="rec-approval-btns">` +
            `<button type="button" class="rec-btn-approve" data-approve-run="${esc(runId)}">Approve &amp; Run</button>` +
            `<button type="button" class="rec-btn-cancel" data-cancel-run="${esc(runId)}">Cancel</button>` +
          `</div>` +
        `</div>`;
      const btnOk = rec.apprEl.querySelector('[data-approve-run]');
      const btnNo = rec.apprEl.querySelector('[data-cancel-run]');
      if (btnOk) {
        btnOk.onclick = async () => {
          btnOk.disabled = true;
          btnOk.textContent = 'Approving...';
          try {
            const r = await fetch(`/api/agents/runs/${encodeURIComponent(runId)}/approve`, {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ approved: true }),
            });
            const j = await r.json();
            if (j && j.ok) {
              rec.orb.classList.remove('paused');
              rec.apprEl.innerHTML = `<div class="rec-focus-line" style="color:#6ee7b7">Approved (${esc(runId)}) · Launching recursive execution...</div>`;
              if (typeof window.sendMessage === 'function') {
                const inp = document.getElementById('input');
                const goalTxt = String((j.run && j.run.goal) || (payload.plan && payload.plan.goal) || 'Execute approved plan');
                state.pendingApprovedRunId = runId;
                if (typeof window.setThinkMode === 'function') window.setThinkMode('recursive');
                if (inp) inp.value = goalTxt;
                window.sendMessage();
              }
            } else {
              btnOk.disabled = false;
              btnOk.textContent = 'Approve & Run';
            }
          } catch (_) {
            btnOk.disabled = false;
            btnOk.textContent = 'Approve & Run';
          }
        };
      }
      if (btnNo) {
        btnNo.onclick = async () => {
          btnNo.disabled = true;
          try {
            await fetch(`/api/agents/runs/${encodeURIComponent(runId)}/cancel`, {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ canceled: true }),
            });
          } catch (_) {}
          rec.apprEl.innerHTML = `<div class="rec-bt-note">Run ${esc(runId)} canceled at Human Approval Gate.</div>`;
        };
      }
    }
  }

  /* ---------- Glass-Box Artifacts, Public Traces & A2A AgentCard Inspector Modal ---------- */
  function ensureDrawer() {
    let el = document.getElementById('recAgentDrawer');
    if (el) return el;
    el = document.createElement('div');
    el.id = 'recAgentDrawer';
    el.className = 'rec-drawer-backdrop';
    el.innerHTML =
      `<div class="rec-drawer-box">` +
        `<div class="rec-drawer-head">` +
          `<h3 id="recDrawerTitle">SymbioteOS Recursive Agents · ADK Artifacts &amp; Public Traces</h3>` +
          `<div style="display:flex;gap:6px">` +
            `<button type="button" class="ghost-btn" id="recDrawerRefresh">Refresh</button>` +
            `<button type="button" class="ghost-btn" id="recDrawerClose">Close</button>` +
          `</div>` +
        `</div>` +
        `<div class="rec-drawer-tabs">` +
          `<button type="button" class="rec-drawer-tab active" data-rtab="traces">Public Traces</button>` +
          `<button type="button" class="rec-drawer-tab" data-rtab="artifacts">Artifacts</button>` +
          `<button type="button" class="rec-drawer-tab" data-rtab="knowledge">Verified Knowledge</button>` +
          `<button type="button" class="rec-drawer-tab" data-rtab="dbhub">Local DB Hub</button>` +
          `<button type="button" class="rec-drawer-tab" data-rtab="abduction">Abduction &amp; X-Ledger</button>` +
          `<button type="button" class="rec-drawer-tab" data-rtab="immune">Immune &amp; v10 Physics</button>` +
          `<button type="button" class="rec-drawer-tab" data-rtab="hippocampus">Hippocampus (.phasepkt)</button>` +
          `<button type="button" class="rec-drawer-tab" data-rtab="roster">A2A AgentCard (5 Agents)</button>` +
        `</div>` +
        `<div class="rec-drawer-body" id="recDrawerBody">Loading...</div>` +
      `</div>`;
    el.addEventListener('click', (ev) => { if (ev.target === el) closeDrawer(); });
    document.body.appendChild(el);
    el.querySelector('#recDrawerClose').onclick = closeDrawer;
    el.querySelector('#recDrawerRefresh').onclick = () => loadDrawerData(state.drawerTab);
    el.querySelectorAll('.rec-drawer-tab').forEach((btn) => {
      btn.onclick = () => {
        state.drawerTab = btn.getAttribute('data-rtab') || 'traces';
        el.querySelectorAll('.rec-drawer-tab').forEach((b) => b.classList.toggle('active', b === btn));
        renderDrawerTab();
      };
    });
    return el;
  }

  function closeDrawer() {
    const el = document.getElementById('recAgentDrawer');
    if (el) el.classList.remove('open');
    state.drawerOpen = false;
  }

  async function loadDrawerData(tab) {
    const el = ensureDrawer();
    el.classList.add('open');
    state.drawerOpen = true;
    if (tab) {
      state.drawerTab = tab;
      el.querySelectorAll('.rec-drawer-tab').forEach((b) => b.classList.toggle('active', b.getAttribute('data-rtab') === tab));
    }
    const body = document.getElementById('recDrawerBody');
    if (body) body.innerHTML = '<div class="empty-note">Loading live Organ 118 A2A AgentCard, artifacts, and traces...</div>';
    try {
      const r = await fetch('/api/agents/state');
      state.lastState = await r.json();
      renderDrawerTab();
    } catch (e) {
      if (body) body.innerHTML = `<div class="rec-bt-note">Failed to load /api/agents/state: ${esc(e)}</div>`;
    }
  }

  function renderDrawerTab() {
    const body = document.getElementById('recDrawerBody');
    const st = state.lastState;
    if (!body || !st) return;
    if (state.drawerTab === 'immune') {
      const im = st.immune || {};
      const wg = im.wireguard_canary || {};
      const hl = im.unified_heals || {};
      const lc = im.light_cone || {};
      const lcAx = lc.axes || {};
      const psd = im.pre_speech_diag || {};
      const hom = im.last_homeostasis || {};
      const curr = (im.blind_spot_curriculum || {}).challenges || [];
      const r13 = im.receipt13_reference || {};
      const lcPct = (v) => `${Math.round(Math.max(0, Math.min(1, Number(v || 0))) * 100)}%`;
      body.innerHTML =
        `<div style="margin-bottom:10px;font-family:var(--mono);font-size:11px;color:#94a3b8;line-height:1.55">` +
          `Cognitive Immune Process Monitor &amp; v107.0 Morphogenetic Homeostasis (R13 <code>${esc(r13.receipt_sha16 || '942be23667dd00d9')}</code> · 0.0 MB VRAM)<br>` +
          `WireGuard Canary: <strong style="color:${wg.ok ? '#00ffa3' : '#fb7185'}">${esc(wg.status || 'CHECK')}</strong> (${Number(wg.canaries_caught || 0)}/${Number(wg.canaries_total || 4)} caught, ${Number(wg.benign_false_positives || 0)} FP) · ` +
          `Unified Heals: <strong style="color:#7dd3fc">${Number(hl.heals_total || 0)}</strong> · ` +
          `Motifs: <strong style="color:#c084fc">${Number(im.crystallized_motifs_count || 0)}</strong> · ` +
          `Law VIII Wire: <strong style="color:${psd.telemetry_mode === 'NATIVE_ENGINE_V10_SILICON' ? '#00ffa3' : '#fbbf24'}">${esc(psd.telemetry_mode || 'PROXY_LOGPROBS_AND_MAMBA')}</strong>` +
        `</div>` +
        `<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:8px;margin-bottom:10px">` +
          `<div class="rec-agent-card">` +
            `<h4>Operational Cognitive Light Cone (Non-Sentient)</h4>` +
            `<div class="meta">Area: <strong style="color:#00ffa3">${lcPct(lc.light_cone_area)}</strong> · Turns: ${Number(lc.turns_observed || 0)} · Detours Rescued: ${Number(lc.frozen_detours_rescued || 0)}</div>` +
            `<p>Temporal: ${lcPct(lcAx.temporal_horizon_score)} · Substrates: ${lcPct(lcAx.cross_substrate_span)} · Defense: ${lcPct(lcAx.counterfactual_defense_radius)} · Homeostasis: ${lcPct(lcAx.homeostatic_convergence_rate)}</p>` +
          `</div>` +
          `<div class="rec-agent-card">` +
            `<h4>Last Turn Homeostasis (E_morph Target Attractor)</h4>` +
            `<div class="meta">Verdict: <strong style="color:#7dd3fc">${esc(hom.verdict || 'ATTRACTOR_LOCKED')}</strong> · E_morph: ${Number(hom.e_morph_before || 0)} -&gt; ${Number(hom.e_morph_after || 0)}</div>` +
            `<p>Healed: ${hom.healed ? 'YES (1-Shot Grounded Repair)' : 'No Drift'} · X-Ledger: ${Number(im.x_ledger_count || 0)} · Vault Packs: ${Number(im.science_vault_packs || 26)}</p>` +
          `</div>` +
        `</div>` +
        `<div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:8px">` +
          `<button type="button" class="rec-btn-approve" id="btnImHomeo">Test Homeostasis (Turn #4 Trap)</button>` +
          `<button type="button" class="ghost-btn" id="btnImFrozen">Frozen-Organ Resilience Assay</button>` +
          `<button type="button" class="ghost-btn" id="btnImEval12">Run 12-Prompt Behavioral CPU-Sim</button>` +
          `<button type="button" class="ghost-btn" id="btnImPreSpeech">Law VIII Pre-Speech</button>` +
          `<button type="button" class="ghost-btn" id="btnImMultiMount">Law IX (q2 vs X7-SSM)</button>` +
          `<button type="button" class="ghost-btn" id="btnImL4Sleep">Law X L4 Sleep</button>` +
          `<button type="button" class="ghost-btn" id="btnImCanary">WireGuard Canary</button>` +
        `</div>` +
        `<pre class="rec-pre" id="immuneOutput" style="max-height:175px;margin-bottom:10px">Click a test above to verify v107.0 Homeostasis E_morph, Frozen-Organ Peer Bypass, 12-Prompt Behavioral CPU-Sim, or Laws VIII-X.</pre>` +
        `<div style="font-family:var(--mono);font-size:10px;color:#7dd3fc;margin-bottom:4px">BLIND-SPOT SELF-CURRICULUM CHALLENGES (${curr.length})</div>` +
        `<div class="rec-steps-list">` +
          curr.map((c) =>
            `<div class="rec-step-row done"><div class="rec-step-left"><span class="rec-agent-pill">${esc(c.domain)}</span><span class="rec-step-txt"><strong>${esc(c.target_boundary)}</strong><br><span style="color:#94a3b8;font-size:10px">${esc(c.challenge_prompt)}</span></span></div></div>`
          ).join('') +
        `</div>`;
      const outEl = document.getElementById('immuneOutput');
      const bHom = document.getElementById('btnImHomeo');
      const bFrz = document.getElementById('btnImFrozen');
      const bEv12 = document.getElementById('btnImEval12');
      const bPre = document.getElementById('btnImPreSpeech');
      const bMnt = document.getElementById('btnImMultiMount');
      const bSlp = document.getElementById('btnImL4Sleep');
      const bCan = document.getElementById('btnImCanary');
      if (bHom) {
        bHom.onclick = async () => {
          const r = await fetch('/api/agents/homeostasis/audit', {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              prompt: 'splitting 256K KV memory into L1 full precision, L2 2-bit ring, and L3 1.125-bit is slick. does L3 recall degrade on code?',
              draft: 'Yes, L3 degrades noticeably on code because 1.125-bit storage loses variable names.',
              receipts: [{ organ: 'Organ117_PhaseGaugeLatticeLab', verifier_status: 'EXACT_VERIFIED', exact_value: 'CODE_RECALL_VERDICT=NO_DEGRADATION_IN_3TIER_FRACTAL (CODE-EXEC-24=22/24 exact FP16 pass/fail parity at +20.0% faster decode)' }],
            }),
          });
          if (outEl) outEl.textContent = JSON.stringify(await r.json(), null, 2);
        };
      }
      if (bFrz) {
        bFrz.onclick = async () => {
          const r = await fetch('/api/agents/router/frozen_test', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
          if (outEl) outEl.textContent = JSON.stringify(await r.json(), null, 2);
        };
      }
      if (bEv12) {
        bEv12.onclick = async () => {
          const r = await fetch('/api/agents/eval/last');
          if (outEl) outEl.textContent = JSON.stringify(await r.json(), null, 2);
        };
      }
      if (bPre) {
        bPre.onclick = async () => {
          const r = await fetch('/api/agents/immune/audit', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ mode: 'pre_speech', df_m: 0.398, router_entropy: 4.211, context_tokens: 39258 }) });
          if (outEl) outEl.textContent = JSON.stringify(await r.json(), null, 2);
        };
      }
      if (bMnt) {
        bMnt.onclick = async () => {
          const rOk = await fetch('/api/agents/mmu/multi_mount', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ kv_scheme: 'phase_q2', cartridges: [{ name: 'MindA_Arch', model_family: 'gemma4', tokens: 17477 }, { name: 'MindB_SecLog', model_family: 'gemma4', tokens: 14946 }] }) });
          const rBlk = await fetch('/api/agents/mmu/multi_mount', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ kv_scheme: 'phase_q2', cartridges: [{ name: 'Q4_A', model_family: 'qwen4_deltanet', tokens: 10000 }, { name: 'Q4_B', model_family: 'qwen4_deltanet', tokens: 10000 }] }) });
          if (outEl) outEl.textContent = JSON.stringify({ gemma4_q2_mount: await rOk.json(), qwen4_deltanet_x7_lock: await rBlk.json() }, null, 2);
        };
      }
      if (bSlp) {
        bSlp.onclick = async () => {
          const rLog = await fetch('/api/agents/sleep/l4_plan', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ total_tokens: 20121, redundancy_score: 0.78, requested_reduction_x: 8.0, base_kv_scheme: 'phase_e8' }) });
          const rWiki = await fetch('/api/agents/sleep/l4_plan', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ total_tokens: 14522, redundancy_score: 0.22, requested_reduction_x: 4.0, base_kv_scheme: 'phase_e8' }) });
          if (outEl) outEl.textContent = JSON.stringify({ structured_8x_l4_sleep: await rLog.json(), dense_wikipedia_shannon_clamped: await rWiki.json() }, null, 2);
        };
      }
      if (bCan) {
        bCan.onclick = async () => {
          const r = await fetch('/api/agents/immune/audit', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ mode: 'canary' }) });
          if (outEl) outEl.textContent = JSON.stringify(await r.json(), null, 2);
        };
      }
      return;
    }
    if (state.drawerTab === 'dbhub') {
      const db = st.db_hub || {};
      const q = db.disk_quota || {};
      const counts = db.tier1_table_counts || {};
      const fed = db.federated_live || {};
      const fs = fed.foldseek_local || {};
      const sims = db.simulators || {};
      const packs = db.tier2_registered_packs || {};
      const activeSims = Object.keys(sims).filter((k) => sims[k]);
      body.innerHTML =
        `<div style="margin-bottom:10px;font-family:var(--mono);font-size:11px;color:#94a3b8;line-height:1.55">` +
          `Growing Local Scientific DB Hub (Outside Git · 0.0 MB GPU VRAM) · ` +
          `Tier-1 SQLite Rows: <strong style="color:#6ee7b7">${Number(db.tier1_total_rows || 0)}</strong> · ` +
          `Tier-2 Packs: <strong style="color:#7dd3fc">${Number(db.tier2_pack_count || 0)}</strong> · ` +
          `Disk: <strong style="color:#e2e8f0">${Number(q.used_mb || 0)} MB / ${Number(q.quota_gb || 25)} GB</strong> (Host Free: ${Number(q.host_free_gb || 0)} GB)<br>` +
          `Live Federated: Foldseek (${fs.available ? esc((fs.databases || []).join(', ') || 'READY') : 'DORMANT'}) · Knowledge Cards: ${Number(fed.verified_knowledge_cards || 0)} · X-Ledger: ${Number(fed.falsification_ledger_x_entries || 0)}<br>` +
          `Active CPU Simulators: <span style="color:#a7f3d0">${esc(activeSims.join(', ') || 'stdlib')}</span>` +
        `</div>` +
        `<div class="rec-steps-list" style="margin-bottom:10px">` +
          Object.keys(counts).map((tbl) =>
            `<div class="rec-step-row done"><div class="rec-step-left"><span class="rec-agent-pill">TIER-1 SQLITE</span><span class="rec-step-txt"><code>${esc(tbl)}</code></span></div><div class="rec-step-badges"><span class="rec-depth-pill">${Number(counts[tbl] || 0)} rows</span></div></div>`
          ).join('') +
          Object.keys(packs).map((pid) => {
            const p = packs[pid] || {};
            return `<div class="rec-step-row done"><div class="rec-step-left"><span class="rec-agent-pill">TIER-2 ${esc(String(p.pack_type || '').toUpperCase())}</span><span class="rec-step-txt"><strong>${esc(pid)}</strong> (${esc(p.source_name || '')})</span></div><div class="rec-step-badges"><span class="rec-depth-pill">${Number(p.rows_ingested || 0)} rows</span><span class="rec-depth-pill">SHA:${esc(String(p.source_sha256 || '').slice(0, 10))}</span></div></div>`;
          }).join('') +
        `</div>` +
        `<div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:8px">` +
          `<input type="text" id="inpDbHubQuery" placeholder="Query OEIS (1,1,2,5,14), UniProt (P00698), Material (YBCO), or Theorem..." style="flex:1;min-width:220px;background:rgba(15,23,42,0.85);color:#e2e8f0;border:1px solid rgba(56,189,248,0.32);border-radius:8px;padding:5px 8px;font-size:11px;font-family:var(--mono)" />` +
          `<button type="button" class="rec-btn-approve" id="btnDbHubSearch">Search Hub</button>` +
          `<button type="button" class="ghost-btn" id="btnDbHubJoin">Bio-Chem Join (P00533)</button>` +
        `</div>` +
        `<div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:8px">` +
          `<select id="selDbPackType" style="background:rgba(15,23,42,0.85);color:#e2e8f0;border:1px solid rgba(56,189,248,0.32);border-radius:8px;padding:4px 8px;font-size:11px;font-family:var(--mono)">` +
            `<option value="oeis">oeis (stripped.gz)</option><option value="chem">chem (.smi/.csv)</option><option value="bio">bio (UniProt/ClinVar)</option><option value="materials">materials (SuperCon/Parquet)</option><option value="mathlib">mathlib (.json)</option><option value="custom">custom (.csv/.jsonl/.parquet)</option>` +
          `</select>` +
          `<input type="text" id="inpDbPackPath" placeholder="Local file path under Home (opt-in)..." style="flex:1;min-width:200px;background:rgba(15,23,42,0.85);color:#e2e8f0;border:1px solid rgba(56,189,248,0.32);border-radius:8px;padding:5px 8px;font-size:11px;font-family:var(--mono)" />` +
          `<button type="button" class="ghost-btn" id="btnDbPackDryRun">Dry-Run Check</button>` +
          `<button type="button" class="rec-btn-approve" id="btnDbPackIngest">Ingest Pack</button>` +
        `</div>` +
        `<pre class="rec-pre" id="dbHubOutput" style="max-height:220px">Ready. Search Tier-1 tables or run a Dry-Run check on a local Tier-2 dataset file.</pre>`;
      const outEl = document.getElementById('dbHubOutput');
      const btnSearch = document.getElementById('btnDbHubSearch');
      const btnJoin = document.getElementById('btnDbHubJoin');
      const btnDry = document.getElementById('btnDbPackDryRun');
      const btnIng = document.getElementById('btnDbPackIngest');
      if (btnSearch) {
        btnSearch.onclick = async () => {
          const qv = (document.getElementById('inpDbHubQuery') || {}).value || '';
          if (outEl) outEl.textContent = 'Querying OrganDBHub...';
          try {
            const r = await fetch('/api/agents/dbhub/query', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ query: qv, domain: 'all', limit: 5 }) });
            const j = await r.json();
            if (outEl) outEl.textContent = JSON.stringify(j, null, 2);
          } catch (e) { if (outEl) outEl.textContent = `Query failed: ${e}`; }
        };
      }
      if (btnJoin) {
        btnJoin.onclick = async () => {
          if (outEl) outEl.textContent = 'Running Bio-Chem Cross-Join...';
          try {
            const r = await fetch('/api/agents/dbhub/query', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ mode: 'cross_join', accession: 'P00533' }) });
            const j = await r.json();
            if (outEl) outEl.textContent = JSON.stringify(j, null, 2);
          } catch (e) { if (outEl) outEl.textContent = `Cross-join failed: ${e}`; }
        };
      }
      const doRegister = async (dryRun) => {
        const ptype = (document.getElementById('selDbPackType') || {}).value || 'custom';
        const spath = ((document.getElementById('inpDbPackPath') || {}).value || '').trim();
        if (!spath) { if (outEl) outEl.textContent = 'Enter a local file path inside your user home directory first.'; return; }
        if (outEl) outEl.textContent = dryRun ? 'Running disk-quota & schema dry-run...' : 'Ingesting local dataset on pure CPU...';
        try {
          const r = await fetch('/api/agents/dbhub/register', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ pack_type: ptype, source_path: spath, dry_run: dryRun }) });
          const j = await r.json();
          if (outEl) outEl.textContent = JSON.stringify(j, null, 2);
          if (!dryRun && j && j.ok) await loadDrawerData('dbhub');
        } catch (e) { if (outEl) outEl.textContent = `Registration failed: ${e}`; }
      };
      if (btnDry) btnDry.onclick = () => doRegister(true);
      if (btnIng) btnIng.onclick = () => doRegister(false);
      return;
    }
    if (state.drawerTab === 'abduction') {
      const abd = st.abduction || {};
      const xs = Array.isArray(abd.recent_x_entries) ? abd.recent_x_entries : [];
      const hyps = Array.isArray(abd.survived_hypotheses) ? abd.survived_hypotheses : [];
      const diags = Array.isArray(abd.recent_diagnoses) ? abd.recent_diagnoses : [];
      body.innerHTML =
        `<div style="margin-bottom:10px;font-family:var(--mono);font-size:11px;color:#94a3b8;line-height:1.55">` +
          `Cohomological Hodge H^1 + IPR Router &amp; 3-Gate Anti-Epicycle Engine · ` +
          `Diagnoses: <strong style="color:#7dd3fc">${Number(abd.diagnoses_total || 0)}</strong> · ` +
          `Evaluated: ${Number(abd.abductions_evaluated || 0)} · ` +
          `Killed (X-Ledger): <strong style="color:#fda4af">${Number(abd.abductions_killed || 0)}</strong> · ` +
          `OOD Survived: <strong style="color:#6ee7b7">${Number(abd.abductions_survived || 0)}</strong> · ` +
          `X-Ledger Chain: <strong style="color:${abd.x_ledger_chain_valid ? '#6ee7b7' : '#fda4af'}">${abd.x_ledger_chain_valid ? 'VERIFIED' : 'CHECK'} (${Number(abd.x_ledger_entries || xs.length)})</strong>` +
        `</div>` +
        `<div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:8px">` +
          `<button type="button" class="ghost-btn" id="btnTestHollowHodge">Verify Hollow-Cycle IPR Guard</button>` +
          `<button type="button" class="rec-btn-approve" id="btnTestGlobalH1">Verify Triangulated H^1 Holonomy</button>` +
        `</div>` +
        `<pre class="rec-pre" id="abductionOutput" style="max-height:130px;margin-bottom:10px">${diags.length ? esc(JSON.stringify(diags.slice(-3), null, 2)) : 'Click a button above to run a live pure-CPU Cohomological Hodge H^1 + IPR test.'}</pre>` +
        (hyps.length
          ? `<div style="font-family:var(--mono);font-size:10px;color:#6ee7b7;margin-bottom:4px">OOD-SURVIVED ABDUCTION HYPOTHESES (${hyps.length})</div><div class="rec-steps-list" style="margin-bottom:10px">` +
              hyps.slice().reverse().map((h) =>
                `<div class="rec-step-row done"><div class="rec-step-left"><span class="rec-agent-pill">${esc(h.epistemic_tag || 'OOD_SURVIVED')}</span><span class="rec-step-txt"><strong>${esc(h.hypothesis)}</strong> · <code>${esc(h.formula)}</code></span></div><div class="rec-step-badges"><span class="rec-depth-pill">MDL ${Number((h.mdl || {}).compression_ratio || 1)}x</span></div></div>`
              ).join('') + `</div>`
          : '') +
        `<div style="font-family:var(--mono);font-size:10px;color:#fda4af;margin-bottom:4px">PERSISTENT HASH-CHAINED X1..Xn FALSIFICATION LEDGER (LATEST ${xs.length})</div>` +
        `<div class="rec-steps-list">` +
          xs.slice().reverse().map((x) =>
            `<div class="rec-step-row"><div class="rec-step-left"><span class="rec-agent-pill">${esc(x.x_id || x.id || 'X')}</span><span class="rec-step-txt"><strong>[${esc(x.domain || 'GEN')}]</strong> ${esc(x.hypothesis || '')}<br><span style="color:#94a3b8;font-size:10px">${esc(x.reason || '')}</span></span></div><div class="rec-step-badges"><span class="rec-depth-pill">${esc(String(x.entry_hash || '').slice(0, 10))}</span></div></div>`
          ).join('') +
        `</div>`;
      const aOut = document.getElementById('abductionOutput');
      const bHol = document.getElementById('btnTestHollowHodge');
      const bTri = document.getElementById('btnTestGlobalH1');
      if (bHol) {
        bHol.onclick = async () => {
          const r = await fetch('/api/agents/abduction/diagnose', {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ n_vertices: 6, edges: [[0,1],[1,2],[2,3],[3,4],[4,5],[5,0]], triangles: [], edge_flow: [3.0, 0, 0, 0, 0, 0], edge_unit: 'log_odds_nats', domain: 'HOLLOW_GUARD_TEST' }),
          });
          const j = await r.json();
          if (aOut) aOut.textContent = JSON.stringify({ route: j.route, norm_curl: j.norm_curl, norm_harm: j.norm_harm, ipr: j.ipr, triangulated: j.triangulated, action: j.recommended_action }, null, 2);
        };
      }
      if (bTri) {
        bTri.onclick = async () => {
          // Triangulated annulus ribbon: 6 outer + 6 inner vertices, 24 edges, 12 triangles, Betti_1=1
          const edges = [];
          const tris = [];
          const flow = [];
          for (let i = 0; i < 6; i++) {
            const ni = (i + 1) % 6;
            edges.push([i, ni]); flow.push(1.0);
            edges.push([6 + i, 6 + ni]); flow.push(1.0);
            edges.push([i, 6 + i]); flow.push(0.0);
            edges.push([i, 6 + ni]); flow.push(1.0);
            tris.push([i, ni, 6 + ni]);
            tris.push([i, 6 + ni, 6 + i]);
          }
          const r = await fetch('/api/agents/abduction/diagnose', {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ n_vertices: 12, edges, triangles: tris, edge_flow: flow, edge_unit: 'log_odds_nats', domain: 'GLOBAL_H1_TEST' }),
          });
          const j = await r.json();
          if (aOut) aOut.textContent = JSON.stringify({ route: j.route, norm_curl: j.norm_curl, norm_harm: j.norm_harm, ipr: j.ipr, triangulated: j.triangulated, action: j.recommended_action }, null, 2);
        };
      }
      return;
    }
    if (state.drawerTab === 'knowledge') {
      const kn = st.knowledge || {};
      const cards = Array.isArray(kn.cards) ? kn.cards : [];
      body.innerHTML =
        `<div style="margin-bottom:10px;font-family:var(--mono);font-size:11px;color:#94a3b8">` +
          `Proof-Carrying Knowledge Vault · Sealed Cards: <strong style="color:#6ee7b7">${Number(kn.cards_count || cards.length)}</strong> · Total Compiled: ${Number(kn.compilations_total || 0)} · Unverified Rejected: ${Number(kn.rejections_total || 0)} · Zero Weight Mutation` +
        `</div>` +
        (cards.length
          ? `<div class="rec-steps-list">` +
              cards.map((c) =>
                `<div class="rec-step-row done">` +
                  `<div class="rec-step-left"><span class="rec-agent-pill">${c.rag_indexed ? 'RAG SYNCED' : 'VAULT'}</span><span class="rec-step-txt"><strong>${esc(c.title)}</strong> (${Number(c.verified_receipts_count || 0)} receipts · ${(c.verified_facts || []).length} facts)</span></div>` +
                  `<div class="rec-step-badges">` +
                    `<span class="rec-depth-pill">SHA:${esc(String(c.card_sha16 || '').slice(0, 10))}</span>` +
                    `<button type="button" class="ghost-btn" data-del-kcard="${esc(c.card_id)}">Delete</button>` +
                  `</div>` +
                `</div>`
              ).join('') +
            `</div>`
          : '<div class="empty-note">No verified knowledge cards compiled yet. Click "Compile Knowledge" on any clean Walkthrough Artifact to promote Z3/CPU-verified findings into Organ 65 RAG.</div>');
      body.querySelectorAll('[data-del-kcard]').forEach((dbtn) => {
        dbtn.onclick = async () => {
          const cid = dbtn.getAttribute('data-del-kcard');
          dbtn.disabled = true;
          try {
            await fetch('/api/agents/knowledge/delete', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ card_id: cid }),
            });
            await loadDrawerData('knowledge');
          } catch (_) {
            dbtn.disabled = false;
          }
        };
      });
      return;
    }
    if (state.drawerTab === 'hippocampus') {
      const h = st.hippocampus || {};
      const rt = h.runtime || {};
      const mmu = st.mmu || {};
      const bic = st.bicameral || {};
      const vbud = bic.vram_budget || {};
      const crystals = Array.isArray(h.crystals) ? h.crystals : [];
      const branches = Array.isArray(mmu.branches) ? mmu.branches : [];
      const curCtx = Number(rt.ctx_size || 32768);
      const curCtxK = curCtx >= 1000000 ? '1M' : `${Math.round(curCtx / 1024)}K`;
      const ctxLabel = Number(rt.max_ctx_supported || 65536) >= 1000000
        ? `${curCtxK} LIVE · 1M (1,048,576) READY`
        : `${curCtxK} Stock (Opt-In 1M Ready)`;
      const v6Badge = rt.engine_v6_active
        ? ` · Engine ${rt.engine_v8_lut_ready ? 'v8.0' : 'v6.0'}: <strong style="color:#6ee7b7">CompactIdx ${esc(rt.idx_type || 'q8_0')}</strong>` +
          (rt.engine_v8_lut_ready ? ` · <strong style="color:#38bdf8">2KB E8 LUT</strong>` : '') +
          (rt.arch_lse_bias ? ` · LSE Bias: <code>${esc(rt.arch_lse_bias)}</code>` : '') +
          ` · Frontier: <code>${Number(rt.frontier_window || 0) > 0 ? 'W=' + Number(rt.frontier_window) : 'MultiSlot-Safe'}</code>` +
          (rt.waterfill_preset ? ` · Waterfill: <code>${esc(rt.waterfill_preset)}</code>` : '') +
          ` · MMSE Temp Eq: <strong style="color:#6ee7b7">${rt.mmse_key_temp_eq ? 'ON' : 'OFF'}</strong>` +
          (rt.vmean_active ? ` · <code>+mu_V</code>` : '') +
          (rt.low_vram_ssd ? ` · <strong style="color:#fbbf24">Low-VRAM SSD mmap</strong>` : '')
        : '';
      const magics = Array.isArray(rt.packet_magics) && rt.packet_magics.length ? rt.packet_magics.join(' + ') : 'PHPKT001 + PHPKT535';
      body.innerHTML =
        `<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:10px">` +
          `<div style="font-family:var(--mono);font-size:11px;color:#94a3b8;line-height:1.55">` +
            `Model: <strong style="color:#e2e8f0">${esc(rt.model_label || 'Qwen4-35B-A3B')}</strong> (${esc(rt.model_family || 'qwen4')}) · ` +
            `Profile: <strong style="color:#6ee7b7">${esc(rt.model_profile || 'stock')}</strong> · ` +
            `KV: <code>${esc(rt.kv_k || 'f16')}/${esc(rt.kv_v || 'f16')}</code> · ` +
            `Horizon: <strong style="color:#7dd3fc">${ctxLabel}</strong>` +
            v6Badge +
            ` · Codecs: <code>${esc(magics)}</code> · 0.0 MB Extra VRAM` +
          `</div>` +
          `<div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center">` +
            `<input type="text" id="inpProjectBrainName" placeholder="Project brain name..." maxlength="48" style="background:rgba(15,23,42,0.85);color:#e2e8f0;border:1px solid rgba(56,189,248,0.32);border-radius:8px;padding:4px 8px;font-size:11px;font-family:var(--mono);width:160px" />` +
            `<button type="button" class="rec-btn-approve" id="btnSnapLiveV5">Seal Project Brain (Slot 0)</button>` +
            `<button type="button" class="ghost-btn" id="btnSnapCrystal">Seal PHPKT001 Crystal</button>` +
            `<button type="button" class="ghost-btn" id="btnForkKvBranch">Fork KV Branch</button>` +
            `<button type="button" class="ghost-btn" id="btnSwarmHandoff">Test 0-Prefill Swarm</button>` +
          `</div>` +
        `</div>` +
        `<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:8px;margin-bottom:10px">` +
          `<div class="rec-agent-card">` +
            `<h4>Cognitive MMU &amp; KV Git Branches</h4>` +
            `<div class="meta">HEAD: <code>${esc(mmu.head_branch || 'main')}</code> · Indexed: ${Number(mmu.brains_indexed || 0)} · Branches: ${Number(mmu.branches_count || 0)} · Disk: ${Number(mmu.total_disk_mb || 0)} MB</div>` +
            `<p>Tamper blocks: ${Number(mmu.tamper_blocks_total || 0)} · Family guard blocks: ${Number(mmu.family_mismatch_blocks_total || 0)} · R12 128K restore: 1.73s (954.1x)</p>` +
          `</div>` +
          `<div class="rec-agent-card">` +
            `<h4>Opt-In Bicameral Coordinator (R12 Calibrated)</h4>` +
            `<div class="meta">${bic.opt_in_enabled ? '<strong style="color:#6ee7b7">OPT-IN ACTIVE</strong>' : 'SINGLE-GPU DEFAULT (SYMBIOTE_BICAMERAL=0)'} · Budget: ${Number(vbud.combined_vram_gib || 38.583)} / ${Number(vbud.available_vram_gib || 64)} GiB</div>` +
            `<p>Qwen4-35B (:18790, 22.5 GiB) + Gemma4-26B 3-Tier 256K (:18791, 16.083 GiB) = ${Number(vbud.headroom_gib || 25.417)} GiB headroom (${esc(vbud.verdict || 'SAFE')}).</p>` +
          `</div>` +
        `</div>` +
        (branches.length
          ? `<div style="margin-bottom:8px;font-family:var(--mono);font-size:11px;color:#94a3b8">KV Branches: ` +
              branches.slice(0, 5).map((b) => `<span class="rec-depth-pill" style="margin-right:4px">${esc(b.branch)}@${esc(String(b.commit_sha16 || '').slice(0, 8))}</span>`).join('') +
            `</div>`
          : '') +
        `<div id="recSwarmFeedback" style="font-family:var(--mono);font-size:11px;color:#6ee7b7;margin-bottom:6px"></div>` +
        (crystals.length
          ? `<div class="rec-steps-list">` +
              crystals.map((c) => {
                const famTag = (c.metadata && c.metadata.model_family) ? ` · ${esc(c.metadata.model_family)}` : '';
                const projLbl = (c.metadata && c.metadata.project_name) ? `[${esc(c.metadata.project_name)}] ` : '';
                return `<div class="rec-step-row ${c.ok ? 'done' : 'backtracked'}">` +
                  `<div class="rec-step-left"><span class="rec-agent-pill">${c.ok ? esc(c.magic || 'VERIFIED') : 'TAMPERED'}</span><span class="rec-step-txt">${projLbl}${esc(c.filename || 'crystal.phasepkt')} (${Number(c.num_layers || 0)}L · ${Number(c.seq_len || 0)} tok${c.dn_mode ? ' · DN:' + esc(c.dn_mode) : ''}${famTag})</span></div>` +
                  `<div class="rec-step-badges">` +
                    `<span class="rec-depth-pill">${Math.round(Number(c.file_bytes || 0) / 1024)} KB</span>` +
                    `<span class="rec-depth-pill">SHA:${esc(c.payload_sha16 || '')}</span>` +
                    (c.ok && c.magic === 'PHPKT535' ? `<button type="button" class="ghost-btn" data-restore-pkt="${esc(c.filename)}">Mount Brain</button>` : '') +
                  `</div>` +
                `</div>`;
              }).join('') +
            `</div>`
          : '<div class="empty-note">No local .phasepkt Project Brains sealed yet. Name a project above and click "Seal Project Brain (Slot 0)" to freeze live GPU Slot 0, or "Seal PHPKT001 Crystal" for a pure-CPU crystal.</div>');
      const sbtnLive = document.getElementById('btnSnapLiveV5');
      if (sbtnLive) {
        sbtnLive.onclick = async () => {
          sbtnLive.disabled = true;
          sbtnLive.textContent = 'Sealing Slot 0...';
          const pName = (document.getElementById('inpProjectBrainName')?.value || '').trim();
          try {
            const r = await fetch('/api/agents/hippocampus/snapshot', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ label: pName || 'slot0_live_v5', project_name: pName, include_slot0: true }),
            });
            const j = await r.json();
            if (j && j.ok) {
              emitBio('bio:crystal_seal', { sha16: j.snapshot?.payload_sha16 || '', filename: j.snapshot?.filename || '' });
              await loadDrawerData('hippocampus');
            } else {
              sbtnLive.disabled = false;
              sbtnLive.textContent = 'Seal Project Brain (Slot 0)';
            }
          } catch (_) {
            sbtnLive.disabled = false;
            sbtnLive.textContent = 'Seal Project Brain (Slot 0)';
          }
        };
      }
      body.querySelectorAll('[data-restore-pkt]').forEach((rb) => {
        rb.onclick = async () => {
          const fname = rb.getAttribute('data-restore-pkt');
          rb.disabled = true;
          rb.textContent = 'Mounting...';
          try {
            const r = await fetch('/api/agents/hippocampus/restore', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ filename: fname }),
            });
            const j = await r.json();
            if (j && j.ok) {
              emitBio('bio:crystal_handoff', { sha16: j.payload_sha16 || '', filename: fname });
              rb.textContent = 'Mounted!';
              setTimeout(() => { rb.disabled = false; rb.textContent = 'Mount Brain'; }, 1600);
            } else {
              rb.textContent = j?.tamper_detected ? 'TAMPERED!' : (j?.model_family_mismatch ? 'Family Mismatch' : 'Busy/Err');
              setTimeout(() => { rb.disabled = false; rb.textContent = 'Mount Brain'; }, 1800);
            }
          } catch (_) {
            rb.disabled = false;
            rb.textContent = 'Mount Brain';
          }
        };
      });
      const sbtn = document.getElementById('btnSnapCrystal');
      if (sbtn) {
        sbtn.onclick = async () => {
          sbtn.disabled = true;
          sbtn.textContent = 'Sealing...';
          try {
            const r = await fetch('/api/agents/hippocampus/snapshot', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ label: 'hippocampus_crystal', include_slot0: false }),
            });
            const j = await r.json();
            if (j && j.ok) {
              emitBio('bio:crystal_seal', { sha16: j.snapshot?.payload_sha16 || '', filename: j.snapshot?.filename || '' });
              await loadDrawerData('hippocampus');
            } else {
              sbtn.disabled = false;
              sbtn.textContent = 'Seal PHPKT001 Crystal';
            }
          } catch (_) {
            sbtn.disabled = false;
            sbtn.textContent = 'Seal PHPKT001 Crystal';
          }
        };
      }
      const fbtn = document.getElementById('btnForkKvBranch');
      if (fbtn) {
        fbtn.onclick = async () => {
          fbtn.disabled = true;
          fbtn.textContent = 'Forking...';
          const pName = (document.getElementById('inpProjectBrainName')?.value || '').trim() || `branch_${Date.now() % 10000}`;
          try {
            const r = await fetch('/api/agents/mmu/branch/fork', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ branch_name: pName, note: 'UI KV Git branch checkpoint', include_slot0: false }),
            });
            const j = await r.json();
            if (j && j.ok) {
              await loadDrawerData('hippocampus');
            } else {
              fbtn.disabled = false;
              fbtn.textContent = 'Fork KV Branch';
            }
          } catch (_) {
            fbtn.disabled = false;
            fbtn.textContent = 'Fork KV Branch';
          }
        };
      }
      const swbtn = document.getElementById('btnSwarmHandoff');
      if (swbtn) {
        swbtn.onclick = async () => {
          swbtn.disabled = true;
          swbtn.textContent = 'Auditing Swarm...';
          const fb = document.getElementById('recSwarmFeedback');
          try {
            const r = await fetch('/api/agents/swarm/handoff', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ goal: 'Zero-re-prefill shared-hippocampus specialist verification' }),
            });
            const j = await r.json();
            if (fb) {
              fb.textContent = j && j.ok
                ? `Swarm ${j.verdict}: ${j.roles_executed} roles, re_prefill=${j.re_prefill_tokens}, k_diff=${j.kv_audit?.k_write_max_diff}, SHA:${j.proof_sha16} (${j.mode})`
                : `Swarm error: ${j?.error || 'failed'}`;
            }
          } catch (err) {
            if (fb) fb.textContent = `Swarm error: ${err}`;
          } finally {
            swbtn.disabled = false;
            swbtn.textContent = 'Test 0-Prefill Swarm';
          }
        };
      }
      return;
    }
    if (state.drawerTab === 'roster') {
      const card = st.agent_card || {};
      const agents = Array.isArray(card.agents) ? card.agents : [];
      body.innerHTML =
        `<div style="margin-bottom:10px;font-family:var(--mono);font-size:11px;color:#94a3b8">` +
          `A2A Protocol v${esc(card.protocolVersion || '0.2')} · Endpoint: <code>/.well-known/agent-card.json</code> · Max Depth: D${card.capabilities?.boundedRecursionMaxDepth ?? 3} · Max Nodes: ${card.capabilities?.boundedRecursionMaxNodes ?? 12} · Closed-Loop Novel-Eq Critic: <strong style="color:#6ee7b7">${card.capabilities?.selfAuditingNovelEquationCritic ? 'ON' : 'OFF'}</strong> · 0.0 MB Extra VRAM` +
        `</div>` +
        `<div class="rec-agent-grid">` +
          agents.map((a) =>
            `<div class="rec-agent-card">` +
              `<h4>${esc(a.name)}</h4>` +
              `<div class="meta">${esc(a.adk_pattern)} · ${a.read_only ? 'READ-ONLY' : 'APPROVAL-GATED'}</div>` +
              `<p>${esc(a.role)}</p>` +
            `</div>`
          ).join('') +
        `</div>`;
    } else if (state.drawerTab === 'artifacts') {
      const arts = Array.isArray(st.artifacts) ? st.artifacts : [];
      if (!arts.length) {
        body.innerHTML = '<div class="empty-note">No artifacts sealed yet. Switch Chat mode to Recursive or type /plan to generate a versioned Plan Artifact.</div>';
        return;
      }
      body.innerHTML =
        `<div class="rec-steps-list">` +
          arts.map((a) =>
            `<div class="rec-step-row done" style="cursor:pointer" data-open-art="${esc(a.artifact_id)}">` +
              `<div class="rec-step-left"><span class="rec-agent-pill">${esc(String(a.kind || '').toUpperCase())} v${Number(a.version || 1)}</span><span class="rec-step-txt">${esc(a.title)}</span></div>` +
              `<div class="rec-step-badges"><span class="rec-depth-pill">${esc(a.approval_state || 'OK')}</span><span class="rec-depth-pill">${esc(String(a.sha16 || '').slice(0, 10))}</span></div>` +
            `</div>`
          ).join('') +
        `</div><div id="recArtDetail"></div>`;
      body.querySelectorAll('[data-open-art]').forEach((row) => {
        row.onclick = () => openArtifactInspector(row.getAttribute('data-open-art'));
      });
    } else {
      const trs = Array.isArray(st.traces) ? st.traces : [];
      if (!trs.length) {
        body.innerHTML = '<div class="empty-note">No recursive traces recorded yet. Select Recursive mode in chat or send /plan followed by a goal.</div>';
        return;
      }
      body.innerHTML =
        `<div class="rec-steps-list">` +
          trs.map((t) =>
            `<div class="rec-step-row done" style="cursor:pointer" data-open-trace="${esc(t.trace_id)}">` +
              `<div class="rec-step-left"><span class="rec-agent-pill">${esc(t.status || 'DONE')}</span><span class="rec-step-txt">${esc(t.goal || t.trace_id)}</span></div>` +
              `<div class="rec-step-badges"><span class="rec-depth-pill">D${Number(t.max_depth_reached || 0)}</span><span class="rec-depth-pill">${Number(t.spans_count || 0)} spans · ${Math.round(Number(t.duration_ms || 0))}ms</span></div>` +
            `</div>`
          ).join('') +
        `</div><div id="recTraceDetail"></div>`;
      body.querySelectorAll('[data-open-trace]').forEach((row) => {
        row.onclick = () => openPublicTraceInspector(row.getAttribute('data-open-trace'));
      });
    }
  }

  async function openArtifactInspector(artifactId) {
    const el = ensureDrawer();
    el.classList.add('open');
    state.drawerOpen = true;
    const body = document.getElementById('recDrawerBody');
    try {
      const r = await fetch(`/api/agents/artifacts/${encodeURIComponent(artifactId)}`);
      const j = await r.json();
      if (!j.ok) throw new Error(j.error || 'Not found');
      const art = j.artifact;
      body.innerHTML =
        `<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px">` +
          `<div><strong style="color:#99f6e4">${esc(art.title)}</strong> <span class="rec-depth-pill">${esc(art.kind)} v${art.version}</span> <span class="rec-depth-pill">SHA:${esc(art.sha16)}</span></div>` +
          `<button type="button" class="ghost-btn" onclick="window.SymbioteAgents.openDrawer('artifacts')">Back to List</button>` +
        `</div>` +
        `<pre class="rec-pre">${esc(JSON.stringify(art, null, 2))}</pre>`;
    } catch (e) {
      if (body) body.innerHTML = `<div class="rec-bt-note">Artifact load error: ${esc(e)}</div>`;
    }
  }

  async function openPublicTraceInspector(traceId) {
    const el = ensureDrawer();
    el.classList.add('open');
    state.drawerOpen = true;
    const body = document.getElementById('recDrawerBody');
    try {
      const r = await fetch(`/api/agents/traces/${encodeURIComponent(traceId)}/public`);
      const j = await r.json();
      if (!j.ok) throw new Error(j.error || 'Not found');
      const pub = j.public_trace;
      const rawJson = JSON.stringify(pub, null, 2);
      body.innerHTML =
        `<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px">` +
          `<div><strong style="color:#ddd6fe">Sanitized Public Trace</strong> <span class="rec-depth-pill">SHA:${esc(pub.public_trace_sha16)}</span> <span class="rec-agent-pill">Zero Personal Paths</span></div>` +
          `<div style="display:flex;gap:6px">` +
            `<button type="button" class="rec-btn-approve" id="btnCopyPubTrace">Copy Public JSON</button>` +
            `<button type="button" class="ghost-btn" onclick="window.SymbioteAgents.openDrawer('traces')">Back</button>` +
          `</div>` +
        `</div>` +
        `<pre class="rec-pre" style="max-height:22vh">${esc(pub.markdown || '')}</pre>` +
        `<pre class="rec-pre">${esc(rawJson)}</pre>`;
      const cbtn = document.getElementById('btnCopyPubTrace');
      if (cbtn) {
        cbtn.onclick = () => {
          navigator.clipboard?.writeText(rawJson).catch(() => {});
          cbtn.textContent = 'Copied!';
          setTimeout(() => { cbtn.textContent = 'Copy Public JSON'; }, 1400);
        };
      }
    } catch (e) {
      if (body) body.innerHTML = `<div class="rec-bt-note">Public trace error: ${esc(e)}</div>`;
    }
  }

  /* ---------- Mount Native In-Chat Controls ---------- */
  function mountChatAgentControls() {
    const seg = document.getElementById('topReasoningSeg');
    if (seg && !seg.querySelector('[data-mode="recursive"]')) {
      const btn = document.createElement('button');
      btn.className = 'mode-opt recursive';
      btn.dataset.mode = 'recursive';
      btn.textContent = 'Recursive';
      btn.title = 'Google ADK/A2A Deep Recursive Multi-Agent Planner (D<=3, Parallel Verify, LATS Backtrack, Hostile Critic, Public Traces)';
      btn.onclick = () => { if (typeof window.setThinkMode === 'function') window.setThinkMode('recursive'); };
      seg.appendChild(btn);
    }

    const leftStrip = document.querySelector('#dockMetaStrip .dock-meta-left');
    if (leftStrip && !document.getElementById('recPlanFirstBtn')) {
      const pf = document.createElement('button');
      pf.type = 'button';
      pf.id = 'recPlanFirstBtn';
      pf.className = 'rec-chip-btn';
      pf.title = 'Pause for explicit Human Approval Gate on recursive Plan Artifacts before execution';
      pf.innerHTML = '<span class="rec-chip-dot"></span><span>Plan First</span>';
      pf.onclick = () => {
        state.planFirst = !state.planFirst;
        pf.classList.toggle('on', state.planFirst);
        if (state.planFirst && typeof window.setThinkMode === 'function') window.setThinkMode('recursive');
      };
      leftStrip.appendChild(pf);

      const trBtn = document.createElement('button');
      trBtn.type = 'button';
      trBtn.id = 'recTracesDrawerBtn';
      trBtn.className = 'rec-chip-btn';
      trBtn.title = 'Inspect Organ 118 A2A AgentCard, Versioned Artifacts & Sanitized Public Traces';
      trBtn.innerHTML = '<span>Agents · Traces</span>';
      trBtn.onclick = () => loadDrawerData('traces');
      leftStrip.appendChild(trBtn);
    }
  }

  function consumeStreamOptions() {
    const appr = state.pendingApprovedRunId || '';
    state.pendingApprovedRunId = '';
    return {
      plan_first: Boolean(state.planFirst),
      approved_run_id: appr,
    };
  }

  function onAnswerStreamStart(slotEl) {
    if (!slotEl) return;
    const rec = state.activeCardBySlot.get(slotEl);
    if (!rec || rec.completed) return;
    setCollapsed(rec, true);
  }

  window.SymbioteAgents = {
    handleChatStreamEvent,
    onAnswerStreamStart,
    consumeStreamOptions,
    openDrawer: loadDrawerData,
    openArtifact: openArtifactInspector,
    openPublicTrace: openPublicTraceInspector,
    mountChatAgentControls,
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', mountChatAgentControls);
  } else {
    mountChatAgentControls();
  }
})();
