/* SymbioteOS v117.0 Alienware Adversarial 2-Round Scientific Discovery Lab Cockpit
 * Pure DOM-safe construction (createElement + textContent; zero raw HTML string injection).
 * Connects cleanly to GET /api/agents/discover/notebook, POST /api/agents/discover/run,
 * and POST /api/agents/discover/promote with automatic CSRF token injection.
 */
(function initSymbioteDiscoveryLab() {
  const PRESETS = [
    {
      label: 'SuperCon Non-Cuprate Outliers',
      topic: 'Mine non-cuprate, non-iron superconductor outliers across materials_thermo_nist and test whether high-Tc non-cuprates separate from ambient compounds in SuperCon',
    },
    {
      label: 'ClinVar + ChEMBL Repurposing',
      topic: 'Cross-join bio_uniprot_clinvar with bioactivity_interactions and chem_ligands_rdkit to identify high-potency sub-100 nM repurposing candidates and check hERG safety',
    },
    {
      label: 'Connectome vs Cybernetics',
      topic: 'Compare neuro_connectome_atlas graph edge densities against cybernetics_dynamical_benchmarks IEEE grids and dysts chaotic attractors',
    },
  ];

  const state = {
    filter: 'all',
    running: false,
    notebook: null,
  };

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function makePill(text, cls) {
    return el('span', 'pill ' + (cls || 'MUTED'), text);
  }

  function buildShell(mount) {
    mount.classList.add('disc-lab-shell');
    mount.replaceChildren();

    mount.appendChild(el('div', 'disc-plasma-bar'));

    const head = el('div', 'disc-head-row');
    const titleBox = el('div');
    titleBox.appendChild(el('div', 'disc-kicker', 'SYMBIOTEOS v117.0 · ADVERSARIAL 2-ROUND SCIENTIFIC DISCOVERY LAB'));
    const h3 = el('h3', '', 'Autonomous Discovery Cockpit (Organ 123 SQL -> Hostile Organ 16 Kill-Tests)');
    h3.style.margin = '0';
    titleBox.appendChild(h3);
    const sub = el(
      'div',
      'sub-val',
      'Stage-0 empirical schema peek, strict Proposer vs. Hostile Experimentalist separation over injected ROWS, residual-driven Round 2, and SHA-256 Discovery Notebook.'
    );
    sub.style.marginTop = '3px';
    titleBox.appendChild(sub);
    head.appendChild(titleBox);

    const statsStrip = el('div', 'disc-stats-strip');
    statsStrip.id = 'discStatsStrip';
    statsStrip.appendChild(makePill('CHAIN: LOADING', 'MUTED'));
    const refreshBtn = el('button', 'ghost-btn', 'Refresh Notebook');
    refreshBtn.type = 'button';
    refreshBtn.addEventListener('click', () => loadNotebook());
    statsStrip.appendChild(refreshBtn);
    head.appendChild(statsStrip);
    mount.appendChild(head);

    const chips = el('div', 'disc-chip-row');
    PRESETS.forEach((p) => {
      const btn = el('button', 'disc-preset-chip', p.label);
      btn.type = 'button';
      btn.addEventListener('click', () => {
        const inp = document.getElementById('discTopicInput');
        if (inp) inp.value = p.topic;
      });
      chips.appendChild(btn);
    });
    mount.appendChild(chips);

    const controls = el('div', 'disc-controls-row');
    const inp = el('input', 'gen-arg-input');
    inp.id = 'discTopicInput';
    inp.placeholder = 'Enter an open scientific research question over OrganDBHub (529,205 rows)...';
    inp.addEventListener('keydown', (ev) => {
      if (ev.key === 'Enter') runDiscoveryMission();
    });
    controls.appendChild(inp);

    const roundsSel = el('select', 'disc-select');
    roundsSel.id = 'discRoundsSel';
    roundsSel.title = 'Discovery rounds (Round 2 steers automatically on Round 1 residuals/confounds)';
    const opt2 = el('option', '', '2 Rounds (Adaptive)');
    opt2.value = '2';
    opt2.selected = true;
    const opt1 = el('option', '', '1 Round (Fast)');
    opt1.value = '1';
    roundsSel.appendChild(opt2);
    roundsSel.appendChild(opt1);
    controls.appendChild(roundsSel);

    const modeSel = el('select', 'disc-select');
    modeSel.id = 'discModeSel';
    modeSel.title = 'Live Qwen4 Adversarial LLM or instant pure-CPU deterministic screen';
    const mLlm = el('option', '', 'Live Qwen4 + Organ 16');
    mLlm.value = 'llm';
    mLlm.selected = true;
    const mCpu = el('option', '', 'Pure CPU Screen (0 MB GPU)');
    mCpu.value = 'cpu';
    modeSel.appendChild(mLlm);
    modeSel.appendChild(mCpu);
    controls.appendChild(modeSel);

    const runBtn = el('button', 'primary-btn', 'Launch Discovery');
    runBtn.id = 'btnRunDiscovery';
    runBtn.type = 'button';
    runBtn.addEventListener('click', () => runDiscoveryMission());
    controls.appendChild(runBtn);
    mount.appendChild(controls);

    const banner = el('div', 'disc-status-banner', '');
    banner.id = 'discStatusBanner';
    mount.appendChild(banner);

    const filterBar = el('div', 'disc-filter-bar');
    [
      { id: 'all', label: 'All Runs' },
      { id: 'survived', label: 'Has Survivors' },
      { id: 'falsified', label: 'Has Falsifications' },
    ].forEach((f) => {
      const fb = el('button', 'disc-filter-btn' + (state.filter === f.id ? ' active' : ''), f.label);
      fb.type = 'button';
      fb.dataset.filter = f.id;
      fb.addEventListener('click', () => {
        state.filter = f.id;
        filterBar.querySelectorAll('.disc-filter-btn').forEach((b) => {
          b.classList.toggle('active', b.dataset.filter === state.filter);
        });
        renderNotebook();
      });
      filterBar.appendChild(fb);
    });
    mount.appendChild(filterBar);

    const feed = el('div', 'disc-feed');
    feed.id = 'discNotebookFeed';
    feed.appendChild(el('div', 'empty-note', 'Loading hash-chained discovery_notebook.jsonl...'));
    mount.appendChild(feed);
  }

  function setStatus(msg, isErr) {
    const b = document.getElementById('discStatusBanner');
    if (!b) return;
    b.textContent = msg || '';
    b.style.color = isErr ? '#fb7185' : '#93c5fd';
  }

  function renderStats() {
    const strip = document.getElementById('discStatsStrip');
    if (!strip || !state.notebook) return;
    const nb = state.notebook;
    const refreshBtn = strip.querySelector('button');
    strip.replaceChildren();
    strip.appendChild(makePill(nb.chain_valid ? 'CHAIN VERIFIED' : 'CHAIN ALERT', nb.chain_valid ? 'GREEN' : 'RED'));
    strip.appendChild(makePill('TIP ' + (nb.tip_sha16 || 'GENESIS'), 'MUTED'));
    strip.appendChild(makePill((nb.total_runs || 0) + ' Runs', 'ORGAN'));
    strip.appendChild(makePill((nb.total_survived || 0) + ' Survived', 'GREEN'));
    strip.appendChild(makePill((nb.total_falsified || 0) + ' Falsified', 'MUTED'));
    if (refreshBtn) strip.appendChild(refreshBtn);
  }

  function renderNotebook() {
    const feed = document.getElementById('discNotebookFeed');
    if (!feed) return;
    renderStats();
    const entries = (state.notebook && Array.isArray(state.notebook.entries)) ? state.notebook.entries : [];
    const filtered = entries.filter((e) => {
      if (state.filter === 'survived') return Number(e.survived_count || 0) > 0;
      if (state.filter === 'falsified') return Number(e.falsified_count || 0) > 0;
      return true;
    });

    feed.replaceChildren();
    if (!filtered.length) {
      feed.appendChild(el('div', 'empty-note', 'No sealed discovery runs match this filter yet. Launch a mission above or type /discover in Chat.'));
      return;
    }

    filtered.forEach((entry) => {
      const card = el('div', 'disc-run-card');

      const top = el('div', 'disc-run-top');
      const left = el('div');
      left.appendChild(el('div', 'disc-run-title', entry.topic || entry.discovery_id || 'Discovery Run'));
      const metaText =
        (entry.discovery_id || '') +
        ' | SHA:' + (entry.entry_sha16 || entry.proof_sha16 || '') +
        ' | Rounds: ' + (entry.round_count || 1) +
        ' | SQL: ' + (entry.sql_queries_ok || 0) + ' (' + (entry.total_rows_mined || 0) + ' rows)' +
        ' | ' + (entry.elapsed_ms || 0) + ' ms';
      left.appendChild(el('div', 'disc-run-meta', metaText));
      top.appendChild(left);

      const right = el('div', 'disc-stats-strip');
      if (entry.proposer_falsifier_separated) {
        right.appendChild(makePill('PROPOSER != HOSTILE', 'ORGAN'));
      }
      if (entry.injected_rows_verified) {
        right.appendChild(makePill('INJECTED ROWS', 'SPEED'));
      }
      right.appendChild(makePill((entry.survived_count || 0) + ' Survived', Number(entry.survived_count || 0) > 0 ? 'GREEN' : 'MUTED'));
      right.appendChild(makePill((entry.falsified_count || 0) + ' Falsified', 'MUTED'));

      const promBtn = el('button', 'ghost-btn', 'Promote Survivors -> RAG');
      promBtn.type = 'button';
      promBtn.disabled = Number(entry.survived_count || 0) <= 0;
      promBtn.addEventListener('click', () => promoteEntry(entry.discovery_id, promBtn));
      right.appendChild(promBtn);
      top.appendChild(right);
      card.appendChild(top);

      if (Array.isArray(entry.confounds_caught) && entry.confounds_caught.length > 0) {
        const cb = el('div', 'disc-confound-box', 'Confounds Caught: ' + entry.confounds_caught.join(' | '));
        card.appendChild(cb);
      }

      if (Array.isArray(entry.sql_receipts) && entry.sql_receipts.length > 0) {
        const sqlDet = el('details', 'disc-details');
        sqlDet.appendChild(el('summary', '', 'Inspect Organ 123 Read-Only SQL (' + entry.sql_receipts.length + ' query/queries)'));
        const sqlText = entry.sql_receipts
          .map((q) => '[R' + (q.round || 1) + ' ' + (q.label || 'sql') + ' | ' + (q.authored_by || '') + ' | ' + (q.row_count || 0) + ' rows | SHA:' + (q.proof_sha16 || '') + ']\n' + (q.sql || ''))
          .join('\n\n');
        sqlDet.appendChild(el('pre', 'disc-code-pre', sqlText));
        card.appendChild(sqlDet);
      }

      const hList = el('div', 'disc-hyp-list');
      (entry.hypotheses || []).forEach((h) => {
        const hc = el('div', 'disc-hyp-card ' + (h.survived ? 'survived' : 'falsified'));
        const hh = el('div', 'disc-hyp-head');
        hh.appendChild(el('strong', '', 'R' + (h.round || 1) + ':' + (h.id || 'H') + ' ' + (h.title || '')));
        const tagBox = el('div', 'disc-stats-strip');
        tagBox.appendChild(makePill(h.verdict || (h.survived ? 'SURVIVED' : 'FALSIFIED'), h.survived ? 'GREEN' : 'RED'));
        (h.epistemic_tags || []).slice(0, 2).forEach((tg) => tagBox.appendChild(makePill(tg, 'MUTED')));
        if (h.script_sha16) tagBox.appendChild(makePill('O16:' + h.script_sha16, 'MUTED'));
        hh.appendChild(tagBox);
        hc.appendChild(hh);

        hc.appendChild(el('div', 'disc-hyp-claim', h.claim || ''));
        const detLine = (h.sandbox_result && h.sandbox_result.detail) ? ('Hostile Sandbox: ' + h.sandbox_result.detail) : '';
        if (detLine) hc.appendChild(el('div', 'disc-hyp-detail', detLine));
        if (Array.isArray(h.kill_reasons) && h.kill_reasons.length > 0) {
          hc.appendChild(el('div', 'disc-hyp-detail', 'Kill Reasons: ' + h.kill_reasons.join('; ')));
        }
        if (h.wet_lab_or_hardware_caveat) {
          hc.appendChild(el('div', 'disc-hyp-detail', 'Epistemic Caveat: ' + h.wet_lab_or_hardware_caveat));
        }

        if (h.kill_script || h.sandbox_stdout) {
          const kDet = el('details', 'disc-details');
          kDet.appendChild(el('summary', '', 'Inspect Hostile Organ 16 Script & Stdout'));
          const bodyTxt = (h.kill_script ? ('# Hostile Kill-Test Script\n' + h.kill_script + '\n\n') : '') + '# Organ 16 Stdout\n' + (h.sandbox_stdout || '(none)');
          kDet.appendChild(el('pre', 'disc-code-pre', bodyTxt));
          hc.appendChild(kDet);
        }
        hList.appendChild(hc);
      });
      card.appendChild(hList);
      feed.appendChild(card);
    });
  }

  async function loadNotebook() {
    try {
      const resp = await fetch('/api/agents/discover/notebook?limit=15');
      if (!resp.ok) throw new Error('HTTP ' + resp.status);
      state.notebook = await resp.json();
      renderNotebook();
    } catch (err) {
      setStatus('Notebook load deferred: ' + String(err && err.message ? err.message : err), true);
    }
  }

  async function runDiscoveryMission() {
    if (state.running) return;
    const inp = document.getElementById('discTopicInput');
    const rSel = document.getElementById('discRoundsSel');
    const mSel = document.getElementById('discModeSel');
    const btn = document.getElementById('btnRunDiscovery');
    const topic = (inp && inp.value.trim()) || PRESETS[0].topic;
    const maxRounds = rSel ? parseInt(rSel.value, 10) : 2;
    const useLlm = !mSel || mSel.value === 'llm';

    state.running = true;
    if (btn) btn.disabled = true;
    setStatus('Running Stage-0 Peek -> Organ 123 SQL -> Proposer -> Hostile Organ 16 Kill-Tests (' + maxRounds + ' round cap)...', false);

    try {
      const resp = await fetch('/api/agents/discover/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ topic: topic, max_queries: 2, max_rounds: maxRounds, use_llm: useLlm, record: true }),
      });
      const data = await resp.json();
      if (!resp.ok || !data.ok) {
        setStatus('Discovery error: ' + (data.error || 'HTTP ' + resp.status), true);
      } else {
        setStatus(
          'Sealed ' + data.discovery_id + ' (' + (data.round_count || 1) + ' round(s), ' +
          (data.survived_count || 0) + ' survived, ' + (data.falsified_count || 0) + ' falsified, SHA:' + (data.proof_sha16 || '') + ')',
          false
        );
        await loadNotebook();
      }
    } catch (err) {
      setStatus('Discovery request failed: ' + String(err && err.message ? err.message : err), true);
    } finally {
      state.running = false;
      if (btn) btn.disabled = false;
    }
  }

  async function promoteEntry(discoveryId, btn) {
    if (!discoveryId) return;
    if (btn) btn.disabled = true;
    setStatus('Promoting verified survivors from ' + discoveryId + ' into Organ 65 Hybrid RAG...', false);
    try {
      const resp = await fetch('/api/agents/discover/promote', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ discovery_id: discoveryId }),
      });
      const data = await resp.json();
      if (!resp.ok || !data.ok) {
        setStatus('Promotion blocked: ' + (data.error || 'HTTP ' + resp.status), true);
        if (btn) btn.disabled = false;
      } else {
        setStatus('Promoted ' + data.promoted + ' surviving hypothesis/hypotheses (' + (data.promoted_hypotheses || []).join(', ') + ') cleanly into Organ 65 RAG.', false);
        if (btn) btn.textContent = 'Promoted (' + data.promoted + ')';
      }
    } catch (err) {
      setStatus('Promotion failed: ' + String(err && err.message ? err.message : err), true);
      if (btn) btn.disabled = false;
    }
  }

  function boot() {
    const mount = document.getElementById('discoveryLabPanel');
    if (!mount) return;
    buildShell(mount);
    loadNotebook();
    window.SymbioteDiscoveryLab = {
      refresh: loadNotebook,
      run: runDiscoveryMission,
    };
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
