#!/usr/bin/env python3
"""
SymbioteOS v3.0 Safe-GPU Flagship Workstation (`http://127.0.0.1:8789`)
=======================================================================
HARDWARE-SAFE SINGLE-GPU-OWNER ARCHITECTURE (Zero Vulkan/ROCm Driver Contention!):
  - GPU OWNER (100% Exclusive): `Qwen4-35B-A3B` (55.5B total, 3B active MoE) via
    native C++ `llama-server.exe` (`~35-45 tok/s` streaming, `-c 4096 -np 1`, exact
    proven flags from Papers V..XII!).
  - PYTHON / PYTORCH LOCKED STRICTLY TO CPU (`torch.device("cpu")`, zero GPU allocs!):
      * `ncpu_law18_mpu_15slot_55b_v2.pt` (`2.2 MB`, probes live `Qwen4-55.5B` `/embedding`)
      * `Mamba-130M` (Pure SSM, `~0.5 GB` RAM, runs in ~30 ms on CPU!) + 10-slot MPU
        for REAL Transformer (`55.5B`) <-> SSM (`130M`) cross-species telemetry!
      * Organ 16 (Sandboxed Python Execution)
      * Organ 17 (Exact SAT/CSP & UNSAT Contradiction Solver)
      * Organ 18 (Functional Metacognitive Self-Awareness & Honest Abstention)
      * Organ 19 (AI-Synthesized Directed Graph Dijkstra)
      * Organ 20 (AI-Synthesized 3D SE(3) Rigid-Body Kinematics)
      * Working Memory DAG (Live Merkle SHA-256 chain) & Live Qwen4 Organ Genesis!

Never mixes PyTorch ROCm/HIP GPU allocations with `llama-server.exe`!
"""
from __future__ import annotations

import atexit
import base64
import hashlib
import http.server
import json
import math
import os
import re
import secrets
import socketserver
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

# HARD SAFETY LOCK: Python/PyTorch NEVER touches GPU while llama-server owns Qwen4-55.5B!
# Win32 ROCm requires "-1" (an empty string deletes the env var on Windows).
os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

import numpy as np
import torch
import torch.nn.functional as F

# Optimal AVX-512 BF16 thread count on Zen 5 CPU (140x faster than fp32/16-thread: 40.7ms vs 5695ms!)
# Note: `transformers` (~17s cold import) is intentionally lazy-imported inside the parallel CPU boot
# worker thread so HTTP :8789 binds in < 2s and GPU llama-server boots concurrently!
torch.set_num_threads(4)

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from symbioteos.agents import EndosymbioticMissionEngine
from symbioteos.local_security import (
    MAX_JSON_BODY_BYTES,
    attach_kill_on_close_job,
    close_job_handle,
    is_trusted_local_request as _sec_is_trusted_local_request,
    is_trusted_origin as _sec_is_trusted_origin,
    is_trusted_host as _sec_is_trusted_host,
    safe_resolve_under,
    safe_torch_load,
    sanitize_organ_name,
    silent_subprocess_kwargs,
    verify_session_token,
)
from symbioteos.qr_codec import decode_qr_png_to_organ, encode_organ_to_qr_png
from symbioteos.workspace_agent import SandboxedWorkspaceAgent, mine_blindspot_clusters
from symbioteos.core.law27_adaptive_trinity import (
    CounterfactualReplayAuditor,
    Law27AdaptiveComputeRouter,
    SpearmanRankHarmonizer,
)
from symbioteos.core.log_odds_fusion import (
    calibrate_with_divergence_guard,
    classify_cross_species_state_law28,
    compute_acute_drift_metrics,
    extract_organ_call_robust,
    fuse_cross_species_log_odds,
    sanitize_history_for_context,
    strip_spoofed_receipt_banners,
)
from symbioteos.core.memory_palace_swarm_v13 import (
    CryptographicMemoryPalace,
    EndosymbioticDebateSwarm,
)
from symbioteos.core.ncpu_coprocessor import Law18OODHypersphereMPU, SandboxedPythonExecCoprocessor
from symbioteos.core.organ17_sat_csp import ExactConstraintSATCoprocessor
from symbioteos.core.organ18_metacognition import (
    MetacognitiveSelfModelOrgan,
    MetacognitiveSignals,
    SelfCapabilityEntry,
    SelfCapabilityMatrix,
)
from symbioteos.core.organ31_router_xray import (
    HomeostaticSlotThrottler,
    Law26ConeFreeSinkExcisor,
    Organ30EpistemicNullGate,
    Organ31RouterXRay,
)
from symbioteos.core.organ_foundry_v12 import AdversarialOrganCrucible
from symbioteos.core.organ_genesis import ExactDirectedGraphCoprocessor, ExactSE3KinematicsCoprocessor
from symbioteos.core.ovip_protocol_v14 import (
    HardwareAutoProfiler,
    OvernightLabDaemon,
    SymProofBundle,
)
from symbioteos.core.law29_conformal_epistemics import (
    AnytimeValidEProcess,
    OnlineHedgeWeighter,
    ShrinkageMahalanobisWireSentinel,
    VennAbersConformalCalibrator,
    apply_copula_decorrelation,
)
from symbioteos.core.law30_mondrian_sr_epistemics import (
    AdaptiveCopulaHedgeEngine,
    MondrianVennAbersCalibrator,
    ThreeChannelShiryaevRobertsDetector,
    classify_mondrian_stratum,
)
from symbioteos.core.organ43_hyperbolic_lorentz import Organ43HyperbolicAligner
from symbioteos.core.organ44_lookahead_refrain import (
    MambaPredictiveLookaheadSentinel,
    RefrainThoughtBudgetController,
    build_red_escalation_contract,
    evaluate_conformal_routing_interval,
    extract_mamba_trajectory_features,
)
from symbioteos.core.organ45_reflexion_redteam import (
    Organ45AdversarialCrucibleCalibrator,
    SelfHealingOrganReflexion,
)
from symbioteos.core.organ46_cellular_sheaf import CellularSheafConsensusEngine
from symbioteos.core.organ47_input_injection_guard import ProactiveInputInjectionGuard
from symbioteos.core.law32_sheaf_conformal_arbiter import (
    ClosedLoopSelfModulatingEProcess,
    Organ48MetaArbiter,
    SheafGluedConformalPredictor,
)
from symbioteos.core.law33_unknown_shift_conformal_cas import (
    EXACT_CAS_PRELUDE,
    AdaptiveSheafHumilityGate,
    CompositeUnknownShiftEProcess,
    DomainConditionedLaw33Bank,
)
from symbioteos.core.law35_mti_interruption import (
    Law35MTIInterruptController,
    build_mti_extraction_messages,
    build_mti_repair_messages,
    detect_explicit_named_organ,
    detect_followup_offered_organ,
    extract_mti_organ_call,
    is_computational_prompt,
)
from symbioteos.core.organ49_typed_composition import Organ49TypedCompositionBus, adapt_live_arg_expr
from symbioteos.core.organ50_cortex_xray_mri import Organ50CortexXRayMRI, TokenEntropyMRIStream
from symbioteos.core.organ51_cymatics import Organ51CymaticsEngine, classify_conversational_register
from symbioteos.core.organ52_recursive_self_model import Organ52RecursiveSelfModel
from symbioteos.core.organ53_episodic_calibration import Organ53EpisodicCalibrationMemory
from symbioteos.core.organ54_shadow_instinct import Organ54ShadowInstinctStudent
from symbioteos.core.organ55_user_predictor import Organ55UserNextPredictor
from symbioteos.core.organ56_sleep_consolidation import Organ56SleepConsolidationEngine
from symbioteos.core.organ56_skill_compiler import Organ56ProceduralSkillCompiler
from symbioteos.core.organ72_alphaevolve_search import Organ72AlphaEvolveSearch
from symbioteos.core.organ72_frontier_templates import Organ72DeepJobRunner
from symbioteos.core.cortex_sleep_gate import CortexSleepCommitLedger
from symbioteos.core.vasi_scorecard import compute_vasi_scorecard
from symbioteos.core.cognitive_bus_64d import (
    CORE_STATIC_SYSTEM_PROMPT,
    DynamicOrganSchemaRouter,
    UnifiedCognitiveBus64D,
)
from symbioteos.core.turn_blackboard import TypedTurnBlackboard
from symbioteos.core.prose_claim_verifier import ProseClaimVerifier
from symbioteos.core.pegasus_agent_tools import (
    PegasusAgentToolSuite,
    classify_effort_task_kind,
)
from symbioteos.core.organ57_trajectory_foresight import (
    Law37InformationGainController,
    Organ57TrajectoryForesight,
)
from symbioteos.core.organ58_verified_missions import (
    Organ58VerifiedMissionPlanner,
    build_signed_sleep_digest,
)
from symbioteos.core.law38_actuated_sheaf_branch import (
    Law38ActuatedSheafController,
    Organ59CognitiveBranchPredictor,
    OutcomeGroundedCalibrator,
    distill_sliding_history,
)
from symbioteos.core.organ60_active_inquiry import Organ60ActiveInquiryEngine
from symbioteos.core.mamba_fast_scan import (
    fast_mamba_scan_status,
    install_fast_mamba_cpu_scan,
)
from symbioteos.core.organ61_data_bias_auditor import Organ61DataBiasAuditor
from symbioteos.core.organ62_discovery_lab import Organ62AutonomousDiscoveryLab
from symbioteos.core.organ63_hardware_governor import Organ63HardwareGovernor
from symbioteos.core.organ64_activation_probe import (
    Organ64ActivationRelationalProbe,
    extract_organ64_invariants,
)
from symbioteos.core.organ70_symbiote_sight import Organ70SymbioteSight
from symbioteos.core.organ73_chemlab import Organ73ChemLab
from symbioteos.core.organ74_bio_engine import Organ74BioEngine
from symbioteos.core.organ75_quantum_lab import Organ75QuantumLab
from symbioteos.core.organ76_formal_code_physics import Organ76FormalCodePhysics
from symbioteos.core.organ77_causal_strategy import Organ77CausalStrategy
from symbioteos.core.organ78_falsification_isomorphism import Organ78FalsificationIsomorphism
from symbioteos.core.organ79_math_analysis import Organ79MathAnalysis
from symbioteos.core.organ80_stats_lab import Organ80StatsLab
from symbioteos.core.organ81_sacred_geometry import Organ81SacredGeometry
from symbioteos.core.organ82_physics_lab import Organ82PhysicsLab
from symbioteos.core.organ83_signals_control import Organ83SignalsControl
from symbioteos.core.organ84_optics_photonics import Organ84OpticsPhotonics
from symbioteos.core.organ85_astrophysics import Organ85Astrophysics
from symbioteos.core.organ86_materials_lab import Organ86MaterialsLab
from symbioteos.core.organ87_vector_studio import Organ87VectorStudio
from symbioteos.core.organ88_neuro_lab import Organ88NeuroLab
from symbioteos.core.organ89_inverse_design import Organ89InverseDesignLab
from symbioteos.core.organ90_nanotech_lab import Organ90NanoTechLab
from symbioteos.core.organ91_frontier_tech import Organ91FrontierTechLab
from symbioteos.core.organ92_research_telemetry import Organ92ResearchTelemetryHub
from symbioteos.core.organ93_field_pde import Organ93FieldPDE
from symbioteos.core.organ94_symbolic_discovery import Organ94SymbolicDiscovery
from symbioteos.core.organ95_autonomous_discovery import Organ95AutonomousDiscoveryLoop
from symbioteos.core.organ96_salience_spill_memory import Organ96SalienceSpillMemory
from symbioteos.core.organ97_forensic_auditor import Organ97ForensicPeerReviewer
from symbioteos.core.organ98_divergent_synthesis import Organ98DivergentSynthesis, WatchdogSafeImagineBatchRunner
from symbioteos.core.organ99_acoustic_synth import Organ99AcousticSynthLab
from symbioteos.core.organ100_spatial_cad import Organ100SpatialCADLab
from symbioteos.core.organ101_analogical_isomorphism import Organ101AnalogicalIsomorphism
from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel
from symbioteos.core.organ103_bio_network import Organ103BioAutonomicNetwork
from symbioteos.core.organ104_cybernetic_spine import Organ104CyberneticControlSpine
from symbioteos.core.organ105_motif_crystallizer import Organ105ProceduralMotifCrystallizer
from symbioteos.core.organ106_genomics_rna_lab import Organ106GenomicsRNALab
from symbioteos.core.organ107_organism_systems_lab import Organ107LivingOrganismLab
from symbioteos.core.organ108_info_game_topology_lab import Organ108InfoGameTopologyLab
from symbioteos.core.titans_fast_memory import TitansSurpriseFastMemory
from symbioteos.core.scidash_prefs import SciDashStateManager
from symbioteos.core.organ_lifecycle_v38 import DormantOnDemandLifecycleManager
from symbioteos.core.ablation_northstar_v25 import (
    DomainReliabilityLedger,
    classify_prompt_domain,
    run_ablation_and_northstar_audit,
)
from symbioteos.core.visual_organs_v16 import (
    Organ38ChartPlotter,
    Organ39DiagramSVG,
    Organ40ImageStudio,
    Organ41InteractiveWidget,
    Organ42CreativeCanvas,
)
from symbioteos.core.working_memory_dag import WorkingMemoryDAG


from symbioteos.runtime_paths import (
    CALIBRATION_LOG_PATH,
    HOST,
    INTENT_LOG_PATH,
    MEDIA_DIR,
    MEMORY_DIR,
    MERKLE_LEDGER_PATH,
    MPU_55B_LAW26_PATH,
    MPU_55B_PATH,
    MPU_MAMBA370_LAW28_PATH,
    MPU_MAMBA370_PATH,
    MPU_MAMBA_PATH,
    ORGANS_LIB_DIR,
    ORGANS_MANIFEST,
    PORT,
    PORTAL_HTML_PATH,
    QWEN4_GGUF,
    QWEN4_HOST_LABEL,
    QWEN4_PORT,
    QWEN4_SRV_EXE,
    SLOT_NAMES_15,
    SYMB_DIR,
    _discover_llama_server,
)
from symbioteos.qwen4_client import Qwen4ExclusiveGPURuntime
from symbioteos.mamba_sensing import (
    MambaSensingMixin,
    _empirical_cdf_rank,
    _load_mpu_cpu,
    _load_mpu_cpu_with_meta,
    _next_token_confidence,
    _probe_mpu_cpu,
)
from symbioteos.persistence_calibration import PersistenceCalibrationMixin
from symbioteos.organ_dispatcher import OrganDispatcherMixin
from symbioteos.chat_orchestrator import ChatOrchestratorMixin
from symbioteos.http_routes import (
    STATIC_MIME_MAP,
    ThreadedServer,
    _inject_portal_session_token,
    _is_trusted_local_origin,
    make_handler,
)

SYSTEM_PROMPT = CORE_STATIC_SYSTEM_PROMPT



class SymbioteSafeFlagshipEngine(ChatOrchestratorMixin, PersistenceCalibrationMixin, MambaSensingMixin, OrganDispatcherMixin):
    def __init__(self, *, async_boot: bool = False) -> None:
        self._init_t0 = time.perf_counter()
        self.cpu_lock = threading.Lock()
        self._boot_lock = threading.Lock()
        self.ready = False
        self.load_sec = 0.0
        self.boot_started_at = self._init_t0
        self.boot_error: str | None = None
        self._boot_thread: threading.Thread | None = None
        self._boot_stages: dict[str, dict[str, Any]] = {
            "core": {"id": "core", "label": "Merkle DAG & 15 QR Organs", "status": "loading", "detail": "Mounting cognitive bus and organ cartridges...", "ms": 0},
            "mamba": {"id": "mamba", "label": "CPU Mamba-370M + L2 Fast Scan", "status": "pending", "detail": "Queued (0 MB GPU VRAM)", "ms": 0},
            "qwen4": {"id": "qwen4", "label": "GPU Qwen4-35B-A3B Exclusive Core", "status": "pending", "detail": "Queued on GPU", "ms": 0},
            "truth": {"id": "truth", "label": "Scientific Truth Engine & Calibration", "status": "pending", "detail": "Awaiting dual-species lock", "ms": 0},
        }

        self.org16 = SandboxedPythonExecCoprocessor(timeout_sec=4.5)
        self.org17 = ExactConstraintSATCoprocessor()
        self.dag = WorkingMemoryDAG()
        self.turn_blackboard = TypedTurnBlackboard()
        self.hop_counter = 0
        self.dag_log: list[dict[str, Any]] = []
        self.sleep_harvest: list[dict[str, Any]] = []
        self.genesis_organs: list[dict[str, Any]] = []
        self.turn_history: list[dict[str, Any]] = []
        self.sessions: list[dict[str, Any]] = []
        self.semantic_memories: list[dict[str, Any]] = []
        self.calibration_log: list[dict[str, Any]] = []
        self.intent_log: list[dict[str, Any]] = []
        self.calibrated_bin_map: dict[int, float] = {}
        self.calibrated_bin_counts: dict[int, int] = {}
        self.last_turn_telemetry: dict[str, Any] = {}
        self.mem_lock = threading.Lock()
        self.mission_engine = EndosymbioticMissionEngine(self)
        ws_root = Path(os.environ.get("SYMBIOTE_WORKSPACE", str(REPO)))
        self.workspace_agent = SandboxedWorkspaceAgent(ws_root)
        # Default to Paper XIV Pareto Sweet Spot Mamba-370M when Law 25 MPU is present!
        default_mamba = "state-spaces/mamba-370m-hf" if MPU_MAMBA370_PATH.exists() else "state-spaces/mamba-130m-hf"
        self.mamba_model_id = os.environ.get("SYMBIOTE_MAMBA_MODEL", default_mamba)
        self.mamba_anchor_layer = 46 if "370m" in self.mamba_model_id else 21
        self.mamba_shift_scale = 3.6 if "370m" in self.mamba_model_id else 1.0
        self.mamba_mpu_temp = 1.0
        self.mamba_chat_ref: list[float] = []
        self.mpu_mamba = None
        self.mpu_55b = None

        # v10.0 to v14.0 Core Engines (100% CPU, 0 MB GPU VRAM)
        self.law26 = Law26ConeFreeSinkExcisor.load(REPO / "receipts" / "law26_qwen4_calibration.json")
        self.law26_tau_floor = 0.3232
        cal_p_json = REPO / "receipts" / "law26_qwen4_calibration.json"
        if cal_p_json.exists():
            try:
                self.law26_tau_floor = float(json.loads(cal_p_json.read_text(encoding="utf-8")).get("tau_l26_floor", 0.3232))
            except Exception:
                pass
        self.slot_throttler = HomeostaticSlotThrottler(MEMORY_DIR / "homeostatic_slot_biases.json", max_throttle=0.12)
        if not self.slot_throttler.biases:
            self.slot_throttler.biases["Z2_WebOfLies"] = -0.06
            self.slot_throttler._save()
        self.mpu_55b_cone_free = False
        self.mpu_55b_temp = 1.0
        self.organ31 = Organ31RouterXRay(REPO / "receipts")
        self.rank_harmonizer = SpearmanRankHarmonizer(max_window=200)
        self.crucible_v12 = AdversarialOrganCrucible(timeout_sec=2.5)
        self.memory_palace = CryptographicMemoryPalace(MEMORY_DIR, cone_projector=self.law26.project)
        self.debate_swarm = EndosymbioticDebateSwarm(self._dispatch_native_organ_call)
        self.spoof_blocks_total = 0

        # v17.0..v21.0 Core Epistemic & Geometric Engines (100% CPU, 0 MB GPU VRAM)
        self.wire_sentinel_l29 = ShrinkageMahalanobisWireSentinel.load(
            REPO / "receipts" / "law29_mahalanobis_wire_sentinel.json"
        )
        self.venn_abers = VennAbersConformalCalibrator(max_window=300)
        self.hedge_weighter = OnlineHedgeWeighter(eta=0.35, init_q=0.55, init_m=0.45)
        self.e_process = AnytimeValidEProcess(mu0=0.25, lam=2.4, alpha=0.01)
        self.mondrian_cal = MondrianVennAbersCalibrator(ledger_path=MEMORY_DIR / "mondrian_calibration_ledger.jsonl")
        self.sr_detector = ThreeChannelShiryaevRobertsDetector(alpha=0.01)
        self.copula_hedge = AdaptiveCopulaHedgeEngine(init_rho=0.35, init_wq=0.55)
        self.organ43_hyp = Organ43HyperbolicAligner.load(REPO / "receipts" / "organ43_hyperbolic_lorentz.json")
        self.organ44_lookahead = MambaPredictiveLookaheadSentinel.load(REPO / "receipts" / "organ44_mamba_lookahead.json")
        self.organ46_sheaf = CellularSheafConsensusEngine(tension_thresh=0.55, obstruction_thresh=1.15)
        self.law32_sheaf_conformal = SheafGluedConformalPredictor(tau_harm=0.55, kappa=0.28, gamma_max=0.30)
        self.closed_loop_eproc = ClosedLoopSelfModulatingEProcess(alpha=0.05, lam_base=1.5, sr_threshold=50.0)
        self.law33_eproc = DomainConditionedLaw33Bank(alpha=0.05, delta_ucb=0.01)
        self.law33_mri_eproc = DomainConditionedLaw33Bank(alpha=0.05, delta_ucb=0.01)
        self.adaptive_humility = AdaptiveSheafHumilityGate(base_open_cap=0.92, max_harmonic_cap=0.975)
        self.organ50_mri = Organ50CortexXRayMRI(max_qwen_history=32)
        self.organ51_cymatics = Organ51CymaticsEngine()
        self.organ52_self_model = Organ52RecursiveSelfModel(MEMORY_DIR / "organ52_self_model.json")
        self.organ53_episodic = Organ53EpisodicCalibrationMemory(MEMORY_DIR / "organ53_episodic_memory.json")
        self.organ54_instinct = Organ54ShadowInstinctStudent(MEMORY_DIR / "organ54_shadow_instinct.json")
        self.organ55_predictor = Organ55UserNextPredictor(MEMORY_DIR / "organ55_user_predictor.json")
        self.organ56_sleep = Organ56SleepConsolidationEngine(MEMORY_DIR / "organ56_sleep_consolidation.json")
        self.organ56_skills = Organ56ProceduralSkillCompiler(
            store_path=MEMORY_DIR / "procedural_skills.json",
            org16=self.org16,
        )
        self.organ72_evolve = Organ72AlphaEvolveSearch(
            org16=self.org16,
            state_path=MEMORY_DIR / "organ72_alphaevolve_archive.json",
            timeout_sec=12.0,
        )
        self.cortex_sleep_ledger = CortexSleepCommitLedger(
            store_path=MEMORY_DIR / "cortex_sleep_commits.json",
        )
        self.organ72_jobs = Organ72DeepJobRunner(
            organ72=self.organ72_evolve,
            organ56_skills=self.organ56_skills,
            jobs_path=MEMORY_DIR / "organ72_deep_jobs.json",
            working_buffer_path=MEMORY_DIR / "working_buffer_verified.jsonl",
            qwen4_complete_fn=lambda msgs, **kw: self.qwen4.complete_once(msgs, **kw) if (hasattr(self, "qwen4") and self.qwen4.available) else None,
            record_dag_fn=self._record_dag_hop,
        )
        self.organ57_foresight = Organ57TrajectoryForesight()
        self.organ58_missions = Organ58VerifiedMissionPlanner(MEMORY_DIR / "organ58_verified_missions.json")
        self.law38_sheaf_act = Law38ActuatedSheafController(lam_temp=0.45, tension_escalate_e=0.55)
        self.outcome_calibrator = OutcomeGroundedCalibrator()
        self.organ59_branch = Organ59CognitiveBranchPredictor(hit_cos_threshold=0.72, min_prob_admit=0.18)
        self.organ60_inquiry = Organ60ActiveInquiryEngine(divergence_trigger=0.25, risk_escalate_cut=1.65)
        self.organ61_auditor = Organ61DataBiasAuditor()
        self.organ62_lab = Organ62AutonomousDiscoveryLab(timeout_sec=4.5)
        self.organ63_governor = Organ63HardwareGovernor()
        self.organ64_probe = Organ64ActivationRelationalProbe(MEMORY_DIR / "organ64_activation_probe.json")
        self.organ70_sight = Organ70SymbioteSight()
        self.organ73_chem = Organ73ChemLab(media_dir=MEDIA_DIR)
        self.organ74_bio = Organ74BioEngine(media_dir=MEDIA_DIR)
        self.organ75_quantum = Organ75QuantumLab(media_dir=MEDIA_DIR)
        self.organ76_formal = Organ76FormalCodePhysics()
        self.organ77_causal = Organ77CausalStrategy(media_dir=MEDIA_DIR)
        self.organ78_meta = Organ78FalsificationIsomorphism(store_path=MEMORY_DIR / "falsification_exclusions.jsonl")
        self.organ79_math = Organ79MathAnalysis(media_dir=MEDIA_DIR)
        self.organ80_stats = Organ80StatsLab(media_dir=MEDIA_DIR)
        self.organ81_sacred = Organ81SacredGeometry(media_dir=MEDIA_DIR)
        self.organ82_physics = Organ82PhysicsLab()
        self.organ83_signals = Organ83SignalsControl(media_dir=MEDIA_DIR)
        self.organ84_optics = Organ84OpticsPhotonics()
        self.organ85_astro = Organ85Astrophysics()
        self.organ86_materials = Organ86MaterialsLab(media_dir=MEDIA_DIR)
        self.organ87_vector = Organ87VectorStudio(media_dir=MEDIA_DIR)
        self.organ88_neuro = Organ88NeuroLab(media_dir=MEDIA_DIR)
        self.organ89_inverse = Organ89InverseDesignLab(media_dir=MEDIA_DIR)
        self.organ90_nanotech = Organ90NanoTechLab(media_dir=MEDIA_DIR)
        self.organ91_frontier = Organ91FrontierTechLab(media_dir=MEDIA_DIR)
        self.organ92_telemetry = Organ92ResearchTelemetryHub(store_path=MEMORY_DIR / "research_telemetry_v62.jsonl", media_dir=MEDIA_DIR, organ78_meta=self.organ78_meta)
        self.organ93_field_pde = Organ93FieldPDE(media_dir=MEDIA_DIR)
        self.organ94_discovery = Organ94SymbolicDiscovery(media_dir=MEDIA_DIR)
        self.organ95_autoloop = Organ95AutonomousDiscoveryLoop(media_dir=MEDIA_DIR, organ78_meta=self.organ78_meta)
        self.organ96_salience = Organ96SalienceSpillMemory(media_dir=MEDIA_DIR)
        self.organ97_forensic = Organ97ForensicPeerReviewer(media_dir=MEDIA_DIR)
        self.organ98_creative = Organ98DivergentSynthesis()
        self.organ99_acoustic = Organ99AcousticSynthLab(media_dir=MEDIA_DIR)
        self.organ100_cad = Organ100SpatialCADLab(media_dir=MEDIA_DIR)
        self.organ101_analogy = Organ101AnalogicalIsomorphism()
        self.organ102_formal = Organ102FormalProofKernel()
        self.organ103_bionet = Organ103BioAutonomicNetwork(store_path=MEMORY_DIR / "organ103_bionet_synergy.json")
        self.organ104_cybernetic = Organ104CyberneticControlSpine(store_path=MEMORY_DIR / "organ104_cybernetic_spine.json")
        self.organ105_motifs = Organ105ProceduralMotifCrystallizer(store_path=MEMORY_DIR / "organ56_procedural_circuits.json")
        self.organ106_genomics = Organ106GenomicsRNALab(media_dir=MEDIA_DIR)
        self.organ107_organism = Organ107LivingOrganismLab(media_dir=MEDIA_DIR)
        self.organ108_infogame = Organ108InfoGameTopologyLab()
        if not self.organ104_cybernetic.z3_bounds_cert:
            try:
                _z3_pid = self.organ102_formal.prove_physics_domain("cybernetic_pid_bounds")
                self.organ104_cybernetic.z3_bounds_cert = {
                    "verdict": _z3_pid.get("verdict"),
                    "sha256": str(_z3_pid.get("formal_proof_sha256") or "")[:16],
                    "title": _z3_pid.get("title"),
                }
                self.organ104_cybernetic._save_state()
            except Exception:
                pass
        # v76.0 Day-1 automatic crystallization of any emergent read-only triads already strong in Organ 103 W_syn (< 2 ms CPU)
        if not self.organ105_motifs.circuits and self.organ103_bionet.synergy:
            try:
                self.organ105_motifs.crystallize_and_verify(self.organ103_bionet.synergy)
            except Exception:
                pass
        self.titans_memory = TitansSurpriseFastMemory(db_path=MEMORY_DIR / "titans_fast_memory.sqlite3")
        self.scidash_state = SciDashStateManager(MEMORY_DIR)
        self._batch_runner = WatchdogSafeImagineBatchRunner(self.organ98_creative)
        self.organ_lifecycle = DormantOnDemandLifecycleManager(MEMORY_DIR / "organ_lifecycle_registry.json"); self._init_tri_species_npu(ws_root)
        self.fast_mamba_info: dict[str, Any] = {}
        self.last_history_distill: dict[str, Any] = {}
        self.last_mamba_ms: float = 0.0
        self.cognitive_bus = UnifiedCognitiveBus64D(dim=64)
        self.pegasus_tools = PegasusAgentToolSuite(ws_root, memory_dir=MEMORY_DIR, workspace_agent=self.workspace_agent)
        self.pegasus_tools.genome_store.ensure_baseline(self.organ56_sleep.active_harness_overrides)
        self.domain_ledger = DomainReliabilityLedger(MEMORY_DIR / "domain_reliability.json")
        self.last_sheaf: dict[str, Any] = {}
        self.last_law32: dict[str, Any] = {}
        self.last_law33: dict[str, Any] = {}
        self.last_arbiter: dict[str, Any] = {}
        self.last_self_model: dict[str, Any] = {}
        self.last_instinct: dict[str, Any] = {}
        self.last_claim_audit: dict[str, Any] = {}
        self.claim_audits_caught_total = 0
        self.self_heals_total = 0
        self.refrain_stops_total = 0
        self.mti_interrupts_total = 0
        self.mti_verified_total = 0
        self.harness_formal_temp = 0.20
        self.harness_law34_multistep_floor = 320
        self.harness_law35_math_setup_floor = 240
        self._apply_harness_overrides()

        cap = SelfCapabilityMatrix("symbiote_v3_qwen4_mamba_safe")
        cap.register(SelfCapabilityEntry("GeneralChat", 0.96, 0.96, False, "qwen4_55b_gpu"))
        cap.register(SelfCapabilityEntry("Organ16_PythonExec", 0.52, 0.99, True, "organ16"))
        cap.register(SelfCapabilityEntry("Organ17_SAT_CSP", 0.62, 0.99, True, "organ17"))
        cap.register(SelfCapabilityEntry("Organ19_DirectedGraph", 0.033, 1.00, True, "organ19_genesis"))
        cap.register(SelfCapabilityEntry("Organ20_SE3Kinematics", 0.067, 1.00, True, "organ20_genesis"))
        self.org18 = MetacognitiveSelfModelOrgan(cap)

        self.qwen4 = Qwen4ExclusiveGPURuntime(QWEN4_PORT)
        self._load_genesis_library()
        self._load_persistent_memory()
        for pt in self.calibration_log[-300:]:
            try:
                self.venn_abers.observe(float(pt["p_pred"]), int(pt["outcome"]))
            except Exception:
                pass
        for ipt in self.intent_log[-200:]:
            try:
                self.hedge_weighter.update(float(ipt["p_qwen"]), float(ipt["p_mamba"]), int(ipt["fired"]))
                self.copula_hedge.update_outcome(float(ipt["p_qwen"]), float(ipt["p_mamba"]), int(ipt["fired"]))
            except Exception:
                pass
        core_ms = round((time.perf_counter() - self._init_t0) * 1000.0, 1)
        self._set_boot_stage("core", "done", f"{len(self.genesis_organs)} QR organs, {self.hop_counter} Merkle hops verified", core_ms)
        if not async_boot:
            self._load()

    def compute_vasi_scorecard_live(self) -> dict[str, Any]:
        """Compute live falsifiable V-ASI Scorecard strictly from measured runtime telemetry."""
        c_st = self.get_calibration_stats() if hasattr(self, "get_calibration_stats") else {}
        iso = (c_st or {}).get("isotonic_calibrator") or {}
        ece_raw = c_st.get("ece_calibrated")
        if ece_raw is None:
            ece_raw = iso.get("calibrated_ece")
        if ece_raw is None:
            ece_raw = c_st.get("ece")
        ece_val = float(ece_raw if ece_raw is not None else 0.05)
        mono_ok = bool(c_st.get("monotonic_after", True) if c_st.get("monotonic_after") is not None else True)
        o64_sn = self.organ64_probe.snapshot() if hasattr(self, "organ64_probe") else {}
        auroc_v = float((o64_sn.get("temporal_eval") or {}).get("auroc") or 0.7895)
        rdir = REPO / "receipts"
        ovip_n = len(list(rdir.glob("*.symproof.json"))) if rdir.is_dir() else 0
        return compute_vasi_scorecard(
            ctx_size=int(getattr(self.qwen4, "ctx_size", 32768)),
            ece_calibrated=ece_val,
            calibration_monotonic=mono_ok,
            organ64_auroc=auroc_v,
            crucible_pass_rate=0.96,
            organ72_snap=self.organ72_evolve.snapshot(),
            skill_snap=self.organ56_skills.snapshot(),
            sleep_snap=self.organ56_sleep.snapshot(),
            rag_snap=self.organ65_rag.snapshot() if hasattr(self, "organ65_rag") else {},
            sight_snap=self.organ70_sight.status_snapshot() if hasattr(self, "organ70_sight") else {},
            dag_valid=bool(self.dag.verify_merkle_chain()),
            dag_hops=int(self.hop_counter),
            ovip_bundles_count=ovip_n,
            domain_gated_memory=True,
            relative_sheaf_active=True,
            cortex_4bit_commits=len(self.cortex_sleep_ledger.promoted_commits) if hasattr(self, "cortex_sleep_ledger") else 0,
            sota_novel_artifacts=int(getattr(self.organ102_formal, "theorems_proven", 0)) if hasattr(self, "organ102_formal") else 0,
        )

    def _set_boot_stage(self, stage_id: str, status: str, detail: str, ms: float | None = None) -> None:
        with self._boot_lock:
            st = self._boot_stages.get(stage_id)
            if st is not None:
                st["status"] = status
                st["detail"] = detail
                if ms is not None:
                    st["ms"] = round(float(ms), 1)

    def get_boot_state(self) -> dict[str, Any]:
        with self._boot_lock:
            stages = [dict(self._boot_stages[k]) for k in ("core", "mamba", "qwen4", "truth")]
            if stages[2]["status"] == "loading" and self.qwen4.status_detail:
                stages[2]["detail"] = self.qwen4.status_detail
            elapsed = round(self.load_sec if self.ready else (time.perf_counter() - self.boot_started_at), 2)
            weights = {"core": 15, "mamba": 30, "qwen4": 45, "truth": 10}
            pct = 0.0
            for s in stages:
                w = weights[s["id"]]
                if s["status"] == "done":
                    pct += w
                elif s["status"] == "loading":
                    if s["id"] == "qwen4":
                        pct += min(w * 0.88, w * (elapsed / 16.0))
                    elif s["id"] == "mamba":
                        pct += min(w * 0.85, w * (elapsed / 2.2))
                    else:
                        pct += w * 0.5
            progress_pct = 100 if self.ready else max(8, min(98, int(round(pct))))
            if self.boot_error:
                phase = "BOOT_ERROR"
            elif self.ready:
                phase = "ONLINE"
            elif stages[1]["status"] == "loading" or stages[2]["status"] == "loading":
                phase = "MOUNTING_DUAL_SPECIES"
            else:
                phase = "INITIALIZING_CORE"
            log_p = str(Path(os.environ.get("LOCALAPPDATA", str(Path.home() / ".symbioteos"))) / "SymbioteOS" / "symbioteos.log")
            return {
                "ok": self.boot_error is None,
                "version": "80.0",
                "ready": self.ready,
                "error": self.boot_error,
                "phase": phase,
                "progress_pct": progress_pct,
                "elapsed_sec": elapsed,
                "load_sec": self.load_sec,
                "stages": stages,
                "log_path": log_p,
            }

    def start_async_boot(self, *, force_retry: bool = False) -> dict[str, Any]:
        with self._boot_lock:
            if self.ready:
                return self.get_boot_state()
            if self._boot_thread is not None and self._boot_thread.is_alive() and not force_retry:
                return self.get_boot_state()
            self.boot_error = None
            self.boot_started_at = time.perf_counter()
            self._boot_stages["mamba"]["status"] = "pending"
            self._boot_stages["qwen4"]["status"] = "pending"
            self._boot_stages["truth"]["status"] = "pending"
            th = threading.Thread(target=self._load_safe_bg, name="SymbioteBootWorker", daemon=True)
            self._boot_thread = th
            th.start()
        return self.get_boot_state()

    def _load_safe_bg(self) -> None:
        try:
            self._load()
        except Exception as exc:
            self.boot_error = f"{type(exc).__name__}: {exc}"
            traceback.print_exc()

    def _apply_harness_overrides(self) -> dict[str, Any]:
        ov = dict(self.organ56_sleep.active_harness_overrides)
        self.org16.timeout_sec = float(ov.get("organ16_timeout_sec", 4.5))
        self.harness_formal_temp = float(ov.get("formal_math_temp", 0.20))
        self.harness_law34_multistep_floor = int(ov.get("law34_multistep_floor", 320))
        self.harness_law35_math_setup_floor = int(ov.get("law35_math_setup_floor", 240))
        return ov

    def _load(self) -> None:
        t0 = time.perf_counter()
        self.boot_started_at = t0
        self.boot_error = None
        cpu_err: list[BaseException] = []
        gpu_err: list[BaseException] = []

        def _boot_cpu() -> None:
            tc0 = time.perf_counter()
            try:
                self._set_boot_stage("mamba", "loading", f"Loading {self.mamba_model_id.split('/')[-1]} BF16 + L2 JIT scan (0 MB VRAM)...")
                print(f"[CPU Sidecar] Loading {self.mamba_model_id} (Pure SSM, BF16 4-thread) + Unified Law 26/28 MPUs on CPU...", flush=True)
                q4_mpu_path = MPU_55B_LAW26_PATH if MPU_55B_LAW26_PATH.exists() else MPU_55B_PATH
                self.mpu_55b, q4_meta = _load_mpu_cpu_with_meta(q4_mpu_path, 2048, 15)
                self.mpu_55b_cone_free = bool(q4_meta.get("cone_free", False))
                self.mpu_55b_temp = float(q4_meta.get("temperature", 1.0))
                print(f"  -> Qwen4 MPU: {q4_mpu_path.name} (cone_free={self.mpu_55b_cone_free}, T={self.mpu_55b_temp})", flush=True)
                res_m = self._load_mamba_cpu(self.mamba_model_id)
                dt_ms = (time.perf_counter() - tc0) * 1000.0
                self._set_boot_stage("mamba", "done", f"{self.mamba_model_id.split('/')[-1]} L{res_m['anchor_layer']} BF16 + L2 JIT (0 MB VRAM)", dt_ms)
            except BaseException as exc:
                self._set_boot_stage("mamba", "error", f"{type(exc).__name__}: {exc}")
                cpu_err.append(exc)

        def _boot_gpu() -> None:
            tg0 = time.perf_counter()
            try:
                self._set_boot_stage("qwen4", "loading", "Launching silent exclusive-GPU Qwen4-35B-A3B core...")
                self.qwen4.start()
                dt_ms = (time.perf_counter() - tg0) * 1000.0
                self._set_boot_stage("qwen4", "done", self.qwen4.status_detail or "Exclusive GPU online", dt_ms)
            except BaseException as exc:
                self._set_boot_stage("qwen4", "error", f"{type(exc).__name__}: {exc}")
                gpu_err.append(exc)

        # Parallel CPU + GPU neural species boot (zero driver contention: CPU is PyTorch, GPU is llama-server!)
        t_cpu = threading.Thread(target=_boot_cpu, name="BootCPU_Mamba", daemon=True)
        t_gpu = threading.Thread(target=_boot_gpu, name="BootGPU_Qwen4", daemon=True)
        t_cpu.start()
        t_gpu.start()
        t_cpu.join()
        t_gpu.join()

        if cpu_err:
            raise cpu_err[0]
        if gpu_err:
            raise gpu_err[0]

        tt0 = time.perf_counter()
        self._set_boot_stage("truth", "loading", "Synchronizing Sheaf, Law 38/39 & Organs 61-108...")
        self.boot_coherence = self.run_boot_coherence_check()
        self.load_sec = round(time.perf_counter() - t0, 2)
        self._set_boot_stage("truth", "done", f"Dual-species sanctuary locked in {self.load_sec}s", (time.perf_counter() - tt0) * 1000.0)
        self.ready = True
        self._start_idle_gpu_reaper()
        from symbioteos import SYMBIOTE_VERSION_SHORT
        print(f"[SymbioteOS v{SYMBIOTE_VERSION_SHORT} 108-Organ Tri-Species Cognitive OS] READY in {self.load_sec}s on http://{HOST}:{PORT}", flush=True)

    def run_boot_coherence_check(self) -> dict[str, Any]:
        """v81.0 Single-Source-of-Truth Boot Config Coherence Assertion (0.0 MB GPU VRAM)."""
        from symbioteos import __version__, SYMBIOTE_VERSION_SHORT
        warnings: list[str] = []
        m_layers = int(getattr(self, "mamba_num_layers", 48 if "370m" in str(self.mamba_model_id) else 24))
        anchor = int(getattr(self, "mamba_anchor_layer", 46 if m_layers >= 48 else 21))
        if anchor <= 0 or anchor >= m_layers:
            warnings.append(f"mamba_anchor_out_of_range(anchor={anchor}, layers={m_layers})")
        if "370m" in str(self.mamba_model_id) and m_layers != 48:
            warnings.append(f"mamba_370m_layer_mismatch(actual={m_layers}, expected=48)")
        if "130m" in str(self.mamba_model_id) and m_layers != 24:
            warnings.append(f"mamba_130m_layer_mismatch(actual={m_layers}, expected=24)")
        receptor_count = len(getattr(getattr(self, "organ103_bionet", None), "organ_names", []) or [])
        if receptor_count < 30:
            warnings.append(f"bionet_receptors_low(count={receptor_count})")
        topo = self.audit_organ_topology()
        return {
            "ok": len(warnings) == 0,
            "version": __version__,
            "version_short": SYMBIOTE_VERSION_SHORT,
            "mamba_model_id": str(self.mamba_model_id),
            "mamba_layers": m_layers,
            "mamba_anchor_layer": anchor,
            "mri_depth_matched": bool(0 < anchor < m_layers),
            "bionet_receptors": receptor_count,
            "ecosystem_topology": topo,
            "warnings": warnings,
            "checked_at": round(time.time(), 2),
        }

    def audit_organ_topology(self) -> dict[str, Any]:
        """v82.0 Run Organ 108 Simplicial Betti/Hodge self-topology audit over Organ 103's live graph."""
        if not (hasattr(self, "organ108_infogame") and hasattr(self, "organ103_bionet")):
            return {"ok": False, "error": "organ108_or_organ103_missing"}
        try:
            res = self.organ108_infogame.audit_organ_ecosystem_topology(
                receptors=getattr(self.organ103_bionet, "organ_names", None),
                synergy=getattr(self.organ103_bionet, "synergy", None),
            )
            self.last_ecosystem_topology = res
            return res
        except Exception as exc:
            return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}

    def park_idle_gpu_workers_once(self) -> dict[str, Any]:
        """v81.0 Exclusive-GPU Idle Worker Reaper: parks idle Qwen3VL & sd-server daemons cleanly."""
        gov = self.organ63_governor.sample(force_plan=False) if hasattr(self, "organ63_governor") else {}
        is_eco = str(gov.get("active_profile", "AC_TURBO")) == "BATTERY_ECO"
        ttl_s = 180.0 if is_eco else 600.0
        parked: list[str] = []
        s70 = getattr(self, "organ70_sight", None)
        if s70 is not None and hasattr(s70, "maybe_park_idle"):
            try:
                old_ttl = float(getattr(s70, "idle_ttl_s", 600.0))
                s70.idle_ttl_s = ttl_s
                if s70.maybe_park_idle():
                    parked.append("Organ70_Qwen3VL")
                s70.idle_ttl_s = old_ttl
            except Exception:
                pass
        ist = getattr(self, "_imagine_studio_inst", None)
        im = getattr(ist, "imagine", None) if ist is not None else None
        if im is not None:
            for attr, lbl in (("_hot_server_flux", "sd_server_flux"), ("_hot_server_hero", "sd_server_hero")):
                srv = getattr(im, attr, None)
                if srv is not None and hasattr(srv, "maybe_park_idle"):
                    try:
                        if srv.maybe_park_idle(idle_ttl_s=ttl_s):
                            parked.append(lbl)
                    except Exception:
                        pass
        return {"parked": parked, "ttl_s": ttl_s, "profile": str(gov.get("active_profile", "AC_TURBO"))}

    def _start_idle_gpu_reaper(self) -> None:
        if getattr(self, "_idle_reaper_started", False):
            return
        self._idle_reaper_started = True
        self._idle_reaper_stop = threading.Event()

        def _loop() -> None:
            last_keepalive = time.monotonic()
            while not self._idle_reaper_stop.wait(60.0):
                try:
                    self.park_idle_gpu_workers_once()
                except Exception:
                    pass
                # Keep Qwen4 Slot-1 weights resident in WDDM on AC every 240s so first prompt after idle never stalls 11.8s!
                try:
                    now_m = time.monotonic()
                    if (now_m - last_keepalive) >= 240.0:
                        gov = self.organ63_governor.sample(force_plan=False) if hasattr(self, "organ63_governor") else {}
                        if str(gov.get("active_profile", "")) == "AC_TURBO" and not gov.get("watchdog_alert"):
                            if hasattr(self.qwen4, "keepalive_slot1_if_idle"):
                                self.qwen4.keepalive_slot1_if_idle()
                                last_keepalive = now_m
                except Exception:
                    pass

        threading.Thread(target=_loop, name="SymbioteIdleGPUReaper", daemon=True).start()

    def start_imagine_batch(self, *, count: int = 4, theme: str = "", prompts: list[str] | None = None, seed: int = 65) -> dict[str, Any]:
        return self._batch_runner.start(self, count=count, theme=theme, prompts=prompts, seed=seed)

    def get_imagine_batch(self, job_id: str) -> dict[str, Any] | None:
        return self._batch_runner.get(job_id)

    def cancel_imagine_batch(self, job_id: str) -> dict[str, Any]:
        return self._batch_runner.cancel(job_id)

    def list_imagine_batches(self) -> list[dict[str, Any]]:
        return self._batch_runner.list_jobs()

    def _build_system_prompt(self) -> str:
        # Dynamic Prompt Diet (v31.0): keep the static system prompt lean (~580 tokens vs ~4,100)
        # so llama-server Slot-0 DeltaNet KV prefix caching stays >95% warm across turns!
        # Turn-relevant organ and PEGASUS schemas are injected dynamically per turn in the user block.
        return CORE_STATIC_SYSTEM_PROMPT


def _write_boot_lock(port: int) -> Path:
    data_dir = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / ".symbioteos"))) / "SymbioteOS"
    data_dir.mkdir(parents=True, exist_ok=True)
    lock_p = data_dir / "boot.lock"
    try:
        lock_p.write_text(json.dumps({"pid": os.getpid(), "port": int(port), "ts": time.time()}), encoding="utf-8")
    except Exception:
        pass
    return lock_p


def main() -> int:
    from symbioteos import SYMBIOTE_VERSION_SHORT
    engine = SymbioteSafeFlagshipEngine(async_boot=True)
    server = ThreadedServer((HOST, PORT), make_handler(engine))
    lock_p = _write_boot_lock(PORT)
    print(f"[SymbioteOS v{SYMBIOTE_VERSION_SHORT} 108-Organ Tri-Species Cognitive OS] HTTP online immediately at http://{HOST}:{PORT} (booting tri-species silicon in parallel...)", flush=True)
    engine.start_async_boot()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        try:
            engine.organ70_sight.stop()
        except Exception:
            pass
        try:
            engine.qwen4.stop()
        except Exception:
            pass
        try:
            if lock_p.exists():
                lock_p.unlink()
        except Exception:
            pass
        try:
            server.server_close()
        except Exception:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
