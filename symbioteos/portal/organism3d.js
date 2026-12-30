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
  { id: 'Organ69_Imagine', short: 'O69 Vis', kind: 'imagine', probe: 'Invoke Organ69_Imagine right now to report live Vulkan Visual Cortex status, resident hot speed pack, and buffered creations.' },
  // v74.0 Frontier Scientific, Formal & Bio-Autonomic Outer Cortex Ring (Organs 70-103)
  { id: 'Organ70_SymbioteSight', short: 'O70 Sight', kind: 'imagine', shell: 'frontier', probe: 'Invoke Organ70_SymbioteSight right now to report live Qwen3-VL visual cortex status.' },
  { id: 'Organ73_ChemLab', short: 'O73 Chem', kind: 'chem', shell: 'frontier', probe: 'Analyze tetrahedral N4 (SMILES N12N3N1N23) molecular properties, valence, and isotope mass.' },
  { id: 'Organ74_BioEngine', short: 'O74 Bio', kind: 'bio', shell: 'frontier', probe: 'Analyze DNA sequence ATGGCCATTGTAATGGGCCGCTGAAAGGGTGCCCGATAG for GC%, melting temp, and ORFs.' },
  { id: 'Organ75_QuantumLab', short: 'O75 Quant', kind: 'quantum', shell: 'frontier', probe: 'Simulate a 2-qubit Bell state with Lindblad T1/T2 decoherence and report purity and CHSH S.' },
  { id: 'Organ77_CausalStrategy', short: 'O77 Caus', kind: 'formal', shell: 'frontier', probe: 'Run a Pearl do-calculus backdoor adjustment and Simpson paradox reversal check.' },
  { id: 'Organ78_FalsificationIsomorphism', short: 'O78 Fals', kind: 'discovery', shell: 'frontier', probe: 'Map the causal ceiling chain separating BCS weak-coupling superconductors from room-temperature candidates.' },
  { id: 'Organ82_PhysicsLab', short: 'O82 Phys', kind: 'physics', shell: 'frontier', probe: 'Compute Paul trap Mathieu q stability and Schwarzschild metric parameters.' },
  { id: 'Organ84_OpticsPhotonics', short: 'O84 Opt', kind: 'physics', shell: 'frontier', probe: 'Analyze an optical cavity with R1=R2=0.2 m and L=1.0 m plus its 300 K Wien blackbody peak.' },
  { id: 'Organ86_MaterialsLab', short: 'O86 Mat', kind: 'discovery', shell: 'frontier', probe: 'Compute BCS pairing gap at Tc=9.25 K and Tc=300 K plus graphene tight-binding Dirac cones.' },
  { id: 'Organ87_VectorStudio', short: 'O87 Vec', kind: 'vis', shell: 'frontier', probe: 'Render a scientific schematic SVG blueprint of an optical cavity apparatus.' },
  { id: 'Organ89_InverseDesignLab', short: 'O89 Inv', kind: 'physics', shell: 'frontier', probe: 'Compute the exact Diosi-Penrose / CSL gravitational collapse feasibility window and UHV pressure requirement.' },
  { id: 'Organ90_NanoTechLab', short: 'O90 Nano', kind: 'chem', shell: 'frontier', probe: 'Analyze single-walled carbon nanotube (8,6) chirality diameter, Kataura transition, and 0.34 nm guest fit.' },
  { id: 'Organ95_AutonomousDiscoveryLoop', short: 'O95 Loop', kind: 'discovery', shell: 'frontier', probe: 'Run an autonomous falsification sweep mapping the optical cavity paraxial stability island.' },
  { id: 'Organ97_ForensicPeerReviewer', short: 'O97 Audit', kind: 'forensics', shell: 'frontier', probe: 'Run hostile physical, isotope, optical, and GRIM statistical forensic audit checks.' },
  { id: 'Organ100_SpatialCADLab', short: 'O100 CAD', kind: 'vis', shell: 'frontier', probe: 'Generate a watertight 3D printable SWCNT (8,6) cage STL/OBJ manifold with Euler characteristic audit.' },
  { id: 'Organ102_FormalProofKernel', short: 'O102 Z3', kind: 'formal', shell: 'frontier', probe: 'Formally prove symmetric optical cavity stability and our 10-invariant zero-trust sleep gate via Z3 SMT.' },
  { id: 'Organ103_BioNetwork', short: 'O103 BioNet', kind: 'bionet', shell: 'frontier', probe: 'Invoke Organ103_BioNetwork right now to inspect live receptor bindings, Quorum Ignition state, and Hebbian synergy weights.' },
  { id: 'Organ104_CyberneticControlSpine', short: 'O104 PID', kind: 'bionet', shell: 'frontier', probe: 'Invoke Organ104_CyberneticControlSpine right now to inspect Conformal Risk PID thresholds, homeostatic organ gains, Blind-Spot Mastery Graduation, and 3-factor neuromodulation.' },
  { id: 'Organ105_MotifCrystallizer', short: 'O105 Motif', kind: 'formal', shell: 'frontier', probe: 'Invoke Organ105_MotifCrystallizer right now to mine and inspect replay-verified crystallized triadic circuits from Organ 103 W_syn.' },
  { id: 'Organ106_GenomicsRNALab', short: 'O106 RNA/DNA', kind: 'bio', shell: 'frontier', probe: 'Use Organ106_GenomicsRNALab to fold RNA GGGAAACCCUUUGGGCCC, compute MFE and Persistent Sheaf Laplacian rigidity, and score variant/CRISPR impact.' },
  { id: 'Organ107_LivingOrganismLab', short: 'O107 Organism', kind: 'bio', shell: 'frontier', probe: 'Use Organ107_LivingOrganismLab to run a Gillespie SSA toggle switch, Turing morphogenesis dispersion, and Eigen quasispecies error-threshold audit.' },
  { id: 'Organ108_InfoGameTopologyLab', short: 'O108 InfoGame', kind: 'math', shell: 'frontier', probe: 'Use Organ108_InfoGameTopologyLab to compute Blahut-Arimoto channel capacity, exact Nash equilibria, Shapley attribution, and Simplicial Hodge Betti numbers.' },
];
const ORGAN_PIGMENTS = {
  math: { a: '#00ff9d', b: '#06b6d4', c: '#34d399', label: 'Exact Math' },
  logic: { a: '#fbbf24', b: '#f97316', c: '#fb7185', label: 'Graph & Logic' },
  vis: { a: '#c084fc', b: '#ec4899', c: '#818cf8', label: 'Creative Studio' },
  imagine: { a: '#00f5c4', b: '#e879f9', c: '#38bdf8', label: 'Organ 69 Visual Cortex' },
  xray: { a: '#38bdf8', b: '#00f5c4', c: '#e0f2fe', label: 'Spectral X-Ray' },
  agentic: { a: '#38bdf8', b: '#818cf8', c: '#e0f2fe', label: 'PEGASUS Agentic' },
  sleep: { a: '#a855f7', b: '#38bdf8', c: '#e9d5ff', label: 'Safe Sleep' },
  foresight: { a: '#00f5c4', b: '#f472b6', c: '#99f6e4', label: 'Law 37 Foresight' },
  immune: { a: '#ff2e63', b: '#f43f5e', c: '#fb7185', label: 'Immune Defense' },
  chem: { a: '#22d3ee', b: '#10b981', c: '#67e8f9', label: 'Chem & Nano Lab' },
  bio: { a: '#34d399', b: '#2dd4bf', c: '#a7f3d0', label: 'Bio & Neuro Lab' },
  quantum: { a: '#818cf8', b: '#c084fc', c: '#38bdf8', label: 'Quantum Hilbert Lab' },
  physics: { a: '#38bdf8', b: '#fde047', c: '#00f5c4', label: 'Physics & Optics' },
  formal: { a: '#10b981', b: '#38bdf8', c: '#d1fae5', label: 'Formal Z3 Proof' },
  discovery: { a: '#fb923c', b: '#fbbf24', c: '#fde68a', label: 'Discovery & Materials' },
  forensics: { a: '#f43f5e', b: '#f59e0b', c: '#fda4af', label: 'Forensic Auditor' },
  bionet: { a: '#00ff9d', b: '#38bdf8', c: '#e0f2fe', label: 'Bio-Autonomic Network' },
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
  // v74.0 Organ 103 Bio-Autonomic Cross-Organ Network (Persistent Gradient Pathways, Active Locks & Signal Trains)
  bioQuorumState: 'REST',
  bioQuorumScore: 0.0,
  bioQuorumWave: 0.0,
  bioBoundAffinities: {},
  bioSynergyEdges: [],
  bioReflexArcs: [],
  bioPathways: {},
  organLock: {},
  lastTurnOrgan: '',
  cyberPidKd: 0.42,
  cyberShieldCount: 0,
  crystallizedMotifs: [],
  bcmThetaM: 0.70,
  lastRagSnap: null,
  lastWitnessSnap: null,
  lastWhisperSnap: null,
  awakenBloom: 1.0,
  awakenSpinBoost: 0.0,
  // v51.0 Unified OS Vitals + Human Attention State Ergonomics
  humanState: 'READING', // READING | COMPOSING | SYNTHESIZING | AMBIENT_IDLE
  adaptiveCalm: true,
  osCpuPct: 0.0,
  osCpuSmooth: 0.0,
  osRamPct: 0.0,
  osRamFreeGb: 0.0,
  osLlamaRssMb: 0.0,
  osPyRssMb: 0.0,
  osDiskFreeGb: 0.0,
  osImagineState: 'IDLE',
  osDagHops: 0,
  lastOsVitals: null,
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
  if (window.SymbioteDNALab) {
    if (m === 'dna_lab') window.SymbioteDNALab.open();
    else window.SymbioteDNALab.close();
  }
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

  // v75.2 Zero-Freeze Throttle: coalesce DOM legend + Token MRI HUD updates to ~7 Hz instead of every token!
  const nowMri = performance.now();
  if ((nowMri - (bioState._lastMriDomMs || 0)) >= 140) {
    bioState._lastMriDomMs = nowMri;
    if (typeof _syncWaveLegendValues === 'function') _syncWaveLegendValues();
    if (bioState.mode === 'token_mri') {
      renderTokenMriHud();
      drawTokenMriCanvas();
    }
  }
  // Emit colored bifurcation spark inside the 3D Living Organism on high-entropy forks!
  if (isFork) emitBioSpark('fork');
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
  if (window.SymbioteSciDash && typeof window.SymbioteSciDash.toggleStageMode === 'function') {
    window.SymbioteSciDash.toggleStageMode();
    return;
  }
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

function _resolveBioSatId(organName) {
  const low = String(organName || '').toLowerCase();
  if (!low) return ORG_SATELLITES[0].id;
  const exact = ORG_SATELLITES.find((o) => o.id.toLowerCase() === low);
  if (exact) return exact.id;
  const numM = low.match(/organ[_\s]?(\d+)/);
  if (numM) {
    const byNum = ORG_SATELLITES.find((o) => o.id.toLowerCase().startsWith(`organ${numM[1]}_`) || o.id.toLowerCase().startsWith(`organ_${numM[1]}_`));
    if (byNum) return byNum.id;
  }
  const fuzzy = ORG_SATELLITES.find((o) => low.includes(o.id.toLowerCase().split('_').pop()));
  return (fuzzy || ORG_SATELLITES[0]).id;
}

function _hexRgba(hex, alpha) {
  const [r, g, b] = _hexToRgb(hex);
  const a = Math.max(0, Math.min(1, Number(alpha) || 0));
  return `rgba(${r},${g},${b},${a.toFixed(3)})`;
}

function _touchBioPathway(srcName, dstName, opts) {
  const srcId = _resolveBioSatId(srcName);
  const dstId = _resolveBioSatId(dstName);
  if (!srcId || !dstId || srcId === dstId) return null;
  const o = opts || {};
  const key = `${srcId}->${dstId}`;
  const srcSat = ORG_SATELLITES.find((s) => s.id === srcId) || ORG_SATELLITES[0];
  const dstSat = ORG_SATELLITES.find((s) => s.id === dstId) || ORG_SATELLITES[0];
  const pigA = ORGAN_PIGMENTS[srcSat.kind] || ORGAN_PIGMENTS.bionet;
  const pigB = ORGAN_PIGMENTS[dstSat.kind] || ORGAN_PIGMENTS.bionet;
  let pw = bioState.bioPathways[key];
  if (!pw) {
    pw = {
      key,
      src: srcId,
      dst: dstId,
      weight: Math.max(0.15, Math.min(1.0, Number(o.weight ?? 0.35))),
      activity: 0.0,
      hits: 0,
      colorA: pigA.a,
      colorB: pigB.a,
      colorC: pigB.c,
      cytokine: '',
      cytokineAlpha: 0.0,
      lastFired: 0,
      signals: [],
    };
    bioState.bioPathways[key] = pw;
  }
  if (typeof o.weight === 'number' && !Number.isNaN(o.weight)) {
    pw.weight = Math.max(pw.weight, Math.min(1.0, o.weight));
  }
  if (typeof o.boost === 'number' && o.boost > 0) {
    pw.activity = Math.min(1.0, Math.max(pw.activity, o.boost) + (pw.hits > 0 ? 0.08 : 0.0));
    pw.hits += 1;
    pw.lastFired = performance.now();
  }
  if (o.cytokine) {
    pw.cytokine = String(o.cytokine).slice(0, 26);
    pw.cytokineAlpha = Math.max(pw.cytokineAlpha, o.boost ? 0.95 : 0.45);
  }
  const nBurst = Math.max(0, Math.min(6, Number(o.burstCount || 0)));
  for (let k = 0; k < nBurst; k++) {
    pw.signals.push({
      prog: -k * 0.14,
      speed: 0.011 + Math.min(0.012, pw.weight * 0.008 + pw.activity * 0.006),
      size: 2.8 + pw.activity * 2.0 - k * 0.25,
      color: k === 0 ? '#ffffff' : pigB.a,
    });
  }
  if (pw.signals.length > 10) pw.signals = pw.signals.slice(-10);
  // Keep organ locks active along active pathways
  if (o.boost && o.boost >= 0.45) {
    bioState.organLock[srcId] = Math.max(bioState.organLock[srcId] || 0, Math.min(1.0, o.boost));
    bioState.organLock[dstId] = Math.max(bioState.organLock[dstId] || 0, Math.min(1.0, o.boost));
  }
  return pw;
}

function triggerBioNetIgnition(payload) {
  if (!payload || typeof payload !== 'object') return;
  const qState = String(payload.quorum_state || 'REST');
  const qScore = Number(payload.quorum_score || 0);
  bioState.bioQuorumState = qState;
  bioState.bioQuorumScore = qScore;
  bioState.lastTurnOrgan = '';
  const affMap = {};
  (payload.bound_details || []).forEach((bd) => {
    const sid = _resolveBioSatId(bd.organ);
    const aff = Number(bd.affinity || 0.5);
    affMap[sid] = aff;
    bioState.organPulse[sid] = Math.max(bioState.organPulse[sid] || 0, 0.42 + 0.50 * aff);
    bioState.organLock[sid] = Math.max(bioState.organLock[sid] || 0, 0.38 + 0.48 * aff);
    bioState.firedOrgans.add(sid);
  });
  bioState.bioBoundAffinities = affMap;
  if (Array.isArray(payload.active_synergy_edges) && payload.active_synergy_edges.length) {
    const merged = new Map();
    bioState.bioSynergyEdges.forEach((e) => merged.set(`${e.src}->${e.dst}`, e));
    payload.active_synergy_edges.forEach((e) => {
      const s = _resolveBioSatId(e.src);
      const d = _resolveBioSatId(e.dst);
      if (s !== d) {
        merged.set(`${s}->${d}`, { src: s, dst: d, weight: Number(e.weight || 0.35), hot: true });
        _touchBioPathway(s, d, { weight: Number(e.weight || 0.35), boost: 0.62, burstCount: 2 });
      }
    });
    bioState.bioSynergyEdges = Array.from(merged.values()).slice(0, 32);
  }
  if (qState === 'GLOBAL_IGNITION') {
    bioState.bioQuorumWave = 1.0;
    bioState.organPulse.Organ103_BioNetwork = 1.0;
    bioState.organLock.Organ103_BioNetwork = 1.0;
    bioState.rings.push({ r: 0.14, alpha: 0.92, color: '#00ff9d' });
    bioState.rings.push({ r: 0.28, alpha: 0.72, color: '#38bdf8' });
    setBioTheme('sensing', `QUORUM IGNITION (${(payload.bound_organs || []).length} ORGANS · Q=${qScore.toFixed(2)})`);
  } else if (qState === 'LOCAL_REFLEX') {
    bioState.bioQuorumWave = Math.max(bioState.bioQuorumWave, 0.55);
    bioState.organPulse.Organ103_BioNetwork = Math.max(bioState.organPulse.Organ103_BioNetwork || 0, 0.72);
    bioState.organLock.Organ103_BioNetwork = Math.max(bioState.organLock.Organ103_BioNetwork || 0, 0.68);
    bioState.rings.push({ r: 0.18, alpha: 0.68, color: '#38bdf8' });
  }
}

function triggerBioNetReflex(arc) {
  if (!arc || typeof arc !== 'object') return;
  const srcId = _resolveBioSatId(arc.src_organ || 'Organ103_BioNetwork');
  const dstId = _resolveBioSatId(arc.dst_organ || 'Organ102_FormalProofKernel');
  bioState.organPulse[srcId] = 1.0;
  bioState.organPulse[dstId] = 1.0;
  bioState.organLock[srcId] = 1.0;
  bioState.organLock[dstId] = 1.0;
  bioState.organScale[dstId] = Math.max(bioState.organScale[dstId] || 1.0, 3.0);
  bioState.firedOrgans.add(srcId);
  bioState.firedOrgans.add(dstId);
  bioState.lastTurnOrgan = dstId;
  const dstSat = ORG_SATELLITES.find((o) => o.id === dstId) || ORG_SATELLITES[0];
  const pig = ORGAN_PIGMENTS[dstSat.kind] || ORGAN_PIGMENTS.bionet;
  // Carve / intensify persistent living gradient pathway and fire a 4-pulse signal train!
  _touchBioPathway(srcId, dstId, {
    weight: 0.58,
    boost: 1.0,
    cytokine: String(arc.cytokine || 'REFLEX'),
    burstCount: 4,
  });
  // Immediately reinforce visible mycelial edge
  const ex = bioState.bioSynergyEdges.find((e) => e.src === srcId && e.dst === dstId);
  if (ex) { ex.weight = Math.min(1.0, ex.weight + 0.08); ex.hot = true; }
  else if (srcId !== dstId) bioState.bioSynergyEdges.push({ src: srcId, dst: dstId, weight: 0.48, hot: true });
  bioState.rings.push({ r: 0.22, alpha: 0.85, color: pig.a });
}

function triggerCyberneticNeuromod(nm) {
  if (!nm || typeof nm !== 'object') return;
  const rippleMap = {
    ltp_emerald: '#00ff9d',
    ltd_crimson: '#ff2e63',
    recal_amber: '#fbbf24',
    tone_violet: '#c084fc',
  };
  const col = rippleMap[nm.ripple] || '#38bdf8';
  if (typeof nm.new_kd === 'number') bioState.cyberPidKd = nm.new_kd;
  bioState.organPulse.Organ104_CyberneticControlSpine = 1.0;
  bioState.organLock.Organ104_CyberneticControlSpine = 1.0;
  bioState.rings.push({ r: 0.12, alpha: 0.96, color: col });
  bioState.rings.push({ r: 0.26, alpha: 0.78, color: col });
  bioState.rings.push({ r: 0.44, alpha: 0.52, color: '#ffffff' });
  const delta = Number(nm.delta || 0);
  (nm.edges_sculpted || []).forEach((ed) => {
    const pw = _touchBioPathway(ed.src, ed.dst, {
      weight: Number(ed.after || 0.4),
      boost: delta > 0 ? 1.0 : 0.75,
      cytokine: delta > 0 ? `LTP +${Math.abs(Number(ed.delta_w || 0)).toFixed(2)}` : `LTD ${Number(ed.delta_w || 0).toFixed(2)}`,
      burstCount: 3,
    });
    if (pw) pw.weight = Math.max(0.08, Math.min(1.0, Number(ed.after || pw.weight)));
  });
  (nm.organs_affected || []).forEach((org) => {
    const sid = _resolveBioSatId(org);
    bioState.organPulse[sid] = Math.max(bioState.organPulse[sid] || 0, 0.85);
    bioState.organLock[sid] = Math.max(bioState.organLock[sid] || 0, delta > 0 ? 0.95 : 0.55);
  });
  setBioTheme(delta >= 0 ? 'verified' : 'tension', `3-FACTOR NEUROMOD (${String(nm.feedback || '').toUpperCase()} · Kd=${Number(nm.new_kd || 0.42).toFixed(2)})`);
}

window.triggerBioNetIgnition = triggerBioNetIgnition;
window.triggerBioNetReflex = triggerBioNetReflex;
window.triggerCyberneticNeuromod = triggerCyberneticNeuromod;

function triggerOrganSynapse(organName, status) {
  const name = String(organName || '');
  bioState.activeOrgan = name;
  const key = _resolveBioSatId(name);
  const sat = ORG_SATELLITES.find((o) => o.id === key) || ORG_SATELLITES[0];
  bioState.organPulse[key] = 1.0;
  bioState.organLock[key] = 1.0;
  bioState.organScale[key] = Math.max(bioState.organScale[key] || 1.0, 3.4);
  bioState.firedOrgans.add(key);
  // Forge a persistent gradient pathway between consecutive organs fired in sequence!
  if (bioState.lastTurnOrgan && bioState.lastTurnOrgan !== key) {
    _touchBioPathway(bioState.lastTurnOrgan, key, {
      weight: 0.44,
      boost: 0.92,
      cytokine: status === 'EXACT_VERIFIED' ? 'VERIFIED_HOP' : 'SIGNAL_ROUTE',
      burstCount: 3,
    });
  }
  bioState.lastTurnOrgan = key;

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
  if (d.organ103_bionet && typeof d.organ103_bionet === 'object') {
    const bn = d.organ103_bionet;
    const rawEdges = Array.isArray(bn.top_synergy_edges) ? bn.top_synergy_edges : (Array.isArray(bn.active_synergy_edges) ? bn.active_synergy_edges : []);
    if (rawEdges.length) {
      bioState.bioSynergyEdges = rawEdges
        .map((e) => ({ src: _resolveBioSatId(e.src), dst: _resolveBioSatId(e.dst), weight: Number(e.weight || 0.3), hot: false }))
        .filter((e) => e.src !== e.dst)
        .slice(0, 30);
      bioState.bioSynergyEdges.forEach((e) => {
        _touchBioPathway(e.src, e.dst, { weight: e.weight, boost: 0, burstCount: 0 });
      });
    }
    if (Array.isArray(bn.recent_reflex_arcs) && bn.recent_reflex_arcs.length) {
      bn.recent_reflex_arcs.slice(-6).forEach((ra) => {
        _touchBioPathway(ra.src_organ || 'Organ103_BioNetwork', ra.dst_organ || 'Organ102_FormalProofKernel', {
          weight: 0.56,
          boost: 0.78,
          cytokine: ra.cytokine || 'REFLEX',
          burstCount: 2,
        });
      });
    }
    const lig = bn.last_ignition || (bn.quorum_state ? bn : null);
    if (lig && lig.quorum_state) {
      bioState.bioQuorumState = String(lig.quorum_state);
      bioState.bioQuorumScore = Number(lig.quorum_score || 0);
      if (Array.isArray(lig.bound_details)) {
        lig.bound_details.forEach((bd) => {
          const sid = _resolveBioSatId(bd.organ);
          const aff = Number(bd.affinity || 0.4);
          bioState.bioBoundAffinities[sid] = Math.max(bioState.bioBoundAffinities[sid] || 0, aff);
          bioState.organLock[sid] = Math.max(bioState.organLock[sid] || 0, 0.34 + 0.36 * aff);
        });
      }
    }
  }
  if (d.organ104_cybernetic && typeof d.organ104_cybernetic === 'object') {
    const cyb = d.organ104_cybernetic;
    const lr = cyb.last_regulation || cyb;
    if (typeof lr.effective_kd === 'number') bioState.cyberPidKd = lr.effective_kd;
    else if (typeof lr.pid_kd === 'number') bioState.cyberPidKd = lr.pid_kd;
    if (Array.isArray(lr.active_shields)) bioState.cyberShieldCount = lr.active_shields.length;
  }
  if (d.organ103_bionet && typeof d.organ103_bionet.bcm_theta_m === 'number') {
    bioState.bcmThetaM = d.organ103_bionet.bcm_theta_m;
  }
  if (d.organ105_motifs && Array.isArray(d.organ105_motifs.circuits)) {
    bioState.crystallizedMotifs = d.organ105_motifs.circuits.slice(0, 6);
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
    const bioTag = bioState.bioQuorumState && bioState.bioQuorumState !== 'REST' ? ` · BioNet:${bioState.bioQuorumState}(Q=${bioState.bioQuorumScore.toFixed(2)}, Kd=${Number(bioState.cyberPidKd || 0.42).toFixed(2)})` : '';
    chip.textContent = `Qwen4 k=8 + Mamba-370M · Sheaf E=${bioState.sheafEnergy.toFixed(2)} (${shortSh}${perTag}) · L32 w=${bioState.coronaWidth.toFixed(2)} · L33 E=${bioState.law33E.toFixed(2)}/${bioState.law33Ville.toFixed(0)}${mriTag}${novTag}${bioTag}`;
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
    ? `WEIGHTS (${fr.domain || 'GEN'}): GPU=${sw.gpu} · CPU=${sw.cpu} · NPU=${sw.npu}${sw.sight != null ? ` · SIGHT=${sw.sight}` : ''}${fr.sentinel_dissent ? ' [SENTINEL DISSENT]' : ''}`
    : `E-PAIR DRIFT: ${dr.active ? `${dr.pair} ALERT (mean=${dr.recent_mean}, slope=${dr.slope})` : 'CALM'}`;
  const rel = lt.relative_sheaf || null;
  const relLine = rel
    ? `RELATIVE SHEAF H^1(X, A_GPU): ${rel.relative_regime} (E_rel=${rel.e_rel_ratio}, E_int=${rel.e_internal_gpu}, E_cross=${rel.e_cross_boundary}, lambda2=${rel.hodge_lambda2})\n`
    : '';
  const icaP = lt.ica_concept_pairs || {};
  const icaConf = Array.isArray(icaP.top_conflicts) && icaP.top_conflicts.length ? icaP.top_conflicts.join(', ') : '';
  const icaHarm = Array.isArray(icaP.top_harmonics) && icaP.top_harmonics.length ? icaP.top_harmonics.join(', ') : '';
  const icaLine = (icaConf || icaHarm)
    ? `ICA CONCEPTS (Organ 71): ${icaConf ? `Conflicts [${icaConf}]` : 'No conflict'}${icaHarm ? ` | Harmonics [${icaHarm}]` : ''}\n`
    : '';
  openBioActuator(
    `Organ 68 · Decision Timeline (Turn #${lt.turn ?? o68.turns_observed ?? 0})`,
    `PROVENANCE: ${prov.label || 'Ready'} (${prov.kind || 'IDLE'}, sha=${prov.sha || '--'})\n` +
    `CALIBRATION: ${dialStr}\n` +
    `${swLine} | DRIFT: ${dr.active ? `${dr.pair} ALERT` : 'CALM'}\n` +
    relLine +
    icaLine +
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
  if (kind === 'imagine') {
    const im = bioState.imagineSync || {};
    const phaseTxt = im.active ? `${im.phase || 'SYNTHESIZING'} (${im.step || 0}/${im.total_steps || 4})` : 'STANDBY (HOT READY)';
    openBioActuator(
      'Organ 69 · Visual Cortex & Synthesis Buffer',
      `State: ${phaseTxt}\nEngine: ${im.engine || 'Vulkan sd-server async'} | Pack: ${im.pack || 'FLUX.2-klein'}\nMode: Direct Chat-in-Flow Buffer + Synaptic 3D Tethers | 0.0 MB Python VRAM`,
      [
        { label: 'Open Imagine Studio', onClick: () => { closeBioActuator(); if (typeof switchTab === 'function') switchTab('imagine'); } },
        { label: 'Toggle Visual Buffer', onClick: () => { closeBioActuator(); if (window.SymbioteImagine && window.SymbioteImagine.toggleBufferRail) window.SymbioteImagine.toggleBufferRail(); } },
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

  // Draggable Translucent Glass Split-Divider (3D-On: 35..70% reset 47%; 3D-Off SciDash: 45..82% reset 65%)
  const handle = document.getElementById('splitHandle');
  const split = document.getElementById('chatSplit');
  if (handle && split) {
    let splitDragging = false;
    let lastDragPct = null;
    const _showRatioPill = (x, y, pct) => {
      const pill = document.getElementById('splitRatioPill');
      if (!pill) return;
      const l = Math.round(pct);
      pill.textContent = `${l}% / ${100 - l}%`;
      pill.style.left = x + 'px';
      pill.style.top = Math.max(60, y - 28) + 'px';
      pill.classList.add('show');
    };
    const _hideRatioPill = () => {
      const pill = document.getElementById('splitRatioPill');
      if (pill) pill.classList.remove('show');
    };
    handle.addEventListener('pointerdown', (e) => {
      splitDragging = true;
      lastDragPct = null;
      handle.classList.add('dragging');
      handle.setPointerCapture(e.pointerId);
    });
    handle.addEventListener('pointermove', (e) => {
      if (!splitDragging) return;
      const r = split.getBoundingClientRect();
      if (r.width < 200) return;
      const isSci = Boolean(window.SymbioteSciDash && window.SymbioteSciDash.isActive());
      const minP = isSci ? 45 : 35;
      const maxP = isSci ? 82 : 70;
      let pct = Math.max(minP, Math.min(maxP, ((e.clientX - r.left) / r.width) * 100));
      if (isSci) {
        for (const snap of [55, 65, 75]) {
          if (Math.abs(pct - snap) <= 1.2) { pct = snap; break; }
        }
      }
      lastDragPct = pct;
      if (window.SymbioteSciDash && typeof window.SymbioteSciDash.setSplitPct === 'function') {
        window.SymbioteSciDash.setSplitPct(pct, false);
      } else {
        split.style.setProperty('--split-pct', pct.toFixed(1) + '%');
      }
      _showRatioPill(e.clientX, e.clientY, pct);
    });
    const endSplit = () => {
      if (!splitDragging) return;
      splitDragging = false;
      handle.classList.remove('dragging');
      _hideRatioPill();
      if (lastDragPct !== null && window.SymbioteSciDash && typeof window.SymbioteSciDash.setSplitPct === 'function') {
        window.SymbioteSciDash.setSplitPct(lastDragPct, true);
      }
    };
    handle.addEventListener('pointerup', endSplit);
    handle.addEventListener('pointercancel', endSplit);
    handle.addEventListener('dblclick', () => {
      if (window.SymbioteSciDash && typeof window.SymbioteSciDash.resetSplitPct === 'function') {
        window.SymbioteSciDash.resetSplitPct();
      } else {
        split.style.setProperty('--split-pct', '47%');
      }
    });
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

  if (kind === 'bionet') {
    // Organ 103 Bio-Autonomic Ganglion Hub: pulsing core + 8 radial synaptic dendrites + counter-rotating quorum ring
    const rot = t * (0.75 + pulse * 1.6);
    ctx.beginPath();
    ctx.arc(0, 0, rad * 1.45, 0, Math.PI * 2);
    ctx.fillStyle = colPrimary + (pulse > 0.08 ? '55' : '2c');
    ctx.fill();
    ctx.strokeStyle = colPrimary + 'ee';
    ctx.lineWidth = pulse > 0.08 ? 1.8 : 1.15;
    ctx.stroke();
    for (let k = 0; k < 8; k++) {
      const a = rot + (k / 8) * Math.PI * 2;
      const tipR = rad * (1.85 + pulse * 0.45 + Math.sin(t * 4.2 + k) * 0.14);
      ctx.beginPath();
      ctx.moveTo(Math.cos(a) * rad * 0.85, Math.sin(a) * rad * 0.85);
      ctx.lineTo(Math.cos(a) * tipR, Math.sin(a) * tipR);
      ctx.strokeStyle = colAccent + 'cc';
      ctx.lineWidth = 1.05;
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(Math.cos(a) * tipR, Math.sin(a) * tipR, Math.max(1.2, rad * 0.24), 0, Math.PI * 2);
      ctx.fillStyle = '#ffffffdd';
      ctx.fill();
    }
    ctx.beginPath();
    ctx.arc(0, 0, Math.max(2.0, rad * 0.56), 0, Math.PI * 2);
    ctx.fillStyle = '#ffffff';
    ctx.fill();
  } else if (kind === 'math' || kind === 'formal' || kind === 'chem') {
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
  } else if (kind === 'logic' || kind === 'forensics' || kind === 'discovery') {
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
  } else if (kind === 'vis' || kind === 'imagine' || kind === 'bio') {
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
    // Acoustic Phase-Iris (X-Ray / Cymatics / Self-Model): v76.4 zero-setLineDash pure-GPU segmented phase arcs!
    ctx.beginPath();
    ctx.arc(0, 0, rad * 1.1, 0, Math.PI * 2);
    ctx.fillStyle = colPrimary + (pulse > 0.08 ? '44' : '24');
    ctx.fill();
    ctx.beginPath();
    const rot1 = t * 1.15;
    for (let s = 0; s < 3; s++) {
      const a0 = rot1 + s * (Math.PI * 2 / 3);
      ctx.moveTo(Math.cos(a0) * rad * 1.42, Math.sin(a0) * rad * 1.42);
      ctx.arc(0, 0, rad * 1.42, a0, a0 + 1.35);
    }
    ctx.strokeStyle = colPrimary + 'dd'; ctx.lineWidth = pulse > 0.08 ? 1.7 : 1.05; ctx.stroke();
    ctx.beginPath();
    const rot2 = -t * 1.65;
    for (let s = 0; s < 2; s++) {
      const a0 = rot2 + s * Math.PI;
      ctx.moveTo(Math.cos(a0) * rad * 0.85, Math.sin(a0) * rad * 0.85);
      ctx.arc(0, 0, rad * 0.85, a0, a0 + 1.75);
    }
    ctx.strokeStyle = colAccent + 'bb'; ctx.lineWidth = 1.0; ctx.stroke();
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

  // Draw glowing hash-chain edges in sequence (v98.0 pure-GPU zero-setLineDash segmented rollback arcs)
  for (let i = 1; i < pts.length; i++) {
    const a = pts[i - 1], b = pts[i];
    ctx.beginPath();
    if (b.isRb) {
      const segs = 6;
      for (let s = 0; s < segs; s += 2) {
        const f0 = s / segs, f1 = (s + 1) / segs;
        ctx.moveTo(a.x + (b.x - a.x) * f0, a.y + (b.y - a.y) * f0);
        ctx.lineTo(a.x + (b.x - a.x) * f1, a.y + (b.y - a.y) * f1);
      }
    } else {
      ctx.moveTo(a.x, a.y);
      ctx.lineTo(b.x, b.y);
    }
    ctx.strokeStyle = b.isRb ? 'rgba(248, 113, 113, 0.65)' : (b.kind === 'AGENTIC' ? 'rgba(56, 189, 248, 0.55)' : 'rgba(0, 245, 196, 0.48)');
    ctx.lineWidth = b.isRb ? 1.6 : 1.35;
    ctx.stroke();
  }

  // Painter-sort and render glowing 3D constellation stars via cached GPU glow sprites (0 gradient allocs/frame)
  const sorted = [...pts].sort((u, v) => v.z - u.z);
  sorted.forEach((p) => {
    const col = p.isRb ? '#f87171' : (p.kind === 'AGENTIC' ? '#38bdf8' : (p.kind === 'RECOVERY' ? '#fbbf24' : colA));
    const rad = Math.max(3.2, 6.2 * p.s);
    _drawGlowSprite(ctx, p.x, p.y, rad * 3.4, '#ffffff', col + 'e0', 'transparent', 1.0);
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

// v98.0 Zero-Allocation Offscreen Radial Glow Sprite Cache (eliminates 10+ per-frame createRadialGradient allocs!)
const _glowSpriteCache = new Map();
function _drawGlowSprite(ctx, x, y, radius, c0, c1, c2, alpha = 1.0, midStop = 0.38) {
  if (!(radius > 0.5) || alpha <= 0.005) return;
  const key = `${c0}|${c1}|${c2}|${midStop}`;
  let spr = _glowSpriteCache.get(key);
  if (!spr) {
    if (_glowSpriteCache.size >= 48) _glowSpriteCache.clear();
    spr = document.createElement('canvas');
    spr.width = 128;
    spr.height = 128;
    const sctx = spr.getContext('2d');
    const g = sctx.createRadialGradient(64, 64, 0, 64, 64, 64);
    g.addColorStop(0, c0);
    g.addColorStop(midStop, c1);
    if (c2 && c2 !== 'transparent') g.addColorStop(0.76, c2);
    g.addColorStop(1, 'rgba(0,0,0,0)');
    sctx.fillStyle = g;
    sctx.fillRect(0, 0, 128, 128);
    _glowSpriteCache.set(key, spr);
  }
  const prevA = ctx.globalAlpha;
  if (alpha < 0.999) ctx.globalAlpha = prevA * alpha;
  ctx.drawImage(spr, x - radius, y - radius, radius * 2, radius * 2);
  if (alpha < 0.999) ctx.globalAlpha = prevA;
}

// v75.1 Zero-Reflow Canvas Metrics & CSS Pigment Cache (eliminates per-frame getBoundingClientRect / getComputedStyle thrashing!)
const _orgMetricsCache = { cw: 0, ch: 0, left: 0, top: 0, dpr: 1, lastTs: 0, dirty: true };
const _orgCssCache = { a: '#00f5c4', b: '#38bdf8', c: '#818cf8', theme: '', lastTs: 0 };
const _orgLblWidthCache = new Map();
function _invalidateOrgMetrics() { _orgMetricsCache.dirty = true; }
if (typeof window !== 'undefined') {
  window.addEventListener('resize', _invalidateOrgMetrics, { passive: true });
}

function drawLivingOrganism(t) {
  const canvas = document.getElementById('livingOrganismCanvas');
  if (!canvas || activeTab !== 'chat' || document.hidden) return;
  if (document.body.classList.contains('scidash-3doff')) return;
  if (typeof bioState !== 'undefined' && (bioState.mode === 'dna_lab' || bioState.mode === 'token_mri')) return;
  const stage = document.getElementById('organismStage');
  if (!stage || stage.style.display === 'none') return;

  const nowMs = performance.now();
  // v76.4 Steady 1.25 DPR lock: razor-sharp on HiDPI displays while cutting Canvas2D pixel fill load by 31% vs 1.5 and 61% vs 2.0!
  const maxDpr = 1.25;
  const dpr = Math.min(window.devicePixelRatio || 1, maxDpr);
  if (_orgMetricsCache.dirty || _orgMetricsCache.cw < 40 || (nowMs - _orgMetricsCache.lastTs) > 1200) {
    const rect = canvas.getBoundingClientRect();
    _orgMetricsCache.cw = rect.width;
    _orgMetricsCache.ch = rect.height;
    _orgMetricsCache.left = rect.left;
    _orgMetricsCache.top = rect.top;
    _orgMetricsCache.dpr = dpr;
    _orgMetricsCache.lastTs = nowMs;
    _orgMetricsCache.dirty = false;
  }
  const cw = _orgMetricsCache.cw, ch = _orgMetricsCache.ch;
  if (cw < 40 || ch < 40) return;
  const targetW = Math.round(cw * dpr), targetH = Math.round(ch * dpr);
  if (canvas.width !== targetW || canvas.height !== targetH) {
    canvas.width = targetW;
    canvas.height = targetH;
  }
  const ctx = canvas.getContext('2d');
  ctx.save();
  ctx.scale(dpr, dpr);
  ctx.clearRect(0, 0, cw, ch);

  const hState = String(bioState.humanState || 'READING');
  const calmReading = Boolean(bioState.adaptiveCalm) && (hState === 'READING' || hState === 'AMBIENT_IDLE') && !isStreaming;
  const paceScale = isStreaming
    ? 1.0
    : (hState === 'AMBIENT_IDLE' ? 0.28 : (calmReading ? 0.42 : (hState === 'COMPOSING' ? 0.78 : 0.85)));
  // Smooth low-pass filter of real Host OS CPU utilization (0..100%)
  bioState.osCpuSmooth += ((Number(bioState.osCpuPct || 0)) - (bioState.osCpuSmooth || 0)) * 0.08;
  const cpuNorm = Math.max(0, Math.min(1, (bioState.osCpuSmooth || 0) / 100));
  const ramPct = Math.max(0, Math.min(100, Number(bioState.osRamPct || 0)));

  if (bioState.spin && !bioState.dragging) {
    const baseYaw = isStreaming ? 0.0068 : (0.0024 * paceScale + cpuNorm * 0.0014 * paceScale);
    bioState.yaw += baseYaw;
  }

  if (_orgCssCache.theme !== bioState.theme || (nowMs - _orgCssCache.lastTs) > 900) {
    const cs = getComputedStyle(document.body);
    _orgCssCache.a = (cs.getPropertyValue('--bio-a') || '#00f5c4').trim();
    _orgCssCache.b = (cs.getPropertyValue('--bio-b') || '#38bdf8').trim();
    _orgCssCache.c = (cs.getPropertyValue('--bio-c') || '#818cf8').trim();
    _orgCssCache.theme = bioState.theme;
    _orgCssCache.lastTs = nowMs;
  }
  const tgtA = _hexToRgb((bioState.overridePigment && bioState.overridePigmentDecay > 0.05) ? bioState.overridePigment.a : _orgCssCache.a);
  const tgtB = _hexToRgb((bioState.overridePigment && bioState.overridePigmentDecay > 0.05) ? bioState.overridePigment.b : _orgCssCache.b);
  const tgtC = _hexToRgb((bioState.overridePigment && bioState.overridePigmentDecay > 0.05) ? bioState.overridePigment.c : _orgCssCache.c);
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

  const composeLeanX = (hState === 'COMPOSING' && !isStreaming) ? -2.4 : 0.0;
  const cx = cw * 0.5 + (bioState.nutrientLeanX || 0) * 6.5 + composeLeanX;
  const cy = ch * 0.49 + (bioState.nutrientLeanY || 0) * 4.5;
  if (bioState.awakenBloom < 0.999) bioState.awakenBloom += (1.0 - bioState.awakenBloom) * 0.075;
  if (bioState.awakenSpinBoost > 0.001) {
    bioState.yaw += bioState.awakenSpinBoost;
    bioState.awakenSpinBoost *= 0.945;
  }
  const R = Math.min(cw, ch) * 0.348 * (0.64 + 0.36 * bioState.awakenBloom);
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
  const breathRate = isStreaming ? 3.2 : (1.35 * siliconCadence * (calmReading ? 0.65 : 1.0) + cpuNorm * 0.45);
  const breathAmp = isStreaming ? 0.034 : ((isEco ? 0.014 : 0.020) * (calmReading ? 0.62 : 1.0));
  const breath = 1.0 + typingBoost + nutReact + Math.sin(t * breathRate) * breathAmp;
  const morphAmp = ((isImmune || isWatchdog ? 0.19 : (isTension ? 0.095 : (isEco ? 0.034 : 0.048))) * (calmReading ? 0.62 : 1.0)) + (bioState.nutrientIntake || 0) * 0.024;
  const morphFreq = (isImmune || isWatchdog) ? 6.0 : (isTension ? 4.0 : 3.0);

  // 0. Live Silicon Metabolism Ring (Organ 63 + Real Host OS CPU/RAM Arc): v76.4 pure-GPU segmented arcs (zero Skia CPU setLineDash!)
  ctx.save();
  const silCol = isWatchdog ? '#ff2e63' : (isEco ? '#f59e0b' : '#00f5c4');
  const silR = R * (1.07 + 0.018 * Math.sin(t * 2.2 * siliconCadence * (calmReading ? 0.55 : 1.0)));
  const silRot = t * (isWatchdog ? 0.45 : (isEco ? 0.12 : 0.24)) * (calmReading ? 0.45 : 1.0);
  const silSegs = isWatchdog ? 12 : (isEco ? 8 : 6);
  const segStep = (Math.PI * 2) / silSegs;
  ctx.beginPath();
  for (let si = 0; si < silSegs; si++) {
    const a0 = silRot + si * segStep;
    ctx.moveTo(cx + Math.cos(a0) * silR, cy + Math.sin(a0) * silR);
    ctx.arc(cx, cy, silR, a0, a0 + segStep * 0.68);
  }
  ctx.strokeStyle = silCol + (isWatchdog ? '99' : (isEco ? '55' : (calmReading ? '2b' : '42')));
  ctx.lineWidth = isWatchdog ? 2.2 : (isEco ? 1.5 : 1.2);
  ctx.stroke();
  // Subtle real Host OS RAM Pressure & CPU Activity Arcs along the outer metabolism ring (zero popups!)
  if (ramPct > 1) {
    const ramCol = ramPct >= 92 ? '#ff2e63' : (ramPct >= 84 ? '#f59e0b' : '#38bdf8');
    const ramSpan = (Math.PI * 0.85) * (ramPct / 100);
    ctx.beginPath();
    ctx.arc(cx, cy, silR + 4.5, -Math.PI * 0.5, -Math.PI * 0.5 + ramSpan);
    ctx.strokeStyle = ramCol + (ramPct >= 84 ? '88' : (calmReading ? '38' : '58'));
    ctx.lineWidth = ramPct >= 84 ? 2.2 : 1.6;
    ctx.stroke();
  }
  if (cpuNorm > 0.02) {
    const cpuSpan = (Math.PI * 0.85) * cpuNorm;
    ctx.beginPath();
    ctx.arc(cx, cy, silR + 4.5, Math.PI * 0.5, Math.PI * 0.5 + cpuSpan);
    ctx.strokeStyle = '#00f5c4' + (calmReading ? '34' : '58');
    ctx.lineWidth = 1.6;
    ctx.stroke();
  }

  // Organ 64 Pre-Turn Risk Aura via cached offscreen glow sprite (0 gradient allocs!)
  const o64Col = bioState.o64Regime === 'GUARDED_RISK'
    ? '#fb7185'
    : (bioState.o64Regime === 'EXPLORATORY_WATCH' ? '#fbbf24' : (bioState.o64AuraHue === 'emerald' ? '#34d399' : '#38bdf8'));
  const o64Alpha = Math.max(0.12, Math.min(0.62, Number(bioState.o64Intensity || 0.16) * 0.65));
  const o64R = R * (1.23 + 0.025 * Math.cos(t * 1.9));
  _drawGlowSprite(ctx, cx, cy, o64R * 1.12, 'rgba(0,0,0,0)', o64Col + '88', 'transparent', o64Alpha, 0.72);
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

  // 1. Law 32 Conformal Uncertainty Corona Halo (cached GPU sprite!)
  const wNorm = Math.max(0.03, Math.min(0.48, bioState.coronaWidth));
  const coronaOut = R * (1.12 + wNorm * 0.98);
  _drawGlowSprite(ctx, cx, cy, coronaOut, 'rgba(0,0,0,0)', colA + '36', colB + '18', 1.0, 0.52);

  // 1b. Subtle Cellular Endocytosis Reception Blush & Inner Nutrient Luminescence (cached sprite!)
  if ((bioState.nutrientIntake || 0) > 0.015) {
    const glowR = R * (0.68 + bioState.nutrientIntake * 0.34);
    _drawGlowSprite(ctx, cx, cy, glowR, colA + '48', colB + '22', 'transparent', Math.min(1.0, bioState.nutrientIntake), 0.55);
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
      _drawGlowSprite(ctx, bx, by, rad, b.color, b.color + '66', 'transparent', b.alpha * 0.55, 0.45);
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

  // 3. Organic Fibonacci Myelin Vascular Network & Surface Cilia: v76.4 batched into 4 GPU paths (cuts ~232 draw calls -> 4!)
  const memProj = BIO_MEMBRANE_NODES.pts.map((pt) => {
    const ripple = 1.0 + morphAmp * 0.75 * Math.sin(pt.x * morphFreq + pt.y * morphFreq + t * 1.7 + pt.phase);
    const spike = isImmune ? Math.max(0, Math.sin(pt.phase * 3.1 + t * 3.2)) * 0.15 : 0;
    const rr = R * breath * (ripple + spike);
    return { p: proj(pt.x * rr, pt.y * rr, pt.z * rr), pt, rr };
  });
  ctx.beginPath();
  for (let eIdx = 0; eIdx < BIO_MEMBRANE_NODES.edges.length; eIdx++) {
    const [i, j] = BIO_MEMBRANE_NODES.edges[eIdx];
    const a = memProj[i].p, b = memProj[j].p;
    if ((a.z + b.z) >= 25) {
      const mx = (a.x + b.x) * 0.5 + (cx - (a.x + b.x) * 0.5) * 0.08;
      const my = (a.y + b.y) * 0.5 + (cy - (a.y + b.y) * 0.5) * 0.08;
      ctx.moveTo(a.x, a.y);
      ctx.quadraticCurveTo(mx, my, b.x, b.y);
    }
  }
  ctx.strokeStyle = colB + '16';
  ctx.lineWidth = 0.65;
  ctx.stroke();

  ctx.beginPath();
  for (let eIdx = 0; eIdx < BIO_MEMBRANE_NODES.edges.length; eIdx++) {
    const [i, j] = BIO_MEMBRANE_NODES.edges[eIdx];
    const a = memProj[i].p, b = memProj[j].p;
    if ((a.z + b.z) < 25) {
      const mx = (a.x + b.x) * 0.5 + (cx - (a.x + b.x) * 0.5) * 0.08;
      const my = (a.y + b.y) * 0.5 + (cy - (a.y + b.y) * 0.5) * 0.08;
      ctx.moveTo(a.x, a.y);
      ctx.quadraticCurveTo(mx, my, b.x, b.y);
    }
  }
  ctx.strokeStyle = colA + '32';
  ctx.lineWidth = 1.1;
  ctx.stroke();

  ctx.beginPath();
  for (let mi = 0; mi < memProj.length; mi++) {
    const m = memProj[mi];
    if (m.p.z > 20) continue;
    const dr = (isImmune ? 2.6 : 1.7) * m.p.s;
    ctx.moveTo(m.p.x + dr, m.p.y);
    ctx.arc(m.p.x, m.p.y, dr, 0, Math.PI * 2);
  }
  ctx.fillStyle = colA + '55';
  ctx.fill();

  // 4. Cytoplasmic Ribosome Micro-Vesicles (batched!) & Double-Helical Merkle Strand
  ctx.beginPath();
  for (let vi = 0; vi < BIO_MEMBRANE_NODES.vesicles.length; vi++) {
    const v = BIO_MEMBRANE_NODES.vesicles[vi];
    const ang = v.a + t * v.spd;
    const rr = R * v.rad;
    const p = proj(rr * Math.cos(v.elev) * Math.cos(ang), rr * Math.sin(v.elev), rr * Math.cos(v.elev) * Math.sin(ang));
    const vr = v.sz * p.s;
    ctx.moveTo(p.x + vr, p.y);
    ctx.arc(p.x, p.y, vr, 0, Math.PI * 2);
  }
  ctx.fillStyle = colA + '3e';
  ctx.fill();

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

  // 5. Primary Soma / Nucleus A (Qwen4-35B-A3B GPU MoE, cached sprite glow!)
  const qCoreR = R * 0.24 * (1.0 + Math.sin(t * 2.4) * 0.06);
  _drawGlowSprite(ctx, cx, cy, qCoreR * 2.35, '#ffffffdd', colA + 'bb', colB + '42', 1.0, 0.26);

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
  _drawGlowSprite(ctx, mProj.x, mProj.y, 21 * mProj.s, '#ffffffee', colC + 'dd', 'transparent', 1.0, 0.38);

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
  _drawGlowSprite(ctx, nProj.x, nProj.y, npuRad * 1.9, '#fffffffa', uvMain + 'ee', uvEdge + '55', 1.0, 0.34);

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
      // v76.4 Zero-shadowBlur & Zero-setLineDash pure-GPU 2-pass H1 beam!
      ctx.beginPath();
      ctx.moveTo(pA.x, pA.y);
      ctx.quadraticCurveTo(mx, my, pB.x, pB.y);
      ctx.strokeStyle = isHaz ? 'rgba(255, 46, 99, 0.28)' : 'rgba(251, 191, 36, 0.24)';
      ctx.lineWidth = isHaz ? 7.2 : 5.2;
      ctx.stroke();
      ctx.strokeStyle = h1Col;
      ctx.lineWidth = isHaz ? 2.2 : 1.6;
      ctx.stroke();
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
    _drawGlowSprite(ctx, cx, cy, R * 1.56, 'rgba(0,0,0,0)', '#c084fc99', '#38bdf866', nAlpha, 0.62);
  }

  // 7d. v98.0 Live Deep-Recursion Depth Orbits (D0/D1/D2) & 5-Specialist Agent Delegation Filaments
  const rviz = bioState.recursiveViz;
  if (rviz && (nowMs - (rviz.lastTs || 0)) < 9000) {
    const fade = Math.max(0.15, 1.0 - Math.max(0, (nowMs - rviz.lastTs) - 4500) / 4500);
    const maxD = Math.max(1, Math.min(3, Number(rviz.depth || 1)));
    for (let d = 1; d <= maxD; d++) {
      const rOrb = R * (0.48 + d * 0.24);
      ctx.beginPath();
      ctx.arc(cx, cy, rOrb, 0, Math.PI * 2);
      ctx.strokeStyle = d === 2 ? `rgba(251, 191, 36, ${(0.45 * fade).toFixed(2)})` : `rgba(0, 245, 196, ${(0.38 * fade).toFixed(2)})`;
      ctx.lineWidth = d === maxD ? 1.8 : 1.1;
      ctx.stroke();
    }
    const agentSpecs = [
      { id: 'PlannerAgent', col: '#38bdf8', ang: 0.0 },
      { id: 'VerifierAgent', col: '#00f5c4', ang: 1.25 },
      { id: 'RecursiveSolverAgent', col: '#a78bfa', ang: 2.51 },
      { id: 'HostileCriticAgent', col: '#fbbf24', ang: 3.77 },
      { id: 'SynthesizerAgent', col: '#34d399', ang: 5.02 },
    ];
    for (let ai = 0; ai < agentSpecs.length; ai++) {
      const ag = agentSpecs[ai];
      const isAct = String(rviz.activeAgent || '') === ag.id;
      const aOrb = ag.ang + t * (isAct ? 0.95 : 0.35);
      const rNode = R * (isAct ? (0.48 + maxD * 0.24) : 0.76);
      const ax = cx + Math.cos(aOrb) * rNode;
      const ay = cy + Math.sin(aOrb) * rNode;
      if (isAct) {
        ctx.beginPath();
        ctx.moveTo(cx, cy);
        ctx.quadraticCurveTo((cx + ax) * 0.5 + Math.sin(t * 4) * 14, (cy + ay) * 0.5 - Math.cos(t * 4) * 14, ax, ay);
        ctx.strokeStyle = ag.col + 'cc';
        ctx.lineWidth = 2.0;
        ctx.stroke();
      }
      _drawGlowSprite(ctx, ax, ay, isAct ? 18 : 9, '#ffffff', ag.col + 'dd', 'transparent', fade, 0.36);
    }
  }

  // 7e. v99.0 Shared-Hippocampus PHPKT001 Crystalline Core Halo (zero-allocation cached glow sprites)
  const cviz = bioState.crystalViz;
  if (cviz && (nowMs - (cviz.lastTs || 0)) < 11000) {
    const cFade = Math.max(0.18, 1.0 - Math.max(0, (nowMs - cviz.lastTs) - 5500) / 5500);
    const hexR = R * 0.36;
    ctx.beginPath();
    for (let k = 0; k < 6; k++) {
      const ang = t * 0.55 + (k * Math.PI) / 3;
      const hx = cx + Math.cos(ang) * hexR;
      const hy = cy + Math.sin(ang) * hexR;
      if (k === 0) ctx.moveTo(hx, hy); else ctx.lineTo(hx, hy);
    }
    ctx.closePath();
    ctx.strokeStyle = `rgba(45, 212, 191, ${(0.72 * cFade).toFixed(2)})`;
    ctx.lineWidth = 1.6;
    ctx.stroke();
    _drawGlowSprite(ctx, cx, cy, hexR * 0.9, '#ffffff', 'rgba(45, 212, 191, 0.45)', 'transparent', cFade * 0.65, 0.32);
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
  if (bioState.bioQuorumWave > 0.005) bioState.bioQuorumWave *= 0.988;
  const cvsLeft = _orgMetricsCache.left, cvsTop = _orgMetricsCache.top;
  const coreSats = ORG_SATELLITES.filter((s) => s.shell !== 'frontier');
  const frontSats = ORG_SATELLITES.filter((s) => s.shell === 'frontier');
  let coreI = 0, frontI = 0;
  const satPoints = ORG_SATELLITES.map((sat, idx) => {
    const isFrontier = sat.shell === 'frontier';
    const localIdx = isFrontier ? frontI++ : coreI++;
    const shellCount = isFrontier ? Math.max(1, frontSats.length) : Math.max(1, coreSats.length);
    const pulse = bioState.organPulse[sat.id] || 0;
    if (pulse > 0.006) bioState.organPulse[sat.id] = pulse * 0.994;
    // Active organ locks stay latched and fade subtly down to a warm resting trace (0.20) for fired organs!
    let lock = bioState.organLock[sat.id] || 0;
    const lockFloor = bioState.firedOrgans.has(sat.id) ? 0.20 : 0.0;
    if (lock > lockFloor) {
      lock = Math.max(lockFloor, lock * 0.9991);
      bioState.organLock[sat.id] = lock;
    }
    const boundAff = Number(bioState.bioBoundAffinities[sat.id] || 0);
    const metab = bioState.organMetabolism[sat.id];
    const restScale = metab && typeof metab.metabolic_scale === 'number'
      ? Math.max(0.72, Math.min(1.28, metab.metabolic_scale))
      : (bioState.firedOrgans.has(sat.id) ? 1.12 : (isFrontier ? 0.92 : 0.76));
    const targetScale = restScale + pulse * 1.95 + lock * 0.85 + boundAff * 0.45;
    const curScale = (bioState.organScale[sat.id] || restScale);
    bioState.organScale[sat.id] = curScale + (targetScale - curScale) * 0.09;
    // Dual-shell living cortex: Core organelles orbit 1.26R (+0.095t), Frontier Cortex (O70-O104) orbits 1.48R (-0.062t);
    // Locked / bound organelles smoothly draw inward and remain docked while route stays active!
    const baseShellR = isFrontier ? 1.48 : 1.26;
    const satOrbitR = R * (baseShellR - Math.max(pulse * 0.22, lock * 0.18) - boundAff * 0.10);
    const a = (localIdx / shellCount) * Math.PI * 2 + t * (isFrontier ? -0.062 : 0.095) + (isFrontier ? 0.45 : 0.0);
    const tilt = Math.sin(localIdx * (isFrontier ? 1.42 : 1.15) + (isFrontier ? 0.7 : 0.0)) * (isFrontier ? 0.56 : 0.38);
    const p = proj(satOrbitR * Math.cos(tilt) * Math.cos(a), satOrbitR * Math.sin(tilt), satOrbitR * Math.cos(tilt) * Math.sin(a));
    bioState.organScreenPos[sat.id] = { x: cvsLeft + p.x, y: cvsTop + p.y };
    return { sat, idx, p, pulse, lock, boundAff, isFrontier, scale: bioState.organScale[sat.id], metab };
  });
  const satById = Object.create(null);
  satPoints.forEach((sp) => { satById[sp.sat.id] = sp; });

  // 8a. Subtle structural perimeter membrane filaments
  for (let i = 0; i < satPoints.length; i++) {
    const cur = satPoints[i], nxt = satPoints[(i + 1) % satPoints.length];
    if (cur.isFrontier !== nxt.isFrontier) continue;
    const webGlow = Math.max(cur.pulse, nxt.pulse, cur.lock * 0.5, nxt.lock * 0.5);
    ctx.beginPath();
    const wmx = (cur.p.x + nxt.p.x) * 0.5 + (cx - (cur.p.x + nxt.p.x) * 0.5) * 0.14;
    const wmy = (cur.p.y + nxt.p.y) * 0.5 + (cy - (cur.p.y + nxt.p.y) * 0.5) * 0.14;
    ctx.moveTo(cur.p.x, cur.p.y);
    ctx.quadraticCurveTo(wmx, wmy, nxt.p.x, nxt.p.y);
    ctx.strokeStyle = webGlow > 0.16 ? _hexRgba(colA, 0.10 + webGlow * 0.24) : _hexRgba(colB, 0.07);
    ctx.lineWidth = 0.55 + webGlow * 0.65;
    ctx.stroke();
  }

  // 8a-ii. v76.4 Organ 105 Crystallized Procedural Motif Highways (pure-GPU zero-setLineDash glowing golden-emerald triangles!)
  if (Array.isArray(bioState.crystallizedMotifs) && bioState.crystallizedMotifs.length) {
    bioState.crystallizedMotifs.slice(0, 4).forEach((mot, mIdx) => {
      const mOrgs = Array.isArray(mot.organs) ? mot.organs.map((o) => satById[_resolveBioSatId(o)]).filter(Boolean) : [];
      if (mOrgs.length < 3) return;
      const shimmer = 0.22 + 0.14 * (0.5 + 0.5 * Math.sin(t * 2.1 + mIdx * 1.4));
      ctx.beginPath();
      ctx.moveTo(mOrgs[0].p.x, mOrgs[0].p.y);
      ctx.lineTo(mOrgs[1].p.x, mOrgs[1].p.y);
      ctx.lineTo(mOrgs[2].p.x, mOrgs[2].p.y);
      ctx.closePath();
      ctx.fillStyle = `rgba(251, 191, 36, ${(shimmer * 0.16).toFixed(3)})`;
      ctx.fill();
      ctx.strokeStyle = `rgba(0, 245, 196, ${(shimmer * 0.55).toFixed(3)})`;
      ctx.lineWidth = 3.2;
      ctx.stroke();
      ctx.strokeStyle = `rgba(251, 191, 36, ${(shimmer + 0.24).toFixed(3)})`;
      ctx.lineWidth = 1.2;
      ctx.stroke();
      // Traveling crystalline photon along triangle perimeter (100% pure GPU arc, zero dash tessellation!)
      const perim = (t * 0.35 + mIdx * 0.31) % 3.0;
      const e0 = Math.floor(perim), u = perim - e0;
      const p0 = mOrgs[e0].p, p1 = mOrgs[(e0 + 1) % 3].p;
      ctx.beginPath();
      ctx.arc(p0.x + (p1.x - p0.x) * u, p0.y + (p1.y - p0.y) * u, 2.3, 0, Math.PI * 2);
      ctx.fillStyle = '#fef3c7';
      ctx.fill();
    });
  }

  // 8b. Persistent Living Gradient Neural/Vascular Pathways (Organ A <-> Organ B):
  // Lines STAY in place like living pathways; directional GPU gradients fire ONLY on top hot routes (zero GPU starvation!).
  const pwList = Object.values(bioState.bioPathways || {});
  let _hotGradBudget = isStreaming ? 3 : 5;
  pwList.forEach((pw, eIdx) => {
    const sA = satById[pw.src];
    const sB = satById[pw.dst];
    if (!sA || !sB) return;

    // Gentle organic half-life decay on unused routes -> settles to a subtle living resting trace (never snaps off!)
    const restFloor = 0.06 + pw.weight * 0.16;
    if (pw.activity > restFloor) {
      pw.activity = Math.max(restFloor, pw.activity * 0.9992);
    } else {
      pw.activity = restFloor;
    }
    if (pw.cytokineAlpha > 0.02) pw.cytokineAlpha *= 0.9982;

    const w = Math.max(0.12, Math.min(1.0, Number(pw.weight || 0.3)));
    const heat = Math.min(1.0, Math.max(pw.activity, Math.min(sA.lock, sB.lock) * 0.85, Math.max(sA.pulse, sB.pulse) * 0.72));
    const usageGain = Math.min(0.45, pw.hits * 0.09);

    const mx = (sA.p.x + sB.p.x) * 0.5 + (cx - (sA.p.x + sB.p.x) * 0.5) * 0.26 + Math.sin(t * 1.9 + eIdx * 1.1) * (4 + heat * 6);
    const my = (sA.p.y + sB.p.y) * 0.5 + (cy - (sA.p.y + sB.p.y) * 0.5) * 0.26 - Math.cos(t * 1.7 + eIdx * 0.9) * (4 + heat * 6);

    const edgeAlpha = Math.min(0.96, 0.11 + w * 0.18 + heat * 0.62 + usageGain * 0.25);
    const crestAlpha = Math.min(1.0, 0.18 + w * 0.24 + heat * 0.78 + usageGain * 0.22);

    // Soft bioluminescent outer sheath on hot active routes (lightweight solid stroke -> zero extra gradient allocation!)
    if (heat > 0.26) {
      ctx.beginPath();
      ctx.moveTo(sA.p.x, sA.p.y);
      ctx.quadraticCurveTo(mx, my, sB.p.x, sB.p.y);
      ctx.strokeStyle = _hexRgba(pw.colorC || pw.colorB, heat * 0.25);
      ctx.lineWidth = 2.4 + heat * 5.2 + usageGain * 2.6;
      ctx.stroke();
    }

    // Core axon: true directional linear gradient on active routes (within GPU budget), clean solid trace at rest!
    let axonStroke;
    if (heat > 0.34 && _hotGradBudget > 0) {
      _hotGradBudget -= 1;
      const crestU = (t * (0.28 + heat * 0.65) + eIdx * 0.17) % 1.0;
      const cLo = Math.max(0.05, crestU - 0.18);
      const cHi = Math.min(0.95, crestU + 0.18);
      const grad = ctx.createLinearGradient(sA.p.x, sA.p.y, sB.p.x, sB.p.y);
      grad.addColorStop(0.0, _hexRgba(pw.colorA, edgeAlpha * 0.85));
      grad.addColorStop(cLo, _hexRgba(pw.colorA, edgeAlpha));
      grad.addColorStop(crestU, heat > 0.42 ? _hexRgba('#ffffff', crestAlpha) : _hexRgba(pw.colorB, crestAlpha));
      grad.addColorStop(cHi, _hexRgba(pw.colorB, edgeAlpha));
      grad.addColorStop(1.0, _hexRgba(pw.colorB, edgeAlpha * 0.95));
      axonStroke = grad;
    } else {
      axonStroke = _hexRgba(heat > 0.22 ? pw.colorB : pw.colorA, edgeAlpha);
    }
    ctx.beginPath();
    ctx.moveTo(sA.p.x, sA.p.y);
    ctx.quadraticCurveTo(mx, my, sB.p.x, sB.p.y);
    ctx.strokeStyle = axonStroke;
    ctx.lineWidth = 0.65 + w * 0.95 + heat * 2.15 + usageGain * 1.1;
    ctx.stroke();

    // Tonic maintenance signal along active/locked routes so living pathways keep pulsing cleanly
    if ((heat > 0.34 || w >= 0.42) && pw.signals.length === 0) {
      const tonicRate = heat > 0.45 ? 0.028 : 0.009;
      if (Math.random() < tonicRate) {
        pw.signals.push({
          prog: 0.0,
          speed: 0.0085 + heat * 0.011,
          size: 1.7 + heat * 2.1,
          color: heat > 0.55 ? '#ffffff' : pw.colorB,
        });
      }
    }

    // Advance & render discrete traveling action-potential signals + short comet tail (zero per-bead gradient alloc!)
    for (let k = pw.signals.length - 1; k >= 0; k--) {
      const sig = pw.signals[k];
      sig.prog += sig.speed;
      if (sig.prog >= 1.0) { pw.signals.splice(k, 1); continue; }
      if (sig.prog < 0.0) continue;
      const u = sig.prog, iu = 1.0 - u;
      const px = iu * iu * sA.p.x + 2 * iu * u * mx + u * u * sB.p.x;
      const py = iu * iu * sA.p.y + 2 * iu * u * my + u * u * sB.p.y;
      const ut = Math.max(0, u - 0.07), iut = 1.0 - ut;
      const tx = iut * iut * sA.p.x + 2 * iut * ut * mx + ut * ut * sB.p.x;
      const ty = iut * iut * sA.p.y + 2 * iut * ut * my + ut * ut * sB.p.y;
      ctx.beginPath(); ctx.moveTo(tx, ty); ctx.lineTo(px, py);
      ctx.strokeStyle = _hexRgba(sig.color, 0.65); ctx.lineWidth = Math.max(1.4, sig.size * 0.9); ctx.stroke();

      ctx.beginPath();
      ctx.arc(px, py, Math.max(1.4, sig.size), 0, Math.PI * 2);
      ctx.fillStyle = sig.color;
      ctx.fill();
    }

    // Cytokine signal tag floats cleanly while pathway is freshly active, fading gracefully as it cools
    if (pw.cytokine && pw.cytokineAlpha > 0.16 && heat > 0.36) {
      const lx = 0.25 * sA.p.x + 0.5 * mx + 0.25 * sB.p.x;
      const ly = 0.25 * sA.p.y + 0.5 * my + 0.25 * sB.p.y - 7;
      ctx.save();
      ctx.globalAlpha = Math.min(0.95, pw.cytokineAlpha);
      ctx.font = 'bold 9px ui-monospace, Consolas, monospace';
      ctx.textAlign = 'center';
      let tw = _orgLblWidthCache.get('cy:' + pw.cytokine);
      if (tw == null) {
        tw = ctx.measureText(pw.cytokine).width + 10;
        if (_orgLblWidthCache.size > 180) _orgLblWidthCache.clear();
        _orgLblWidthCache.set('cy:' + pw.cytokine, tw);
      }
      ctx.fillStyle = 'rgba(7,16,30,0.78)';
      ctx.fillRect(lx - tw * 0.5, ly - 9.5, tw, 12.5);
      ctx.fillStyle = pw.colorB;
      ctx.fillText(pw.cytokine, lx, ly);
      ctx.restore();
    }
  });

  let _umbGradBudget = isStreaming ? 3 : 5;
  satPoints.forEach(({ sat, idx, p, pulse, lock, scale, metab }) => {
    const pig = ORGAN_PIGMENTS[sat.kind] || ORGAN_PIGMENTS.math;
    const baseRad = (bioState.mode === 'organs' ? 5.2 : 3.5) * p.s;
    const rad = baseRad * scale;
    const isHov = bioState.hoverKey === sat.id;
    const activeLevel = Math.max(pulse, lock);

    hitTargets.push({
      key: sat.id,
      title: `${sat.id} (${sat.short})`,
      meta: `${pig.label} · Lock: ${Math.round(lock * 100)}% · Status: ${metab ? metab.status : (activeLevel > 0.2 ? 'LOCKED' : 'DORMANT')} · Calls: ${metab ? metab.calls : (bioState.firedOrgans.has(sat.id) ? 1 : 0)}`,
      hint: sat.id === 'Organ50_CortexXRay' ? 'Click to open 48L X-Ray 3D' : (sat.id === 'Organ51_Cymatics' ? 'Click to open Chladni Cymatics' : 'Click to stage live probe in chat'),
      x: p.x, y: p.y, r: Math.max(14, rad * 1.9), probe: sat.probe || null,
    });

    if (activeLevel > 0.12) {
      // Persistent Gradient Umbilical Pathway: full gradient on hot locked routes, lightweight solid trace at rest!
      let uStroke;
      if (activeLevel > 0.38 && _umbGradBudget > 0) {
        _umbGradBudget -= 1;
        const uGrad = ctx.createLinearGradient(p.x, p.y, cx, cy);
        const uCrest = (t * (0.45 + activeLevel * 0.75) + idx * 0.13) % 1.0;
        uGrad.addColorStop(0.0, _hexRgba(pig.a, 0.16 + activeLevel * 0.78));
        uGrad.addColorStop(Math.max(0.05, uCrest - 0.16), _hexRgba(pig.b, 0.14 + activeLevel * 0.62));
        uGrad.addColorStop(uCrest, _hexRgba('#ffffff', 0.22 + activeLevel * 0.76));
        uGrad.addColorStop(Math.min(0.95, uCrest + 0.16), _hexRgba(pig.a, 0.12 + activeLevel * 0.56));
        uGrad.addColorStop(1.0, _hexRgba(colA, 0.10 + activeLevel * 0.48));
        uStroke = uGrad;
      } else {
        uStroke = _hexRgba(pig.a, 0.14 + activeLevel * 0.65);
      }

      const waveOff0 = Math.sin(t * 4.5 + idx) * (6 + activeLevel * 7);
      const bx0 = (p.x + cx) * 0.5 + waveOff0;
      const by0 = (p.y + cy) * 0.5 - waveOff0 * 0.7;

      // Soft outer glow sheath on active locked routes
      if (activeLevel > 0.30) {
        ctx.beginPath();
        ctx.moveTo(p.x, p.y);
        ctx.quadraticCurveTo(bx0, by0, cx, cy);
        ctx.strokeStyle = _hexRgba(pig.a, activeLevel * 0.26);
        ctx.lineWidth = 3.2 + activeLevel * 4.8;
        ctx.stroke();
      }

      // Main persistent gradient umbilical tract
      ctx.beginPath();
      ctx.moveTo(p.x, p.y);
      ctx.quadraticCurveTo(bx0, by0, cx, cy);
      ctx.strokeStyle = uStroke;
      ctx.lineWidth = 0.75 + activeLevel * 2.25;
      ctx.stroke();

      // Secondary harmonic braid strands only when high activity
      if (activeLevel > 0.42) {
        for (const strand of [-1, 1]) {
          ctx.beginPath();
          ctx.moveTo(p.x, p.y);
          const wOff = (14 * strand + Math.sin(t * 7.2 + idx + strand * 2.0) * 8) * activeLevel;
          ctx.quadraticCurveTo((p.x + cx) * 0.5 + wOff, (p.y + cy) * 0.5 - wOff * 0.7, cx, cy);
          ctx.strokeStyle = _hexRgba(pig.b, activeLevel * 0.38);
          ctx.lineWidth = 0.65 + activeLevel * 0.85;
          ctx.stroke();
        }
        // Subtle bridge to Mamba CPU Sentinel (lightweight stroke -> zero extra gradient!)
        ctx.beginPath(); ctx.moveTo(p.x, p.y);
        ctx.quadraticCurveTo((p.x + mProj.x) * 0.5, (p.y + mProj.y) * 0.5, mProj.x, mProj.y);
        ctx.strokeStyle = _hexRgba(pig.c, activeLevel * 0.42); ctx.lineWidth = 0.55 + activeLevel * 0.95; ctx.stroke();
      }

      // Traveling signal impulses gliding along the locked umbilical line
      const nBolus = activeLevel > 0.55 ? 3 : (activeLevel > 0.26 ? 2 : 1);
      for (let bIdx = 0; bIdx < nBolus; bIdx++) {
        const pktF = (t * (0.75 + activeLevel * 0.95) + idx * 0.27 + bIdx * (1.0 / nBolus)) % 1.0;
        const iu = 1.0 - pktF;
        const pkx = iu * iu * p.x + 2 * iu * pktF * bx0 + pktF * pktF * cx;
        const pky = iu * iu * p.y + 2 * iu * pktF * by0 + pktF * pktF * cy;
        ctx.beginPath(); ctx.arc(pkx, pky, (1.2 + activeLevel * 2.1 - bIdx * 0.25), 0, Math.PI * 2);
        ctx.fillStyle = bIdx === 0 ? _hexRgba('#ffffff', 0.45 + activeLevel * 0.55) : _hexRgba(pig.a, 0.35 + activeLevel * 0.6);
        ctx.fill();
      }

      // Persistent orbital lock halo around locked organelle (2 concentric soft discs -> zero radial gradient overhead!)
      const haloR = rad * (1.8 + activeLevel * 1.1);
      ctx.beginPath(); ctx.arc(p.x, p.y, haloR, 0, Math.PI * 2);
      ctx.fillStyle = _hexRgba(pig.a, activeLevel * 0.24); ctx.fill();
      ctx.beginPath(); ctx.arc(p.x, p.y, haloR * 0.52, 0, Math.PI * 2);
      ctx.fillStyle = _hexRgba('#ffffff', activeLevel * 0.36); ctx.fill();

      // Active lock ring around the organelle
      ctx.beginPath();
      ctx.arc(p.x, p.y, rad * (1.42 + Math.sin(t * 4.5 + idx) * 0.10), 0, Math.PI * 2);
      ctx.strokeStyle = _hexRgba(pig.a, 0.22 + activeLevel * 0.72);
      ctx.lineWidth = 0.8 + activeLevel * 0.9;
      ctx.stroke();
    }

    drawMicroscopicOrganelle(ctx, sat.kind, p.x, p.y, rad, t + idx * 0.4, pig, activeLevel, cx, cy, isImmune && activeLevel > 0.15, isHov);

    const distFromCenter = Math.hypot(p.x - cx, p.y - cy);
    if (activeLevel > 0.22 || isHov || (bioState.mode === 'organs' && p.z < 12 && distFromCenter > R * 0.48)) {
      const isBold = activeLevel > 0.35 || isHov;
      ctx.font = isBold ? 'bold 10.5px ui-monospace, Consolas, monospace' : '9.5px ui-monospace, Consolas, monospace';
      ctx.fillStyle = (activeLevel > 0.30 || isHov) ? '#ffffff' : '#dbeafecc';
      ctx.textAlign = 'center';
      const lblTxt = activeLevel > 0.45 ? `${sat.short} [${pig.label}]` : sat.short;
      const cacheKey = (isBold ? 'B:' : 'N:') + lblTxt;
      let lblW = _orgLblWidthCache.get(cacheKey);
      if (lblW == null) {
        lblW = ctx.measureText(lblTxt).width;
        if (_orgLblWidthCache.size > 180) _orgLblWidthCache.clear();
        _orgLblWidthCache.set(cacheKey, lblW);
      }
      const lx = Math.max(lblW * 0.5 + 8, Math.min(cw - lblW * 0.5 - 8, p.x));
      const ly = Math.max(18, Math.min(ch - 14, p.y - rad * 1.45 - 6));
      ctx.fillText(lblTxt, lx, ly);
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
  if (bioState.rings.length > 14) bioState.rings.splice(0, bioState.rings.length - 14);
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
    ctx.strokeStyle = 'rgba(148, 163, 184, 0.16)';
    ctx.lineWidth = 0.9;
    ctx.beginPath();
    for (let ring = -2; ring <= 2; ring++) {
      const lat = (ring / 3) * (Math.PI * 0.46);
      const cr = Math.cos(lat) * mpR, sy = Math.sin(lat) * mpR;
      for (let i = 0; i <= 48; i++) {
        const a = (i / 48) * Math.PI * 2;
        const p = proj(Math.cos(a) * cr, sy, Math.sin(a) * cr);
        if (i === 0) ctx.moveTo(p.x, p.y); else ctx.lineTo(p.x, p.y);
      }
    }
    for (let m = 0; m < 4; m++) {
      const lon = (m / 4) * Math.PI;
      for (let i = 0; i <= 48; i++) {
        const a = (i / 48) * Math.PI * 2;
        const p = proj(Math.cos(a) * Math.cos(lon) * mpR, Math.sin(a) * mpR, Math.cos(a) * Math.sin(lon) * mpR);
        if (i === 0) ctx.moveTo(p.x, p.y); else ctx.lineTo(p.x, p.y);
      }
    }
    ctx.stroke();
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

/* Legacy 4-channel BioWave chart archived cleanly to symbioteos/portal/archive/biowave_chart_legacy.js in v42.0. */
function _hydrateBioWaves(d, sh) {
  const o68 = d?.organ68_observer || bioState.lastMetaSnap || null;
  const epTraj = Array.isArray(o68?.e_pair_trajectory) ? o68.e_pair_trajectory : [];
  if (epTraj.length > 0) {
    const lastEp = epTraj[epTraj.length - 1];
    if (lastEp && lastEp.agree != null) bioState.agreeJs = Math.max(0, Math.min(1, Number(lastEp.agree)));
    const vStr = String(lastEp?.verdict || '');
    if (vStr === 'H1_OBSTRUCTION') bioState.crossState = 'DIVERGED';
    else if (vStr === 'MILD_SHEAF_TENSION') bioState.crossState = 'TENSION';
    else if (vStr === 'HARMONIC_CONSENSUS') bioState.crossState = 'CONVERGED';
  }
}

window.addEventListener('keydown', (ev) => {
  if ((ev.key === 'F5') || ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === 'r')) {
    ev.preventDefault();
    window.location.reload();
  }
});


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
  window.OrganismEventBus.on('bio:agent_plan', (p) => {
    if (typeof bioState === 'undefined') return;
    bioState.recursiveViz = { depth: 1, maxDepth: Number(p?.maxDepth || 3), activeAgent: 'PlannerAgent', lastTs: performance.now() };
    bioState.rings.push({ r: 0.14, alpha: 0.88, color: '#38bdf8' });
  });
  window.OrganismEventBus.on('bio:agent_span', (p) => {
    if (typeof bioState === 'undefined') return;
    bioState.recursiveViz = { depth: Math.max(1, Number(p?.depth || 1)), maxDepth: 3, activeAgent: String(p?.agent || 'VerifierAgent'), lastTs: performance.now() };
    if (typeof emitBioSpark === 'function') emitBioSpark('organ');
  });
  window.OrganismEventBus.on('bio:agent_backtrack', (p) => {
    if (typeof bioState === 'undefined') return;
    bioState.recursiveViz = { depth: Math.max(2, Number(p?.depth || 2)), maxDepth: 3, activeAgent: 'HostileCriticAgent', lastTs: performance.now() };
    bioState.rings.push({ r: 0.16, alpha: 0.94, color: '#fbbf24' });
  });
  window.OrganismEventBus.on('bio:artifact_seal', () => {
    if (typeof bioState === 'undefined') return;
    bioState.rings.push({ r: 0.12, alpha: 0.92, color: '#00f5c4' });
  });
  window.OrganismEventBus.on('bio:crystal_seal', (p) => {
    if (typeof bioState === 'undefined') return;
    bioState.crystalViz = { sha16: String(p?.sha16 || ''), lastTs: performance.now() };
    bioState.rings.push({ r: 0.11, alpha: 0.95, color: '#2dd4bf' });
  });
  window.OrganismEventBus.on('bio:crystal_handoff', (p) => {
    if (typeof bioState === 'undefined') return;
    bioState.crystalViz = { sha16: String(p?.sha16 || ''), lastTs: performance.now() };
    bioState.rings.push({ r: 0.16, alpha: 0.92, color: '#38bdf8' });
  });
  window.OrganismEventBus.on('bio:pipeline', (p) => {
    if (typeof setBioPipelineStep === 'function') setBioPipelineStep(p.step || 0);
  });
  window.OrganismEventBus.on('bio:imagine_sync', (p) => {
    if (!p || typeof bioState === 'undefined') return;
    bioState.imagineSync = Object.assign(bioState.imagineSync || {}, p);
    const phase = String(p.phase || '').toUpperCase();
    const pk = String(p.pack || '').toLowerCase();
    const isHero = pk.includes('z_image') || pk.includes('klein_9b') || pk.includes('qwen_image');
    const isVid = pk.includes('wan') || pk.includes('ltx') || pk.includes('hyperflow');
    const isOptics = phase === 'POST_PROCESS' || phase === 'OPTICS';
    const ringCol = isOptics ? '#f59e0b' : (phase === 'UPSCALE' ? '#38bdf8' : (isHero ? '#c084fc' : (isVid ? '#fbbf24' : '#00f5c4')));
    const tetherCol = isOptics ? '#f59e0b' : (phase === 'UPSCALE' ? '#38bdf8' : (isHero ? '#c084fc' : (isVid ? '#f59e0b' : '#e879f9')));
    const speciesTag = isOptics ? 'OPTICS 35MM' : (isHero ? 'HERO 6B' : (isVid ? 'VIDEO 14s TAE' : 'TURBO 4B'));
    const vr = document.getElementById('bioVitalRight');
    if (p.active) {
      if (typeof triggerOrganSynapse === 'function') triggerOrganSynapse('Organ69_Imagine', 'ACTIVE');
      bioState.awakenSpinBoost = Math.max(bioState.awakenSpinBoost || 0, isHero ? 0.03 : 0.024);
      bioState.rings.push({ r: 0.14, alpha: 0.9, color: ringCol });
      if (typeof emitBioSpark === 'function') {
        for (let k = 0; k < 6; k++) emitBioSpark(k % 2 === 0 ? 'organ' : 'token');
      }
      if (p.targetEl && typeof spawnOrganTether === 'function') {
        spawnOrganTether(p.targetEl, tetherCol, 'Organ69_Imagine');
      }
      if (vr) {
        const stTxt = p.total_steps ? ` ${p.step || 0}/${p.total_steps}` : '';
        vr.textContent = `Organ 69 ${speciesTag}: ${phase || 'SYNTHESIZING'}${stTxt}`;
      }
    } else {
      if (phase === 'SEALED') {
        if (typeof triggerOrganSynapse === 'function') triggerOrganSynapse('Organ69_Imagine', 'EXACT_VERIFIED');
        bioState.rings.push({ r: 0.10, alpha: 0.96, color: isHero ? '#c084fc' : '#00ff9d' });
      }
      if (vr) {
        vr.textContent = p.detail || 'Organ 69 Adaptive Visual Cortex: Ready';
      }
    }
  });
  window.OrganismEventBus.on('bio:token_velocity', (p) => {
    if (!p || typeof bioState === 'undefined') return;
    const tokS = Number(p.tok_s || 0);
    const hBits = p.h_bits != null ? Number(p.h_bits) : null;
    bioState.fluidTokS = tokS;
    bioState.fluidEntropy = hBits != null ? hBits : (bioState.fluidEntropy || 0);
    bioState.typingPulse = Math.min(1.0, Math.max(bioState.typingPulse || 0, Math.min(0.65, tokS / 80)));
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
  });
  window.OrganismEventBus.on('bio:os_vitals', (v) => {
    if (!v || typeof bioState === 'undefined') return;
    const prevHops = Number(bioState.osDagHops || 0);
    bioState.lastOsVitals = v;
    bioState.osCpuPct = Number(v.cpu_pct ?? bioState.osCpuPct ?? 0);
    bioState.osRamPct = Number(v.ram_used_pct ?? bioState.osRamPct ?? 0);
    bioState.osRamFreeGb = Number(v.ram_free_gb ?? bioState.osRamFreeGb ?? 0);
    bioState.osLlamaRssMb = Number(v.llama_rss_mb ?? bioState.osLlamaRssMb ?? 0);
    bioState.osPyRssMb = Number(v.python_rss_mb ?? bioState.osPyRssMb ?? 0);
    bioState.osDiskFreeGb = Number(v.disk_free_gb ?? bioState.osDiskFreeGb ?? 0);
    bioState.osImagineState = String(v.imagine_state || 'IDLE');
    bioState.osDagHops = Number(v.dag_hops ?? prevHops);
    if (v.active_profile) bioState.governorProfile = String(v.active_profile);
    if (v.on_ac != null) bioState.onAc = Boolean(v.on_ac);
    if (v.battery_pct != null) bioState.batteryPct = Number(v.battery_pct);
    if (v.watchdog_alert != null) bioState.watchdogAlert = Boolean(v.watchdog_alert);
    // Gentle Merkle DAG heartbeat ring when a new receipt seals on the OS
    if (prevHops > 0 && bioState.osDagHops > prevHops) {
      bioState.rings.push({ r: 0.12, alpha: 0.55, color: '#00f5c4' });
    }
    const pill = document.getElementById('bioGovPill');
    if (pill && v.active_profile) {
      const prof = String(v.active_profile);
      const batTag = v.battery_pct != null ? ` ${v.battery_pct}%` : '';
      pill.className = 'gov-metabolism-pill ' + (prof === 'PRE_CRASH_WATCHDOG' ? 'watchdog' : (prof === 'BATTERY_ECO' ? 'eco' : 'ac'));
      pill.textContent = prof === 'PRE_CRASH_WATCHDOG' ? 'WATCHDOG' : (prof === 'BATTERY_ECO' ? `ECO BAT${batTag}` : `AC TURBO${batTag}`);
      pill.title = `Host OS: CPU ${bioState.osCpuPct.toFixed(0)}% · RAM ${bioState.osRamPct.toFixed(0)}% (${bioState.osRamFreeGb} GB free) · Qwen4 ${Math.round(bioState.osLlamaRssMb)} MB · Imagine ${bioState.osImagineState}`;
    }
    const vr = document.getElementById('bioVitalRight');
    if (vr && !isStreaming && bioState.osImagineState === 'IDLE') {
      vr.textContent = `OS CPU ${bioState.osCpuPct.toFixed(0)}% · RAM ${bioState.osRamPct.toFixed(0)}% · ${bioState.humanState || 'READING'}`;
    }
  });
  window.OrganismEventBus.on('bio:human_state', (h) => {
    if (!h || typeof bioState === 'undefined') return;
    if (h.state) bioState.humanState = String(h.state);
    if (typeof h.calmMode === 'boolean') bioState.adaptiveCalm = h.calmMode;
    if (h.state === 'COMPOSING') {
      bioState.typingPulse = Math.min(1.0, Math.max(bioState.typingPulse || 0, 0.22));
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
  window.OrganismEventBus.on('bio:phase_transition', (p) => {
    if (!p || typeof bioState === 'undefined') return;
    const ph = String(p.phase || 'idle').toLowerCase();
    const palette = {
      sensing: '#38bdf8',
      tension: '#f59e0b',
      organ: '#00ff9d',
      forensic: '#fb7185',
      creative: '#e879f9',
      acoustic: '#38bdf8',
      cad: '#34d399',
      analogy: '#fbbf24',
      harmonic: '#22c55e',
      listening: '#00f5c4',
    };
    const col = palette[ph];
    if (col && Array.isArray(bioState.rings) && ph !== 'idle') {
      bioState.rings.push({ r: 0.12, alpha: Math.min(0.95, 0.45 + Number(p.energy || 0.5) * 0.45), color: col });
      if (ph === 'creative' || ph === 'acoustic' || ph === 'cad' || ph === 'forensic') {
        bioState.awakenSpinBoost = Math.max(Number(bioState.awakenSpinBoost || 0), 0.028);
        if (typeof emitBioSpark === 'function') {
          for (let i = 0; i < 6; i++) emitBioSpark(ph === 'forensic' ? 'thought' : 'organ');
        }
      }
    }
  });
  window.OrganismEventBus.on('bio:human_cadence', (h) => {
    if (!h || typeof bioState === 'undefined') return;
    const cad = Math.max(0.0, Math.min(1.0, Number(h.cadence || 0)));
    bioState.typingPulse = Math.max(Number(bioState.typingPulse || 0), 0.16 + cad * 0.55);
    if (cad >= 0.55 && Array.isArray(bioState.rings) && bioState.rings.length < 10) {
      bioState.rings.push({ r: 0.09, alpha: 0.34 + cad * 0.25, color: '#00f5c4' });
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
      if (ph === 'sense' || ph === 'sheaf' || ph === 'forensic' || ph === 'acoustic' || ph === 'cad' || ph === 'analogy') pulseDot('siCpuDot', 800);
      if (ph === 'generate' || ph === 'organ' || ph === 'creative') pulseDot('siGpuDot', 850);
      if (ph === 'npu' || ph === 'rag' || ph === 'seal' || ph === 'tension') pulseDot('siNpuDot', 850);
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
      ctx.strokeStyle = rg.col + '40';
      ctx.lineWidth = rg.w * 3.2;
      ctx.stroke();
      ctx.strokeStyle = rg.col + 'cc';
      ctx.lineWidth = rg.w;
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
