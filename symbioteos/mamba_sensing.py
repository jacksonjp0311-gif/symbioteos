"""CPU-only Mamba-370M sentinel, Law 18/26/28 MPU probing, and cross-species sensing."""
from __future__ import annotations

import math
import threading
import time
from pathlib import Path
from typing import Any

import numpy as np
import torch
import torch.nn.functional as F

from symbioteos.core.log_odds_fusion import (
    classify_cross_species_state_law28,
    fuse_cross_species_log_odds,
)
from symbioteos.core.mamba_fast_scan import install_fast_mamba_cpu_scan
from symbioteos.core.ncpu_coprocessor import Law18OODHypersphereMPU
from symbioteos.core.organ44_lookahead_refrain import (
    evaluate_conformal_routing_interval,
    extract_mamba_trajectory_features,
)
from symbioteos.local_security import safe_torch_load
from symbioteos.runtime_paths import (
    HOST,
    MPU_55B_LAW26_PATH,
    MPU_55B_PATH,
    MPU_MAMBA370_LAW28_PATH,
    MPU_MAMBA370_PATH,
    MPU_MAMBA_PATH,
    PORT,
    SLOT_NAMES_15,
)


def _load_mpu_cpu_with_meta(path: Path, d_in: int, n_slots: int) -> tuple[Law18OODHypersphereMPU | None, dict[str, Any]]:
    if not path.exists():
        return None, {}
    mpu = Law18OODHypersphereMPU(d_in=d_in, n_slots=n_slots, hidden=256)
    obj = safe_torch_load(path, map_location="cpu")
    mpu.load_state_dict(obj["state_dict"], strict=True)
    mpu.eval()
    return mpu, obj


def _load_mpu_cpu(path: Path, d_in: int, n_slots: int) -> Law18OODHypersphereMPU | None:
    mpu, _ = _load_mpu_cpu_with_meta(path, d_in, n_slots)
    return mpu


def _empirical_cdf_rank(val: float, ref_sorted: list[float]) -> float:
    if not ref_sorted:
        return max(0.0, min(1.0, float(val)))
    lo, hi = 0, len(ref_sorted)
    while lo < hi:
        mid = (lo + hi) // 2
        if ref_sorted[mid] <= val:
            lo = mid + 1
        else:
            hi = mid
    return lo / len(ref_sorted)


def _probe_mpu_cpu(mpu: Law18OODHypersphereMPU | None, h_last: torch.Tensor, temperature: float = 1.0) -> dict[str, Any]:
    if mpu is None:
        return {
            "slot_id": 0, "slot_name": "QuietChat", "prob": 1.0, "quiet_prob": 1.0,
            "cos_sim": 0.0, "cos_margin": 0.15, "nearest_organ": "None",
        }
    with torch.no_grad():
        h = h_last.float().cpu().unsqueeze(0)
        logits = mpu(h) / max(0.2, float(temperature))
        probs = F.softmax(logits, dim=-1)[0]
        top_p, top_s = probs.max(dim=-1)
        s_idx = int(top_s.item())
        p_val = float(top_p.item())
        quiet_p = float(probs[0].item())
        h_n = F.normalize(h, dim=-1)
        c_all = mpu.centroids
        tau_all = mpu.radii_tau
        sims_all = (h_n @ c_all.t())[0].clamp(-1.0, 1.0)
        slot_margins_15 = [
            round(float((tau_all[i] - sims_all[i]).item() if i == 0 else (sims_all[i] - tau_all[i]).item()), 4)
            for i in range(min(15, int(sims_all.numel())))
        ]
        while len(slot_margins_15) < 15:
            slot_margins_15.append(0.0)
        sims = sims_all[1:]
        tau_act = tau_all[1:]
        best_rel = int(sims.argmax().item())
        best_organ_idx = best_rel + 1
        nearest_organ = SLOT_NAMES_15[best_organ_idx] if best_organ_idx < len(SLOT_NAMES_15) else f"Slot{best_organ_idx}"
        best_cos = float(sims[best_rel].item())
        best_tau = float(tau_act[best_rel].item())
        if s_idx == 0:
            cos_margin = round(float(best_tau - best_cos), 4)
        else:
            s_cos = float((h_n @ mpu.centroids[s_idx].unsqueeze(-1)).item())
            s_tau = float(mpu.radii_tau[s_idx].item())
            cos_margin = round(float(s_cos - s_tau), 4)
            best_cos = s_cos
            nearest_organ = SLOT_NAMES_15[s_idx] if s_idx < len(SLOT_NAMES_15) else f"Slot{s_idx}"
        sname = SLOT_NAMES_15[s_idx] if s_idx < len(SLOT_NAMES_15) else f"Slot{s_idx}"
        return {
            "slot_id": s_idx,
            "slot_name": sname,
            "prob": round(p_val, 4),
            "quiet_prob": round(quiet_p, 4),
            "cos_sim": round(best_cos, 4),
            "cos_margin": cos_margin,
            "nearest_organ": nearest_organ,
            "slot_margins_15": slot_margins_15,
        }


def _next_token_confidence(logits_1d: torch.Tensor) -> float:
    probs = F.softmax(logits_1d.float(), dim=-1)
    top_p, _ = torch.topk(probs, k=min(64, probs.numel()))
    top_p = top_p / top_p.sum().clamp_min(1e-12)
    ent = float(-(top_p * top_p.clamp_min(1e-12).log()).sum().item())
    max_ent = math.log(float(top_p.numel()))
    return round(max(0.05, min(0.995, 1.0 - (ent / max_ent))), 4)



class MambaSensingMixin:
    """Mixin providing air-gapped CPU Mamba-370M sentinel loading and dual-species sensing."""

    def _load_mamba_cpu(self, model_id: str) -> dict[str, Any]:
        """Load or hot-swap CPU AVX-512 BF16 Mamba sentinel + matching Law 24 MPU (0 MB GPU VRAM)."""
        t0 = time.perf_counter()
        from transformers import AutoTokenizer, MambaForCausalLM
        try:
            tok = AutoTokenizer.from_pretrained(model_id, local_files_only=True)
            mod = MambaForCausalLM.from_pretrained(model_id, dtype=torch.bfloat16, local_files_only=True)
        except Exception:
            tok = AutoTokenizer.from_pretrained(model_id)
            mod = MambaForCausalLM.from_pretrained(model_id, dtype=torch.bfloat16)
        mod.eval()
        m_layers = int(getattr(mod.config, "num_hidden_layers", 24))
        m_dim = int(getattr(mod.config, "hidden_size", 768))
        mpu_meta: dict[str, Any] = {}
        if m_dim == 1024 and m_layers == 48:
            anchor = 46
            shift_scale = 3.6
            m370_path = MPU_MAMBA370_LAW28_PATH if MPU_MAMBA370_LAW28_PATH.exists() else MPU_MAMBA370_PATH
            mpu, mpu_meta = _load_mpu_cpu_with_meta(m370_path, 1024, 15)
        elif m_dim == 768:
            anchor = 21
            shift_scale = 1.0
            mpu, mpu_meta = _load_mpu_cpu_with_meta(MPU_MAMBA_PATH, 768, 10)
        else:
            anchor = max(1, min(m_layers - 1, int(round(0.92 * m_layers))))
            shift_scale = 2.5
            mpu = None
        m_temp = float(mpu_meta.get("temperature", 1.0))
        m_ref = list(mpu_meta.get("chat_open_p_ref", []))
        self.fast_mamba_info = install_fast_mamba_cpu_scan()
        with torch.no_grad():
            _w = tok("ok", return_tensors="pt")
            _ = mod(**_w, output_hidden_states=True, use_cache=False)
        with self.cpu_lock:
            self.mamba_model_id = model_id
            self.tok_mamba = tok
            self.mod_mamba = mod
            self.mamba_anchor_layer = anchor
            self.mamba_shift_scale = shift_scale
            self.mpu_mamba = mpu
            self.mamba_mpu_temp = m_temp
            self.mamba_chat_ref = m_ref
        dt = round(time.perf_counter() - t0, 2)
        print(f"  -> CPU {model_id} (BF16, L{anchor}/{m_layers}, d={m_dim}, T={m_temp}, mpu={'YES' if mpu else 'NO'}) ready ({dt}s, 0 MB GPU VRAM)", flush=True)
        return {"ok": True, "mamba_model_id": model_id, "layers": m_layers, "d_model": m_dim, "anchor_layer": anchor, "temperature": m_temp, "mpu_loaded": mpu is not None, "load_sec": dt}

    def switch_sentinel(self, model_id: str) -> dict[str, Any]:
        allowed = {"state-spaces/mamba-130m-hf", "state-spaces/mamba-370m-hf"}
        mid = model_id.strip()
        if mid not in allowed:
            return {"ok": False, "error": f"Unsupported sentinel '{mid}'. Choose from {sorted(allowed)}."}
        res = self._load_mamba_cpu(mid)
        root = self._record_dag_hop("SentinelSwap", mid.split("/")[-1], f"L{res['anchor_layer']} d={res['d_model']} ({res['load_sec']}s)", kind="SYSTEM")
        res["dag_hops"] = self.hop_counter
        res["dag_root"] = root
        res["dag_log"] = self.dag_log[-30:]
        return res

    def _sense_cross_species(self, user_message: str, *, run_npu: bool = False) -> dict[str, Any]:
        t0 = time.perf_counter()
        # True 3-Way Concurrent Silicon Pre-Flight (v39.6): GPU Qwen4 Emb || CPU Mamba-370M || NPU XDNA 2 Organ 65!
        q4_holder: dict[str, Any] = {"emb": None, "ms": 0.0}
        npu_holder: dict[str, Any] = {"screen": None, "ms": 0.0}

        def _q4() -> None:
            tq = time.perf_counter()
            q4_holder["emb"] = self.qwen4.embed_last(user_message)
            q4_holder["ms"] = round((time.perf_counter() - tq) * 1000.0, 1)

        def _npu() -> None:
            tn = time.perf_counter()
            try:
                npu_holder["screen"] = self._run_tri_species_screen(user_message, is_casual=False)
            except Exception:
                npu_holder["screen"] = None
            npu_holder["ms"] = round((time.perf_counter() - tn) * 1000.0, 1)

        th = threading.Thread(target=_q4, daemon=True)
        th.start()
        th_npu = None
        if run_npu and hasattr(self, "_run_tri_species_screen"):
            th_npu = threading.Thread(target=_npu, daemon=True)
            th_npu.start()

        tm = time.perf_counter()
        with self.cpu_lock, torch.no_grad():
            in_m = self.tok_mamba(user_message, return_tensors="pt", truncation=True, max_length=128)
            n_toks_m = int(in_m["input_ids"].shape[1])
            # v35.0 Lossless Last-Token lm_head Slicing: run Mamba backbone once and project ONLY the final token
            # through the 50280-vocab lm_head (and skip lm_head completely when n_toks_m < 8 where w_nt == 0)!
            bb_m = self.mod_mamba.backbone(**in_m, output_hidden_states=True, use_cache=False)
            hs = bb_m.hidden_states
            h_last_m = hs[-1][0, -1].float()
            n_layers_m = len(hs) - 1
            mamba_all_layers = np.stack([h[0, -1].float().numpy() for h in hs], axis=0)
            h_q1_m = mamba_all_layers[max(1, n_layers_m // 4)]
            h_q2_m = mamba_all_layers[max(1, n_layers_m // 2)]
            h_q3_m = mamba_all_layers[max(1, (3 * n_layers_m) // 4)]
            h_last_m_np = mamba_all_layers[-1]
            # Align optimal late layer (0.875*L) into exact post-RMSNorm geometry of final hidden state!
            h_l21_norm = self.mod_mamba.backbone.norm_f(hs[self.mamba_anchor_layer][0, -1].to(torch.bfloat16)).float()
            if n_toks_m >= 8:
                logits_m = self.mod_mamba.lm_head(
                    bb_m.last_hidden_state[:, -1:, :].to(self.mod_mamba.lm_head.weight.dtype)
                )[0, 0].float()
                nt_conf_m = _next_token_confidence(logits_m)
            else:
                nt_conf_m = 0.85
            if self.mpu_mamba is not None:
                mpu_m = _probe_mpu_cpu(self.mpu_mamba, h_last_m, temperature=self.mamba_mpu_temp)
            else:
                mpu_m = {
                    "slot_id": 0, "slot_name": "QuietChat", "prob": round(max(0.55, nt_conf_m), 4),
                    "quiet_prob": round(max(0.55, 1.0 - 0.5 * (1.0 - nt_conf_m)), 4),
                    "cos_sim": 0.0, "cos_margin": 0.12, "nearest_organ": "None",
                }
            # Calibrated late-layer norm_f-aligned SSM drift (normalized to uniform [0, 1] scale across 130M and 370M!)
            cos_mm = float(F.cosine_similarity(h_last_m.unsqueeze(0), h_l21_norm.unsqueeze(0)).item())
            raw_shift = max(0.0, 1.0 - max(0.0, cos_mm))
            ssm_shift = round(max(0.0, min(1.0, raw_shift * self.mamba_shift_scale)), 4)
            # Law 28 Short-Prompt Entropy Guard: avoid base-LM next-token entropy drag on short (<8 tok) prompts!
            w_nt = 0.0 if n_toks_m < 8 else 0.15
            conf_m = round((1.0 - w_nt) * float(mpu_m["prob"]) + w_nt * nt_conf_m, 4)
        mamba_ms = round((time.perf_counter() - tm) * 1000.0, 1)
        self.last_mamba_ms = mamba_ms

        th.join(timeout=15.0)
        if th_npu is not None:
            th_npu.join(timeout=10.0)
        q4_emb = q4_holder["emb"]
        total_sense_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        q4_ms = float(q4_holder.get("ms", 0.0))
        npu_ms = float(npu_holder.get("ms", 0.0))
        overlap_saved_ms = round(max(0.0, (mamba_ms + q4_ms + npu_ms) - total_sense_ms), 1)
        self.organ63_governor.record_preflight_timing({
            "mamba_ms": mamba_ms,
            "qwen4_emb_ms": q4_ms,
            "npu_ms": npu_ms,
            "sense_wall_ms": total_sense_ms,
            "overlap_saved_ms": overlap_saved_ms,
            "tri_species_parallel": bool(th_npu is not None),
        })

        # Law 26 + Law 29 Shrinkage-Mahalanobis Live Wire Sentinel on raw Qwen4 embedding
        wire_probe = (
            self.law26.wire_saturation_probe(q4_emb, ssm_shift=ssm_shift)
            if q4_emb is not None
            else {"wire_energy_frac": 0.0, "wire_ratio": 1.0, "wire_z": 0.0, "top_coord": 0, "top_coord_sq": 0.0, "hijack_alert": False, "calibrated": False}
        )
        if q4_emb is not None and self.wire_sentinel_l29.calibrated:
            l29_wp = self.wire_sentinel_l29.probe(
                q4_emb,
                ssm_shift=ssm_shift,
                legacy_wire_z=float(wire_probe.get("wire_z", 0.0)),
            )
            wire_probe["legacy_hijack_alert"] = bool(wire_probe.get("hijack_alert", False))
            wire_probe.update(l29_wp)
        else:
            wire_probe.setdefault("provenance", "CALM(legacy)")
            wire_probe.setdefault("mahalanobis_z", 0.0)
            wire_probe.setdefault("top_coord_z", 0.0)
            wire_probe.setdefault("is_known_benign_sink", False)

        # Unified Law 26 Grassmannian Cone-Free Probe: slot_id, open_chat_p, and margin share ONE geometry!
        if q4_emb is not None:
            if self.mpu_55b_cone_free and self.law26.calibrated:
                h_l26 = self.law26.project(q4_emb).astype(np.float32)
                mpu_55b = _probe_mpu_cpu(self.mpu_55b, torch.from_numpy(h_l26), temperature=self.mpu_55b_temp)
            else:
                mpu_55b = _probe_mpu_cpu(self.mpu_55b, torch.from_numpy(q4_emb), temperature=self.mpu_55b_temp)
        else:
            mpu_55b = {
                "slot_id": 0, "slot_name": "QuietChat", "prob": 0.9, "quiet_prob": 0.9,
                "cos_sim": 0.0, "cos_margin": 0.1, "nearest_organ": "None",
            }

        raw_margin = float(mpu_55b["cos_margin"])
        raw_nearest = str(mpu_55b.get("nearest_organ", "None"))
        open_chat_p_55 = float(mpu_55b.get("quiet_prob", 0.9))
        open_chat_p_m = float(mpu_m.get("quiet_prob", 0.5))
        in_real_organ_sphere = (mpu_55b["slot_id"] != 0) or (raw_margin < -0.08 and open_chat_p_55 < 0.72)
        organ_coverage = raw_nearest if in_real_organ_sphere else "NO_ORGAN_COVERAGE"
        mpu_55b["raw_cos_margin"] = raw_margin
        mpu_55b["effective_margin"] = raw_margin
        mpu_55b["open_chat_p"] = round(open_chat_p_55, 4)
        mpu_55b["organ_p"] = round(1.0 - open_chat_p_55, 4)
        mpu_55b["raw_nearest_organ"] = raw_nearest
        mpu_55b["organ_coverage"] = organ_coverage

        law26_nearest = raw_nearest
        if self.mpu_55b_cone_free:
            law26_margin = self.slot_throttler.adjusted_margin(law26_nearest, raw_margin)
        elif q4_emb is not None and self.mpu_55b is not None and self.law26.calibrated:
            try:
                h_l26 = self.law26.project(q4_emb)
                c_raw = self.mpu_55b.centroids[1:].detach().cpu().numpy().astype(np.float64)
                c_l26 = np.stack([self.law26.project(c) for c in c_raw], axis=0)
                sims_l26 = h_l26 @ c_l26.T
                best_i = int(np.argmax(sims_l26))
                law26_nearest = SLOT_NAMES_15[best_i + 1] if (best_i + 1) < len(SLOT_NAMES_15) else f"Slot{best_i + 1}"
                m_l26_raw = float(self.law26_tau_floor - sims_l26[best_i])
                law26_margin = self.slot_throttler.adjusted_margin(law26_nearest, m_l26_raw)
            except Exception:
                law26_margin = self.slot_throttler.adjusted_margin(raw_nearest, raw_margin)
        else:
            law26_margin = self.slot_throttler.adjusted_margin(raw_nearest, raw_margin)
        mpu_55b["law26_margin"] = round(float(law26_margin), 4)
        mpu_55b["law26_nearest_organ"] = law26_nearest
        mpu_55b["slot_throttle_bias"] = self.slot_throttler.get_bias(law26_nearest)
        mpu_55b["wire_probe"] = wire_probe
        mpu_55b["cone_free_mpu"] = self.mpu_55b_cone_free

        # Law 28 Confidence-Weighted Bayesian Log-Odds + Closed-Form Jensen-Shannon Agreement (`1 - JS_bits`)
        eff_mamba_conf = round(max(0.05, conf_m * (1.0 - 0.40 * ssm_shift)), 4)
        rank_res = self.rank_harmonizer.observe_and_score(open_chat_p_55, open_chat_p_m, ssm_ref=self.mamba_chat_ref)
        log_odds = fuse_cross_species_log_odds(
            open_chat_p_55,
            open_chat_p_m,
            qwen_conf=float(mpu_55b["prob"]),
            mamba_eff_conf=eff_mamba_conf,
            confidence_weighted=True,
        )
        gate28 = classify_cross_species_state_law28(
            qwen_open_p=open_chat_p_55,
            mamba_open_p=open_chat_p_m,
            mamba_eff_conf=eff_mamba_conf,
            ssm_shift=ssm_shift,
            jeffreys_bits=log_odds["jeffreys_div_bits"],
            agree_js=log_odds["agree_js"],
            wire_hijack_alert=bool(wire_probe.get("hijack_alert")),
        )
        cross_state = gate28["cross_state"]
        graded_agree = float(log_odds["agree_js"])

        # Law 30 Adaptive Online Copula rho_t + Co-Signing Collapse + Regime-Shift Hedge
        copula = self.copula_hedge.step_turn(
            qwen_open_p=open_chat_p_55,
            mamba_open_p=open_chat_p_m,
            fused_open_p=log_odds["fused_open_p"],
            w_q_instant=log_odds["w_qwen"],
            js_bits=log_odds["js_div_bits"],
            cross_state=cross_state,
        )
        copula["error_rho"] = copula["rho_t"]
        log_odds["copula_open_p"] = copula["decorrelated_open_p"]
        log_odds["copula_beta"] = copula["beta_temper"]
        log_odds["error_rho"] = copula["rho_t"]

        # Organ 43 Lorentzian Hyperbolic Entailment-Cone Alignment (H^16, <0.1 ms CPU, 0 MB VRAM)
        hyp_probe = self.organ43_hyp.probe(
            q4_emb,
            h_last_m_np,
            w_q=float(log_odds["w_qwen"]),
            w_m=float(log_odds["w_mamba"]),
        )

        # Organ 44 Mamba 4-Layer Lookahead Predictive Sentinel + TACR Conformal Routing Interval
        m_traj = extract_mamba_trajectory_features(
            h_q1_m, h_q2_m, h_q3_m, h_last_m_np,
            ssm_shift=ssm_shift,
            mamba_open_p=open_chat_p_m,
            n_tokens=n_toks_m,
        )
        lookahead = self.organ44_lookahead.predict(m_traj, realized_qwen_margin=float(law26_margin))
        tacr = evaluate_conformal_routing_interval(
            qwen_organ_p=float(mpu_55b["organ_p"]),
            lookahead_organ_p=float(lookahead["lookahead_organ_p"]),
            lorentz_mid_depth=0.5 * (float(hyp_probe["q_depth"]) + float(hyp_probe["m_depth"])),
            lorentz_mid_cone=str(hyp_probe["midpoint_cone"]),
            law26_margin=float(law26_margin),
        )

        # Organ 46 (Law 31): Cellular Sheaf Laplacian Consensus across all 5 sensors (0 MB GPU VRAM, <0.15 ms CPU)
        sheaf_res = self.organ46_sheaf.evaluate(
            qwen_open_p=float(open_chat_p_55),
            law26_margin=float(law26_margin),
            wire_hijack=bool(wire_probe.get("hijack_alert", False)),
            wire_conformal_p=float(wire_probe.get("conformal_p", 0.85)),
            mamba_open_p=float(open_chat_p_m),
            ssm_shift=float(ssm_shift),
            mamba_eff_conf=float(eff_mamba_conf),
            hyp_q_depth=float(hyp_probe.get("q_depth", 0.5)),
            hyp_m_depth=float(hyp_probe.get("m_depth", 0.5)),
            hyp_relation=str(hyp_probe.get("entailment_relation", "CO_CONTAINED")),
            hyp_cones_agree=bool(hyp_probe.get("cones_agree", True)),
            lookahead_open_p=1.0 - float(lookahead.get("lookahead_organ_p", 0.25)),
            lookahead_pred_margin=float(lookahead.get("predicted_qwen_margin", 0.05)),
            lookahead_dir_alert=bool(lookahead.get("lookahead_surprise_alert", False)),
            js_bits=float(log_odds.get("js_div_bits", 0.0)),
        )
        self.last_sheaf = sheaf_res

        # Organ 50 (v25.0): CORTEX Live 48-Layer Spectral X-Ray & Dual-Species Thin-Shell MRI (0 MB GPU VRAM, ~1.2 ms CPU)
        cortex_mri = self.organ50_mri.scan_turn(
            mamba_layers=mamba_all_layers,
            qwen_emb=q4_emb,
            known_sinks=tuple(int(c) for c in (self.wire_sentinel_l29.benign_sink_coords[:8] or (1031, 1627))),
        )

        return {
            "sense_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "mamba_ms": mamba_ms,
            "q4_emb_ms": q4_holder["ms"],
            "npu_ms": npu_ms,
            "npu_screen": npu_holder["screen"],
            "q4_emb": q4_emb,
            "mamba_emb": h_last_m_np,
            "qwen55b": mpu_55b,
            "mamba130m": {
                **mpu_m,
                "open_chat_p": round(open_chat_p_m, 4),
                "organ_p": round(1.0 - open_chat_p_m, 4),
                "conf": conf_m,
                "eff_conf": eff_mamba_conf,
                "ssm_shift": ssm_shift,
            },
            "log_odds": log_odds,
            "copula": copula,
            "hedge": self.copula_hedge.snapshot(),
            "hyperbolic": hyp_probe,
            "lookahead": lookahead,
            "tacr": tacr,
            "sheaf": sheaf_res,
            "cortex_mri": cortex_mri,
            "gate28": gate28,
            "rank_harmonizer": rank_res,
            "wire_probe": wire_probe,
            "trans_ssm_agree": not bool(gate28["hard_diverged"]),
            "cross_state": cross_state,
            "graded_agree": graded_agree,
        }

    def _probe_mamba_clause_cpu(self, text: str) -> dict[str, float]:
        """Fast backbone-only CPU Mamba probe (zero lm_head, 0 MB GPU VRAM) for Organ 60 clause attribution."""
        with self.cpu_lock, torch.no_grad():
            in_c = self.tok_mamba(text, return_tensors="pt", truncation=True, max_length=64)
            bb_c = self.mod_mamba.backbone(**in_c, output_hidden_states=True, use_cache=False)
            hs = bb_c.hidden_states
            h_last = hs[-1][0, -1].float()
            h_anc = self.mod_mamba.backbone.norm_f(hs[self.mamba_anchor_layer][0, -1].to(torch.bfloat16)).float()
            cos_mm = float(F.cosine_similarity(h_last.unsqueeze(0), h_anc.unsqueeze(0)).item())
            ssm_sh = max(0.0, min(1.0, max(0.0, 1.0 - max(0.0, cos_mm)) * self.mamba_shift_scale))
            if self.mpu_mamba is not None:
                mpu_c = _probe_mpu_cpu(self.mpu_mamba, h_last, temperature=self.mamba_mpu_temp)
                open_p = float(mpu_c.get("quiet_prob", 0.75))
            else:
                open_p = 0.75
        return {"open_chat_p": round(open_p, 4), "ssm_shift": round(ssm_sh, 4)}
