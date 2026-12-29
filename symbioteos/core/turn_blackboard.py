"""
SymbioteOS v51.1 Core Module: Typed Cross-Organ Turn & Session Blackboard
=========================================================================
Pure-CPU (0.0 MB GPU VRAM) structured working memory shared across chained
organ hops (Hop 0 -> Hop 4) and carried safely across turns within a session.

Instead of flattening exact organ outputs into lossy prose between hops, every
verified organ writes a compact, SHA-pinned typed record into its domain slot:
  - `chemistry`: formula, SMILES, MW, LogP, TPSA, QED, Lipinski, MMFF94 energy
  - `lattice`: crystal structure (BCC/FCC/HCP/diamond), coordination, APF,
    interstitial site ratios, unit-cell atomic coordinates
  - `biology`: sequence length, GC%, ORFs, Tm, CRISPR PAM count, kinetics
  - `quantum`: preset, qubits, purity, S_vn, CHSH S, fidelity, Bloch vector
  - `causal`: backdoor set, naive vs do(X) effect, sign reversal, Nash/CVXPY
  - `formal_math`: exact verified value/expression from Organ 16/17/19/20/76/72
  - `visual`: latest Organ 69 asset metadata + Organ 70 verified pixel observation

Downstream hops receive a compact `[TURN BLACKBOARD]` summary, and visual organs
(`Organ69_Imagine`, `Organ38_ChartPlotter`, `Organ39_DiagramSVG`) automatically
inherit verified scientific/geometric constraints computed earlier in the turn.

Zero GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any


@dataclass
class BlackboardSlot:
    slot_kind: str
    organ: str
    turn_id: int
    hop: int
    verifier_status: str
    sha12: str
    exact_value: str
    fields: dict[str, Any] = field(default_factory=dict)
    visual_cue: str = ""
    cytokines: list[str] = field(default_factory=list)
    ts: float = field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        return {
            "slot_kind": self.slot_kind,
            "organ": self.organ,
            "turn_id": self.turn_id,
            "hop": self.hop,
            "verifier_status": self.verifier_status,
            "sha12": self.sha12,
            "exact_value": self.exact_value[:160],
            "fields": self.fields,
            "visual_cue": self.visual_cue[:220],
            "cytokines": list(self.cytokines[:6]),
            "ts": round(self.ts, 2),
        }


class TypedTurnBlackboard:
    """Structured cross-organ working memory unifying chained hops on pure CPU."""

    def __init__(self, *, max_history: int = 24) -> None:
        self.active_turn_id: int = 0
        self.turn_slots: dict[str, BlackboardSlot] = {}
        self.session_slots: dict[str, BlackboardSlot] = {}
        self.turn_cytokines: list[str] = []
        self.reflex_arcs: list[dict[str, Any]] = []
        self.history: deque[dict[str, Any]] = deque(maxlen=max(8, int(max_history)))
        self.writes_total: int = 0
        self.visual_enrichments_total: int = 0

    def begin_turn(self, turn_id: int) -> None:
        self.active_turn_id = int(turn_id)
        self.turn_slots.clear()
        self.turn_cytokines.clear()
        self.reflex_arcs.clear()

    def record_reflex_arc(self, arc: dict[str, Any]) -> None:
        if not isinstance(arc, dict):
            return
        self.reflex_arcs.append({
            "src_organ": str(arc.get("src_organ") or ""),
            "dst_organ": str(arc.get("dst_organ") or ""),
            "cytokine": str(arc.get("cytokine") or ""),
            "verifier_status": str(arc.get("verifier_status") or ""),
            "exact_value": str(arc.get("exact_value") or "")[:140],
            "elapsed_ms": float(arc.get("elapsed_ms") or 0.0),
            "sha12": str(arc.get("sha12") or ""),
        })
        if len(self.reflex_arcs) > 16:
            self.reflex_arcs = self.reflex_arcs[-16:]

    @staticmethod
    def _classify_slot(organ_name: str, organ_res: dict[str, Any]) -> str:
        org = str(organ_name or "").lower()
        if "organ116" in org or "proteom" in org or "foldlab" in org:
            return "proteomics"
        if "organ115" in org or "quantecon" in org or "mechanism" in org:
            return "quant_econ"
        if "organ114" in org or "structuralmech" in org or "thermal" in org:
            return "structural_thermal"
        if "organ113" in org or "crypto" in org or "pqc" in org:
            return "crypto_pqc"
        if "organ112" in org or "controlrobotics" in org or "aerolab" in org:
            return "control_aero"
        if "organ111" in org or "clinical" in org or "neuro" in org:
            return "clinical_neuro"
        if "organ110" in org or "silicon" in org or "electronics" in org:
            return "silicon_ee"
        if "organ109" in org or "holonomy" in org or "gauge" in org:
            return "gauge_holonomy"
        if "organ108" in org or "infogame" in org or "topology" in org:
            return "info_topology"
        if "organ107" in org or "livingorganism" in org:
            return "living_organism"
        if "organ106" in org or "genomics" in org or "rnalab" in org:
            return "genomics_rna"
        if "organ102" in org or "formalproof" in org:
            return "formal_proof"
        if "organ97" in org or "forensic" in org:
            return "forensic_audit"
        if "organ84" in org or "optics" in org or "photonics" in org:
            return "optics"
        if "organ85" in org or "astro" in org or "orbital" in org:
            return "orbital"
        if "organ86" in org or "materials" in org:
            return "materials"
        if "organ73" in org or "chem" in org:
            if isinstance(organ_res.get("lattice"), dict):
                return "lattice"
            return "chemistry"
        if "organ74" in org or "bio" in org:
            return "biology"
        if "organ75" in org or "quantum" in org:
            return "quantum"
        if "organ77" in org or "causal" in org:
            return "causal"
        if "organ69" in org or "imagine" in org or "organ70" in org or "sight" in org or "organ87" in org or "vector" in org:
            return "visual"
        if "organ78" in org or "isomorph" in org or "exclusion" in org:
            return "meta_science"
        return "formal_math"

    @staticmethod
    def _extract_fields_and_cue(slot_kind: str, organ_res: dict[str, Any]) -> tuple[dict[str, Any], str]:
        fields: dict[str, Any] = {}
        cue = ""
        ev = str(organ_res.get("exact_value") or "").strip()

        if slot_kind == "lattice" and isinstance(organ_res.get("lattice"), dict):
            lat = organ_res["lattice"]
            fields = {
                "structure": lat.get("structure"),
                "host_atom": lat.get("host_atom"),
                "solute_atom": lat.get("solute_atom"),
                "coordination_number": lat.get("coordination_number"),
                "atoms_per_cell": lat.get("atoms_per_cell"),
                "packing_fraction": lat.get("packing_fraction"),
                "lattice_const_angstrom": lat.get("lattice_const_angstrom"),
                "octahedral_ratio": lat.get("octahedral_ratio"),
                "tetrahedral_ratio": lat.get("tetrahedral_ratio"),
            }
            cue = (
                f"exact {lat.get('structure')} crystal lattice ({lat.get('host_atom')} host atoms, "
                f"CN={lat.get('coordination_number')}, APF={lat.get('packing_fraction')}, "
                f"a={lat.get('lattice_const_angstrom')} A"
                + (f", smaller interstitial {lat.get('solute_atom')} atoms in octahedral/tetrahedral voids" if lat.get("solute_atom") else "")
                + ")"
            )
        elif slot_kind == "chemistry":
            chem = organ_res.get("chem_result") if isinstance(organ_res.get("chem_result"), dict) else (
                organ_res.get("chem_data") if isinstance(organ_res.get("chem_data"), dict) else {}
            )
            key_map = (
                ("formula", "formula"),
                ("smiles", "canonical_smiles"),
                ("mw", "molecular_weight"),
                ("logp", "logp"),
                ("tpsa", "tpsa"),
                ("qed", "qed"),
                ("lipinski_pass", "lipinski_pass"),
                ("mmff94_kcal_mol", "mmff94_energy_kcal_mol"),
                ("balanced_equation", "balanced_equation"),
            )
            for out_k, src_k in key_map:
                val = chem.get(src_k, chem.get(out_k))
                if val is not None:
                    fields[out_k] = val
            if fields.get("formula"):
                cue = f"scientifically accurate 3D molecular structure of {fields['formula']} (MW={fields.get('mw')}, QED={fields.get('qed')})"
        elif slot_kind == "biology":
            bio = organ_res.get("bio_result") if isinstance(organ_res.get("bio_result"), dict) else (
                organ_res.get("bio_data") if isinstance(organ_res.get("bio_data"), dict) else {}
            )
            for k in ("length_nt", "gc_pct", "tm_c", "pam_sites", "orfs", "vmax", "km"):
                if k in bio and bio[k] is not None:
                    fields[k] = bio[k]
            if fields.get("length_nt"):
                cue = f"biologically accurate nucleic acid visualization ({fields['length_nt']} nt, GC={fields.get('gc_pct')}%)"
        elif slot_kind == "quantum":
            qd = organ_res.get("quantum_result") if isinstance(organ_res.get("quantum_result"), dict) else (
                organ_res.get("quantum_data") if isinstance(organ_res.get("quantum_data"), dict) else {}
            )
            for k in ("preset", "n_qubits", "purity", "entropy_bits", "chsh_s", "fidelity"):
                if k in qd and qd[k] is not None:
                    fields[k] = qd[k]
            if fields.get("preset"):
                cue = f"quantum state visualization of {fields['preset']} ({fields.get('n_qubits')} qubits, purity={fields.get('purity')}, CHSH={fields.get('chsh_s')})"
        elif slot_kind == "causal":
            cd = organ_res.get("causal_result") if isinstance(organ_res.get("causal_result"), dict) else (
                organ_res.get("causal_data") if isinstance(organ_res.get("causal_data"), dict) else {}
            )
            for k in ("treatment", "outcome", "backdoor_set", "naive_diff", "do_ate", "sign_reversal"):
                if k in cd and cd[k] is not None:
                    fields[k] = cd[k]
        elif slot_kind == "visual":
            asset = organ_res.get("imagine_asset") if isinstance(organ_res.get("imagine_asset"), dict) else {}
            sight = organ_res.get("organ70_sight") if isinstance(organ_res.get("organ70_sight"), dict) else asset.get("organ70_sight") or {}
            if asset:
                fields["asset_id"] = asset.get("id")
                fields["filename"] = asset.get("filename")
                fields["pack_id"] = asset.get("pack_id")
                fields["size"] = f"{asset.get('width', '?')}x{asset.get('height', '?')}"
                vc = asset.get("visual_critic") or {}
                if isinstance(vc, dict) and vc.get("quality_score") is not None:
                    fields["quality_score"] = vc.get("quality_score")
            if isinstance(sight, dict) and sight.get("ok"):
                fields["prompt_match"] = sight.get("prompt_match_score")
                fields["observed_scene"] = str(sight.get("observed_scene") or "")[:180]
        elif slot_kind == "proteomics":
            res_obj = organ_res.get("result") if isinstance(organ_res.get("result"), dict) else {}
            sub_list = res_obj.get("results") if isinstance(res_obj.get("results"), list) else ([res_obj] if res_obj else [])
            fs_hits: dict[str, list[str]] = {}
            for item in sub_list:
                if not isinstance(item, dict):
                    continue
                act = str(item.get("action") or "").lower()
                if act == "foldseek_search" and isinstance(item.get("hits"), list) and item["hits"]:
                    db_k = str(item.get("database") or "db")
                    fs_hits[db_k] = [
                        (
                            f"{h.get('target')}"
                            + (f"[{str(h.get('title'))[:40]}]" if h.get("title") else "")
                            + f"({round(100.0 * float(h.get('seq_identity', 0.0)), 1)}%,E={float(h.get('evalue', 0.0)):.2e})"
                        )
                        for h in item["hits"][:3]
                        if isinstance(h, dict)
                    ]
                elif act == "holonomy_hinges":
                    fields["hinge_peak_deg"] = item.get("peak_local_so3_twist_deg")
                    fields["hinge_res"] = item.get("peak_hinge_residue_idx")
                elif act == "pocket_topology":
                    fields["pocket_beta1"] = item.get("betti_1_cavities")
                    fields["fiedler_lambda2"] = item.get("fiedler_rigidity_lambda2")
                elif act == "foldseek_status" and isinstance(item.get("databases_detected"), dict):
                    fields["dbs"] = sorted(item["databases_detected"].keys())
            if fs_hits:
                fields["foldseek_hits"] = fs_hits
            if not fields and ev:
                fields["exact_value"] = ev[:360]
        else:
            fields["exact_value"] = ev[:360]

        if not fields and ev:
            fields["exact_value"] = ev[:360]
        return fields, cue

    def ingest_organ_result(
        self,
        organ_res: dict[str, Any] | None,
        *,
        hop: int = 0,
        turn_id: int | None = None,
        cytokines: list[str] | None = None,
    ) -> BlackboardSlot | None:
        if not isinstance(organ_res, dict):
            return None
        cy_list = [str(c) for c in (cytokines or []) if c]
        for cy in cy_list:
            if cy not in self.turn_cytokines:
                self.turn_cytokines.append(cy)
        vstat = str(organ_res.get("verifier_status") or "NONE").upper()
        if vstat not in ("EXACT_VERIFIED", "AMBIGUOUS", "UNSAT"):
            return None
        org = str(organ_res.get("organ") or "UnknownOrgan")
        tid = int(turn_id if turn_id is not None else self.active_turn_id)
        slot_kind = self._classify_slot(org, organ_res)
        ev = str(organ_res.get("exact_value") or "").strip()
        fields, cue = self._extract_fields_and_cue(slot_kind, organ_res)
        raw_sig = json.dumps({"o": org, "k": slot_kind, "v": ev[:160], "f": fields}, sort_keys=True, default=str)
        sha12 = hashlib.sha256(raw_sig.encode("utf-8")).hexdigest()[:12]
        slot = BlackboardSlot(
            slot_kind=slot_kind,
            organ=org,
            turn_id=tid,
            hop=int(hop),
            verifier_status=vstat,
            sha12=sha12,
            exact_value=ev[:360],
            fields=fields,
            visual_cue=cue,
            cytokines=cy_list,
        )
        self.turn_slots[slot_kind] = slot
        self.session_slots[slot_kind] = slot
        self.history.append(slot.to_dict())
        self.writes_total += 1
        return slot

    def format_hop_context(self, *, max_chars: int = 760) -> str:
        """Compact typed summary of verified turn-blackboard slots and active Bio-Network reflex arcs."""
        if not self.turn_slots and not self.reflex_arcs:
            return ""
        parts: list[str] = []
        for kind, slot in self.turn_slots.items():
            f_str = json.dumps(slot.fields, default=str)
            if len(f_str) > 240:
                f_str = f_str[:237] + "..."
            parts.append(f"{kind}({slot.organ}#h{slot.hop}, sha={slot.sha12}): {f_str}")
        if self.reflex_arcs:
            arc_txt = "; ".join(
                f"{a['src_organ']}--[{a['cytokine']}]-->{a['dst_organ']}({a['verifier_status']}: {a['exact_value'][:80]})"
                for a in self.reflex_arcs[-4:]
            )
            parts.append(f"bio_reflex_arcs: {arc_txt}")
        joined = " | ".join(parts)
        if len(joined) > max_chars:
            joined = joined[: max_chars - 3] + "..."
        return f"[TURN BLACKBOARD (Typed Verified State)]: {joined}"

    def format_session_provenance(
        self,
        *,
        max_slots: int = 5,
        max_turn_age: int = 6,
        max_chars: int = 1200,
        user_message: str = "",
    ) -> str:
        """
        Compact cross-turn provenance ledger of recent verified organ receipts from prior turns.
        v92.0+ Relevance-Gated: prevents echoing stale prior-turn physics receipts (e.g. optical
        cavity numbers) into unrelated philosophical or architecture turns unless the user asks
        about provenance/prior turns/cross-turn synthesis OR shares domain tokens with that slot.
        """
        if not self.session_slots:
            return ""
        cur_tid = int(self.active_turn_id)
        msg_low = str(user_message or "").strip().lower()
        provenance_ask = any(
            k in msg_low
            for k in (
                "where did", "how did you get", "previous", "prior", "last turn",
                "earlier", "turn 1", "turn 2", "both turns", "from turn",
                "did you invent", "invented", "made up", "synthesize", "combine",
                "receipt", "provenance", "fabricat", "hallucinat", "verify", "audit", "source",
                "smarter", "base model", "base qwen", "frozen", "weights", "scaffolding",
                "local", "database", "foldseek", "prostt5", "protein", "dossier",
            )
        )
        msg_tokens = {w for w in msg_low.replace("-", " ").replace("/", " ").split() if len(w) >= 4}
        candidates: list[BlackboardSlot] = []
        for kind, slot in self.session_slots.items():
            if kind in self.turn_slots and slot.turn_id == cur_tid:
                continue
            age = (cur_tid - int(slot.turn_id)) if cur_tid > 0 else 0
            if cur_tid > 0 and (age <= 0 or age > int(max_turn_age)):
                continue
            if msg_low and (not provenance_ask):
                slot_blob = f"{slot.slot_kind} {slot.organ} {json.dumps(slot.fields, default=str)}".lower()
                if not any(tok in slot_blob for tok in msg_tokens):
                    continue
            candidates.append(slot)
        if not candidates:
            return ""
        candidates.sort(key=lambda s: (int(s.turn_id), float(s.ts)), reverse=True)
        parts: list[str] = []
        for slot in candidates[: max(1, int(max_slots))]:
            age = max(1, cur_tid - int(slot.turn_id)) if cur_tid > 0 else 1
            f_str = json.dumps(slot.fields, default=str)
            if len(f_str) > 320:
                f_str = f_str[:317] + "..."
            parts.append(
                f"{slot.slot_kind}({slot.organ}, T-{age}, {slot.verifier_status}, sha={slot.sha12}): {f_str}"
            )
        joined = " | ".join(parts)
        if len(joined) > max_chars:
            joined = joined[: max_chars - 3] + "..."
        return (
            "[RECENT SESSION VERIFIED RECEIPTS (Cross-Turn Blackboard Provenance: "
            "the metrics below WERE computed and verified by live local organs in recent turns; "
            "NEVER falsely confess fabrication for values listed here, while still separating "
            "conceptual choices/training knowledge from exact organ outputs)]: "
            f"{joined}"
        )

    def enrich_visual_payload(self, raw_payload: str | dict[str, Any]) -> str | dict[str, Any]:
        """
        Thread verified scientific/geometric cues computed earlier in the SAME turn
        into an Organ69_Imagine call so visuals respect exact CPU-computed geometry.
        """
        cues = [
            sl.visual_cue
            for k, sl in self.turn_slots.items()
            if k in ("lattice", "chemistry", "biology", "quantum") and sl.visual_cue
        ]
        if not cues:
            return raw_payload
        cue_str = "; ".join(cues[:2])
        clean_suffix = f"grounded in {cue_str}, clean text-free 3D render with zero embedded text labels"
        if isinstance(raw_payload, dict):
            req = dict(raw_payload)
            p = str(req.get("prompt") or "").strip()
            if p and cue_str.lower() not in p.lower():
                req["prompt"] = f"{p}, {clean_suffix}"
                self.visual_enrichments_total += 1
            return req
        txt = str(raw_payload or "").strip()
        if txt.startswith("{"):
            try:
                obj = json.loads(txt)
                if isinstance(obj, dict) and obj.get("prompt"):
                    p = str(obj["prompt"]).strip()
                    if cue_str.lower() not in p.lower():
                        obj["prompt"] = f"{p}, {clean_suffix}"
                        self.visual_enrichments_total += 1
                    return json.dumps(obj)
            except Exception:
                pass
        if txt and txt.lower() not in ("status", "upscale") and cue_str.lower() not in txt.lower():
            self.visual_enrichments_total += 1
            return f"{txt}, {clean_suffix}"
        return raw_payload

    def snapshot(self) -> dict[str, Any]:
        return {
            "active_turn_id": self.active_turn_id,
            "writes_total": self.writes_total,
            "visual_enrichments_total": self.visual_enrichments_total,
            "turn_slots": {k: v.to_dict() for k, v in self.turn_slots.items()},
            "session_slots": {k: v.to_dict() for k, v in self.session_slots.items()},
            "turn_cytokines": list(self.turn_cytokines),
            "reflex_arcs": list(self.reflex_arcs),
            "recent_writes": list(self.history)[-8:],
            "gpu_vram_mb": 0.0,
        }
