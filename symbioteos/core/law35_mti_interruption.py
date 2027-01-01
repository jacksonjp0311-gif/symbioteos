"""
SymbioteOS v29.0 Core Module: Law 35 True Mid-Thought MTI Organ Interruption
============================================================================
Complements Law 34 (low-entropy convergence early stop) with its exact dual:
sustained localized high-entropy reasoning cliff detection mid-thought (`<think>`)
coupled with deterministic CPU organ handoff, 1-hop reflexive AST sandbox repair,
Merkle DAG receipt sealing, and verified receipt re-injection before synthesis.

Design invariants:
  1. Strictly CPU-only (0 MB GPU VRAM) and single-fire per turn (zero loop risk).
  2. Domain-gated: only interrupts computational/verifiable prompts (MATH, CODE,
     GRAPH, LOGIC, or explicit mathematical structure); never interrupts casual
     conversation or creative prose.
  3. Zero silent failures: if MTI extraction declines or sandbox execution fails
     after 1 bounded repair hop, gracefully hands back to normal synthesis.
  4. Controlled scientific A/B switches (`law34_enabled`, `law35_enabled`) allow
     exact paired ON vs OFF benchmarking on identical hardware and weights.
"""
from __future__ import annotations

from collections import deque
import json
import re
from typing import Any


_MATH_STRUCTURE_RE = re.compile(
    r"(\\frac|\\sqrt|\\sum|\\prod|\\int|\\pmod|\\binom|\\boxed|\^\{?\d|modulo|\bmod\b|"
    r"determinant|eigenvalue|integral|derivative|polynomial|prime|divisible|remainder|"
    r"equation|inequality|probability|expected value|how many|find the value|"
    r"compute|calculate|solve for|simplify|evaluate|shortest path|negative cycle|"
    r"amortiz|compound interest|satisfy|contradiction|ordering|sequence)",
    flags=re.I,
)

_CASUAL_BLOCK_RE = re.compile(
    r"^\s*(hi|hello|hey|who are you|who am i|what are you|how are you|good morning|"
    r"good night|thank you|thanks|tell me a story|write a poem)\b",
    flags=re.I,
)


_EXPLICIT_NAMED_ORGANS: tuple[tuple[str, str, re.Pattern[str]], ...] = (
    ("Organ95_AutonomousDiscoveryLoop", "status", re.compile(r"\bOrgan[_\s]*95(?:_AutonomousDiscoveryLoop|_Autonomous|_DiscoveryLoop)?\b", re.I)),
    ("Organ94_SymbolicDiscovery", "status", re.compile(r"\bOrgan[_\s]*94(?:_SymbolicDiscovery|_Discovery)?\b", re.I)),
    ("Organ93_FieldPDE", "status", re.compile(r"\bOrgan[_\s]*93(?:_FieldPDE|_PDE)?\b", re.I)),
    ("Organ92_ResearchTelemetryHub", "status", re.compile(r"\bOrgan[_\s]*92(?:_ResearchTelemetryHub|_TelemetryHub|_Telemetry)?\b", re.I)),
    ("Organ91_FrontierTechLab", "status", re.compile(r"\bOrgan[_\s]*91(?:_FrontierTechLab|_Frontier)?\b", re.I)),
    ("Organ90_NanoTechLab", "status", re.compile(r"\bOrgan[_\s]*90(?:_NanoTechLab|_NanoTech|_Nano)?\b", re.I)),
    ("Organ89_InverseDesignLab", "status", re.compile(r"\bOrgan[_\s]*89(?:_InverseDesignLab|_Inverse)?\b", re.I)),
    ("Organ88_NeuroLab", "status", re.compile(r"\bOrgan[_\s]*88(?:_NeuroLab|_Neuro)?\b", re.I)),
    ("Organ87_VectorStudio", "status", re.compile(r"\bOrgan[_\s]*87(?:_VectorStudio|_Vector)?\b", re.I)),
    ("Organ86_MaterialsLab", "status", re.compile(r"\bOrgan[_\s]*86(?:_MaterialsLab|_Materials)?\b", re.I)),
    ("Organ85_Astrophysics", "status", re.compile(r"\bOrgan[_\s]*85(?:_Astrophysics|_Astro)?\b", re.I)),
    ("Organ84_OpticsPhotonics", "status", re.compile(r"\bOrgan[_\s]*84(?:_OpticsPhotonics|_Optics)?\b", re.I)),
    ("Organ83_SignalsControl", "status", re.compile(r"\bOrgan[_\s]*83(?:_SignalsControl|_Signals)?\b", re.I)),
    ("Organ82_PhysicsLab", "status", re.compile(r"\bOrgan[_\s]*82(?:_PhysicsLab|_Physics)?\b", re.I)),
    ("Organ81_SacredGeometry", "status", re.compile(r"\bOrgan[_\s]*81(?:_SacredGeometry|_Sacred|_Geometry)?\b", re.I)),
    ("Organ80_StatsLab", "status", re.compile(r"\bOrgan[_\s]*80(?:_StatsLab|_Stats)?\b", re.I)),
    ("Organ79_MathAnalysis", "status", re.compile(r"\bOrgan[_\s]*79(?:_MathAnalysis|_Math)?\b", re.I)),
    ("Organ78_FalsificationIsomorphism", "status", re.compile(r"\bOrgan[_\s]*78(?:_FalsificationIsomorphism|_Falsification|_Isomorphism)?\b", re.I)),
    ("Organ77_CausalStrategy", "status", re.compile(r"\bOrgan[_\s]*77(?:_CausalStrategy|_Causal)?\b", re.I)),
    ("Organ76_FormalCodePhysics", "status", re.compile(r"\bOrgan[_\s]*76(?:_FormalCodePhysics|_Formal)?\b", re.I)),
    ("Organ75_QuantumLab", "status", re.compile(r"\bOrgan[_\s]*75(?:_QuantumLab|_Quantum)?\b", re.I)),
    ("Organ74_BioEngine", "status", re.compile(r"\bOrgan[_\s]*74(?:_BioEngine|_Bio)?\b", re.I)),
    ("Organ73_ChemLab", "status", re.compile(r"\bOrgan[_\s]*73(?:_ChemLab|_Chem)?\b", re.I)),
    ("Organ72_AlphaEvolve", "status", re.compile(r"\bOrgan[_\s]*72(?:_AlphaEvolve)?\b", re.I)),
    ("Organ69_Imagine", "status", re.compile(r"\bOrgan[_\s]*69(?:_Imagine)?\b", re.I)),
    ("Organ68_RoutingMetaObserver", "status", re.compile(r"\bOrgan[_\s]*68(?:_RoutingMetaObserver)?\b", re.I)),
    ("Organ67_ContainerProbe", "status", re.compile(r"\bOrgan[_\s]*67(?:_ContainerProbe)?\b", re.I)),
    ("Organ66_ClosedLoopCritic", "status", re.compile(r"\bOrgan[_\s]*66(?:_ClosedLoopCritic)?\b", re.I)),
    ("Organ65_HybridRAG", "status", re.compile(r"\bOrgan[_\s]*65(?:_HybridRAG|_NpuWitness)?\b", re.I)),
    ("Organ64_ActivationProbe", "status", re.compile(r"\bOrgan[_\s]*64(?:_ActivationProbe)?\b", re.I)),
    ("Organ63_HardwareGovernor", "status", re.compile(r"\bOrgan[_\s]*63(?:_HardwareGovernor)?\b", re.I)),
    ("Organ62_DiscoveryLab", "odd_spoof_gap_scan", re.compile(r"\bOrgan[_\s]*62(?:_DiscoveryLab)?\b", re.I)),
    ("Organ61_DataBiasAudit", "status", re.compile(r"\bOrgan[_\s]*61(?:_DataBiasAudit)?\b", re.I)),
    ("Organ60_ActiveInquiry", "status", re.compile(r"\bOrgan[_\s]*60(?:_ActiveInquiry)?\b", re.I)),
    ("Organ59_BranchPredictor", "status", re.compile(r"\bOrgan[_\s]*59(?:_BranchPredictor)?\b", re.I)),
    ("Organ58_VerifiedMissions", "status", re.compile(r"\bOrgan[_\s]*58(?:_VerifiedMissions)?\b", re.I)),
    ("Organ57_TrajectoryForesight", "status", re.compile(r"\bOrgan[_\s]*57(?:_TrajectoryForesight)?\b", re.I)),
    ("Pegasus_Monitor", "status", re.compile(r"\bPegasus[_\s]*Monitor\b", re.I)),
    ("Organ56_SleepConsolidation", "status", re.compile(r"\bOrgan[_\s]*56(?:_SleepConsolidation)?\b", re.I)),
    ("Organ54_ShadowInstinct", "status", re.compile(r"\bOrgan[_\s]*54(?:_ShadowInstinct)?\b", re.I)),
    ("Organ53_EpisodicMemory", "summary", re.compile(r"\bOrgan[_\s]*53(?:_EpisodicMemory)?\b", re.I)),
    ("Organ52_SelfModel", "audit", re.compile(r"\bOrgan[_\s]*52(?:_SelfModel)?\b", re.I)),
    ("Organ51_Cymatics", "resonance", re.compile(r"\bOrgan[_\s]*51(?:_Cymatics)?\b", re.I)),
    ("Organ50_CortexXRay", "scan", re.compile(r"\bOrgan[_\s]*50(?:_CortexXRay)?\b", re.I)),
    ("Organ30_TelemetryAudit", "audit", re.compile(r"\bOrgan[_\s]*30(?:_TelemetryAudit)?\b", re.I)),
    ("Organ31_RouterXRay", "atlas", re.compile(r"\bOrgan[_\s]*31(?:_RouterXRay)?\b", re.I)),
)


def detect_explicit_named_organ(prompt: str) -> tuple[str, str] | None:
    """
    Detect if the user explicitly asks to invoke a live read-only status/telemetry
    organ (e.g. `invoke Organ59_BranchPredictor` or `use Pegasus_Monitor`) so
    Hop #0 can pre-dispatch it in < 5ms CPU without wasting an MTI roundtrip.
    """
    txt = str(prompt or "").strip()
    if not txt:
        return None
    low = txt.lower()
    wants_call = any(
        k in low
        for k in (
            "invoke",
            "call ",
            "run ",
            "use ",
            "fire ",
            "cite your live",
            "report your live",
            "using organ",
            "with organ",
            "via organ",
            "check organ",
            "audit ",
            "check ",
            "verify ",
            "compare ",
            "simulate ",
            "render ",
        )
    )
    if not wants_call:
        return None
    best_match: tuple[int, str, str] | None = None
    for name, default_payload, pat in _EXPLICIT_NAMED_ORGANS:
        m_hit = pat.search(txt)
        if m_hit is not None:
            pos = m_hit.start()
            if best_match is None or pos < best_match[0]:
                best_match = (pos, name, default_payload)
    if best_match is not None:
        _, name, default_payload = best_match
        if name in (
            "Organ73_ChemLab",
            "Organ74_BioEngine",
            "Organ75_QuantumLab",
            "Organ76_FormalCodePhysics",
            "Organ77_CausalStrategy",
            "Organ78_FalsificationIsomorphism",
            "Organ79_MathAnalysis",
            "Organ80_StatsLab",
            "Organ81_SacredGeometry",
            "Organ82_PhysicsLab",
            "Organ83_SignalsControl",
            "Organ84_OpticsPhotonics",
            "Organ85_Astrophysics",
            "Organ86_MaterialsLab",
            "Organ87_VectorStudio",
            "Organ88_NeuroLab",
            "Organ89_InverseDesignLab",
            "Organ90_NanoTechLab",
            "Organ91_FrontierTechLab",
            "Organ92_ResearchTelemetryHub",
            "Organ93_FieldPDE",
            "Organ94_SymbolicDiscovery",
            "Organ95_AutonomousDiscoveryLoop",
        ):
            is_status_only = len(txt) < 38 or (
                any(k in low for k in ("status", "summary", "health"))
                and not any(k in low for k in ("smiles", "aspirin", "caffeine", "balance", "->", "gibbs", "lattice", "bcc", "fcc", "hcp", "crystal", "isotope", "m/z", "dna", "rna", "crispr", "michaelis", "bell", "chsh", "ghz", "ising", "lindblad", "t1", "z3", "clause", "contradiction", "sindy", "pint", "apparatus", "simpson", "backdoor", "nash", "prisoner", "bayes", "isomorph", "exclusion", "schematic", "plot", "{"))
            )
            return name, ("status" if is_status_only else txt)
        if name == "Organ72_AlphaEvolve":
            is_status_only = (
                len(txt) < 48
                or (
                    any(k in low for k in ("status", "scorecard", "summary", "archive", "report"))
                    and not any(k in low for k in ("evolve", "discover", "optimize", "solve(", "def ", "function", "algorithm", "verifier", "falsifier"))
                )
            )
            if is_status_only:
                return name, "status"
            m_ep = re.search(r"\b(?:def\s+)?([a-zA-Z_][a-zA-Z0-9_]*)\s*\(", txt)
            ep_name = m_ep.group(1) if (m_ep and m_ep.group(1).lower() not in ("organ72_alphaevolve", "organ72", "alphaevolve", "invoke", "run", "use")) else "solve"
            dom72 = "CODE" if any(k in low for k in ("algorithm", "function", "dijkstra", "graph", "shortest", "sort", "interval", "tree", "list", "array", "string", "dp", "code", "overlap", "ramsey", "coloring", "clique")) else "MATH"
            payload72 = json.dumps({
                "problem": txt,
                "entry_point": ep_name,
                "generations": 2,
                "population_size": 2,
                "run_falsifier": True,
                "domain": dom72,
            })
            return name, payload72
        if name == "Organ62_DiscoveryLab":
            for tid in ("prime_gap_cramer_ratio", "collatz_convergent_resonances", "odd_spoof_gap_scan"):
                if tid in low:
                    return name, tid
            if "collatz" in low:
                return name, "collatz_convergent_resonances"
            if "prime" in low or "cramer" in low:
                return name, "prime_gap_cramer_ratio"
        return name, default_payload
    return None


def plan_polymath_hop0_council(prompt: str, *, max_organs: int = 4) -> list[dict[str, Any]]:
    """
    v95.0 Dependency-Ordered Parallel Hop-0 Multi-Organ Council Planner (0.0 MB VRAM):
    Detects ALL matching deterministic science/engineering specialist organs in a
    multi-domain prompt (instead of stopping at the first `if` branch!) and orders
    them strictly by Dependency Surface, NOT prompt narrative order:
      - Tier 0 (Pure-CPU instant <5 ms, zero external deps): O73-O78, O106-O108, O110-O115
      - Tier 1 (External DB / ProstT5 bridge, pre-flight probed): O116
    Returns a bounded list of dicts: [{"organ": str, "payload": str, "tier": int, "dep_surface": str}].
    """
    txt = str(prompt or "").strip()
    if len(txt) < 10:
        return []
    low = txt.lower()
    if _CASUAL_BLOCK_RE.search(txt):
        return []
    if re.search(r"\b(?:make me a (?:pic|picture|photo|image)|create a (?:pic|picture|photo|image))\b", low):
        return []
    # Only suppress multi-organ council for short explicit single-organ commands (not multi-domain research prompts)
    _has_cross_domain_audit = bool(
        "+" in txt
        or any(
            k in low
            for k in (
                "pbft", "byzantine", "carnot", "heat engine", "betz", "wind turbine",
                "phase_e8", "phase_q2", "erdos-straus", "mcnemar", "fdr", "sql discovery", "non-cuprate",
            )
        )
    )
    if len(txt) < 220 and (not _has_cross_domain_audit) and re.search(r"\borgan[_\s]*(?:16|17|19|20|30|31|5\d|6\d|7\d|8\d)(?:_[A-Za-z0-9_]+)?\b", low):
        return []

    tier0: list[dict[str, Any]] = []
    tier1: list[dict[str, Any]] = []
    seen: set[str] = set()

    def _add(target: list[dict[str, Any]], org: str, tier: int, dep: str) -> None:
        if org not in seen:
            seen.add(org)
            target.append({"organ": org, "payload": txt, "tier": tier, "dep_surface": dep})

    # --- Tier 0: Pure-CPU Instant Organs (zero external dependencies) ---
    if re.search(r"\bsmiles\b", low) or (re.search(r"\bbalance\b", low) and "->" in txt and "+" in txt):
        _add(tier0, "Organ73_ChemLab", 0, "pure_cpu")
    elif re.search(r"\b(?:isotope|monoisotopic|m/z)\b", low) and re.search(r"(?:\d+[A-Z][a-z]?\d*|[A-Z][a-z]?\d+)", txt):
        _add(tier0, "Organ73_ChemLab", 0, "pure_cpu")
    elif re.search(r"\b(bcc|fcc|hcp|crystal\s+lattice|lattice\s+geometry|packing\s+factor|interstitial\s+void)\b", low) and any(
        v in low for v in ("comput", "calculat", "exact", "geometry", "packing", "radius", "void", "strain", "coord", "ratio", "analyz")
    ):
        _add(tier0, "Organ73_ChemLab", 0, "pure_cpu")
    elif any(k in low for k in ("lipinski", "qed", "mmff94", "pains", "drug-likeness", "molecular weight", "gibbs free energy", "delta g")) and any(
        m in low for m in ("aspirin", "caffeine", "ibuprofen", "acetaminophen", "paracetamol", "dopamine", "serotonin", "melatonin", "glucose", "benzene", "metformin", "resveratrol", "curcumin", "smiles", "kj/mol")
    ):
        _add(tier0, "Organ73_ChemLab", 0, "pure_cpu")

    if (re.search(r"\b[ACGTU]{15,}\b", txt) and any(k in low for k in ("dna", "rna", "orf", "translat", "primer", "tm", "santalucia", "crispr", "pam", "gc", "hairpin", "restriction", "sequence"))) or (
        "michaelis-menten" in low or ("michaelis" in low and ("vmax" in low or "kinetics" in low))
    ):
        _add(tier0, "Organ74_BioEngine", 0, "pure_cpu")

    if any(k in low for k in ("bell state", "chsh", "lindblad", "ghz state", "transverse-field ising", "bloch sphere", "von neumann entropy")) and any(
        v in low for v in ("simulat", "comput", "verif", "calculat", "run", "check", "solve", "exact", "t1", "t2", "decoher", "eigen")
    ):
        _add(tier0, "Organ75_QuantumLab", 0, "pure_cpu")

    _has_concrete_unit_expr = bool(
        len(txt) <= 450
        and ("\n" not in txt)
        and re.search(
            r"\bdimensional\s+(?:consistency|check|firewall)\s+(?:of|for)\s+[^:\n]{2,140}\d",
            low,
        )
    )
    if "pysindy" in low or ("sindy" in low and any(k in low for k in ("discover", "equation", "ode", "run"))) or (
        ("pint" in low and any(k in low for k in ("unit", "dimension", "check", "convert")))
        or (bool(re.search(r"\bdimensional\s+(?:consistency|check|firewall)\b", low)) and _has_concrete_unit_expr)
    ):
        _add(tier0, "Organ76_FormalCodePhysics", 0, "pure_cpu")

    if ("simpson" in low and any(k in low for k in ("paradox", "do-calculus", "backdoor", "causal"))) or ("backdoor" in low and "causal" in low) or (
        "nash equilibrium" in low and any(k in low for k in ("prisoner", "matching pennies", "payoff", "compute", "solve", "find"))
    ):
        _add(tier0, "Organ77_CausalStrategy", 0, "pure_cpu")

    if any(k in low for k in ("structural isomorphism", "cross-domain isomorphism", "exclusion memory", "falsification memory")):
        _add(tier0, "Organ78_FalsificationIsomorphism", 0, "pure_cpu")

    if sum(1 for k in ("zuker", "mccaskill", "rna fold", "secondary structure", "grantham", "frameshift", "pegrna", "off-target", "cpg") if k in low) >= 2:
        _add(tier0, "Organ106_GenomicsRNALab", 0, "pure_cpu")
    if sum(1 for k in ("gillespie", "fano factor", "turing morphogenesis", "gray-scott", "quasispecies", "error threshold", "moran fixation", "price equation", "kleiber") if k in low) >= 2:
        _add(tier0, "Organ107_LivingOrganismLab", 0, "pure_cpu")
    if sum(1 for k in ("blahut-arimoto", "channel capacity", "bimatrix", "shapley value", "simplicial hodge", "hodge decomposition", "hodge h^1", "hodge", "cohomological", "hollow cycle", "inverse participation", "ipr", "h^1") if k in low) >= 2:
        _add(tier0, "Organ108_InfoGameTopologyLab", 0, "pure_cpu")

    if sum(1 for k in ("lqr", "riccati", "kalman", "denavit-hartenberg", "rankine-hugoniot", "tsiolkovsky", "hohmann", "yoshikawa") if k in low) >= 2:
        _add(tier0, "Organ112_ControlRoboticsAeroLab", 0, "pure_cpu")
    if sum(1 for k in ("secp256k1", "ml-kem", "core-svp", "grover", "shor", "pbft", "byzantine", "quorum", "ecdsa", "ecdh", "raft", "3329") if k in low) >= 2 or ("pbft" in low and ("consensus" in low or bool(re.search(r"\bf\s*=\s*\d+", low)))):
        _add(tier0, "Organ113_CryptoPQCSystemsLab", 0, "pure_cpu")
    if (
        sum(1 for k in ("euler-bernoulli", "buckling", "mohr", "von mises", "tresca", "heat exchanger", "lmtd", "carnot", "brayton", "otto", "plane stress", "principal stress", "thermal efficiency", "thermally efficient", "efficient cycle", "second law of thermodynamics") if k in low) >= 2
        or ("heat engine" in low and ("th" in low or "tc" in low or "t_h" in low or "t_c" in low or "carnot" in low))
        or (("th" in low or "t_h" in low) and ("tc" in low or "t_c" in low) and any(k in low for k in ("efficient", "efficiency", "cycle", "thermal", "carnot", "engine")))
    ):
        _add(tier0, "Organ114_StructuralMechThermalLab", 0, "pure_cpu")
    if sum(1 for k in ("black-scholes", "put-call parity", "kelly", "vickrey-clarke-groves", "vcg", "markowitz", "cvar", "implied volatility", "european call", "greeks") if k in low) >= 2:
        _add(tier0, "Organ115_QuantEconRiskMechanismLab", 0, "pure_cpu")
    if sum(1 for k in ("roofline", "kirchhoff", "rlc", "mosfet", "cmos", "shannon-hartley", "sqnr", "amat", "nodal analysis") if k in low) >= 2:
        _add(tier0, "Organ110_SiliconCircuitsEELab", 0, "pure_cpu")
    if sum(1 for k in ("henderson-hasselbalch", "poiseuille", "pharmacokinet", "goldman-hodgkin-katz", "cable theory", "stdp", "seir", "anion gap") if k in low) >= 2:
        _add(tier0, "Organ111_ClinicalPhysiologyNeuroLab", 0, "pure_cpu")
    if (
        any(k in low for k in ("deltanet", "phase_e8", "phase_q2", "phaseattn", "phasemla", "phasepkt", "anomic decoupling", "tip-of-the-tongue", "super-bus", "superbus", "muse-glimmer", "iso-mla", "post-hoc mla"))
        or sum(1 for k in ("pre-rope", "partial-rope", "phaseqwen4", "phpkt001", "phpkt535", "vq4d", "e8", "gosset", "d4-32", "rotary_dim", "kv cache", "kv-cache", "kv vram", "kv budget", "kv footprint", "kv memory", "256k kv", "256k tokens", "vram envelope", "26b", "linearly average", "linearly averages", "recurrent snapshot", "1.125-bit", "1.125b", "2-bit ring", "l1 full precision", "l3 recall", "code-exec-24", "zador", "carrier cone", "plv1", "spherical lattice", "waterfill", "water-fill", "sigmoid gate", "sigmoid-gate", "kv-invariant", "kv invariant", "hippocamp", "spin glass", "spin-glass", "lse_bias", "lse bias", "chemical potential", "glass-liquid", "gemma 4", "gemma4", "3-tier", "fractal memory", "context horizon", "frontier thermometer", "phi_f", "dual-needle", "dual needle", "delta_b_auto", "db_auto", "phase memory", "correlated reliability", "p_miss", "voting floor", "s*_cross", "s_star_cross", "cross-frontier", "cross frontier", "gain crossover", "gl_diag", "rms jitter", "carrier_c", "l4 sleep", "multi-cartridge", "cartridge", "pre-speech", "df_m", "router entropy", "f(q, b)", "cauchy-schwarz", "receipt #13", "receipt 13", "engine v10", "specific heat", "c_v", "time-cell", "time cell", "antipodal", "commutative mind", "receipt #14", "receipt 14", "receipt #15", "receipt 15", "receipt #17", "receipt 17", "laws xi", "laws xv", "law xiii", "law xiv", "law xv", "law xix", "law xx", "x13", "x14", "x15", "x19", "x20", "riemannian whitening", "rg sleep", "belief dial") if k in low) >= 2
    ):
        _add(tier0, "Organ117_PhaseGaugeLatticeLab", 0, "pure_cpu")
    if (
        sum(1 for k in ("erdos-straus", "erdős-straus", "erdos straus", "diophantine", "mod 840", "mordell", "egyptian fraction", "pell equation", "continued fraction", "quadratic reciprocity", "legendre", "collatz", "parity vector", "stopping time") if k in low) >= 2
        or any(k in low for k in ("erdos-straus", "erdős-straus", "erdos straus"))
    ):
        _add(tier0, "Organ119_NumberTheoryDiophantineLab", 0, "pure_cpu")
    if sum(1 for k in ("tensor view", "strided", "ggml", "view_offs", "deadlock", "lock-order", "lock order", "wait-for", "litmus", "x86-tso", "store-buffering", "message-passing", "weak memory", "ieee-754", "ieee 754", "kahan", "fp16 overflow", "machine epsilon") if k in low) >= 2:
        _add(tier0, "Organ120_SystemsKernelConcurrencyLab", 0, "pure_cpu")
    if sum(1 for k in ("mcnemar", "benjamini-hochberg", "benjamini", "fdr", "holm-bonferroni", "multiple testing", "statistical power", "sample size", "cohen's d", "bootstrap ci", "n-gram overlap", "contamination", "train/test leakage", "p-values", "p-value") if k in low) >= 2:
        _add(tier0, "Organ121_CausalExperimentStatsEngine", 0, "pure_cpu")
    if sum(1 for k in ("power flow", "3-bus", "n-1", "contingency", "betz limit", "betz", "wind turbine", "power-coefficient", "power coefficient", "microgrid", "actuator disk", "shockley-queisser", "lcos", "lcoe", "radiative forcing", "stefan-boltzmann", "climate sensitivity") if k in low) >= 2:
        _add(tier0, "Organ122_EnergyGridClimatePhysicsLab", 0, "pure_cpu")
    if (
        "```sql" in low
        or any(k in low for k in ("sql discovery", "sql query", "organ 123", "organ123", "non-cuprate", "sub-50 nm"))
        or (sum(1 for k in ("supercon", "clinvar", "bioactivity", "sql", "query", "cross-join", "outliers") if k in low) >= 3)
    ):
        _add(tier0, "Organ123_SQLScienceAnalyst", 0, "pure_cpu")
    if (
        any(k in low for k in (
            "matrix chain", "matrix-chain", "scalar multiplication", "weighted interval",
            "non-overlapping interval", "interval scheduling", "bellman-ford", "bellman ford",
            "negative cycle", "negative-cycle", "convex hull", "monotone chain", "organ 124", "organ124",
        ))
        or ("4/101" in low or "4/109" in low or "4/137" in low)
    ):
        _add(tier0, "Organ124_AlgorithmicSynthesisSolver", 0, "pure_cpu")

    # --- Tier 1: External-Dependency Organs (always ordered AFTER Tier-0 pure-CPU organs!) ---
    if sum(1 for k in ("tm-score", "tmscore", "lddt", "kabsch", "ramachandran", "foldseek", "3di", "prostt5", "pdb", "mmcif", "swiss-prot", "allosteric hinge", "binding pocket") if k in low) >= 2:
        _add(tier1, "Organ116_StructuralProteomicsFoldLab", 1, "external_db_optional")

    combined = tier0 + tier1
    return combined[: max(1, int(max_organs))]


def promote_crystallized_motif_organs(
    council: list[dict[str, Any]],
    prompt: str,
    organ105_motifs: Any = None,
    *,
    allowed_readonly: set[str] | frozenset[str] | None = None,
    max_organs: int = 6,
) -> list[dict[str, Any]]:
    """
    SymbioteOS v106.0 Crystallized Circuit Fast-Path Router (< 0.1 ms, 0.0 MB VRAM):
    Promotes replay-verified emergent organ triads from Organ 105 (`match_motifs`)
    directly into the Hop-0 parallel council so learned high-synergy circuits execute
    as first-class autonomic reflexes instead of being rediscovered cold.
    """
    if organ105_motifs is None or not council or not hasattr(organ105_motifs, "match_motifs"):
        return list(council)[: max(1, int(max_organs))]
    out = list(council)
    present = {str(item.get("organ") or "") for item in out}
    try:
        matched = organ105_motifs.match_motifs(sorted(present), top_k=2)
    except Exception:
        return out[: max(1, int(max_organs))]
    for motif in matched:
        for cand_org in (motif.get("organs") or []):
            org = str(cand_org or "").strip()
            if not org or org in present or org == "Organ102_FormalProofKernel":
                continue
            if allowed_readonly is not None and org not in allowed_readonly:
                continue
            if len(out) >= max(1, int(max_organs)):
                break
            present.add(org)
            out.append({
                "organ": org,
                "payload": prompt,
                "tier": 0,
                "kind": f"crystallized_motif:{motif.get('motif_id', 'm')}",
            })
    return out[: max(1, int(max_organs))]


def detect_polymath_science_pre_dispatch(prompt: str) -> tuple[str, str] | None:
    """
    Backward-compatible primary Hop-0 pre-dispatch selector backed by
    `plan_polymath_hop0_council` (returns the top Tier-0/Tier-1 specialist).
    """
    council = plan_polymath_hop0_council(prompt, max_organs=4)
    if not council:
        return None
    first = council[0]
    return (str(first["organ"]), str(first["payload"]))


_SHORT_AFFIRMATIVE_RE = re.compile(
    r"^\s*(?:yeah|yes|yep|yup|sure|ok|okay|do it|go ahead|run it|fire it|fire that|please do|try it|go for it|pull it)\b",
    re.I,
)


def detect_followup_offered_organ(prompt: str, prev_assistant_text: str) -> tuple[str, str] | None:
    """
    1-turn conversational tool-offer carry-over: when the previous assistant message
    offered to call a read-only status organ (e.g. 'Want me to fire Organ 59?') and
    the user replies with a short affirmative ('yeah', 'do it'), return that organ
    so it executes fresh at Hop #0 instead of reciting stale numbers from history!
    """
    txt = str(prompt or "").strip()
    prev = str(prev_assistant_text or "").strip()
    if not txt or not prev or len(txt) > 64:
        return None
    if not _SHORT_AFFIRMATIVE_RE.search(txt):
        return None
    # Require the prior assistant message to actually contain an offer/question
    if "?" not in prev and not any(k in prev.lower() for k in ("want me to", "shall i", "i can call", "i can run", "i can fire", "fresh live readout")):
        return None
    for name, default_payload, pat in _EXPLICIT_NAMED_ORGANS:
        if name == "Organ69_Imagine":
            # Never hijack "yes" after an Organ 69 image offer into a dry "status" dump;
            # let DynamicOrganSchemaRouter force Organ69_Imagine so Qwen4 renders the offered image!
            if not any(k in prev.lower() for k in ("status", "packs", "models", "health")):
                continue
        if pat.search(prev):
            return name, default_payload
    return None


_OLYMPIAD_SETUP_RE = re.compile(
    r"\b(triangle|circle|polygon|tetrahedron|sphere|vertices|inscribed|circumscribed|"
    r"tangent|perpendicular|parallel|grid|coloring|subsets|permutations|combinations|"
    r"remainder when|divided by 1000|positive integer|real numbers|complex numbers|"
    r"satisfies|find the number of|prove that|show that|suppose that|let [a-z] be)\b",
    flags=re.I,
)

_WORD_PROBLEM_RE = re.compile(
    r"\b(each|every|percent|percentage|altogether|remaining|swam away|spent|earned|"
    r"twice as|half of|times as|per hour|per day|per week|total cost|average|ratio|"
    r"how many|how much)\b",
    flags=re.I,
)


def adaptive_mti_min_tokens(prompt: str) -> int:
    """
    Law 35 v2 ('First, Do No Harm'): Scale the minimum thought tokens before MTI arms
    so conceptual problem formulation on multi-clause word problems and Olympiad math
    is NEVER aborted prematurely before equations are derived.
      - Direct single-step computation (<180 chars, no Olympiad/word-problem framing): 64t
      - Multi-clause word problem (e.g. GSM-Symbolic P2): 240t
      - Deep Olympiad / geometry / combinatorics / multi-condition problem (e.g. AIME): 380t
    """
    txt = str(prompt or "").strip()
    n_ch = len(txt)
    if n_ch >= 420 or len(_OLYMPIAD_SETUP_RE.findall(txt)) >= 2:
        return 380
    if n_ch >= 180 or len(_WORD_PROBLEM_RE.findall(txt)) >= 2 or bool(_OLYMPIAD_SETUP_RE.search(txt)):
        return 240
    return 64


def has_computation_setup(partial_thought: str) -> bool:
    """
    Distinguish Conceptual-Setup Entropy (still reading English prose) from
    Arithmetic-Stall Entropy (equations/numbers are already on the whiteboard).
    """
    txt = str(partial_thought or "")
    if len(txt) < 120:
        return False
    math_ops = re.findall(r"(?:[=+\-*/^]|\\frac|\bmod\b|\bgcd\b|\bdet\b)", txt)
    nums = re.findall(r"\b\d+\b", txt)
    return len(math_ops) >= 3 and len(nums) >= 3


def is_computational_prompt(
    prompt: str,
    *,
    prompt_domain: str = "GENERAL",
    organ_eligible: bool = False,
) -> bool:
    """
    Deterministic gate deciding whether a prompt is eligible for Law 35
    Mid-Thought MTI Organ Interruption. Strictly avoids firing on casual chat
    or non-computational meta-audit English prose.
    """
    txt = str(prompt or "").strip()
    if not txt or _CASUAL_BLOCK_RE.search(txt):
        return False
    dom = str(prompt_domain or "GENERAL").strip().upper()
    if dom in ("MATH", "MATH_EXACT", "CODE", "CODE_EXEC", "GRAPH", "GRAPH_LOGIC", "LOGIC", "FINANCE"):
        return True
    if _MATH_STRUCTURE_RE.search(txt):
        return True
    # Dense numeric / symbolic expression heuristic (e.g. >= 2 numbers + operator)
    nums = re.findall(r"\b\d+(?:\.\d+)?\b", txt)
    if len(nums) >= 2 and any(op in txt for op in ("+", "-", "*", "/", "=", "^", "%", "$")):
        return True
    return False


class Law35MTIInterruptController:
    """
    Law 35: True Mid-Thought MTI (Mid-Thinking Interruption) Controller.

    Monitors streaming `<think>` per-token Shannon entropy H_t (bits) and
    top-1/top-2 logit margin m_t (nats). When a localized uncertainty cliff
    persists (`cliffs_required` spikes inside a rolling `cliff_window` after
    at least `min_tokens_before_interrupt` thought tokens) on a computational
    prompt, pauses `<think>` immediately (at most once per turn) and triggers
    a deterministic CPU organ handoff.
    """

    def __init__(
        self,
        *,
        enabled: bool = True,
        eligible: bool = False,
        budget_tokens: int = 2048,
        h_cliff_bits: float = 1.55,
        margin_cliff_nats: float = 0.32,
        cliffs_required: int = 3,
        cliff_window: int = 10,
        min_tokens_before_interrupt: int = 44,
    ) -> None:
        self.enabled = bool(enabled)
        self.eligible = bool(eligible)
        self.budget_tokens = max(0, int(budget_tokens))
        self.h_cliff_bits = float(h_cliff_bits)
        self.margin_cliff_nats = float(margin_cliff_nats)
        self.cliffs_required = max(2, int(cliffs_required))
        self.cliff_window = max(self.cliffs_required, int(cliff_window))
        self.min_tokens_before_interrupt = max(16, int(min_tokens_before_interrupt))

        self._cliff_ring: deque[int] = deque(maxlen=self.cliff_window)
        self._h_ring: deque[float] = deque(maxlen=self.cliff_window)
        self.thought_steps_seen: int = 0
        self.total_cliffs: int = 0
        self.peak_h_bits: float = 0.0
        self.interrupted: bool = False
        self.trigger_token: int = 0
        self.trigger_reason: str = "NONE"
        self.organ_dispatched: str | None = None
        self.organ_verified: bool = False
        self.repaired: bool = False
        self.fallback_used: bool = False

    @classmethod
    def for_prompt(
        cls,
        prompt: str,
        *,
        enabled: bool = True,
        eligible: bool = False,
        budget_tokens: int = 2048,
    ) -> "Law35MTIInterruptController":
        """
        Law 35 v2 prompt-adaptive constructor ('First, Do No Harm'):
          - Adapts minimum thought floor (64t / 240t / 380t) to problem complexity
          - Uses tighter sustained cliff thresholds (H >= 1.70b or margin <= 0.26, 4/10)
            on multi-step word and Olympiad problems to eliminate premature setup aborts.
        """
        floor_t = adaptive_mti_min_tokens(prompt)
        is_complex = floor_t >= 240
        return cls(
            enabled=enabled,
            eligible=eligible,
            budget_tokens=budget_tokens,
            h_cliff_bits=1.70 if is_complex else 1.55,
            margin_cliff_nats=0.26 if is_complex else 0.32,
            cliffs_required=4 if is_complex else 3,
            cliff_window=10,
            min_tokens_before_interrupt=floor_t,
        )

    def observe_thought_step(
        self,
        h_bits: float,
        margin_nats: float = 3.0,
        *,
        thought_tokens: int | None = None,
        partial_thought: str | None = None,
    ) -> tuple[bool, dict[str, Any]]:
        """
        Observe one streaming `<think>` logprob step.
        Returns `(should_interrupt_now, snapshot_dict)`.
        Guaranteed to return `True` at most ONCE per turn.
        When `partial_thought` is provided on complex prompts (floor >= 240t), requires
        `has_computation_setup(partial_thought)` so conceptual setup is never aborted early.
        """
        h = max(0.0, float(h_bits))
        m = max(0.0, float(margin_nats))
        self.thought_steps_seen += 1
        tok_n = int(thought_tokens) if thought_tokens is not None else self.thought_steps_seen
        if h > self.peak_h_bits:
            self.peak_h_bits = h

        is_cliff = 1 if (h >= self.h_cliff_bits or m <= self.margin_cliff_nats) else 0
        self._cliff_ring.append(is_cliff)
        self._h_ring.append(h)
        if is_cliff:
            self.total_cliffs += 1

        rolling_cliffs = sum(self._cliff_ring)
        setup_ok = True
        if partial_thought is not None and self.min_tokens_before_interrupt >= 240:
            setup_ok = has_computation_setup(partial_thought)
        if (
            self.enabled
            and self.eligible
            and not self.interrupted
            and tok_n >= self.min_tokens_before_interrupt
            and rolling_cliffs >= self.cliffs_required
            and setup_ok
        ):
            self.interrupted = True
            self.trigger_token = tok_n
            win_peak = max(self._h_ring) if self._h_ring else h
            self.trigger_reason = (
                f"LAW35_MTI_CLIFF(tok={tok_n},cliffs={rolling_cliffs}/{self.cliff_window},"
                f"H={win_peak:.2f}b,m={m:.2f})"
            )
            return True, {
                "token_idx": tok_n,
                "rolling_cliffs": rolling_cliffs,
                "cliff_window": self.cliff_window,
                "peak_h_bits": round(win_peak, 4),
                "margin_nats": round(m, 4),
                "reason": self.trigger_reason,
                "saved_budget_remaining": max(0, self.budget_tokens - tok_n),
            }

        return False, {
            "token_idx": tok_n,
            "rolling_cliffs": rolling_cliffs,
            "peak_h_bits": round(self.peak_h_bits, 4),
        }

    def record_handoff_outcome(
        self,
        *,
        organ_name: str | None,
        verified: bool,
        repaired: bool = False,
        fallback_used: bool = False,
    ) -> None:
        self.organ_dispatched = organ_name
        self.organ_verified = bool(verified)
        self.repaired = bool(repaired)
        self.fallback_used = bool(fallback_used)

    def summary(self) -> dict[str, Any]:
        saved = max(0, self.budget_tokens - self.trigger_token) if (self.interrupted and self.budget_tokens > 0) else 0
        return {
            "law": "Law 35 Mid-Thought MTI Organ Interruption",
            "enabled": self.enabled,
            "eligible": self.eligible,
            "interrupted": self.interrupted,
            "trigger_token": self.trigger_token,
            "peak_h_bits": round(self.peak_h_bits, 4),
            "total_cliffs": self.total_cliffs,
            "trigger_reason": self.trigger_reason,
            "organ_dispatched": self.organ_dispatched,
            "organ_verified": self.organ_verified,
            "repaired": self.repaired,
            "fallback_used": self.fallback_used,
            "tokens_saved_vs_budget": saved,
        }


def build_mti_extraction_messages(
    user_message: str,
    partial_thought: str,
    cliff_info: dict[str, Any],
    *,
    forced_schema_block: str = "",
) -> list[dict[str, str]]:
    """
    Build a concise zero-thinking MTI Organ Extraction Bridge prompt that turns
    a paused reasoning trace into an exact deterministic CPU Organ 16 script
    (or an explicitly requested typed Polymath/status organ call such as Organ82_PhysicsLab).
    """
    sketch = re.sub(r"\s+", " ", str(partial_thought or "")).strip()
    if len(sketch) > 1500:
        sketch = sketch[:450] + " ... " + sketch[-1050:]
    named_organ = detect_explicit_named_organ(user_message)
    named_hint = ""
    if forced_schema_block:
        named_hint += (
            "\nIMPORTANT: The user explicitly requested typed Polymath/domain organ(s). "
            "PREFER invoking the matching typed organ from the schema below (using exact JSON arguments) "
            "instead of writing ad-hoc Organ16_PythonExec code:\n"
            f"{forced_schema_block[:1200]}\n"
        )
    elif named_organ is not None:
        o_name, o_pay = named_organ
        named_hint = (
            f"\nIMPORTANT: The user explicitly requested live telemetry from `{o_name}`.\n"
            f'If live status from `{o_name}` is requested, emit: <organ_call name="{o_name}">{o_pay}</organ_call>\n'
        )
    sys_msg = (
        "You are SymbioteOS Law 35 v2 Mid-Thought Verification Bridge ('First, Do No Harm'). "
        "Your reasoning stream hit a localized calculation stall; translate the ALREADY-DERIVED setup into a concise, "
        "exact deterministic CPU verification call.\n"
        "Output ONLY a single XML tag:\n"
        '<organ_call name="Organ16_PythonExec">\n'
        "# concise Python 3 code. PRELOADED libraries & helpers (do NOT re-implement from scratch):\n"
        "#   numpy (np), scipy, sympy, mpmath, networkx, z3, math, Fraction, Decimal, itertools,\n"
        "#   modinv(a,m), poly_eval(coeffs,x), det_exact(M), is_prime(n), factorint(n),\n"
        "#   bellman_ford(n_nodes, edges, src=0), toposort_or_cycle(nodes, edges)\n"
        "# RULES:\n"
        "#   1. Encode EVERY constraint, fraction, unit, and edge condition from the problem statement verbatim.\n"
        "#   2. Print key intermediate sanity checks AND the exact final answer so framing can be audited.\n"
        "#   3. NEVER use .format() (use f-strings). NEVER import os, sys, open, input, subprocess, pathlib, socket.\n"
        "#   4. Keep scripts COMPACT (<= 45 lines, <= 2500 chars): NO ASCII-art banners (`'='*70`) and NO long prose essays inside print(\"\"\"...\"\"\"). Print ONLY compact verified values/tables.\n"
        "#   5. If the problem formulation in the reasoning sketch is NOT yet complete enough to model faithfully, output NO_ORGAN.\n"
        "</organ_call>\n"
        + named_hint
        + "If exact computation is not yet cleanly formulated or not needed, output NO_ORGAN."
    )
    usr_msg = (
        f"Problem:\n{user_message}\n\n"
        f"[Paused reasoning sketch at token {cliff_info.get('token_idx', 0)}, H={cliff_info.get('peak_h_bits', 0):.2f}b]:\n"
        f"{sketch}\n\n"
        + (
            f'Emit ONLY `<organ_call name="{named_organ[0]}">{named_organ[1]}</organ_call>` or `<organ_call name="Organ16_PythonExec">...</organ_call>` cleanly.'
            if named_organ is not None
            else 'Emit ONLY `<organ_call name="Organ16_PythonExec">...</organ_call>` to compute the exact answer cleanly.'
        )
    )
    return [
        {"role": "system", "content": sys_msg},
        {"role": "user", "content": usr_msg},
    ]


def build_mti_repair_messages(
    user_message: str,
    failed_code: str,
    error_msg: str,
) -> list[dict[str, str]]:
    """1-hop bounded reflexive repair prompt when an MTI Python script fails AST/runtime checks."""
    sys_msg = (
        "You are SymbioteOS Law 35 Reflexive Organ Repair Bridge. "
        "Fix the Python script error cleanly using preloaded libraries and stdlib Python. "
        "Preloaded: numpy (np), scipy, sympy, mpmath, networkx, z3, math, Fraction, Decimal, itertools, "
        "modinv(a,m), poly_eval(coeffs,x), det_exact(M), is_prime(n), factorint(n), bellman_ford(n_nodes, edges, src=0), toposort_or_cycle(nodes, edges). "
        "NEVER use .format() (use f-strings), NEVER import os/sys/open/input/subprocess/socket, keep script COMPACT (<= 40 lines, zero ASCII banners or prose print essays). "
        'Output ONLY `<organ_call name="Organ16_PythonExec">...</organ_call>`.'
    )
    usr_msg = (
        f"Problem:\n{user_message}\n\n"
        f"Previous script:\n```python\n{failed_code[:1200]}\n```\n\n"
        f"Sandbox error:\n{error_msg[:300]}\n\n"
        "Rewrite a bug-free pure Python 3 script inside `<organ_call name=\"Organ16_PythonExec\">...</organ_call>` "
        "that prints ONLY the exact final answer."
    )
    return [
        {"role": "system", "content": sys_msg},
        {"role": "user", "content": usr_msg},
    ]


_FENCED_PY_RE = re.compile(r"```(?:python|py)?\s*\n([\s\S]*?)```", flags=re.I)
_XML_ORGAN_RE = re.compile(r'<organ_call\s+name=["\']([^"\']+)["\']\s*>([\s\S]*?)</organ_call>', flags=re.I)


def extract_mti_organ_call(raw_text: str) -> tuple[str, str] | None:
    """Extract an organ call emitted by the Law 35 MTI Extraction Bridge."""
    txt = str(raw_text or "").strip()
    if not txt or "NO_ORGAN" in txt.upper():
        return None
    m_xml = _XML_ORGAN_RE.search(txt)
    if m_xml:
        name = m_xml.group(1).strip()
        payload = m_xml.group(2).strip()
        # Strip accidental markdown code fences inside XML tag
        m_inner = _FENCED_PY_RE.search(payload)
        if m_inner:
            payload = m_inner.group(1).strip()
        if name and payload:
            return name, payload
    m_py = _FENCED_PY_RE.search(txt)
    if m_py:
        code = m_py.group(1).strip()
        if code and ("print(" in code or "=" in code):
            return "Organ16_PythonExec", code
    return None


def evaluate_thermodynamic_context_blindness(
    *,
    phi_f_min: float | None,
    n_eff: int = 16384,
    alpha_tier: float = 0.6803,
    applied_delta_b: float | None = None,
) -> dict[str, Any]:
    """
    Law 35 MTI / Organ 60 Active Inquiry thermodynamic context-blindness probe (`0.0 MB` VRAM).
    Uses Engine v9.0 Frontier Thermometer `phi_f(h) = LSE_f(h) - ln(n_front)` to flag
    uncompensated negative-cone archive collapse before hallucinated synthesis.
    Explicitly separates verified compressed-archive stability from open general-hallucination hypotheses.
    """
    from symbioteos.core.organ109_gauge_holonomy import compute_thermodynamic_wilson_axis

    ax = compute_thermodynamic_wilson_axis(
        phi_f_min,
        n_eff=n_eff,
        alpha_tier=alpha_tier,
        applied_delta_b=applied_delta_b,
    )
    should_pause = bool(ax["context_blindness_alert"])
    return {
        **ax,
        "should_trigger_mti_caution": should_pause,
        "recommended_action": (
            "APPLY_AUTO_LSE_BIAS_OR_ESCALATE_L2_Q2" if should_pause else "PROCEED_NORMAL"
        ),
        "epistemic_scope": "VERIFIED_ARCHIVE_THERMODYNAMICS; general_non_compressed_hallucination=OPEN_EMPIRICAL_HYPOTHESIS",
        "gpu_vram_mb": 0.0,
    }
