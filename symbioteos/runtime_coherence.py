"""SymbioteOS v81.0-v84.0 Runtime Coherence, Zero-Trust Organ Registry, Self-Topology & GPU Watchdog Mixin."""
from __future__ import annotations

import threading
import time
from typing import Any

from symbioteos.core.cognitive_epigenome import CognitiveEpigenome
from symbioteos.core.longitudinal_bench_and_coverage import (
    LongitudinalBenchmarkLedger,
    audit_organ_coverage_and_dormancy,
)
from symbioteos.core.organ109_gauge_holonomy import Organ109GaugeHolonomyProbe
from symbioteos.core.organ110_silicon_circuits_ee_lab import Organ110SiliconCircuitsEELab
from symbioteos.core.organ111_clinical_physiology_neuro_lab import Organ111ClinicalPhysiologyNeuroLab
from symbioteos.core.organ112_control_robotics_aero_lab import Organ112ControlRoboticsAeroLab
from symbioteos.core.organ113_crypto_pqc_systems_lab import Organ113CryptoPQCSystemsLab
from symbioteos.core.organ114_structural_mech_thermal_lab import Organ114StructuralMechThermalLab
from symbioteos.core.organ115_quant_econ_risk_mechanism_lab import Organ115QuantEconRiskMechanismLab
from symbioteos.core.organ116_structural_proteomics_fold_lab import Organ116StructuralProteomicsFoldLab
from symbioteos.core.organ117_phase_gauge_lattice_lab import Organ117PhaseGaugeLatticeLab
from symbioteos.core.organ119_number_theory_diophantine_lab import Organ119NumberTheoryDiophantineLab
from symbioteos.core.organ120_systems_kernel_concurrency_lab import Organ120SystemsKernelConcurrencyLab
from symbioteos.core.organ121_causal_experiment_stats_engine import Organ121CausalExperimentStatsEngine
from symbioteos.core.organ122_energy_grid_climate_physics_lab import Organ122EnergyGridClimatePhysicsLab
from symbioteos.core.organ103_bio_network import READONLY_REFLEX_ORGANS
from symbioteos.core.organ_registry import OrganRegistry
from symbioteos.core.recursive_agent_engine import Organ118RecursiveAgentOrchestrator
from symbioteos.core.sparse_verifier_compute import SparseVerifierComputeTracker
from symbioteos.core.speculative_bifurcation_radar import SpeculativeBifurcationRadar
from symbioteos.core.topological_immune_memory import TopologicalImmuneMemory
from symbioteos.runtime_paths import MEMORY_DIR


class RuntimeCoherenceMixin:
    """
    Keeps server.py strictly modular (< 800 lines) while providing:
      - Zero-Trust Data-Driven OrganRegistry boot & live instance binding
      - Boot-time single-source-of-truth config & Mamba layer coherence assertions
      - Live Organ 108 Simplicial Betti/Hodge self-topology audit over Organ 103
      - llama-server crash/OOM auto-recovery watchdog (Cinema lease aware)
      - Exclusive-GPU Idle Worker Reaper (auto-parks idle Qwen3VL & sd-server workers)
      - Non-blocking Slot-1 warm keepalive on AC (prevents WDDM idle page-out stalls)
    """

    def init_organ_registry(self) -> dict[str, Any]:
        """Boot Zero-Trust OrganRegistry, Organ 109 Holonomy, SparseVerifierCompute, TopologicalImmuneMemory & CognitiveEpigenome (0.0 MB VRAM)."""
        if not hasattr(self, "organ109_holonomy"):
            self.organ109_holonomy = Organ109GaugeHolonomyProbe()
        if not hasattr(self, "organ110_silicon"):
            self.organ110_silicon = Organ110SiliconCircuitsEELab()
        if not hasattr(self, "organ111_clinical_neuro"):
            self.organ111_clinical_neuro = Organ111ClinicalPhysiologyNeuroLab()
        if not hasattr(self, "organ112_control_aero"):
            self.organ112_control_aero = Organ112ControlRoboticsAeroLab()
        if not hasattr(self, "organ113_crypto_pqc"):
            self.organ113_crypto_pqc = Organ113CryptoPQCSystemsLab()
        if not hasattr(self, "organ114_structural_thermal"):
            self.organ114_structural_thermal = Organ114StructuralMechThermalLab()
        if not hasattr(self, "organ115_quant_econ"):
            self.organ115_quant_econ = Organ115QuantEconRiskMechanismLab()
        if not hasattr(self, "organ116_proteomics"):
            self.organ116_proteomics = Organ116StructuralProteomicsFoldLab()
        if not hasattr(self, "organ117_phase_lattice"):
            self.organ117_phase_lattice = Organ117PhaseGaugeLatticeLab()
        if not hasattr(self, "organ118_recursive_agents"):
            self.organ118_recursive_agents = Organ118RecursiveAgentOrchestrator(
                readonly_organs=READONLY_REFLEX_ORGANS,
            )
        if not hasattr(self, "organ119_number_theory"):
            self.organ119_number_theory = Organ119NumberTheoryDiophantineLab()
        if not hasattr(self, "organ120_systems_kernel"):
            self.organ120_systems_kernel = Organ120SystemsKernelConcurrencyLab()
        if not hasattr(self, "organ121_causal_stats"):
            self.organ121_causal_stats = Organ121CausalExperimentStatsEngine()
        if not hasattr(self, "organ122_energy_climate"):
            self.organ122_energy_climate = Organ122EnergyGridClimatePhysicsLab()
        if not hasattr(self, "longitudinal_bench"):
            self.longitudinal_bench = LongitudinalBenchmarkLedger(MEMORY_DIR / "longitudinal_bench_ledger.json")
        if not hasattr(self, "sparse_compute"):
            self.sparse_compute = SparseVerifierComputeTracker()
        if not hasattr(self, "bifurcation_radar"):
            self.bifurcation_radar = SpeculativeBifurcationRadar()
        reg = OrganRegistry()
        snap = reg.boot(engine=self)
        self.organ_registry = reg
        self.topological_immune = TopologicalImmuneMemory(MEMORY_DIR / "topological_antibodies.json")
        self.cognitive_epigenome = CognitiveEpigenome(MEMORY_DIR / "cognitive_epigenome.json")
        return snap

    def watchdog_check_llama_server(self) -> dict[str, Any]:
        """Run one llama-server health/crash watchdog check and log a Merkle hop on auto-recovery."""
        q4 = getattr(self, "qwen4", None)
        if q4 is None or not hasattr(q4, "ensure_alive_or_recover"):
            return {"ok": True, "action": "unavailable"}
        res = q4.ensure_alive_or_recover()
        if res.get("action") == "recovered" and hasattr(self, "_record_dag_hop"):
            try:
                self._record_dag_hop(
                    "Qwen4_GPUWatchdog",
                    f"recover:{res.get('reason', 'crash')}",
                    f"RECOVERED_TOTAL:{res.get('recoveries_total', 1)}",
                    kind="WATCHDOG",
                )
            except Exception:
                pass
        return res

    def run_boot_coherence_check(self) -> dict[str, Any]:
        """Single-Source-of-Truth Boot Config Coherence Assertion (0.0 MB GPU VRAM)."""
        from symbioteos import SYMBIOTE_VERSION_SHORT, __version__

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
        reg = getattr(self, "organ_registry", None)
        reg_snap = reg.snapshot() if reg is not None else {"ok": False, "total_manifests": 0, "bound_instances": 0, "cycles_detected": [], "load_errors": ["not_initialized"], "registry_sha256": ""}
        if not reg_snap.get("ok"):
            warnings.append(f"organ_registry_unhealthy(errors={len(reg_snap.get('load_errors') or [])}, cycles={len(reg_snap.get('cycles_detected') or [])})")
        topo = self.audit_organ_topology()
        q4 = getattr(self, "qwen4", None)
        wd_snap = q4.watchdog_snapshot() if (q4 is not None and hasattr(q4, "watchdog_snapshot")) else {}
        return {
            "ok": len(warnings) == 0,
            "version": __version__,
            "version_short": SYMBIOTE_VERSION_SHORT,
            "mamba_model_id": str(self.mamba_model_id),
            "mamba_layers": m_layers,
            "mamba_anchor_layer": anchor,
            "mri_depth_matched": bool(0 < anchor < m_layers),
            "bionet_receptors": receptor_count,
            "organ_registry": {
                "ok": bool(reg_snap.get("ok")),
                "total_manifests": int(reg_snap.get("total_manifests", 0)),
                "bound_instances": int(reg_snap.get("bound_instances", 0)),
                "readonly_reflex_count": int(reg_snap.get("readonly_reflex_count", 0)),
                "cycles_detected": list(reg_snap.get("cycles_detected") or []),
                "registry_sha256": str(reg_snap.get("registry_sha256", "")),
            },
            "topological_immune": self.topological_immune.snapshot() if hasattr(self, "topological_immune") else {},
            "organ109_holonomy": self.organ109_holonomy.status_snapshot() if hasattr(self, "organ109_holonomy") else {},
            "organ110_silicon": self.organ110_silicon.status_snapshot() if hasattr(self, "organ110_silicon") else {},
            "organ111_clinical_neuro": self.organ111_clinical_neuro.status_snapshot() if hasattr(self, "organ111_clinical_neuro") else {},
            "organ112_control_aero": self.organ112_control_aero.status_snapshot() if hasattr(self, "organ112_control_aero") else {},
            "organ113_crypto_pqc": self.organ113_crypto_pqc.status_snapshot() if hasattr(self, "organ113_crypto_pqc") else {},
            "organ114_structural_thermal": self.organ114_structural_thermal.status_snapshot() if hasattr(self, "organ114_structural_thermal") else {},
            "organ115_quant_econ": self.organ115_quant_econ.status_snapshot() if hasattr(self, "organ115_quant_econ") else {},
            "organ116_proteomics": self.organ116_proteomics.status_snapshot() if hasattr(self, "organ116_proteomics") else {},
            "organ117_phase_lattice": self.organ117_phase_lattice.status_snapshot() if hasattr(self, "organ117_phase_lattice") else {},
            "organ118_recursive_agents": self.organ118_recursive_agents.status_snapshot() if hasattr(self, "organ118_recursive_agents") else {},
            "longitudinal_bench": self.longitudinal_bench.snapshot() if hasattr(self, "longitudinal_bench") else {},
            "organ_coverage_audit": audit_organ_coverage_and_dormancy(reg),
            "cognitive_epigenome": {
                "active_preset": getattr(getattr(self, "cognitive_epigenome", None), "active_preset", "homeostatic_balanced"),
                "evolution_epoch": int(getattr(getattr(self, "cognitive_epigenome", None), "evolution_epoch", 0)),
            },
            "llama_watchdog": wd_snap,
            "cospeculative_engine": q4.cospeculative_snapshot() if (q4 is not None and hasattr(q4, "cospeculative_snapshot")) else {},
            "sparse_compute": self.sparse_compute.snapshot() if hasattr(self, "sparse_compute") else {},
            "bifurcation_radar": self.bifurcation_radar.snapshot() if hasattr(self, "bifurcation_radar") else {},
            "ecosystem_topology": topo,
            "warnings": warnings,
            "checked_at": round(time.time(), 2),
        }

    def audit_organ_topology(self) -> dict[str, Any]:
        """Run Organ 108 Simplicial Betti/Hodge self-topology audit over Organ 103's live graph."""
        if not (hasattr(self, "organ108_infogame") and hasattr(self, "organ103_bionet")):
            return {"ok": False, "error": "organ108_or_organ103_missing"}
        try:
            res = self.organ108_infogame.audit_organ_ecosystem_topology(
                receptors=getattr(self.organ103_bionet, "organ_names", None),
                synergy=getattr(self.organ103_bionet, "synergy", None),
            )
            if isinstance(res, dict) and hasattr(self, "organ_registry"):
                res["coverage_audit"] = audit_organ_coverage_and_dormancy(self.organ_registry)
            self.last_ecosystem_topology = res
            return res
        except Exception as exc:
            return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}

    def park_idle_gpu_workers_once(self) -> dict[str, Any]:
        """Exclusive-GPU Idle Worker Reaper: parks idle Qwen3VL & sd-server daemons cleanly."""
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
            arb = getattr(im, "arbiter", None)
            candidates = (
                (getattr(arb, "resident", None) or getattr(im, "_hot_server_flux", None), "sd_server_flux"),
                (getattr(arb, "resident_hero", None) or getattr(im, "_hot_server_hero", None), "sd_server_hero"),
            )
            for srv, lbl in candidates:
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
                    self.watchdog_check_llama_server()
                except Exception:
                    pass
                try:
                    self.park_idle_gpu_workers_once()
                except Exception:
                    pass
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
