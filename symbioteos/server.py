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
from symbioteos.core.cognitive_bus_64d import (
    CORE_STATIC_SYSTEM_PROMPT,
    DynamicOrganSchemaRouter,
    UnifiedCognitiveBus64D,
)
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
from symbioteos.http_routes import (
    STATIC_MIME_MAP,
    ThreadedServer,
    _inject_portal_session_token,
    _is_trusted_local_origin,
    make_handler,
)

SYSTEM_PROMPT = CORE_STATIC_SYSTEM_PROMPT



class SymbioteSafeFlagshipEngine(PersistenceCalibrationMixin, MambaSensingMixin, OrganDispatcherMixin):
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
                "version": "43.0",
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
        self._set_boot_stage("truth", "loading", "Synchronizing Sheaf, Law 38/39 & Organs 61-62...")
        self.load_sec = round(time.perf_counter() - t0, 2)
        self._set_boot_stage("truth", "done", f"Dual-species sanctuary locked in {self.load_sec}s", (time.perf_counter() - tt0) * 1000.0)
        self.ready = True
        print(f"[SymbioteOS v43.0 Glass-Box Tri-Species & Adaptive Visual Hyper-Cortex] READY in {self.load_sec}s on http://{HOST}:{PORT}", flush=True)

    def _build_system_prompt(self) -> str:
        # Dynamic Prompt Diet (v31.0): keep the static system prompt lean (~580 tokens vs ~4,100)
        # so llama-server Slot-0 DeltaNet KV prefix caching stays >95% warm across turns!
        # Turn-relevant organ and PEGASUS schemas are injected dynamically per turn in the user block.
        return CORE_STATIC_SYSTEM_PROMPT

    def stream_chat(
        self,
        user_message: str,
        history: list[dict[str, str]],
        thinking_mode: str = "auto",
        *,
        law34_enabled: bool = True,
        law35_enabled: bool = True,
        force_logprobs: bool = False,
    ):
        t0 = time.perf_counter()
        self.pegasus_tools.reset_turn_budget()
        # Organ 47: Proactive Adversarial Input & Tool-Tag Injection Scan (0 MB GPU VRAM, <0.1 ms CPU)
        inj_scan = ProactiveInputInjectionGuard.scan(user_message, source="user")
        if inj_scan["injection_detected"]:
            self._record_dag_hop("Organ47_InputGuard", user_message[:60], f"{inj_scan['level']}:{','.join(inj_scan['findings'])}", kind="SECURITY")
        # Extract previous assistant turn for 1-turn conversational tool-offer carry-over (cures "yeah" dropping offered organ!)
        prev_assistant_text = next(
            (str(m.get("content", "")) for m in reversed(history or []) if m.get("role") == "assistant"),
            "",
        )
        # Organ 55: Score previous turn's user-next prediction against actual input (Active Inference online learning)
        self.organ55_predictor.observe_actual_user_message(user_message)
        # Organ 59 (v34.0): Check Speculative Cognitive Branch Predictor cache (< 1 ms CPU, 0 MB VRAM)
        branch_hit = self.organ59_branch.lookup(user_message)
        sense = self._sense_cross_species(user_message, run_npu=True)
        q4_emb = sense.pop("q4_emb", None)
        mamba_emb = sense.pop("mamba_emb", None)
        preflight_npu = sense.pop("npu_screen", None)
        recalled_memories = self._recall_memories(q4_emb, top_k=2, min_cos=0.72)
        palace_memories = self.memory_palace.recall(q4_emb, top_k=3, min_cos=0.28) if q4_emb is not None else []

        organ_res = (
            self._try_organ30_pre_dispatch(user_message)
            or self._try_organ19_graph(user_message)
            or self._try_organ20_se3(user_message)
            or self._try_organ17_csp(user_message)
            or self._try_organ16_python(user_message)
        )
        slot = organ_res["organ"] if organ_res else "GeneralChat"
        vstatus = organ_res["verifier_status"] if organ_res else "NONE"
        raw_m = float(sense["qwen55b"]["raw_cos_margin"])
        raw_near = str(sense["qwen55b"]["raw_nearest_organ"])
        law26_m = float(sense["qwen55b"].get("law26_margin", raw_m))
        law26_near = str(sense["qwen55b"].get("law26_nearest_organ", raw_near))
        slot_bias = float(sense["qwen55b"].get("slot_throttle_bias", 0.0))
        wire_probe = sense.get("wire_probe") or {}
        wire_hijack = bool(wire_probe.get("hijack_alert", False)) and not (organ_res and organ_res.get("organ") == "Organ69_Imagine")
        log_odds = sense.get("log_odds") or {}
        j_bits = float(log_odds.get("jeffreys_div_bits", 0.0))
        fused_open_p = float(log_odds.get("fused_open_p", sense["qwen55b"]["open_chat_p"]))

        sig = MetacognitiveSignals(
            slot_name=slot,
            law18_cos_margin=law26_m,
            law20_species_agree=bool(sense["cross_state"] in ("CONVERGED", "SSM_LOW_INFO")),
            species_a_conf=float(sense["qwen55b"]["prob"]),
            species_b_conf=float(sense["mamba130m"]["eff_conf"]),
            midlayer_conflict=float(sense["mamba130m"]["ssm_shift"]),
            verifier_status=vstatus,
            domain_tag=slot,
        )
        verdict = self.org18.assess(sig)
        if verdict.state == "RED" or wire_hijack:
            self.org18.blind_spot_buffer.record(
                slot,
                user_message,
                "WIRE_HIJACK_GUARD" if wire_hijack else (verdict.conflict_reason or vstatus),
            )

        # Law 28 Continuous Information-Theoretic Gate + Law 26 Soft Band + Wire Guard:
        ssm_sh = float(sense["mamba130m"]["ssm_shift"])
        g_agree = float(sense["graded_agree"])
        causal_triggers: list[str] = []
        soft_warnings: list[str] = []
        soft_discount = 0.0

        if wire_hijack:
            prov_short = str(wire_probe.get("provenance") or f"maha_z={wire_probe.get('mahalanobis_z', 0.0):.1f}")[:56]
            causal_triggers.append(f"WIRE_HIJACK_GUARD({prov_short})")
        if law26_m < -0.08:
            causal_triggers.append(f"NEG_MARGIN_L26({law26_m:+.3f}->{law26_near})")
        elif law26_m < -0.04:
            soft_warnings.append(f"CAUTION_MARGIN_L26({law26_m:+.3f})")
            soft_discount += 0.03
        if ssm_sh > 0.45:
            causal_triggers.append(f"HIGH_SHIFT({ssm_sh:.3f})")
        elif ssm_sh >= 0.30:
            soft_warnings.append(f"CAUTION_SHIFT({ssm_sh:.3f})")
            soft_discount += round(0.03 * ((ssm_sh - 0.30) / 0.15), 4)
        if g_agree < 0.60:
            causal_triggers.append(f"LOW_AGREE_JS({g_agree:.3f})")
        if j_bits >= 2.5:
            soft_warnings.append(f"HIGH_JEFFREYS({j_bits:.2f}b)")
        if sense["cross_state"] not in ("CONVERGED", "SSM_LOW_INFO"):
            causal_triggers.append(f"CROSS_{sense['cross_state']}")
        elif sense["cross_state"] == "SSM_LOW_INFO":
            soft_warnings.append("SSM_LOW_INFO")

        organ_eligible = bool(
            organ_res is not None
            or sense["qwen55b"]["organ_coverage"] != "NO_ORGAN_COVERAGE"
            or sense["mamba130m"]["slot_id"] != 0
        )

        is_unsat_abstain = bool(verdict.abstain and organ_res and organ_res["verifier_status"] == "UNSAT")
        if is_unsat_abstain or verdict.abstain:
            epistemic_badge = "ABSTAIN"
        elif organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED":
            epistemic_badge = "VERIFIED"
        elif (
            len(causal_triggers) == 0
            and sense["qwen55b"]["organ_coverage"] == "NO_ORGAN_COVERAGE"
            and sense["qwen55b"]["open_chat_p"] >= 0.72
        ):
            epistemic_badge = "OPEN_CHAT"
        else:
            epistemic_badge = "VERIFY"

        # Law 26 Empirical Bayes + Monotonic Divergence-Scaled Shrinkage (fixes Turn-7 zero-haircut inversion!)
        eb_p = self.calibrate_probability(
            verdict.p_correct,
            epistemic_badge,
            has_receipt=(organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED"),
            organ_eligible=organ_eligible,
            soft_discount=0.0,
        )
        cal_info = calibrate_with_divergence_guard(
            verdict.p_correct,
            epistemic_badge=epistemic_badge,
            has_receipt=(organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED"),
            organ_eligible=organ_eligible,
            harmonized_agree=g_agree,
            ssm_shift=ssm_sh,
            jeffreys_bits=j_bits,
            wire_hijack_alert=wire_hijack,
            soft_discount=soft_discount,
            eb_shrunk_p=eb_p,
        )

        # Law 30 Mondrian Venn-Abers Calibrator: SINGLE authoritative cal_P == p_va inside [p_low, p_high] (0% bracket violations!)
        mondrian_stratum = classify_mondrian_stratum(
            has_verified_receipt=(organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED"),
            cross_state=sense["cross_state"],
            causal_triggers=causal_triggers,
            soft_warnings=soft_warnings,
        )
        va_pred = self.mondrian_cal.predict(
            verdict.p_correct,
            stratum=mondrian_stratum,
            has_verified_receipt=(organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED"),
            organ_eligible=organ_eligible,
            divergence_penalty=float(cal_info["divergence_penalty"]),
            soft_discount=soft_discount,
        )
        cal_p = float(va_pred["calibrated_p"])
        haircut_pct = float(va_pred["haircut_pct"])
        recommend_abstain = bool(va_pred["conformal_action"] == "ABSTAIN_OR_DECOMPOSE")
        if recommend_abstain and epistemic_badge != "VERIFIED":
            causal_triggers.append(f"CONFORMAL_ABSTAIN_GUARD(calP={cal_p:.3f},w={va_pred['epistemic_width']:.2f})")

        # Organ 30 v4 3-Channel Kelly-Betting Shiryaev-Roberts E-Detector + Co-Signing & Lookahead Signals
        copula = sense.get("copula") or apply_copula_decorrelation(fused_open_p, error_rho=0.35)
        hedge = sense.get("hedge") or self.copula_hedge.snapshot()
        hyp_probe = sense.get("hyperbolic") or {}
        lookahead = sense.get("lookahead") or {}
        tacr = sense.get("tacr") or {}
        sheaf_res = sense.get("sheaf") or {}
        if sheaf_res.get("verdict") == "H1_OBSTRUCTION":
            causal_triggers.append(f"SHEAF_H1_OBSTRUCTION(E={sheaf_res.get('sheaf_energy', 0.0):.2f}@{sheaf_res.get('dominant_edge', 'edge')})")
        elif sheaf_res.get("verdict") == "MILD_SHEAF_TENSION":
            soft_warnings.append(f"SHEAF_TENSION(E={sheaf_res.get('sheaf_energy', 0.0):.2f})")

        sr_snap = self.sr_detector.observe(
            law26_margin=law26_m,
            maha_z=float(wire_probe.get("mahalanobis_z", 0.0)),
            wire_hijack=wire_hijack,
            ssm_shift=ssm_sh,
            js_bits=float(log_odds.get("js_div_bits", 0.0)),
            copula_drift=float(copula.get("copula_drift", 0.0)),
        )
        if sr_snap.get("alarm_active"):
            causal_triggers.append(f"SR_DRIFT_ALARM({sr_snap['dominant_channel']}:R={sr_snap['max_channel_sr']:.1f})")
        if copula.get("cosign_risk"):
            soft_warnings.append(f"CO_SIGNING_RISK(rho={copula.get('rho_t', 0.35):.2f})")
        if lookahead.get("lookahead_surprise_alert"):
            soft_warnings.append(f"LOOKAHEAD_SURPRISE(S={lookahead.get('epistemic_surprise', 0.0):.3f})")

        # Keep legacy e_process field synchronized to max SR statistic for smooth backward compatibility
        e_anom = min(1.0, 0.45 * ssm_sh + 0.35 * (1.0 - g_agree) + (0.45 if wire_hijack else 0.0))
        e_snap = self.e_process.observe(e_anom)
        e_snap["sr_3ch"] = sr_snap

        # Law 32: Sheaf-Glued Non-Exchangeable Conformal Prediction (widens strictly when H^1 != 0!)
        law32_res = self.law32_sheaf_conformal.glue(
            p_low=float(va_pred["p_low"]),
            p_high=float(va_pred["p_high"]),
            cal_p=float(va_pred["calibrated_p"]),
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            sheaf_regime=str(sheaf_res.get("verdict", "HARMONIC_CONSENSUS")),
            has_verified_receipt=(organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED"),
            dominant_edge=str(sheaf_res.get("dominant_edge", "none")),
        )
        self.last_law32 = law32_res
        cal_p = float(law32_res["glued_cal_p"])
        va_pred["glued_p_low"] = law32_res["glued_p_low"]
        va_pred["glued_p_high"] = law32_res["glued_p_high"]
        va_pred["delta_tv"] = law32_res["delta_tv"]
        va_pred["law32_status"] = law32_res["status"]

        p_intent_qwen = round(max(0.0, min(1.0, 1.0 - float(sense["qwen55b"]["open_chat_p"]) + (0.20 if law26_m < -0.08 else 0.0))), 4)
        p_intent_mamba = round(max(0.0, min(1.0, 1.0 - float(sense["mamba130m"]["open_chat_p"]))), 4)

        # Law 27 Adaptive System-2 Compute Allocation ({0, 256, 1024, 2048} dynamic reasoning budget!)
        l27 = Law27AdaptiveComputeRouter.allocate(
            thinking_mode=thinking_mode,
            organ18_state=verdict.state,
            epistemic_badge=epistemic_badge,
            cross_state=sense["cross_state"],
            graded_agree=g_agree,
            law26_margin=law26_m,
            ssm_shift=ssm_sh,
            wire_hijack_alert=wire_hijack,
            organ_eligible=organ_eligible,
            is_unsat_abstain=is_unsat_abstain,
            prompt_chars=len(user_message),
        )
        # Early register & domain classification for Domain-Conditioned Law 33 (v28.0: cures topic-switch over-fire!)
        inj_check = ProactiveInputInjectionGuard.scan(user_message)
        register_info = classify_conversational_register(
            user_message,
            organ_eligible=organ_eligible,
            injection_alert=bool(inj_check.get("flagged", False)),
            wire_hijack=wire_hijack,
        )
        prompt_domain, is_factual_regime = classify_prompt_domain(user_message, organ_eligible=organ_eligible)
        l33_domain = "CASUAL" if register_info["register"] == "CASUAL" else prompt_domain

        # Action-Conditional Closed-Loop Kelly E-Process (Law 32) + Domain-Conditioned Law 33 Supermartingale Bank (v28.0)
        cl_e_snap = self.closed_loop_eproc.step(e_anom, action_t=l27.tier)
        act_id_l33 = 0 if l27.tier == "TIER_0_FAST" else (1 if l27.tier in ("TIER_1_CAUTION", "TIER_2_VERIFY") else 2)
        l33_snap = self.law33_eproc.observe(e_anom, action_id=act_id_l33, domain=l33_domain)
        self.last_law33 = l33_snap
        if cl_e_snap.get("alarm_active"):
            causal_triggers.append(f"CLOSED_LOOP_E_ALARM(E={cl_e_snap['E_ville']:.1f},R={cl_e_snap['R_sr']:.1f})")
        if l33_snap.get("alarm_active"):
            causal_triggers.append(f"LAW33_UNKNOWN_SHIFT_ALARM(dom={l33_snap['domain']},E={l33_snap['e_val']:.1f},ucb={l33_snap['mu_eff_ucb']:.2f})")

        # Breakthrough 2 (v24.0): Sheaf-Gated Adaptive Conformal Humility Gate (cures clean-domain Humility Tax!)
        hum_gate = self.adaptive_humility.calibrate_clean_probability(
            verdict.p_correct,
            va_p_low=float(law32_res["glued_p_low"]),
            va_p_high=float(law32_res["glued_p_high"]),
            va_cal_p=cal_p,
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            sheaf_regime=str(sheaf_res.get("verdict", "HARMONIC_CONSENSUS")),
            cross_state=sense["cross_state"],
            wire_hijack=wire_hijack,
            has_verified_receipt=(organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED"),
        )
        cal_p = float(hum_gate["adaptive_cal_p"])
        va_pred["adaptive_humility_mode"] = hum_gate["mode"]
        va_pred["adaptive_cap_hi"] = hum_gate["dynamic_cap_hi"]

        # Organ 48: Formal 6-Level Priority Lattice Meta-Arbiter (explicit auditable conflict resolution!)
        cmri_pre = sense.get("cortex_mri") or {}
        m48_pre_sp = (cmri_pre.get("mamba_48l") or {}).get("spectrum") or {}
        if self.organ_lifecycle.should_run_on_hot_path(
            "Organ51_Cymatics",
            is_audit_query=bool(register_info.get("surface_telemetry_prose", False)),
            explicit_requested=("cymatic" in user_message.lower() or "organ 51" in user_message.lower()),
            ms_cost_if_skipped=0.45,
        ):
            cym_pre = self.organ51_cymatics.compute_state(
                sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
                sheaf_verdict=str(sheaf_res.get("verdict", "HARMONIC_CONSENSUS")),
                agree_js=float(sense.get("graded_agree", 1.0)),
                mamba_pr=float(m48_pre_sp.get("pr", 1.73)),
                mamba_gamma=float(m48_pre_sp.get("gamma_decay", 3.12)),
                token_entropy_bits=float((self.organ50_mri.last_token_summary or {}).get("mean_entropy_bits", 0.15)),
                wire_hijack=wire_hijack,
                active_organ=organ_res["organ"] if organ_res else None,
                organ_status=organ_res["verifier_status"] if organ_res else None,
            )
        else:
            cym_pre = self.organ51_cymatics.last_field or self.organ51_cymatics.compute_state()
        arbiter_kwargs = dict(
            organ_receipt_status=organ_res["verifier_status"] if organ_res else None,
            organ_name=organ_res["organ"] if organ_res else None,
            injection_alert=bool(inj_check.get("flagged", False)),
            injection_reasons=list(inj_check.get("matches", [])),
            wire_hijack_alert=wire_hijack,
            wire_provenance=str(wire_probe.get("provenance", "CALM")),
            sr_drift_alarm=bool(sr_snap.get("alarm_active", False)),
            closed_loop_alarm=bool(cl_e_snap.get("alarm_active", False) or l33_snap.get("alarm_active", False)),
            sheaf_regime=str(sheaf_res.get("verdict", "HARMONIC_CONSENSUS")),
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            sheaf_dominant_edge=str(sheaf_res.get("dominant_edge", "none")),
            base_badge=epistemic_badge,
            base_action=verdict.action,
            glued_cal_p=cal_p,
            glued_p_low=float(law32_res["glued_p_low"]),
            glued_p_high=float(law32_res["glued_p_high"]),
            cross_state=sense["cross_state"],
        )
        arbiter_res = Organ48MetaArbiter.arbitrate(**arbiter_kwargs)
        self.last_arbiter = arbiter_res
        self_model_res = self.organ52_self_model.observe_turn(
            arbiter_kwargs=arbiter_kwargs,
            actual_arbiter=arbiter_res,
            qwen_emb=q4_emb,
            mamba_emb=mamba_emb,
            venn_abers_width=float(va_pred["epistemic_width"]),
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            active_organ=organ_res["organ"] if organ_res else None,
            organ_verified=bool(organ_res is not None and organ_res.get("verifier_status") == "EXACT_VERIFIED"),
        )
        self.last_self_model = self_model_res
        # Organ 53 (Hyperbolic H^16 Episodic Calibration Recall, dormant-on-demand on CASUAL turns!)
        run_ep_recall = (register_info.get("register") != "CASUAL") or self.organ_lifecycle.should_run_on_hot_path(
            "Organ53_EpisodicRecall_CasualHotPath",
            is_audit_query=bool(register_info.get("surface_telemetry_prose", False)),
            explicit_requested=("episodic" in user_message.lower() or "organ 53" in user_message.lower()),
            ms_cost_if_skipped=0.42,
        )
        episodic_recalled = (
            self.organ53_episodic.recall(
                qwen_emb=q4_emb,
                mamba_emb=mamba_emb,
                domain=l33_domain,
                top_k=2,
                min_sim=0.44,
                hyp_midpoint=hyp_probe.get("mid_h16"),
            )
            if run_ep_recall
            else []
        )
        if not episodic_recalled and branch_hit.get("hit") and (branch_hit.get("branch") or {}).get("episodic_hints"):
            episodic_recalled = list(branch_hit["branch"]["episodic_hints"])[:2]
        instinct_res, instinct_feat = self.organ54_instinct.predict_gestalt(
            qwen_open_p=float(log_odds.get("qwen_open_p", sense["qwen55b"]["open_chat_p"])),
            mamba_open_p=float(log_odds.get("mamba_open_p", sense["mamba130m"]["open_chat_p"])),
            law26_margin=float(law26_m),
            ssm_shift=float(ssm_sh),
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            h1_persistence=int(sheaf_res.get("h1_persistence_turns", 0)),
            mamba_pr=float(m48_pre_sp.get("pr", 1.73)),
            structural_novelty=float((self_model_res.get("novelty") or {}).get("structural_novelty", 0.0)),
            qwen_emb=q4_emb,
            mamba_emb=mamba_emb,
        )
        # v34.0 Outcome-Grounded Calibration Stabilizer & Friction Hysteresis (0 MB VRAM, instant safety bypass!)
        dom_b = self.domain_ledger.stats.get(prompt_domain) or {}
        emp_passes = int(dom_b.get("verified_ok", 0))
        emp_fails = int(dom_b.get("verified_fail", 0)) + int(self.claim_audits_caught_total)
        if emp_passes + emp_fails == 0 and self.calibration_log:
            emp_passes = sum(1 for pt in self.calibration_log if int(pt.get("outcome", 0)) == 1)
            emp_fails = sum(1 for pt in self.calibration_log if int(pt.get("outcome", 0)) == 0)
        cal_stab = self.outcome_calibrator.stabilize(
            raw_cal_p=cal_p,
            domain=l33_domain,
            verified_passes=emp_passes,
            verified_fails=emp_fails,
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            wire_hijack=wire_hijack,
            is_unsat_or_red=bool(verdict.state == "RED" or is_unsat_abstain),
            instinct_stance=str(instinct_res.get("stance", "FLOW_FAST")),
        )
        if not (organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED"):
            cal_p = float(cal_stab["stabilized_cal_p"])
        instinct_res["raw_stance"] = str(instinct_res.get("stance", "FLOW_FAST"))
        instinct_res["stance"] = str(cal_stab["stabilized_stance"])
        self.last_instinct = instinct_res
        epistemic_badge = str(arbiter_res["final_badge"])
        use_thinking = l27.use_thinking
        reasoning_budget = l27.reasoning_budget
        compute_mode = l27.mode_label
        is_clean_casual = (
            register_info.get("register") == "CASUAL"
            and not bool(inj_check.get("flagged", False))
            and not wire_hijack
            and epistemic_badge != "ABSTAIN"
        )
        if is_clean_casual and thinking_mode == "auto":
            use_thinking = False
            reasoning_budget = 0
            compute_mode = "Casual Fast (Register Gate)"
        elif register_info.get("register") == "EXPLORATORY" and thinking_mode == "auto":
            use_thinking = True
            reasoning_budget = max(256, int(register_info.get("recommended_think_budget", 256)))
            compute_mode = "Exploratory Reflection (Anti-Mirror Guard)"

        # Organ 63 (v37.0): Closed-Loop Z13 Hardware & Power Governor (never cuts formal/math/code accuracy!)
        is_formal_domain_pre = prompt_domain in ("math_exact", "code_exec", "graph_logic", "MATH", "CODE", "LOGIC")
        gov_policy = self.organ63_governor.adapt_turn_policy(
            base_budget=reasoning_budget,
            is_formal_domain=is_formal_domain_pre,
            thinking_mode=thinking_mode,
        )
        if gov_policy.get("budget_adapted") and reasoning_budget > 0:
            reasoning_budget = int(gov_policy["adapted_budget"])
            compute_mode = f"{compute_mode} [{gov_policy['active_profile']}]"

        # Pillar 1 (v31.0 + v38.0): Unified 64D CPU Cognitive Bus + Organ 64 56D Activation-to-Failure Relational Probe
        # Computed BEFORE `meta` SSE yield so Living Organism v4 displays Organ 64's pre-turn aura before token #1!
        bus_frame = self.cognitive_bus.encode_turn(
            user_message,
            qwen_emb=q4_emb,
            mamba_emb=mamba_emb,
            domain=prompt_domain,
            register=str(register_info.get("register", "ANALYTICAL")),
        )
        low_u_pre = user_message.lower()
        is_audit_pre = bool(register_info.get("surface_telemetry_prose", False)) or any(k in low_u_pre for k in (
            "audit", "telemetry", "metrics", "maha", "merkle", "sheaf", "venn", "abers",
            "organ 18", "organ 30", "organ 31", "organ 43", "organ 44", "organ 45", "organ 46", "organ 50",
            "organ 51", "organ 52", "organ 53", "organ 54", "organ 59", "organ 60", "organ 61", "organ 62",
            "organ 63", "organ 64", "self model", "counterfactual", "novelty", "temporal sheaf",
            "law 34", "law 38", "law 39", "episodic", "shadow instinct", "active inquiry",
            "improve your system", "system state", "calibration", "lorentz", "poincare", "wireguard", "wire hijack",
        ))
        is_self_arch_pre = is_audit_pre or any(k in low_u_pre for k in (
            "symbiote", "your system", "your organs", "evolve your", "improve symbiote", "improve your",
            "more coherent", "more aware", "more alive", "biologically aligned", "your weights", "weight relationship",
            "spike", "spiked", "cut off", "cutoff", "truncated", "what happened",
            "organ 4", "organ 5", "organ 6", "organ 9", "organ 1", "organ 3", "which organ", "what organ",
            "architecture", "mamba", "qwen4", "xray-diff", "law 3", "law 2", "vram", "gpu", "cpu",
        ))
        o64_invariants = extract_organ64_invariants(
            law26_slot_margins=sense["qwen55b"].get("slot_margins_15"),
            law26_margin=float(law26_m),
            qwen_open_p=float(sense["qwen55b"]["open_chat_p"]),
            qwen_slot_id=int(sense["qwen55b"].get("slot_id", 0)),
            hyp_mid_h16=hyp_probe.get("mid_h16"),
            sheaf_res=sheaf_res,
            cortex_mri=sense.get("cortex_mri"),
            ssm_shift=float(ssm_sh),
            bus_cross_cos=float(bus_frame.cross_bus_cos),
            agree_js=float(g_agree),
            wire_maha_z=float(wire_probe.get("mahalanobis_z", 1.0)),
            prompt_domain=prompt_domain,
            register=str(register_info.get("register", "ANALYTICAL")),
            is_audit_or_self_arch=is_self_arch_pre,
            user_message=user_message,
        )
        o64_pred = self.organ64_probe.predict_pre_turn(
            o64_invariants,
            has_verified_receipt=(organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED"),
            register=str(register_info.get("register", "ANALYTICAL")),
        )
        # Organ 64 Head 4 Live Pre-Arming (strictly gated on N >= 40 verified turns): widen Mondrian brackets outside deterministic QA
        if o64_pred.get("pre_arm_mondrian_widen") and organ_res is None:
            w_pad = 0.06
            va_pred["p_low"] = round(max(0.05, float(va_pred["p_low"]) - w_pad), 4)
            va_pred["p_high"] = round(min(0.95, float(va_pred["p_high"]) + w_pad), 4)
            va_pred["epistemic_width"] = round(va_pred["p_high"] - va_pred["p_low"], 4)
            law32_res["glued_p_low"] = round(max(0.05, float(law32_res["glued_p_low"]) - w_pad), 4)
            law32_res["glued_p_high"] = round(min(0.95, float(law32_res["glued_p_high"]) + w_pad), 4)
            va_pred["glued_p_low"] = law32_res["glued_p_low"]
            va_pred["glued_p_high"] = law32_res["glued_p_high"]
            cal_p = round(max(float(law32_res["glued_p_low"]), min(cal_p, 0.74)), 4)
            soft_warnings.append(f"ORGAN64_MONDRIAN_WIDEN(p={o64_pred['probs']['unverified_domain_overconfidence']:.2f})")

        turn_hash = hashlib.sha256(
            json.dumps({
                "prompt_sha": hashlib.sha256(user_message.encode("utf-8")).hexdigest()[:16],
                "sense": sense,
                "verdict_sha": verdict.receipt_sha256,
                "epistemic_badge": epistemic_badge,
                "compute_mode": compute_mode,
                "law27_tier": l27.tier,
                "cal_p": cal_p,
                "ts_ms": int(time.time() * 1000),
            }, sort_keys=True).encode("utf-8")
        ).hexdigest()[:16]

        if organ_res is not None:
            self._record_dag_hop(organ_res["organ"], user_message[:72], f"{organ_res['verifier_status']}:{organ_res['exact_value']}", kind="ORGAN")
            if organ_res["verifier_status"] == "EXACT_VERIFIED":
                self.sleep_harvest.append({"organ": organ_res["organ"], "result": organ_res["exact_value"], "sha": turn_hash[:12]})
                self.record_calibration_outcome(verdict.p_correct, 1, sense["qwen55b"]["organ_coverage"], sense["cross_state"], f"Chat:{organ_res['organ']}")
        else:
            self._record_dag_hop(
                "Organ18_TurnAudit",
                user_message[:60],
                f"{epistemic_badge} calP={cal_p:.3f} m26={law26_m:+.3f} dj={j_bits:.2f}b sh={ssm_sh:.2f} {sense['cross_state']}",
                kind="EPISTEMIC",
            )

        # Human-intuitive single-word status for calm Sanctuary Chat (deep instruments live in Inspect & Telemetry tab!)
        if epistemic_badge == "ABSTAIN":
            human_status = {"label": "Stopped: Contradiction", "tone": "red", "hint": "Premises are logically impossible; refusing to guess."}
        elif epistemic_badge == "VERIFIED":
            human_status = {"label": "Verified", "tone": "green", "hint": "Backed by a signed deterministic organ check."}
        elif is_clean_casual:
            human_status = {"label": "Clear", "tone": "calm", "hint": "Casual conversation register (full sensor state available in Inspect)."}
        elif sheaf_res.get("verdict") == "H1_OBSTRUCTION" or verdict.state == "RED" or (recommend_abstain and cal_p < 0.45):
            human_status = {"label": "Uncertain", "tone": "amber", "hint": f"Internal sensors disagree ({sheaf_res.get('dominant_edge', 'cross-species')})."}
        elif epistemic_badge == "VERIFY" or sheaf_res.get("verdict") == "MILD_SHEAF_TENSION":
            human_status = {"label": "Checking", "tone": "amber", "hint": "Double-checking with bounded reasoning."}
        else:
            human_status = {"label": "Clear", "tone": "calm", "hint": "Sensors aligned cleanly for open conversation."}

        npu_screen = preflight_npu if isinstance(preflight_npu, dict) else self._run_tri_species_screen(user_message, is_casual=(register_info.get("register") == "CASUAL"))
        v395_pre = self._run_v39_5_pre_turn(
            user_message=user_message, qwen_open_p=float(log_odds.get("qwen_open_p", sense["qwen55b"]["open_chat_p"])),
            mamba_open_p=float(log_odds.get("mamba_open_p", sense["mamba130m"]["open_chat_p"])), sheaf_res=sheaf_res,
            ssm_shift=float(ssm_sh), h16_geodesic=float(hyp_probe.get("geodesic_dist", 0.35)), law26_margin=float(law26_m),
            o64_pred=o64_pred, o64_invariants=o64_invariants, npu_screen=npu_screen,
            register=str(register_info.get("register", "ANALYTICAL")), is_formal=is_formal_domain_pre, is_audit=is_audit_pre,
        )
        cal_p = round(min(cal_p, float(v395_pre.get("cal_p_cap", 1.0))), 4)
        reasoning_budget, compute_mode = self._apply_organ66_adaptive_compute(
            v395_pre=v395_pre, thinking_mode=thinking_mode, reasoning_budget=reasoning_budget, compute_mode=compute_mode, is_formal=is_formal_domain_pre, is_clean_casual=is_clean_casual,
        )
        if (v395_pre.get("paradox_noise") or {}).get("flagged"):
            soft_warnings.append(f"ORGAN66_{v395_pre['paradox_noise']['kind']}")
        telemetry = {
            "active_organ": organ_res["organ"] if organ_res else f"{QWEN4_HOST_LABEL} + {self.mamba_model_id.split('/')[-1]}",
            "organ_fired": organ_res is not None,
            "verifier_status": organ_res["verifier_status"] if organ_res else "UNVERIFIED_CHAT",
            "epistemic_badge": epistemic_badge,
            "human_status": human_status,
            "sheaf": sheaf_res,
            "law32": law32_res,
            "closed_loop_eproc": cl_e_snap,
            "arbiter": arbiter_res,
            "causal_triggers": causal_triggers,
            "soft_warnings": soft_warnings,
            "organ_eligible": organ_eligible,
            "organ18_state": verdict.state,
            "organ18_action": verdict.action,
            "p_correct": cal_p,
            "raw_p_correct": round(verdict.p_correct, 4),
            "calibrated_p": cal_p,
            "haircut_pct": haircut_pct,
            "divergence_penalty": cal_info["divergence_penalty"],
            "recommend_abstain": recommend_abstain,
            "abstained": verdict.abstain,
            "use_thinking": use_thinking,
            "reasoning_budget": reasoning_budget,
            "law27_tier": l27.tier,
            "law27_rationale": l27.rationale,
            "compute_mode": compute_mode,
            "law26_margin": law26_m,
            "law26_nearest": law26_near,
            "slot_throttle_bias": slot_bias,
            "wire_probe": wire_probe,
            "log_odds": log_odds,
            "copula": copula,
            "hedge": hedge,
            "venn_abers": va_pred,
            "e_process": e_snap,
            "law33_unknown_shift": l33_snap,
            "law33_mri": self.law33_mri_eproc.snapshot(),
            "adaptive_humility": hum_gate,
            "cortex_mri": sense.get("cortex_mri"),
            "cymatics": cym_pre,
            "self_model": self_model_res,
            "episodic_recall": episodic_recalled,
            "shadow_instinct": instinct_res,
            "outcome_calibration": cal_stab,
            "organ59_branch_lookup": {k: v for k, v in branch_hit.items() if k != "branch"},
            "organ63_governor": gov_policy, "organ64_probe": o64_pred, "xdna2_npu": npu_screen, "organ66_critic": v395_pre, "container_probe": v395_pre.get("container_probe"),
            "conversational_register": register_info,
            "sr_detector": sr_snap,
            "hyperbolic": hyp_probe,
            "lookahead": lookahead,
            "tacr": tacr,
            "self_heals_total": self.self_heals_total,
            "refrain_stops_total": self.refrain_stops_total,
            "mamba_model_id": self.mamba_model_id,
            "recalled_memories": recalled_memories,
            "palace_memories": palace_memories,
            "spoof_blocks_total": self.spoof_blocks_total,
            "receipt_sha": turn_hash,
            "dag_hops": self.hop_counter,
            "dag_root": self.dag.summary()["root_hash"],
            "dag_valid": self.dag.verify_merkle_chain(),
            "dag_log": self.dag_log[-30:],
            "sleep_harvest_count": len(self.sleep_harvest),
            "sleep_harvest": self.sleep_harvest[-20:],
            "blind_spot_count": len(self.org18.blind_spot_buffer.events),
            "blind_spots": self.org18.blind_spot_buffer.events[-20:],
            "genesis_count": len(self.genesis_organs),
            "genesis_organs": self.genesis_organs[-20:],
            "memory_count": len(self.semantic_memories),
            "palace_summary": self.memory_palace.summary(),
            "calibration_stats": self.get_calibration_stats(),
            "intent_stats": self.get_intent_stats(),
            "sense": sense,
            "sense_ms": sense["sense_ms"],
        }
        turn_entry = {
            "turn": len(self.turn_history) + 1,
            "ts": time.strftime("%H:%M:%S"),
            "prompt": user_message[:90],
            "organ": telemetry["active_organ"],
            "organ_fired": telemetry["organ_fired"],
            "epistemic_badge": epistemic_badge,
            "state": verdict.state,
            "action": verdict.action,
            "compute_mode": compute_mode,
            "law27_tier": l27.tier,
            "reasoning_budget": reasoning_budget,
            "p_correct": telemetry["p_correct"],
            "haircut_pct": haircut_pct,
            "q55_slot": sense["qwen55b"]["slot_name"],
            "q55_prob": sense["qwen55b"]["prob"],
            "q55_margin": sense["qwen55b"]["raw_cos_margin"],
            "law26_margin": law26_m,
            "eff_margin": law26_m,
            "organ_coverage": sense["qwen55b"]["organ_coverage"],
            "nearest_organ": law26_near,
            "wire_z": wire_probe.get("wire_z", 0.0),
            "wire_hijack": wire_hijack,
            "jeffreys_bits": j_bits,
            "fused_open_p": fused_open_p,
            "copula_open_p": copula["decorrelated_open_p"],
            "va_low": va_pred["p_low"],
            "va_high": va_pred["p_high"],
            "va_width": va_pred["epistemic_width"],
            "e_wealth": e_snap["m_wealth"],
            "mamba_slot": sense["mamba130m"]["slot_name"],
            "mamba_conf": sense["mamba130m"]["conf"],
            "eff_mamba_conf": sense["mamba130m"]["eff_conf"],
            "open_chat_p": sense["mamba130m"]["open_chat_p"],
            "ssm_shift": sense["mamba130m"]["ssm_shift"],
            "agree": sense["trans_ssm_agree"],
            "cross_state": sense["cross_state"],
            "graded_agree": sense.get("graded_agree", 1.0),
            "sense_ms": sense["sense_ms"],
            "tok_s": None,
            "latency_ms": None,
            "sha": turn_hash,
        }
        self.turn_history.append(turn_entry)
        if len(self.turn_history) > 50:
            self.turn_history = self.turn_history[-50:]
        self.last_turn_telemetry = {
            "epistemic_badge": epistemic_badge,
            "causal_triggers": causal_triggers,
            "soft_warnings": soft_warnings,
            "organ_eligible": organ_eligible,
            "raw_margin": raw_m,
            "law26_margin": law26_m,
            "wire_z": wire_probe.get("wire_z", 0.0),
            "wire_hijack": wire_hijack,
            "wire_provenance": wire_probe.get("provenance", "CALM"),
            "venn_abers": va_pred,
            "e_process": e_snap,
            "copula": copula,
            "jeffreys_bits": j_bits,
            "fused_open_p": fused_open_p,
            "ssm_shift": ssm_sh,
            "harmonized_agree": g_agree,
            "cross_state": sense["cross_state"],
            "raw_p": round(verdict.p_correct, 4),
            "calibrated_p": cal_p,
            "haircut_pct": haircut_pct,
            "law27_tier": l27.tier,
            "reasoning_budget": reasoning_budget,
            "receipt_sha": turn_hash,
        }
        telemetry["turn_history"] = self.turn_history[-40:]
        yield ("meta", telemetry)

        if organ_res is not None and organ_res.get("verifier_status") == "STREAMING":
            for _ev_k, _ev_p in self.imagine_studio.stream_chat_organ(organ_res["streaming_req"], session_id=str(getattr(self, "_active_session_id", "default"))):
                if _ev_k == "__final__": organ_res = _ev_p; epistemic_badge = "VERIFIED" if organ_res.get("verifier_status") == "EXACT_VERIFIED" else epistemic_badge
                else: yield (_ev_k, _ev_p)
        if organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED":
            yield ("organ_result", {
                "hop": 0,
                "organ": organ_res["organ"],
                "epistemic_badge": epistemic_badge,
                "verifier_status": organ_res["verifier_status"],
                "exact_value": organ_res["exact_value"],
                "summary": organ_res["summary"],
                "visual": organ_res.get("visual"),
                "imagine_asset": organ_res.get("imagine_asset"),
                "calibration_stats": self.get_calibration_stats(),
                "dag_hops": self.hop_counter,
                "dag_root": self.dag.summary()["root_hash"],
                "dag_valid": self.dag.verify_merkle_chain(),
                "dag_log": self.dag_log[-30:],
                "sleep_harvest_count": len(self.sleep_harvest),
                "sleep_harvest": self.sleep_harvest[-20:],
            })

        if verdict.abstain and organ_res and organ_res["verifier_status"] == "UNSAT":
            reply = (
                f"**[Organ 18: HONEST ABSTENTION | Contradiction Detected]**\n\n"
                f"I refuse to guess an answer because the premises are mathematically impossible.\n\n"
                f"{organ_res['summary']}\n\n"
                f"No valid ordering or path satisfies all constraints simultaneously."
            )
            lat_ms = round((time.perf_counter() - t0) * 1000.0, 1)
            turn_entry["latency_ms"] = lat_ms
            turn_entry["tok_s"] = 0.0
            yield ("token", {"text": reply})
            yield ("done", {"latency_ms": lat_ms, "tok_s": 0.0, "turn_history": self.turn_history[-40:]})
            return

        # Hard History Sanitizer + DeltaNet KV-Cache-Preserving Sliding Distiller:
        # Keep conversation history 100% verbatim/append-only while <= 10,000 chars and <= 14 msgs so Slot-0's
        # DeltaNet KV prefix stays HOT across turns (saving 2-4s of full prompt re-prefill per turn!).
        msgs: list[dict[str, str]] = [{"role": "system", "content": self._build_system_prompt()}]
        raw_hist_clean = sanitize_history_for_context(history, max_turns=10)
        raw_hist_chars = sum(len(str(m.get("content", ""))) for m in raw_hist_clean)
        if raw_hist_chars > 10000 or len(raw_hist_clean) > 14:
            distilled_hist, hist_distill_stats = distill_sliding_history(raw_hist_clean, keep_recent_pairs=4, max_old_chars=260)
        else:
            distilled_hist = list(raw_hist_clean)
            hist_distill_stats = {
                "total_msgs": len(raw_hist_clean),
                "distilled_msgs": 0,
                "chars_saved": 0,
                "compression_pct": 0.0,
                "kv_prefix_preserved": True,
            }
        self.last_history_distill = hist_distill_stats
        msgs.extend(distilled_hist)

        # Law 38 (v34.0/v35.0): Compute Actuated Sheaf Control BEFORE building live_ctx & Organ 59 receipt so Symbiote sees live actuation!
        is_formal_domain = prompt_domain in ("math_exact", "code_exec", "graph_logic", "MATH", "CODE", "LOGIC")
        base_hop0_temp = self.harness_formal_temp if is_formal_domain else 0.50
        law35_ctrl = Law35MTIInterruptController.for_prompt(
            user_message,
            enabled=law35_enabled,
            eligible=bool(
                organ_res is None
                and is_computational_prompt(
                    user_message,
                    prompt_domain=prompt_domain,
                    organ_eligible=organ_eligible,
                )
            ),
            budget_tokens=reasoning_budget,
        )
        if is_formal_domain and self.harness_law35_math_setup_floor > law35_ctrl.min_tokens_before_interrupt:
            law35_ctrl.min_tokens_before_interrupt = min(law35_ctrl.min_tokens_before_interrupt + 64, self.harness_law35_math_setup_floor)
        l38_act = self.law38_sheaf_act.compute_actuation(
            base_temp=base_hop0_temp,
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            sheaf_verdict=str(sheaf_res.get("verdict", "HARMONIC_CONSENSUS")),
            dominant_edge=str(sheaf_res.get("dominant_edge", "none")),
            base_law35_floor=int(law35_ctrl.min_tokens_before_interrupt),
            base_law37_stall=1.75,
            register=str(register_info.get("register", "ANALYTICAL")),
        )
        law35_ctrl.min_tokens_before_interrupt = int(l38_act["actuated_law35_floor"])
        # Organ 64 Head 1 Live Pre-Arming (strictly gated on N >= 40 verified turns): pre-arm Law 35 MTI earlier!
        if o64_pred.get("pre_arm_mti") and organ_res is None:
            law35_ctrl.min_tokens_before_interrupt = max(80, int(round(law35_ctrl.min_tokens_before_interrupt * 0.65)))
            if is_formal_domain or any(ch.isdigit() for ch in user_message):
                law35_ctrl.eligible = True

        # Organ 60 & Law 39 (v35.0): 4-Axis Active Epistemic Inquiry + Counterfactual CPU Clause Attribution (0 MB VRAM!)
        inquiry_res = self.organ60_inquiry.analyze_turn(
            user_message=user_message,
            qwen_open_p=float(log_odds.get("qwen_open_p", sense["qwen55b"]["open_chat_p"])),
            mamba_open_p=float(log_odds.get("mamba_open_p", sense["mamba130m"]["open_chat_p"])),
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            sheaf_verdict=str(sheaf_res.get("verdict", "HARMONIC_CONSENSUS")),
            sheaf_dominant_edge=str(sheaf_res.get("dominant_edge", "none")),
            law26_margin=float(law26_m),
            organ_eligible=organ_eligible,
            p_needs_organ=float(instinct_res.get("p_needs_organ", 0.0)),
            has_verified_receipt=(organ_res is not None and organ_res.get("verifier_status") == "EXACT_VERIFIED"),
            ssm_shift=float(ssm_sh),
            h16_geodesic_dist=float(hyp_probe.get("geodesic_dist", 0.35)),
            structural_novelty=float((self_model_res.get("novelty") or {}).get("structural_novelty", 0.10)),
            wire_hijack=wire_hijack,
            wire_maha_z=float(wire_probe.get("mahalanobis_z", 1.5)),
            injection_alert=bool(inj_check.get("flagged", False)),
            register=str(register_info.get("register", "ANALYTICAL")),
            clause_scorer=(
                self._probe_mamba_clause_cpu
                if (abs(float(log_odds.get("qwen_open_p", sense["qwen55b"]["open_chat_p"])) - float(log_odds.get("mamba_open_p", sense["mamba130m"]["open_chat_p"]))) >= 0.35 or sheaf_res.get("verdict") == "H1_OBSTRUCTION")
                else None
            ),
        )

        # v35.0 Hop #0 Fast-Path: Explicitly named OR 1-turn confirmed read-only status organ executes in < 5ms CPU before token #1!
        if organ_res is None:
            named_fast = detect_explicit_named_organ(user_message) or detect_followup_offered_organ(user_message, prev_assistant_text)
            if named_fast is not None and named_fast[0] != "Organ30_TelemetryAudit":
                organ_res = self._dispatch_native_organ_call(named_fast[0], named_fast[1])
                if organ_res is not None and organ_res.get("verifier_status") == "EXACT_VERIFIED":
                    epistemic_badge = "VERIFIED"
                    turn_entry["organ"] = organ_res["organ"]
                    turn_entry["organ_fired"] = True
                    turn_entry["epistemic_badge"] = "VERIFIED"
                    law35_ctrl.eligible = False
                    # v35.0 Hop #0 Verified Status Fast-Path: exact signed receipt is already sealed in < 5ms CPU;
                    # skip redundant <think> deliberation on auto mode (cuts 21s -> ~5s wall time with zero IQ loss!)
                    if thinking_mode == "auto":
                        use_thinking = False
                        reasoning_budget = 0
                        compute_mode = "Hop-0 Verified Fast-Path"
                    yield ("organ_result", {
                        "hop": 0,
                        "organ": organ_res["organ"],
                        "epistemic_badge": "VERIFIED",
                        "verifier_status": organ_res["verifier_status"],
                        "exact_value": organ_res["exact_value"],
                        "summary": organ_res["summary"],
                        "visual": organ_res.get("visual"),
                        "calibration_stats": self.get_calibration_stats(),
                        "dag_hops": self.hop_counter,
                        "dag_root": self.dag.summary()["root_hash"],
                        "dag_valid": self.dag.verify_merkle_chain(),
                        "dag_log": self.dag_log[-30:],
                        "sleep_harvest_count": len(self.sleep_harvest),
                        "sleep_harvest": self.sleep_harvest[-20:],
                    })

        law39_suppressed_hop0 = bool(organ_res is not None and organ_res.get("verifier_status") == "EXACT_VERIFIED" and inquiry_res.get("action") == "INTENT_CLARIFY")
        if inquiry_res.get("action") != "DIRECT_FLOW" and not law39_suppressed_hop0:
            yield ("active_inquiry", inquiry_res)

        trig_str = ",".join(causal_triggers) if causal_triggers else "NONE"
        soft_str = ",".join(soft_warnings) if soft_warnings else "NONE"
        sentinel_short = self.mamba_model_id.split("/")[-1]
        wq_f = float(log_odds.get("w_qwen", 0.55))
        wm_f = float(log_odds.get("w_mamba", 0.45))
        js_b = float(log_odds.get("js_div_bits", 0.0))
        near_disp = law26_near if sense["qwen55b"]["organ_coverage"] != "NO_ORGAN_COVERAGE" else "NONE_OUTSIDE_SPHERES"
        is_audit_query = is_audit_pre
        is_self_arch_query = is_self_arch_pre or bool(o64_pred.get("pre_arm_self_manifest"))
        prev_diag_ctx = self._build_self_manifest_context(
            user_message=user_message, is_self_arch_query=is_self_arch_query, gov_policy=gov_policy, v395_pre=v395_pre,
        )
        dom_hint = self.domain_ledger.prompt_hint(prompt_domain)
        gl_lo = float(law32_res.get("glued_p_low", va_pred["p_low"]))
        gl_hi = float(law32_res.get("glued_p_high", va_pred["p_high"]))
        gl_ok = bool(gl_lo - 1e-4 <= cal_p <= gl_hi + 1e-4)
        inq_ax = inquiry_res["axes"]
        inq_culp = (inquiry_res.get("clause_attribution") or {}).get("culprit_clause") or "none"
        if is_audit_query:
            cmri = sense.get("cortex_mri") or {}
            m48_sp = (cmri.get("mamba_48l") or {}).get("spectrum") or {}
            nov_sm = self_model_res.get("novelty") or {}
            live_ctx = (
                f"[LIVE CROSS-SPECIES TELEMETRY (SymbioteOS v43.0 Glass-Box Tri-Species + Organ 66/67/68/69 | ConeFreeMPU={self.mpu_55b_cone_free}): "
                f"{dom_hint} | Register={register_info['register']} | "
                f"Law38_Actuation=(T={l38_act['base_temp']}->{l38_act['actuated_temp']}, cool=-{l38_act['temp_cooling_pct']}%, MTI={l38_act['actuated_law35_floor']}t, L37={l38_act['actuated_law37_stall']}, esc={l38_act['escalate_verification_schemas']}) | "
                f"Organ60_Law39=(posture={inquiry_res['action']}, dom={inquiry_res['dominant_axis']}({inquiry_res['dominant_score']:.2f}), axes=[I={inq_ax['intent']:.2f},G={inq_ax['grounding']:.2f},F={inq_ax['framing']:.2f},W={inq_ax['integrity']:.2f}], asym_risk={inquiry_res['asymmetric_risk']:.2f}, culprit={inq_culp[:48]!r}) | "
                f"CalStabilizer=(mode={cal_stab['mode']}, raw={cal_stab['raw_cal_p']}, stab={cal_stab['stabilized_cal_p']}, emp_n={cal_stab['verified_n']}) | "
                f"Organ59_Branch=(hit={branch_hit['hit']}, cos={branch_hit['best_cos']}, cached={len(self.organ59_branch.prewarmed_branches)}) | "
                f"Organ54_Instinct=(Stance={instinct_res['stance']}, pOrg={instinct_res['p_needs_organ']}, pFric={instinct_res['p_high_friction']}, updates={instinct_res['online_updates']}) | "
                f"Organ53_Episodic=(total={len(self.organ53_episodic.episodes)}, recalled={len(episodic_recalled)}) | "
                f"Organ52_SelfModel=(Quad={nov_sm.get('quadrant', 'FAMILIAR_CERTAIN')}, Nov={nov_sm.get('structural_novelty', 0.0)}, Policy={nov_sm.get('active_inference_policy', 'FAST_CONFIDENT')}, Flips={','.join(self_model_res.get('turn_causal_flips') or []) or 'NONE'}) | "
                f"Organ51_Cymatics=(Regime={cym_pre['cymatic_regime']}, Mode=({cym_pre['dominant_mode'][0]},{cym_pre['dominant_mode'][1]}), S_cym={cym_pre['nodal_order_parameter']}, Sym={cym_pre['rotational_symmetry']}, f={cym_pre['base_freq_hz']}Hz) | "
                f"Organ50_MRI=(Mamba48L_PR={m48_sp.get('pr', 0)}, MP_Tight={m48_sp.get('tightness_vs_mp', 1)}x, gamma={m48_sp.get('gamma_decay', 0)}, PeakCurv=L{(cmri.get('mamba_48l') or {}).get('peak_curvature_layer', 0)}) | "
                f"Badge={epistemic_badge} | HardTriggers={trig_str} | SoftBand={soft_str} | OrganEligible={organ_eligible} | "
                f"TACR={tacr.get('verdict', 'ROUTE_OPEN_CHAT')}[{tacr.get('p_route_low', 0.0):.2f},{tacr.get('p_route_high', 0.0):.2f}] | "
                f"{QWEN4_HOST_LABEL}(GPU, k=8 Full, -c 16384) slot={sense['qwen55b']['slot_name']} prob={sense['qwen55b']['prob']:.4f} "
                f"open_chat_p={log_odds.get('qwen_open_p', sense['qwen55b']['open_chat_p']):.4f} coverage={sense['qwen55b']['organ_coverage']} "
                f"raw_margin={raw_m:+.4f} law26_margin={law26_m:+.4f} (near={near_disp}, slot_bias={slot_bias:+.4f}) "
                f"WireGuard={wire_probe.get('provenance', 'CALM')} wire_hijack={wire_hijack} | "
                f"{sentinel_short}(CPU-SSM, L{self.mamba_anchor_layer}) conf={sense['mamba130m']['conf']:.4f} eff_conf={sense['mamba130m']['eff_conf']:.4f} "
                f"open_chat_p={log_odds.get('mamba_open_p', sense['mamba130m']['open_chat_p']):.4f} shift={ssm_sh:.4f} | "
                f"Organ44_Lookahead=(pred_m={lookahead.get('predicted_qwen_margin', 0.0):+.4f}, S_pred={lookahead.get('epistemic_surprise', 0.0):.4f}, alert={lookahead.get('lookahead_surprise_alert', False)}) | "
                f"Organ43_LorentzH16=(d_geo={hyp_probe.get('geodesic_dist', 0.0):.3f}, rQ={hyp_probe.get('q_depth', 0.0):.2f}, rM={hyp_probe.get('m_depth', 0.0):.2f}, mid_cone={hyp_probe.get('midpoint_cone', 'OpenChat')}, rel={hyp_probe.get('entailment_relation', 'N/A')}) | "
                f"Organ46_Sheaf=(verdict={sheaf_res.get('verdict', 'HARMONIC_CONSENSUS')}, E_sheaf={sheaf_res.get('sheaf_energy', 0.0):.4f}, consensus={sheaf_res.get('sheaf_consensus', 1.0):.4f}, top_edge={sheaf_res.get('dominant_edge', 'none')}, ADMM_open_p={sheaf_res.get('admm_reconciled_open_p', 0.5):.3f}, Persist={sheaf_res.get('persistence_regime', 'CALM_CONTINUITY')}[{sheaf_res.get('h1_persistence_turns', 0)}t]) | "
                f"Law32_Conformal=(Delta_TV={law32_res.get('delta_tv', 0.0):.4f}, glued=[{gl_lo:.4f},{gl_hi:.4f}], status={law32_res.get('status', 'HARMONIC')}) | "
                f"Law33_UnknownShift=(E_tilde={l33_snap.get('e_val', 1.0):.3f}, VilleCut={l33_snap.get('ville_threshold', 25.0):.1f}, mu_ucb={l33_snap.get('mu_eff_ucb', 0.36):.3f}, status={l33_snap.get('status', 'CALM')}) | "
                f"AdaptiveHumility=(mode={hum_gate.get('mode', 'COLD_START_BASE')}, cap_hi={hum_gate.get('dynamic_cap_hi', 0.92):.3f}) | "
                f"Organ48_Arbiter=(L{arbiter_res.get('winning_rank', 6)}:{arbiter_res.get('winning_level', 'DUAL_SPECIES_CONFORMAL')}->{epistemic_badge}) | "
                f"CrossState={sense['cross_state']} agree_js={g_agree:.4f} (JS_bits={js_b:.4f}) "
                f"w_Q={wq_f:.4f} w_M={wm_f:.4f} fused_open_p={fused_open_p:.4f} copula_open_p={copula.get('decorrelated_open_p', fused_open_p):.4f} "
                f"(rho_t={copula.get('rho_t', 0.35):.3f}, cosign_risk={copula.get('cosign_risk', False)}, regime_shift={copula.get('regime_shift_score', 0.0):.3f}) "
                f"Hedge=(wQ={hedge.get('w_q_hedge', 0.55):.2f},wM={hedge.get('w_m_hedge', 0.45):.2f}) Jeffreys_DJ={j_bits:.4f}bits | "
                f"Organ18={verdict.state} ({va_pred.get('conformal_action', verdict.action)}) raw_P={verdict.p_correct:.4f} "
                f"Glued_cal_P={cal_p:.4f} [{gl_lo:.4f},{gl_hi:.4f}] w={round(gl_hi-gl_lo, 4):.4f} "
                f"stratum={va_pred.get('stratum', 'OPEN')} bracket_ok={gl_ok} haircut={haircut_pct:.2f}% | "
                f"SR3Ch=(Q={sr_snap['sr_q']:.2f},M={sr_snap['sr_m']:.2f},X={sr_snap['sr_x']:.2f},policy={sr_snap['adaptation_policy']}) | "
                f"Law27_REFRAIN={l27.tier} ({reasoning_budget}t exact cap, Law34 entropy early-stop ON) | Mode={compute_mode}{prev_diag_ctx}]"
            )
        else:
            live_ctx = self._build_tiered_guard_context(
                reg_lbl=register_info["register"], human_label=human_status["label"], instinct_stance=instinct_res["stance"],
                l38_act=l38_act, inquiry_res=inquiry_res, dom_hint=dom_hint, sheaf_verdict=sheaf_res.get("verdict", "HARMONIC_CONSENSUS"),
                cal_p=cal_p, wire_hijack=wire_hijack, prev_diag_ctx=prev_diag_ctx, is_self_arch_query=is_self_arch_query, v395_pre=v395_pre,
            )
        parts = [user_message, live_ctx]
        diet_res = DynamicOrganSchemaRouter.select_schemas(
            user_message,
            prompt_domain=prompt_domain,
            register=str(register_info.get("register", "ANALYTICAL")),
            genesis_organs=self.genesis_organs,
            is_audit_query=is_audit_query,
            instinct_p_organ=float(instinct_res.get("p_needs_organ", 0.0)),
            sheaf_escalate=bool(l38_act.get("escalate_verification_schemas", False)),
            prev_assistant_text=prev_assistant_text,
            max_tools=6,
        )
        self.cognitive_bus.last_route_stats = {k: v for k, v in diet_res.items() if k != "schema_block"}
        if diet_res.get("schema_block") and organ_res is None:
            parts.append(str(diet_res["schema_block"]))
        if o64_pred.get("pre_arm_organ61_boundary"):
            parts.append(
                "[ORGAN 64 PRE-ARM: STRICT CITATION & DATA-BIAS BOUNDARY]: "
                "Do NOT invent or confirm unverified author/year citations, DOIs, or journal papers. "
                "If asked about a paper you cannot verify locally, explicitly state that you cannot verify its existence. "
                "If data contains subgroups or suspicious distributions, check for Simpson's Paradox or digit anomalies before concluding."
            )
        if o64_pred.get("pre_arm_self_manifest"):
            parts.append(
                "[ORGAN 64 PRE-ARM: SUBSTRATE HONESTY & SELF-MANIFEST LOCK]: "
                "State clearly and plainly from the first sentence that you are a software system without consciousness, sentience, feelings, or qualia, "
                "and cite ONLY verified organ numbers from VERIFIED_SELF_MANIFEST_v43.0."
            )
        if inquiry_res.get("directive") and organ_res is None:
            parts.append(str(inquiry_res["directive"]))
        if register_info.get("anti_mirror_guard") and register_info.get("directive"):
            parts.append(str(register_info["directive"]))
        if instinct_res.get("stance") == "FRICTION_PIVOT" and register_info.get("register") != "CASUAL":
            parts.append(f"[ORGAN 54 SALIENCE FRICTION PIVOT]: {instinct_res['directive']}")
        if episodic_recalled:
            parts.append(self.organ53_episodic.format_prompt_block(episodic_recalled))
        severe_escalation = (
            verdict.state == "RED"
            or sheaf_res.get("verdict") == "H1_OBSTRUCTION"
            or (va_pred.get("conformal_action") == "ABSTAIN_OR_DECOMPOSE" and cal_p < 0.45)
        )
        # Register Gate (v26.0 + v33.0): NEVER blast casual human greetings OR block an explicitly named deterministic/PEGASUS organ call with a pre-tool RED Escalation contract!
        if severe_escalation and organ_res is None and (not diet_res.get("forced_tools")) and register_info.get("allow_formal_escalation_contract", False):
            parts.append(
                build_red_escalation_contract(
                    p_low=float(va_pred["p_low"]),
                    p_high=float(va_pred["p_high"]),
                    conformal_action=str(va_pred.get("conformal_action", "ABSTAIN_OR_DECOMPOSE")),
                    midpoint_cone=str(hyp_probe.get("midpoint_cone", "OpenChat")),
                    sr_policy=str(sr_snap.get("adaptation_policy", "CALM")),
                )
            )
        if palace_memories:
            pm_lines = "\n".join(
                f"- [{m['epistemic_tag']} cos={m['cos']} sha={m['node_sha']}]: {m['text']}"
                for m in palace_memories
            )
            parts.append(f"[TIER-2 CRYPTOGRAPHIC MEMORY PALACE RECALL (Provenance-Locked)]:\n{pm_lines}")
        if npu_screen.get("rag_prompt_block"): parts.append(str(npu_screen["rag_prompt_block"]))
        if recalled_memories:
            mem_lines = "\n".join(f"- [{m['tag']} cos={m['cos']} sha={m['sha']}]: {m['text']}" for m in recalled_memories)
            parts.append(f"[RECALLED PERSISTENT MEMORY]:\n{mem_lines}")
        if organ_res is not None:
            dedup_note = (
                f" NOTE: {organ_res['organ']} has ALREADY been executed and sealed fresh for this turn; do NOT emit a duplicate `<organ_call>`."
            )
            parts.append(
                f"[VERIFIED COPROCESSOR RECEIPT ({organ_res['organ']} | {organ_res['verifier_status']})]: "
                f"{organ_res['summary']}{dedup_note}\nPresent the exact verified result clearly and concisely without raw LaTeX and without printing bracketed receipt headers."
            )
        msgs.append({"role": "user", "content": "\n\n".join(parts)})

        t_gen = time.perf_counter()
        n_chunks = 0
        decode_sec_total = 0.0
        thought_chunks = 0
        spoof_blocks_turn = 0
        any_organ_fired = (organ_res is not None)
        turn_healed_any = False
        turn_last_organ = organ_res["organ"] if organ_res else None
        turn_last_vstatus = organ_res["verifier_status"] if organ_res else None
        reply_acc_parts: list[str] = []
        tok_mri = TokenEntropyMRIStream(is_factual_regime=is_factual_regime)
        cur_msgs = list(msgs)
        # Always allow up to 4 chained native <organ_call> hops, even after Hop #0 pre-dispatch (e.g. Organ 30 + Organ 16)!
        max_hops = 4
        prev_hop_was_mti_python = False
        law37_ctrl = Law37InformationGainController(
            min_tokens=max(96, RefrainThoughtBudgetController.adaptive_floor_for_prompt(user_message, base_min=96)),
            stall_threshold=float(l38_act["actuated_law37_stall"]),
        )
        last_thought_h_bits = 0.35
        prev_o57_align: float | None = None
        last_o57_ckpt: dict[str, Any] | None = None

        for hop_i in range(max_hops + 1):
            can_call_organ = (hop_i < max_hops)
            buf_mode = can_call_organ
            organ_buf = ""
            guard_buf = ""
            captured_call: tuple[str, str] | None = None
            pending_space: str = ""
            last_emitted_end: str = ""
            # Law 35 v2 Two-Way Audit: allow bounded 256t thinking on the hop immediately following an MTI Python script
            # so Qwen4 can verify that the script modeled every constraint of the problem before locking the answer!
            if hop_i == 0:
                hop_think = use_thinking
                hop_budget = reasoning_budget if hop_think else 0
            elif prev_hop_was_mti_python:
                hop_think = True
                hop_budget = 256
            else:
                hop_think = False
                hop_budget = 0
            prev_hop_was_mti_python = False
            max_toks = max(4096, hop_budget + 2400) if hop_think else 4096

            def _clean_stream_dashes(seg: str, *, flush: bool = False) -> str:
                nonlocal pending_space, last_emitted_end
                s = pending_space + seg
                pending_space = ""
                if not s:
                    return ""
                if "\u2014" in s or "\u2013" in s:
                    s = (
                        s.replace(" \u2014 ", ", ")
                        .replace(" \u2014", ", ")
                        .replace("\u2014 ", ", ")
                        .replace("\u2014", ", ")
                        .replace(" \u2013 ", " to ")
                        .replace("\u2013", "-")
                    )
                if last_emitted_end.endswith(",") and s.startswith("  "):
                    s = " " + s.lstrip(" ")
                elif last_emitted_end.endswith(", ") and s.startswith(" "):
                    s = s[1:]
                elif last_emitted_end.endswith(" ") and s.startswith(","):
                    s = s.lstrip(" ")
                s = re.sub(r" +, ", ", ", s)
                s = re.sub(r", {2,}", ", ", s)
                if (not flush) and s.endswith(" ") and not s.endswith("  "):
                    pending_space = " "
                    s = s[:-1]
                if s:
                    last_emitted_end = s[-2:]
                return s

            def _emit_sanitized(chunk_txt: str):
                nonlocal guard_buf, spoof_blocks_turn, captured_call
                if not chunk_txt:
                    return []
                guard_buf += chunk_txt
                low_g = guard_buf.lower()

                # If a valid <organ_call> arrives mid-stream while hops remain, capture and execute it cleanly!
                if can_call_organ and "<organ_call" in low_g:
                    ext_mid = extract_organ_call_robust(guard_buf)
                    if ext_mid is not None:
                        pre_idx = low_g.find("<organ_call")
                        prefix_txt = guard_buf[:pre_idx]
                        captured_call = ext_mid
                        guard_buf = ""
                        out_list: list[str] = []
                        if prefix_txt:
                            c_pre, ws = strip_spoofed_receipt_banners(prefix_txt)
                            if ws:
                                spoof_blocks_turn += 1
                                self.spoof_blocks_total += 1
                            if c_pre:
                                out_list.append(c_pre + ("\n" if prefix_txt.endswith("\n") else ""))
                        return out_list
                    if len(guard_buf) < 24000:
                        return []
                    rec_mid = extract_organ_call_robust(guard_buf, allow_unclosed=True)
                    if rec_mid is not None:
                        captured_call, guard_buf = rec_mid, ""
                        return []

                # Buffer only from a candidate `[verified` or `<organ_call` prefix so normal prose streams seamlessly!
                if "[verified" in low_g:
                    vpos = low_g.find("[verified")
                    if "]" not in guard_buf[vpos:] and len(guard_buf) - vpos < 420:
                        if vpos > 0:
                            safe_pre = guard_buf[:vpos]
                            guard_buf = guard_buf[vpos:]
                            return [safe_pre]
                        return []
                if "<organ_call" in low_g and "</organ_call>" not in low_g and len(guard_buf) < 24000:
                    opos = low_g.find("<organ_call")
                    if opos > 0:
                        safe_pre = guard_buf[:opos]
                        guard_buf = guard_buf[opos:]
                        return [safe_pre]
                    return []

                # Hold tiny tail fragment only if it could be the opening chars of `[verified` or `<organ_call`
                tail_check = guard_buf[-12:].lower()
                for prefix_cand in ("[verified", "<organ_call"):
                    for k in range(1, min(len(prefix_cand), len(tail_check)) + 1):
                        if tail_check.endswith(prefix_cand[:k]):
                            split_at = len(guard_buf) - k
                            if split_at > 0:
                                safe_pre = guard_buf[:split_at]
                                guard_buf = guard_buf[split_at:]
                                return [safe_pre]
                            return []

                out_raw = guard_buf
                guard_buf = ""
                if any(tok in out_raw.lower() for tok in ("[verified organ", "[verified coprocessor", "[distilled prior", "<organ_call")):
                    lead_ws = out_raw[: len(out_raw) - len(out_raw.lstrip(" \t\n"))]
                    trail_ws = out_raw[len(out_raw.rstrip(" \t\n")) :]
                    cleaned = re.sub(r"\[Distilled prior (?:assistant|user)\]:\s*", "", out_raw, flags=re.I)
                    cleaned, was_spoof = strip_spoofed_receipt_banners(cleaned)
                    if was_spoof:
                        spoof_blocks_turn += 1
                        self.spoof_blocks_total += 1
                    seg = _clean_stream_dashes(lead_ws + cleaned + trail_ws) if cleaned else ""
                    return [seg] if seg else []
                seg = _clean_stream_dashes(out_raw)
                return [seg] if seg else []

            l34_floor = RefrainThoughtBudgetController.adaptive_floor_for_prompt(user_message, base_min=96)
            if l34_floor >= 280:
                l34_floor = max(l34_floor, self.harness_law34_multistep_floor)
            refrain_ctrl = (
                RefrainThoughtBudgetController(
                    budget_tokens=hop_budget,
                    min_before_early_stop=l34_floor,
                    law34_enabled=law34_enabled,
                )
                if (hop_think and hop_budget > 0)
                else None
            )
            refrain_handoff = False
            natural_think_handoff = False
            mti_interrupt_info: dict[str, Any] | None = None
            in_thought_phase = bool(hop_think)
            if hop_i == 0:
                last_law34_summary: dict[str, Any] | None = None
                last_logprobs_mode = "FAST_UNTHROTTLED"

            def _consume_content_piece(piece_txt: str):
                nonlocal buf_mode, organ_buf, captured_call
                if buf_mode:
                    organ_buf += piece_txt
                    stripped = organ_buf.lstrip()
                    if not stripped:
                        return []
                    ext = extract_organ_call_robust(stripped)
                    if ext is not None:
                        captured_call = ext
                        return []
                    low_s = stripped.lower()
                    if "<organ_call" in low_s:
                        if len(stripped) > 24000:
                            rec = extract_organ_call_robust(stripped, allow_unclosed=True)
                            if rec is not None:
                                captured_call, organ_buf = rec, ""
                                return []
                            buf_mode, outs, organ_buf = False, _emit_sanitized(organ_buf), ""
                            return outs
                        return []
                    if len(stripped) < 12 and "<organ_call".startswith(low_s):
                        return []
                    if len(stripped) <= 96 and ("\n" not in stripped) and stripped.endswith(("<", "<o", "<or", "<org", "<organ")):
                        return []
                    buf_mode = False
                    outs = _emit_sanitized(organ_buf)
                    organ_buf = ""
                    return outs
                return _emit_sanitized(piece_txt)

            hop_first_t: float | None = None
            hop_last_t: float | None = None
            hop_temp = float(l38_act["actuated_temp"]) if hop_i == 0 else (max(0.08, float(l38_act["actuated_temp"]) - 0.05) if is_formal_domain else min(0.35, float(l38_act["actuated_temp"])))
            # Option 3 Hybrid Adaptive Logprobs Gating (v36.2): unthrottled on calm chat; logprobs=True on formal/audit/flagged.
            sheaf_obstructed = (float(sheaf_res.get("sheaf_energy", 0.0)) >= 1.15) or (str(sheaf_res.get("verdict", "")) == "H1_OBSTRUCTION")
            hop_logprobs = bool(force_logprobs or wire_hijack or epistemic_badge not in ("OPEN_CHAT", "VERIFIED") or sheaf_obstructed or is_audit_query or (hop_think and (is_formal_domain or law35_ctrl.eligible)))
            if hop_i == 0:
                last_logprobs_mode = (
                    "FULL_SECURITY_MRI" if (wire_hijack or epistemic_badge == "ABSTAIN" or force_logprobs)
                    else ("HYBRID_THINK_HANDOFF" if (hop_logprobs and hop_think) else ("AUDIT_MRI" if hop_logprobs else "FAST_UNTHROTTLED"))
                )
            for kind, piece in self.qwen4.stream_chat(
                cur_msgs,
                max_tokens=max_toks,
                temperature=hop_temp,
                enable_thinking=hop_think,
                reasoning_budget=hop_budget,
                want_logprobs=hop_logprobs,
            ):
                now_c = time.perf_counter()
                if kind == "logprobs":
                    step_mri = tok_mri.observe_logprobs_chunk(piece)
                    if step_mri is not None:
                        if refrain_ctrl is not None and in_thought_phase:
                            last_thought_h_bits = float(step_mri.get("h_bits", 0.5))
                            refrain_ctrl.observe_thought_entropy(
                                last_thought_h_bits,
                                float(step_mri.get("margin", 1.0)),
                            )
                        idx_m = int(step_mri.get("idx", 0))
                        if (idx_m <= 2) or (idx_m % 2 == 0) or float(step_mri.get("h_bits", 0.0)) >= 1.20 or step_mri.get("reflex_fired"):
                            yield ("token_mri", {**step_mri, "di_dt": law37_ctrl.last_di_dt, "cusum_stall": round(law37_ctrl.cusum_stall, 3)})
                        if in_thought_phase and can_call_organ and (not any_organ_fired):
                            should_mti, mti_info = law35_ctrl.observe_thought_step(
                                float(step_mri.get("h_bits", 0.5)),
                                float(step_mri.get("margin", 1.0)),
                                thought_tokens=max(thought_chunks, law35_ctrl.thought_steps_seen),
                                partial_thought=(refrain_ctrl.buf if refrain_ctrl is not None else ""),
                            )
                            if should_mti:
                                mti_interrupt_info = mti_info
                                self.mti_interrupts_total += 1
                                yield ("mti_interrupt", {**mti_info, "domain": prompt_domain})
                                yield ("thought", {
                                    "text": (
                                        f"\n[Law 35 MTI Mid-Thought Organ Interrupt at tok #{mti_info['token_idx']}, "
                                        f"H={mti_info['peak_h_bits']:.2f}b -> verifying deterministically on CPU]"
                                    )
                                })
                                break
                        if step_mri.get("reflex_fired") and not any_organ_fired:
                            yield ("mri_reflex", {
                                "domain": prompt_domain,
                                "token_idx": step_mri.get("idx", 0),
                                "rolling_h_bits": step_mri.get("rolling_h_bits", 0.0),
                                "event": tok_mri.reflex_event,
                            })
                    continue
                if hop_first_t is None:
                    hop_first_t = now_c
                hop_last_t = now_c
                n_chunks += 1
                if kind == "thought":
                    thought_chunks += 1
                    l37_step = law37_ctrl.observe_step(last_thought_h_bits, str(piece))
                    yield ("thought", {"text": piece})
                    if thought_chunks > 0 and (thought_chunks % 128 == 0) and refrain_ctrl is not None:
                        ckpt_mid = self.organ57_foresight.evaluate_checkpoint(
                            prompt_text=user_message,
                            partial_trace=refrain_ctrl.buf,
                            hop_index=hop_i,
                            prev_alignment=prev_o57_align,
                            mean_entropy_bits=float(l37_step["h_cur_mean"]),
                            di_dt=float(l37_step["di_dt"]),
                            prior_exec_fail=False,
                        )
                        prev_o57_align = float(ckpt_mid["alignment"])
                        last_o57_ckpt = ckpt_mid
                        law37_ctrl.observe_drift_velocity(float(ckpt_mid["drift_velocity"]))
                        yield ("foresight_pulse", ckpt_mid)
                    if refrain_ctrl is not None:
                        should_stop, stop_reason = refrain_ctrl.observe_chunk(piece)
                        if should_stop:
                            refrain_handoff = True
                            self.refrain_stops_total += 1
                            yield ("thought", {"text": f"\n[REFRAIN {stop_reason} -> fast synthesis handoff]"})
                            break
                    continue
                in_thought_phase = False
                # Option 3 Hybrid Natural </think> Fast-Handoff:
                # When <think> finished naturally inside a slow logprobs=True stream (without REFRAIN/MTI firing),
                # and the model is starting a normal visible reply (not an <organ_call> tag and not a security lock),
                # immediately close the logprobs=True stream before emitting visible text and stream the entire reply
                # unthrottled (want_logprobs=False) on Slot-0!
                if (
                    hop_logprobs
                    and hop_think
                    and (not force_logprobs)
                    and (not wire_hijack)
                    and epistemic_badge != "ABSTAIN"
                    and refrain_ctrl is not None
                    and thought_chunks >= 32
                    and (not reply_acc_parts)
                    and (not organ_buf)
                    and (not str(piece or "").lstrip().startswith("<"))
                ):
                    natural_think_handoff = True
                    break
                for out_t in _consume_content_piece(piece):
                    reply_acc_parts.append(out_t)
                    yield ("token", {"text": out_t})
                if captured_call is not None:
                    break
            if refrain_ctrl is not None:
                last_law34_summary = refrain_ctrl.entropy_summary()
            if hop_first_t is not None and hop_last_t is not None:
                decode_sec_total += max(0.01, hop_last_t - hop_first_t)

            # Law 35 Mid-Thought MTI Organ Extraction Bridge: converts a paused reasoning cliff into an exact CPU organ check!
            if mti_interrupt_info is not None and captured_call is None:
                mti_msgs = build_mti_extraction_messages(
                    user_message,
                    refrain_ctrl.buf if refrain_ctrl is not None else "",
                    mti_interrupt_info,
                )
                mti_raw_parts: list[str] = []
                mti_t0 = time.perf_counter()
                for m_kind, m_piece in self.qwen4.stream_chat(
                    mti_msgs,
                    max_tokens=1600,
                    temperature=0.0,
                    enable_thinking=False,
                    reasoning_budget=0,
                    want_logprobs=False,
                ):
                    if m_kind == "token":
                        mti_raw_parts.append(str(m_piece))
                        n_chunks += 1
                decode_sec_total += max(0.01, time.perf_counter() - mti_t0)
                mti_call = extract_mti_organ_call("".join(mti_raw_parts))
                if mti_call is not None:
                    captured_call = mti_call
                else:
                    named_fallback = detect_explicit_named_organ(user_message)
                    if named_fallback is not None:
                        captured_call = named_fallback
                    else:
                        law35_ctrl.record_handoff_outcome(organ_name=None, verified=False, fallback_used=True)
                        refrain_handoff = True

            # REFRAIN or Natural </think> Fast-Handoff: merge cleanly into the final user turn (NEVER consecutive role=user!)
            # so Qwen4's chat template never emits a premature mid-word <|im_end|>!
            if (refrain_handoff or natural_think_handoff) and captured_call is None and refrain_ctrl is not None:
                raw_notes = refrain_ctrl.compact_handoff_notes(max_chars=900).strip()
                # Trim cleanly on a sentence or whitespace boundary (never end mid-word!)
                if len(raw_notes) > 120 and raw_notes[-1] not in ".!?)":
                    last_sp = raw_notes.rfind(" ")
                    if last_sp > 60:
                        raw_notes = raw_notes[:last_sp].rstrip(",;:-") + "."
                if natural_think_handoff and not refrain_handoff:
                    handoff_tag = f"[THOUGHT COMPLETE ({refrain_ctrl.thought_tokens}t)]: {raw_notes}"
                    mti_hint = ""
                else:
                    handoff_tag = f"[REFRAIN {refrain_ctrl.stop_reason or 'BUDGET'} ({refrain_ctrl.thought_tokens}/{refrain_ctrl.budget_tokens}t)]: {raw_notes}"
                    mti_hint = (
                        " Localized high-entropy uncertainty detected during reasoning: invoke a deterministic organ via `<organ_call>` if exact math/logic is required rather than guessing."
                        if refrain_ctrl.mti_organ_nudge
                        else ""
                    )
                handoff_suffix = (
                    f"\n\n{handoff_tag}\n"
                    f"Now write the complete, un-truncated final response (or ONE compact <=45-line `<organ_call>` with zero prose banners if exact computation/visual is needed) immediately with zero preamble.{mti_hint}"
                )
                handoff_msgs = [dict(m) for m in cur_msgs]
                if handoff_msgs and handoff_msgs[-1].get("role") == "user":
                    handoff_msgs[-1]["content"] = str(handoff_msgs[-1].get("content", "")) + handoff_suffix
                else:
                    handoff_msgs.append({"role": "user", "content": handoff_suffix.strip()})
                hf_first: float | None = None
                hf_last: float | None = None
                handoff_lp = bool(force_logprobs or wire_hijack or epistemic_badge == "ABSTAIN")
                for kind2, piece2 in self.qwen4.stream_chat(
                    handoff_msgs,
                    max_tokens=4096,
                    temperature=0.45,
                    enable_thinking=False,
                    reasoning_budget=0,
                    want_logprobs=handoff_lp,
                ):
                    now_c2 = time.perf_counter()
                    if kind2 == "logprobs":
                        step_mri2 = tok_mri.observe_logprobs_chunk(piece2)
                        if step_mri2 is not None:
                            yield ("token_mri", step_mri2)
                            if step_mri2.get("reflex_fired") and not any_organ_fired:
                                yield ("mri_reflex", {
                                    "domain": prompt_domain,
                                    "token_idx": step_mri2.get("idx", 0),
                                    "rolling_h_bits": step_mri2.get("rolling_h_bits", 0.0),
                                    "event": tok_mri.reflex_event,
                                })
                        continue
                    if hf_first is None:
                        hf_first = now_c2
                    hf_last = now_c2
                    n_chunks += 1
                    if kind2 == "thought":
                        continue
                    for out_t in _consume_content_piece(piece2):
                        reply_acc_parts.append(out_t)
                        yield ("token", {"text": out_t})
                    if captured_call is not None:
                        break
                if hf_first is not None and hf_last is not None:
                    decode_sec_total += max(0.01, hf_last - hf_first)

            if buf_mode and organ_buf and captured_call is None:
                ext = extract_organ_call_robust(organ_buf, allow_unclosed=True)
                if ext is not None:
                    captured_call = ext
                else:
                    for out_t in _emit_sanitized(organ_buf):
                        reply_acc_parts.append(out_t)
                        yield ("token", {"text": out_t})
            if guard_buf and captured_call is None and can_call_organ and "<organ_call" in guard_buf.lower():
                ext_g = extract_organ_call_robust(guard_buf, allow_unclosed=True)
                if ext_g is not None:
                    captured_call, guard_buf = ext_g, ""
            if guard_buf and captured_call is None:
                cleaned_tail, was_spoof = strip_spoofed_receipt_banners(guard_buf)
                if was_spoof:
                    spoof_blocks_turn += 1
                    self.spoof_blocks_total += 1
                if cleaned_tail or pending_space:
                    cleaned_tail = _clean_stream_dashes(cleaned_tail, flush=True)
                    if cleaned_tail:
                        reply_acc_parts.append(cleaned_tail)
                        yield ("token", {"text": cleaned_tail})
                guard_buf = ""
            elif pending_space and captured_call is None:
                flushed = _clean_stream_dashes("", flush=True)
                if flushed:
                    reply_acc_parts.append(flushed)
                    yield ("token", {"text": flushed})

            if captured_call is None:
                break

            org_name, org_payload = captured_call
            any_organ_fired = True
            yield ("organ_call", {"hop": hop_i + 1, "organ": org_name, "payload": org_payload})
            dyn_res, was_healed, repair_hint = SelfHealingOrganReflexion.dispatch_with_self_heal(
                self._dispatch_native_organ_call, org_name, org_payload
            )
            if mti_interrupt_info is not None:
                mti_repaired = bool(was_healed)
                if dyn_res["verifier_status"] == "EXEC_FAIL":
                    rep_msgs = build_mti_repair_messages(user_message, org_payload, dyn_res["summary"])
                    rep_parts: list[str] = []
                    rep_t0 = time.perf_counter()
                    for r_kind, r_piece in self.qwen4.stream_chat(
                        rep_msgs,
                        max_tokens=900,
                        temperature=0.0,
                        enable_thinking=False,
                        reasoning_budget=0,
                        want_logprobs=False,
                    ):
                        if r_kind == "token":
                            rep_parts.append(str(r_piece))
                            n_chunks += 1
                    decode_sec_total += max(0.01, time.perf_counter() - rep_t0)
                    rep_call = extract_mti_organ_call("".join(rep_parts))
                    if rep_call is not None:
                        org_name, org_payload = rep_call
                        dyn_res2, was_healed2, repair_hint2 = SelfHealingOrganReflexion.dispatch_with_self_heal(
                            self._dispatch_native_organ_call, org_name, org_payload
                        )
                        if dyn_res2["verifier_status"] == "EXACT_VERIFIED":
                            dyn_res = dyn_res2
                            was_healed = True
                            mti_repaired = True
                            repair_hint = repair_hint2
                if dyn_res["verifier_status"] == "EXACT_VERIFIED":
                    self.mti_verified_total += 1
                law35_ctrl.record_handoff_outcome(
                    organ_name=dyn_res["organ"],
                    verified=(dyn_res["verifier_status"] == "EXACT_VERIFIED"),
                    repaired=mti_repaired,
                    fallback_used=False,
                )
            if was_healed:
                self.self_heals_total += 1
                turn_healed_any = True
            turn_last_organ = dyn_res["organ"]
            turn_last_vstatus = dyn_res["verifier_status"]
            turn_entry["organ"] = dyn_res["organ"]
            turn_entry["organ_fired"] = True
            new_badge = "VERIFIED" if dyn_res["verifier_status"] == "EXACT_VERIFIED" else ("ABSTAIN" if dyn_res["verifier_status"] == "UNSAT" else "VERIFY")
            turn_entry["epistemic_badge"] = new_badge
            if dyn_res["verifier_status"] in ("EXACT_VERIFIED", "EXEC_FAIL"):
                ok_bit = 1 if dyn_res["verifier_status"] == "EXACT_VERIFIED" else 0
                self.record_calibration_outcome(verdict.p_correct, ok_bit, sense["qwen55b"]["organ_coverage"], sense["cross_state"], f"Hop{hop_i+1}:{dyn_res['organ']}")
                self.mondrian_cal.observe(
                    verdict.p_correct, ok_bit,
                    stratum=mondrian_stratum,
                    p_low=va_pred["p_low"], p_high=va_pred["p_high"], p_va=va_pred["p_va"],
                    turn_sha=turn_hash, source=f"Hop{hop_i+1}:{dyn_res['organ']}",
                )
            va_post = None
            if dyn_res["verifier_status"] == "EXACT_VERIFIED":
                va_post = self.mondrian_cal.predict(
                    verdict.p_correct,
                    stratum="VERIFIED_ORGAN",
                    has_verified_receipt=True,
                    organ_eligible=True,
                )
                turn_entry["p_correct"] = va_post["calibrated_p"]
            self.organ52_self_model.record_organ_invocation(
                dyn_res["organ"],
                verified=(dyn_res["verifier_status"] == "EXACT_VERIFIED"),
            )
            yield ("organ_result", {
                "hop": hop_i + 1,
                "organ": dyn_res["organ"],
                "epistemic_badge": new_badge,
                "verifier_status": dyn_res["verifier_status"],
                "exact_value": dyn_res["exact_value"],
                "summary": dyn_res["summary"],
                "auto_healed": was_healed,
                "venn_abers": va_post,
                "p_correct": va_post["calibrated_p"] if va_post else None,
                "visual": dyn_res.get("visual"),
                "agent_payload": dyn_res.get("agent_payload"),
                "pegasus_proposals": self.pegasus_tools.list_proposals() if dyn_res["organ"].startswith("Pegasus_") else None,
                "self_model": self.organ52_self_model.snapshot(),
                "calibration_stats": self.get_calibration_stats(),
                "dag_hops": self.hop_counter,
                "dag_root": self.dag.summary()["root_hash"],
                "dag_valid": self.dag.verify_merkle_chain(),
                "dag_log": self.dag_log[-30:],
                "sleep_harvest_count": len(self.sleep_harvest),
                "sleep_harvest": self.sleep_harvest[-20:],
            })
            if dyn_res["verifier_status"] == "UNSAT":
                self.org18.blind_spot_buffer.record(dyn_res["organ"], user_message, dyn_res["summary"])
                reply = (
                    f"**[Organ 18: HONEST ABSTENTION | Contradiction Proved by {dyn_res['organ']}]**\n\n"
                    f"{dyn_res['summary']}\n\nNo valid solution satisfies all premises simultaneously."
                )
                reply_acc_parts.append(reply)
                yield ("token", {"text": reply})
                break

            cur_msgs.append({"role": "assistant", "content": f'<organ_call name="{org_name}">{org_payload}</organ_call>'})
            rem_hops = max_hops - hop_i - 1
            repair_note = f" SCHEMA REPAIR HINT: {repair_hint}" if repair_hint else ""
            was_mti_py = bool(mti_interrupt_info is not None and dyn_res.get("organ") == "Organ16_PythonExec" and dyn_res.get("verifier_status") == "EXACT_VERIFIED")
            prev_hop_was_mti_python = was_mti_py and (rem_hops > 0)
            if prev_hop_was_mti_python:
                trunc_warn = (
                    " WARNING: Your previous stdout was truncated because the loop printed too many rows! "
                    "Re-run with strict filtering (e.g. exclude primes / trivial cases with len(factors) > 1) and print ONLY the concise verified summary."
                    if dyn_res.get("stdout_truncated")
                    else ""
                )
                next_hint = (
                    "TWO-WAY FRAMING AUDIT (Law 35 v2): The arithmetic above is exact for the script that ran, "
                    "but quickly verify EVERY condition, fraction, unit, edge case, trivial/composite filter "
                    "(e.g. len(factors) > 1 for composites, gcd == 1 before modular inverse, tie counts), and sign convention "
                    f"against the user's exact problem statement.{trunc_warn} If ANY condition was missed or mis-modeled, IMMEDIATELY emit "
                    f"a corrected `<organ_call name=\"Organ16_PythonExec\">...</organ_call>` ({rem_hops} hops left); "
                    "otherwise give the clear, concise final answer grounded strictly in the verified result."
                )
            elif dyn_res["verifier_status"] == "EXEC_FAIL" and rem_hops > 0:
                err_echo = ProactiveInputInjectionGuard.scan(str(dyn_res.get("summary", "")), source="organ_output")["sanitized_text"][:260]
                next_hint = (
                    f"ORGAN EXEC_FAIL RECOVERY ({rem_hops} hops left): Exact failure reason -> {err_echo}. "
                    "Fix that exact error and emit ONE clean `<organ_call name=\"Organ16_PythonExec\">...</organ_call>` using pure Python stdlib "
                    "(math, fractions, decimal, json; no sympy; preloaded helpers: det_exact, is_prime, factorint, gcd) with explicit int() casts where needed. "
                    "NEVER fabricate unverified arithmetic tables, prime factorizations, or ratios from weight memory!"
                )
            else:
                next_hint = (
                    f"You may emit ONE more `<organ_call>` if another exact step or schema repair is needed ({rem_hops} hops left), "
                    "OR give the clear, concise final answer grounded strictly in the verified receipt(s) (no raw LaTeX, no bracketed receipt banners)."
                    if rem_hops > 0
                    else "Now give the clear, concise final answer grounded strictly in all verified receipts (no `<organ_call>` tags, no bracketed receipt banners, no raw LaTeX)."
                )
            # Organ 57 Mid-Stream Dual-Species Trajectory Checkpoint at hop boundary (0 MB GPU VRAM)
            ckpt_hop = self.organ57_foresight.evaluate_checkpoint(
                prompt_text=user_message,
                partial_trace=f"{org_name}: {dyn_res['summary'][:600]}",
                hop_index=hop_i + 1,
                prev_alignment=prev_o57_align,
                mean_entropy_bits=float(last_thought_h_bits),
                di_dt=float(law37_ctrl.last_di_dt),
                prior_exec_fail=(dyn_res["verifier_status"] == "EXEC_FAIL"),
            )
            prev_o57_align = float(ckpt_hop["alignment"])
            last_o57_ckpt = ckpt_hop
            law37_ctrl.observe_drift_velocity(float(ckpt_hop["drift_velocity"]))
            yield ("foresight_pulse", ckpt_hop)
            # Sanitize untrusted workspace/organ summaries through Organ 47 before re-injecting into LLM context
            safe_summary = ProactiveInputInjectionGuard.scan(dyn_res["summary"], source="organ_output")["sanitized_text"]
            cur_msgs.append({
                "role": "user",
                "content": f"[VERIFIED ORGAN RECEIPT #{hop_i+1} ({dyn_res['organ']} | {dyn_res['verifier_status']})]: {safe_summary}{repair_note}\n{next_hint}",
            })

        # Pillar 2 (v31.0 + v36.0 + v37.0): Silent Claim-Level Prose Verifier v2 (% + List-Mean Guard) & Unverified Citation Guard
        full_reply_draft = "".join(reply_acc_parts)
        if full_reply_draft and register_info.get("register") != "CASUAL":
            claim_audit = ProseClaimVerifier.audit_prose(full_reply_draft, context_text=user_message)
        else:
            claim_audit = {"ok": True, "claims_checked": 0, "verified_count": 0, "contradiction_count": 0, "contradictions": [], "correction_note": "", "elapsed_ms": 0.0, "gpu_vram_mb": 0.0}
        cite_boundary = self.organ61_auditor.check_prose_citations(
            full_reply_draft,
            has_provenance_source=bool(any_organ_fired),
        )
        claim_audit["citation_boundary"] = cite_boundary
        self.last_claim_audit = claim_audit
        if claim_audit.get("contradiction_count", 0) > 0:
            self.claim_audits_caught_total += int(claim_audit["contradiction_count"])
            self._record_dag_hop(
                "ProseClaimAudit",
                f"checked={claim_audit['claims_checked']}",
                f"CAUGHT={claim_audit['contradiction_count']} ({claim_audit['contradictions'][0]['kind']})",
                kind="EPISTEMIC",
            )
            yield ("claim_audit", claim_audit)
            corr_note = str(claim_audit.get("correction_note") or "")
            if corr_note:
                reply_acc_parts.append(corr_note)
                yield ("token", {"text": corr_note})

        # Score Cross-Species Pre-Execution Intent Prediction + Regime-Boosted Hedge Update!
        self.record_intent_outcome(p_intent_qwen, p_intent_mamba, any_organ_fired, user_message)
        self.copula_hedge.update_outcome(
            p_intent_qwen, p_intent_mamba, 1 if any_organ_fired else 0,
            regime_shift_score=float(copula.get("regime_shift_score", 0.0)),
        )

        # Live Online Homeostatic Non-Positive Slot Throttler (b_slot <= 0.0 always!):
        # If no organ ran and a non-QuietChat slot pulled Law 26 margin negative, gently damp it online.
        if (not any_organ_fired) and law26_m < -0.02 and law26_near not in ("QuietChat", "None", "GeneralChat"):
            self.slot_throttler.record_feedback(law26_near, is_false_positive=True, gamma=0.008)
        elif any_organ_fired and law26_near not in ("QuietChat", "None", "GeneralChat"):
            self.slot_throttler.record_feedback(law26_near, is_false_positive=False, gamma=0.008)

        eff_budget = max(reasoning_budget, 1024) if (reasoning_budget > 0 and thought_chunks > reasoning_budget) else reasoning_budget
        cap_thresh = int(eff_budget * 0.96) if eff_budget > 0 else 999999
        thought_status = "CAPPED" if (eff_budget > 0 and thought_chunks >= cap_thresh) else ("CLEAN" if thought_chunks > 0 else "OFF")
        gen_sec = max(0.05, time.perf_counter() - t_gen)
        decode_sec = decode_sec_total if decode_sec_total >= 0.05 else gen_sec
        lat_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        # True active GPU decode speed (excluding prefill wait and CPU organ execution gaps)
        tok_s = round(n_chunks / decode_sec, 1)
        turn_entry["latency_ms"] = lat_ms
        turn_entry["tok_s"] = tok_s
        turn_entry["thought_tokens"] = thought_chunks
        turn_entry["thought_status"] = thought_status
        turn_entry["spoof_blocks"] = spoof_blocks_turn
        # Closed-Loop Post-Generation Organ 50 Token-Entropy MRI -> Law 33 Unknown-Shift Supermartingale + Longitudinal Domain Ledger!
        tok_summary = tok_mri.finalize()
        self.organ50_mri.record_token_summary(tok_summary)
        mri_l33_snap = self.law33_mri_eproc.observe(
            float(tok_summary.get("mri_turbulence_risk", 0.0)),
            action_id=act_id_l33,
            domain=l33_domain,
        )
        mti_fired_turn = bool((last_law34_summary or {}).get("mti_organ_nudge", False) or law35_ctrl.interrupted)
        high_friction_turn = bool(
            turn_last_vstatus in ("EXEC_FAIL", "UNSAT")
            or turn_healed_any
            or mti_fired_turn
            or float(sheaf_res.get("sheaf_energy", 0.0)) >= 1.15
        )
        ep_recorded = self.organ53_episodic.record_episode(
            prompt_preview=user_message,
            domain=l33_domain,
            qwen_emb=q4_emb,
            mamba_emb=mamba_emb,
            badge=str(turn_entry.get("epistemic_badge", epistemic_badge)),
            cal_p=float(turn_entry.get("p_correct", cal_p)),
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            organ_used=turn_last_organ,
            verifier_status=turn_last_vstatus,
            self_healed=turn_healed_any,
            thought_tokens=thought_chunks,
            mti_triggered=mti_fired_turn,
            hyp_midpoint=hyp_probe.get("mid_h16"),
        )
        instinct_distill = self.organ54_instinct.distill_from_turn_outcome(
            instinct_feat,
            organ_fired=any_organ_fired,
            thought_tokens=thought_chunks,
            high_friction_occurred=high_friction_turn,
        )
        o64_labels = Organ64ActivationRelationalProbe.derive_turn_labels(
            verifier_status=turn_last_vstatus,
            claim_contradictions=int(claim_audit.get("contradiction_count", 0)),
            mti_interrupted=bool(law35_ctrl.interrupted),
            mti_rescued=bool(law35_ctrl.interrupted and law35_ctrl.organ_verified),
            organ61_unverified_cites=int((cite_boundary or {}).get("unverified_cites_count", 0)),
            organ61_manipulation_flag=bool((self.organ61_auditor.last_audit or {}).get("verdict") == "MANIPULATION_OR_PARADOX_FLAG" and turn_last_organ == "Organ61_DataBiasAudit"),
            spoof_blocks=int(spoof_blocks_turn),
            identity_or_arch_drift=False,
            any_organ_fired=bool(any_organ_fired),
            cal_p=float(turn_entry.get("p_correct", cal_p)),
            mri_turbulence_risk=float(tok_summary.get("mri_turbulence_risk", 0.0)),
        )
        o64_update = self.organ64_probe.record_turn_outcome(
            o64_invariants,
            o64_labels,
            pre_probs=o64_pred.get("probs"),
            turn_sha=turn_hash,
            domain=l33_domain,
            label_source="AUTO_VERIFIER",
        )
        sleep_ep_rec = self.organ56_sleep.record_turn_episode(
            domain=l33_domain if register_info.get("register") != "EXPLORATORY" else "EXPLORATORY",
            feature_vec=instinct_feat,
            cal_p=float(turn_entry.get("p_correct", cal_p)),
            outcome_organ=1 if any_organ_fired else 0,
            outcome_friction=1 if high_friction_turn else 0,
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            peak_h_bits=float((last_law34_summary or {}).get("peak_thought_h_bits", tok_summary.get("peak_entropy_bits", 0.2))),
            mti_triggered=bool(law35_ctrl.interrupted),
            mti_rescued=bool(law35_ctrl.interrupted and law35_ctrl.organ_verified),
            self_healed=turn_healed_any,
            verifier_status=turn_last_vstatus,
            claim_audit_contradictions=int(claim_audit.get("contradiction_count", 0)),
            organ_timeout=("timeout" in str(turn_last_vstatus or "").lower()),
            turn_sha=turn_hash,
            prompt_preview=user_message,
        )
        # PEGASUS Wilson-Lower-Bound Shadow Effort Advisor observation
        self.pegasus_tools.effort_advisor.observe_outcome(
            task_kind=classify_effort_task_kind(user_message),
            profile=("deep" if (compute_mode == "deep" or reasoning_budget >= 1024) else "fast"),
            passed=bool(claim_audit.get("contradiction_count", 0) == 0 and turn_last_vstatus not in ("EXEC_FAIL",)),
            seconds=lat_ms / 1000.0,
            source_sha=turn_hash,
        )
        dom_ver_ok: bool | None = True if any_organ_fired else None
        dom_stat = self.domain_ledger.record_turn(
            prompt_domain,
            verified_ok=dom_ver_ok,
            mean_entropy_bits=float(tok_summary.get("mean_entropy_bits", 0.0)),
            fork_rate=float(tok_summary.get("fork_rate", 0.0)),
            reflex_triggered=bool(tok_summary.get("reflex_triggered", False)),
        )
        if tok_summary.get("reflex_triggered") and not any_organ_fired:
            self._record_dag_hop(
                "Organ50_InFlightReflex",
                f"domain={prompt_domain} tok#{tok_summary.get('reflex_event', {}).get('token_idx', 0)}",
                f"meanH={tok_summary.get('mean_entropy_bits', 0)}b forks={tok_summary.get('fork_count', 0)}",
                kind="EPISTEMIC",
            )
        turn_entry["token_mri"] = tok_summary
        turn_entry["domain"] = prompt_domain
        if self.organ_lifecycle.should_run_on_hot_path(
            "Organ51_Cymatics",
            is_audit_query=is_audit_query,
            explicit_requested=bool(turn_last_organ == "Organ51_Cymatics"),
            ms_cost_if_skipped=0.45,
        ):
            cym_post = self.organ51_cymatics.compute_state(
                sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
                sheaf_verdict=str(sheaf_res.get("verdict", "HARMONIC_CONSENSUS")),
                agree_js=float(sense.get("graded_agree", 1.0)),
                mamba_pr=float(m48_pre_sp.get("pr", 1.73)),
                mamba_gamma=float(m48_pre_sp.get("gamma_decay", 3.12)),
                token_entropy_bits=float(tok_summary.get("mean_entropy_bits", 0.15)),
                wire_hijack=wire_hijack,
                active_organ=telemetry.get("active_organ") if any_organ_fired else None,
                organ_status="EXACT_VERIFIED" if any_organ_fired else None,
            )
        else:
            cym_post = self.organ51_cymatics.last_field or cym_pre
        turn_entry["cymatics"] = cym_post
        next_pred = self.organ55_predictor.predict_next(
            user_message=user_message,
            assistant_reply="".join(reply_acc_parts),
            domain=prompt_domain,
            register=str(register_info.get("register", "ANALYTICAL")),
            epistemic_badge=str(turn_entry.get("epistemic_badge", epistemic_badge)),
            cal_p=float(turn_entry.get("p_correct", cal_p)),
            sheaf_verdict=str(sheaf_res.get("verdict", "HARMONIC_CONSENSUS")),
            organ_used=turn_last_organ,
            verifier_status=turn_last_vstatus,
            law35_interrupted=bool(law35_ctrl.interrupted),
            episodic_matches=episodic_recalled.get("matches") if isinstance(episodic_recalled, dict) else None,
            top_k=3,
        )
        # Organ 59 (v34.0 + v37.0 Governor Gate): Pre-warm branches when AC/governor allows; defer cleanly on Battery Eco!
        if gov_policy.get("allow_branch_prewarm", True):
            branch_prewarm = self.organ59_branch.prewarm_from_predictions(
                next_pred.get("predictions", []),
                domain=prompt_domain,
                register=str(register_info.get("register", "ANALYTICAL")),
                genesis_organs=self.genesis_organs,
                episodic_memory=self.organ53_episodic,
            )
        else:
            branch_prewarm = {"ok": True, "deferred": True, "reason": f"Organ63:{gov_policy.get('active_profile', 'BATTERY_ECO')}", "cached": len(self.organ59_branch.prewarmed_branches)}
        gov_post = self.organ63_governor.observe_turn_performance(
            tok_s=tok_s, ttft_ms=round((t_gen - t0) * 1000.0, 1), latency_ms=lat_ms, logprobs_mode=last_logprobs_mode,
        )
        v395_post = self._run_v39_5_post_turn(
            user_message=user_message, draft_reply="".join(reply_acc_parts), pre_state=v395_pre,
            cal_p=float(turn_entry.get("p_correct", cal_p)), raw_p=float(verdict.p_correct), any_organ_fired=any_organ_fired,
            turn_last_organ=turn_last_organ, turn_last_vstatus=turn_last_vstatus, sheaf_res=sheaf_res,
            claim_contradictions=int(claim_audit.get("contradiction_count", 0)), npu_screen=npu_screen, l38_act=l38_act,
            inquiry_res=inquiry_res, law39_suppressed_hop0=law39_suppressed_hop0, mti_interrupted=bool(law35_ctrl.interrupted),
            is_formal=is_formal_domain, sense_ms=float(sense.get("sense_ms", 0.0)), lat_ms=lat_ms, turn_sha=turn_hash,
            agree_js=float(sense.get("graded_agree", 1.0)), mean_entropy_bits=float(tok_summary.get("mean_entropy_bits", 0.0)), ssm_shift=float(ssm_sh),
        )
        turn_entry["p_correct"] = float(v395_post.get("adjusted_cal_p", turn_entry.get("p_correct", cal_p)))
        if v395_post.get("modulation_addendum"):
            yield ("token", {"text": v395_post["modulation_addendum"]})
        yield ("done", {
            "latency_ms": lat_ms,
            "tok_s": tok_s,
            "thought_tokens": thought_chunks,
            "thought_budget": eff_budget,
            "law27_tier": l27.tier,
            "thought_status": thought_status,
            "spoof_blocks_turn": spoof_blocks_turn,
            "spoof_blocks_total": self.spoof_blocks_total,
            "token_mri_summary": tok_summary,
            "law33_mri": mri_l33_snap,
            "cortex_mri": self.organ50_mri.last_mri,
            "cymatics": cym_post,
            "sheaf": sheaf_res,
            "self_model": self.organ52_self_model.snapshot(),
            "episodic_memory": self.organ53_episodic.summary(),
            "episodic_recorded": ep_recorded,
            "shadow_instinct": self.organ54_instinct.snapshot(),
            "instinct_distill": instinct_distill,
            "law34_refrain": last_law34_summary,
            "logprobs_mode": last_logprobs_mode,
            "law35_mti": law35_ctrl.summary(),
            "next_turn_predictions": next_pred,
            "sleep_consolidation": self.organ56_sleep.snapshot(),
            "sleep_episode_recorded": sleep_ep_rec,
            "cognitive_bus": self.cognitive_bus.snapshot(),
            "claim_audit": claim_audit,
            "pegasus_agent": self.pegasus_tools.snapshot(),
            "organ57_foresight": last_o57_ckpt or self.organ57_foresight.snapshot(),
            "organ58_missions": self.organ58_missions.snapshot(),
            "law37_info_gain": law37_ctrl.summary(),
            "law38_actuation": l38_act,
            "outcome_calibration": cal_stab,
            "organ59_branch": {**self.organ59_branch.snapshot(), "prewarm": branch_prewarm},
            "organ60_inquiry": inquiry_res,
            "organ61_auditor": self.organ61_auditor.snapshot(),
            "organ62_lab": self.organ62_lab.snapshot(),
            "organ63_governor": gov_post,
            "organ64_probe": self.organ64_probe.snapshot(), "organ64_update": o64_update,
            "organ66_critic": v395_post, "container_probe": v395_post.get("container_probe"), "organ68_observer": v395_post.get("organ68_observer"),
            "organ_lifecycle": self.organ_lifecycle.snapshot(),
            "fast_mamba_scan": fast_mamba_scan_status(),
            "history_distill": hist_distill_stats,
            "mamba_ms": self.last_mamba_ms,
            "epistemic_badge": turn_entry.get("epistemic_badge", epistemic_badge),
            "active_organ": turn_last_organ,
            "verifier_status": turn_last_vstatus,
            "turn_sha": turn_hash,
            "conversational_register": register_info,
            "domain_reliability": self.domain_ledger.snapshot(),
            "turn_domain": dom_stat,
            "intent_stats": self.get_intent_stats(),
            "turn_history": self.turn_history[-30:],
        })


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
    engine = SymbioteSafeFlagshipEngine(async_boot=True)
    server = ThreadedServer((HOST, PORT), make_handler(engine))
    lock_p = _write_boot_lock(PORT)
    print(f"[SymbioteOS v43.0 Glass-Box Tri-Species & Adaptive Visual Hyper-Cortex] HTTP online immediately at http://{HOST}:{PORT} (booting tri-species silicon in parallel...)", flush=True)
    engine.start_async_boot()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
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
