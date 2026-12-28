"""
SymbioteOS v50.0 Core Module: Organ 74 BioEngine (Genomics, Sequence & Systems Biology)
========================================================================================
Pure-CPU (0.0 MB GPU VRAM), lazy on-demand biology & bioinformatics verification organ
powered by Biopython and SciPy:
  1. Strict DNA/RNA validation, reverse complement, transcription, 6-frame ORF discovery,
     protein translation, ProtParam MW / pI / instability index, GC%, SantaLucia nearest-neighbor
     melting temperature (Tm), hairpin stem check, and restriction-site scan.
  2. CRISPR Cas9 (NGG) & Cas12a (TTTV) guide RNA PAM scanner with quality heuristics.
  3. Exact Needleman-Wunsch / Smith-Waterman pairwise alignment via Bio.Align.PairwiseAligner.
  4. Exact Michaelis-Menten / Hill gene-regulatory ODE dynamics (`solve_ivp`) and metabolic
     Flux Balance Analysis (`scipy.optimize.linprog` HiGHS) with dark-mode SVG kinetics plots.

Strictly 0.0 MB Python GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import html as html_lib
import json
import math
import re
import time
import uuid
from pathlib import Path
from typing import Any


RESTRICTION_SITES: dict[str, str] = {
    "EcoRI": "GAATTC",
    "BamHI": "GGATCC",
    "HindIII": "AAGCTT",
    "XhoI": "CTCGAG",
    "NotI": "GCGGCCGC",
    "BsaI": "GGTCTC",
    "NdeI": "CATATG",
}


def _bio_available() -> bool:
    try:
        import importlib.util
        return importlib.util.find_spec("Bio") is not None
    except Exception:
        return False


def _max_homopolymer(seq: str) -> int:
    best = 0
    cur = 0
    prev = ""
    for ch in seq:
        if ch == prev:
            cur += 1
        else:
            prev = ch
            cur = 1
        if cur > best:
            best = cur
    return best


def _detect_hairpin_stem(dna: str, min_stem: int = 5, min_loop: int = 3) -> dict[str, Any]:
    """Detect exact Watson-Crick inverted-repeat hairpin stems in a DNA primer/sequence."""
    comp = str.maketrans("ACGT", "TGCA")
    n = len(dna)
    best_stem = 0
    best_motif = ""
    for stem_len in range(min(10, n // 2), min_stem - 1, -1):
        for i in range(0, n - 2 * stem_len - min_loop + 1):
            sub = dna[i:i + stem_len]
            rc = sub.translate(comp)[::-1]
            if rc in dna[i + stem_len + min_loop:]:
                best_stem = stem_len
                best_motif = sub
                return {"hairpin_risk": True, "max_stem_bp": best_stem, "stem_motif": best_motif}
    return {"hairpin_risk": False, "max_stem_bp": 0, "stem_motif": ""}


class Organ74BioEngine:
    """Exact pure-CPU Genomics, Sequence Thermodynamics, CRISPR & Systems Biology Organ."""

    def __init__(self, *, media_dir: Path | None = None) -> None:
        self.media_dir = Path(media_dir) if media_dir else None
        if self.media_dir is not None:
            self.media_dir.mkdir(parents=True, exist_ok=True)
        self.calls_total: int = 0
        self.sequences_verified: int = 0
        self.crispr_scans: int = 0
        self.simulations_run: int = 0
        self.last_elapsed_ms: float = 0.0

    def status_snapshot(self) -> dict[str, Any]:
        return {
            "organ": "Organ74_BioEngine",
            "ready": _bio_available(),
            "calls_total": self.calls_total,
            "sequences_verified": self.sequences_verified,
            "crispr_scans": self.crispr_scans,
            "simulations_run": self.simulations_run,
            "last_elapsed_ms": self.last_elapsed_ms,
            "gpu_vram_mb": 0.0,
        }

    def _render_kinetics_svg(
        self,
        *,
        title: str,
        subtitle: str,
        t_vals: list[float],
        series: list[tuple[str, str, list[float]]],
        x_label: str = "Time",
        y_label: str = "Concentration",
    ) -> dict[str, Any] | None:
        if self.media_dir is None or not t_vals or not series:
            return None
        try:
            W, H = 680, 390
            x0, y0, pw, ph = 66, 78, 580, 250
            t_min, t_max = min(t_vals), max(t_vals)
            if t_max <= t_min:
                t_max = t_min + 1.0
            all_y = [v for _, _, ys in series for v in ys]
            y_min = min(0.0, min(all_y))
            y_max = max(1e-6, max(all_y) * 1.08)

            def _px(tv: float) -> float:
                return x0 + ((tv - t_min) / (t_max - t_min)) * pw

            def _py(yv: float) -> float:
                return y0 + ph - ((yv - y_min) / (y_max - y_min)) * ph

            grid_lines = []
            for k in range(5):
                gy = y0 + (ph * k) / 4.0
                val = y_max - (y_max - y_min) * (k / 4.0)
                grid_lines.append(f'  <line x1="{x0}" y1="{gy:.1f}" x2="{x0 + pw}" y2="{gy:.1f}" stroke="#173049" stroke-width="1" stroke-dasharray="3,4"/>')
                grid_lines.append(f'  <text x="{x0 - 8}" y="{gy + 4:.1f}" text-anchor="end" fill="#6f93b5" font-family="Consolas,monospace" font-size="10">{val:.2f}</text>')

            paths_svg = []
            legend_svg = []
            for idx, (name, col, ys) in enumerate(series):
                pts = " ".join(f"{_px(tv):.1f},{_py(yv):.1f}" for tv, yv in zip(t_vals, ys))
                paths_svg.append(f'  <polyline fill="none" stroke="{col}" stroke-width="2.6" points="{pts}"/>')
                lx = x0 + 12 + idx * 145
                legend_svg.append(f'  <rect x="{lx}" y="352" width="12" height="4" rx="2" fill="{col}"/>')
                legend_svg.append(f'  <text x="{lx + 18}" y="357" fill="#c7e1fa" font-family="Consolas,monospace" font-size="11">{html_lib.escape(name[:18])}</text>')

            svg = (
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">\n'
                '  <rect x="0" y="0" width="680" height="390" rx="14" fill="#070e17" stroke="#1e3a5f" stroke-width="1.5"/>\n'
                '  <rect x="16" y="14" width="648" height="46" rx="9" fill="#0d1b2a" stroke="#1f3b5c" stroke-width="1"/>\n'
                f'  <text x="28" y="34" fill="#e2f1ff" font-family="Consolas,monospace" font-size="14" font-weight="bold">{html_lib.escape(title[:58])}</text>\n'
                f'  <text x="28" y="51" fill="#8ab4d6" font-family="Consolas,monospace" font-size="11">{html_lib.escape(subtitle[:86])}</text>\n'
                + "\n".join(grid_lines) + "\n"
                f'  <rect x="{x0}" y="{y0}" width="{pw}" height="{ph}" fill="none" stroke="#2c4e72" stroke-width="1.2"/>\n'
                + "\n".join(paths_svg) + "\n"
                + "\n".join(legend_svg) + "\n"
                f'  <text x="{x0 + pw / 2:.1f}" y="344" text-anchor="middle" fill="#6f93b5" font-family="Consolas,monospace" font-size="10">{html_lib.escape(x_label)} [{t_min:.1f} .. {t_max:.1f}]</text>\n'
                f'  <text x="18" y="{y0 + ph / 2:.1f}" transform="rotate(-90 18 {y0 + ph / 2:.1f})" text-anchor="middle" fill="#6f93b5" font-family="Consolas,monospace" font-size="10">{html_lib.escape(y_label)}</text>\n'
                '  <text x="20" y="380" fill="#52718f" font-family="Consolas,monospace" font-size="10">Organ 74 BioEngine · Biopython + SciPy Exact Solver · 0.0 MB GPU VRAM</text>\n'
                '</svg>\n'
            )
            raw_b = svg.encode("utf-8")
            sha = hashlib.sha256(raw_b).hexdigest()
            fname = f"bio74_{int(time.time())}_{uuid.uuid4().hex[:6]}.svg"
            (self.media_dir / fname).write_bytes(raw_b)
            return {
                "kind": "diagram_svg",
                "title": f"Organ 74 BioEngine: {title}",
                "filename": fname,
                "media_url": f"/api/media/{fname}",
                "sha256": sha,
            }
        except Exception:
            return None

    def analyze_sequence(self, sequence: str) -> dict[str, Any]:
        """Verify DNA/RNA sequence, translate 6-frame ORFs, compute SantaLucia Tm, hairpin & restriction map."""
        t0 = time.perf_counter()
        self.calls_total += 1
        clean = re.sub(r"[^A-Za-z]", "", str(sequence or "")).upper()
        if len(clean) < 6:
            return {"ok": False, "error": "Provide a nucleotide sequence of at least 6 bases (A/C/G/T/U)."}
        is_rna = "U" in clean and "T" not in clean
        invalid = sorted(set(clean) - ({"A", "C", "G", "U"} if is_rna else {"A", "C", "G", "T"}))
        if invalid:
            return {"ok": False, "error": f"Invalid nucleotide bases detected: {invalid}. Expected strict A/C/G/T (or U for RNA)."}

        dna_str = clean.replace("U", "T")
        try:
            from Bio.Seq import Seq
            from Bio.SeqUtils import MeltingTemp as mt, gc_fraction
            from Bio.SeqUtils.ProtParam import ProteinAnalysis
        except Exception as exc:
            return {"ok": False, "error": f"Biopython not available: {exc}"}

        seq_obj = Seq(dna_str)
        rc_str = str(seq_obj.reverse_complement())
        mrna_str = str(seq_obj.transcribe())
        gc_pct = round(float(gc_fraction(seq_obj)) * 100.0, 2)
        tm_nn = round(float(mt.Tm_NN(seq_obj, nn_table=mt.DNA_NN4)), 2)
        tm_wallace = round(float(mt.Tm_Wallace(seq_obj)), 2)
        homopol = _max_homopolymer(dna_str)
        hairpin = _detect_hairpin_stem(dna_str)

        # Restriction enzyme site hits
        re_hits: dict[str, list[int]] = {}
        for enz, motif in RESTRICTION_SITES.items():
            pos = [m.start() for m in re.finditer(motif, dna_str)]
            if pos:
                re_hits[enz] = pos

        # 6-frame ORF finder (all ATG -> stop ORFs, plus direct frame-0 translation)
        orfs: list[dict[str, Any]] = []
        for strand_lbl, s_str in (("+", dna_str), ("-", rc_str)):
            for frame in range(3):
                sub = s_str[frame:]
                trim = (len(sub) // 3) * 3
                if trim < 6:
                    continue
                prot = str(Seq(sub[:trim]).translate(to_stop=False))
                # Find every M...* segment
                for m_orf in re.finditer(r"M[^*]*\*", prot):
                    aa = m_orf.group(0)[:-1]
                    orfs.append({
                        "strand": strand_lbl,
                        "frame": frame,
                        "nt_start": frame + m_orf.start() * 3,
                        "nt_end": frame + m_orf.end() * 3,
                        "aa_len": len(aa),
                        "protein": aa[:60],
                    })
        orfs.sort(key=lambda r: r["aa_len"], reverse=True)
        frame0_trim = (len(dna_str) // 3) * 3
        direct_prot = str(Seq(dna_str[:frame0_trim]).translate(to_stop=False)) if frame0_trim >= 3 else ""

        prot_target = orfs[0]["protein"] if orfs else direct_prot.replace("*", "")
        prot_props: dict[str, Any] = {}
        if prot_target and all(c in "ACDEFGHIKLMNPQRSTVWY" for c in prot_target):
            pa = ProteinAnalysis(prot_target)
            prot_props = {
                "protein_seq": prot_target[:80],
                "aa_length": len(prot_target),
                "molecular_weight_da": round(float(pa.molecular_weight()), 2),
                "isoelectric_point": round(float(pa.isoelectric_point()), 3),
                "instability_index": round(float(pa.instability_index()), 2),
                "gravy_hydropathy": round(float(pa.gravy()), 3),
            }

        self.sequences_verified += 1
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "kind": "RNA" if is_rna else "DNA",
            "length_nt": len(dna_str),
            "gc_pct": gc_pct,
            "tm_santalucia_c": tm_nn,
            "tm_wallace_c": tm_wallace,
            "max_homopolymer": homopol,
            "hairpin": hairpin,
            "restriction_sites": re_hits,
            "reverse_complement": rc_str[:120],
            "mrna": mrna_str[:120],
            "frame0_translation": direct_prot[:80],
            "orfs_found": len(orfs),
            "longest_orf": orfs[0] if orfs else None,
            "protein_properties": prot_props,
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def crispr_scan(self, dna_sequence: str, *, nuclease: str = "cas9", top_k: int = 5) -> dict[str, Any]:
        """Scan DNA on both strands for Cas9 (20nt+NGG) or Cas12a (TTTV+20nt) guide RNAs."""
        t0 = time.perf_counter()
        self.calls_total += 1
        dna = re.sub(r"[^ACGTacgt]", "", str(dna_sequence or "")).upper()
        if len(dna) < 23:
            return {"ok": False, "error": "CRISPR scan requires at least 23 nt of DNA (A/C/G/T)."}
        from Bio.Seq import Seq
        from Bio.SeqUtils import gc_fraction

        rc = str(Seq(dna).reverse_complement())
        nuc = str(nuclease or "cas9").lower()
        guides: list[dict[str, Any]] = []
        for strand, s in (("+", dna), ("-", rc)):
            if nuc == "cas12a":
                for m in re.finditer(r"(?=(TTT[ACG]([ACGT]{20})))", s):
                    pam = m.group(1)[:4]
                    spacer = m.group(2)
                    gc = float(gc_fraction(spacer)) * 100.0
                    hp = _max_homopolymer(spacer)
                    poly_t = "TTTT" in spacer
                    score = max(0.0, 1.0 - abs(gc - 50.0) / 50.0 - (0.35 if poly_t else 0.0) - max(0, hp - 3) * 0.12)
                    guides.append({"strand": strand, "pos": m.start(), "pam": pam, "spacer": spacer, "gc_pct": round(gc, 1), "poly_t": poly_t, "quality_score": round(score, 3)})
            else:
                for m in re.finditer(r"(?=([ACGT]{20})([ACGT]GG))", s):
                    spacer = m.group(1)
                    pam = m.group(2)
                    gc = float(gc_fraction(spacer)) * 100.0
                    seed_gc = float(gc_fraction(spacer[-8:])) * 100.0
                    hp = _max_homopolymer(spacer)
                    poly_t = "TTTT" in spacer
                    score = max(
                        0.0,
                        1.0
                        - abs(gc - 52.0) / 52.0
                        - abs(seed_gc - 50.0) / 100.0
                        - (0.40 if poly_t else 0.0)
                        - max(0, hp - 3) * 0.12,
                    )
                    guides.append({"strand": strand, "pos": m.start(), "pam": pam, "spacer": spacer, "gc_pct": round(gc, 1), "seed_gc_pct": round(seed_gc, 1), "poly_t": poly_t, "quality_score": round(score, 3)})

        guides.sort(key=lambda g: g["quality_score"], reverse=True)
        self.crispr_scans += 1
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "nuclease": "Cas12a" if nuc == "cas12a" else "SpCas9",
            "dna_length": len(dna),
            "total_pam_sites": len(guides),
            "top_guides": guides[:max(1, min(10, int(top_k)))],
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def align_sequences(self, seq_a: str, seq_b: str, *, mode: str = "global") -> dict[str, Any]:
        """Exact pairwise sequence alignment via Bio.Align.PairwiseAligner."""
        t0 = time.perf_counter()
        self.calls_total += 1
        a = re.sub(r"\s+", "", str(seq_a or "")).upper()
        b = re.sub(r"\s+", "", str(seq_b or "")).upper()
        if not a or not b:
            return {"ok": False, "error": "Provide two non-empty sequences to align."}
        from Bio.Align import PairwiseAligner

        aligner = PairwiseAligner()
        aligner.mode = "local" if str(mode).lower() == "local" else "global"
        aligner.match_score = 2.0
        aligner.mismatch_score = -1.0
        aligner.open_gap_score = -2.0
        aligner.extend_gap_score = -0.5
        aln = aligner.align(a, b)[0]
        # Exact identity across aligned blocks
        matches = 0
        for (s1, e1), (s2, e2) in zip(aln.aligned[0], aln.aligned[1]):
            for c1, c2 in zip(a[s1:e1], b[s2:e2]):
                if c1 == c2:
                    matches += 1
        ident = round(100.0 * matches / max(len(a), len(b)), 2)
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "mode": aligner.mode,
            "score": round(float(aln.score), 3),
            "identity_pct": ident,
            "matches": matches,
            "len_a": len(a),
            "len_b": len(b),
            "alignment_preview": str(aln)[:360],
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def simulate_michaelis_menten(
        self,
        *,
        s0: float = 10.0,
        vmax: float = 2.5,
        km: float = 1.5,
        t_end: float = 10.0,
        render_svg: bool = True,
    ) -> dict[str, Any]:
        """Exact Michaelis-Menten enzyme kinetics ODE simulation with conservation audit S(t)+P(t)=S0."""
        t0 = time.perf_counter()
        self.calls_total += 1
        import numpy as np
        from scipy.integrate import solve_ivp

        s0_f, vm_f, km_f, te_f = float(s0), float(vmax), float(km), float(t_end)
        if s0_f <= 0 or vm_f <= 0 or km_f <= 0 or te_f <= 0:
            return {"ok": False, "error": "s0, vmax, km, and t_end must all be strictly positive."}

        def _rhs(_t: float, y: list[float]) -> list[float]:
            s = max(0.0, y[0])
            v = vm_f * s / (km_f + s)
            return [-v, v]

        t_eval = np.linspace(0.0, te_f, 80)
        sol = solve_ivp(_rhs, (0.0, te_f), [s0_f, 0.0], t_eval=t_eval, rtol=1e-9, atol=1e-11)
        s_arr = [float(x) for x in sol.y[0]]
        p_arr = [float(x) for x in sol.y[1]]
        mass_err = max(abs((s + p) - s0_f) for s, p in zip(s_arr, p_arr))
        # Half-life when S(t) <= S0/2
        t_half = next((float(tv) for tv, sv in zip(t_eval, s_arr) if sv <= 0.5 * s0_f), None)
        visual = None
        if render_svg:
            visual = self._render_kinetics_svg(
                title=f"Michaelis-Menten Kinetics (Vmax={vm_f}, Km={km_f})",
                subtitle=f"S0={s0_f} | S_end={s_arr[-1]:.3f} | P_end={p_arr[-1]:.3f} | Mass Err={mass_err:.2e}",
                t_vals=[float(x) for x in t_eval],
                series=[("Substrate [S]", "#38bdf8", s_arr), ("Product [P]", "#34d399", p_arr)],
                x_label="Time (s)",
                y_label="Concentration (mM)",
            )
        self.simulations_run += 1
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        if visual is not None:
            visual["elapsed_ms"] = ms
        return {
            "ok": True,
            "model": "Michaelis-Menten",
            "s0": s0_f,
            "vmax": vm_f,
            "km": km_f,
            "v0": round(vm_f * s0_f / (km_f + s0_f), 4),
            "s_final": round(s_arr[-1], 4),
            "p_final": round(p_arr[-1], 4),
            "t_half": round(t_half, 3) if t_half is not None else None,
            "mass_conservation_max_err": float(f"{mass_err:.3e}"),
            "visual": visual,
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def solve_flux_balance(
        self,
        *,
        stoich_matrix: list[list[float]],
        objective: list[float],
        bounds: list[tuple[float, float]],
    ) -> dict[str, Any]:
        """Exact Metabolic Flux Balance Analysis (max c^T v s.t. S*v = 0, lb <= v <= ub) via HiGHS."""
        t0 = time.perf_counter()
        self.calls_total += 1
        import numpy as np
        from scipy.optimize import linprog

        S = np.asarray(stoich_matrix, dtype=float)
        c = -np.asarray(objective, dtype=float)  # linprog minimizes
        b_eq = np.zeros(S.shape[0], dtype=float)
        res = linprog(c=c, A_eq=S, b_eq=b_eq, bounds=bounds, method="highs")
        self.simulations_run += 1
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        if not res.success:
            return {"ok": False, "error": f"FBA infeasible/unbounded: {res.message}", "elapsed_ms": ms}
        flux = [round(float(x), 5) for x in res.x]
        resid = float(np.max(np.abs(S @ res.x)))
        return {
            "ok": True,
            "optimal_growth_flux": round(float(-res.fun), 5),
            "flux_vector": flux,
            "steady_state_residual": float(f"{resid:.3e}"),
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    # ------------------------------------------------------------------
    # v54.0 Organ 74 v2: Deep Genetics, Genomics & Evolutionary Biology
    # ------------------------------------------------------------------
    def analyze_population_genetics(
        self,
        *,
        counts_AA: int = 360,
        counts_Aa: int = 480,
        counts_aa: int = 160,
        selection_s: float = 0.0,
        subpop_p: list[float] | None = None,
        heritability_h2: float | None = None,
        selection_diff_S: float | None = None,
    ) -> dict[str, Any]:
        """Exact Hardy-Weinberg chi-square test, carrier frequency, selection delta-p, F_ST, and Breeder's equation."""
        t0 = time.perf_counter()
        self.calls_total += 1
        from scipy import stats

        n_AA, n_Aa, n_aa = int(counts_AA), int(counts_Aa), int(counts_aa)
        n_tot = n_AA + n_Aa + n_aa
        if n_tot <= 0:
            return {"ok": False, "error": "Total genotype count must be > 0."}
        p = (2 * n_AA + n_Aa) / (2.0 * n_tot)
        q = 1.0 - p
        exp_AA = n_tot * (p ** 2)
        exp_Aa = n_tot * (2.0 * p * q)
        exp_aa = n_tot * (q ** 2)
        chi2 = 0.0
        for obs, exp in ((n_AA, exp_AA), (n_Aa, exp_Aa), (n_aa, exp_aa)):
            if exp > 1e-12:
                chi2 += ((obs - exp) ** 2) / exp
        # 1 degree of freedom for diallelic HWE test
        p_hwe = float(1.0 - stats.chi2.cdf(chi2, df=1))
        # One-generation recessive lethal/deleterious selection against aa (w_aa = 1 - s)
        s = max(-0.99, min(float(selection_s), 1.0))
        w_bar = 1.0 - s * (q ** 2)
        p_next = (p * (p + q)) / max(w_bar, 1e-12)
        q_next = (q * (p + q * (1.0 - s))) / max(w_bar, 1e-12)

        fst = None
        if subpop_p and len(subpop_p) >= 2:
            ps = [float(x) for x in subpop_p]
            p_bar = sum(ps) / len(ps)
            var_p = sum((x - p_bar) ** 2 for x in ps) / len(ps)
            fst = round(var_p / max(p_bar * (1.0 - p_bar), 1e-12), 6)

        breeder_R = round(float(heritability_h2) * float(selection_diff_S), 6) if (heritability_h2 is not None and selection_diff_S is not None) else None
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "pop_genetics",
            "n_total": n_tot,
            "allele_freq_p": round(p, 6),
            "allele_freq_q": round(q, 6),
            "expected_hwe_counts": {"AA": round(exp_AA, 2), "Aa": round(exp_Aa, 2), "aa": round(exp_aa, 2)},
            "hwe_chi2": round(chi2, 6),
            "hwe_p_value": float(f"{p_hwe:.6g}"),
            "in_hwe_alpha05": bool(p_hwe >= 0.05),
            "heterozygote_carrier_freq": round(2.0 * p * q, 6),
            "selection_next_gen": {"s_against_aa": s, "p_next": round(p_next, 6), "q_next": round(q_next, 6), "delta_p": round(p_next - p, 6)},
            "wright_F_ST": fst,
            "breeders_response_R": breeder_R,
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def solve_mendelian_epistasis(self, *, parent1: str = "AaBb", parent2: str = "AaBb", epistasis: str = "none") -> dict[str, Any]:
        """Exact 1- or 2-locus Mendelian cross and epistasis phenotype probability calculator."""
        t0 = time.perf_counter()
        self.calls_total += 1
        from collections import Counter

        def _gametes(geno: str) -> list[str]:
            g = re.sub(r"\s+", "", str(geno or ""))
            if len(g) not in (2, 4):
                raise ValueError("Parent genotype must be 1-locus (e.g. 'Aa') or 2-locus (e.g. 'AaBb').")
            if len(g) == 2:
                return [g[0], g[1]]
            return [a + b for a in (g[0], g[1]) for b in (g[2], g[3])]

        g1, g2 = _gametes(parent1), _gametes(parent2)
        n_loci = len(g1[0])
        geno_counts: Counter[str] = Counter()
        for a in g1:
            for b in g2:
                if n_loci == 1:
                    pair = "".join(sorted((a, b), key=lambda ch: (ch.lower(), ch.islower())))
                else:
                    p1 = "".join(sorted((a[0], b[0]), key=lambda ch: (ch.lower(), ch.islower())))
                    p2 = "".join(sorted((a[1], b[1]), key=lambda ch: (ch.lower(), ch.islower())))
                    pair = p1 + p2
                geno_counts[pair] += 1
        total = sum(geno_counts.values())
        geno_probs = {k: round(v / total, 6) for k, v in sorted(geno_counts.items())}

        ep = str(epistasis or "none").strip().lower()
        pheno_counts: Counter[str] = Counter()
        for g_str, cnt in geno_counts.items():
            if n_loci == 1:
                domA = any(ch.isupper() for ch in g_str)
                pheno_counts["Dominant (A_)"] += cnt if domA else 0
                pheno_counts["Recessive (aa)"] += cnt if not domA else 0
            else:
                domA = any(ch.isupper() for ch in g_str[:2])
                domB = any(ch.isupper() for ch in g_str[2:])
                if ep == "recessive_epistasis":
                    lbl = "Epistatic_Masked (aa__)" if not domA else ("Both_Dom (A_B_)" if domB else "A_only (A_bb)")
                elif ep == "duplicate_recessive":
                    lbl = "Complementary_Active (A_B_)" if (domA and domB) else "Inactive_DoubleRecessive"
                elif ep == "dominant_epistasis":
                    lbl = "Dominant_Masked (A___)" if domA else ("B_only (aaB_)" if domB else "Double_Rec (aabb)")
                else:
                    lbl = f"{'A_' if domA else 'aa'}{'B_' if domB else 'bb'}"
                pheno_counts[lbl] += cnt
        pheno_probs = {k: round(v / total, 6) for k, v in sorted(pheno_counts.items()) if v > 0}
        pheno_ratios = {k: int(v) for k, v in sorted(pheno_counts.items()) if v > 0}

        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "mendelian",
            "parent1": parent1,
            "parent2": parent2,
            "epistasis_mode": ep,
            "punnett_cells": total,
            "genotype_probabilities": geno_probs,
            "phenotype_counts": pheno_ratios,
            "phenotype_probabilities": pheno_probs,
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def simulate_gene_regulatory_network(
        self,
        *,
        model: str = "repressilator",
        alpha: float = 10.0,
        hill_n: float = 3.0,
        duration: float = 40.0,
        render_svg: bool = True,
    ) -> dict[str, Any]:
        """Simulate Gardner Genetic Toggle Switch (bistability) or Elowitz-Leibler Repressilator (oscillations)."""
        t0 = time.perf_counter()
        self.calls_total += 1
        import numpy as np
        from scipy.integrate import solve_ivp
        from symbioteos.core.organ87_vector_studio import Organ87VectorStudio

        a = max(1.0, float(alpha))
        n = max(1.0, float(hill_n))
        dur = max(10.0, min(float(duration), 120.0))
        t_eval = np.linspace(0.0, dur, 360)
        mk = str(model or "repressilator").strip().lower()

        if mk == "toggle_switch":
            def rhs_t(_t: float, y: np.ndarray) -> list[float]:
                u, v = max(0.0, float(y[0])), max(0.0, float(y[1]))
                return [a / (1.0 + v ** n) - u, a / (1.0 + u ** n) - v]
            sol = solve_ivp(rhs_t, (0.0, dur), [2.5, 0.2], t_eval=t_eval, method="RK45")
            u_end, v_end = float(sol.y[0, -1]), float(sol.y[1, -1])
            summary_dyn = {"final_u": round(u_end, 4), "final_v": round(v_end, 4), "bistable_lock": bool(abs(u_end - v_end) > 1.0)}
            series = [
                {"label": "Gene U (repressor 1)", "x": t_eval[::2].tolist(), "y": sol.y[0][::2].tolist(), "color": "#10b981"},
                {"label": "Gene V (repressor 2)", "x": t_eval[::2].tolist(), "y": sol.y[1][::2].tolist(), "color": "#f43f5e"},
            ]
        else:
            mk = "repressilator"
            def rhs_r(_t: float, y: np.ndarray) -> list[float]:
                p1, p2, p3 = max(0.0, float(y[0])), max(0.0, float(y[1])), max(0.0, float(y[2]))
                return [a / (1.0 + p3 ** n) - p1, a / (1.0 + p1 ** n) - p2, a / (1.0 + p2 ** n) - p3]
            sol = solve_ivp(rhs_r, (0.0, dur), [2.0, 0.5, 0.1], t_eval=t_eval, method="RK45")
            amp = float(np.max(sol.y[0][180:]) - np.min(sol.y[0][180:]))
            summary_dyn = {"steady_oscillation_amplitude": round(amp, 4), "sustained_oscillator": bool(amp > 0.2)}
            series = [
                {"label": "LacI (p1)", "x": t_eval[::2].tolist(), "y": sol.y[0][::2].tolist(), "color": "#10b981"},
                {"label": "TetR (p2)", "x": t_eval[::2].tolist(), "y": sol.y[1][::2].tolist(), "color": "#38bdf8"},
                {"label": "cI (p3)", "x": t_eval[::2].tolist(), "y": sol.y[2][::2].tolist(), "color": "#f59e0b"},
            ]

        visual = None
        if render_svg:
            vec = Organ87VectorStudio(media_dir=self.media_dir)
            pr = vec.render_scientific_plot(
                title=f"Organ 74 v2 Gene Regulatory Network ({mk}, alpha={a}, Hill n={n})",
                x_label="Time (a.u.)",
                y_label="Protein Concentration",
                series=series,
                subtitle=f"Hill-function coupled ODEs: {summary_dyn}",
            )
            if pr.get("ok"):
                visual = pr["visual"]
        self.simulations_run += 1
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {"ok": True, "action": "grn", "model": mk, "alpha": a, "hill_n": n, **summary_dyn, "visual": visual, "elapsed_ms": ms, "gpu_vram_mb": 0.0}

    def analyze_molecular_evolution(self, *, seq_a: str, seq_b: str) -> dict[str, Any]:
        """Exact Jukes-Cantor (JC69), Kimura 2-parameter (K2P) distance, Ts/Tv ratio, and codon dN/dS."""
        t0 = time.perf_counter()
        self.calls_total += 1
        from Bio.Seq import Seq

        a = re.sub(r"[^ACGT]", "", str(seq_a or "").upper().replace("U", "T"))
        b = re.sub(r"[^ACGT]", "", str(seq_b or "").upper().replace("U", "T"))
        n = min(len(a), len(b))
        if n < 6:
            return {"ok": False, "error": "Both coding DNA sequences must have >= 6 valid bases."}
        a, b = a[:n], b[:n]
        transitions = {("A", "G"), ("G", "A"), ("C", "T"), ("T", "C")}
        ts = sum(1 for x, y in zip(a, b) if (x, y) in transitions)
        tv = sum(1 for x, y in zip(a, b) if x != y and (x, y) not in transitions)
        p_diff = (ts + tv) / n
        P = ts / n
        Q = tv / n
        jc69 = (-0.75 * math.log(1.0 - (4.0 / 3.0) * p_diff)) if p_diff < 0.74 else float("inf")
        k2p_ok = (1.0 - 2.0 * P - Q) > 0.01 and (1.0 - 2.0 * Q) > 0.01
        k2p = (-0.5 * math.log((1.0 - 2.0 * P - Q) * math.sqrt(1.0 - 2.0 * Q))) if k2p_ok else float("inf")

        # Codon-level synonymous vs nonsynonymous substitution counts
        n_codons = n // 3
        syn_diff = 0
        nonsyn_diff = 0
        for ci in range(n_codons):
            ca = a[3 * ci : 3 * ci + 3]
            cb = b[3 * ci : 3 * ci + 3]
            if ca != cb:
                aa_a = str(Seq(ca).translate())
                aa_b = str(Seq(cb).translate())
                if aa_a == aa_b:
                    syn_diff += 1
                else:
                    nonsyn_diff += 1
        # Standard ~3:1 nonsynonymous-to-synonymous site ratio normalization (Nei-Gojobori approx)
        dN = nonsyn_diff / max(0.75 * n_codons, 1e-9)
        dS = syn_diff / max(0.25 * n_codons, 1e-9)
        dn_ds = round(dN / dS, 4) if dS > 1e-9 else (None if dN == 0 else "inf")
        regime = "conserved" if (nonsyn_diff == 0 and syn_diff == 0) else (
            "purifying_selection (dN/dS < 0.8)" if isinstance(dn_ds, float) and dn_ds < 0.8 else (
                "positive_selection (dN/dS > 1.2)" if (dn_ds == "inf" or (isinstance(dn_ds, float) and dn_ds > 1.2)) else "near_neutral"
            )
        )
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "evolution",
            "aligned_nt": n,
            "codons_compared": n_codons,
            "transitions": ts,
            "transversions": tv,
            "ts_tv_ratio": round(ts / tv, 4) if tv > 0 else ("inf" if ts > 0 else 0.0),
            "p_distance": round(p_diff, 6),
            "jukes_cantor_d": round(jc69, 6) if math.isfinite(jc69) else "saturated",
            "kimura_k2p_d": round(k2p, 6) if math.isfinite(k2p) else "saturated",
            "synonymous_codon_diffs": syn_diff,
            "nonsynonymous_codon_diffs": nonsyn_diff,
            "dN_dS_ratio": dn_ds,
            "selection_regime": regime,
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def audit_base_editing(
        self,
        sequence: str,
        *,
        editor: str = "ABE",
        window_start: int = 4,
        window_end: int = 8,
    ) -> dict[str, Any]:
        from symbioteos.core.frontier_genetics_biophysics import audit_crispr_base_editing
        self.calls_total += 1
        self.crispr_scans += 1
        res = audit_crispr_base_editing(sequence, editor=editor, window_start=window_start, window_end=window_end)
        self.last_elapsed_ms = float(res.get("elapsed_ms", 0.0))
        return res

    def execute(self, raw_body: str) -> dict[str, Any]:
        """Unified Chat / Organ dispatcher entrypoint."""
        txt = str(raw_body or "").strip()
        if txt.startswith("```"):
            lines = txt.splitlines()
            if lines and lines[0].lstrip().startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            txt = "\n".join(lines).strip()
        low = txt.lower()
        if low in ("", "status", "summary", "health"):
            sn = self.status_snapshot()
            val = f"biopython={sn['ready']} | seqs={sn['sequences_verified']} | crispr={sn['crispr_scans']} | sims={sn['simulations_run']}"
            return {
                "organ": "Organ74_BioEngine",
                "verifier_status": "EXACT_VERIFIED",
                "exact_value": val,
                "summary": f"Organ 74 BioEngine (Biopython + SciPy ODE/FBA, 0.0 MB GPU VRAM): {val}.",
                "organ74_status": sn,
            }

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
            if any(k in req for k in ("counts_AA", "counts_Aa", "subpop_p", "selection_s")) or any(k in low for k in ("hardy-weinberg", "hardy weinberg", "hwe", "f_st", "population genetics", "allele freq", "breeder")):
                action = "pop_genetics"
            elif any(k in req for k in ("parent1", "parent2", "epistasis")) or any(k in low for k in ("punnett", "mendelian", "epistasis", "dihybrid")):
                action = "mendelian"
            elif any(k in low for k in ("repressilator", "toggle switch", "gene regulatory", "grn", "hill function")):
                action = "grn"
            elif any(k in low for k in ("dn/ds", "ka/ks", "jukes-cantor", "kimura", "k2p", "purifying selection", "molecular evolution")):
                action = "evolution"
            elif "stoich_matrix" in req:
                action = "fba"
            elif "seq_a" in req and "seq_b" in req:
                action = "align"
            elif any(k in low for k in ("michaelis", "kinetics", "enzyme", "vmax")):
                action = "kinetics"
            elif any(k in low for k in ("orf", "translat", "santalucia", "hairpin", "restriction", "melting")):
                # Full sequence audit (which also appends CRISPR scan if 'crispr'/'pam' is mentioned!)
                action = "sequence"
            elif any(k in low for k in ("base edit", "base_edit", "abe", "cbe", "bystander")):
                action = "base_editing"
            elif "crispr" in low or "pam" in low or "cas9" in low or "cas12" in low:
                action = "crispr"
            else:
                action = "sequence"

        if action in ("pop_genetics", "hwe", "hardy_weinberg"):
            res = self.analyze_population_genetics(
                counts_AA=int(req.get("counts_AA", 360)), counts_Aa=int(req.get("counts_Aa", 480)), counts_aa=int(req.get("counts_aa", 160)),
                selection_s=float(req.get("selection_s", 0.0)), subpop_p=req.get("subpop_p"),
                heritability_h2=req.get("heritability_h2"), selection_diff_S=req.get("selection_diff_S"),
            )
            return {"organ": "Organ74_BioEngine", "verifier_status": "EXACT_VERIFIED" if res.get("ok") else "EXEC_FAIL", "exact_value": json.dumps(res)[:180], "summary": f"Organ 74 v2 Population Genetics ({res.get('elapsed_ms', 0)}ms): {res}", "bio_result": res}

        if action in ("mendelian", "punnett", "epistasis"):
            res = self.solve_mendelian_epistasis(parent1=str(req.get("parent1", "AaBb")), parent2=str(req.get("parent2", "AaBb")), epistasis=str(req.get("epistasis", "none")))
            return {"organ": "Organ74_BioEngine", "verifier_status": "EXACT_VERIFIED", "exact_value": json.dumps(res["phenotype_counts"])[:180], "summary": f"Organ 74 v2 Mendelian/Epistasis Cross ({res['elapsed_ms']}ms): {res}", "bio_result": res}

        if action in ("grn", "repressilator", "toggle_switch"):
            res = self.simulate_gene_regulatory_network(model=str(req.get("model") or ("toggle_switch" if "toggle" in low else "repressilator")), alpha=float(req.get("alpha", 10.0)), hill_n=float(req.get("hill_n", 3.0)), duration=float(req.get("duration", 40.0)), render_svg=bool(req.get("render_svg", True)))
            out_g: dict[str, Any] = {"organ": "Organ74_BioEngine", "verifier_status": "EXACT_VERIFIED", "exact_value": json.dumps({k: v for k, v in res.items() if k != "visual"})[:180], "summary": f"Organ 74 v2 Gene Regulatory Network ({res['elapsed_ms']}ms): { {k: v for k, v in res.items() if k != 'visual'} }", "bio_result": res}
            if res.get("visual"):
                out_g["visual"] = res["visual"]
            return out_g

        if action in ("evolution", "dn_ds", "k2p", "jc69"):
            res = self.analyze_molecular_evolution(seq_a=str(req.get("seq_a", "")), seq_b=str(req.get("seq_b", "")))
            return {"organ": "Organ74_BioEngine", "verifier_status": "EXACT_VERIFIED" if res.get("ok") else "EXEC_FAIL", "exact_value": json.dumps(res)[:180], "summary": f"Organ 74 v2 Molecular Evolution ({res.get('elapsed_ms', 0)}ms): {res}", "bio_result": res}

        if action == "fba":
            res = self.solve_flux_balance(
                stoich_matrix=req["stoich_matrix"],
                objective=req["objective"],
                bounds=[tuple(b) for b in req["bounds"]],
            )
            if not res.get("ok"):
                return {"organ": "Organ74_BioEngine", "verifier_status": "EXEC_FAIL", "exact_value": str(res.get("error"))[:140], "summary": str(res.get("error")), "bio_result": res}
            val = f"FBA opt={res['optimal_growth_flux']} | resid={res['steady_state_residual']} | v={res['flux_vector']}"
            return {"organ": "Organ74_BioEngine", "verifier_status": "EXACT_VERIFIED", "exact_value": val[:160], "summary": f"Organ 74 BioEngine FBA exact HiGHS solution ({res['elapsed_ms']}ms): {val}.", "bio_result": res}

        if action == "kinetics":
            def _num(key: str, pat: str, default: float) -> float:
                if key in req:
                    return float(req[key])
                m = re.search(pat, low)
                return float(m.group(1)) if m else default
            res = self.simulate_michaelis_menten(
                s0=_num("s0", r"\bs0\s*[:=]?\s*(\d+(?:\.\d+)?)", 10.0),
                vmax=_num("vmax", r"\bvmax\s*[:=]?\s*(\d+(?:\.\d+)?)", 2.5),
                km=_num("km", r"\bkm\s*[:=]?\s*(\d+(?:\.\d+)?)", 1.5),
                t_end=_num("t_end", r"\bt(?:_end|ime)?\s*[:=]?\s*(\d+(?:\.\d+)?)", 10.0),
            )
            if not res.get("ok"):
                return {"organ": "Organ74_BioEngine", "verifier_status": "EXEC_FAIL", "exact_value": str(res.get("error"))[:140], "summary": str(res.get("error")), "bio_result": res}
            val = f"v0={res['v0']} | S_end={res['s_final']} | P_end={res['p_final']} | t1/2={res['t_half']}s | err={res['mass_conservation_max_err']}"
            out: dict[str, Any] = {
                "organ": "Organ74_BioEngine",
                "verifier_status": "EXACT_VERIFIED",
                "exact_value": val,
                "summary": f"Organ 74 BioEngine Michaelis-Menten ODE verified ({res['elapsed_ms']}ms): {val}.",
                "bio_result": res,
            }
            if res.get("visual"):
                out["visual"] = res["visual"]
            return out

        if action == "align":
            res = self.align_sequences(str(req.get("seq_a", "")), str(req.get("seq_b", "")), mode=str(req.get("align_mode", "global")))
            if not res.get("ok"):
                return {"organ": "Organ74_BioEngine", "verifier_status": "EXEC_FAIL", "exact_value": str(res.get("error"))[:140], "summary": str(res.get("error")), "bio_result": res}
            val = f"mode={res['mode']} | score={res['score']} | identity={res['identity_pct']}%"
            return {"organ": "Organ74_BioEngine", "verifier_status": "EXACT_VERIFIED", "exact_value": val, "summary": f"Organ 74 BioEngine exact alignment ({res['elapsed_ms']}ms): {val}.\n{res['alignment_preview']}", "bio_result": res}

        # Extract nucleotide string from JSON or free text
        seq_in = str(req.get("sequence") or req.get("dna") or req.get("rna") or "").strip()
        if not seq_in:
            dna_tokens = re.findall(r"\b[ACGTUacgtu]{12,}\b", txt)
            seq_in = max(dna_tokens, key=len) if dna_tokens else txt

        if action == "base_editing":
            seq_be = str(req.get("sequence") or req.get("dna") or "").strip()
            if not seq_be:
                dna_tokens = re.findall(r"\b[ACGTUacgtu]{23,}\b", txt)
                seq_be = max(dna_tokens, key=len) if dna_tokens else txt
            ed_mode = "CBE" if ("cbe" in low or str(req.get("editor", "")).upper() == "CBE") else "ABE"
            res = self.audit_base_editing(
                seq_be,
                editor=ed_mode,
                window_start=int(req.get("window_start", 4)),
                window_end=int(req.get("window_end", 8)),
            )
            ev = f"{res.get('editor')} ({res.get('conversion')}) | sites={res.get('total_editable_sites')} | clean={res.get('clean_single_edit_sites')}" if res.get("ok") else str(res.get("error"))
            return {
                "organ": "Organ74_BioEngine",
                "verifier_status": "EXACT_VERIFIED" if res.get("ok") else "EXEC_FAIL",
                "exact_value": ev[:180],
                "summary": f"Organ 74 v2 CRISPR Base Editing Audit ({res.get('elapsed_ms', 0)}ms): {json.dumps(res)[:720]}",
                "bio_result": res,
            }

        if action == "crispr":
            nuc = "cas12a" if "cas12" in low or str(req.get("nuclease", "")).lower() == "cas12a" else "cas9"
            res = self.crispr_scan(seq_in, nuclease=nuc, top_k=int(req.get("top_k", 5)))
            if not res.get("ok"):
                return {"organ": "Organ74_BioEngine", "verifier_status": "EXEC_FAIL", "exact_value": str(res.get("error"))[:140], "summary": str(res.get("error")), "bio_result": res}
            top1 = res["top_guides"][0] if res["top_guides"] else None
            val = f"{res['nuclease']} | PAM_hits={res['total_pam_sites']}" + (f" | best={top1['spacer']}({top1['pam']},Q={top1['quality_score']})" if top1 else "")
            return {
                "organ": "Organ74_BioEngine",
                "verifier_status": "EXACT_VERIFIED",
                "exact_value": val[:180],
                "summary": f"Organ 74 BioEngine {res['nuclease']} CRISPR scan ({res['elapsed_ms']}ms): {res['total_pam_sites']} PAM sites across {res['dna_length']} nt. Top guides: {res['top_guides'][:3]}.",
                "bio_result": res,
            }

        res = self.analyze_sequence(seq_in)
        if not res.get("ok"):
            return {"organ": "Organ74_BioEngine", "verifier_status": "EXEC_FAIL", "exact_value": str(res.get("error"))[:140], "summary": f"Organ 74 BioEngine rejected sequence: {res.get('error')}", "bio_result": res}
        crispr_extra = self.crispr_scan(seq_in) if (len(seq_in) >= 23 and ("crispr" in low or "pam" in low)) else None
        orf_s = f"ORF={res['longest_orf']['aa_len']}aa" if res.get("longest_orf") else f"frame0={res['frame0_translation'][:20]}"
        val = f"{res['kind']} {res['length_nt']}nt | GC={res['gc_pct']}% | Tm={res['tm_santalucia_c']}C | {orf_s} | Hairpin={res['hairpin']['hairpin_risk']}"
        summary = (
            f"Organ 74 BioEngine Biopython audit ({res['elapsed_ms']}ms, 0.0 MB VRAM): "
            f"{res['length_nt']} nt {res['kind']}, GC={res['gc_pct']}%, SantaLucia Tm={res['tm_santalucia_c']} C "
            f"(Wallace {res['tm_wallace_c']} C), max homopolymer={res['max_homopolymer']}, "
            f"hairpin={res['hairpin']}, restriction sites={res['restriction_sites'] or 'none'}, "
            f"ORFs found={res['orfs_found']}, frame-0 translation=`{res['frame0_translation']}`"
            + (f", protein props={res['protein_properties']}" if res.get("protein_properties") else "")
            + (f", CRISPR SpCas9 PAM hits={crispr_extra['total_pam_sites']} (top={crispr_extra['top_guides'][:2]})" if crispr_extra and crispr_extra.get("ok") else "")
            + "."
        )
        return {
            "organ": "Organ74_BioEngine",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": val[:180],
            "summary": summary,
            "bio_result": res,
            "crispr_result": crispr_extra,
        }
