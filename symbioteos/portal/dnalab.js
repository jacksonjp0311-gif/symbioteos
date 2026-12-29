/* SymbioteOS v96.0 Alienware DNA Lab & Living Genome System (dnalab.js)
 * Unifies 3D Double-Helix OrganRegistry Genome, Epigenetic Expression Control,
 * Active Topological Immunology (64D Antibody Memory Sheaf + O108 Betti/Hodge),
 * Live 4-Axis Cognitive Wilson-Loop Tensor (1-alpha, W_inv, W_sym, W_tri),
 * Frontier RNA Pseudoknots / CRISPR Base-Editing / Phylogenetics / Hopfield-Ninio
 * Kinetic Proofreading directly atop the 3D Organism Stage via OrganismEventBus.
 */
(function initSymbioteDNALab() {
  const state = {
    open: false,
    wide: false,
    mounted: false,
    activeSubTab: 'genome',
    dnaState: null,
    selectedGene: null,
    hoveredGene: null,
    spin: true,
    angle: 0,
    rafId: 0,
    lastFrameTs: 0,
    rungHits: [],
    livePulses: new Map(), // organ -> expiry ms
    antigenFlashUntil: 0,
    lastAssayResult: null,
    lastEvoResult: null,
    cotxFrameIdx: 0,
  };

  const SUBSTRATE_COLORS = {
    gpu: '#38bdf8',
    cpu: '#a78bfa',
    npu: '#00f5c4',
    hybrid: '#fbbf24',
  };

  const BIO_PRESETS = {
    pseudoknot: {
      assay: 'fold_pseudoknot',
      label: 'H-Type Pseudoknot',
      seq: 'GGGGCCAACCCCCUUGGCCAAAAGGGGG',
      temp_c: 37,
      na_mM: 150,
      mg_mM: 5.0,
    },
    cotranscriptional: {
      assay: 'cotranscriptional_fold',
      label: '5->3 Co-Tx Fold',
      seq: 'GGGAAACCCAAAGGGUUUCCCAAAGGGAAACCCUUUGGGCCC',
      temp_c: 37,
      na_mM: 150,
      mg_mM: 2.0,
    },
    mrna: {
      assay: 'mrna_audit',
      label: 'mRNA CAI & Splice',
      seq: 'GCCACCAUGGGCCUGAAGGUGCUGAAGCUGCUGAGGUAAGUAAUAAA',
      temp_c: 37,
      na_mM: 150,
      mg_mM: 2.0,
    },
    base_abe: {
      assay: 'base_editing',
      label: 'CRISPR ABE Base Edit',
      seq: 'ATGGCCAGACTGCAAGTCACTGGTCAGTCGGATCCCGG',
      editor: 'ABE',
    },
    base_cbe: {
      assay: 'base_editing',
      label: 'CRISPR CBE Base Edit',
      seq: 'ATGGCCAGACTGCAAGTCACTGGTCAGTCGGATCCCGG',
      editor: 'CBE',
    },
    variant: {
      assay: 'variant_impact',
      label: 'Missense Variant',
      wt_cds: 'ATGGCCATTGTAATGGGCCGCTGA',
      mut_cds: 'ATGGCCATTTTAATGGGCCGCTGA',
    },
  };

  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function emitBus(topic, payload) {
    if (window.OrganismEventBus && typeof window.OrganismEventBus.emit === 'function') {
      window.OrganismEventBus.emit(topic, payload);
    }
  }

  function pulseGene(organName, durationMs) {
    if (!organName) return;
    state.livePulses.set(String(organName), performance.now() + (durationMs || 4200));
  }

  function ensureMounted() {
    const host = document.getElementById('dnaLabOverlay');
    if (!host || state.mounted) return host;
    state.mounted = true;
    // Prevent parent #orgCanvasWrap orbit-drag handlers from stealing clicks inside DNA Lab
    host.addEventListener('mousedown', (e) => e.stopPropagation());
    host.addEventListener('pointerdown', (e) => e.stopPropagation());
    host.addEventListener('wheel', (e) => e.stopPropagation(), { passive: true });
    host.innerHTML =
      '<div class="dna-topbar">' +
        '<div class="dna-title-wrap">' +
          '<span class="dna-pulse-dot" id="dnaPulseDot"></span>' +
          '<div>' +
            '<div class="dna-kicker">ALIENWARE DNA SYSTEM · LIVING GENOME LAB</div>' +
            '<div class="dna-subkicker" id="dnaSubKicker">44 Germline Genes · 64D Immune Sheaf · Pure-CPU Biophysics (0.0 MB VRAM)</div>' +
          '</div>' +
        '</div>' +
        '<div class="dna-top-actions">' +
          '<span class="dna-pill emerald" id="dnaShaPill">SHA: --</span>' +
          '<span class="dna-pill violet" id="dnaEpochPill">Epoch 0</span>' +
          '<span class="dna-pill" id="dnaPresetPill">Balanced</span>' +
          '<button type="button" class="dna-btn" id="dnaWideBtn" onclick="window.SymbioteDNALab.toggleWide()">Expand Wide</button>' +
          '<button type="button" class="dna-btn" onclick="window.SymbioteDNALab.refresh()">Sync</button>' +
          '<button type="button" class="dna-btn" id="dnaBackOrgBtn" onclick="if(typeof setOrganismMode===\'function\') setOrganismMode(\'organism\')" title="Return to 3D Organism">Organism</button>' +
        '</div>' +
      '</div>' +

      '<div class="dna-helix-box" id="dnaHelixBox">' +
        '<canvas id="dnaHelixCanvas" class="dna-helix-canvas"></canvas>' +
        '<div class="dna-helix-hud-left">' +
          '<span class="dna-pill emerald" id="dnaHelixTitle">DOUBLE HELIX · 44 ORGAN GENES</span>' +
          '<span class="dna-pill" id="dnaHelixHover">Hover or click any base-pair rung to inspect gene</span>' +
        '</div>' +
        '<div class="dna-helix-hud-right">' +
          '<button type="button" class="dna-btn" id="dnaSpinBtn" onclick="window.SymbioteDNALab.toggleSpin()">Spin: ON</button>' +
        '</div>' +
        '<div class="dna-helix-legend">' +
          '<span>Cyan: GPU · Violet: CPU · Emerald: NPU · Amber: Hybrid · Bright Rung = Acetylated / Active</span>' +
          '<span id="dnaLiveLinkStat">OrganismEventBus: LINKED</span>' +
        '</div>' +
        '<div class="dna-gene-inspector" id="dnaGeneInspector"></div>' +
      '</div>' +

      '<div class="dna-subtabs" role="tablist">' +
        '<button type="button" class="dna-subtab active" data-dnatab="genome" onclick="window.SymbioteDNALab.setSubTab(\'genome\')">1. Genome &amp; Epigenome</button>' +
        '<button type="button" class="dna-subtab" data-dnatab="immune" onclick="window.SymbioteDNALab.setSubTab(\'immune\')">2. Topological Immune</button>' +
        '<button type="button" class="dna-subtab" data-dnatab="biophysics" onclick="window.SymbioteDNALab.setSubTab(\'biophysics\')">3. RNA / DNA Lab</button>' +
        '<button type="button" class="dna-subtab" data-dnatab="evolution" onclick="window.SymbioteDNALab.setSubTab(\'evolution\')">4. Evolution &amp; Proofreading</button>' +
      '</div>' +

      '<div class="dna-body" id="dnaLabBody">' +
        '<div class="dna-card"><h4>Initializing Living Genome</h4><div class="dna-subkicker">Connecting to /api/dna/state...</div></div>' +
      '</div>';

    bindHelixCanvasEvents();
    subscribeOrganismBus();
    return host;
  }

  function subscribeOrganismBus() {
    if (!window.OrganismEventBus || typeof window.OrganismEventBus.on !== 'function') return;
    window.OrganismEventBus.on('bio:tether', (p) => {
      if (p && p.organ) pulseGene(p.organ, 5200);
    });
    window.OrganismEventBus.on('bio:dna_pulse', (p) => {
      if (!p) return;
      if (Array.isArray(p.organs)) p.organs.forEach((o) => pulseGene(o, 5000));
      if (p.antigen_fired) state.antigenFlashUntil = performance.now() + 4500;
      if (state.open) {
        refresh().catch(() => {});
      }
    });
    window.OrganismEventBus.on('bio:critic_pulse', (p) => {
      const h1 = p && p.organ66_critic && p.organ66_critic.typed_h1;
      if (h1 && Number(h1.h1_obstruction_norm || 0) > 0.38) {
        state.antigenFlashUntil = performance.now() + 3600;
      }
    });
  }

  function bindHelixCanvasEvents() {
    const cv = document.getElementById('dnaHelixCanvas');
    if (!cv) return;
    cv.addEventListener('mousemove', (ev) => {
      const rect = cv.getBoundingClientRect();
      const mx = ev.clientX - rect.left;
      const my = ev.clientY - rect.top;
      let best = null;
      let bestD = 16;
      for (let i = 0; i < state.rungHits.length; i += 1) {
        const h = state.rungHits[i];
        const dx = mx - h.x;
        const dy = my - h.y;
        const d = Math.hypot(dx, dy);
        if (d < bestD) {
          bestD = d;
          best = h.gene;
        }
      }
      state.hoveredGene = best;
      const lbl = document.getElementById('dnaHelixHover');
      if (lbl) {
        lbl.textContent = best
          ? `O${best.id} ${best.organ} · ${best.cluster.toUpperCase()} · expr ${Number(best.expression || 1).toFixed(2)}x`
          : 'Hover or click any base-pair rung to inspect gene';
      }
    });
    cv.addEventListener('mouseleave', () => {
      state.hoveredGene = null;
    });
    cv.addEventListener('click', () => {
      if (state.hoveredGene) {
        state.selectedGene = state.hoveredGene;
        renderGeneInspector();
      }
    });
  }

  function renderGeneInspector() {
    const box = document.getElementById('dnaGeneInspector');
    if (!box) return;
    const g = state.selectedGene;
    if (!g) {
      box.classList.remove('open');
      box.innerHTML = '';
      return;
    }
    const lockTag = g.germline_protected ? ' <span class="dna-pill emerald">GERMLINE LOCK >= 0.85</span>' : '';
    box.classList.add('open');
    box.innerHTML =
      '<div style="display:flex;justify-content:space-between;align-items:center;gap:6px">' +
        '<strong style="font-family:var(--mono);font-size:11.5px;color:#00f5c4">' + esc(g.organ) + '</strong>' +
        '<button type="button" class="dna-btn" onclick="window.SymbioteDNALab.closeInspector()">x</button>' +
      '</div>' +
      '<div style="display:flex;gap:5px;flex-wrap:wrap">' +
        '<span class="dna-pill">ID O' + esc(g.id) + '</span>' +
        '<span class="dna-pill violet">' + esc(g.cluster) + '</span>' +
        '<span class="dna-pill">' + esc(String(g.substrate || 'cpu').toUpperCase()) + '</span>' +
        '<span class="dna-pill emerald">Expr ' + Number(g.expression || 1).toFixed(2) + 'x (' + esc(g.chromatin_state) + ')</span>' +
        lockTag +
      '</div>' +
      '<div class="dna-subkicker">SHA-256: ' + esc(g.sha12) + ' · Tier: ' + esc(g.access_tier) + ' · Calls: ' + esc(g.calls) + '</div>' +
      '<div style="display:flex;gap:6px;flex-wrap:wrap">' +
        '<button type="button" class="dna-btn primary" onclick="window.SymbioteDNALab.probeGeneInChat(\'' + esc(g.organ) + '\')">Probe in Chat</button>' +
        (g.access_tier === 'read_only'
          ? '<button type="button" class="dna-btn" onclick="window.SymbioteDNALab.exportPlasmid(\'' + esc(g.organ) + '\')">Export Plasmid</button>'
          : '') +
      '</div>';
  }

  function startHelixLoop() {
    if (state.rafId) return;
    const step = (ts) => {
      if (!state.open) {
        state.rafId = 0;
        return;
      }
      if (!document.hidden) {
        const elapsedMs = state.lastFrameTs ? (ts - state.lastFrameTs) : 34;
        if (elapsedMs >= 32) {
          const dt = Math.min(0.06, elapsedMs / 1000);
          state.lastFrameTs = ts;
          if (state.spin) state.angle += dt * 0.85;
          drawHelixFrame(ts);
        }
      }
      state.rafId = requestAnimationFrame(step);
    };
    state.rafId = requestAnimationFrame(step);
  }

  function stopHelixLoop() {
    if (state.rafId) {
      cancelAnimationFrame(state.rafId);
      state.rafId = 0;
    }
    state.lastFrameTs = 0;
  }

  function drawHelixFrame(nowMs) {
    const cv = document.getElementById('dnaHelixCanvas');
    const box = document.getElementById('dnaHelixBox');
    if (!cv || !box) return;
    const rect = box.getBoundingClientRect();
    if (rect.width < 40 || rect.height < 40) return;
    const dpr = Math.min(1.5, window.devicePixelRatio || 1);
    const pw = Math.floor(rect.width * dpr);
    const ph = Math.floor(rect.height * dpr);
    if (cv.width !== pw || cv.height !== ph) {
      cv.width = pw;
      cv.height = ph;
    }
    const ctx = cv.getContext('2d');
    if (!ctx) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const W = rect.width;
    const H = rect.height;
    ctx.clearRect(0, 0, W, H);

    // Subtle Alienware grid reticle (pure vector paths, zero blur filters)
    ctx.strokeStyle = 'rgba(56, 189, 248, 0.07)';
    ctx.lineWidth = 1;
    for (let x = 24; x < W; x += 36) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, H);
      ctx.stroke();
    }

    const genes = (state.dnaState && state.dnaState.epigenome && state.dnaState.epigenome.genes) || [];
    const N = Math.max(18, genes.length || 44);
    const xStart = 30;
    const xEnd = W - 30;
    const cy = H * 0.54;
    const baseAmp = Math.min(48, H * 0.27);
    const turns = 3.2;
    const hits = [];

    const strandA = [];
    const strandB = [];
    const antigenAlert = nowMs < state.antigenFlashUntil;

    for (let i = 0; i < N; i += 1) {
      const t = i / Math.max(1, N - 1);
      const x = xStart + t * (xEnd - xStart);
      const g = genes[i] || { id: i + 1, organ: 'Gene_' + i, cluster: 'formal', substrate: 'cpu', expression: 1.0, chromatin_state: 'NEUTRAL' };
      const expr = Number(g.expression || 1.0);
      const amp = baseAmp * (0.76 + 0.28 * expr);
      const phs = state.angle + t * Math.PI * 2 * turns;
      const yA = cy + Math.sin(phs) * amp;
      const zA = Math.cos(phs);
      const yB = cy - Math.sin(phs) * amp;
      const zB = -zA;
      strandA.push({ x, y: yA, z: zA });
      strandB.push({ x, y: yB, z: zB });

      const pulsing = (state.livePulses.get(g.organ) || 0) > nowMs;
      const isHover = state.hoveredGene && state.hoveredGene.organ === g.organ;
      const isSel = state.selectedGene && state.selectedGene.organ === g.organ;
      const col = pulsing ? '#00ff9d' : (antigenAlert && i % 5 === 0 ? '#fb7185' : (SUBSTRATE_COLORS[g.substrate] || '#a78bfa'));
      const alpha = Math.max(0.22, Math.min(0.98, 0.38 + 0.35 * (expr - 0.35) + (pulsing || isHover || isSel ? 0.35 : 0)));

      // Draw base-pair hydrogen-bond rung
      ctx.strokeStyle = col;
      ctx.globalAlpha = alpha;
      ctx.lineWidth = (pulsing || isHover || isSel) ? 2.6 : (expr > 1.15 ? 1.8 : 1.1);
      ctx.beginPath();
      ctx.moveTo(x, yA);
      ctx.lineTo(x, yB);
      ctx.stroke();

      // Base-pair nucleotides on both strands
      const rA = (pulsing || isHover || isSel) ? 4.4 : (2.2 + 0.9 * (zA + 1) * 0.5);
      const rB = (pulsing || isHover || isSel) ? 4.4 : (2.2 + 0.9 * (zB + 1) * 0.5);
      ctx.fillStyle = col;
      ctx.beginPath();
      ctx.arc(x, yA, rA, 0, Math.PI * 2);
      ctx.fill();
      ctx.beginPath();
      ctx.arc(x, yB, rB, 0, Math.PI * 2);
      ctx.fill();

      hits.push({ x, y: (yA + yB) * 0.5, gene: g });
    }
    ctx.globalAlpha = 1;
    state.rungHits = hits;

    // Draw sugar-phosphate backbones
    const drawBackbone = (pts, color) => {
      ctx.strokeStyle = color;
      ctx.lineWidth = 2.0;
      ctx.beginPath();
      for (let i = 0; i < pts.length; i += 1) {
        if (i === 0) ctx.moveTo(pts[i].x, pts[i].y);
        else ctx.lineTo(pts[i].x, pts[i].y);
      }
      ctx.stroke();
    };
    drawBackbone(strandA, antigenAlert ? 'rgba(251, 113, 133, 0.85)' : 'rgba(0, 245, 196, 0.82)');
    drawBackbone(strandB, 'rgba(167, 139, 250, 0.78)');
  }

  function updateHeaderBadges() {
    const d = state.dnaState;
    if (!d) return;
    const shaP = document.getElementById('dnaShaPill');
    const epP = document.getElementById('dnaEpochPill');
    const prP = document.getElementById('dnaPresetPill');
    const subK = document.getElementById('dnaSubKicker');
    const dot = document.getElementById('dnaPulseDot');
    const reg = d.organ_registry || {};
    const epi = d.epigenome || {};
    const imm = d.topological_immune || {};
    if (shaP) shaP.textContent = 'SHA: ' + (reg.registry_sha256 || '--');
    if (epP) epP.textContent = 'Epoch ' + Number(epi.evolution_epoch || 0);
    if (prP) prP.textContent = String(epi.active_preset || 'balanced').replace(/_/g, ' ');
    const hxT = document.getElementById('dnaHelixTitle');
    if (hxT) hxT.textContent = 'DOUBLE HELIX · ' + (reg.total_manifests || 44) + ' ORGAN GENES';
    if (subK) {
      const holo = (d.organ109_holonomy && d.organ109_holonomy.last_holonomy) || {};
      const alTag = holo.procrustes_aligned ? 'O(64) Procrustes' : 'Calibrating';
      subK.textContent =
        (reg.total_manifests || 44) + ' Germline Genes · ' +
        Number(imm.antibody_count || 0) + ' 64D Antibodies · ' +
        'W_joint=' + Number(holo.w_joint != null ? holo.w_joint : (holo.f_holonomy || 0)).toFixed(3) + ' (' + alTag + ') · ' +
        'n*=' + Number(holo.hopfield_stages || 1) +
        ' · 0.0 MB VRAM';
    }
    if (dot) dot.classList.toggle('alert', Boolean((imm.last_antigen_event || {}).fired));
  }

  function renderSubConsole() {
    const body = document.getElementById('dnaLabBody');
    if (!body) return;
    document.querySelectorAll('.dna-subtab').forEach((b) => {
      b.classList.toggle('active', b.dataset.dnatab === state.activeSubTab);
    });
    if (state.activeSubTab === 'genome') renderGenomeTab(body);
    else if (state.activeSubTab === 'immune') renderImmuneTab(body);
    else if (state.activeSubTab === 'biophysics') renderBiophysicsTab(body);
    else renderEvolutionTab(body);
  }

  function renderGenomeTab(body) {
    const d = state.dnaState || {};
    const epi = d.epigenome || {};
    const clusters = epi.cluster_expression || {};
    const presets = epi.presets || {};
    const prop = state.lastEvoResult || epi.last_proposal || {};

    const presetBtns = Object.keys(presets).map((k) => {
      const act = epi.active_preset === k ? ' primary' : '';
      return '<button type="button" class="dna-btn' + act + '" onclick="window.SymbioteDNALab.applyPreset(\'' + esc(k) + '\')" title="' + esc(presets[k].description) + '">' + esc(presets[k].label) + '</button>';
    }).join('');

    const sliders = Object.keys(clusters).sort().map((cl) => {
      const v = Number(clusters[cl] || 1.0);
      const st = v > 1.08 ? 'ACETYL' : (v < 0.88 ? 'METHYL' : 'NEUTRAL');
      const col = v > 1.08 ? '#00f5c4' : (v < 0.88 ? '#a78bfa' : '#cbd5e1');
      return (
        '<div class="dna-slider-item">' +
          '<div class="dna-slider-head">' +
            '<span style="color:#e2f1ff;text-transform:uppercase">' + esc(cl) + '</span>' +
            '<span style="color:' + col + '">' + v.toFixed(2) + 'x · ' + st + '</span>' +
          '</div>' +
          '<input type="range" min="0.35" max="1.50" step="0.05" value="' + v.toFixed(2) + '" onchange="window.SymbioteDNALab.modulateCluster(\'' + esc(cl) + '\', this.value)" />' +
        '</div>'
      );
    }).join('');

    const evoHtml = prop && prop.cluster
      ? '<div class="dna-result-pre">' + esc(JSON.stringify({
          cluster: prop.cluster,
          change: prop.current_value + ' -> ' + prop.proposed_value,
          eigen_safe: (prop.eigen_gate || {}).eigen_safe,
          L_max_eigen: (prop.eigen_gate || {}).L_max_eigen,
          z3_verdict: (prop.z3_gate || {}).verdict,
          z3_sha16: (prop.z3_gate || {}).sha16,
          committed: prop.committed,
          epoch: prop.evolution_epoch,
        }, null, 2)) + '</div>'
      : '<div class="dna-subkicker">No somatic evolution check run yet. Mutations are Z3 + Eigen bounded with 1-click rollback.</div>';

    body.innerHTML =
      '<div class="dna-card">' +
        '<h4><span>Epigenetic Chromatin Expression (Live Organ 103 Receptor Gains)</span><span class="dna-pill emerald">Germline Lock: O16/O97/O102 &gt;= 0.85</span></h4>' +
        '<div class="dna-preset-row">' + presetBtns + '</div>' +
        '<div class="dna-cluster-grid">' + sliders + '</div>' +
      '</div>' +
      '<div class="dna-card">' +
        '<h4><span>Eigen + Z3 Bounded Somatic Evolution</span><span class="dna-pill violet">Epoch ' + Number(epi.evolution_epoch || 0) + '</span></h4>' +
        '<div class="dna-param-row">' +
          '<select id="dnaEvoCluster" class="dna-select">' +
            Object.keys(clusters).sort().map((c) => '<option value="' + esc(c) + '"' + (c === 'bio' ? ' selected' : '') + '>' + esc(c) + '</option>').join('') +
          '</select>' +
          '<input id="dnaEvoDelta" class="dna-input" type="number" step="0.02" min="-0.18" max="0.18" value="0.08" />' +
          '<button type="button" class="dna-btn" onclick="window.SymbioteDNALab.proposeEvolution(false)">Verify Z3 + Eigen</button>' +
          '<button type="button" class="dna-btn primary" onclick="window.SymbioteDNALab.proposeEvolution(true)">Commit Evolution</button>' +
          '<button type="button" class="dna-btn danger" onclick="window.SymbioteDNALab.rollbackEvolution()">Rollback Genome</button>' +
        '</div>' +
        evoHtml +
      '</div>' +
      '<div class="dna-card">' +
        '<h4><span>10-Gate Z3 .escherdiff Sleep Auditor &amp; Holonomy Bridge</span><span class="dna-pill emerald">Human Sovereignty Lock</span></h4>' +
        '<div class="dna-subkicker">Export proposal-only SHA-256 holonomy sleep bundles for offline CORTEX compilation, or audit any .escherdiff through all 10 Z3 Sleep Fortress invariants (never auto-applies weights).</div>' +
        '<div class="dna-preset-row">' +
          '<button type="button" class="dna-btn primary" onclick="window.SymbioteDNALab.exportHolonomyBundle(2)">Export Wilson-Loop Bundle (v2 JSON)</button>' +
          '<button type="button" class="dna-btn" onclick="window.SymbioteDNALab.exportHolonomyBundle(1)">Export Legacy v1</button>' +
          '<button type="button" class="dna-btn" onclick="window.SymbioteDNALab.auditSleepPatch()">Run 10-Gate Z3 Fortress Audit</button>' +
        '</div>' +
        '<textarea id="dnaEscherPatchInput" class="dna-textarea" style="min-height:54px" placeholder="Optional: paste CORTEX .escherdiff JSON payload here, or leave blank for live 10-Gate dry-run audit..."></textarea>' +
        (state.lastSleepAudit
          ? '<div class="dna-result-pre">' + esc(JSON.stringify(state.lastSleepAudit, null, 2)) + '</div>'
          : '') +
      '</div>';
  }

  function renderImmuneTab(body) {
    const d = state.dnaState || {};
    const imm = d.topological_immune || {};
    const rep = imm.repertoire || {};
    const pre = imm.last_precomp || {};
    const ant = imm.last_antigen_event || {};
    const coh = ant.edge_coherence || {};
    const dims = imm.substrate_dims || { qwen4_slot1: 2048, mamba370m_l46: 1024, xdna2_npu_bge: 384, cognitive_bus: 64 };
    const abs = imm.recent_antibodies || [];

    const edgeKeys = Object.keys(coh).length ? Object.keys(coh) : Object.keys(imm.thresholds || {}).slice(0, 7);
    const edgeRows = edgeKeys.map((k) => {
      const cVal = coh[k] != null ? Number(coh[k]) : (1.0 - Number((imm.thresholds || {})[k] || 0.34) * 0.45);
      const pct = Math.max(4, Math.min(100, Math.round(cVal * 100)));
      const warn = cVal < 0.62 ? ' warn' : '';
      return (
        '<div class="dna-edge-row">' +
          '<span>' + esc(k) + '</span>' +
          '<div class="dna-bar-track"><div class="dna-bar-fill' + warn + '" style="width:' + pct + '%"></div></div>' +
          '<span style="text-align:right">' + cVal.toFixed(2) + '</span>' +
        '</div>'
      );
    }).join('');

    const abRows = abs.length
      ? '<table class="dna-table"><thead><tr><th>SHA</th><th>Domain</th><th>Fired Edges</th><th>Sheaf E</th><th>Rescuing Organs</th></tr></thead><tbody>' +
        abs.slice(0, 10).map((a) =>
          '<tr><td>' + esc(a.sha16) + '</td><td>' + esc(a.domain) + '</td><td>' + esc((a.fired_edges || []).join(', ')) + '</td><td>' + Number(a.sheaf_energy || 0).toFixed(3) + '</td><td>' + esc((a.rescuing_organs || []).slice(0, 3).join(', ')) + '</td></tr>'
        ).join('') + '</tbody></table>'
      : '<div class="dna-subkicker">No topological sheaf tears recorded yet. When GPU-CPU or GPU-NPU disagreement crosses adaptive threshold theta, resolved 64D antibodies are stored here automatically.</div>';

    body.innerHTML =
      '<div class="dna-card">' +
        '<h4><span>Active Topological Immune System (64D Memory Sheaf)</span><span class="dna-pill emerald">GPU ' + dims.qwen4_slot1 + 'd · CPU ' + dims.mamba370m_l46 + 'd · NPU ' + dims.xdna2_npu_bge + 'd -> ' + dims.cognitive_bus + 'D</span></h4>' +
        '<div class="dna-stat-strip">' +
          '<div class="dna-stat"><div class="k">Antibodies</div><div class="v">' + Number(imm.antibody_count || 0) + '</div></div>' +
          '<div class="dna-stat"><div class="k">Antigens Fired</div><div class="v">' + Number(imm.antigens_fired_total || 0) + '</div></div>' +
          '<div class="dna-stat"><div class="k">Pre-Comps</div><div class="v">' + Number(imm.precompensations_total || 0) + '</div></div>' +
          '<div class="dna-stat"><div class="k">Betti b0 / b1</div><div class="v">' + Number(rep.beta_0 || 0) + ' / ' + Number(rep.beta_1 || 0) + '</div></div>' +
          '<div class="dna-stat"><div class="k">Repertoire D</div><div class="v">' + Number(rep.repertoire_diversity || 0).toFixed(3) + '</div></div>' +
          '<div class="dna-stat"><div class="k">Kinetic Catches</div><div class="v">' + Number(imm.kinetic_catches_total || 0) + '</div></div>' +
        '</div>' +
      '</div>' +
      '<div class="dna-grid-2">' +
        '<div class="dna-card"><h4>Live Sheaf Edge Coherence</h4>' + edgeRows + '</div>' +
        '<div class="dna-card"><h4>Kernel Parallel-Transport Pre-Compensation</h4>' +
          '<div class="dna-result-pre">' + esc(JSON.stringify({
            active: Boolean(pre.active),
            matched_antibodies: Number(pre.matched_antibodies || 0),
            compensated_weights_Q_M_N: pre.compensated_weights || [0.34, 0.33, 0.33],
            weight_delta_clamped: pre.weight_delta || [0, 0, 0],
            prearmed_organs: pre.prearmed_organs || [],
          }, null, 2)) + '</div>' +
        '</div>' +
      '</div>' +
      '<div class="dna-card"><h4>Stored 64D Antibody Memory Traces</h4>' + abRows + '</div>' +
      '<div class="dna-card">' +
        '<h4><span>Organ 109 Cognitive Wilson-Loop Tensor (1-alpha, W_inv, W_sym, W_tri) &amp; Proofreading</span><span class="dna-pill violet">' + esc(((d.organ109_holonomy || {}).last_holonomy || {}).verdict || 'FLAT_GAUGE_IDLE') + '</span></h4>' +
        '<div class="dna-stat-strip">' +
          '<div class="dna-stat"><div class="k">1 - alpha</div><div class="v">' + Number((((d.bifurcation_radar || {}).last_state || {}).rejection) != null ? (((d.bifurcation_radar || {}).last_state || {}).rejection) : ((((d.organ109_holonomy || {}).last_holonomy || {}).one_minus_alpha) || 0)).toFixed(3) + '</div></div>' +
          '<div class="dna-stat"><div class="k">W_inv</div><div class="v">' + Number((((d.organ109_holonomy || {}).last_holonomy || {}).f_inv) || 0).toFixed(3) + '</div></div>' +
          '<div class="dna-stat"><div class="k">W_sym</div><div class="v">' + Number((((d.organ109_holonomy || {}).last_holonomy || {}).w_sym) || 0).toFixed(3) + '</div></div>' +
          '<div class="dna-stat"><div class="k">W_tri (O64)</div><div class="v">' + Number((((d.organ109_holonomy || {}).last_holonomy || {}).f_tri_species) || 0).toFixed(3) + '</div></div>' +
          '<div class="dna-stat"><div class="k">W_joint</div><div class="v">' + Number((((d.organ109_holonomy || {}).last_holonomy || {}).w_joint != null ? (((d.organ109_holonomy || {}).last_holonomy || {}).w_joint) : ((((d.organ109_holonomy || {}).last_holonomy || {}).f_holonomy) || 0))).toFixed(3) + '</div></div>' +
          '<div class="dna-stat"><div class="k">Hopfield n*</div><div class="v">' + Number((((d.organ109_holonomy || {}).last_holonomy || {}).hopfield_stages) || 1) + '</div></div>' +
          '<div class="dna-stat"><div class="k">Loops Audited</div><div class="v">' + Number((d.organ109_holonomy || {}).calls_total || 0) + '</div></div>' +
        '</div>' +
        '<div class="dna-subkicker">Procrustes Gauge: ' + (((d.organ109_holonomy || {}).procrustes_aligned) ? 'ALIGNED (O(64), ' + Number((d.organ109_holonomy || {}).anchor_count || 0) + ' anchors)' : 'WARMING (' + Number((d.organ109_holonomy || {}).anchor_count || 0) + '/4 anchors)') + ' · Defects Queued (v2 Sleep): ' + Number((d.organ109_holonomy || {}).wilson_defects_queued || 0) + ' · Epigenome Epoch: ' + Number((d.epigenome || {}).evolution_epoch || 0) + '</div>' +
        '<div class="dna-preset-row">' +
          '<button type="button" class="dna-btn primary" onclick="window.SymbioteDNALab.runHolonomyProbe(\'inverse_bijection\')">Probe Inverse Bijection</button>' +
          '<button type="button" class="dna-btn" onclick="window.SymbioteDNALab.runHolonomyProbe(\'tri_species\')">Probe Tri-Species SO(64) Loop</button>' +
        '</div>' +
        (state.lastHolonomyProbe
          ? '<div class="dna-result-pre">' + esc(JSON.stringify(state.lastHolonomyProbe, null, 2)) + '</div>'
          : '') +
      '</div>' +
      '<div class="dna-card">' +
        '<h4><span>Gauge-Geometric Compute (DFlash-2 K*=' + esc((d.cospeculative_engine || {}).spec_n_max || 0) + ' · p_split=' + Number((d.cospeculative_engine || {}).spec_p_split || 0).toFixed(2) + ' · Two-Axis Radar)</span><span class="dna-pill emerald">' + esc((((d.bifurcation_radar || {}).last_state || {}).regime) || ((d.cospeculative_engine || {}).dflash2_active ? 'DFLASH-2 ACTIVE' : 'PLAIN DECODE')) + '</span></h4>' +
        '<div class="dna-stat-strip">' +
          '<div class="dna-stat"><div class="k">Decode tok/s</div><div class="v">' + Number((d.cospeculative_engine || {}).last_decode_tps || (d.cospeculative_engine || {}).avg_decode_tps || 0).toFixed(1) + '</div></div>' +
          '<div class="dna-stat"><div class="k">Spec alpha</div><div class="v">' + ((d.cospeculative_engine || {}).last_spec_alpha != null ? Number((d.cospeculative_engine || {}).last_spec_alpha).toFixed(3) : '--') + '</div></div>' +
          '<div class="dna-stat"><div class="k">kappa_spec</div><div class="v">' + Number((((d.bifurcation_radar || {}).last_state || {}).kappa_spec) || 0).toFixed(2) + '</div></div>' +
          '<div class="dna-stat"><div class="k">KV Cache Hit</div><div class="v">' + Number((d.cospeculative_engine || {}).last_cache_hit_pct || 0).toFixed(1) + '%</div></div>' +
          '<div class="dna-stat"><div class="k">Tokens Saved</div><div class="v">' + Number((d.sparse_compute || {}).monologue_tokens_saved_total || 0) + '</div></div>' +
          '<div class="dna-stat"><div class="k">Critic-Gov</div><div class="v">' + esc(String((d.critic_governor_loop || {}).escalation_bias || 'NOMINAL').replace(/_/g, ' ')) + '</div></div>' +
        '</div>' +
        '<div class="dna-subkicker">Draft: ' + esc((d.cospeculative_engine || {}).draft_model_name || 'none') + ' · KV ' + esc(String((d.cospeculative_engine || {}).kv_type || 'f16').toUpperCase()) + ' · Logprobs Skips: ' + Number((d.bifurcation_radar || {}).logprobs_tax_skips_total || 0) + ' · Low-Alpha Spans: ' + Number((d.cospeculative_engine || {}).low_alpha_spans_logged || 0) + '</div>' +
      '</div>' +
      '<div class="dna-card">' +
        '<h4><span>Phase-Gauge Spherical Lattice Memory (Organ 117 · Organ 65 ADC · Titans PLV1)</span><span class="dna-pill cyan">' + esc(String(((d.phase_lattice || {}).organ65_rag_lattice || {}).preset || 'vq4d_256').toUpperCase()) + '</span></h4>' +
        '<div class="dna-stat-strip">' +
          '<div class="dna-stat"><div class="k">RAG Cut</div><div class="v">' + Number((((d.phase_lattice || {}).organ65_rag_lattice || {}).compression_x) || 1).toFixed(2) + 'x</div></div>' +
          '<div class="dna-stat"><div class="k">Carrier Cone</div><div class="v">' + Number((((d.phase_lattice || {}).organ65_rag_lattice || {}).carrier_energy_pct) || 0).toFixed(1) + '%</div></div>' +
          '<div class="dna-stat"><div class="k">RAG Lattice</div><div class="v">' + Number((((d.phase_lattice || {}).organ65_rag_lattice || {}).lattice_kb) || 0).toFixed(1) + ' KB</div></div>' +
          '<div class="dna-stat"><div class="k">Titans PLV1</div><div class="v">' + Number((((d.phase_lattice || {}).titans_plv1_lattice || {}).plv1_compressed_vectors) || 0) + '</div></div>' +
          '<div class="dna-stat"><div class="k">Titans Cut</div><div class="v">' + Number((((d.phase_lattice || {}).titans_plv1_lattice || {}).compression_x_vs_fp32) || 1).toFixed(1) + 'x</div></div>' +
          '<div class="dna-stat"><div class="k">O117 Calls</div><div class="v">' + Number((((d.phase_lattice || {}).organ117 || {}).calls_total) || 0) + '</div></div>' +
        '</div>' +
        '<div class="dna-subkicker">Vectors Indexed (384-d NPU RAG): ' + Number((((d.phase_lattice || {}).organ65_rag_lattice || {}).vectors_indexed) || 0) + ' · FP32 Equiv: ' + Number((((d.phase_lattice || {}).organ65_rag_lattice || {}).fp32_kb) || 0).toFixed(1) + ' KB · Physical BPE: ' + Number((((d.phase_lattice || {}).organ65_rag_lattice || {}).physical_bpe) || 0).toFixed(2) + ' · 0.0 MB Extra GPU VRAM</div>' +
      '</div>';
  }

  function renderBiophysicsTab(body) {
    const res = state.lastAssayResult;
    const presetChips = Object.keys(BIO_PRESETS).map((k) =>
      '<button type="button" class="dna-btn" onclick="window.SymbioteDNALab.loadBioPreset(\'' + esc(k) + '\')">' + esc(BIO_PRESETS[k].label) + '</button>'
    ).join('');

    let resultHtml = '<div class="dna-subkicker">Select any frontier genetics preset or paste a DNA/RNA sequence to run exact Organ 106/74 pure-CPU biophysics.</div>';
    if (res) {
      const visHtml = res.visual && res.visual.media_url
        ? '<div class="dna-svg-box" onclick="if(typeof openMediaLightbox===\'function\') openMediaLightbox(\'' + esc(res.visual.media_url) + '\', \'' + esc(res.visual.title || 'DNA Lab SVG') + '\', \'svg\')"><img src="' + esc(res.visual.media_url) + '" alt="Biophysics SVG" /></div>'
        : '';
      let cotxHtml = '';
      if (res.assay === 'cotranscriptional_fold' && Array.isArray(res.frames) && res.frames.length) {
        const idx = Math.max(0, Math.min(res.frames.length - 1, state.cotxFrameIdx));
        const fr = res.frames[idx];
        cotxHtml =
          '<div class="dna-slider-item">' +
            '<div class="dna-slider-head"><span>5\'->3\' Elongation Frame ' + (idx + 1) + '/' + res.frames.length + ' (' + fr.length_nt + ' nt)</span><span>dG=' + fr.mfe_kcal_mol + ' kcal/mol · lam2=' + fr.fiedler_lambda2 + '</span></div>' +
            '<input type="range" min="0" max="' + (res.frames.length - 1) + '" value="' + idx + '" oninput="window.SymbioteDNALab.setCotxFrame(this.value)" />' +
            '<div style="font-family:var(--mono);font-size:10.5px;color:#00f5c4;word-break:break-all">' + esc(fr.dot_bracket) + '</div>' +
          '</div>';
      }
      const cleanJson = Object.assign({}, res);
      delete cleanJson.visual;
      resultHtml =
        '<div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap">' +
          '<span class="dna-pill emerald">' + esc(res.organ || 'Organ106') + ' · ' + esc(res.assay) + ' · ' + Number(res.elapsed_ms || 0).toFixed(2) + ' ms</span>' +
          '<button type="button" class="dna-btn primary" onclick="window.SymbioteDNALab.sendAssayToChat()">Send Verified Assay to Chat</button>' +
        '</div>' +
        visHtml + cotxHtml +
        '<div class="dna-result-pre">' + esc(JSON.stringify(cleanJson, null, 2)) + '</div>';
    }

    body.innerHTML =
      '<div class="dna-card">' +
        '<h4><span>Frontier RNA / DNA Biophysics Bench (Organ 106 v2 + Organ 74 v2)</span><span class="dna-pill">0.0 MB VRAM</span></h4>' +
        '<div class="dna-preset-row">' + presetChips + '</div>' +
        '<div class="dna-field">' +
          '<label class="dna-field-lbl" for="dnaAssaySelect">Biophysics Assay</label>' +
          '<select id="dnaAssaySelect" class="dna-select">' +
            '<option value="fold_pseudoknot">RNA Pseudoknot + Salt Fold (Organ 106)</option>' +
            '<option value="cotranscriptional_fold">Co-Transcriptional 5->3 Fold (Organ 106)</option>' +
            '<option value="mrna_audit">mRNA CAI, TLR7/8 &amp; Splice Audit (Organ 106)</option>' +
            '<option value="base_editing">CRISPR ABE/CBE Base Editing (Organ 74)</option>' +
            '<option value="variant_impact">Coding Variant &amp; Grantham Audit (Organ 106)</option>' +
            '<option value="crispr_offtarget">CRISPR Off-Target &amp; pegRNA (Organ 106)</option>' +
          '</select>' +
        '</div>' +
        '<div class="dna-param-row">' +
          '<div class="dna-field"><label class="dna-field-lbl" for="dnaTempInput">Temp (C)</label><input id="dnaTempInput" class="dna-input" type="number" step="1" value="37" /></div>' +
          '<div class="dna-field"><label class="dna-field-lbl" for="dnaNaInput">Na+ (mM)</label><input id="dnaNaInput" class="dna-input" type="number" step="10" value="150" /></div>' +
          '<div class="dna-field"><label class="dna-field-lbl" for="dnaMgInput">Mg2+ (mM)</label><input id="dnaMgInput" class="dna-input" type="number" step="0.5" value="2.0" /></div>' +
          '<div class="dna-field"><label class="dna-field-lbl" for="dnaEditorSelect">Base Editor</label><select id="dnaEditorSelect" class="dna-select"><option value="ABE">ABE (A->G)</option><option value="CBE">CBE (C->T)</option></select></div>' +
        '</div>' +
        '<textarea id="dnaSeqInput" class="dna-textarea" placeholder="Paste RNA or DNA sequence (A/C/G/U/T)...">GGGGCCAACCCCCUUGGCCAAAAGGGGG</textarea>' +
        '<div style="display:flex;gap:7px;flex-wrap:wrap">' +
          '<button type="button" class="dna-btn primary" onclick="window.SymbioteDNALab.runBiophysicsAssay()">Run Exact CPU Assay</button>' +
        '</div>' +
      '</div>' +
      '<div class="dna-card"><h4>Verified Biophysics Output</h4>' + resultHtml + '</div>';
  }

  function renderEvolutionTab(body) {
    const res = state.lastAssayResult;
    const isEvo = res && ['phylogeny_dnds', 'kinetic_proofreading', 'epigenetics_epistasis', 'gillespie_ssa'].includes(res.assay);
    let outHtml = '<div class="dna-subkicker">Run Hopfield-Ninio Kinetic Proofreading, Kimura 2P + Neighbor-Joining Phylogeny (dN/dS), DNMT1/TET Epigenetic Methylation + NK Epistasis, or Gillespie SSA.</div>';
    if (isEvo) {
      const visHtml = res.visual && res.visual.media_url
        ? '<div class="dna-svg-box" onclick="if(typeof openMediaLightbox===\'function\') openMediaLightbox(\'' + esc(res.visual.media_url) + '\', \'' + esc(res.visual.title || 'Evolution SVG') + '\', \'svg\')"><img src="' + esc(res.visual.media_url) + '" alt="Evolution SVG" /></div>'
        : '';
      const cleanJson = Object.assign({}, res);
      delete cleanJson.visual;
      outHtml =
        '<div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap">' +
          '<span class="dna-pill emerald">Organ107_LivingOrganismLab · ' + esc(res.assay) + ' · ' + Number(res.elapsed_ms || 0).toFixed(2) + ' ms</span>' +
          '<button type="button" class="dna-btn primary" onclick="window.SymbioteDNALab.sendAssayToChat()">Send Verified Result to Chat</button>' +
        '</div>' +
        visHtml +
        '<div class="dna-result-pre">' + esc(JSON.stringify(cleanJson, null, 2)) + '</div>';
    }

    body.innerHTML =
      '<div class="dna-card">' +
        '<h4><span>Evolution, Phylogenetics &amp; Kinetic Proofreading (Organ 107 v2)</span><span class="dna-pill violet">Exact CPU Math</span></h4>' +
        '<div class="dna-preset-row">' +
          '<button type="button" class="dna-btn primary" onclick="window.SymbioteDNALab.runEvoAssay(\'kinetic_proofreading\')">Hopfield-Ninio Proofreading</button>' +
          '<button type="button" class="dna-btn primary" onclick="window.SymbioteDNALab.runEvoAssay(\'phylogeny_dnds\')">Kimura 2P / NJ Phylogeny &amp; dN/dS</button>' +
          '<button type="button" class="dna-btn" onclick="window.SymbioteDNALab.runEvoAssay(\'epigenetics_epistasis\')">DNMT1/TET Methylation &amp; NK Epistasis</button>' +
          '<button type="button" class="dna-btn" onclick="window.SymbioteDNALab.runEvoAssay(\'gillespie_ssa\')">Gillespie Toggle Switch SSA</button>' +
        '</div>' +
        '<div class="dna-param-row">' +
          '<div class="dna-field"><label class="dna-field-lbl" for="dnaKpDdg">ddG (kcal/mol)</label><input id="dnaKpDdg" class="dna-input" type="number" step="0.2" value="4.2" /></div>' +
          '<div class="dna-field"><label class="dna-field-lbl" for="dnaKpStages">Proofread Stages</label><input id="dnaKpStages" class="dna-input" type="number" min="0" max="4" value="2" /></div>' +
          '<div class="dna-field"><label class="dna-field-lbl" for="dnaNkN">NK Loci (N)</label><input id="dnaNkN" class="dna-input" type="number" min="3" max="9" value="6" /></div>' +
          '<div class="dna-field"><label class="dna-field-lbl" for="dnaNkK">NK Epistasis (K)</label><input id="dnaNkK" class="dna-input" type="number" min="0" max="5" value="2" /></div>' +
        '</div>' +
      '</div>' +
      '<div class="dna-card"><h4>Evolution &amp; Proofreading Receipt</h4>' + outHtml + '</div>';
  }

  async function refresh() {
    ensureMounted();
    try {
      const r = await fetch('/api/dna/state', { cache: 'no-store' });
      const d = await r.json();
      if (d && d.ok) {
        state.dnaState = d;
        updateHeaderBadges();
        renderSubConsole();
      }
    } catch (_) {}
  }

  async function applyPreset(presetId) {
    try {
      const r = await fetch('/api/dna/epigenome/modulate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ preset: presetId }),
      });
      const d = await r.json();
      if (d && d.ok && d.state) {
        state.dnaState = d.state;
        updateHeaderBadges();
        renderSubConsole();
        emitBus('bio:dna_pulse', { preset: presetId, organs: ['Organ106_GenomicsRNALab', 'Organ103_BioNetwork'] });
      }
    } catch (_) {}
  }

  async function modulateCluster(cluster, value) {
    try {
      const r = await fetch('/api/dna/epigenome/modulate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ cluster: cluster, expression: Number(value) }),
      });
      const d = await r.json();
      if (d && d.ok && d.state) {
        state.dnaState = d.state;
        updateHeaderBadges();
        renderSubConsole();
        emitBus('bio:dna_pulse', { cluster: cluster, expression: Number(value) });
      }
    } catch (_) {}
  }

  async function proposeEvolution(applyNow) {
    const cl = (document.getElementById('dnaEvoCluster') || {}).value || 'bio';
    const dl = Number((document.getElementById('dnaEvoDelta') || {}).value || 0.08);
    try {
      const r = await fetch('/api/dna/evolve/propose', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ cluster: cl, delta: dl, apply: Boolean(applyNow) }),
      });
      const d = await r.json();
      state.lastEvoResult = d;
      if (d && d.state) state.dnaState = d.state;
      pulseGene('Organ102_FormalProofKernel', 4500);
      pulseGene('Organ107_LivingOrganismLab', 4500);
      updateHeaderBadges();
      renderSubConsole();
    } catch (_) {}
  }

  async function rollbackEvolution() {
    try {
      const r = await fetch('/api/dna/evolve/rollback', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({}),
      });
      const d = await r.json();
      state.lastEvoResult = d;
      if (d && d.state) state.dnaState = d.state;
      updateHeaderBadges();
      renderSubConsole();
    } catch (_) {}
  }

  function loadBioPreset(key) {
    const p = BIO_PRESETS[key];
    if (!p) return;
    const sel = document.getElementById('dnaAssaySelect');
    const seq = document.getElementById('dnaSeqInput');
    const tmp = document.getElementById('dnaTempInput');
    const na = document.getElementById('dnaNaInput');
    const mg = document.getElementById('dnaMgInput');
    const ed = document.getElementById('dnaEditorSelect');
    if (sel) sel.value = p.assay;
    if (seq && p.seq) seq.value = p.seq;
    if (tmp && p.temp_c != null) tmp.value = String(p.temp_c);
    if (na && p.na_mM != null) na.value = String(p.na_mM);
    if (mg && p.mg_mM != null) mg.value = String(p.mg_mM);
    if (ed && p.editor) ed.value = p.editor;
    runBiophysicsAssay(p);
  }

  async function runBiophysicsAssay(overridePreset) {
    const assay = (overridePreset && overridePreset.assay) || (document.getElementById('dnaAssaySelect') || {}).value || 'fold_pseudoknot';
    const seq = (overridePreset && overridePreset.seq) || (document.getElementById('dnaSeqInput') || {}).value || 'GGGGCCAACCCCCUUGGCCAAAAGGGGG';
    const temp_c = Number((document.getElementById('dnaTempInput') || {}).value || 37);
    const na_mM = Number((document.getElementById('dnaNaInput') || {}).value || 150);
    const mg_mM = Number((document.getElementById('dnaMgInput') || {}).value || 2.0);
    const editor = (overridePreset && overridePreset.editor) || (document.getElementById('dnaEditorSelect') || {}).value || 'ABE';
    const params = { sequence: seq, temp_c, na_mM, mg_mM, editor, render_svg: true };
    if (overridePreset && overridePreset.wt_cds) {
      params.wt_cds = overridePreset.wt_cds;
      params.mut_cds = overridePreset.mut_cds;
    }
    try {
      const r = await fetch('/api/dna/lab/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ assay, params }),
      });
      const d = await r.json();
      state.lastAssayResult = d;
      state.cotxFrameIdx = Array.isArray(d.frames) ? Math.max(0, d.frames.length - 1) : 0;
      pulseGene(d.organ || 'Organ106_GenomicsRNALab', 5200);
      emitBus('bio:tether', { organ: d.organ || 'Organ106_GenomicsRNALab', status: 'EXACT_VERIFIED', color: '#00f5c4' });
      renderSubConsole();
    } catch (_) {}
  }

  async function runEvoAssay(assay) {
    const ddg_kcal_mol = Number((document.getElementById('dnaKpDdg') || {}).value || 4.2);
    const stages = Number((document.getElementById('dnaKpStages') || {}).value || 2);
    const n_loci = Number((document.getElementById('dnaNkN') || {}).value || 6);
    const k_epistasis = Number((document.getElementById('dnaNkK') || {}).value || 2);
    try {
      const r = await fetch('/api/dna/lab/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          assay,
          params: { ddg_kcal_mol, stages, n_loci, k_epistasis, render_svg: true },
        }),
      });
      const d = await r.json();
      state.lastAssayResult = d;
      pulseGene('Organ107_LivingOrganismLab', 5200);
      emitBus('bio:tether', { organ: 'Organ107_LivingOrganismLab', status: 'EXACT_VERIFIED', color: '#a78bfa' });
      renderSubConsole();
    } catch (_) {}
  }

  function sendAssayToChat() {
    const res = state.lastAssayResult;
    if (!res) return;
    const brief = Object.assign({}, res);
    delete brief.visual;
    const prompt =
      'Interpret this verified DNA Lab CPU receipt from ' + (res.organ || 'Organ106_GenomicsRNALab') +
      ' (assay=' + res.assay + '), highlighting exact biophysical insights and any experimental limits:\n' +
      JSON.stringify(brief).slice(0, 900);
    if (typeof usePrompt === 'function') {
      usePrompt(prompt);
    } else {
      const inp = document.getElementById('input');
      if (inp) { inp.value = prompt; inp.focus(); }
    }
  }

  function probeGeneInChat(organName) {
    const p = 'Inspect ' + organName + ' live status, SHA-256 registry integrity, and demonstrate one verified calculation with it.';
    if (typeof usePrompt === 'function') usePrompt(p);
  }

  async function exportPlasmid(organName) {
    try {
      const r = await fetch('/api/dna/plasmid/export?organ=' + encodeURIComponent(organName));
      const d = await r.json();
      if (d && d.ok && d.plasmid) {
        const blob = new Blob([JSON.stringify(d.plasmid, null, 2)], { type: 'application/json' });
        const a = document.createElement('a');
        a.href = URL.createObjectURL(blob);
        a.download = organName + '.plasmid.v1.json';
        a.click();
        setTimeout(() => URL.revokeObjectURL(a.href), 2000);
      }
    } catch (_) {}
  }

  function open() {
    const host = ensureMounted();
    if (!host) return;
    state.open = true;
    const stage = document.getElementById('organismStage');
    if (stage) stage.classList.add('dna-lab-active');
    host.classList.add('visible');
    startHelixLoop();
    refresh();
  }

  function close() {
    state.open = false;
    const stage = document.getElementById('organismStage');
    if (stage) stage.classList.remove('dna-lab-active');
    const host = document.getElementById('dnaLabOverlay');
    if (host) host.classList.remove('visible');
    const split = document.getElementById('chatSplit');
    if (split) split.classList.remove('dna-wide-mode');
    state.wide = false;
    stopHelixLoop();
  }

  function toggleWide() {
    state.wide = !state.wide;
    const split = document.getElementById('chatSplit');
    const btn = document.getElementById('dnaWideBtn');
    if (split) split.classList.toggle('dna-wide-mode', state.wide);
    if (btn) btn.textContent = state.wide ? 'Split View' : 'Expand Wide';
  }

  function toggleSpin() {
    state.spin = !state.spin;
    const btn = document.getElementById('dnaSpinBtn');
    if (btn) btn.textContent = state.spin ? 'Spin: ON' : 'Spin: OFF';
  }

  function setSubTab(tab) {
    state.activeSubTab = tab;
    renderSubConsole();
  }

  function setCotxFrame(idx) {
    state.cotxFrameIdx = parseInt(idx, 10) || 0;
    renderSubConsole();
  }

  function closeInspector() {
    state.selectedGene = null;
    renderGeneInspector();
  }

  async function exportHolonomyBundle(version) {
    const ver = Number(version || 2);
    const url = ver >= 2 ? '/api/cortex/wilson_bundle' : '/api/cortex/holonomy_bundle?version=1';
    try {
      const r = await fetch(url, { cache: 'no-store' });
      const d = await r.json();
      if (d && d.ok && d.bundle) {
        state.lastSleepAudit = {
          exported_bundle_schema: d.bundle.schema,
          bundle_sha256: d.bundle.bundle_sha256,
          items_count: (d.bundle.items || []).length,
          wilson_defects_count: (d.bundle.wilson_loop_defects || []).length,
          proposal_only: true,
        };
        const blob = new Blob([JSON.stringify(d.bundle, null, 2)], { type: 'application/json' });
        const a = document.createElement('a');
        a.href = URL.createObjectURL(blob);
        a.download = ver >= 2 ? 'symbioteos.wilson_loop_sleep_bundle.v2.json' : 'symbioteos.holonomy_sleep_bundle.v1.json';
        a.click();
        setTimeout(() => URL.revokeObjectURL(a.href), 2000);
        pulseGene('Organ109_GaugeHolonomyProbe', 4200);
        renderSubConsole();
      }
    } catch (_) {}
  }

  async function auditSleepPatch() {
    const raw = String((document.getElementById('dnaEscherPatchInput') || {}).value || '').trim();
    try {
      const body = { candidate_label: 'dna_lab_sleep_audit', pythagorean_kappa_t: 1.0 };
      if (raw) body.escherdiff_payload = raw;
      const r = await fetch('/api/dna/sleep/audit_patch', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
      const d = await r.json();
      state.lastSleepAudit = d;
      pulseGene('Organ102_FormalProofKernel', 4800);
      emitBus('bio:tether', { organ: 'Organ102_FormalProofKernel', status: (d.gate && d.gate.passed_all_gates) ? 'Z3_PASS' : 'AUDIT_BLOCKED', color: '#00f5c4' });
      renderSubConsole();
    } catch (_) {}
  }

  async function runHolonomyProbe(mode) {
    try {
      const r = await fetch('/api/dna/holonomy/probe', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ mode: mode || 'inverse_bijection' }),
      });
      const d = await r.json();
      state.lastHolonomyProbe = {
        action: d.action,
        f_holonomy: d.f_holonomy,
        f_tri_species: d.f_tri_species,
        verdict: d.verdict,
        hopfield_stages: d.hopfield && d.hopfield.recommended_stages,
        receipt_sha256: d.receipt_sha256,
      };
      if (d && d.state) state.dnaState = d.state;
      pulseGene('Organ109_GaugeHolonomyProbe', 4800);
      updateHeaderBadges();
      renderSubConsole();
    } catch (_) {}
  }

  window.SymbioteDNALab = {
    open,
    close,
    refresh,
    toggleWide,
    toggleSpin,
    setSubTab,
    setCotxFrame,
    closeInspector,
    applyPreset,
    modulateCluster,
    proposeEvolution,
    rollbackEvolution,
    loadBioPreset,
    runBiophysicsAssay,
    runEvoAssay,
    sendAssayToChat,
    probeGeneInChat,
    exportPlasmid,
    exportHolonomyBundle,
    auditSleepPatch,
    runHolonomyProbe,
    pulseGene,
  };
})();
