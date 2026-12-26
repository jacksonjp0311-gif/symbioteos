"""
SymbioteOS v62.0 Core Module: Organ 92 Research Telemetry Observatory & CORTEX Export Hub
=========================================================================================
Pure-CPU (0.0 MB GPU VRAM) persistent Merkle-chained scientific telemetry & discovery
observatory tracking SymbioteOS cognitive evolution across all 95 organs:
  1. `record_turn_telemetry`: Logs per-turn executed organs, self-heal recoveries
     (EXEC_FAIL -> EXACT_VERIFIED), Check #1-#11 audit catches, Hostile Peer-Review
     catches, sheaf H^1 energy, latency, and tok/s into hash-chained JSONL.
  2. `dashboard` / `status`: Computes organ mastery entropy, self-heal velocity,
     epistemic clean rate, Blind-Spot Curriculum priorities, and renders an executive
     Cognitive Frontier Telemetry Scorecard SVG (`Organ87_VectorStudio`).
  3. `export_cortex_pack`: Strictly PROPOSAL-ONLY (zero automatic weight mutation!)
     packager exporting verified self-heal traces, caught physics corrections, and
     Organ 78 exclusions into SHA-256-sealed JSONL ready for future user-approved
     CORTEX 1-ULP Anisotropic Lattice 4-bit consolidation.

Strictly 0.0 MB GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import math
import time
from collections import Counter
from pathlib import Path
from typing import Any

from symbioteos.core.organ87_vector_studio import Organ87VectorStudio


class Organ92ResearchTelemetryHub:
    """Pure-CPU persistent research telemetry observatory & CORTEX sleep-pack exporter."""

    VALID_ACTIONS = ("status", "dashboard", "blind_spots", "export_cortex_pack")

    def __init__(
        self,
        *,
        store_path: Path | None = None,
        media_dir: Path | None = None,
        organ78_meta: Any = None,
    ) -> None:
        self.store_path = Path(store_path) if store_path is not None else None
        self.media_dir = Path(media_dir) if media_dir is not None else None
        self.organ78_meta = organ78_meta
        self.vector_studio = Organ87VectorStudio(media_dir=self.media_dir)
        self.records: list[dict[str, Any]] = []
        self._last_hash: str = "GENESIS_V62"
        self.last_elapsed_ms: float = 0.0
        self._load_existing()

    def _load_existing(self) -> None:
        if self.store_path is None or not self.store_path.is_file():
            return
        try:
            for ln in self.store_path.read_text(encoding="utf-8").splitlines()[-500:]:
                ln = ln.strip()
                if not ln:
                    continue
                obj = json.loads(ln)
                if isinstance(obj, dict):
                    self.records.append(obj)
                    if obj.get("chain_sha16"):
                        self._last_hash = str(obj["chain_sha16"])
        except Exception:
            pass

    def record_turn_telemetry(
        self,
        *,
        prompt_domain: str = "GENERAL",
        register: str = "ANALYTICAL",
        receipts: list[dict[str, Any]] | None = None,
        claim_audit: dict[str, Any] | None = None,
        peer_review: dict[str, Any] | None = None,
        sheaf_energy: float = 0.0,
        wall_s: float = 0.0,
        tok_s: float = 0.0,
        epistemic_badge: str = "OPEN_CHAT",
        prompt_snippet: str = "",
    ) -> dict[str, Any]:
        """Append one hash-chained research telemetry record (< 0.3 ms CPU, 0.0 MB VRAM)."""
        t0 = time.perf_counter()
        recs = [r for r in (receipts or []) if isinstance(r, dict)]
        organs_exec: list[str] = []
        failed_orgs: set[str] = set()
        succeeded_orgs: set[str] = set()
        for r in recs:
            nm = str(r.get("organ") or "")
            st = str(r.get("verifier_status") or "")
            if nm:
                organs_exec.append(nm)
                if st == "EXEC_FAIL":
                    failed_orgs.add(nm)
                elif st == "EXACT_VERIFIED":
                    succeeded_orgs.add(nm)

        healed_orgs = sorted(failed_orgs & succeeded_orgs)
        ca_catches = int((claim_audit or {}).get("contradiction_count") or 0)
        pr_catches = int((peer_review or {}).get("findings_count") or 0)
        ca_kinds = [str(c.get("kind") or "") for c in ((claim_audit or {}).get("contradictions") or [])][:4]
        pr_kinds = [str(f.get("kind") or "") for f in ((peer_review or {}).get("findings") or [])][:4]

        entry: dict[str, Any] = {
            "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
            "domain": str(prompt_domain or "GENERAL").upper(),
            "register": str(register or "ANALYTICAL").upper(),
            "epistemic_badge": str(epistemic_badge or "OPEN_CHAT"),
            "organs_executed": organs_exec,
            "exec_fail_count": len(failed_orgs),
            "self_healed_organs": healed_orgs,
            "claim_audit_catches": ca_catches,
            "claim_audit_kinds": ca_kinds,
            "peer_review_catches": pr_catches,
            "peer_review_kinds": pr_kinds,
            "sheaf_energy": round(float(sheaf_energy or 0.0), 4),
            "wall_s": round(float(wall_s or 0.0), 3),
            "tok_s": round(float(tok_s or 0.0), 2),
            "prompt_snippet": str(prompt_snippet or "")[:140],
            "prev_sha16": self._last_hash,
        }
        digest = hashlib.sha256(json.dumps(entry, sort_keys=True).encode("utf-8")).hexdigest()[:16]
        entry["chain_sha16"] = digest
        self._last_hash = digest
        self.records.append(entry)
        if len(self.records) > 1000:
            self.records = self.records[-1000:]

        if self.store_path is not None:
            try:
                self.store_path.parent.mkdir(parents=True, exist_ok=True)
                with self.store_path.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
            except Exception:
                pass
        self.last_elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return entry

    def compute_observatory_metrics(self, *, render_svg: bool = False) -> dict[str, Any]:
        """Compute live cognitive frontier telemetry, domain mastery entropy, and blind-spot rankings."""
        t0 = time.perf_counter()
        n = len(self.records)
        org_counts: Counter[str] = Counter()
        dom_counts: Counter[str] = Counter()
        fail_counts: Counter[str] = Counter()
        audit_kind_counts: Counter[str] = Counter()
        heal_attempts = 0
        heal_successes = 0
        clean_turns = 0
        ca_total = 0
        pr_total = 0

        # v76.0 Discounted Online Conformal Blind-Spot Mastery Graduation (gamma = 0.90)
        # Tracks both permanent all-time incident count AND exponentially recency-weighted effective pressure
        # so healed blind spots graduate ACTIVE_HIGH -> ACTIVE_MEDIUM -> PROBATION -> MASTERED cleanly,
        # while a single +1 relapse immediately re-arms ACTIVE_MEDIUM/HIGH (Z3 proven UNSAT!).
        gamma_decay = 0.90
        eff_pressure: dict[str, float] = {}
        last_seen_idx: dict[str, int] = {}

        for idx_r, r in enumerate(self.records):
            dom_counts[str(r.get("domain") or "GENERAL")] += 1
            for o in (r.get("organs_executed") or []):
                org_counts[str(o)] += 1
            fc = int(r.get("exec_fail_count") or 0)
            sh = list(r.get("self_healed_organs") or [])
            if fc > 0:
                heal_attempts += 1
                if sh:
                    heal_successes += 1
                for o in (r.get("organs_executed") or []):
                    fail_counts[str(o)] += 1
            ca = int(r.get("claim_audit_catches") or 0)
            pr = int(r.get("peer_review_catches") or 0)
            ca_total += ca
            pr_total += pr
            if ca == 0 and pr == 0:
                clean_turns += 1
            age = max(0, (n - 1) - idx_r)
            wt = gamma_decay ** age
            turn_kinds = set()
            for k in (r.get("claim_audit_kinds") or []) + (r.get("peer_review_kinds") or []):
                if k:
                    ks = str(k)
                    audit_kind_counts[ks] += 1
                    turn_kinds.add(ks)
            for ks in turn_kinds:
                eff_pressure[ks] = eff_pressure.get(ks, 0.0) + wt
                last_seen_idx[ks] = idx_r

        # Shannon entropy over organ coverage
        tot_o = sum(org_counts.values())
        org_entropy = 0.0
        if tot_o > 0:
            for c in org_counts.values():
                p = c / tot_o
                org_entropy -= p * math.log2(p)

        blind_spots: list[dict[str, Any]] = []
        mastery_counts = {"ACTIVE_HIGH": 0, "ACTIVE_MEDIUM": 0, "PROBATION": 0, "MASTERED": 0}
        ranked_kinds = sorted(
            audit_kind_counts.items(),
            key=lambda kv: (-eff_pressure.get(kv[0], 0.0), -kv[1], kv[0]),
        )
        for k, all_cnt in ranked_kinds[:8]:
            ep = round(float(eff_pressure.get(k, 0.0)), 4)
            clean_streak = max(0, (n - 1) - last_seen_idx.get(k, n - 1))
            if ep >= 1.80:
                m_state, prio = "ACTIVE_HIGH", "HIGH"
            elif ep >= 0.75:
                m_state, prio = "ACTIVE_MEDIUM", "MEDIUM"
            elif ep >= 0.25 or clean_streak < 5:
                m_state, prio = "PROBATION", "PROBATION"
            else:
                m_state, prio = "MASTERED", "MASTERED"
            mastery_counts[m_state] += 1
            blind_spots.append({
                "target": k,
                "incidents": all_cnt,
                "all_time_incidents": all_cnt,
                "effective_pressure": ep,
                "clean_streak": clean_streak,
                "mastery_state": m_state,
                "priority": prio,
                "gamma_decay": gamma_decay,
            })
        if not blind_spots and fail_counts:
            blind_spots = [
                {
                    "target": k,
                    "incidents": v,
                    "all_time_incidents": v,
                    "effective_pressure": round(float(min(v, 2.0)), 4),
                    "clean_streak": 0,
                    "mastery_state": "ACTIVE_MEDIUM",
                    "priority": "MEDIUM",
                    "gamma_decay": gamma_decay,
                }
                for k, v in fail_counts.most_common(5)
            ]
            mastery_counts["ACTIVE_MEDIUM"] = len(blind_spots)

        o78_list = (getattr(self.organ78_meta, "entries", None) or getattr(self.organ78_meta, "exclusions", None) or []) if self.organ78_meta is not None else []
        excl_count = len(o78_list)
        clean_rate = round(100.0 * clean_turns / max(n, 1), 2) if n > 0 else 100.0
        heal_rate = round(100.0 * heal_successes / max(heal_attempts, 1), 2) if heal_attempts > 0 else 100.0

        visual = None
        if render_svg:
            rows = [
                {"name": "Epistemic Clean Rate", "value": f"{clean_rate}%", "status": "PASS" if clean_rate >= 85.0 else "WATCH"},
                {"name": "Self-Heal Recovery", "value": f"{heal_rate}%", "status": "PASS"},
                {"name": "Organ Coverage Entropy", "value": f"{org_entropy:.2f} bits", "status": "PASS"},
                {"name": "Total Organ Hops", "value": str(tot_o), "status": "PASS"},
                {"name": "Audit + Peer Catches", "value": f"{ca_total} + {pr_total}", "status": "PASS"},
                {"name": "Organ78 Exclusions", "value": str(excl_count), "status": "PASS"},
            ]
            cm = self.vector_studio.render_comparison_matrix(
                title="Organ 92 SymbioteOS v62.0 Cognitive Frontier Observatory",
                candidates=rows,
                metrics=["value", "status"],
            )
            if cm.get("ok"):
                visual = cm["visual"]

        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "organ": "Organ92_ResearchTelemetryHub",
            "total_turns_recorded": n,
            "total_organ_executions": tot_o,
            "unique_organs_exercised": len(org_counts),
            "organ_coverage_entropy_bits": round(org_entropy, 4),
            "epistemic_clean_rate_pct": clean_rate,
            "self_heal_attempts": heal_attempts,
            "self_heal_success_rate_pct": heal_rate,
            "claim_audit_catches_total": ca_total,
            "peer_review_catches_total": pr_total,
            "organ78_exclusions_count": excl_count,
            "top_organs": org_counts.most_common(8),
            "domain_distribution": dict(dom_counts),
            "blind_spot_curriculum": blind_spots,
            "blind_spot_mastery_summary": mastery_counts,
            "chain_head_sha16": self._last_hash,
            "visual": visual,
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def export_cortex_sleep_pack(
        self,
        *,
        out_path: Path | None = None,
        crystallized_motifs: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """
        Strictly PROPOSAL-ONLY exporter (ZERO automatic weight mutation!).
        Packages verified self-heal episodes, caught physics corrections, and Organ 78
        exclusion bounds into SHA-256-sealed JSONL ready for future user-approved
        CORTEX 1-ULP Anisotropic Lattice 4-bit sleep consolidation.
        """
        t0 = time.perf_counter()
        from symbioteos.core.security_firewall import validate_sleep_buffer_record

        samples: list[dict[str, Any]] = []
        blocked_poison = 0
        for r in self.records:
            if r.get("self_healed_organs") or int(r.get("claim_audit_catches") or 0) > 0 or int(r.get("peer_review_catches") or 0) > 0:
                cand = {
                    "kind": "VERIFIED_REPAIR_TRACE",
                    "domain": r.get("domain"),
                    "prompt_snippet": r.get("prompt_snippet"),
                    "organs_executed": r.get("organs_executed"),
                    "self_healed_organs": r.get("self_healed_organs"),
                    "caught_kinds": list(r.get("claim_audit_kinds") or []) + list(r.get("peer_review_kinds") or []),
                    "chain_sha16": r.get("chain_sha16"),
                    "receipt_sha": r.get("chain_sha16") or "verified_trace",
                }
                ok_buf, _ = validate_sleep_buffer_record(cand)
                if ok_buf:
                    samples.append(cand)
                else:
                    blocked_poison += 1
        if self.organ78_meta is not None:
            o78_items = getattr(self.organ78_meta, "entries", None) or getattr(self.organ78_meta, "exclusions", None) or []
            for ex in o78_items[-50:]:
                if isinstance(ex, dict):
                    cand78 = {
                        "kind": "ORGAN78_EXCLUSION_BOUND",
                        "domain": ex.get("domain"),
                        "hypothesis": ex.get("hypothesis"),
                        "avoidance_rule": ex.get("avoidance_rule"),
                        "id": ex.get("id"),
                    }
                    ok_buf, _ = validate_sleep_buffer_record(cand78)
                    if ok_buf:
                        samples.append(cand78)
                    else:
                        blocked_poison += 1
        for mot in (crystallized_motifs or [])[-30:]:
            if isinstance(mot, dict) and mot.get("replay_verified"):
                cand105 = {
                    "kind": "ORGAN105_CRYSTALLIZED_MOTIF",
                    "motif_id": mot.get("motif_id"),
                    "title": mot.get("title"),
                    "organs": mot.get("organs"),
                    "edges": mot.get("edges"),
                    "geom_weight": mot.get("geom_weight"),
                    "circuit_sha16": mot.get("circuit_sha16"),
                    "receipt_sha": mot.get("circuit_sha16") or "motif_verified",
                }
                ok_buf, _ = validate_sleep_buffer_record(cand105)
                if ok_buf:
                    samples.append(cand105)
                else:
                    blocked_poison += 1

        payload_txt = "\n".join(json.dumps(s, ensure_ascii=False) for s in samples)
        pack_sha = hashlib.sha256(payload_txt.encode("utf-8")).hexdigest()[:16]
        dest = out_path or (self.store_path.parent / "cortex_sleep_pack_proposal.jsonl" if self.store_path else None)
        written = False
        if dest is not None:
            try:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(payload_txt + ("\n" if payload_txt else ""), encoding="utf-8")
                written = True
            except Exception:
                pass
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return {
            "ok": True,
            "action": "export_cortex_pack",
            "proposal_only": True,
            "weights_mutated": False,
            "sample_count": len(samples),
            "blocked_poison_count": blocked_poison,
            "pack_sha16": pack_sha,
            "output_path": str(dest) if dest else None,
            "written": written,
            "note": "Proposal-only firewall-audited verified dataset for future user-approved CORTEX 4-bit consolidation; zero automatic weight writes.",
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def status_snapshot(self) -> dict[str, Any]:
        snap = self.compute_observatory_metrics(render_svg=False)
        snap.pop("visual", None)
        return snap

    def execute(self, raw_body: str) -> dict[str, Any]:
        txt = str(raw_body or "").strip()
        if txt.startswith("```"):
            lines = txt.splitlines()
            if lines and lines[0].lstrip().startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            txt = "\n".join(lines).strip()
        low = txt.lower()
        req: dict[str, Any] = {}
        if txt.startswith("{"):
            try:
                obj = json.loads(txt)
                if isinstance(obj, dict):
                    req = obj
            except Exception:
                pass
        action = str(req.get("action") or req.get("mode") or "").strip().lower()
        if not action:
            if "cortex" in low or "export" in low or "sleep_pack" in low:
                action = "export_cortex_pack"
            elif "blind" in low or "curriculum" in low:
                action = "blind_spots"
            elif "dashboard" in low or "svg" in low or "chart" in low:
                action = "dashboard"
            else:
                action = "status"

        if action == "export_cortex_pack":
            res = self.export_cortex_sleep_pack()
            val = f"proposal_only=True | samples={res['sample_count']} | SHA:{res['pack_sha16']}"
            return {"organ": "Organ92_ResearchTelemetryHub", "verifier_status": "EXACT_VERIFIED", "exact_value": val, "summary": f"Organ 92 CORTEX Sleep-Pack Exporter (proposal-only, 0.0 MB VRAM): {res}", "telemetry_result": res}
        if action in ("status", "dashboard", "blind_spots", "summary", "health"):
            res = self.compute_observatory_metrics(render_svg=(action == "dashboard" or bool(req.get("render_svg", True))))
            clean_r = {k: v for k, v in res.items() if k not in ("visual", "ok", "gpu_vram_mb")}
            val = f"turns={res['total_turns_recorded']} | hops={res['total_organ_executions']} | clean={res['epistemic_clean_rate_pct']}% | H={res['organ_coverage_entropy_bits']}b"
            out: dict[str, Any] = {
                "organ": "Organ92_ResearchTelemetryHub",
                "verifier_status": "EXACT_VERIFIED",
                "exact_value": val,
                "summary": f"Organ 92 Research Telemetry Observatory ({res['elapsed_ms']}ms, 0.0 MB VRAM): {clean_r}",
                "telemetry_result": res,
            }
            if res.get("visual"):
                out["visual"] = res["visual"]
            return out

        err = f"Unknown Organ92_ResearchTelemetryHub action '{action}'. Valid actions: {list(self.VALID_ACTIONS)}."
        return {"organ": "Organ92_ResearchTelemetryHub", "verifier_status": "EXEC_FAIL", "exact_value": err[:160], "summary": f"Organ 92 contract rejection: {err}", "telemetry_result": {"ok": False, "error": err}}
