"""SymbioteOS v81.0-v83.0 Runtime Coherence, Self-Topology & Exclusive-GPU Idle Reaper Mixin."""
from __future__ import annotations

import threading
import time
from typing import Any


class RuntimeCoherenceMixin:
    """
    Keeps server.py strictly modular (< 800 lines) while providing:
      - Boot-time single-source-of-truth config & Mamba layer coherence assertions
      - Live Organ 108 Simplicial Betti/Hodge self-topology audit over Organ 103
      - Exclusive-GPU Idle Worker Reaper (auto-parks idle Qwen3VL & sd-server workers)
      - Non-blocking Slot-1 warm keepalive on AC (prevents WDDM idle page-out stalls)
    """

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
        """Run Organ 108 Simplicial Betti/Hodge self-topology audit over Organ 103's live graph."""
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
