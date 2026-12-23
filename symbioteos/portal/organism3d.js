/* SymbioteOS Living Organism 3D, Cymatics, CORTEX X-Ray 3D, Token MRI & 60fps OrganismEventBus (organism3d.js) */
(function initOrganismEventBus() {
  const MAX_QUEUE = 128;
  const _queue = [];
  const _listeners = new Map();
  const _stats = { emitted: 0, drained: 0, dropped: 0, lastTopic: null, lastTs: 0 };

  function emit(topic, payload) {
    if (!topic) return false;
    _stats.emitted += 1;
    _stats.lastTopic = String(topic);
    _stats.lastTs = Date.now();
    if (_queue.length >= MAX_QUEUE) {
      _queue.shift();
      _stats.dropped += 1;
    }
    _queue.push({ topic: String(topic), payload: payload || {}, ts: _stats.lastTs });
    return true;
  }

  function on(topic, handler) {
    if (!topic || typeof handler !== 'function') return () => {};
    const key = String(topic);
    if (!_listeners.has(key)) _listeners.set(key, new Set());
    _listeners.get(key).add(handler);
    return () => off(key, handler);
  }

  function off(topic, handler) {
    const set = _listeners.get(String(topic));
    if (set) set.delete(handler);
  }

  function drainFrame(maxPerFrame) {
    const limit = Math.max(1, Number(maxPerFrame) || 24);
    let processed = 0;
    while (_queue.length > 0 && processed < limit) {
      const ev = _queue.shift();
      processed += 1;
      _stats.drained += 1;
      const direct = _listeners.get(ev.topic);
      if (direct) {
        direct.forEach((fn) => {
          try { fn(ev.payload, ev); } catch (_) {}
        });
      }
      const wild = _listeners.get('*');
      if (wild) {
        wild.forEach((fn) => {
          try { fn(ev.payload, ev); } catch (_) {}
        });
      }
    }
    return processed;
  }

  function getStats() {
    return Object.assign({}, _stats, { queued: _queue.length, topics: Array.from(_listeners.keys()) });
  }

  window.OrganismEventBus = { emit, on, off, drainFrame, getStats };
})();

/* ==================== v27.0 MICROSCOPIC LIVING ORGANELLES + TEMPORAL SHEAF + ORGAN 52 SELF-MODEL + CYMATICS ==================== */
const ORG_SATELLITES = [
  { id: 'Organ16_PythonExec', short: 'O16 Py', kind: 'math', probe: 'Use Organ16_PythonExec to compute 2**64 - 1 and verify exact prime factors.' },
  { id: 'Organ17_SAT_CSP', short: 'O17 SAT', kind: 'logic', probe: 'Alice is taller than Bob. Bob is taller than Cara. Cara is taller than Alice. Who is tallest?' },
  { id: 'Organ19_DirectedGraph', short: 'O19 Graph', kind: 'logic', probe: 'Use Organ19_DirectedGraph on edges A->B(4), A->C(2), C->B(1), B->D(5) from A to D.' },
  { id: 'Organ20_SE3Kinematics', short: 'O20 SE3', kind: 'logic', probe: 'Use Organ20_SE3Kinematics to move_forward 5, yaw_left 90, move_forward 3 and report exact pose.' },
  { id: 'Organ30_TelemetryAudit', short: 'O30 Audit', kind: 'xray', probe: 'Invoke Organ30_TelemetryAudit to audit my live telemetry consistency and Merkle chain.' },
  { id: 'Organ50_CortexXRay', short: 'O50 X-Ray', kind: 'xray', probe: 'Invoke Organ50_CortexXRay right now to run a live 48-layer Mamba SVD spectral scan and Qwen4 thin-shell MRI.' },
  { id: 'Organ51_Cymatics', short: 'O51 Cym', kind: 'xray', probe: 'Invoke Organ51_Cymatics right now to compute my live Helmholtz-Bessel Chladni standing-wave plate.' },
  { id: 'Organ52_SelfModel', short: 'O52 Self', kind: 'xray', probe: 'Invoke Organ52_SelfModel right now to report exact leave-one-out counterfactual flips, organ metabolism, and structural novelty quadrant.' },
  { id: 'Organ53_EpisodicMemory', short: 'O53 Epis', kind: 'xray', probe: 'Invoke Organ53_EpisodicMemory right now to report my persistent Merkle-chained episodic calibration history.' },
  { id: 'Organ54_ShadowInstinct', short: 'O54 Inst', kind: 'logic', probe: 'Invoke Organ54_ShadowInstinct right now to report my live online CPU shadow-distilled instinct stance and Brier learning progress.' },
  { id: 'Organ_21_ModularInverse', short: 'O21 ModInv', kind: 'math', probe: 'Use Organ_21_ModularInverse to compute the exact modular inverse of 51 modulo 43.' },
  { id: 'Organ_22_RationalAlgebra', short: 'O22 RatAlg', kind: 'math', probe: 'Use Organ_22_RationalAlgebra to simplify (7/12 + 5/18) * (9/13) exactly.' },
  { id: 'Organ_23_UnitsDimensions', short: 'O23 Units', kind: 'math', probe: 'Use Organ_23_UnitsDimensions to convert 299792.458 km/s to m/s exactly.' },
  { id: 'Organ_24_CalendarDates', short: 'O24 Date', kind: 'math', probe: 'Use Organ_24_CalendarDates to compute exact days between 2026-01-01 and 2026-12-31.' },
  { id: 'Organ_27_FinanceAmortization', short: 'O27 Fin', kind: 'math', probe: 'Use Organ_27_FinanceAmortization for a $42,500 loan at 6.4% APR over 60 months.' },
  { id: 'Organ_28_StatsBayes', short: 'O28 Bayes', kind: 'math', probe: 'Use Organ_28_StatsBayes to compute posterior probability for prior=0.05, sensitivity=0.98, false_positive=0.03.' },
  { id: 'Organ_29_LinearAlgebra', short: 'O29 LinAlg', kind: 'math', probe: 'Use Organ_29_LinearAlgebra to solve the exact linear system [[3,1],[1,4]] x = [9,14].' },
  { id: 'Organ_32_SymbolicCalc', short: 'O32 Calc', kind: 'math', probe: 'Use Organ_32_SymbolicCalc to compute the exact definite integral of 5*x^4 - 4*x^3 + 3*x^2 from 0 to 4.' },
  { id: 'Organ_33_MatrixEigen', short: 'O33 Eigen', kind: 'math', probe: 'Use Organ_33_MatrixEigen to compute the exact determinant and trace of [[4,2,1],[1,5,3],[2,1,6]].' },
  { id: 'Organ_36_RegexAudit', short: 'O36 Regex', kind: 'logic', probe: 'Use Organ_36_RegexAudit to audit the regex (a+)+$ for catastrophic backtracking.' },
  { id: 'Organ_37_BellmanFord', short: 'O37 BellF', kind: 'logic', probe: 'Use Organ_37_BellmanFord to detect negative arbitrage cycles on 0->1(2), 1->2(-4), 2->1(1).' },
  { id: 'Organ38_ChartPlotter', short: 'O38 Chart', kind: 'vis', probe: 'Use Organ38_ChartPlotter (type: hbar) to chart SymbioteOS v27 key benchmarks.' },
  { id: 'Organ39_DiagramSVG', short: 'O39 SVG', kind: 'vis', probe: 'Use Organ39_DiagramSVG (mode: architecture) to diagram SymbioteOS v27 dual-species topology.' },
  { id: 'Organ40_ImageStudio', short: 'O40 Art', kind: 'vis', probe: 'Use Organ40_ImageStudio (preset: neural_nebula, palette: biolum) to render a procedural bioluminescent nebula.' },
  { id: 'Organ41_InteractiveWidget', short: 'O41 Sim', kind: 'vis', probe: 'Use Organ41_InteractiveWidget (template: orbital_sim) to launch an interactive orbital physics widget.' },
  { id: 'Organ56_SleepConsolidation', short: 'O56 Sleep', kind: 'sleep', probe: 'Invoke Organ56_SleepConsolidation right now to report consolidation epoch, buffered salience episodes, and active harness genome.' },
  { id: 'Organ57_TrajectoryForesight', short: 'O57 L37', kind: 'foresight', probe: 'Invoke Organ57_TrajectoryForesight right now to report mid-stream dual-species trajectory alignment and Law 37 dI/dt status.' },
  { id: 'Pegasus_Monitor', short: 'PEG Mon', kind: 'agentic', probe: 'Use Pegasus_Monitor right now to inspect live CPU, RAM, Disk, and llama-server process health.' },
  { id: 'Pegasus_CodeMap', short: 'PEG Map', kind: 'agentic', probe: 'Use Pegasus_CodeMap on symbioteos/core/organ57_trajectory_foresight.py to map classes and functions.' },
  { id: 'Pegasus_ReadText', short: 'PEG Read', kind: 'agentic', probe: 'Use Pegasus_ProjectTree on symbioteos/core to list core modules.' },
  { id: 'Pegasus_ProposePatch', short: 'PEG Patch', kind: 'agentic', probe: 'Explain how Pegasus_ProposePatch enforces SHA-256 pre-image locks and human approval.' },
  { id: 'Organ58_VerifiedMissions', short: 'O58 DAG', kind: 'agentic', probe: 'Invoke Organ58_VerifiedMissions right now to report verified mission nodes and counterfactual rollbacks.' },
  { id: 'Organ59_BranchPredictor', short: 'O59 Brch', kind: 'foresight', probe: 'Invoke Organ59_BranchPredictor right now to report speculative branch hit rate, pre-warmed schemas, and Law 38 actuated temperature.' },
  { id: 'Organ60_ActiveInquiry', short: 'O60 Inq', kind: 'xray', probe: 'Invoke Organ60_ActiveInquiry right now to report my 4-axis uncertainty decomposition, asymmetric risk, and Law 39 active inquiry posture.' },
  { id: 'Organ61_DataBiasAudit', short: 'O61 Bias', kind: 'logic', probe: 'Invoke Organ61_DataBiasAudit right now to report deterministic dataset bias, Benford Law, Simpson Paradox, and unverified citation boundary audits.' },
  { id: 'Organ62_DiscoveryLab', short: 'O62 Lab', kind: 'math', probe: 'Invoke Organ62_DiscoveryLab right now on odd_spoof_gap_scan to run a sandboxed CPU discovery experiment and seal an OVIP proof brief.' },
  { id: 'Organ63_HardwareGovernor', short: 'O63 Gov', kind: 'agentic', probe: 'Invoke Organ63_HardwareGovernor right now to report live Z13 AC/DC power, active power plan, RAM/GPU watchdog, and silicon metabolism profile.' },
  { id: 'Organ64_ActivationProbe', short: 'O64 Probe', kind: 'foresight', probe: 'Invoke Organ64_ActivationProbe right now to report 56D activation-to-failure probe probabilities, N>=40 cold-start gate, and temporal AUROC validation.' },
  { id: 'Organ65_HybridRAG', short: 'O65 NPU', kind: 'sleep', probe: 'Invoke Organ65_HybridRAG right now to report AMD XDNA 2 NPU VitisAI status, local workspace Hybrid RAG index, and 3rd witness alerts.' },
];
const ORGAN_PIGMENTS = {
  math: { a: '#00ff9d', b: '#06b6d4', c: '#34d399', label: 'Exact Math' },
  logic: { a: '#fbbf24', b: '#f97316', c: '#fb7185', label: 'Graph & Logic' },
  vis: { a: '#c084fc', b: '#ec4899', c: '#818cf8', label: 'Creative Studio' },
  xray: { a: '#38bdf8', b: '#00f5c4', c: '#e0f2fe', label: 'Spectral X-Ray' },
  agentic: { a: '#38bdf8', b: '#818cf8', c: '#e0f2fe', label: 'PEGASUS Agentic' },
  sleep: { a: '#a855f7', b: '#38bdf8', c: '#e9d5ff', label: 'Safe Sleep' },
  foresight: { a: '#00f5c4', b: '#f472b6', c: '#99f6e4', label: 'Law 37 Foresight' },
  immune: { a: '#ff2e63', b: '#f43f5e', c: '#fb7185', label: 'Immune Defense' },
};
function _hexToRgb(h) {
  const s = String(h || '#00f5c4').replace('#', '');
  const n = parseInt(s.length === 3 ? s.split('').map((c) => c + c).join('') : s.slice(0, 6), 16) || 0;
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}
function _rgbToHex(r, g, b) {
  const cl = (v) => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0');
  return '#' + cl(r) + cl(g) + cl(b);
}
function _besselJ(m, x) {
  const hx = 0.5 * x, hx2 = -hx * hx;
  let fact = 1; for (let i = 2; i <= m; i++) fact *= i;
  let term = Math.pow(hx, m) / fact, sum = term;
  for (let k = 1; k < 22; k++) {
    term = term * hx2 / (k * (k + m));
    sum += term;
    if (Math.abs(term) < 1e-8) break;
  }
  return sum;
}
const BESSEL_ZEROS = {
  '0,1': 2.4048, '0,2': 5.5201, '0,3': 8.6537,
  '1,1': 3.8317, '1,2': 7.0156, '1,3': 10.1735,
  '2,1': 5.1356, '2,2': 8.4172, '2,3': 11.6198,
  '3,1': 6.3802, '3,2': 9.7610, '3,3': 13.0152,
  '4,1': 7.5883, '4,2': 11.0647, '4,3': 14.3725,
  '5,1': 8.7715, '5,2': 12.3386, '5,3': 15.7002,
  '6,1': 9.9361, '6,2': 13.5893, '6,3': 17.0038,
  '7,1': 11.0864, '7,2': 14.8213, '7,3': 18.2876,
};
const SHEAF_VERTICES_3D = [
  { key: 'Qwen4', label: 'Qwen4 k=8', lat: 0.42, lon: 0.3 },
  { key: 'Mamba', label: 'Mamba SSM', lat: -0.32, lon: 2.35 },
  { key: 'Hyperbolic', label: 'Lorentz H16', lat: 0.68, lon: 4.1 },
  { key: 'Lookahead', label: 'Lookahead O44', lat: -0.58, lon: 5.2 },
  { key: 'WireGuard', label: 'WireGuard L29', lat: 0.08, lon: 3.35 },
];
const SHEAF_EDGE_PAIRS = [
  [0, 1, 'routing_QM', 'species_agreement_QM'],
  [0, 2, 'routing_QH', 'geom_coherence_QH'],
  [1, 3, 'routing_ML', 'lookahead_coherence_ML'],
  [0, 3, 'margin_QL', 'margin_consistency_QL'],
  [1, 2, 'geom_coherence_HM', 'geom_coherence_HM'],
  [0, 4, 'integrity_QW', 'wire_integrity_QW'],
  [3, 4, 'integrity_LW', 'guard_drift_LW'],
];

const bioState = {
  theme: 'harmonic',
  mode: 'organism',
  spin: true,
  yaw: 0.35,
  pitch: 0.22,
  dragging: false,
  lastX: 0,
  lastY: 0,
  sheafEnergy: 0.12,
  sheafVerdict: 'HARMONIC_CONSENSUS',
  dominantEdge: 'none',
  sheafEdges: [],
  agreeJs: 1.0,
  ssmShift: 0.14,
  dGeo: 0.32,
  rQ: 0.65,
  rM: 0.72,
  coronaWidth: 0.08,
  law33E: 1.0,
  law33Ville: 25.0,
  law33Status: 'CALM',
  wireHijack: false,
  crossState: 'CONVERGED',
  arbiterLevel: 'L6: DUAL_SPECIES_CONFORMAL',
  activeOrgan: '',
  organPulse: {},
  firedOrgans: new Set(),
  sparks: [],
  rings: [],
  waveAgree: [],
  waveSheaf: [],
  waveLaw33: [],
  waveEntropy: [],
  waveHistory: [],
  waveLiveEnt: [],
  waveLiveTurn: null,
  lastWaveSig: '',
  waveHoverIdx: -1,
  waveSoloLane: null,
  // v25.0 Organ 50 CORTEX Live 48-Layer X-Ray & Per-Token Logprob Entropy MRI state
  cortexMri: null,
  xrayLayer: 48,
  xrayShowMpNull: true,
  xrayAutoSweep: false,
  xraySweepAccum: 0,
  tokenEntropyRing: Array(80).fill(0),
  tokenMarginRing: Array(80).fill(3.0),
  tokenForkRing: Array(80).fill(false),
  tokenTopCands: [],
  tokenLastTok: '',
  tokenLastH: 0,
  tokenLastMargin: 0,
  tokenCount: 0,
  tokenForkCount: 0,
  // v39.0 Tri-Species 3rd Orbital Ultraviolet XDNA 2 NPU Halo state
  npuDetected: false,
  npuSubstrate: 'XDNA2_STANDBY',
  npuProvider: 'VitisAIExecutionProvider',
  npuPulse: 0.25,
  npuVerdict: 'CALM',
  npuRagChunks: 0,
  npuRagFiles: 0,
  npuVoiceLevel: 0.0,
  npuVoiceBins: Array(24).fill(0),
  lastNpuSnap: null,
  lastRagSnap: null,
  lastWitnessSnap: null,
  lastWhisperSnap: null,
  awakenBloom: 1.0,
  awakenSpinBoost: 0.0,
  tokenRecentForks: [],
  tokenMriSummary: null,
  law33Mri: null,
  // v26.0 & v27.0 Ultra-smooth pigment, metabolic organelle scaling, Temporal Sheaf, Organ 52 Novelty & Interactive Inspector
  curRgbA: [0, 245, 196],
  curRgbB: [56, 189, 248],
  curRgbC: [129, 140, 248],
  overridePigment: null,
  overridePigmentDecay: 0,
  organScale: {},
  organMetabolism: {},
  h1Persistence: 0,
  persistenceRegime: 'CALM_CONTINUITY',
  structuralNovelty: 0.0,
  noveltyQuadrant: 'FAMILIAR_CERTAIN',
  seamPulses: [],
  lastHitTargets: [],
  lastEdgeHitTargets: [],
  organScreenPos: {},
  hoverKey: null,
  pointerDownX: 0,
  pointerDownY: 0,
  typingPulse: 0,
  nutrientIntake: 0,
  nutrientWithdraw: 0,
  nutrientLeanX: 0,
  nutrientLeanY: 0,
  intakeBlush: [],
  // v38.0 Living Organism v4: Organ 63 Silicon Metabolism + Organ 64 Pre-Turn Risk Aura + Bi-Directional Actuator state
  governorProfile: 'AC_TURBO',
  onAc: true,
  batteryPct: null,
  watchdogAlert: false,
  watchdogReasons: [],
  lastWatchdogRipple: 0,
  lastGovSnap: null,
  o64Regime: 'VERIFIED_CALM',
  o64AuraHue: 'cyan',
  o64Intensity: 0.12,
  o64Mode: 'SHADOW_LOGGING',
  o64N: 0,
  o64MinN: 40,
  o64Probs: {},
  o64Actions: [],
  lastO64Snap: null,
  lastDagLog: [],
  lastInquiry: null,
  lastLifecycle: null,
  cymatics: {
    cymatic_regime: 'HARMONIC_MANDALA',
    dominant_mode: [4, 2],
    modes: [{ m: 4, n: 2, amp: 0.96, phase: 0.0 }, { m: 4, n: 1, amp: 0.18, phase: 0.0 }],
    nodal_order_parameter: 0.978,
    rotational_symmetry: 0.996,
    mode_purity: 0.964,
    beat_dissonance: 0.036,
    base_freq_hz: 240.9,
  },
};

function setBioTheme(theme, stateLabel) {
  bioState.theme = theme;
  document.body.setAttribute('data-bio', theme);
  const miniMap = {
    harmonic: 'Harmonic',
    verified: 'Verified',
    sensing: 'Sensing',
    tension: 'Checking',
    immune: 'Immune Defense',
  };
  const miniTxt = document.getElementById('bioMiniText');
  const stageTxt = document.getElementById('bioStageState');
  if (miniTxt) miniTxt.textContent = miniMap[theme] || 'Harmonic';
  if (stageTxt && stateLabel) stageTxt.textContent = stateLabel;
}

function setBioPipelineStep(step) {
  const order = ['sense', 'sheaf', 'organ', 'seal'];
  const idx = order.indexOf(step);
  document.querySelectorAll('.bio-pipe-step').forEach((el) => {
    const sIdx = order.indexOf(el.dataset.pstep);
    el.classList.toggle('active', sIdx === idx);
    el.classList.toggle('done', idx >= 0 && sIdx < idx);
  });
}

function setOrganismMode(m) {
  bioState.mode = m;
  bioState.hoveredKey = null;
  const hoverTip = document.getElementById('bioHoverTip');
  if (hoverTip) hoverTip.classList.remove('show');
  document.querySelectorAll('.org-mode-btn').forEach((b) => b.classList.toggle('active', b.dataset.orgmode === m));
  const scrub = document.getElementById('xrayScrubberDock');
  const cymDock = document.getElementById('cymReadoutDock');
  const tmri = document.getElementById('tokenMriOverlay');
  const mpBtn = document.getElementById('btnMpNull');
  const chip = document.getElementById('bioAnatomyChip');
  if (scrub) scrub.classList.toggle('visible', m === 'xray3d');
  if (cymDock) cymDock.classList.toggle('visible', m === 'cymatics');
  if (tmri) tmri.classList.toggle('visible', m === 'token_mri');
  if (mpBtn) mpBtn.style.display = m === 'xray3d' ? 'inline-block' : 'none';
  if (chip) chip.style.display = 'none';
  if (m === 'xray3d') updateXrayScrubberReadout();
  if (m === 'cymatics') updateCymaticsReadout();
  if (m === 'token_mri') { renderTokenMriHud(); drawTokenMriCanvas(); }
  if (m === 'dag3d') fetchConstellation3D();
}
let constellationData = { merkle_nodes: [], latest_mission: null, total_verified_nodes: 0, total_rollbacks: 0 };
async function fetchConstellation3D() {
  try {
    const r = await fetch('/api/missions/constellation');
    const d = await r.json();
    if (d && d.ok) constellationData = d;
  } catch (_) {}
}

function updateCymaticsReadout() {
  const c = bioState.cymatics || {};
  const rLbl = document.getElementById('cymRegimeLbl');
  const mLbl = document.getElementById('cymMetricsLbl');
  const dm = Array.isArray(c.dominant_mode) ? c.dominant_mode : [4, 2];
  if (rLbl) rLbl.innerHTML = `<strong style="color:var(--bio-a)">${escHtml(String(c.cymatic_regime || 'HARMONIC_MANDALA').replace(/_/g, ' '))}</strong> · Mode (${dm[0]}, ${dm[1]}) · ${Number(c.base_freq_hz || 240.9).toFixed(1)} Hz`;
  if (mLbl) mLbl.textContent = `Order S_cym=${Number(c.nodal_order_parameter ?? 0.98).toFixed(3)} · Symmetry=${Number(c.rotational_symmetry ?? 1).toFixed(3)} · Purity=${Number(c.mode_purity ?? 0.96).toFixed(3)} · Beat=${Number(c.beat_dissonance ?? 0.04).toFixed(3)}`;
}
function toggleMpNullSphere() {
  bioState.xrayShowMpNull = !bioState.xrayShowMpNull;
  document.getElementById('btnMpNull')?.classList.toggle('active', bioState.xrayShowMpNull);
}
function setXrayLayer(val) {
  const nL = Math.max(1, Number(bioState.cortexMri?.mamba_48l?.n_layers || 49)) - 1;
  bioState.xrayLayer = Math.max(0, Math.min(nL, parseInt(val, 10) || 0));
  const sl = document.getElementById('xrayLayerSlider');
  if (sl) { sl.max = String(nL); sl.value = String(bioState.xrayLayer); }
  updateXrayScrubberReadout();
}
function toggleXraySweep() {
  bioState.xrayAutoSweep = !bioState.xrayAutoSweep;
  document.getElementById('btnXraySweep')?.classList.toggle('active', bioState.xrayAutoSweep);
}
function updateXrayScrubberReadout() {
  const lbl = document.getElementById('xrayLayerLabel');
  const stats = document.getElementById('xrayLayerStats');
  const mp = bioState.cortexMri?.mamba_48l;
  const qp = bioState.cortexMri?.qwen_shell;
  const maxL = Math.max(1, Number(mp?.n_layers || 49)) - 1;
  const k = Math.max(0, Math.min(maxL, bioState.xrayLayer));
  if (lbl) lbl.textContent = `LAYER L${k} / ${maxL}`;
  if (!stats) return;
  if (!mp || !Array.isArray(mp.norms) || !mp.norms.length) {
    stats.innerHTML = '<span>Mamba 48L SVD: send any prompt or fire Organ 50 to scan live hidden states.</span><span>Qwen4 Thin Shell: ready</span>';
    return;
  }
  const sp = mp.spectrum || {};
  const nrm = mp.norms[k] ?? 0;
  const vel = mp.velocities?.[k] ?? 0;
  const curv = mp.curvatures_deg?.[k] ?? 0;
  const sc = mp.sink_conc?.[k] ?? 0;
  const sj = mp.sink_coords?.[k] ?? 0;
  const qNorm = qp?.thin_shell_norm ?? 0;
  const q1031 = ((qp?.sink_1031_frac ?? 0) * 100).toFixed(1);
  const q1627 = ((qp?.sink_1627_frac ?? 0) * 100).toFixed(1);
  stats.innerHTML =
    `<span>L${k}: ||h||=${nrm} · vel=${vel} · curv=${curv}deg · sink j=${sj} (${(sc * 100).toFixed(1)}%)</span>` +
    `<span>SVD PR=${sp.pr ?? '--'} vs MP Null=${sp.mp_null_pr ?? '--'} (<strong>${sp.tightness_vs_mp ?? '--'}x tighter</strong>, gamma=${sp.gamma_decay ?? '--'}) · Qwen ||q||=${qNorm} (j1031:${q1031}% j1627:${q1627}%)</span>`;
}
function resetTurnTokenMRI() {
  bioState.tokenEntropyRing = Array(80).fill(0);
  bioState.tokenMarginRing = Array(80).fill(3.0);
  bioState.tokenForkRing = Array(80).fill(false);
  bioState.tokenTopCands = [];
  bioState.tokenLastTok = '';
  bioState.tokenLastH = 0;
  bioState.tokenLastMargin = 0;
  bioState.tokenCount = 0;
  bioState.tokenForkCount = 0;
  bioState.tokenRecentForks = [];
  bioState.waveLiveEnt = [];
  renderTokenMriHud();
  drawTokenMriCanvas();
}
function ingestLiveTokenMRI(step) {
  if (!step) return;
  const h = Number(step.h_bits || 0);
  const m = Number(step.margin || 0);
  const isFork = Boolean(step.is_fork);
  bioState.tokenCount += 1;
  bioState.tokenLastTok = String(step.tok || '');
  bioState.tokenLastH = h;
  bioState.tokenLastMargin = m;
  if (Array.isArray(step.top_cands)) bioState.tokenTopCands = step.top_cands;
  if (isFork) {
    bioState.tokenForkCount += 1;
    bioState.tokenRecentForks.push({ idx: step.idx || bioState.tokenCount, tok: bioState.tokenLastTok, h, m });
    if (bioState.tokenRecentForks.length > 18) bioState.tokenRecentForks.shift();
  }
  bioState.tokenEntropyRing.push(h);
  bioState.tokenEntropyRing.shift();
  bioState.tokenMarginRing.push(Math.min(5.0, m));
  bioState.tokenMarginRing.shift();
  bioState.tokenForkRing.push(isFork);
  bioState.tokenForkRing.shift();
  const normH = Math.max(0.02, Math.min(1.0, h / 2.6));
  bioState.waveLiveEnt.push(normH);
  if (bioState.waveLiveEnt.length > 48) bioState.waveLiveEnt.shift();
  if (typeof _syncWaveLegendValues === 'function') _syncWaveLegendValues();

  // Emit colored bifurcation spark inside the 3D Living Organism on high-entropy forks!
  if (isFork) emitBioSpark('fork');
  if (bioState.mode === 'token_mri') {
    renderTokenMriHud();
    drawTokenMriCanvas();
  }
}
function renderTokenMriHud() {
  const tokEl = document.getElementById('tmriTokBadge');
  const hEl = document.getElementById('tmriEntropyPill');
  const mEl = document.getElementById('tmriMarginPill');
  const fEl = document.getElementById('tmriForkPill');
  const lEl = document.getElementById('tmriLaw33Pill');
  const barsEl = document.getElementById('tmriBars');
  const tapeEl = document.getElementById('tmriForkTape');
  if (!barsEl) return;
  const dispTok = bioState.tokenLastTok ? JSON.stringify(bioState.tokenLastTok) : 'awaiting stream';
  if (tokEl) tokEl.textContent = `Tok #${bioState.tokenCount}: ${dispTok}`;
  if (hEl) {
    hEl.textContent = `H_t: ${bioState.tokenLastH.toFixed(2)}b`;
    hEl.className = `pill ${bioState.tokenLastH >= 1.35 ? 'RED' : (bioState.tokenLastH >= 0.75 ? 'YELLOW' : 'GREEN')}`;
  }
  if (mEl) mEl.textContent = `Margin: ${bioState.tokenLastMargin.toFixed(2)}`;
  const fRate = bioState.tokenCount > 0 ? Math.round((bioState.tokenForkCount / bioState.tokenCount) * 100) : 0;
  if (fEl) {
    fEl.textContent = `Forks: ${bioState.tokenForkCount} (${fRate}%)`;
    fEl.className = `pill ${fRate >= 35 ? 'YELLOW' : 'MUTED'}`;
  }
  const lm = bioState.law33Mri;
  if (lEl && lm) {
    lEl.textContent = `L33 MRI: ${Number(lm.e_val ?? 1).toFixed(2)}/${Number(lm.ville_threshold ?? 25).toFixed(0)} (${lm.status || 'CALM'})`;
    lEl.className = `pill ${lm.status === 'ALARM_RUPTURE' ? 'RED' : 'ORGAN'}`;
  }
  const cands = bioState.tokenTopCands || [];
  if (cands.length) {
    const isFork = bioState.tokenLastH >= 1.35 || bioState.tokenLastMargin <= 0.35;
    barsEl.innerHTML = cands.slice(0, 5).map((c) => {
      const pct = Math.max(0.5, Math.min(100, Number(c.p || 0) * 100));
      const lbl = String(c.tok || '').replace(/\n/g, '\\n').replace(/^\s+$/, '(space)');
      return `<div class="tmri-bar-row">` +
        `<span class="tmri-tok-lbl" title="${escHtml(c.tok || '')}">${escHtml(lbl || '(tok)')}</span>` +
        `<div class="tmri-bar-track"><div class="tmri-bar-fill ${isFork ? 'fork' : ''}" style="width:${pct.toFixed(1)}%"></div></div>` +
        `<span style="text-align:right;color:${isFork ? '#fde68a' : '#7dd3fc'}">${pct.toFixed(1)}%</span>` +
      `</div>`;
    }).join('');
  }
  if (tapeEl) {
    tapeEl.innerHTML = bioState.tokenRecentForks.length
      ? bioState.tokenRecentForks.slice().reverse().map((f) =>
          `<span class="tmri-fork-chip">#${f.idx} ${escHtml(JSON.stringify(f.tok))} (H=${f.h.toFixed(2)}b, dz=${f.m.toFixed(2)})</span>`
        ).join('')
      : '<span style="color:var(--muted)">No high-entropy bifurcation forks detected yet this turn.</span>';
  }
}
function drawTokenMriCanvas() {
  const c = document.getElementById('tokenMriCanvas');
  if (!c || bioState.mode !== 'token_mri') return;
  const ctx = c.getContext('2d');
  const W = c.width, H = c.height, pL = 30, pR = 10, pT = 12, pB = 18;
  const pw = W - pL - pR, ph = H - pT - pB;
  ctx.clearRect(0, 0, W, H);
  ctx.fillStyle = '#03060e'; ctx.fillRect(0, 0, W, H);
  // Fork alert dashed threshold at H_t = 1.35 bits (scale 0..3.0 bits)
  const yFork = pT + (1 - Math.min(1, 1.35 / 3.0)) * ph;
  ctx.strokeStyle = 'rgba(245, 158, 11, 0.52)';
  ctx.setLineDash([4, 4]);
  ctx.beginPath(); ctx.moveTo(pL, yFork); ctx.lineTo(pL + pw, yFork); ctx.stroke();
  ctx.setLineDash([]);
  ctx.fillStyle = '#fbbf24'; ctx.font = '9px monospace';
  ctx.fillText('1.35b', 2, yFork + 3);
  ctx.fillStyle = '#64748b';
  ctx.fillText('3.0b', 4, pT + 6);
  ctx.fillText('0.0', 6, pT + ph);

  const n = bioState.tokenEntropyRing.length;
  // Vertical fork beacons
  for (let i = 0; i < n; i++) {
    if (!bioState.tokenForkRing[i]) continue;
    const x = pL + (i / Math.max(1, n - 1)) * pw;
    ctx.fillStyle = 'rgba(236, 72, 153, 0.20)';
    ctx.fillRect(x - 2, pT, 4, ph);
  }
  // Margin curve (cyan, scaled 0..5.0)
  ctx.beginPath();
  for (let i = 0; i < n; i++) {
    const x = pL + (i / Math.max(1, n - 1)) * pw;
    const y = pT + (1 - Math.max(0, Math.min(1, bioState.tokenMarginRing[i] / 5.0))) * ph;
    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  }
  ctx.strokeStyle = 'rgba(56, 189, 248, 0.58)'; ctx.lineWidth = 1.5; ctx.stroke();
  // Entropy H_t curve (emerald -> amber -> pink)
  ctx.beginPath();
  for (let i = 0; i < n; i++) {
    const x = pL + (i / Math.max(1, n - 1)) * pw;
    const y = pT + (1 - Math.max(0, Math.min(1, bioState.tokenEntropyRing[i] / 3.0))) * ph;
    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  }
  const peakH = Math.max(...bioState.tokenEntropyRing);
  ctx.strokeStyle = peakH >= 1.35 ? '#f472b6' : '#00f5c4';
  ctx.lineWidth = 2.2;
  ctx.stroke();
}
function toggleOrgSpin() {
  bioState.spin = !bioState.spin;
  const b = document.getElementById('btnOrgSpin');
  if (b) b.classList.toggle('active', bioState.spin);
}
function resetOrgView() { bioState.yaw = 0.35; bioState.pitch = 0.22; }
function toggleOrganismStage() {
  const sp = document.getElementById('chatSplit');
  const btn = document.getElementById('btnToggleStage');
  if (!sp) return;
  const hidden = sp.classList.toggle('stage-hidden');
  if (btn) btn.textContent = hidden ? '3D: OFF' : '3D: ON';
}

function emitBioSpark(kind) {
  if (bioState.sparks.length > 48) bioState.sparks.shift();
  const a = Math.random() * Math.PI * 2;
  const b = (Math.random() - 0.5) * Math.PI * 0.85;
  bioState.sparks.push({
    dirX: Math.cos(b) * Math.cos(a),
    dirY: Math.sin(b),
    dirZ: Math.cos(b) * Math.sin(a),
    prog: 0.02,
    speed: kind === 'thought' ? 0.022 : 0.036,
    kind,
  });
}

function pulseOrganismFromGlow(kind) {
  const glowColors = {
    insight: '#00f5c4',
    exact: '#34d399',
    caution: '#fbbf24',
    resonance: '#c084fc',
  };
  const col = glowColors[kind] || '#00f5c4';
  bioState.rings.push({ r: 0.14, alpha: 0.88, color: col });
  bioState.typingPulse = Math.min(1.0, (bioState.typingPulse || 0) + 0.45);
  emitBioSpark(kind === 'resonance' ? 'fork' : 'token');
}
chatCol.addEventListener('pointerover', (e) => {
  const gEl = e.target.closest?.('.sym-glow');
  if (gEl && !gEl._pulsed) {
    gEl._pulsed = true;
    pulseOrganismFromGlow(gEl.dataset.glow || 'insight');
    setTimeout(() => { gEl._pulsed = false; }, 900);
  }
});

function triggerOrganSynapse(organName, status) {
  const name = String(organName || '');
  bioState.activeOrgan = name;
  const match = ORG_SATELLITES.find((o) => o.id.toLowerCase() === name.toLowerCase() || name.toLowerCase().includes(o.id.toLowerCase().split('_').pop()));
  const sat = match || ORG_SATELLITES[0];
  const key = sat.id;
  bioState.organPulse[key] = 1.0;
  bioState.organScale[key] = Math.max(bioState.organScale[key] || 1.0, 3.6);
  bioState.firedOrgans.add(key);

  // Correlate the ENTIRE organism's biological pigment directly to how this organ is being used!
  const pig = status === 'UNSAT' ? ORGAN_PIGMENTS.immune : (ORGAN_PIGMENTS[sat.kind] || ORGAN_PIGMENTS.math);
  bioState.overridePigment = pig;
  bioState.overridePigmentDecay = 1.0;
  document.body.style.setProperty('--bio-a', pig.a);
  document.body.style.setProperty('--bio-b', pig.b);
  document.body.style.setProperty('--bio-c', pig.c);
  const [ra, ga, ba] = _hexToRgb(pig.a);
  document.body.style.setProperty('--bio-glow', `rgba(${ra}, ${ga}, ${ba}, 0.28)`);
  document.body.style.setProperty('--bio-border', `rgba(${ra}, ${ga}, ${ba}, 0.52)`);

  if (status === 'EXACT_VERIFIED') {
    bioState.rings.push({ r: 0.16, alpha: 0.95, color: pig.a });
    bioState.rings.push({ r: 0.30, alpha: 0.65, color: pig.b });
    setBioTheme('verified', `${pig.label.toUpperCase()}: ${sat.short}`);
  } else if (status === 'UNSAT') {
    bioState.rings.push({ r: 0.16, alpha: 1.0, color: '#ff2e63' });
    setBioTheme('immune', `IMMUNE ABSTAIN: ${sat.short}`);
  } else if (status === 'firing') {
    bioState.rings.push({ r: 0.20, alpha: 0.85, color: pig.a });
    setBioTheme('sensing', `ACTIVE (${pig.label.toUpperCase()}): ${sat.short}`);
  }
}

function syncLivingOrganism(d) {
  if (!d) return;
  if (d.organ63_governor && window.OrganismEventBus) {
    window.OrganismEventBus.emit('bio:governor_pulse', d.organ63_governor);
  }
  if (d.organ64_probe && window.OrganismEventBus) {
    window.OrganismEventBus.emit('bio:organ64_aura', d.organ64_probe);
  }
  if (Array.isArray(d.dag_log) && d.dag_log.length) {
    bioState.lastDagLog = d.dag_log;
  }
  if (d.organ60_inquiry) {
    bioState.lastInquiry = d.organ60_inquiry;
  }
  if (d.organ_lifecycle) {
    bioState.lastLifecycle = d.organ_lifecycle;
  }
  const sh = d.sheaf || d.law31_sheaf || (d.sense && d.sense.sheaf) || null;
  if (sh) {
    bioState.sheafEnergy = Number(sh.sheaf_energy ?? bioState.sheafEnergy);
    bioState.sheafVerdict = String(sh.verdict || bioState.sheafVerdict);
    bioState.dominantEdge = String(sh.dominant_edge || 'none');
    bioState.h1Persistence = Number(sh.h1_persistence_turns ?? bioState.h1Persistence);
    bioState.persistenceRegime = String(sh.persistence_regime || bioState.persistenceRegime);
    if (Array.isArray(sh.edges)) bioState.sheafEdges = sh.edges;
  }
  const sm = d.self_model || null;
  if (sm) {
    if (sm.organ_metabolism && typeof sm.organ_metabolism === 'object') {
      bioState.organMetabolism = sm.organ_metabolism;
    }
    const nv = sm.novelty || sm.last_novelty || null;
    if (nv && typeof nv.structural_novelty === 'number') {
      bioState.structuralNovelty = Number(nv.structural_novelty);
      bioState.noveltyQuadrant = String(nv.quadrant || bioState.noveltyQuadrant);
    }
  }
  const hyp = d.hyperbolic || (d.sense && d.sense.hyperbolic) || null;
  if (hyp) {
    bioState.dGeo = Number(hyp.geodesic_dist ?? bioState.dGeo);
    bioState.rQ = Number(hyp.q_depth ?? bioState.rQ);
    bioState.rM = Number(hyp.m_depth ?? bioState.rM);
  }
  const va = d.venn_abers || null;
  const l32 = d.law32 || d.law32_sheaf_conformal || null;
  if (l32 && typeof l32.glued_width === 'number') bioState.coronaWidth = l32.glued_width;
  else if (va && typeof va.epistemic_width === 'number') bioState.coronaWidth = va.epistemic_width;

  const l33 = d.law33_unknown_shift || null;
  if (l33) {
    bioState.law33E = Number(l33.e_val ?? bioState.law33E);
    bioState.law33Ville = Number(l33.ville_threshold ?? 25.0);
    bioState.law33Status = String(l33.status || 'CALM');
  }
  if (d.sense) {
    bioState.agreeJs = Number(d.sense.graded_agree ?? bioState.agreeJs);
    bioState.crossState = String(d.sense.cross_state || bioState.crossState);
    if (d.sense.mamba130m) bioState.ssmShift = Number(d.sense.mamba130m.ssm_shift ?? bioState.ssmShift);
    const wp = d.sense.wire_probe || d.wire_probe;
    if (wp) bioState.wireHijack = Boolean(wp.hijack_alert);
  }
  const arb = d.arbiter || d.organ48_arbiter || null;
  if (arb && arb.winning_level) {
    const cleanLvl = String(arb.winning_level).replace(/^L\d+_/, '').replace(/_/g, ' ');
    bioState.arbiterLevel = `L${arb.winning_rank} ${cleanLvl}`;
  }
  const cm = d.cortex_mri || (d.sense && d.sense.cortex_mri) || null;
  if (cm && cm.mamba_48l) {
    bioState.cortexMri = cm;
    const maxL = Math.max(1, Number(cm.mamba_48l.n_layers || 49)) - 1;
    if (bioState.xrayLayer > maxL) bioState.xrayLayer = maxL;
    updateXrayScrubberReadout();
  }
  if (d.token_mri_summary) {
    bioState.tokenMriSummary = d.token_mri_summary;
  }
  if (d.law33_mri) {
    bioState.law33Mri = d.law33_mri;
    if (bioState.mode === 'token_mri') renderTokenMriHud();
  }
  if (d.cymatics && d.cymatics.cymatic_regime) {
    bioState.cymatics = d.cymatics;
    if (bioState.mode === 'cymatics') updateCymaticsReadout();
  }

  // Update live waveform history from real turn_history / Organ 68 E-pair trajectory (never 63 fake flat constants!)
  if (typeof _hydrateBioWaves === 'function') {
    _hydrateBioWaves(d, sh);
  }

  // Release organ-pigment override gently on clean conversational turns without verified organs
  if (!d.organ_fired && d.conversational_register && d.conversational_register.register === 'CASUAL') {
    bioState.overridePigment = null;
    ['--bio-a', '--bio-b', '--bio-c', '--bio-glow', '--bio-border'].forEach((k) => document.body.style.removeProperty(k));
  }
  // Map true epistemic telemetry to biological state honoring Organ 48 Level 1 priority (L1 Receipt > L5 Sheaf H^1)!
  const badge = String(d.epistemic_badge || '');
  const isCleanCasual = Boolean(d.conversational_register && d.conversational_register.register === 'CASUAL' && !bioState.wireHijack && badge !== 'ABSTAIN');
  if (badge === 'ABSTAIN' || d.verifier_status === 'UNSAT') {
    setBioTheme('immune', 'IMMUNE ABSTAIN (UNSAT)');
    bioState.rings.push({ r: 0.2, alpha: 0.9, color: '#ff2e63' });
  } else if (badge === 'VERIFIED' || d.verifier_status === 'EXACT_VERIFIED' || (d.active_organ && bioState.overridePigmentDecay > 0.25)) {
    const orgLbl = d.active_organ || bioState.activeOrgan || '';
    setBioTheme('verified', orgLbl ? `VERIFIED: ${orgLbl}` : 'CRYSTALLINE VERIFIED');
  } else if (isCleanCasual) {
    setBioTheme('harmonic', 'CONVERSATIONAL FLOW');
  } else if (bioState.wireHijack || bioState.sheafVerdict === 'H1_OBSTRUCTION' || d.organ18_state === 'RED' || bioState.law33Status === 'ALARM_RUPTURE') {
    setBioTheme('immune', 'IMMUNE DEFENSE (H1 OBSTRUCTION)');
    bioState.rings.push({ r: 0.2, alpha: 0.85, color: '#ff2e63' });
  } else if (badge === 'VERIFY' || bioState.sheafVerdict === 'MILD_SHEAF_TENSION' || d.organ18_state === 'YELLOW') {
    setBioTheme('tension', 'METABOLIC VERIFY (SYSTEM-2)');
  } else if (d.sense) {
    setBioTheme('harmonic', 'HARMONIC SYMBIOSIS');
  }

  const chip = document.getElementById('bioAnatomyChip');
  if (chip) {
    const shortSh = bioState.sheafVerdict === 'HARMONIC_CONSENSUS' ? 'Harmonic' : (bioState.sheafVerdict === 'H1_OBSTRUCTION' ? 'H1 Trap' : 'Tension');
    const sp = bioState.cortexMri?.mamba_48l?.spectrum;
    const mriTag = sp && sp.pr ? ` · 48L PR=${sp.pr} (${sp.tightness_vs_mp}x MP)` : '';
    const perTag = bioState.h1Persistence >= 2 ? ` · H1x${bioState.h1Persistence}` : '';
    const novTag = bioState.structuralNovelty >= 0.42 ? ` · Nov=${bioState.structuralNovelty.toFixed(2)}` : '';
    chip.textContent = `Qwen4 k=8 + Mamba-370M · Sheaf E=${bioState.sheafEnergy.toFixed(2)} (${shortSh}${perTag}) · L32 w=${bioState.coronaWidth.toFixed(2)} · L33 E=${bioState.law33E.toFixed(2)}/${bioState.law33Ville.toFixed(0)}${mriTag}${novTag}`;
  }
  const vl = document.getElementById('bioVitalLeft');
  if (vl) {
    const tm = bioState.tokenMriSummary;
    const tokTag = tm && tm.n_tokens ? ` · H=${tm.mean_entropy_bits}b` : '';
    const lastPt = bioState.waveHistory.length ? bioState.waveHistory[bioState.waveHistory.length - 1] : null;
    const agrPct = lastPt ? Math.round(lastPt.agree * 100) : Math.round(bioState.agreeJs * 100);
    vl.textContent = `Symbiosis: ${bioState.crossState} · Agree ${agrPct}% · H16 d=${bioState.dGeo.toFixed(2)}${tokTag}`;
  }
  if (typeof _syncWaveLegendValues === 'function') _syncWaveLegendValues();
}

function openBioActuator(title, bodyText, actions) {
  const card = document.getElementById('bioActuatorCard');
  const tEl = document.getElementById('bacTitle');
  const bEl = document.getElementById('bacBody');
  const aEl = document.getElementById('bacActions');
  if (!card || !tEl || !bEl || !aEl) return;
  tEl.textContent = String(title || 'Anatomy Actuator');
  bEl.textContent = String(bodyText || '');
  aEl.innerHTML = '';
  (actions || []).forEach((act) => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'bac-btn';
    btn.textContent = act.label || 'Run';
    btn.onclick = () => {
      if (typeof act.onClick === 'function') act.onClick();
    };
    aEl.appendChild(btn);
  });
  card.classList.add('open');
  const tmri = document.getElementById('tokenMriOverlay');
  if (tmri) tmri.classList.add('actuator-open');
}
function closeBioActuator() {
  const card = document.getElementById('bioActuatorCard');
  if (card) card.classList.remove('open');
  const tmri = document.getElementById('tokenMriOverlay');
  if (tmri) tmri.classList.remove('actuator-open');
}
function inspectTurnTimeline(o68Snap) {
  const ls = (typeof latestStatus !== 'undefined' && latestStatus) ? latestStatus : {};
  const o68 = o68Snap || bioState.lastMetaSnap || ls.organ68_observer || {};
  const lt = o68.last_timeline || o68 || {};
  const fired = Array.isArray(lt.fired) ? lt.fired : [];
  const supp = Array.isArray(lt.suppressed) ? lt.suppressed : [];
  const dial = lt.calibration_dial || {};
  const prov = lt.provenance || {};
  const fr = lt.flow_ribbon || {};
  const sw = fr.species_weights || {};
  const dr = o68.drift_alert || lt.drift_alert || {};
  const fLines = fired.length
    ? fired.map((x) => `  + ${x.organ}: ${x.why}`).join('\n')
    : '  + Awaiting first turn (all 68 organs armed).';
  const sLines = supp.length
    ? supp.map((x) => `  - ${x.organ}: ${x.why}`).join('\n')
    : '  - None suppressed yet.';
  const l38 = dial.law38 || {};
  const dialStr = dial.cal_p != null
    ? `Cal ${Math.round(dial.cal_p * 100)}% vs Raw ${Math.round((dial.raw_p ?? dial.cal_p) * 100)}% (gap ${Number(dial.overconf_gap || 0) >= 0 ? '+' : ''}${Math.round((dial.overconf_gap || 0) * 100)}%) | L38: ${l38.posture || 'CALM_FLOW'} (T=${l38.actuated_temp ?? '--'})`
    : 'Awaiting first turn calibration dial.';
  const swLine = sw.gpu != null
    ? `WEIGHTS: GPU=${sw.gpu} · CPU=${sw.cpu} · NPU=${sw.npu}${fr.sentinel_dissent ? ' [SENTINEL DISSENT]' : ''}`
    : `E-PAIR DRIFT: ${dr.active ? `${dr.pair} ALERT (mean=${dr.recent_mean}, slope=${dr.slope})` : 'CALM'}`;
  openBioActuator(
    `Organ 68 · Decision Timeline (Turn #${lt.turn ?? o68.turns_observed ?? 0})`,
    `PROVENANCE: ${prov.label || 'Ready'} (${prov.kind || 'IDLE'}, sha=${prov.sha || '--'})\n` +
    `CALIBRATION: ${dialStr}\n` +
    `${swLine} | DRIFT: ${dr.active ? `${dr.pair} ALERT` : 'CALM'}\n` +
    `FIRED (${fired.length}):\n${fLines}\n` +
    `SUPPRESSED (${supp.length}):\n${sLines}`,
    [
      { label: 'Audit Organ 68 Live', onClick: () => { closeBioActuator(); if (typeof usePrompt === 'function') usePrompt('Invoke Organ68_RoutingMetaObserver right now and report my last Decision Timeline (fired vs suppressed organs), E-pair trajectory, Law 38 hysteresis posture, and provenance.'); } },
      { label: 'OVIP Workbench', onClick: () => { closeBioActuator(); if (typeof switchTab === 'function') switchTab('xray'); } },
      { label: 'Pulse HUD', onClick: () => { closeBioActuator(); if (typeof togglePulseLens === 'function') togglePulseLens(true); } },
    ]
  );
}
window.inspectTurnTimeline = inspectTurnTimeline;

function actuateStagePill(kind) {
  if (kind === 'governor') {
    const g = bioState.lastGovSnap || {};
    const pf = g.last_preflight_ms || {};
    openBioActuator(
      'Organ 63 · Z13 Silicon Metabolism Governor',
      `Profile: ${bioState.governorProfile || 'AC_TURBO'} | Power: ${g.power_label || (bioState.onAc ? 'AC POWER' : 'BATTERY')} (${bioState.batteryPct ?? '--'}%)\nHardware: AMD Ryzen AI MAX+ 395 | Radeon 8060S (64 GB VRAM) | 50 TOPS XDNA 2 NPU\nPre-flight Overlap: Mamba ${pf.mamba_ms ?? '--'}ms || Qwen4 Emb ${pf.qwen4_emb_ms ?? '--'}ms (saved ${pf.overlap_saved_ms ?? 0}ms)`,
      [
        { label: 'Open Pulse HUD', onClick: () => { closeBioActuator(); if (typeof togglePulseLens === 'function') togglePulseLens(true); } },
        { label: '3D Organism', onClick: () => { setOrganismMode('organism'); closeBioActuator(); } },
      ]
    );
    return;
  }
  if (kind === 'organ64') {
    const p = bioState.o64Probs || {};
    const snap = bioState.lastO64Snap || {};
    const tv = snap.temporal_validation || {};
    const aurocTxt = tv.auroc != null ? Number(tv.auroc).toFixed(4) : 'collecting';
    const actTxt = (bioState.o64Actions || []).join(', ') || 'none';
    openBioActuator(
      `Organ 64 · 56D Activation Probe (${bioState.o64Mode || 'LIVE_PRE_ARM'})`,
      `Verified Turns: N=${bioState.o64N ?? 0}/${bioState.o64MinN ?? 40} | Regime: ${bioState.o64Regime || 'VERIFIED_CALM'} | Temporal AUROC: ${aurocTxt}\nHeads: compute=${Number(p.compute_or_logic_slip || 0).toFixed(2)} | cite=${Number(p.citation_or_bias_bluff || 0).toFixed(2)} | self=${Number(p.self_arch_or_identity_drift || 0).toFixed(2)} | overconf=${Number(p.unverified_domain_overconfidence || 0).toFixed(2)}\nPre-Arm Actions: ${actTxt}`,
      [
        { label: 'Audit Organ 64 Live', onClick: () => { closeBioActuator(); if (typeof usePrompt === 'function') usePrompt('Invoke Organ64_ActivationProbe right now and report my 56D probe status, temporal AUROC, and pre-arm gate.'); } },
        { label: 'Open Pulse HUD', onClick: () => { closeBioActuator(); if (typeof togglePulseLens === 'function') togglePulseLens(true); } },
      ]
    );
    return;
  }
  if (kind === 'meta') {
    inspectTurnTimeline(null);
    return;
  }
  if (kind === 'critic') {
    const ls = (typeof latestStatus !== 'undefined' && latestStatus) ? latestStatus : {};
    const c66 = bioState.lastCriticSnap || ls.organ66_critic || {};
    const c67 = bioState.lastContainerSnap || ls.container_probe || {};
    const lp = c66.last_post || c66.last_pre || c66;
    const h1 = lp.typed_h1 || {};
    const ai = lp.active_inference || {};
    const rt = lp.conformal_route || {};
    const env = c67.container || {};
    const ui = c67.ui_shell || {};
    const pr = c67.process || {};
    const pairs = h1.pairwise_energies || {};
    openBioActuator(
      `Organ 66 Closed-Loop Critic · Organ 67 Container Probe`,
      `Critic Verdict: ${lp.verdict || (c66.critic_armed ? 'ARMED' : 'CERTIFIED')} | Route: ${rt.route_action || 'FAST_PASS'} (p=${rt.conformal_p_value ?? '--'})\n` +
      `Typed H^1: ${h1.h1_class || 'HARMONIC'} (edge=${h1.dominant_edge || 'NONE'}) | GPU-CPU=${pairs.GPU_CPU ?? 0} GPU-NPU=${pairs.GPU_NPU ?? 0} CPU-NPU=${pairs.CPU_NPU ?? 0}\n` +
      `Active-Inference 56D Surprise: ${ai.surprise ?? c66.last_surprise ?? 0} (OOD=${Boolean(ai.ood_surprise_flag)})\n` +
      `Container (O67): ${env.environment_kind || 'bare_metal_windows_host'} | UI Shell: ${ui.shell_mode || 'webview2_frameless'} | PID=${pr.pid ?? '--'} RSS=${pr.rss_mb ?? '--'} MB`,
      [
        { label: 'Probe Container (O67)', onClick: () => { closeBioActuator(); if (typeof usePrompt === 'function') usePrompt('Invoke Organ67_ContainerProbe right now and report my runtime container, UI shell, loopback jail, and tri-species liveness.'); } },
        { label: 'Audit Critic (O66)', onClick: () => { closeBioActuator(); if (typeof usePrompt === 'function') usePrompt('Invoke Organ66_ClosedLoopCritic right now and report Typed H^1 substrate disagreement, 56D surprise, and longitudinal drift.'); } },
        { label: 'Open Pulse HUD', onClick: () => { closeBioActuator(); if (typeof togglePulseLens === 'function') togglePulseLens(true); } },
      ]
    );
    return;
  }
  if (kind === 'npu') {
    const ls = (typeof latestStatus !== 'undefined' && latestStatus) ? latestStatus : {};
    const n = bioState.lastNpuSnap || ls.xdna2_npu || {};
    const r = bioState.lastRagSnap || ls.organ65_rag || {};
    const w = bioState.lastWitnessSnap || ls.organ65_witness || {};
    const wh = bioState.lastWhisperSnap || ls.whisper_stt || {};
    openBioActuator(
      `AMD XDNA 2 NPU · Tri-Species 3rd Nucleus (${n.active_substrate || bioState.npuSubstrate})`,
      `Device: ${n.npu_device_desc || 'NPU Compute Accelerator Device'} (${n.npu_device_id || '0x17f0'}) | VitisAI EP: ${n.vitis_ep_registered ? (n.vitis_ep_version || 'ACTIVE') : 'STANDBY'}\nAIE2P DPU: ${n.dpu_provider || 'CPU'} (${n.dpu_last_ms ?? 0}ms) | GPU VRAM: 0.0 MB (Slot-1 Locked)\nOrgan 65 Hybrid RAG: ${r.total_chunks ?? bioState.npuRagChunks} chunks / ${r.unique_files ?? bioState.npuRagFiles} files (${r.bge_provider || 'ONNX'})\n3rd Witness: ${bioState.npuVerdict || 'CALM'} (alerts=${w.injection_alerts ?? 0}) | Local Whisper ONNX: ${wh.ready ? 'READY' : 'ON-DEMAND'}`,
      [
        {
          label: 'Index Workspace on NPU',
          onClick: async () => {
            try {
              const resp = await fetch('/api/rag/index', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
              const d = await resp.json();
              if (d && d.ok && window.OrganismEventBus) {
                window.OrganismEventBus.emit('bio:npu_pulse', { rag: { total_chunks: d.chunks_indexed, unique_files: d.files_indexed }, pulse: 1.0, verdict: 'GROUNDED_BY_RAG' });
              }
              actuateStagePill('npu');
            } catch (_) {}
          },
        },
        { label: 'Audit Organ 65 Live', onClick: () => { closeBioActuator(); if (typeof usePrompt === 'function') usePrompt('Invoke Organ65_HybridRAG right now to report AMD XDNA 2 NPU status, local Hybrid RAG index, and 3rd witness alerts.'); } },
        { label: 'Open Pulse HUD', onClick: () => { closeBioActuator(); if (typeof togglePulseLens === 'function') togglePulseLens(true); } },
      ]
    );
    return;
  }
  if (kind === 'sheaf') {
    setOrganismMode('sheaf');
    const edgesTxt = (bioState.sheafEdges || []).slice(0, 5).map((e) => `${e.edge}: E=${Number(e.energy || 0).toFixed(3)}`).join(' | ');
    openBioActuator(
      `Cellular Sheaf · ${bioState.sheafVerdict || 'HARMONIC_CONSENSUS'}`,
      `Total Sheaf Energy: E=${Number(bioState.sheafEnergy || 0).toFixed(4)} | H1 Persistence: ${bioState.h1Persistence || 0}t | Agree: ${Math.round((bioState.agreeJs || 1) * 100)}%\n${edgesTxt || 'Harmonic consensus across all 7 cross-species stalk edges.'}`,
      [
        { label: 'Audit Telemetry (O30)', onClick: () => { closeBioActuator(); if (typeof usePrompt === 'function') usePrompt('Invoke Organ30_TelemetryAudit to audit my live sheaf and Merkle consistency.'); } },
        { label: '3D Organism', onClick: () => { setOrganismMode('organism'); closeBioActuator(); } },
      ]
    );
  }
}
window.openBioActuator = openBioActuator;
window.closeBioActuator = closeBioActuator;
window.actuateStagePill = actuateStagePill;

function _distToSegment(px, py, x1, y1, x2, y2) {
  const dx = x2 - x1, dy = y2 - y1;
  const len2 = dx * dx + dy * dy;
  if (len2 < 1e-6) return Math.hypot(px - x1, py - y1);
  const t = Math.max(0, Math.min(1, ((px - x1) * dx + (py - y1) * dy) / len2));
  return Math.hypot(px - (x1 + t * dx), py - (y1 + t * dy));
}

function _actuateOrganismHit(hit) {
  if (!hit) return;
  if (window.OrganismEventBus) {
    window.OrganismEventBus.emit('bio:actuate', { key: hit.key, title: hit.title });
  }
  if (hit.key === '__NPU__') {
    actuateStagePill('npu');
    bioState.rings.push({ r: 0.16, alpha: 0.94, color: '#e879f9' });
    return;
  }
  if (hit.key === '__SOMA__') {
    setOrganismMode('token_mri');
    bioState.rings.push({ r: 0.14, alpha: 0.92, color: '#00f5c4' });
    const tm = bioState.tokenMriSummary || {};
    openBioActuator(
      'Qwen4-35B-A3B Nucleus -> Token MRI / Law 34-35',
      `Live Token MRI active.\nMean H_t=${tm.mean_entropy_bits ?? 0}b | Forks=${tm.fork_count ?? 0} | Turbulence=${tm.mri_turbulence_risk ?? 0}\nGovernor: ${bioState.governorProfile} (AC=${bioState.onAc ? 'YES' : 'BAT'}) | O64 Aura: ${bioState.o64Regime}`,
      [
        { label: 'Back to 3D Organism', onClick: () => { setOrganismMode('organism'); closeBioActuator(); } },
        { label: 'Probe Law 35 / MRI', onClick: () => { if (typeof usePrompt === 'function') usePrompt('Invoke Organ50_CortexXRay right now to report my live token-entropy MRI and 48L spectrum.'); closeBioActuator(); } },
      ]
    );
    return;
  }
  if (hit.key === '__MAMBA__') {
    setOrganismMode('xray3d');
    const sp = bioState.cortexMri?.mamba_48l?.spectrum || {};
    const m48 = bioState.cortexMri?.mamba_48l || {};
    const inq = bioState.lastInquiry || {};
    const culp = inq.clause_attribution?.culprit_clause || 'none';
    openBioActuator(
      'Mamba-370M CPU Sentinel -> Organ 50 SVD & Organ 60 Clauses',
      `48-Layer SVD: PR=${sp.pr ?? '--'} (${sp.tightness_vs_mp ?? '--'}x MP Null) | gamma=${sp.gamma_decay ?? '--'}\nPeak Curvature: L${m48.peak_curvature_layer ?? '--'} | SSM Shift: ${bioState.ssmShift.toFixed(3)}\nOrgan 60 Law 39 Posture: ${inq.action || 'DIRECT_FLOW'} (axis=${inq.dominant_axis || 'none'}, culprit=${culp})`,
      [
        { label: 'Fire Organ 50 Scan', onClick: () => { if (typeof usePrompt === 'function') usePrompt('Invoke Organ50_CortexXRay right now to run a live 48-layer Mamba SVD spectral scan.'); closeBioActuator(); } },
        { label: 'Fire Organ 60 Audit', onClick: () => { if (typeof usePrompt === 'function') usePrompt('Invoke Organ60_ActiveInquiry right now to report 4-axis uncertainty and clause attribution.'); closeBioActuator(); } },
        { label: '3D Organism', onClick: () => { setOrganismMode('organism'); closeBioActuator(); } },
      ]
    );
    return;
  }
  if (String(hit.key || '').startsWith('__SHEAF_EDGE__:')) {
    setOrganismMode('sheaf');
    const eObj = hit.edgeObj || {};
    const edgesTxt = (bioState.sheafEdges || []).slice(0, 5).map((e) => `${e.edge}: E=${Number(e.energy || 0).toFixed(3)} (res=${Number(e.residual || 0).toFixed(3)})`).join('\n');
    openBioActuator(
      `Sheaf Edge Divergence: ${eObj.edge || hit.title}`,
      `Stalks: ${eObj.u || '?'} <-> ${eObj.v || '?'} | Edge E=${Number(eObj.energy || 0).toFixed(4)} | Residual=${Number(eObj.residual || 0).toFixed(4)}\nGlobal Verdict: ${bioState.sheafVerdict} (Total E=${bioState.sheafEnergy.toFixed(3)}, H1 persist=${bioState.h1Persistence}t)\n${edgesTxt || 'Harmonic consensus across all 7 edges.'}`,
      [
        { label: 'Audit Telemetry (O30)', onClick: () => { if (typeof usePrompt === 'function') usePrompt('Invoke Organ30_TelemetryAudit to audit my live sheaf and Merkle consistency.'); closeBioActuator(); } },
        { label: 'Back to Organism', onClick: () => { setOrganismMode('organism'); closeBioActuator(); } },
      ]
    );
    return;
  }
  if (hit.key === 'Organ50_CortexXRay') { setOrganismMode('xray3d'); return; }
  if (hit.key === 'Organ51_Cymatics') { setOrganismMode('cymatics'); return; }

  // Organ Synapses (O16, O61, O62, O63, O64, etc.): show latest signed Merkle receipt + quick-action chips!
  const recentHop = (bioState.lastDagLog || []).slice().reverse().find((h) => String(h.organ || '').toLowerCase() === String(hit.key || '').toLowerCase());
  let bodyLines = [];
  if (hit.key === 'Organ63_HardwareGovernor' && bioState.lastGovSnap) {
    const g = bioState.lastGovSnap;
    bodyLines.push(`Profile: ${g.active_profile} (${g.power_label}, bat=${g.battery_pct ?? 'N/A'}%)`);
    bodyLines.push(`RAM: ${g.ram_used_pct}% | Plan: ${g.power_plan} | Watchdog: ${g.watchdog_alert ? 'ALERT' : 'CALM'}`);
  } else if (hit.key === 'Organ64_ActivationProbe' && bioState.lastO64Snap) {
    const p = bioState.lastO64Snap;
    const pr = p.probs || (p.last_prediction && p.last_prediction.probs) || {};
    bodyLines.push(`Mode: ${p.mode || bioState.o64Mode} (N=${bioState.o64N}/${bioState.o64MinN}, 56D CPU, 0 MB VRAM)`);
    bodyLines.push(`Regime: ${bioState.o64Regime} | compute=${pr.compute_or_logic_slip ?? 0} | cite=${pr.citation_or_bias_bluff ?? 0}`);
    bodyLines.push(`arch=${pr.self_arch_or_identity_drift ?? 0} | overconf=${pr.unverified_domain_overconfidence ?? 0}`);
  }
  if (recentHop) {
    bodyLines.push(`Latest Merkle Hop #${recentHop.hop}: ${recentHop.result}`);
    bodyLines.push(`Merkle Root: ${recentHop.root}`);
  } else if (!bodyLines.length) {
    bodyLines.push(`Status: ${hit.meta}`);
    bodyLines.push('No Merkle hop logged in current tail yet. Stage or fire a live probe below.');
  }
  const actions = [];
  if (hit.probe) {
    actions.push({
      label: 'Stage in Chat',
      onClick: () => {
        if (typeof inputEl !== 'undefined' && inputEl) {
          inputEl.value = hit.probe;
          if (typeof resizeInput === 'function') resizeInput();
          inputEl.focus();
        }
        closeBioActuator();
      },
    });
    actions.push({
      label: 'Fire Live Now',
      onClick: () => {
        if (typeof usePrompt === 'function') usePrompt(hit.probe);
        closeBioActuator();
      },
    });
  }
  openBioActuator(`${hit.title}`, bodyLines.join('\n'), actions);
}

(function initOrgDragAndSplit() {
  const wrap = document.getElementById('orgCanvasWrap');
  const tip = document.getElementById('bioHoverTip');
  const bhtTitle = document.getElementById('bhtTitle');
  const bhtMeta = document.getElementById('bhtMeta');
  const bhtHint = document.getElementById('bhtHint');
  if (wrap) {
    wrap.addEventListener('pointerdown', (e) => {
      if (e.target && e.target.closest && e.target.closest('#bioActuatorCard')) return;
      bioState.dragging = true;
      bioState.lastX = e.clientX; bioState.lastY = e.clientY;
      bioState.pointerDownX = e.clientX; bioState.pointerDownY = e.clientY;
      wrap.setPointerCapture(e.pointerId);
    });
    wrap.addEventListener('pointermove', (e) => {
      const rect = wrap.getBoundingClientRect();
      const lx = e.clientX - rect.left, ly = e.clientY - rect.top;
      if (bioState.dragging) {
        bioState.yaw += (e.clientX - bioState.lastX) * 0.008;
        bioState.pitch = Math.max(-1.2, Math.min(1.2, bioState.pitch + (e.clientY - bioState.lastY) * 0.008));
        bioState.lastX = e.clientX; bioState.lastY = e.clientY;
        if (tip) tip.classList.remove('show');
        return;
      }
      if (bioState.mode !== 'organism' && bioState.mode !== 'organs' && bioState.mode !== 'sheaf') {
        bioState.hoverKey = null;
        if (tip) tip.classList.remove('show');
        return;
      }
      let hit = null, bestD = 9999;
      for (const tg of (bioState.lastHitTargets || [])) {
        const d = Math.hypot(lx - tg.x, ly - tg.y);
        if (d <= tg.r && d < bestD) { bestD = d; hit = tg; }
      }
      if (!hit) {
        for (const eg of (bioState.lastEdgeHitTargets || [])) {
          const d = _distToSegment(lx, ly, eg.x1, eg.y1, eg.x2, eg.y2);
          if (d <= 10 && d < bestD) { bestD = d; hit = eg; }
        }
      }
      if (hit && tip) {
        bioState.hoverKey = hit.key;
        wrap.style.cursor = 'pointer';
        if (bhtTitle) bhtTitle.textContent = hit.title;
        if (bhtMeta) bhtMeta.textContent = hit.meta;
        if (bhtHint) bhtHint.textContent = hit.hint;
        const tx = Math.min(rect.width - 230, Math.max(12, lx + 16));
        const ty = Math.min(rect.height - 86, Math.max(54, ly - 18));
        tip.style.left = tx + 'px';
        tip.style.top = ty + 'px';
        tip.classList.add('show');
      } else {
        bioState.hoverKey = null;
        wrap.style.cursor = 'grab';
        if (tip) tip.classList.remove('show');
      }
    });
    wrap.addEventListener('pointerleave', () => {
      bioState.hoverKey = null;
      if (tip) tip.classList.remove('show');
    });
    wrap.addEventListener('pointerup', (e) => {
      if (e.target && e.target.closest && e.target.closest('#bioActuatorCard')) return;
      const moved = Math.hypot(e.clientX - bioState.pointerDownX, e.clientY - bioState.pointerDownY);
      bioState.dragging = false;
      if (moved < 6 && bioState.hoverKey) {
        const allHits = [...(bioState.lastHitTargets || []), ...(bioState.lastEdgeHitTargets || [])];
        const hit = allHits.find((t) => t.key === bioState.hoverKey);
        if (hit) _actuateOrganismHit(hit);
      }
    });
  }

  // Draggable Translucent Glass Split-Divider (35% .. 70%, double-click resets to 47%)
  const handle = document.getElementById('splitHandle');
  const split = document.getElementById('chatSplit');
  if (handle && split) {
    let splitDragging = false;
    handle.addEventListener('pointerdown', (e) => {
      splitDragging = true;
      handle.classList.add('dragging');
      handle.setPointerCapture(e.pointerId);
    });
    handle.addEventListener('pointermove', (e) => {
      if (!splitDragging) return;
      const r = split.getBoundingClientRect();
      if (r.width < 200) return;
      const pct = Math.max(35, Math.min(70, ((e.clientX - r.left) / r.width) * 100));
      split.style.setProperty('--split-pct', pct.toFixed(1) + '%');
    });
    const endSplit = () => { splitDragging = false; handle.classList.remove('dragging'); };
    handle.addEventListener('pointerup', endSplit);
    handle.addEventListener('pointercancel', endSplit);
    handle.addEventListener('dblclick', () => { split.style.setProperty('--split-pct', '47%'); });
  }
})();

function drawMicroscopicOrganelle(ctx, kind, x, y, rad, t, pig, pulse, cx, cy, isImmune, isHovered) {
  ctx.save();
  ctx.translate(x, y);
  const colPrimary = isImmune ? '#ff2e63' : (pulse > 0.08 ? pig.a : pig.b);
  const colAccent = isImmune ? '#fb7185' : pig.c;
  const angToSoma = Math.atan2(cy - y, cx - x);

  if (isHovered) {
    ctx.beginPath();
    ctx.arc(0, 0, rad * 1.9 + 5, 0, Math.PI * 2);
    ctx.strokeStyle = '#ffffffcc';
    ctx.lineWidth = 1.4;
    ctx.stroke();
  }

  if (kind === 'math') {
    // Hexagonal Radiolarian Crystal Cell with 6 micro-cilia & pulsing nucleus
    const rot = t * (0.55 + pulse * 1.9);
    ctx.rotate(rot);
    ctx.beginPath();
    for (let k = 0; k < 6; k++) {
      const a = (k / 6) * Math.PI * 2;
      const r = rad * (1.15 + (k % 2) * 0.14);
      const px = Math.cos(a) * r, py = Math.sin(a) * r;
      if (k === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
    }
    ctx.closePath();
    ctx.fillStyle = colPrimary + (pulse > 0.08 ? '55' : '30');
    ctx.fill();
    ctx.strokeStyle = colPrimary + (pulse > 0.08 ? 'ee' : 'aa');
    ctx.lineWidth = pulse > 0.08 ? 1.6 : 1.0;
    ctx.stroke();
    // 6 fine cilia spikes
    for (let k = 0; k < 6; k++) {
      const a = (k / 6) * Math.PI * 2;
      ctx.beginPath();
      ctx.moveTo(Math.cos(a) * rad * 1.15, Math.sin(a) * rad * 1.15);
      ctx.lineTo(Math.cos(a) * rad * (1.58 + pulse * 0.35), Math.sin(a) * rad * (1.58 + pulse * 0.35));
      ctx.strokeStyle = colAccent + '88';
      ctx.lineWidth = 0.85;
      ctx.stroke();
    }
    ctx.beginPath();
    ctx.arc(0, 0, Math.max(1.6, rad * 0.48), 0, Math.PI * 2);
    ctx.fillStyle = pulse > 0.1 ? '#ffffff' : colPrimary;
    ctx.fill();
  } else if (kind === 'logic') {
    // Star-Neuron / Macrophage with 5 undulating pseudopods orienting toward the Soma
    const arms = 5;
    ctx.beginPath();
    for (let k = 0; k <= arms * 2; k++) {
      const a = angToSoma + (k / (arms * 2)) * Math.PI * 2 + Math.sin(t * 3.1 + k) * 0.12;
      const r = (k % 2 === 0) ? rad * (1.55 + pulse * 0.42 + Math.sin(t * 4.5 + k) * 0.15) : rad * 0.56;
      const px = Math.cos(a) * r, py = Math.sin(a) * r;
      if (k === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
    }
    ctx.closePath();
    ctx.fillStyle = colPrimary + (pulse > 0.08 ? '66' : '38');
    ctx.fill();
    ctx.strokeStyle = colPrimary + (pulse > 0.08 ? 'f0' : 'aa');
    ctx.lineWidth = pulse > 0.08 ? 1.5 : 0.95;
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(0, 0, Math.max(1.5, rad * 0.42), 0, Math.PI * 2);
    ctx.fillStyle = isImmune ? '#ffffff' : colAccent;
    ctx.fill();
  } else if (kind === 'vis') {
    // Bioluminescent Medusa Bell + 4 sinuous violet-magenta ribbon tentacles
    ctx.rotate(angToSoma + Math.PI * 0.5);
    const bellR = rad * 1.18;
    ctx.beginPath();
    ctx.arc(0, 0, bellR, Math.PI, 0, false);
    ctx.quadraticCurveTo(bellR * 0.5, bellR * 0.32, 0, bellR * 0.14);
    ctx.quadraticCurveTo(-bellR * 0.5, bellR * 0.32, -bellR, 0);
    ctx.closePath();
    ctx.fillStyle = colPrimary + (pulse > 0.08 ? '66' : '3b');
    ctx.fill();
    ctx.strokeStyle = colPrimary + 'dd';
    ctx.lineWidth = 1.1;
    ctx.stroke();
    for (let f = -1.5; f <= 1.5; f += 1.0) {
      const bx = f * bellR * 0.46;
      const len = rad * (1.75 + pulse * 0.55);
      const sway = Math.sin(t * 5.2 + f * 1.4) * rad * 0.42;
      ctx.beginPath();
      ctx.moveTo(bx, bellR * 0.12);
      ctx.quadraticCurveTo(bx + sway, len * 0.55, bx - sway * 0.6, len);
      ctx.strokeStyle = colAccent + (pulse > 0.08 ? 'cc' : '77');
      ctx.lineWidth = 0.95;
      ctx.stroke();
    }
    ctx.beginPath();
    ctx.arc(0, -bellR * 0.28, Math.max(1.4, rad * 0.34), 0, Math.PI * 2);
    ctx.fillStyle = '#ffffffcc';
    ctx.fill();
  } else {
    // Acoustic Phase-Iris (X-Ray / Cymatics / Self-Model) with counter-rotating dashed phase-arcs
    ctx.beginPath();
    ctx.arc(0, 0, rad * 1.1, 0, Math.PI * 2);
    ctx.fillStyle = colPrimary + (pulse > 0.08 ? '44' : '24');
    ctx.fill();
    ctx.save();
    ctx.rotate(t * 1.15);
    ctx.setLineDash([Math.max(2.5, rad * 0.65), Math.max(2.0, rad * 0.42)]);
    ctx.beginPath(); ctx.arc(0, 0, rad * 1.42, 0, Math.PI * 2);
    ctx.strokeStyle = colPrimary + 'dd'; ctx.lineWidth = pulse > 0.08 ? 1.7 : 1.05; ctx.stroke();
    ctx.restore();
    ctx.save();
    ctx.rotate(-t * 1.65);
    ctx.setLineDash([Math.max(2.0, rad * 0.48), Math.max(2.2, rad * 0.48)]);
    ctx.beginPath(); ctx.arc(0, 0, rad * 0.85, 0, Math.PI * 2);
    ctx.strokeStyle = colAccent + 'bb'; ctx.lineWidth = 1.0; ctx.stroke();
    ctx.restore();
    ctx.beginPath();
    ctx.arc(0, 0, Math.max(1.5, rad * 0.40), 0, Math.PI * 2);
    ctx.fillStyle = '#ffffffdd';
    ctx.fill();
  }
  ctx.restore();
}

function drawConstellation3D(ctx, cw, ch, cx, cy, R, proj, t, colA, colB, colC) {
  const mNodes = Array.isArray(constellationData.merkle_nodes) ? constellationData.merkle_nodes : [];
  const mis = constellationData.latest_mission;
  const rawList = (mis && Array.isArray(mis.nodes) && mis.nodes.length > 1)
    ? mis.nodes.map((n, i) => ({
        id: n.id, label: n.organ || n.title || n.id, kind: n.branch === 'rolled_back' ? 'ROLLBACK' : (n.branch === 'recovery' ? 'RECOVERY' : 'MISSION'),
        sha: n.sha256 || '', status: n.status, idx: i,
      }))
    : (mNodes.length ? mNodes.map((n, i) => ({ ...n, idx: i })) : [
        { id: 'g0', label: 'Genesis Root', kind: 'ORGAN', sha: 'merkle', status: 'VERIFIED', idx: 0 },
        { id: 'g1', label: 'Organ57 Foresight', kind: 'ORGAN', sha: 'l37', status: 'VERIFIED', idx: 1 },
        { id: 'g2', label: 'Pegasus Agentic', kind: 'AGENTIC', sha: 'peg', status: 'VERIFIED', idx: 2 },
        { id: 'g3', label: 'Organ58 Rollback', kind: 'MISSION', sha: 'o58', status: 'VERIFIED', idx: 3 },
      ]);

  // Subtle holographic orbital guide rings
  ctx.save();
  ctx.strokeStyle = 'rgba(56, 189, 248, 0.14)';
  ctx.lineWidth = 1;
  for (const rMul of [0.55, 0.92, 1.25]) {
    ctx.beginPath();
    ctx.ellipse(cx, cy, R * rMul, R * rMul * 0.44, 0, 0, Math.PI * 2);
    ctx.stroke();
  }

  // Place nodes along a 3D double-helix Merkle constellation spiral
  const pts = rawList.map((nd, idx) => {
    const frac = idx / Math.max(1, rawList.length - 1);
    const ang = idx * 0.88 + t * 0.18;
    const isRb = nd.status === 'ROLLED_BACK' || nd.kind === 'ROLLBACK';
    const rad = R * (isRb ? 1.22 : (0.52 + 0.52 * Math.sin(frac * Math.PI + 0.35)));
    const x3 = Math.cos(ang) * rad;
    const z3 = Math.sin(ang) * rad;
    const y3 = (frac - 0.5) * R * 1.35 + (isRb ? 18 : 0);
    const p = proj(x3, y3, z3);
    return { ...nd, ...p, isRb };
  });

  // Draw glowing hash-chain edges in sequence
  for (let i = 1; i < pts.length; i++) {
    const a = pts[i - 1], b = pts[i];
    ctx.beginPath();
    if (b.isRb) ctx.setLineDash([4, 4]); else ctx.setLineDash([]);
    ctx.moveTo(a.x, a.y);
    ctx.lineTo(b.x, b.y);
    ctx.strokeStyle = b.isRb ? 'rgba(248, 113, 113, 0.65)' : (b.kind === 'AGENTIC' ? 'rgba(56, 189, 248, 0.55)' : 'rgba(0, 245, 196, 0.48)');
    ctx.lineWidth = b.isRb ? 1.6 : 1.35;
    ctx.stroke();
  }
  ctx.setLineDash([]);

  // Painter-sort and render glowing 3D constellation stars
  const sorted = [...pts].sort((u, v) => v.z - u.z);
  sorted.forEach((p) => {
    const col = p.isRb ? '#f87171' : (p.kind === 'AGENTIC' ? '#38bdf8' : (p.kind === 'RECOVERY' ? '#fbbf24' : colA));
    const [rr, gg, bb] = _hexToRgb(col);
    const rad = Math.max(3.2, 6.2 * p.s);
    const glow = ctx.createRadialGradient(p.x, p.y, 0.5, p.x, p.y, rad * 3.4);
    glow.addColorStop(0, '#ffffff');
    glow.addColorStop(0.35, `rgba(${rr}, ${gg}, ${bb}, 0.88)`);
    glow.addColorStop(1, 'transparent');
    ctx.fillStyle = glow;
    ctx.beginPath(); ctx.arc(p.x, p.y, rad * 3.4, 0, Math.PI * 2); ctx.fill();
    if (p.s > 0.88) {
      ctx.font = '10px "JetBrains Mono", monospace';
      ctx.fillStyle = `rgba(226, 232, 240, ${Math.min(0.92, p.s * 0.85).toFixed(2)})`;
      ctx.fillText(`${String(p.label || '').slice(0, 18)}`, p.x + rad + 5, p.y + 3);
    }
  });

  // Minimalist spatial HUD header at bottom-left of canvas
  ctx.font = '10.5px "JetBrains Mono", monospace';
  ctx.fillStyle = 'rgba(148, 163, 184, 0.85)';
  ctx.fillText(`3D MERKLE & ORGAN 58 CONSTELLATION · ${pts.length} NODES · ROLLBACKS: ${constellationData.total_rollbacks || 0}`, 16, ch - 14);
  ctx.restore();
}

// Golden-spiral organic surface receptors (38 Fibonacci vertices + geodesic neighbor vascular fibers)
const BIO_MEMBRANE_NODES = (() => {
  const pts = [];
  const N = 38;
  const ga = Math.PI * (3 - Math.sqrt(5));
  for (let i = 0; i < N; i++) {
    const y = 1 - (i / (N - 1)) * 2;
    const r = Math.sqrt(Math.max(0, 1 - y * y));
    const th = ga * i;
    pts.push({ x: Math.cos(th) * r, y, z: Math.sin(th) * r, phase: i * 0.73 });
  }
  const edges = [];
  for (let i = 0; i < N; i++) {
    for (let j = i + 1; j < N; j++) {
      const d = Math.hypot(pts[i].x - pts[j].x, pts[i].y - pts[j].y, pts[i].z - pts[j].z);
      if (d < 0.76) edges.push([i, j, d]);
    }
  }
  const vesicles = [];
  for (let i = 0; i < 34; i++) {
    const a = i * 2.39996;
    const elev = ((i % 9) - 4) * 0.28;
    const rad = 0.24 + ((i * 37) % 62) * 0.011;
    vesicles.push({ a, elev, rad, spd: (i % 2 === 0 ? 1 : -1) * (0.14 + (i % 5) * 0.05), sz: 1.4 + (i % 4) * 0.65 });
  }
  return { pts, edges, vesicles };
})();

function drawLivingOrganism(t) {
  const canvas = document.getElementById('livingOrganismCanvas');
  if (!canvas || activeTab !== 'chat') return;
  const stage = document.getElementById('organismStage');
  if (!stage || stage.offsetParent === null) return;

  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const cw = canvas.clientWidth, ch = canvas.clientHeight;
  if (cw < 40 || ch < 40) return;
  if (canvas.width !== Math.round(cw * dpr) || canvas.height !== Math.round(ch * dpr)) {
    canvas.width = Math.round(cw * dpr);
    canvas.height = Math.round(ch * dpr);
  }
  const ctx = canvas.getContext('2d');
  ctx.save();
  ctx.scale(dpr, dpr);
  ctx.clearRect(0, 0, cw, ch);

  if (bioState.spin && !bioState.dragging) {
    bioState.yaw += isStreaming ? 0.0068 : 0.0024;
  }

  const cs = getComputedStyle(document.body);
  const tgtA = _hexToRgb((bioState.overridePigment && bioState.overridePigmentDecay > 0.05) ? bioState.overridePigment.a : ((cs.getPropertyValue('--bio-a') || '#00f5c4').trim()));
  const tgtB = _hexToRgb((bioState.overridePigment && bioState.overridePigmentDecay > 0.05) ? bioState.overridePigment.b : ((cs.getPropertyValue('--bio-b') || '#38bdf8').trim()));
  const tgtC = _hexToRgb((bioState.overridePigment && bioState.overridePigmentDecay > 0.05) ? bioState.overridePigment.c : ((cs.getPropertyValue('--bio-c') || '#818cf8').trim()));
  if (bioState.overridePigmentDecay > 0.01) bioState.overridePigmentDecay *= 0.997;
  if (bioState.typingPulse > 0.005) bioState.typingPulse *= 0.93;
  if (bioState.nutrientIntake > 0.004) bioState.nutrientIntake *= 0.945; else bioState.nutrientIntake = 0;
  if (bioState.nutrientWithdraw > 0.004) bioState.nutrientWithdraw *= 0.92; else bioState.nutrientWithdraw = 0;
  if (Math.abs(bioState.nutrientLeanX) > 0.003) bioState.nutrientLeanX *= 0.935; else bioState.nutrientLeanX = 0;
  if (Math.abs(bioState.nutrientLeanY) > 0.003) bioState.nutrientLeanY *= 0.935; else bioState.nutrientLeanY = 0;
  // 60fps fluid spring-damped RGB pigment interpolation (zero abrupt color snaps!)
  for (let cIdx = 0; cIdx < 3; cIdx++) {
    bioState.curRgbA[cIdx] += (tgtA[cIdx] - bioState.curRgbA[cIdx]) * 0.065;
    bioState.curRgbB[cIdx] += (tgtB[cIdx] - bioState.curRgbB[cIdx]) * 0.065;
    bioState.curRgbC[cIdx] += (tgtC[cIdx] - bioState.curRgbC[cIdx]) * 0.065;
  }
  const colA = _rgbToHex(bioState.curRgbA[0], bioState.curRgbA[1], bioState.curRgbA[2]);
  const colB = _rgbToHex(bioState.curRgbB[0], bioState.curRgbB[1], bioState.curRgbB[2]);
  const colC = _rgbToHex(bioState.curRgbC[0], bioState.curRgbC[1], bioState.curRgbC[2]);

  const cx = cw * 0.5 + (bioState.nutrientLeanX || 0) * 6.5;
  const cy = ch * 0.48 + (bioState.nutrientLeanY || 0) * 4.5;
  if (bioState.awakenBloom < 0.999) bioState.awakenBloom += (1.0 - bioState.awakenBloom) * 0.075;
  if (bioState.awakenSpinBoost > 0.001) {
    bioState.yaw += bioState.awakenSpinBoost;
    bioState.awakenSpinBoost *= 0.945;
  }
  const R = Math.min(cw, ch) * 0.295 * (0.64 + 0.36 * bioState.awakenBloom);
  const fov = R * 3.5;
  const cyaw = Math.cos(bioState.yaw), syaw = Math.sin(bioState.yaw);
  const cpitch = Math.cos(bioState.pitch), spitch = Math.sin(bioState.pitch);

  const proj = (x, y, z) => {
    const x1 = x * cyaw - z * syaw;
    const z1 = x * syaw + z * cyaw;
    const y2 = y * cpitch - z1 * spitch;
    const z2 = y * spitch + z1 * cpitch;
    const sc = fov / Math.max(40, fov + z2);
    return { x: cx + x1 * sc, y: cy + y2 * sc, z: z2, s: sc };
  };

  if (bioState.mode === 'xray3d') {
    drawCortexXRay3D(ctx, cw, ch, cx, cy, R, proj, t, colA, colB, colC);
    ctx.restore();
    return;
  }
  if (bioState.mode === 'cymatics') {
    drawCymaticsPlate(ctx, cw, ch, cx, cy, R, t, bioState.curRgbA, bioState.curRgbB, bioState.curRgbC);
    ctx.restore();
    return;
  }
  if (bioState.mode === 'dag3d') {
    drawConstellation3D(ctx, cw, ch, cx, cy, R, proj, t, colA, colB, colC);
    ctx.restore();
    return;
  }

  const isImmune = bioState.theme === 'immune';
  const isTension = bioState.theme === 'tension';
  // Live Silicon Metabolism (Organ 63 -> Organism Soma cadence & membrane energy)
  const govProf = String(bioState.governorProfile || 'AC_TURBO');
  const isEco = govProf === 'BATTERY_ECO';
  const isWatchdog = govProf === 'PRE_CRASH_WATCHDOG' || Boolean(bioState.watchdogAlert);
  const siliconCadence = isWatchdog ? 2.25 : (isEco ? 0.72 : 1.38);
  if (isWatchdog && (t - (bioState.lastWatchdogRipple || 0)) > 1.15) {
    bioState.lastWatchdogRipple = t;
    bioState.rings.push({ r: 0.16, alpha: 0.92, color: '#ff2e63' });
  }
  const typingBoost = bioState.typingPulse * 0.045;
  const nutReact = (bioState.nutrientIntake || 0) * 0.042 - (bioState.nutrientWithdraw || 0) * 0.024;
  const breath = 1.0 + typingBoost + nutReact + Math.sin(t * (isStreaming ? 3.2 : 1.35 * siliconCadence)) * (isStreaming ? 0.034 : (isEco ? 0.015 : 0.022));
  const morphAmp = (isImmune || isWatchdog ? 0.19 : (isTension ? 0.095 : (isEco ? 0.036 : 0.052))) + (bioState.nutrientIntake || 0) * 0.024;
  const morphFreq = (isImmune || isWatchdog) ? 6.0 : (isTension ? 4.0 : 3.0);

  // 0. Live Silicon Metabolism Ring (Organ 63) & Organ 64 Pre-Turn Risk Aura Halo
  ctx.save();
  const silCol = isWatchdog ? '#ff2e63' : (isEco ? '#f59e0b' : '#00f5c4');
  const silR = R * (1.07 + 0.02 * Math.sin(t * 2.4 * siliconCadence));
  ctx.beginPath();
  ctx.arc(cx, cy, silR, 0, Math.PI * 2);
  ctx.strokeStyle = silCol + (isWatchdog ? '99' : (isEco ? '55' : '42'));
  ctx.lineWidth = isWatchdog ? 2.2 : (isEco ? 1.5 : 1.2);
  ctx.setLineDash(isEco ? [8, 7] : (isWatchdog ? [4, 4] : [18, 6]));
  ctx.lineDashOffset = -t * (isWatchdog ? 28 : (isEco ? 6 : 16));
  ctx.stroke();
  ctx.setLineDash([]);

  // Organ 64 Pre-Turn Risk Aura (previews VERIFIED_CALM / EXPLORATORY_WATCH / GUARDED_RISK before token #1!)
  const o64Col = bioState.o64Regime === 'GUARDED_RISK'
    ? '#fb7185'
    : (bioState.o64Regime === 'EXPLORATORY_WATCH' ? '#fbbf24' : (bioState.o64AuraHue === 'emerald' ? '#34d399' : '#38bdf8'));
  const o64Alpha = Math.max(0.12, Math.min(0.62, Number(bioState.o64Intensity || 0.16) * 0.65));
  const o64R = R * (1.23 + 0.025 * Math.cos(t * 1.9));
  const o64Grad = ctx.createRadialGradient(cx, cy, R * 1.02, cx, cy, o64R * 1.12);
  o64Grad.addColorStop(0, 'transparent');
  o64Grad.addColorStop(0.55, o64Col + Math.round(o64Alpha * 165).toString(16).padStart(2, '0'));
  o64Grad.addColorStop(1, 'transparent');
  ctx.fillStyle = o64Grad;
  ctx.beginPath(); ctx.arc(cx, cy, o64R * 1.12, 0, Math.PI * 2); ctx.fill();
  ctx.restore();

  // Subtle embedded Chladni nodal harmonics shimmering inside the living cytoplasm!
  const cymModes = Array.isArray(bioState.cymatics?.modes) ? bioState.cymatics.modes : [{ m: 4, n: 2, amp: 1.0, phase: 0.0 }];
  const cymM = Math.max(2, Number(cymModes[0]?.m || 4));
  ctx.save();
  ctx.strokeStyle = colA + '1e';
  ctx.lineWidth = 1.0;
  for (let ringI = 1; ringI <= 2; ringI++) {
    ctx.beginPath();
    const baseRR = R * (0.38 + ringI * 0.25) * breath;
    for (let i = 0; i <= 72; i++) {
      const a = (i / 72) * Math.PI * 2;
      const nod = Math.cos(cymM * a + t * (ringI === 1 ? 0.55 : -0.40)) * (0.14 + bioState.typingPulse * 0.08);
      const rr = baseRR * (1.0 + nod);
      const x = cx + Math.cos(a) * rr, y = cy + Math.sin(a) * rr;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.closePath(); ctx.stroke();
  }
  ctx.restore();

  // 1. Law 32 Conformal Uncertainty Corona Halo (physical thickness == glued conformal width!)
  const wNorm = Math.max(0.03, Math.min(0.48, bioState.coronaWidth));
  const coronaIn = R * 0.96;
  const coronaOut = R * (1.12 + wNorm * 0.98);
  const corGrad = ctx.createRadialGradient(cx, cy, coronaIn, cx, cy, coronaOut);
  corGrad.addColorStop(0, colA + '00');
  corGrad.addColorStop(0.32, colA + '32');
  corGrad.addColorStop(0.68, colB + '18');
  corGrad.addColorStop(1, 'transparent');
  ctx.fillStyle = corGrad;
  ctx.beginPath(); ctx.arc(cx, cy, coronaOut, 0, Math.PI * 2); ctx.fill();

  // 1b. Subtle Cellular Endocytosis Reception Blush & Inner Nutrient Luminescence (v29.0)
  if ((bioState.nutrientIntake || 0) > 0.015) {
    const glowR = R * (0.68 + bioState.nutrientIntake * 0.34);
    const nGrad = ctx.createRadialGradient(cx, cy, R * 0.08, cx, cy, glowR);
    nGrad.addColorStop(0, colA + Math.round(Math.min(0.28, bioState.nutrientIntake * 0.24) * 255).toString(16).padStart(2, '0'));
    nGrad.addColorStop(0.6, colB + Math.round(Math.min(0.14, bioState.nutrientIntake * 0.12) * 255).toString(16).padStart(2, '0'));
    nGrad.addColorStop(1, 'transparent');
    ctx.fillStyle = nGrad;
    ctx.beginPath(); ctx.arc(cx, cy, glowR, 0, Math.PI * 2); ctx.fill();
  }
  if (Array.isArray(bioState.intakeBlush) && bioState.intakeBlush.length) {
    for (let bi = bioState.intakeBlush.length - 1; bi >= 0; bi--) {
      const b = bioState.intakeBlush[bi];
      b.r += b.retract ? 0.008 : 0.014;
      b.alpha *= b.retract ? 0.90 : 0.92;
      if (b.alpha < 0.025) { bioState.intakeBlush.splice(bi, 1); continue; }
      const rimR = R * breath * 0.97;
      const bx = cx + Math.cos(b.ang) * rimR;
      const by = cy + Math.sin(b.ang) * rimR;
      const rad = Math.max(6, R * b.r * 1.45);
      const bGrad = ctx.createRadialGradient(bx, by, 0, bx, by, rad);
      bGrad.addColorStop(0, b.color);
      bGrad.addColorStop(1, 'transparent');
      ctx.save();
      ctx.globalAlpha = b.alpha * 0.55;
      ctx.fillStyle = bGrad;
      ctx.beginPath(); ctx.arc(bx, by, rad, 0, Math.PI * 2); ctx.fill();
      ctx.restore();
    }
  }

  // 2. Translucent Organic Lipid Bilayer Cell Silhouette (Spherical-Harmonic Breathing Rim!)
  const drawOrganicRim = (scaleMul, strokeCol, fillCol, lineW, phaseOff) => {
    ctx.beginPath();
    const steps = 96;
    for (let i = 0; i <= steps; i++) {
      const a = (i / steps) * Math.PI * 2;
      const h1 = Math.sin(a * morphFreq + t * 1.65 + phaseOff) * morphAmp * 0.62;
      const h2 = Math.cos(a * (morphFreq + 2) - t * 1.25 + phaseOff) * morphAmp * 0.36;
      const spike = isImmune ? Math.pow(Math.max(0, Math.sin(a * 9 + t * 2.8)), 4) * 0.16 : 0;
      const rr = R * scaleMul * breath * (1.0 + h1 + h2 + spike);
      const x = cx + Math.cos(a) * rr, y = cy + Math.sin(a) * rr;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.closePath();
    if (fillCol) { ctx.fillStyle = fillCol; ctx.fill(); }
    if (strokeCol) { ctx.strokeStyle = strokeCol; ctx.lineWidth = lineW; ctx.stroke(); }
  };

  const cytoGrad = ctx.createRadialGradient(cx, cy, R * 0.08, cx, cy, R * 1.08);
  cytoGrad.addColorStop(0, colA + '22');
  cytoGrad.addColorStop(0.55, colB + '0d');
  cytoGrad.addColorStop(0.88, colA + '26');
  cytoGrad.addColorStop(1, colA + '06');
  drawOrganicRim(1.03, colA + '66', cytoGrad, 1.8, 0.0);
  drawOrganicRim(0.95, colB + '33', null, 1.0, 1.4);

  ctx.save();
  ctx.globalCompositeOperation = 'lighter';

  // 3. Organic Fibonacci Myelin Vascular Network & Surface Cilia
  const memProj = BIO_MEMBRANE_NODES.pts.map((pt) => {
    const ripple = 1.0 + morphAmp * 0.75 * Math.sin(pt.x * morphFreq + pt.y * morphFreq + t * 1.7 + pt.phase);
    const spike = isImmune ? Math.max(0, Math.sin(pt.phase * 3.1 + t * 3.2)) * 0.15 : 0;
    const rr = R * breath * (ripple + spike);
    return { p: proj(pt.x * rr, pt.y * rr, pt.z * rr), pt, rr };
  });
  BIO_MEMBRANE_NODES.edges.forEach(([i, j], eIdx) => {
    const a = memProj[i].p, b = memProj[j].p;
    const front = (a.z + b.z) < 25;
    const pulseWave = 0.5 + 0.5 * Math.sin(t * 2.6 - eIdx * 0.35);
    const alphaHex = front ? (pulseWave > 0.72 ? '44' : '24') : '10';
    ctx.beginPath();
    const mx = (a.x + b.x) * 0.5 + (cx - (a.x + b.x) * 0.5) * 0.08;
    const my = (a.y + b.y) * 0.5 + (cy - (a.y + b.y) * 0.5) * 0.08;
    ctx.moveTo(a.x, a.y);
    ctx.quadraticCurveTo(mx, my, b.x, b.y);
    ctx.strokeStyle = (pulseWave > 0.72 ? colA : colB) + alphaHex;
    ctx.lineWidth = front ? 1.15 : 0.65;
    ctx.stroke();
  });
  memProj.forEach((m) => {
    if (m.p.z > 20) return;
    ctx.beginPath();
    ctx.arc(m.p.x, m.p.y, (isImmune ? 2.6 : 1.7) * m.p.s, 0, Math.PI * 2);
    ctx.fillStyle = colA + '55';
    ctx.fill();
  });

  // 4. Cytoplasmic Ribosome Micro-Vesicles & Double-Helical Merkle Strand
  BIO_MEMBRANE_NODES.vesicles.forEach((v) => {
    const ang = v.a + t * v.spd;
    const rr = R * v.rad;
    const p = proj(rr * Math.cos(v.elev) * Math.cos(ang), rr * Math.sin(v.elev), rr * Math.cos(v.elev) * Math.sin(ang));
    ctx.beginPath();
    ctx.arc(p.x, p.y, v.sz * p.s, 0, Math.PI * 2);
    ctx.fillStyle = (p.z < 0 ? colA : colC) + '44';
    ctx.fill();
  });

  for (let strand = 0; strand < 2; strand++) {
    ctx.beginPath();
    for (let s = 0; s <= 32; s++) {
      const f = (s / 32) * 2 - 1;
      const ang = f * 5.2 + t * 1.1 + strand * Math.PI;
      const hr = R * 0.24 * Math.sqrt(Math.max(0.15, 1.0 - f * f * 0.75));
      const p = proj(Math.cos(ang) * hr, f * R * 0.42, Math.sin(ang) * hr);
      if (s === 0) ctx.moveTo(p.x, p.y); else ctx.lineTo(p.x, p.y);
    }
    ctx.strokeStyle = (strand === 0 ? colA : colC) + '55';
    ctx.lineWidth = 1.25;
    ctx.stroke();
  }

  // 5. Primary Soma / Nucleus A (Qwen4-35B-A3B GPU MoE, k=8 branching dendritic filaments!)
  const qCoreR = R * 0.24 * (1.0 + Math.sin(t * 2.4) * 0.06);
  const coreGrad = ctx.createRadialGradient(cx, cy, 2, cx, cy, qCoreR * 2.35);
  coreGrad.addColorStop(0, '#ffffffdd');
  coreGrad.addColorStop(0.24, colA + 'bb');
  coreGrad.addColorStop(0.58, colB + '42');
  coreGrad.addColorStop(1, 'transparent');
  ctx.fillStyle = coreGrad;
  ctx.beginPath(); ctx.arc(cx, cy, qCoreR * 2.35, 0, Math.PI * 2); ctx.fill();

  for (let k = 0; k < 8; k++) {
    const baseLon = (k / 8) * Math.PI * 2 + t * 0.22;
    const baseLat = Math.sin(k * 1.7 + t * 0.65) * 0.68;
    let tipP = null;
    ctx.beginPath();
    for (let s = 0; s <= 14; s++) {
      const f = s / 14;
      const rStep = R * (0.12 + f * 0.80);
      const wig = Math.sin(f * 6.5 - t * (isStreaming ? 5.2 : 2.8) + k) * 0.16 * f;
      const lon = baseLon + wig, lat = baseLat + Math.cos(f * 4.8 + t * 2.0 + k) * 0.12 * f;
      const p = proj(rStep * Math.cos(lat) * Math.cos(lon), rStep * Math.sin(lat), rStep * Math.cos(lat) * Math.sin(lon));
      if (s === 0) ctx.moveTo(p.x, p.y); else ctx.lineTo(p.x, p.y);
      if (s === 14) tipP = p;
    }
    ctx.strokeStyle = colA + (isStreaming ? '99' : '58');
    ctx.lineWidth = isStreaming ? 1.9 : 1.3;
    ctx.stroke();
    if (tipP) {
      ctx.beginPath(); ctx.arc(tipP.x, tipP.y, (isStreaming ? 3.4 : 2.2) * tipP.s, 0, Math.PI * 2);
      ctx.fillStyle = '#ffffffaa'; ctx.fill();
    }
  }

  // 6. Endosymbiont Organelle B (Mamba-370M CPU SSM bioluminescent mitochondrion with cristae!)
  const mOrbitR = R * (0.46 + Math.min(0.42, bioState.dGeo * 0.15 + bioState.ssmShift * 0.42));
  const mAng = -t * (0.78 + bioState.ssmShift * 1.4);
  const mx = mOrbitR * Math.cos(mAng), my = mOrbitR * 0.32 * Math.sin(mAng * 1.3), mz = mOrbitR * Math.sin(mAng);
  const mProj = proj(mx, my, mz);
  ctx.beginPath();
  for (let i = 0; i <= 32; i++) {
    const f = i / 32;
    const a2 = mAng - f * 1.55;
    const coil = Math.sin(f * 20.0 + t * 4.2) * R * 0.062 * (1.0 - f * 0.45);
    const p = proj(
      mOrbitR * Math.cos(a2) + coil * Math.sin(a2),
      mOrbitR * 0.32 * Math.sin(a2 * 1.3) + coil,
      mOrbitR * Math.sin(a2) - coil * Math.cos(a2)
    );
    if (i === 0) ctx.moveTo(p.x, p.y); else ctx.lineTo(p.x, p.y);
  }
  ctx.strokeStyle = colC + 'bb';
  ctx.lineWidth = 2.2;
  ctx.stroke();
  const mGrad = ctx.createRadialGradient(mProj.x, mProj.y, 1, mProj.x, mProj.y, 21 * mProj.s);
  mGrad.addColorStop(0, '#ffffffee');
  mGrad.addColorStop(0.38, colC + 'dd');
  mGrad.addColorStop(1, 'transparent');
  ctx.fillStyle = mGrad;
  ctx.beginPath(); ctx.arc(mProj.x, mProj.y, 21 * mProj.s, 0, Math.PI * 2); ctx.fill();

  for (let b = -1; b <= 1; b += 2) {
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    const spread = (14 + (1.0 - bioState.agreeJs) * 32) * b;
    const midX = (cx + mProj.x) * 0.5 + Math.sin(t * 4.2 + b) * spread;
    const midY = (cy + mProj.y) * 0.5 + Math.cos(t * 3.8 + b) * spread;
    ctx.quadraticCurveTo(midX, midY, mProj.x, mProj.y);
    ctx.strokeStyle = (bioState.agreeJs < 0.72 ? '#fbbf24' : colA) + (b === 1 ? '88' : '44');
    ctx.lineWidth = (b === 1 ? 1.8 : 1.0) + (1.0 - bioState.agreeJs) * 2.0;
    ctx.stroke();
  }

  // 6b. Endosymbiont Organelle C (v39.0 AMD XDNA 2 NPU 3rd Orbital Ultraviolet/Violet Halo & Nucleus, 0 MB VRAM!)
  bioState.npuPulse = Math.max(0.18, (bioState.npuPulse || 0.2) * 0.988);
  bioState.npuVoiceLevel = Math.max(0.0, (bioState.npuVoiceLevel || 0) * 0.94);
  const npuAlert = bioState.npuVerdict === 'INJECTION_ALERT';
  const npuRagHit = bioState.npuVerdict === 'GROUNDED_BY_RAG';
  const uvMain = npuAlert ? '#ff2e63' : (npuRagHit ? '#f0abfc' : '#c084fc');
  const uvEdge = npuAlert ? '#fb7185' : '#a855f7';
  const npuOrbitR = R * (0.78 + bioState.npuVoiceLevel * 0.08);
  const npuAng = t * (0.62 + bioState.npuPulse * 0.85) + 1.1;
  const tilt = 1.08; // ~62 deg polar orbital inclination orthogonal to Mamba's equatorial plane
  ctx.save();
  ctx.beginPath();
  for (let i = 0; i <= 56; i++) {
    const a = (i / 56) * Math.PI * 2;
    const waveMod = bioState.npuVoiceLevel > 0.02
      ? (Math.sin(a * 12.0 + t * 9.0) * R * 0.045 * bioState.npuVoiceLevel)
      : (Math.sin(a * 6.0 - t * 2.2) * R * 0.012 * bioState.npuPulse);
    const rr = npuOrbitR + waveMod;
    const rx = rr * Math.cos(a);
    const ry = rr * Math.sin(a) * Math.sin(tilt);
    const rz = rr * Math.sin(a) * Math.cos(tilt);
    const p = proj(rx, ry, rz);
    if (i === 0) ctx.moveTo(p.x, p.y); else ctx.lineTo(p.x, p.y);
  }
  ctx.closePath();
  ctx.strokeStyle = uvEdge + (bioState.npuPulse > 0.45 || bioState.npuVoiceLevel > 0.04 ? 'aa' : '48');
  ctx.lineWidth = 1.25 + bioState.npuPulse * 1.3 + bioState.npuVoiceLevel * 1.8;
  ctx.stroke();

  const nx = npuOrbitR * Math.cos(npuAng);
  const ny = npuOrbitR * Math.sin(npuAng) * Math.sin(tilt);
  const nz = npuOrbitR * Math.sin(npuAng) * Math.cos(tilt);
  const nProj = proj(nx, ny, nz);
  const npuRad = (13 + bioState.npuPulse * 8 + bioState.npuVoiceLevel * 9) * nProj.s;
  const nGrad = ctx.createRadialGradient(nProj.x, nProj.y, 1, nProj.x, nProj.y, npuRad * 1.9);
  nGrad.addColorStop(0, '#fffffffa');
  nGrad.addColorStop(0.34, uvMain + 'ee');
  nGrad.addColorStop(0.72, uvEdge + '55');
  nGrad.addColorStop(1, 'transparent');
  ctx.fillStyle = nGrad;
  ctx.beginPath(); ctx.arc(nProj.x, nProj.y, npuRad * 1.9, 0, Math.PI * 2); ctx.fill();

  // Ultraviolet witness filament to Qwen4 Soma when NPU pulses (RAG recall, 3rd witness, or Whisper voice)
  if (bioState.npuPulse > 0.34 || bioState.npuVoiceLevel > 0.04 || npuAlert) {
    ctx.beginPath();
    ctx.moveTo(nProj.x, nProj.y);
    ctx.quadraticCurveTo((nProj.x + cx) * 0.5 + Math.cos(t * 5) * 16, (nProj.y + cy) * 0.5 - Math.sin(t * 5) * 16, cx, cy);
    ctx.strokeStyle = uvMain + (npuAlert ? 'cc' : '78');
    ctx.lineWidth = 1.2 + bioState.npuPulse * 1.4;
    ctx.stroke();
  }

  // 6c. Organ 66 v39.5 Live Typed H^1 Cross-Substrate Disagreement Beam (GPU <-> CPU <-> NPU)
  if (Array.isArray(bioState.h1Pair) && bioState.h1Pair.length === 2 && bioState.h1Class && bioState.h1Class !== 'HARMONIC') {
    const subCoords = { GPU: { x: cx, y: cy }, CPU: { x: mProj.x, y: mProj.y }, NPU: { x: nProj.x, y: nProj.y } };
    const pA = subCoords[bioState.h1Pair[0]];
    const pB = subCoords[bioState.h1Pair[1]];
    if (pA && pB) {
      const isHaz = bioState.h1Class === 'HAZARDOUS_OBSTRUCTION';
      const h1Col = isHaz ? '#ff2e63' : '#fbbf24';
      const mx = (pA.x + pB.x) * 0.5 + Math.sin(t * 7.5) * (isHaz ? 14 : 7);
      const my = (pA.y + pB.y) * 0.5 - Math.cos(t * 6.5) * (isHaz ? 14 : 7);
      ctx.save();
      ctx.beginPath();
      ctx.moveTo(pA.x, pA.y);
      ctx.quadraticCurveTo(mx, my, pB.x, pB.y);
      ctx.setLineDash(isHaz ? [6, 4] : [4, 5]);
      ctx.lineDashOffset = -t * 28;
      ctx.strokeStyle = h1Col;
      ctx.lineWidth = isHaz ? 2.6 : 1.9;
      ctx.shadowColor = h1Col;
      ctx.shadowBlur = isHaz ? 16 : 10;
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.font = 'bold 9.5px ui-monospace, Consolas, monospace';
      ctx.fillStyle = h1Col;
      ctx.textAlign = 'center';
      ctx.fillText(`H1 ${bioState.h1Pair[0]}<>${bioState.h1Pair[1]}`, mx, my - 6);
      ctx.restore();
    }
  }
  ctx.restore();

  // 7. Organ 46 Cellular Sheaf 5 Ganglia + 7 Tensile Myelin Filaments
  const svPts = SHEAF_VERTICES_3D.map((v) => {
    const rr = R * 0.94;
    return {
      ...v,
      p: proj(rr * Math.cos(v.lat) * Math.cos(v.lon), rr * Math.sin(v.lat), rr * Math.cos(v.lat) * Math.sin(v.lon)),
    };
  });
  const showSheafDetail = bioState.mode === 'sheaf';
  const edgeHitTargets = [];
  SHEAF_EDGE_PAIRS.forEach(([u, v, ename, legacyName]) => {
    const eObj = (bioState.sheafEdges || []).find((x) => x.edge === ename || x.edge === legacyName) || {
      edge: ename,
      u: svPts[u].label,
      v: svPts[v].label,
      energy: ename === bioState.dominantEdge ? bioState.sheafEnergy : 0.04,
      residual: 0.0,
    };
    const eVal = Number(eObj.energy || 0);
    const hot = eVal > 0.28 || ((ename === bioState.dominantEdge || legacyName === bioState.dominantEdge) && bioState.sheafEnergy > 0.32);
    if (!showSheafDetail && !hot) return;
    const isEdgeHov = bioState.hoverKey === `__SHEAF_EDGE__:${ename}`;
    ctx.beginPath();
    ctx.moveTo(svPts[u].p.x, svPts[u].p.y);
    ctx.lineTo(svPts[v].p.x, svPts[v].p.y);
    ctx.strokeStyle = isEdgeHov ? '#ffffff' : (hot ? (isImmune ? '#ff2e63ee' : '#fbbf24dd') : (colB + '77'));
    ctx.lineWidth = isEdgeHov ? 3.4 : (hot ? 2.6 : 1.4);
    ctx.stroke();
    edgeHitTargets.push({
      key: `__SHEAF_EDGE__:${ename}`,
      title: `Sheaf Edge: ${ename}`,
      meta: `${eObj.u || svPts[u].label} <-> ${eObj.v || svPts[v].label} | E=${eVal.toFixed(3)}`,
      hint: 'Click to expand cross-species divergence breakdown',
      x1: svPts[u].p.x, y1: svPts[u].p.y,
      x2: svPts[v].p.x, y2: svPts[v].p.y,
      edgeObj: eObj,
    });
  });
  bioState.lastEdgeHitTargets = edgeHitTargets;
  svPts.forEach((sv) => {
    if (bioState.mode === 'organs') return;
    ctx.beginPath();
    ctx.arc(sv.p.x, sv.p.y, (showSheafDetail ? 6.0 : 3.8) * sv.p.s, 0, Math.PI * 2);
    ctx.fillStyle = colA;
    ctx.fill();
    if (showSheafDetail) {
      ctx.font = '10px ui-monospace, Consolas, monospace';
      ctx.fillStyle = '#f1f5f9dd';
      ctx.textAlign = 'center';
      ctx.fillText(sv.label, sv.p.x, sv.p.y - 10);
    }
  });

  // 7b. Temporal Sheaf Persistence Halo + Active Inference Structural Novelty Diffraction Mist (v27.0)
  if (bioState.h1Persistence >= 2) {
    const pArcs = Math.min(6, bioState.h1Persistence);
    const pCol = bioState.h1Persistence >= 3 ? '#ff2e63cc' : '#fbbf24bb';
    for (let k = 0; k < pArcs; k++) {
      const a0 = t * 0.45 + (k / pArcs) * Math.PI * 2;
      ctx.beginPath();
      ctx.arc(cx, cy, R * (1.16 + 0.03 * Math.sin(t * 3.0 + k)), a0, a0 + 0.55);
      ctx.strokeStyle = pCol;
      ctx.lineWidth = bioState.h1Persistence >= 3 ? 2.6 : 1.7;
      ctx.stroke();
    }
  }
  if (bioState.structuralNovelty >= 0.42) {
    const nAlpha = Math.min(0.45, (bioState.structuralNovelty - 0.35) * 0.72);
    const mistG = ctx.createRadialGradient(cx, cy, R * 0.95, cx, cy, R * 1.56);
    mistG.addColorStop(0, 'transparent');
    mistG.addColorStop(0.55, `rgba(192, 132, 252, ${nAlpha.toFixed(3)})`);
    mistG.addColorStop(0.82, `rgba(56, 189, 248, ${(nAlpha * 0.65).toFixed(3)})`);
    mistG.addColorStop(1, 'transparent');
    ctx.fillStyle = mistG;
    ctx.beginPath(); ctx.arc(cx, cy, R * 1.56, 0, Math.PI * 2); ctx.fill();
  }

  // 7c. Keystroke Bioluminescent Nerve Impulses crossing from Chat Seam (x=0) -> Soma Core
  for (let i = bioState.seamPulses.length - 1; i >= 0; i--) {
    const sp = bioState.seamPulses[i];
    sp.prog += sp.spd;
    if (sp.prog >= 1.0) { bioState.seamPulses.splice(i, 1); continue; }
    const sy = ch * sp.yFrac;
    const ctrlX = cx * 0.48, ctrlY = (sy + cy) * 0.5 + sp.bend;
    const u = sp.prog, iu = 1.0 - u;
    const px = iu * iu * 0 + 2 * iu * u * ctrlX + u * u * cx;
    const py = iu * iu * sy + 2 * iu * u * ctrlY + u * u * cy;
    ctx.beginPath();
    ctx.moveTo(0, sy);
    ctx.quadraticCurveTo(ctrlX, ctrlY, cx, cy);
    ctx.strokeStyle = colA + '22';
    ctx.lineWidth = 1.0;
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(px, py, 3.6 * (1.0 - u * 0.4), 0, Math.PI * 2);
    ctx.fillStyle = '#ffffffdd';
    ctx.fill();
  }

  // 8. 23 Living Microscopic Organelles (Metabolic Scaling + 4 Cell Anatomies + Peristaltic Vascular Veins + Hover Inspector!)
  const hitTargets = [
    {
      key: '__SOMA__',
      title: 'Qwen4-35B-A3B Primary Nucleus',
      meta: `GPU MoE (k=8) · ${bioState.governorProfile} · O64 ${bioState.o64Regime} · Sheaf E=${bioState.sheafEnergy.toFixed(2)}`,
      hint: 'Click to open live Token MRI / Law 34-35 trajectory · Drag to rotate',
      x: cx, y: cy, r: Math.max(26, qCoreR * 1.25), probe: null,
    },
    {
      key: '__MAMBA__',
      title: 'Mamba-370M CPU Sentinel',
      meta: `Air-Gapped 0MB VRAM · Shift=${bioState.ssmShift.toFixed(2)} · Agree=${Math.round(bioState.agreeJs * 100)}%`,
      hint: 'Click to inspect Organ 50 48L SVD spectrum & Organ 60 clause attribution',
      x: mProj.x, y: mProj.y, r: Math.max(18, 22 * mProj.s), probe: 'Invoke Organ50_CortexXRay right now to run a live 48-layer Mamba SVD spectral scan.',
    },
    {
      key: '__NPU__',
      title: `AMD XDNA 2 NPU (${bioState.npuSubstrate || '50 TOPS'})`,
      meta: `3rd Nucleus · RAG=${bioState.npuRagChunks} chunks · Witness=${bioState.npuVerdict} · 0 MB VRAM`,
      hint: 'Click to inspect XDNA 2 NPU, Hybrid RAG & Whisper STT',
      x: nProj.x, y: nProj.y, r: Math.max(18, npuRad * 1.5), probe: 'Invoke Organ65_HybridRAG right now to report AMD XDNA 2 NPU status, local Hybrid RAG index, and 3rd witness alerts.',
    },
  ];
  const cvsRect = canvas.getBoundingClientRect();
  const satPoints = ORG_SATELLITES.map((sat, idx) => {
    const pulse = bioState.organPulse[sat.id] || 0;
    if (pulse > 0.006) bioState.organPulse[sat.id] = pulse * 0.991;
    const metab = bioState.organMetabolism[sat.id];
    const restScale = metab && typeof metab.metabolic_scale === 'number'
      ? Math.max(0.72, Math.min(1.28, metab.metabolic_scale))
      : (bioState.firedOrgans.has(sat.id) ? 1.06 : 0.78);
    const targetScale = restScale + pulse * 2.85;
    const curScale = (bioState.organScale[sat.id] || restScale);
    bioState.organScale[sat.id] = curScale + (targetScale - curScale) * 0.11;
    // Active firing organelle blooms and glides inward from 1.36R -> 1.02R to dock with the Soma!
    const satOrbitR = R * (1.36 - pulse * 0.34);
    const a = (idx / ORG_SATELLITES.length) * Math.PI * 2 + t * 0.10;
    const tilt = Math.sin(idx * 1.15) * 0.40;
    const p = proj(satOrbitR * Math.cos(tilt) * Math.cos(a), satOrbitR * Math.sin(tilt), satOrbitR * Math.cos(tilt) * Math.sin(a));
    bioState.organScreenPos[sat.id] = { x: cvsRect.left + p.x, y: cvsRect.top + p.y };
    return { sat, idx, p, pulse, scale: bioState.organScale[sat.id], metab };
  });

  // Gossamer interconnected synaptic perimeter web linking neighboring organelles + nearest sheaf ganglia!
  for (let i = 0; i < satPoints.length; i++) {
    const cur = satPoints[i], nxt = satPoints[(i + 1) % satPoints.length];
    const webGlow = Math.max(cur.pulse, nxt.pulse);
    ctx.beginPath();
    const wmx = (cur.p.x + nxt.p.x) * 0.5 + (cx - (cur.p.x + nxt.p.x) * 0.5) * 0.14;
    const wmy = (cur.p.y + nxt.p.y) * 0.5 + (cy - (cur.p.y + nxt.p.y) * 0.5) * 0.14;
    ctx.moveTo(cur.p.x, cur.p.y);
    ctx.quadraticCurveTo(wmx, wmy, nxt.p.x, nxt.p.y);
    ctx.strokeStyle = webGlow > 0.12 ? (colA + '55') : (colB + '16');
    ctx.lineWidth = webGlow > 0.12 ? 1.4 : 0.65;
    ctx.stroke();
    if (i % 4 === 0 && svPts[i % svPts.length]) {
      const svp = svPts[i % svPts.length].p;
      ctx.beginPath(); ctx.moveTo(cur.p.x, cur.p.y);
      ctx.quadraticCurveTo((cur.p.x + svp.x) * 0.5, (cur.p.y + svp.y) * 0.5, svp.x, svp.y);
      ctx.strokeStyle = colC + '1a'; ctx.lineWidth = 0.72; ctx.stroke();
    }
  }

  satPoints.forEach(({ sat, idx, p, pulse, scale, metab }) => {
    const pig = ORGAN_PIGMENTS[sat.kind] || ORGAN_PIGMENTS.math;
    const baseRad = (bioState.mode === 'organs' ? 5.2 : 3.5) * p.s;
    const rad = baseRad * scale;
    const isHov = bioState.hoverKey === sat.id;

    hitTargets.push({
      key: sat.id,
      title: `${sat.id} (${sat.short})`,
      meta: `${pig.label} · Status: ${metab ? metab.status : (pulse > 0.1 ? 'ACTIVE' : 'DORMANT')} · Calls: ${metab ? metab.calls : (bioState.firedOrgans.has(sat.id) ? 1 : 0)}`,
      hint: sat.id === 'Organ50_CortexXRay' ? 'Click to open 48L X-Ray 3D' : (sat.id === 'Organ51_Cymatics' ? 'Click to open Chladni Cymatics' : 'Click to stage live probe in chat'),
      x: p.x, y: p.y, r: Math.max(14, rad * 1.9), probe: sat.probe || null,
    });

    if (pulse > 0.06) {
      // 3-strand peristaltic vascular umbilical veins docking active organelle <-> Soma AND Mamba!
      for (let strand = -1; strand <= 1; strand++) {
        ctx.beginPath();
        ctx.moveTo(p.x, p.y);
        const waveOff = (17 * strand + Math.sin(t * 9.0 + idx + strand * 2.1) * 11) * pulse;
        const bx = (p.x + cx) * 0.5 + waveOff;
        const by = (p.y + cy) * 0.5 - waveOff * 0.7;
        ctx.quadraticCurveTo(bx, by, cx, cy);
        ctx.strokeStyle = (strand === 0 ? pig.a : pig.b) + (strand === 0 ? 'e0' : '66');
        ctx.lineWidth = (strand === 0 ? 2.7 : 1.15) * pulse + 0.6;
        ctx.stroke();
      }
      // Secondary lock-on filament to Mamba mitochondrion
      ctx.beginPath(); ctx.moveTo(p.x, p.y);
      ctx.quadraticCurveTo((p.x + mProj.x) * 0.5, (p.y + mProj.y) * 0.5, mProj.x, mProj.y);
      ctx.strokeStyle = pig.c + '77'; ctx.lineWidth = 1.2 * pulse + 0.4; ctx.stroke();

      // 3 peristaltic fluid light boluses flowing along the vascular umbilical cord!
      for (let bIdx = 0; bIdx < 3; bIdx++) {
        const pktF = (t * 1.85 + idx * 0.27 + bIdx * 0.333) % 1.0;
        const iu = 1.0 - pktF;
        const bmx = (p.x + cx) * 0.5 + Math.sin(t * 9.0 + idx) * 10 * pulse;
        const bmy = (p.y + cy) * 0.5 - Math.sin(t * 9.0 + idx) * 7 * pulse;
        const pkx = iu * iu * p.x + 2 * iu * pktF * bmx + pktF * pktF * cx;
        const pky = iu * iu * p.y + 2 * iu * pktF * bmy + pktF * pktF * cy;
        ctx.beginPath(); ctx.arc(pkx, pky, (3.2 - bIdx * 0.45) * pulse + 1.1, 0, Math.PI * 2);
        ctx.fillStyle = bIdx === 0 ? '#ffffffee' : (pig.a + 'dd'); ctx.fill();
      }

      // Expanding bioluminescent halo & cymatic resonance ring around the active organelle!
      const oGrad = ctx.createRadialGradient(p.x, p.y, rad * 0.25, p.x, p.y, rad * 2.9);
      oGrad.addColorStop(0, '#ffffffcc');
      oGrad.addColorStop(0.38, pig.a + 'aa');
      oGrad.addColorStop(0.75, pig.b + '33');
      oGrad.addColorStop(1, 'transparent');
      ctx.fillStyle = oGrad;
      ctx.beginPath(); ctx.arc(p.x, p.y, rad * 2.9, 0, Math.PI * 2); ctx.fill();

      ctx.beginPath();
      ctx.arc(p.x, p.y, rad * (1.55 + Math.sin(t * 7.0 + idx) * 0.18), 0, Math.PI * 2);
      ctx.strokeStyle = pig.a + 'aa'; ctx.lineWidth = 1.4; ctx.stroke();
    }

    drawMicroscopicOrganelle(ctx, sat.kind, p.x, p.y, rad, t + idx * 0.4, pig, pulse, cx, cy, isImmune && pulse > 0.1, isHov);

    const distFromCenter = Math.hypot(p.x - cx, p.y - cy);
    if (pulse > 0.10 || isHov || (bioState.mode === 'organs' && p.z < 12 && distFromCenter > R * 0.48)) {
      ctx.font = (pulse > 0.15 || isHov) ? 'bold 10.5px ui-monospace, Consolas, monospace' : '9.5px ui-monospace, Consolas, monospace';
      ctx.fillStyle = (pulse > 0.10 || isHov) ? '#ffffff' : '#dbeafecc';
      ctx.textAlign = 'center';
      ctx.fillText(pulse > 0.22 ? `${sat.short} [${pig.label}]` : sat.short, p.x, p.y - rad * 1.45 - 6);
    }
  });
  bioState.lastHitTargets = hitTargets;

  // 9. Real-Time Token Neurotransmitter Sparks (with Amber-Magenta Bifurcation Forks!) & Crystalline Merkle Shockwave Rings
  for (let i = bioState.sparks.length - 1; i >= 0; i--) {
    const sp = bioState.sparks[i];
    sp.prog += sp.speed;
    if (sp.prog >= 1.0) { bioState.sparks.splice(i, 1); continue; }
    const rr = R * 1.18 * sp.prog;
    const p = proj(sp.dirX * rr, sp.dirY * rr, sp.dirZ * rr);
    ctx.beginPath();
    const isForkSp = sp.kind === 'fork';
    ctx.arc(p.x, p.y, ((1.0 - sp.prog) * (isForkSp ? 5.6 : 3.8)) + 1.0, 0, Math.PI * 2);
    ctx.fillStyle = isForkSp ? '#f472b6ee' : (sp.kind === 'thought' ? '#c084fccc' : (colA + 'dd'));
    ctx.fill();
  }
  for (let i = bioState.rings.length - 1; i >= 0; i--) {
    const rg = bioState.rings[i];
    rg.r += 0.018; rg.alpha *= 0.962;
    if (rg.alpha < 0.03) { bioState.rings.splice(i, 1); continue; }
    ctx.beginPath();
    ctx.arc(cx, cy, R * rg.r, 0, Math.PI * 2);
    ctx.strokeStyle = rg.color;
    ctx.globalAlpha = rg.alpha;
    ctx.lineWidth = 2.2;
    ctx.stroke();
    ctx.globalAlpha = 1.0;
  }

  ctx.restore();
  ctx.restore();
}

/* ==================== v26.0 ORGAN 51 LIVE HELMHOLTZ-BESSEL CYMATICS STANDING-WAVE PLATE ==================== */
let _cymBufCanvas = null;
function drawCymaticsPlate(ctx, cw, ch, cx, cy, R, t, rgbA, rgbB, rgbC) {
  const plateR = Math.min(cw, ch) * 0.37;
  const cym = bioState.cymatics || {};
  const modes = Array.isArray(cym.modes) && cym.modes.length ? cym.modes : [{ m: 4, n: 2, amp: 1.0, phase: 0.0 }];
  const SZ = 148;
  if (!_cymBufCanvas) {
    _cymBufCanvas = document.createElement('canvas');
    _cymBufCanvas.width = SZ; _cymBufCanvas.height = SZ;
  }
  const bctx = _cymBufCanvas.getContext('2d');
  const img = bctx.createImageData(SZ, SZ);
  const data = img.data;
  const phaseDrift = t * (isStreaming ? 1.45 : 0.48);
  const breath = 1.0 + bioState.typingPulse * 0.06 + Math.sin(t * 2.1) * 0.025;

  // Compute exact 2D Chladni standing-wave interference field psi(r, theta; t)
  const vals = new Float32Array(SZ * SZ);
  let maxAbs = 1e-6;
  for (let py = 0; py < SZ; py++) {
    const ny = ((py / (SZ - 1)) * 2.0 - 1.0) * 1.05;
    for (let px = 0; px < SZ; px++) {
      const nx = ((px / (SZ - 1)) * 2.0 - 1.0) * 1.05;
      const r = Math.hypot(nx, ny);
      if (r > 1.02) continue;
      const th = Math.atan2(ny, nx);
      let psi = 0.0;
      for (let k = 0; k < modes.length; k++) {
        const md = modes[k];
        const m = md.m | 0, n = md.n | 0;
        const al = BESSEL_ZEROS[`${m},${n}`] || 7.5883;
        const ph = Number(md.phase || 0) + (k === 0 ? phaseDrift * 0.35 : -phaseDrift * (0.7 + k * 0.45));
        psi += Number(md.amp || 0.5) * _besselJ(m, al * r * breath) * Math.cos(m * th + ph);
      }
      vals[py * SZ + px] = psi;
      const a = Math.abs(psi);
      if (a > maxAbs) maxAbs = a;
    }
  }

  for (let py = 0; py < SZ; py++) {
    const ny = ((py / (SZ - 1)) * 2.0 - 1.0) * 1.05;
    for (let px = 0; px < SZ; px++) {
      const nx = ((px / (SZ - 1)) * 2.0 - 1.0) * 1.05;
      const r = Math.hypot(nx, ny);
      const off = (py * SZ + px) * 4;
      if (r > 1.02) { data[off + 3] = 0; continue; }
      const u = Math.abs(vals[py * SZ + px]) / maxAbs;
      // Sharp luminous sand ridges settling strictly along nodal contours (u -> 0)
      const nodal = Math.exp(-Math.pow(u / 0.095, 2));
      const anti = Math.pow(Math.min(1.0, u), 0.85) * 0.32;
      const rim = Math.exp(-Math.pow((r - 0.99) / 0.022, 2));
      const edgeFade = r > 0.96 ? Math.max(0, (1.02 - r) / 0.06) : 1.0;

      const rr = (nodal * (0.62 * rgbA[0] + 0.38 * 252) + anti * rgbB[0] + rim * rgbA[0] * 0.85);
      const gg = (nodal * (0.62 * rgbA[1] + 0.38 * 252) + anti * rgbB[1] + rim * rgbA[1] * 0.85);
      const bb = (nodal * (0.62 * rgbA[2] + 0.38 * 255) + anti * rgbC[2] + rim * rgbA[2] * 0.85);
      data[off] = Math.min(255, rr);
      data[off + 1] = Math.min(255, gg);
      data[off + 2] = Math.min(255, bb);
      data[off + 3] = Math.min(255, Math.round((nodal * 245 + anti * 180 + rim * 220) * edgeFade));
    }
  }
  bctx.putImageData(img, 0, 0);

  // Outer acoustic halo + smoothly upscaled Chladni standing-wave plate
  const colHex = _rgbToHex(rgbA[0], rgbA[1], rgbA[2]);
  const halo = ctx.createRadialGradient(cx, cy, plateR * 0.72, cx, cy, plateR * 1.24);
  halo.addColorStop(0, colHex + '18');
  halo.addColorStop(0.6, colHex + '0c');
  halo.addColorStop(1, 'transparent');
  ctx.fillStyle = halo;
  ctx.beginPath(); ctx.arc(cx, cy, plateR * 1.24, 0, Math.PI * 2); ctx.fill();

  ctx.imageSmoothingEnabled = true;
  ctx.drawImage(_cymBufCanvas, cx - plateR, cy - plateR, plateR * 2, plateR * 2);

  // Outer harmonic tick dial marking exact m-fold nodal symmetries
  const m0 = Math.max(1, Number((cym.dominant_mode && cym.dominant_mode[0]) || 4));
  ctx.strokeStyle = colHex + '55';
  ctx.lineWidth = 1.2;
  ctx.beginPath(); ctx.arc(cx, cy, plateR * 1.03, 0, Math.PI * 2); ctx.stroke();
  for (let k = 0; k < m0 * 2; k++) {
    const a = (k / (m0 * 2)) * Math.PI * 2 + phaseDrift * 0.35 / m0;
    ctx.beginPath();
    ctx.moveTo(cx + Math.cos(a) * plateR * 1.01, cy + Math.sin(a) * plateR * 1.01);
    ctx.lineTo(cx + Math.cos(a) * plateR * 1.08, cy + Math.sin(a) * plateR * 1.08);
    ctx.strokeStyle = (k % 2 === 0 ? colHex : '#ffffff') + '99';
    ctx.lineWidth = k % 2 === 0 ? 1.8 : 1.0;
    ctx.stroke();
  }
}

/* ==================== v25.0 CORTEX LIVE 3D SPECTRAL X-RAY & MARCHENKO-PASTUR NULL SPHERE ==================== */
function drawCortexXRay3D(ctx, cw, ch, cx, cy, R, proj, t, colA, colB, colC) {
  const mp = bioState.cortexMri?.mamba_48l || null;
  const sp = mp?.spectrum || null;
  const qp = bioState.cortexMri?.qwen_shell || null;
  const nL = mp?.n_layers || 49;

  if (bioState.xrayAutoSweep && nL > 1) {
    bioState.xraySweepAccum += 0.24;
    if (bioState.xraySweepAccum >= 1.0) {
      bioState.xraySweepAccum = 0;
      const nextL = (bioState.xrayLayer + 1) % nL;
      setXrayLayer(nextL);
    }
  }

  const axes = Array.isArray(sp?.axes_3d) && sp.axes_3d.length === 3 ? sp.axes_3d : [1.0, 0.42, 0.26];
  const rx = R * 1.24 * axes[0];
  const ry = R * 1.24 * axes[1];
  const rz = R * 1.24 * axes[2];

  // 1. Matched Isotropic Marchenko-Pastur Random Null Sphere (Reference Null PR = L*D/(L+D))
  if (bioState.xrayShowMpNull) {
    const mpR = R * 1.24;
    ctx.save();
    ctx.setLineDash([3, 5]);
    ctx.strokeStyle = 'rgba(148, 163, 184, 0.20)';
    ctx.lineWidth = 1.0;
    for (let ring = -2; ring <= 2; ring++) {
      const lat = (ring / 3) * (Math.PI * 0.46);
      const cr = Math.cos(lat) * mpR, sy = Math.sin(lat) * mpR;
      ctx.beginPath();
      for (let i = 0; i <= 48; i++) {
        const a = (i / 48) * Math.PI * 2;
        const p = proj(Math.cos(a) * cr, sy, Math.sin(a) * cr);
        if (i === 0) ctx.moveTo(p.x, p.y); else ctx.lineTo(p.x, p.y);
      }
      ctx.stroke();
    }
    for (let m = 0; m < 4; m++) {
      const lon = (m / 4) * Math.PI;
      ctx.beginPath();
      for (let i = 0; i <= 48; i++) {
        const a = (i / 48) * Math.PI * 2;
        const p = proj(Math.cos(a) * Math.cos(lon) * mpR, Math.sin(a) * mpR, Math.cos(a) * Math.sin(lon) * mpR);
        if (i === 0) ctx.moveTo(p.x, p.y); else ctx.lineTo(p.x, p.y);
      }
      ctx.stroke();
    }
    ctx.setLineDash([]);
    const mpBot = proj(0, mpR * 1.07, 0);
    ctx.font = '10px ui-monospace, Consolas, monospace';
    ctx.fillStyle = 'rgba(148, 163, 184, 0.72)';
    ctx.textAlign = 'center';
    ctx.fillText(`MARCHENKO-PASTUR RANDOM NULL (PR=${sp?.mp_null_pr ?? '45.85'})`, mpBot.x, Math.min(ch - 78, Math.max(126, mpBot.y)));
    ctx.restore();
  }

  ctx.save();
  ctx.globalCompositeOperation = 'lighter';

  // 2. Real Live SVD Spectral Thin-Shell Ellipsoid (exact axes_3d from 49x1024 SVD)
  for (let ring = -3; ring <= 3; ring++) {
    const lat = (ring / 4) * (Math.PI * 0.48);
    const cl = Math.cos(lat), sl = Math.sin(lat);
    ctx.beginPath();
    for (let i = 0; i <= 60; i++) {
      const a = (i / 60) * Math.PI * 2;
      const p = proj(Math.cos(a) * cl * rx, sl * ry, Math.sin(a) * cl * rz);
      if (i === 0) ctx.moveTo(p.x, p.y); else ctx.lineTo(p.x, p.y);
    }
    ctx.strokeStyle = (ring === 0 ? colA : colB) + (ring === 0 ? '88' : '44');
    ctx.lineWidth = ring === 0 ? 1.7 : 1.0;
    ctx.stroke();
  }
  for (let m = 0; m < 6; m++) {
    const lon = (m / 6) * Math.PI;
    ctx.beginPath();
    for (let i = 0; i <= 60; i++) {
      const a = (i / 60) * Math.PI * 2;
      const p = proj(Math.cos(a) * Math.cos(lon) * rx, Math.sin(a) * ry, Math.cos(a) * Math.sin(lon) * rz);
      if (i === 0) ctx.moveTo(p.x, p.y); else ctx.lineTo(p.x, p.y);
    }
    ctx.strokeStyle = colC + '44';
    ctx.lineWidth = 1.0;
    ctx.stroke();
  }

  // Principal SVD Axes PC1 / PC2 / PC3
  const axisDefs = [
    [[rx * 1.15, 0, 0], [-rx * 1.15, 0, 0], colA, 'PC1'],
    [[0, ry * 1.25, 0], [0, -ry * 1.25, 0], '#fbbf24', 'PC2'],
    [[0, 0, rz * 1.35], [0, 0, -rz * 1.35], '#c084fc', 'PC3'],
  ];
  axisDefs.forEach(([a1, a2, col, lbl]) => {
    const p1 = proj(a1[0], a1[1], a1[2]);
    const p2 = proj(a2[0], a2[1], a2[2]);
    ctx.beginPath(); ctx.moveTo(p2.x, p2.y); ctx.lineTo(p1.x, p1.y);
    ctx.strokeStyle = col + '77'; ctx.lineWidth = 1.3; ctx.stroke();
    ctx.font = '9.5px ui-monospace, Consolas, monospace';
    ctx.fillStyle = col; ctx.textAlign = 'center';
    ctx.fillText(lbl, p1.x, p1.y - 5);
  });

  // 3. Real 49-Point 3D PCA Neural Trajectory Ribbon (L0 -> L48)
  const traj = Array.isArray(sp?.traj_3d) && sp.traj_3d.length >= 3 ? sp.traj_3d : null;
  if (traj) {
    const pts3d = traj.map((pt, idx) => {
      const p = proj(pt[0] * R * 1.12, pt[1] * R * 1.12, pt[2] * R * 1.12);
      return { ...p, idx };
    });
    for (let i = 1; i < pts3d.length; i++) {
      const frac = i / Math.max(1, pts3d.length - 1);
      const segCol = frac < 0.33 ? '#00f5c4' : (frac < 0.67 ? '#38bdf8' : (frac < 0.88 ? '#c084fc' : '#fbbf24'));
      ctx.beginPath();
      ctx.moveTo(pts3d[i - 1].x, pts3d[i - 1].y);
      ctx.lineTo(pts3d[i].x, pts3d[i].y);
      ctx.strokeStyle = segCol + (i <= bioState.xrayLayer ? 'ee' : '44');
      ctx.lineWidth = i <= bioState.xrayLayer ? 2.8 : 1.3;
      ctx.stroke();
    }
    // Draw per-layer beads + peak curvature marker + active scrubber beacon L_k
    const pkC = Number(mp?.peak_curvature_layer ?? -1);
    const activeIdx = Math.max(0, Math.min(pts3d.length - 1, bioState.xrayLayer));
    pts3d.forEach((p, idx) => {
      const isAct = idx === activeIdx;
      const isPeak = idx === pkC;
      if (isPeak && !isAct) {
        ctx.beginPath(); ctx.arc(p.x, p.y, 5.2 * p.s, 0, Math.PI * 2);
        ctx.strokeStyle = '#f472b6'; ctx.lineWidth = 1.8; ctx.stroke();
      }
      if (isAct) {
        const halo = 12 + Math.sin(t * 6.0) * 3.5;
        ctx.beginPath(); ctx.arc(p.x, p.y, halo, 0, Math.PI * 2);
        ctx.strokeStyle = '#ffffffcc'; ctx.lineWidth = 1.6; ctx.stroke();
        ctx.beginPath(); ctx.arc(p.x, p.y, 5.8, 0, Math.PI * 2);
        ctx.fillStyle = '#ffffff'; ctx.fill();
        ctx.font = '10.5px ui-monospace, Consolas, monospace';
        ctx.fillStyle = '#ffffff';
        ctx.textAlign = 'left';
        const curv = mp?.curvatures_deg?.[idx] ?? 0;
        const sj = mp?.sink_coords?.[idx] ?? 0;
        ctx.fillText(`L${idx} (${curv}deg | j=${sj})`, p.x + 12, p.y - 6);
      } else if (idx % 4 === 0 || idx === 0 || idx === pts3d.length - 1) {
        ctx.beginPath(); ctx.arc(p.x, p.y, 2.4 * p.s, 0, Math.PI * 2);
        ctx.fillStyle = '#e2e8f0aa'; ctx.fill();
      }
    });
  } else {
    ctx.font = '12px ui-monospace, Consolas, monospace';
    ctx.fillStyle = 'rgba(186, 230, 253, 0.85)';
    ctx.textAlign = 'center';
    ctx.fillText('Send any prompt or fire Organ 50 to stream live 48-layer SVD geometry', cx, cy + R * 0.72);
  }

  // 4. Qwen4 2048-d Thin-Shell Benign Sink Readout Badge + 48-Layer Curvature Mini-Scope
  ctx.restore();
  if (mp && Array.isArray(mp.curvatures_deg) && mp.curvatures_deg.length > 2) {
    const sw = Math.min(220, cw * 0.38), sh = 54, sx = 24, sy = ch - sh - 18;
    ctx.fillStyle = 'rgba(4, 8, 18, 0.82)';
    ctx.strokeStyle = 'rgba(148, 163, 184, 0.24)';
    ctx.lineWidth = 1;
    ctx.beginPath(); ctx.rect(sx, sy, sw, sh); ctx.fill(); ctx.stroke();
    ctx.font = '9px ui-monospace, Consolas, monospace';
    ctx.fillStyle = '#94a3b8'; ctx.textAlign = 'left';
    ctx.fillText(`48L CURVATURE (Peak L${mp.peak_curvature_layer})`, sx + 6, sy + 11);
    const maxC = Math.max(30, ...mp.curvatures_deg);
    ctx.beginPath();
    mp.curvatures_deg.forEach((cv, i) => {
      const px = sx + 6 + (i / Math.max(1, mp.curvatures_deg.length - 1)) * (sw - 12);
      const py = sy + sh - 6 - (cv / maxC) * (sh - 22);
      if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
    });
    ctx.strokeStyle = '#f472b6'; ctx.lineWidth = 1.6; ctx.stroke();
    const curX = sx + 6 + (bioState.xrayLayer / Math.max(1, mp.curvatures_deg.length - 1)) * (sw - 12);
    ctx.strokeStyle = '#ffffffcc'; ctx.lineWidth = 1.2;
    ctx.beginPath(); ctx.moveTo(curX, sy + 14); ctx.lineTo(curX, sy + sh - 4); ctx.stroke();
  }
  if (qp && qp.dim) {
    const bx = cw - 236, by = ch - 68;
    ctx.fillStyle = 'rgba(4, 8, 18, 0.82)';
    ctx.strokeStyle = 'rgba(56, 189, 248, 0.30)';
    ctx.beginPath(); ctx.rect(bx, by, 212, 50); ctx.fill(); ctx.stroke();
    ctx.font = '9.5px ui-monospace, Consolas, monospace';
    ctx.fillStyle = '#7dd3fc'; ctx.textAlign = 'left';
    ctx.fillText(`QWEN4 ${qp.dim}-D SHELL ||q||=${qp.thin_shell_norm}`, bx + 8, by + 15);
    ctx.fillStyle = '#cbd5e1';
    ctx.fillText(`Sinks j1031:${(qp.sink_1031_frac * 100).toFixed(1)}% j1627:${(qp.sink_1627_frac * 100).toFixed(1)}%`, bx + 8, by + 30);
    ctx.fillStyle = '#86efac';
    ctx.fillText(`Rolling PR=${qp.rolling_pr} (${qp.rolling_mp_tightness}x MP, n=${qp.rolling_n})`, bx + 8, by + 44);
  }
}

function dismissSheafDriftToast() {
  if (typeof bioState !== 'undefined' && bioState.currentDriftKey) {
    bioState.dismissedDriftKey = bioState.currentDriftKey;
  }
  const toast = document.getElementById('sheafDriftToast');
  if (toast) toast.classList.remove('show');
}
window.dismissSheafDriftToast = dismissSheafDriftToast;

function _syncWaveLegendValues() {
  const sbuf = (isStreaming && Array.isArray(bioState.waveStreamBuf) && bioState.waveStreamBuf.length) ? bioState.waveStreamBuf : null;
  const last = sbuf ? sbuf[sbuf.length - 1] : (bioState.waveHistory.length ? bioState.waveHistory[bioState.waveHistory.length - 1] : null);
  const setTxt = (id, txt) => { const el = document.getElementById(id); if (el) el.textContent = txt; };
  if (!last) {
    setTxt('wLegAgree', `${Math.round((bioState.agreeJs || 1) * 100)}%`);
    setTxt('wLegEnt', `${Number(bioState.tokenLastH || 0).toFixed(2)}b`);
    setTxt('wLegSheaf', `${Number(bioState.sheafEnergy || 0).toFixed(2)}`);
    setTxt('wLegDrift', `${Number(bioState.ssmShift || 0).toFixed(2)}`);
    return;
  }
  setTxt('wLegAgree', `${Math.round(last.agree * 100)}%`);
  setTxt('wLegEnt', `${Number(last.rawEntropy || 0).toFixed(2)}b`);
  setTxt('wLegSheaf', `${Number(last.rawSheaf || 0).toFixed(2)}`);
  setTxt('wLegDrift', `${Number(last.rawDrift || 0).toFixed(2)}`);
}

function _hydrateBioWaves(d, sh) {
  const clamp01 = (v) => Math.max(0.0, Math.min(1.0, Number.isFinite(v) ? v : 0.0));
  const th = Array.isArray(d?.turn_history) ? d.turn_history : (Array.isArray(latestStatus?.turn_history) ? latestStatus.turn_history : []);
  const o68 = d?.organ68_observer || bioState.lastMetaSnap || latestStatus?.organ68_observer || null;
  const epTraj = Array.isArray(o68?.e_pair_trajectory) ? o68.e_pair_trajectory : [];

  // Map turn_history by short sha so legacy e_pair_trajectory points pick up exact graded_agree / entropy / ssm_shift
  const thBySha = new Map();
  th.forEach((row) => { if (row && row.sha) thBySha.set(String(row.sha).slice(0, 12), row); });

  // 1. Live turn Sense pre-flight (meta event, before done seals organ68): reset live stream ring & show active turn
  if (d?.sense && !d?.organ68_observer) {
    const shE = Number(sh?.sheaf_energy ?? bioState.sheafEnergy ?? 0);
    const drRaw = Number(d?.sense?.mamba130m?.ssm_shift ?? bioState.ssmShift ?? 0.12);
    bioState.waveLiveTurn = {
      agree: clamp01(Number(d.sense.graded_agree ?? bioState.agreeJs ?? 0.92)),
      sheaf: clamp01(shE / 2.2),
      drift: clamp01(drRaw),
      rawSheaf: shE,
      rawDrift: drRaw,
    };
    bioState.waveStreamBuf = [{
      label: 'T+0',
      agree: bioState.waveLiveTurn.agree,
      entropy: 0.12,
      sheaf: bioState.waveLiveTurn.sheaf,
      drift: bioState.waveLiveTurn.drift,
      rawEntropy: 0.30,
      rawSheaf: shE,
      rawDrift: drRaw,
    }];
    _syncWaveLegendValues();
    return;
  }

  // 2. Seal completed turn OR hydrate from persistent Organ 68 trajectory (signature-tracked: NEVER freezes!)
  if (epTraj.length > 0) {
    const tail = epTraj[epTraj.length - 1];
    const sig = `ep:${epTraj.length}:${tail?.t ?? 0}:${tail?.sha ?? ''}:${tail?.sheaf_e ?? ''}:${th.length}`;
    if (sig !== bioState.lastWaveSig) {
      bioState.lastWaveSig = sig;
      bioState.waveLiveTurn = null;
      bioState.waveHistory = epTraj.slice(-28).map((p, idx) => {
        const tm = p.sha ? thBySha.get(String(p.sha).slice(0, 12)) : null;
        const maxEp = Math.max(Number(p.gpu_cpu || 0), Number(p.cpu_npu || 0), Number(p.gpu_npu || 0));
        const agr = clamp01(Number(p.agree ?? tm?.graded_agree ?? p.h0 ?? 0.90));
        const shRaw = Number(p.sheaf_e != null ? p.sheaf_e : maxEp);
        const shNorm = p.sheaf_e != null ? clamp01(shRaw / 2.2) : clamp01(shRaw);
        const drRaw = Number(p.ssm_shift ?? tm?.ssm_shift ?? Math.abs(Number(p.gap || 0)));
        const drNorm = clamp01(drRaw);
        const entRaw = Number(
          p.entropy_bits != null
            ? p.entropy_bits
            : (tm?.token_mri?.mean_entropy_bits != null
                ? tm.token_mri.mean_entropy_bits
                : Math.min(1.6, 0.14 + maxEp * 0.55 + Math.abs(Number(p.gap || 0)) * 0.65))
        );
        return {
          label: p.ts ? `T#${p.t ?? (idx + 1)} ${p.ts}` : `Turn #${p.t ?? (idx + 1)}`,
          agree: agr,
          entropy: clamp01(entRaw / 2.5),
          sheaf: shNorm,
          drift: drNorm,
          rawEntropy: entRaw,
          rawSheaf: shRaw,
          rawDrift: drRaw,
        };
      });
      const lastEp = epTraj[epTraj.length - 1];
      const lastPt = bioState.waveHistory[bioState.waveHistory.length - 1];
      if (lastPt) bioState.agreeJs = lastPt.agree;
      if (lastEp) {
        const vStr = String(lastEp.verdict || '');
        if (vStr === 'H1_OBSTRUCTION') bioState.crossState = 'DIVERGED';
        else if (vStr === 'MILD_SHEAF_TENSION') bioState.crossState = 'TENSION';
        else if (vStr === 'HARMONIC_CONSENSUS') bioState.crossState = 'CONVERGED';
      }
    }
  } else if (th.length > 0) {
    const tail = th[th.length - 1];
    const sig = `th:${th.length}:${tail?.turn ?? 0}:${tail?.sha ?? ''}`;
    if (sig !== bioState.lastWaveSig) {
      bioState.lastWaveSig = sig;
      bioState.waveLiveTurn = null;
      bioState.waveHistory = th.slice(-28).map((row, idx) => {
        const agr = clamp01(Number(row.graded_agree ?? row.p_correct ?? 0.92));
        const entRaw = Number(row.token_mri?.mean_entropy_bits ?? 0.25);
        const shRaw = row.state === 'RED' ? 1.4 : (row.state === 'YELLOW' ? 0.65 : 0.18);
        const drRaw = Number(row.ssm_shift ?? 0.12);
        return {
          label: row.ts ? `T#${row.turn ?? (idx + 1)} ${row.ts}` : `Turn #${row.turn ?? (idx + 1)}`,
          agree: agr,
          entropy: clamp01(entRaw / 2.5),
          sheaf: clamp01(shRaw / 2.2),
          drift: clamp01(drRaw),
          rawEntropy: entRaw,
          rawSheaf: shRaw,
          rawDrift: drRaw,
        };
      });
    }
  }
  bioState.waveAgree = bioState.waveHistory.map((p) => p.agree);
  bioState.waveEntropy = bioState.waveHistory.map((p) => p.entropy);
  bioState.waveSheaf = bioState.waveHistory.map((p) => p.sheaf);
  bioState.waveLaw33 = bioState.waveHistory.map((p) => p.drift);
  _syncWaveLegendValues();
}

window.addEventListener('keydown', (ev) => {
  if ((ev.key === 'F5') || ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === 'r')) {
    ev.preventDefault();
    window.location.reload();
  }
});

(function _initBioWaveInteractions() {
  const cv = document.getElementById('bioWaveCanvas');
  if (cv && !cv.dataset.waveBound) {
    cv.dataset.waveBound = '1';
    cv.addEventListener('mousemove', (ev) => {
      const r = cv.getBoundingClientRect();
      const padL = 32, padR = 46;
      const plotW = Math.max(20, r.width - padL - padR);
      const u = (ev.clientX - r.left - padL) / plotW;
      const activeArr = (isStreaming && Array.isArray(bioState.waveStreamBuf) && bioState.waveStreamBuf.length >= 2) ? bioState.waveStreamBuf : bioState.waveHistory;
      const n = activeArr.length;
      if (n > 0 && u >= -0.04 && u <= 1.04) {
        bioState.waveHoverIdx = Math.max(0, Math.min(n - 1, Math.round(u * Math.max(1, n - 1))));
      } else {
        bioState.waveHoverIdx = -1;
      }
    });
    cv.addEventListener('mouseleave', () => { bioState.waveHoverIdx = -1; });
  }
  const leg = document.getElementById('bioWaveLegend');
  if (leg && !leg.dataset.legBound) {
    leg.dataset.legBound = '1';
    leg.querySelectorAll('[data-lane]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const lane = btn.dataset.lane || null;
        bioState.waveSoloLane = (bioState.waveSoloLane === lane) ? null : lane;
        leg.querySelectorAll('[data-lane]').forEach((b) => {
          b.classList.toggle('active', bioState.waveSoloLane === b.dataset.lane);
          b.classList.toggle('dim', Boolean(bioState.waveSoloLane && bioState.waveSoloLane !== b.dataset.lane));
        });
      });
    });
  }
})();

function drawBioWaveform(t) {
  const c = document.getElementById('bioWaveCanvas');
  if (!c || activeTab !== 'chat') return;
  const stage = document.getElementById('organismStage');
  if (!stage || stage.offsetParent === null) return;

  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const cw = c.clientWidth || 640, ch = c.clientHeight || 118;
  if (cw < 40 || ch < 20) return;
  if (c.width !== Math.round(cw * dpr) || c.height !== Math.round(ch * dpr)) {
    c.width = Math.round(cw * dpr);
    c.height = Math.round(ch * dpr);
  }

  const ctx = c.getContext('2d');
  ctx.save();
  ctx.scale(dpr, dpr);
  ctx.clearRect(0, 0, cw, ch);

  const padL = 32, padR = 46, padT = 14, padB = 14;
  const plotW = Math.max(40, cw - padL - padR);
  const plotH = Math.max(24, ch - padT - padB);
  const xAt = (i, n) => padL + (n <= 1 ? plotW : (i / (n - 1)) * plotW);
  const yAt = (v) => padT + (1.0 - Math.max(0.0, Math.min(1.0, v))) * plotH;

  // 1. Crisp Instrument Reference Grid & Y-Axis Scale (100%, 50%, 0%)
  ctx.save();
  ctx.font = '8.5px ui-monospace, Consolas, monospace';
  ctx.textAlign = 'right';
  ctx.textBaseline = 'middle';
  [
    { v: 1.0, lbl: '100%' },
    { v: 0.5, lbl: '50%' },
    { v: 0.0, lbl: '0%' },
  ].forEach((g) => {
    const gy = yAt(g.v);
    ctx.strokeStyle = g.v === 0.0 ? 'rgba(148, 163, 184, 0.22)' : 'rgba(148, 163, 184, 0.11)';
    ctx.lineWidth = g.v === 0.0 ? 1.0 : 0.75;
    if (g.v === 0.5) ctx.setLineDash([3, 4]); else ctx.setLineDash([]);
    ctx.beginPath();
    ctx.moveTo(padL, gy);
    ctx.lineTo(cw - padR, gy);
    ctx.stroke();
    ctx.fillStyle = 'rgba(148, 163, 184, 0.62)';
    ctx.fillText(g.lbl, padL - 5, gy);
  });
  ctx.setLineDash([]);
  // Subtle vertical time-division ticks
  for (let k = 1; k < 6; k++) {
    const gx = padL + (k / 6) * plotW;
    ctx.strokeStyle = 'rgba(148, 163, 184, 0.07)';
    ctx.lineWidth = 0.7;
    ctx.beginPath();
    ctx.moveTo(gx, padT);
    ctx.lineTo(gx, padT + plotH);
    ctx.stroke();
  }
  ctx.restore();

  const liveMode = Boolean(isStreaming);
  const streamBuf = Array.isArray(bioState.waveStreamBuf) ? bioState.waveStreamBuf : [];
  const useLiveStreamAxis = liveMode && streamBuf.length >= 2;
  const liveEntCur = bioState.waveLiveEnt.length ? bioState.waveLiveEnt[bioState.waveLiveEnt.length - 1] : (bioState.waveHistory.length ? bioState.waveHistory[bioState.waveHistory.length - 1].entropy : 0.12);
  const hist = useLiveStreamAxis
    ? streamBuf
    : (bioState.waveLiveTurn
        ? [...bioState.waveHistory, {
            label: 'LIVE TURN',
            agree: bioState.waveLiveTurn.agree,
            entropy: liveEntCur,
            sheaf: bioState.waveLiveTurn.sheaf,
            drift: bioState.waveLiveTurn.drift,
            rawEntropy: liveEntCur * 2.5,
            rawSheaf: bioState.waveLiveTurn.rawSheaf,
            rawDrift: bioState.waveLiveTurn.rawDrift,
          }]
        : bioState.waveHistory);
  const n = hist.length;
  if (n === 0) {
    ctx.font = '10px ui-monospace, Consolas, monospace';
    ctx.fillStyle = 'rgba(148, 163, 184, 0.65)';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText('Awaiting live tri-species turn telemetry...', padL + plotW * 0.5, padT + plotH * 0.5);
    ctx.restore();
    return;
  }

  // Fixed high-contrast semantic colors (unified X-axis across all 4 channels in both live stream & history modes!)
  const lanes = [
    { key: 'drift',   label: 'DRF', color: '#a78bfa', rgb: [167, 139, 250], vals: hist.map((p) => p.drift),   fmt: (p) => Number(p.rawDrift || 0).toFixed(2) },
    { key: 'sheaf',   label: 'SHF', color: '#fbbf24', rgb: [251, 191, 36],  vals: hist.map((p) => p.sheaf),   fmt: (p) => Number(p.rawSheaf || 0).toFixed(2) },
    { key: 'entropy', label: 'ENT', color: '#f472b6', rgb: [244, 114, 182], vals: hist.map((p) => p.entropy), fmt: (p) => `${Number(p.rawEntropy || 0).toFixed(2)}b` },
    { key: 'agree',   label: 'AGR', color: '#00f5c4', rgb: [0, 245, 196],   vals: hist.map((p) => p.agree),   fmt: (p) => `${Math.round(p.agree * 100)}%` },
  ];

  ctx.save();
  ctx.font = '8.5px ui-monospace, Consolas, monospace';
  ctx.textAlign = 'left';
  ctx.textBaseline = 'top';
  ctx.fillStyle = useLiveStreamAxis ? '#00f5c4' : 'rgba(148, 163, 184, 0.62)';
  const liveTokTxt = bioState.fluidTokS > 0 ? `${Number(bioState.fluidTokS).toFixed(1)} tok/s · ` : '';
  ctx.fillText(useLiveStreamAxis ? `LIVE STREAM · ${liveTokTxt}${n} samples` : `TELEMETRY · ${n} TURNS`, padL + 4, 3);
  ctx.restore();

  const solo = bioState.waveSoloLane;
  const rightBadges = [];

  lanes.forEach((lane) => {
    const isDim = Boolean(solo && solo !== lane.key);
    const isSolo = Boolean(solo && solo === lane.key);
    const arr = lane.liveOverride || lane.vals;
    const m = arr.length;
    if (m === 0) return;

    const pts = [];
    if (m === 1) {
      pts.push({ x: padL, y: yAt(arr[0]) });
      pts.push({ x: padL + plotW, y: yAt(arr[0]) });
    } else {
      for (let i = 0; i < m; i++) {
        pts.push({ x: xAt(i, m), y: yAt(arr[i]) });
      }
    }

    const [lr, lg, lb] = lane.rgb;
    const baseY = padT + plotH;

    // Clamped area gradient strictly inside plot box
    ctx.save();
    ctx.beginPath();
    ctx.rect(padL, padT - 2, plotW + 1, plotH + 4);
    ctx.clip();

    const fillAlpha = isDim ? 0.015 : (isSolo ? 0.22 : (lane.key === 'agree' ? 0.11 : 0.06));
    const fillG = ctx.createLinearGradient(0, padT, 0, baseY);
    fillG.addColorStop(0, `rgba(${lr}, ${lg}, ${lb}, ${fillAlpha})`);
    fillG.addColorStop(1, `rgba(${lr}, ${lg}, ${lb}, 0.0)`);

    ctx.beginPath();
    ctx.moveTo(pts[0].x, baseY);
    ctx.lineTo(pts[0].x, pts[0].y);
    for (let i = 0; i < pts.length - 1; i++) {
      const cxm = (pts[i].x + pts[i + 1].x) * 0.5;
      ctx.bezierCurveTo(cxm, pts[i].y, cxm, pts[i + 1].y, pts[i + 1].x, pts[i + 1].y);
    }
    ctx.lineTo(pts[pts.length - 1].x, baseY);
    ctx.closePath();
    ctx.fillStyle = fillG;
    ctx.fill();

    // Crisp non-overshooting horizontal-tangent cubic curve
    ctx.beginPath();
    ctx.moveTo(pts[0].x, pts[0].y);
    for (let i = 0; i < pts.length - 1; i++) {
      const cxm = (pts[i].x + pts[i + 1].x) * 0.5;
      ctx.bezierCurveTo(cxm, pts[i].y, cxm, pts[i + 1].y, pts[i + 1].x, pts[i + 1].y);
    }
    ctx.strokeStyle = isDim ? `rgba(${lr}, ${lg}, ${lb}, 0.20)` : lane.color;
    ctx.lineWidth = isSolo ? 2.3 : (lane.key === 'agree' ? 1.9 : 1.55);
    ctx.shadowColor = isDim ? 'transparent' : `rgba(${lr}, ${lg}, ${lb}, 0.45)`;
    ctx.shadowBlur = isSolo ? 9 : (isDim ? 0 : 4);
    ctx.stroke();
    ctx.restore();

    // Right-edge terminal point (safely inside canvas frame, zero clipping!)
    const lastPt = pts[pts.length - 1];
    if (!isDim) {
      const rDot = (lane.key === 'agree' || isSolo) ? (2.8 + Math.sin(t * 4.2) * 0.45) : 2.2;
      ctx.save();
      ctx.fillStyle = lane.color;
      ctx.shadowColor = `rgba(${lr}, ${lg}, ${lb}, 0.85)`;
      ctx.shadowBlur = 7;
      ctx.beginPath();
      ctx.arc(lastPt.x, lastPt.y, rDot, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = '#ffffff';
      ctx.beginPath();
      ctx.arc(lastPt.x, lastPt.y, Math.max(1.0, rDot * 0.42), 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();

      const lastRow = hist[hist.length - 1];
      rightBadges.push({
        y: lastPt.y,
        color: lane.color,
        text: lane.liveOverride ? `${(lane.liveOverride[lane.liveOverride.length - 1] * 2.6).toFixed(1)}b` : lane.fmt(lastRow),
      });
    }
  });

  // 2. Deconflicted Right-Edge Live Numeric Labels (zero vertical overlap!)
  rightBadges.sort((a, b) => a.y - b.y);
  const minGap = 11.5;
  for (let i = 1; i < rightBadges.length; i++) {
    if (rightBadges[i].y - rightBadges[i - 1].y < minGap) {
      rightBadges[i].y = rightBadges[i - 1].y + minGap;
    }
  }
  for (let i = rightBadges.length - 1; i >= 0; i--) {
    const maxY = ch - 7;
    if (rightBadges[i].y > maxY) rightBadges[i].y = maxY;
    if (i > 0 && rightBadges[i].y - rightBadges[i - 1].y < minGap) {
      rightBadges[i - 1].y = Math.max(8, rightBadges[i].y - minGap);
    }
  }
  ctx.save();
  ctx.font = '8.8px ui-monospace, Consolas, monospace';
  ctx.textAlign = 'left';
  ctx.textBaseline = 'middle';
  rightBadges.forEach((b) => {
    ctx.fillStyle = b.color;
    ctx.fillText(b.text, cw - padR + 6, b.y);
  });
  ctx.restore();

  // 3. Streaming Sweep Scanner Bar (subtle live indicator when generating)
  if (isStreaming) {
    const sx = padL + ((t * 0.45) % 1.0) * plotW;
    const sg = ctx.createLinearGradient(sx - 18, 0, sx + 2, 0);
    sg.addColorStop(0, 'rgba(0, 245, 196, 0)');
    sg.addColorStop(1, 'rgba(0, 245, 196, 0.24)');
    ctx.fillStyle = sg;
    ctx.fillRect(Math.max(padL, sx - 18), padT, Math.min(20, sx - padL + 2), plotH);
  }

  // 4. Interactive Hover Crosshair & Turn Inspector Callout
  const hi = bioState.waveHoverIdx;
  if (hi >= 0 && hi < n) {
    const hx = xAt(hi, n);
    const row = hist[hi];
    ctx.save();
    ctx.strokeStyle = 'rgba(186, 230, 253, 0.42)';
    ctx.lineWidth = 1;
    ctx.setLineDash([2, 3]);
    ctx.beginPath();
    ctx.moveTo(hx, padT);
    ctx.lineTo(hx, padT + plotH);
    ctx.stroke();
    ctx.setLineDash([]);

    // Highlight dots at hovered turn
    lanes.forEach((lane) => {
      if (solo && solo !== lane.key) return;
      const py = yAt(lane.vals[hi]);
      ctx.fillStyle = lane.color;
      ctx.beginPath();
      ctx.arc(hx, py, 3.2, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = '#050810';
      ctx.lineWidth = 1.2;
      ctx.stroke();
    });

    // Floating glass HUD pill inside plot box
    const tip = `${row.label} · Agr ${Math.round(row.agree * 100)}% · Ent ${Number(row.rawEntropy || 0).toFixed(2)}b · Shf ${Number(row.rawSheaf || 0).toFixed(2)} · Drf ${Number(row.rawDrift || 0).toFixed(2)}`;
    ctx.font = '9px ui-monospace, Consolas, monospace';
    const tw = ctx.measureText(tip).width + 12;
    const tx = Math.max(padL + 2, Math.min(cw - padR - tw - 2, hx - tw * 0.5));
    const ty = padT + 2;
    ctx.fillStyle = 'rgba(5, 10, 22, 0.92)';
    ctx.strokeStyle = 'rgba(0, 245, 196, 0.45)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.roundRect ? ctx.roundRect(tx, ty, tw, 16, 4) : ctx.rect(tx, ty, tw, 16);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = '#e2e8f0';
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    ctx.fillText(tip, tx + 6, ty + 8.5);
    ctx.restore();
  }

  ctx.restore();
}


/* ---------- OrganismEventBus Default Bridges + Portal Boot Trigger ---------- */
if (window.OrganismEventBus) {
  window.OrganismEventBus.on('bio:governor_pulse', (g) => {
    if (!g || typeof bioState === 'undefined') return;
    bioState.governorProfile = g.active_profile || 'AC_TURBO';
    bioState.onAc = g.on_ac !== false;
    bioState.batteryPct = g.battery_pct != null ? Number(g.battery_pct) : null;
    bioState.watchdogAlert = Boolean(g.watchdog_alert);
    bioState.watchdogReasons = Array.isArray(g.watchdog_reasons) ? g.watchdog_reasons : [];
    bioState.lastGovSnap = g;
    const pill = document.getElementById('bioGovPill');
    if (pill) {
      const prof = bioState.governorProfile;
      const batTag = bioState.batteryPct != null ? ` ${bioState.batteryPct}%` : '';
      pill.className = 'gov-metabolism-pill ' + (prof === 'PRE_CRASH_WATCHDOG' ? 'watchdog' : (prof === 'BATTERY_ECO' ? 'eco' : 'ac'));
      pill.textContent = prof === 'PRE_CRASH_WATCHDOG' ? 'WATCHDOG' : (prof === 'BATTERY_ECO' ? `ECO BAT${batTag}` : `AC TURBO${batTag}`);
    }
  });
  window.OrganismEventBus.on('bio:organ64_aura', (p) => {
    if (!p || typeof bioState === 'undefined') return;
    const lp = p.last_prediction || p;
    bioState.o64Regime = String(lp.risk_regime || bioState.o64Regime || 'VERIFIED_CALM');
    bioState.o64AuraHue = String(lp.aura_hue || 'cyan');
    bioState.o64Intensity = Number(lp.aura_intensity ?? 0.14);
    bioState.o64Mode = String(p.mode || lp.mode || bioState.o64Mode);
    const gate = lp.cold_start_gate || {};
    bioState.o64N = Number(p.n_verified_turns ?? gate.n_verified_turns ?? bioState.o64N);
    bioState.o64MinN = Number(p.cold_start_min_n ?? gate.min_required ?? 40);
    bioState.o64Probs = lp.probs || bioState.o64Probs;
    bioState.o64Actions = Array.isArray(lp.pre_arm_actions) ? lp.pre_arm_actions : [];
    bioState.lastO64Snap = p;
    const pill = document.getElementById('bioO64Pill');
    if (pill) {
      const reg = bioState.o64Regime;
      pill.className = 'o64-aura-pill ' + (reg === 'GUARDED_RISK' ? 'guarded' : (reg === 'EXPLORATORY_WATCH' ? 'watch' : 'calm'));
      const shortMode = bioState.o64Mode === 'LIVE_PRE_ARM' ? 'LIVE' : 'SHDW';
      pill.textContent = `O64 ${shortMode} N=${bioState.o64N}`;
      pill.title = `Organ 64 56D Probe (${bioState.o64Mode}, regime=${reg}, maxRisk=${lp.max_risk ?? 0})`;
    }
  });
  window.OrganismEventBus.on('bio:tether', (p) => {
    if (!p) return;
    if (p.organ && typeof triggerOrganSynapse === 'function') {
      triggerOrganSynapse(p.organ, p.status || 'firing');
    }
    if (p.targetEl && typeof window.__spawnOrganTether === 'function') {
      window.__spawnOrganTether(p.targetEl, p.color || '#00f5c4', p.organ || '');
    }
  });
  window.OrganismEventBus.on('bio:chip_absorb', () => {
    if (typeof bioState === 'undefined') return;
    bioState.nutrientIntake = Math.min(1.0, (bioState.nutrientIntake || 0) + 0.48);
    bioState.typingPulse = Math.min(1.0, (bioState.typingPulse || 0) + 0.55);
    bioState.rings.push({ r: 0.14, alpha: 0.90, color: '#00f5c4' });
    if (typeof emitBioSpark === 'function') emitBioSpark('token');
  });
  window.OrganismEventBus.on('bio:spark', (p) => {
    if (typeof emitBioSpark === 'function') emitBioSpark(p.kind || 'thought');
  });
  window.OrganismEventBus.on('bio:organ_fire', (p) => {
    if (typeof triggerOrganSynapse === 'function' && p.organ) triggerOrganSynapse(p.organ, p.status || 'VERIFIED');
  });
  window.OrganismEventBus.on('bio:theme', (p) => {
    if (typeof setBioTheme === 'function' && p.theme) setBioTheme(p.theme, p.label);
  });
  window.OrganismEventBus.on('bio:pipeline', (p) => {
    if (typeof setBioPipelineStep === 'function') setBioPipelineStep(p.step || 0);
  });
  window.OrganismEventBus.on('bio:token_velocity', (p) => {
    if (!p || typeof bioState === 'undefined') return;
    const tokS = Number(p.tok_s || 0);
    const hBits = p.h_bits != null ? Number(p.h_bits) : null;
    const tokN = Number(p.tokens || 0);
    bioState.fluidTokS = tokS;
    bioState.fluidEntropy = hBits != null ? hBits : (bioState.fluidEntropy || 0);
    bioState.typingPulse = Math.min(1.0, Math.max(bioState.typingPulse || 0, Math.min(0.65, tokS / 80)));
    // Feed unified 4-channel live streaming oscilloscope buffer on every token chunk (works in Fast, Auto, and Deep!)
    if (!Array.isArray(bioState.waveStreamBuf)) bioState.waveStreamBuf = [];
    const baseAgree = Number(bioState.waveLiveTurn?.agree ?? bioState.agreeJs ?? 0.92);
    const rawShf = Number(bioState.waveLiveTurn?.rawSheaf ?? bioState.sheafEnergy ?? 0.18);
    const rawDrf = Number(bioState.waveLiveTurn?.rawDrift ?? bioState.ssmShift ?? 0.14);
    const entRaw = (hBits != null && hBits > 0)
      ? hBits
      : Math.max(0.05, Math.min(2.2, 0.22 + (tokS > 0 ? Math.min(0.55, 18 / Math.max(12, tokS)) : 0.12) + Math.sin(tokN * 0.35) * 0.08));
    const clamp01 = (v) => Math.max(0.0, Math.min(1.0, Number.isFinite(v) ? v : 0.0));
    bioState.waveStreamBuf.push({
      label: `tok #${tokN}`,
      agree: clamp01(baseAgree - (entRaw > 1.4 ? 0.06 : 0.0)),
      entropy: clamp01(entRaw / 2.5),
      sheaf: clamp01(rawShf / 2.2),
      drift: clamp01(rawDrf),
      rawEntropy: entRaw,
      rawSheaf: rawShf,
      rawDrift: rawDrf,
    });
    if (bioState.waveStreamBuf.length > 56) bioState.waveStreamBuf.shift();
    if (typeof _syncWaveLegendValues === 'function') _syncWaveLegendValues();
    const vl = document.getElementById('bioVitalLeft');
    if (vl && tokS > 0) {
      const hTxt = hBits != null ? ` · H=${hBits.toFixed(2)}b` : '';
      vl.textContent = `Symbiosis: ${bioState.crossState} · Stream ${tokS.toFixed(1)} tok/s${hTxt} · O64 ${bioState.o64Regime || 'CALM'}`;
    }
  });
  window.OrganismEventBus.on('bio:npu_pulse', (p) => {
    if (!p || typeof bioState === 'undefined') return;
    const st = p.status || p.xdna2_npu || null;
    if (st) {
      bioState.lastNpuSnap = st;
      bioState.npuDetected = Boolean(st.npu_detected);
      bioState.npuSubstrate = String(st.active_substrate || bioState.npuSubstrate);
      bioState.npuProvider = String(st.dpu_provider || bioState.npuProvider);
    }
    if (p.rag || p.organ65_rag || p.rag_summary) {
      const r = p.rag || p.organ65_rag || p.rag_summary;
      bioState.lastRagSnap = r;
      bioState.npuRagChunks = Number(r.total_chunks ?? bioState.npuRagChunks);
      bioState.npuRagFiles = Number(r.unique_files ?? bioState.npuRagFiles);
    }
    if (p.witness || p.organ65_witness) {
      const w = p.witness || p.organ65_witness;
      bioState.lastWitnessSnap = w;
      const lv = w.last_verdict || w;
      if (lv && lv.verdict) bioState.npuVerdict = String(lv.verdict);
    }
    if (p.verdict) bioState.npuVerdict = String(p.verdict);
    if (p.whisper || p.whisper_stt) bioState.lastWhisperSnap = p.whisper || p.whisper_stt;
    bioState.npuPulse = Math.min(1.0, Math.max(Number(p.pulse ?? 0.65), bioState.npuPulse || 0.25));
    const pill = document.getElementById('bioNpuPill');
    if (pill) {
      const isAlert = bioState.npuVerdict === 'INJECTION_ALERT';
      const isRag = bioState.npuVerdict === 'GROUNDED_BY_RAG' || (Array.isArray(p.rag_hits) && p.rag_hits.length > 0);
      pill.className = 'npu-uv-pill' + (isAlert ? ' alert' : (isRag ? ' rag' : ''));
      const tag = bioState.npuDetected ? 'XDNA2' : 'ONNX';
      pill.textContent = isAlert ? `NPU ALERT` : (isRag ? `NPU RAG ${bioState.npuRagChunks}c` : `NPU ${tag}`);
      pill.title = `AMD XDNA 2 NPU (${bioState.npuSubstrate}) | RAG=${bioState.npuRagChunks} chunks | Witness=${bioState.npuVerdict} | 0 MB VRAM`;
    }
  });
  window.OrganismEventBus.on('bio:voice_wave', (p) => {
    if (!p || typeof bioState === 'undefined') return;
    bioState.npuVoiceLevel = Math.min(1.0, Math.max(0.0, Number(p.level ?? 0.5)));
    if (Array.isArray(p.bins)) bioState.npuVoiceBins = p.bins;
    bioState.npuPulse = Math.min(1.0, Math.max(bioState.npuPulse || 0.25, 0.55 + bioState.npuVoiceLevel * 0.45));
  });
  window.OrganismEventBus.on('bio:critic_pulse', (p) => {
    if (!p || typeof bioState === 'undefined') return;
    const c66 = p.organ66_critic || p;
    if (c66) bioState.lastCriticSnap = c66;
    if (p.container_probe) bioState.lastContainerSnap = p.container_probe;
    const lp = c66?.last_post || c66?.last_pre || c66 || {};
    const h1 = lp.typed_h1 || {};
    const ai = lp.active_inference || {};
    bioState.h1Class = String(h1.h1_class || 'HARMONIC');
    bioState.h1Pair = Array.isArray(h1.dominant_pair) ? h1.dominant_pair : [];
    bioState.h1EdgeLabel = String(h1.dominant_edge || 'NONE');
    bioState.aiSurprise = Number(ai.surprise ?? c66?.last_surprise ?? 0);
    bioState.criticVerdict = String(lp.verdict || (c66?.critic_armed ? 'ARMED' : 'CERTIFIED'));
    if (bioState.criticVerdict === 'MODULATED' || bioState.h1Class === 'HAZARDOUS_OBSTRUCTION') {
      bioState.rings.push({ r: 0.16, alpha: 0.92, color: '#ff2e63' });
    } else if (bioState.criticVerdict === 'CONFIDENCE_CLAMPED' || bioState.h1Class === 'MILD_TENSION') {
      bioState.rings.push({ r: 0.14, alpha: 0.78, color: '#fbbf24' });
    }
    const pill = document.getElementById('bioCriticPill');
    if (pill) {
      const isAlert = bioState.criticVerdict === 'MODULATED' || bioState.h1Class === 'HAZARDOUS_OBSTRUCTION';
      const isWatch = !isAlert && (bioState.criticVerdict === 'CONFIDENCE_CLAMPED' || bioState.h1Class !== 'HARMONIC' || bioState.aiSurprise >= 1.5);
      pill.className = 'critic-pill ' + (isAlert ? 'alert' : (isWatch ? 'watch' : 'calm'));
      const tag = isAlert ? `O66 ${bioState.h1Pair.join('-') || 'CRITIC'}` : (isWatch ? `O66 S=${bioState.aiSurprise.toFixed(1)}` : `O66 CALM`);
      pill.textContent = tag;
      pill.title = `Organ 66 Critic (${bioState.criticVerdict}) | H^1=${bioState.h1Class} (${bioState.h1EdgeLabel}) | 56D Surprise=${bioState.aiSurprise.toFixed(2)}`;
    }
  });
  window.OrganismEventBus.on('bio:meta_observer', (p) => {
    if (!p || typeof bioState === 'undefined') return;
    bioState.lastMetaSnap = p;
    if (Array.isArray(p.e_pair_trajectory) && p.e_pair_trajectory.length && typeof _hydrateBioWaves === 'function') {
      _hydrateBioWaves({ organ68_observer: p }, null);
    }
    const lt = p.last_timeline || {};
    const fr = lt.flow_ribbon || {};
    const dial = lt.calibration_dial || {};
    const prov = lt.provenance || {};
    const dr = p.drift_alert || lt.drift_alert || {};
    const topbar = document.getElementById('symTopbar');
    if (topbar) {
      const flowState = dr.active || fr.h1_class === 'HAZARDOUS_OBSTRUCTION' ? 'drift' : (fr.h1_class === 'MILD_TENSION' ? 'tension' : 'harmonic');
      topbar.dataset.flow = flowState;
      if (fr.tooltip) topbar.title = fr.tooltip;
    }
    const mPill = document.getElementById('bioMetaPill');
    if (mPill) {
      const nF = Array.isArray(lt.fired) ? lt.fired.length : 0;
      const nS = Array.isArray(lt.suppressed) ? lt.suppressed.length : 0;
      mPill.className = 'meta-pill' + (dr.active ? ' drift' : '');
      mPill.textContent = dr.active ? `O68 DRIFT` : (nF || nS ? `O68 ${nF}F/${nS}S` : 'O68 FLOW');
      if (fr.tooltip) mPill.title = `${fr.tooltip} · Click for Organ 68 Decision Timeline`;
    }
    const calBtn = document.getElementById('calDialBadge');
    const calArc = document.getElementById('calDialArc');
    const calTxt = document.getElementById('calDialTxt');
    if (calBtn && calTxt && dial.cal_p != null) {
      const cp = Math.max(0, Math.min(1, Number(dial.cal_p)));
      const gap = Number(dial.overconf_gap || 0);
      const warn = Boolean(dial.overconf_warning);
      calBtn.className = 'cal-dial-pill' + (warn ? ' overconf' : '');
      if (calArc) {
        calArc.setAttribute('stroke-dashoffset', (47.1 * (1 - cp)).toFixed(1));
        calArc.setAttribute('stroke', warn ? '#f59e0b' : '#00f5c4');
      }
      const l38Tag = (dial.law38 && dial.law38.cautious_latched) ? 'L38 CAUT' : 'L38 CALM';
      calTxt.textContent = warn ? `CAL ${Math.round(cp * 100)}% · GAP +${Math.round(gap * 100)}%` : `CAL ${Math.round(cp * 100)}% · ${l38Tag}`;
      calBtn.title = `Mondrian Venn-Abers Dial: Calibrated ${(cp * 100).toFixed(1)}% vs Raw ${((dial.raw_p ?? cp) * 100).toFixed(1)}% | ${l38Tag} · Click for Organ 68 Timeline`;
    }
    const provBtn = document.getElementById('provBadge');
    const provTxt = document.getElementById('provTxt');
    if (provBtn && provTxt && prov.kind) {
      const cls = prov.kind === 'ORGAN_VERIFIED' ? 'verified' : (prov.kind === 'RAG_GROUNDED' ? 'rag' : 'memory');
      provBtn.className = `prov-pill ${cls}`;
      const shortLbl = String(prov.label || 'Training Memory');
      provTxt.textContent = shortLbl.length > 34 ? (shortLbl.slice(0, 32) + '..') : shortLbl;
      provBtn.title = `${prov.detail || shortLbl} · Click for full Organ 68 provenance`;
    }
    const toast = document.getElementById('sheafDriftToast');
    const toastMsg = document.getElementById('sheafDriftMsg');
    if (toast && toastMsg) {
      const driftKey = (dr.active && dr.message) ? `${dr.pair || 'DRIFT'}:${p.turns_observed || 0}:${dr.message}` : '';
      bioState.currentDriftKey = driftKey;
      if (driftKey && driftKey !== bioState.dismissedDriftKey) {
        toastMsg.textContent = dr.message;
        toast.classList.add('show');
      } else {
        toast.classList.remove('show');
      }
    }
  });
  window.OrganismEventBus.on('bio:awaken', () => {
    if (typeof bioState === 'undefined') return;
    bioState.awakenBloom = 0.25;
    bioState.awakenSpinBoost = 0.065;
    bioState.npuPulse = 1.0;
    bioState.rings.push({ r: 0.08, alpha: 0.96, color: '#00f5c4' });
    bioState.rings.push({ r: 0.22, alpha: 0.88, color: '#38bdf8' });
    bioState.rings.push({ r: 0.36, alpha: 0.90, color: '#e879f9' });
    if (typeof emitBioSpark === 'function') {
      for (let i = 0; i < 18; i++) emitBioSpark(i % 3 === 0 ? 'organ' : (i % 2 === 0 ? 'token' : 'thought'));
    }
  });
}

/* ---------- v39.0 Frameless Native Alienware Window Chrome, Silicon Rail & Tri-Species Awakening ---------- */
function _symNativeApi() {
  return (window.pywebview && window.pywebview.api) ? window.pywebview.api : null;
}

function _applyNativeWindowUiState(st) {
  if (!st || typeof st !== 'object') return;
  if (st.native) document.body.classList.add('sym-native-shell');
  const isFs = Boolean(st.fullscreen);
  const isMax = Boolean(st.maximized);
  document.body.classList.toggle('win-fullscreen', isFs);
  document.body.classList.toggle('win-windowed', !isMax && !isFs);
  const fsBtn = document.getElementById('btnAlienFs');
  if (fsBtn) fsBtn.classList.toggle('active', isFs);
  const maxIcon = document.getElementById('winMaxIcon');
  const maxBtn = document.getElementById('btnWinMax');
  if (maxIcon) {
    if (isMax && !isFs) {
      // Dual overlapping Alienware frames (Restore to windowed)
      maxIcon.innerHTML = '<rect x="3" y="5" width="8" height="8" rx="1.6"/><path d="M5.5 5V3.6A1.1 1.1 0 0 1 6.6 2.5h5.8A1.1 1.1 0 0 1 13.5 3.6v5.8a1.1 1.1 0 0 1-1.1 1.1H11"/>';
    } else {
      // Single bold frame (Snap to full-screen work area)
      maxIcon.innerHTML = '<rect x="2.8" y="2.8" width="10.4" height="10.4" rx="1.8"/>';
    }
  }
  if (maxBtn) {
    maxBtn.title = (isMax && !isFs) ? 'Restore to Floating Alienware Window' : 'Maximize Full-Screen';
  }
}

async function syncNativeWindowState() {
  const api = _symNativeApi();
  if (!api || typeof api.get_state !== 'function') return;
  try {
    const st = await api.get_state();
    _applyNativeWindowUiState(st);
  } catch (_) {}
}

async function symWinMinimize() {
  const api = _symNativeApi();
  if (api && typeof api.minimize === 'function') {
    try { await api.minimize(); } catch (_) {}
  }
}

async function symWinToggleMaximize() {
  const api = _symNativeApi();
  if (api && typeof api.toggle_maximize === 'function') {
    try {
      const st = await api.toggle_maximize();
      _applyNativeWindowUiState(st);
    } catch (_) {}
  }
}

async function symWinClose() {
  const api = _symNativeApi();
  if (api && typeof api.close_window === 'function') {
    try { await api.close_window(); } catch (_) {}
    return;
  }
  try { window.close(); } catch (_) {}
}

async function toggleAlienwareFullscreen() {
  const api = _symNativeApi();
  if (api && typeof api.toggle_fullscreen === 'function') {
    try {
      const st = await api.toggle_fullscreen();
      _applyNativeWindowUiState(st);
    } catch (_) {}
    return;
  }
  try {
    if (!document.fullscreenElement) {
      document.documentElement.requestFullscreen?.();
    } else {
      document.exitFullscreen?.();
    }
  } catch (_) {}
}

window.symWinMinimize = symWinMinimize;
window.symWinToggleMaximize = symWinToggleMaximize;
window.symWinClose = symWinClose;
window.toggleAlienwareFullscreen = toggleAlienwareFullscreen;

window.addEventListener('pywebviewready', () => {
  document.body.classList.add('sym-native-shell');
  syncNativeWindowState();
});
if (_symNativeApi()) {
  document.body.classList.add('sym-native-shell');
  syncNativeWindowState();
}

document.addEventListener('fullscreenchange', () => {
  if (_symNativeApi()) return;
  const b = document.getElementById('btnAlienFs');
  if (b) b.classList.toggle('active', Boolean(document.fullscreenElement));
});

// Native DWM drag + double-click snap on blank Alienware command deck topbar
(function wireAlienwareCommandDeck() {
  const bar = document.getElementById('symTopbar');
  if (!bar) return;
  const isInteractive = (el) => Boolean(el && el.closest && el.closest('button, a, input, select, textarea, .tab-btn, .theme-wrap, .brand, .silicon-rail, .win-chrome-cluster'));

  bar.addEventListener('mousedown', (ev) => {
    if (ev.button !== 0 || ev.detail >= 2 || isInteractive(ev.target)) return;
    const api = _symNativeApi();
    if (api && typeof api.begin_drag === 'function') {
      ev.preventDefault();
      Promise.resolve(api.begin_drag()).then(() => setTimeout(syncNativeWindowState, 180)).catch(() => {});
    }
  });
  bar.addEventListener('dblclick', (ev) => {
    if (isInteractive(ev.target)) return;
    if (_symNativeApi()) {
      ev.preventDefault();
      symWinToggleMaximize();
    } else {
      toggleAlienwareFullscreen();
    }
  });
  window.addEventListener('keydown', (ev) => {
    if (ev.key === 'F11' && _symNativeApi()) {
      ev.preventDefault();
      toggleAlienwareFullscreen();
    }
  });
  window.addEventListener('resize', () => {
    if (_symNativeApi()) syncNativeWindowState();
  });

  // Live Tri-Species Silicon Micro-Rail pulse coupling on OrganismEventBus
  if (window.OrganismEventBus) {
    const pulseDot = (id, ms) => {
      const el = document.getElementById(id);
      if (!el) return;
      el.classList.add('on', 'hot');
      clearTimeout(el._hotTimer);
      el._hotTimer = setTimeout(() => el.classList.remove('hot'), ms || 650);
    };
    window.OrganismEventBus.on('bio:phase', (p) => {
      const ph = String(p?.phase || '').toLowerCase();
      if (ph === 'sense' || ph === 'sheaf') pulseDot('siCpuDot', 800);
      if (ph === 'generate' || ph === 'organ') pulseDot('siGpuDot', 850);
      if (ph === 'npu' || ph === 'rag' || ph === 'seal') pulseDot('siNpuDot', 850);
    });
    window.OrganismEventBus.on('bio:npu_pulse', (p) => {
      const npuEl = document.getElementById('siNpuDot');
      if (npuEl) {
        const nx = p?.xdna2_npu || p?.status || {};
        const ready = Boolean(nx.vitis_ep_registered || nx.dpu_active || nx.npu_detected || nx.vitisai_active !== false);
        npuEl.classList.toggle('on', ready);
        if (ready) pulseDot('siNpuDot', 900);
      }
    });
    window.OrganismEventBus.on('bio:telemetry', (p) => {
      if (p?.streaming) pulseDot('siGpuDot', 500);
    });
  }
})();

(function runOrganismAwakeningSequence() {
  const overlay = document.getElementById('bioAwakenOverlay');
  const cv = document.getElementById('awakenCanvas');
  try {
    const isStandaloneApp = window.matchMedia && window.matchMedia('(display-mode: standalone)').matches;
    if (!_symNativeApi() && (isStandaloneApp || window.toolbar?.visible === false) && window.screen && window.outerWidth < window.screen.availWidth * 0.92) {
      window.moveTo(0, 0);
      window.resizeTo(window.screen.availWidth, window.screen.availHeight);
    }
  } catch (_) {}

  if (!overlay || !cv) {
    document.body.classList.remove('awaken-active');
    return;
  }
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    overlay.classList.add('done');
    document.body.classList.remove('awaken-active');
    return;
  }

  const gpuP = document.getElementById('awakenGpu');
  const cpuP = document.getElementById('awakenCpu');
  const npuP = document.getElementById('awakenNpu');
  const subEl = document.getElementById('awakenSub');
  const t0 = performance.now();
  const totalMs = 1520;
  let finished = false;
  let rafId = 0;

  const finishAwaken = () => {
    if (finished) return;
    finished = true;
    if (rafId) cancelAnimationFrame(rafId);
    document.body.classList.add('awaken-entering');
    overlay.classList.add('dissolving');
    if (window.OrganismEventBus) window.OrganismEventBus.emit('bio:awaken', { ts: Date.now() });
    setTimeout(() => {
      overlay.classList.add('done');
      document.body.classList.remove('awaken-active', 'awaken-entering');
    }, 620);
  };

  // Hard timer fail-safe so awakening always completes smoothly even if frame delivery is throttled
  setTimeout(finishAwaken, totalMs + 350);
  overlay.addEventListener('click', finishAwaken, { once: true });
  window.addEventListener('keydown', finishAwaken, { once: true });

  const tendrils = Array.from({ length: 18 }, (_, i) => ({
    ang: (i / 18) * Math.PI * 2 + (i % 2) * 0.14,
    phase: i * 0.7,
    len: 0.65 + (i % 4) * 0.14,
    col: i % 3 === 0 ? '#00f5c4' : (i % 3 === 1 ? '#38bdf8' : '#c084fc'),
  }));

  function drawAwakenFrame(now) {
    if (finished) return;
    const elapsed = now - t0;
    const p = Math.max(0, Math.min(1, elapsed / totalMs));
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = window.innerWidth || 1440;
    const h = window.innerHeight || 900;
    if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) {
      cv.width = Math.round(w * dpr);
      cv.height = Math.round(h * dpr);
    }
    const ctx = cv.getContext('2d');
    if (!ctx) { finishAwaken(); return; }
    ctx.save();
    ctx.scale(dpr, dpr);
    ctx.clearRect(0, 0, w, h);

    const cx = w * 0.5;
    const cy = h * 0.44;
    const maxR = Math.min(w, h) * 0.25;
    const easeOut = 1 - Math.pow(1 - Math.min(1, p * 1.25), 3);

    if (p >= 0.18 && gpuP) gpuP.classList.add('lit');
    if (p >= 0.40 && cpuP) cpuP.classList.add('lit');
    if (p >= 0.60 && npuP) npuP.classList.add('lit');
    if (p >= 0.64 && subEl) subEl.textContent = 'TRI-SPECIES RESONANCE LOCKED · ENTERING SANCTUARY';

    const auraR = maxR * (0.28 + easeOut * 1.55);
    const ag = ctx.createRadialGradient(cx, cy, 2, cx, cy, auraR);
    ag.addColorStop(0, 'rgba(255, 255, 255, 0.85)');
    ag.addColorStop(0.16, 'rgba(0, 245, 196, 0.42)');
    ag.addColorStop(0.46, 'rgba(56, 189, 248, 0.20)');
    ag.addColorStop(0.75, 'rgba(192, 132, 252, 0.12)');
    ag.addColorStop(1, 'transparent');
    ctx.fillStyle = ag;
    ctx.beginPath(); ctx.arc(cx, cy, auraR, 0, Math.PI * 2); ctx.fill();

    tendrils.forEach((td) => {
      const reach = maxR * td.len * Math.min(1.15, easeOut * 1.25);
      const a = td.ang + p * 0.42;
      const midR = reach * 0.52;
      const bend = Math.sin(p * 6.5 + td.phase) * 26 * easeOut;
      const mx = cx + Math.cos(a) * midR - Math.sin(a) * bend;
      const my = cy + Math.sin(a) * midR + Math.cos(a) * bend;
      const ex = cx + Math.cos(a) * reach;
      const ey = cy + Math.sin(a) * reach;
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.quadraticCurveTo(mx, my, ex, ey);
      ctx.strokeStyle = td.col + '88';
      ctx.lineWidth = 1.4;
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(ex, ey, 2.4 * easeOut, 0, Math.PI * 2);
      ctx.fillStyle = '#ffffffcc';
      ctx.fill();
    });

    const rings = [
      { start: 0.08, rad: maxR * 0.56, col: '#00f5c4', w: 2.2, tiltY: 1.0, rot: p * 1.9 },
      { start: 0.28, rad: maxR * 0.84, col: '#38bdf8', w: 1.9, tiltY: 0.66, rot: -p * 2.4 },
      { start: 0.46, rad: maxR * 1.10, col: '#e879f9', w: 1.8, tiltY: 0.52, rot: p * 1.6 + 0.9 },
    ];
    rings.forEach((rg) => {
      const rp = Math.max(0, Math.min(1, (p - rg.start) / 0.45));
      if (rp <= 0) return;
      const rEase = 1 - Math.pow(1 - rp, 3);
      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate(rg.rot);
      ctx.scale(1, rg.tiltY);
      ctx.beginPath();
      ctx.arc(0, 0, rg.rad * (0.25 + 0.75 * rEase), 0, Math.PI * 2);
      ctx.strokeStyle = rg.col + 'cc';
      ctx.lineWidth = rg.w;
      ctx.shadowColor = rg.col;
      ctx.shadowBlur = 14;
      ctx.stroke();
      const orbX = rg.rad * (0.25 + 0.75 * rEase);
      ctx.beginPath();
      ctx.arc(orbX, 0, 4.2, 0, Math.PI * 2);
      ctx.fillStyle = '#ffffff';
      ctx.fill();
      ctx.restore();
    });

    const coreR = 6 + easeOut * 16 + Math.sin(elapsed * 0.012) * 2.5;
    const cg = ctx.createRadialGradient(cx, cy, 1, cx, cy, coreR * 1.8);
    cg.addColorStop(0, '#ffffff');
    cg.addColorStop(0.42, '#00f5c4ee');
    cg.addColorStop(1, 'transparent');
    ctx.fillStyle = cg;
    ctx.beginPath(); ctx.arc(cx, cy, coreR * 1.8, 0, Math.PI * 2); ctx.fill();

    ctx.restore();

    if (elapsed >= totalMs * 0.76) {
      finishAwaken();
      return;
    }
    rafId = requestAnimationFrame(drawAwakenFrame);
  }
  rafId = requestAnimationFrame(drawAwakenFrame);
})();

if (typeof window.bootSymbiotePortal === 'function') {
  window.bootSymbiotePortal();
}
if (typeof latestStatus !== 'undefined' && latestStatus && window.OrganismEventBus) {
  if (latestStatus.xdna2_npu) {
    window.OrganismEventBus.emit('bio:npu_pulse', {
      xdna2_npu: latestStatus.xdna2_npu,
      organ65_rag: latestStatus.organ65_rag,
      organ65_witness: latestStatus.organ65_witness,
      whisper_stt: latestStatus.whisper_stt,
      pulse: 0.45,
    });
  }
  if (latestStatus.organ66_critic || latestStatus.container_probe) {
    window.OrganismEventBus.emit('bio:critic_pulse', {
      organ66_critic: latestStatus.organ66_critic,
      container_probe: latestStatus.container_probe,
    });
  }
}
