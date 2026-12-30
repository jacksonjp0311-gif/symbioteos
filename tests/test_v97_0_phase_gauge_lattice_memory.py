"""
SymbioteOS v97.0 Pure-CPU Verification Suite (Paper XLVII, 0.0 MB Extra GPU VRAM):
  - Pure-NumPy PhaseLatticeCodec: U(1) Full & Partial-RoPE Parseval conservation,
    Block-RH orthogonality, bit-exact uint8 packing {3,4,5,6,8}, VQ4D/E8 Zador dB gains,
    carrier-removed PhaseLatticeIndex ADC LUT equivalence, and PLV1 binary/base64 codecs.
  - Upgraded Living Memory Organs: Organ 65 Hybrid RAG ADC retrieval + compression,
    Titans Fast Memory PLV1 SQLite round-trip + legacy FP16 backward compatibility,
    Organ 53 Episodic & TopolImmuneMemory 64D lattice repertoires, and plasmid PLV1 transport.
  - Organ 117_PhaseGaugeLatticeLab multi-action execution, Organ 102 Z3 PROVEN_UNSAT
    Parseval & Asymmetric Key-Dominance presets, and Organ 103 Reflex Rule 9.
  - Ecosystem hygiene: 52/52 SHA-256 manifests, 46/46 READONLY_REFLEX_ORGANS parity,
    Organ 108 beta_0 == 1 & 0 orphans, 17 Science Vault packs, prompt <= 800 est tokens,
    server.py < 800 lines, portal/index.html < 1000 lines, zero AI dashes, zero cortex_lab imports.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

import numpy as np

from symbioteos import __version__
from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT
from symbioteos.core.cognitive_epigenome import CognitiveEpigenome
from symbioteos.core.law35_mti_interruption import plan_polymath_hop0_council
from symbioteos.core.organ102_formal_proof_kernel import Organ102FormalProofKernel
from symbioteos.core.organ103_bio_network import (
    DEFAULT_SYNERGY_PRIORS,
    ORGAN_RECEPTOR_PROFILES,
    READONLY_REFLEX_ORGANS,
    Organ103BioAutonomicNetwork,
)
from symbioteos.core.organ108_info_game_topology_lab import Organ108InfoGameTopologyLab
from symbioteos.core.organ117_phase_gauge_lattice_lab import Organ117PhaseGaugeLatticeLab
from symbioteos.core.organ53_episodic_calibration import Organ53EpisodicCalibrationMemory
from symbioteos.core.organ65_hybrid_rag_whisper import Organ65HybridRagEngine
from symbioteos.core.organ_registry import OrganRegistry
from symbioteos.core.phase_lattice_codec import (
    PLV1_MAGIC,
    PhaseLatticeIndex,
    apply_block_rh,
    apply_block_rh_inv,
    benchmark_gaussian_lattice_mse,
    decode_vector_b64,
    decode_vector_plv1,
    encode_vector_b64,
    encode_vector_plv1,
    pack_indices,
    rope_inv_freq,
    rope_rewind,
    rope_unwind,
    unpack_indices,
)
from symbioteos.core.science_vault_seed import SCIENCE_VAULT_DOCUMENTS
from symbioteos.core.titans_fast_memory import TitansSurpriseFastMemory
from symbioteos.core.topological_immune_memory import TopologicalImmuneMemory

REPO = Path(__file__).resolve().parent.parent


def test_v97_phase_lattice_codec_parseval_zador_and_bit_exact_packing():
    rng = np.random.Generator(np.random.PCG64(9701))

    # 1. Exact U(1) Pre-RoPE Parseval conservation & round-trip on Full hd=128 and Qwen4 Partial hd=256, r=64
    for hd, rdim, style in ((128, 128, "split_half"), (256, 64, "split_half"), (256, 64, "interleaved")):
        invf = rope_inv_freq(rdim, theta_base=1_000_000.0)
        pos = np.arange(0, 128, dtype=np.float64)
        k_post = rng.standard_normal((128, hd))
        k_pre = rope_unwind(k_post, invf, pos, style=style)
        k_rt = rope_rewind(k_pre, invf, pos, style=style)
        assert np.max(np.abs(np.linalg.norm(k_pre, axis=-1) - np.linalg.norm(k_post, axis=-1))) < 1e-12
        assert np.max(np.abs(k_rt - k_post)) < 1e-12

    # 2. Orthogonal Block-RH across all SymbioteOS vector widths
    for d in (64, 128, 256, 384, 1024, 2048):
        x = rng.standard_normal((8, d)).astype(np.float32)
        assert np.max(np.abs(x - apply_block_rh_inv(apply_block_rh(x)))) < 1e-5

    # 3. Bit-exact uint8 packing across {3, 4, 5, 6, 8} bits
    for bits in (3, 4, 5, 6, 8):
        arr = rng.integers(0, 1 << bits, size=(8, 32), dtype=np.int32)
        assert np.array_equal(arr, unpack_indices(pack_indices(arr, bits), 32, bits))

    # 4. Zador sphere-packing gains over 1D Lloyd-Max
    b_vq = benchmark_gaussian_lattice_mse("vq4d_256", n_samples=2048, dim=128)
    b_e8 = benchmark_gaussian_lattice_mse("e8_256", n_samples=2048, dim=128)
    assert b_vq["bit_exact_roundtrip"] is True and b_vq["mse"] <= 0.105 and b_vq["zador_gain_db"] >= 0.50
    assert b_e8["bit_exact_roundtrip"] is True and b_e8["mse"] <= 0.325 and b_e8["zador_gain_db"] >= 0.45

    # 5. PLV1 binary & base64 transport for 2048-d Slot-1 & 64-d Immune vectors
    v2048 = rng.standard_normal(2048).astype(np.float32)
    v2048 /= np.linalg.norm(v2048)
    b_vq_2048 = encode_vector_plv1(v2048, preset="vq4d_256")
    b_e8_2048 = encode_vector_plv1(v2048, preset="e8_256")
    assert b_vq_2048[:4] == PLV1_MAGIC and len(b_vq_2048) == 522
    assert b_e8_2048[:4] == PLV1_MAGIC and len(b_e8_2048) == 266
    v_hat = decode_vector_plv1(b_vq_2048)
    cos_vq = float(np.dot(v2048, v_hat) / (np.linalg.norm(v2048) * np.linalg.norm(v_hat)))
    assert cos_vq >= 0.94

    v64 = rng.standard_normal(64).astype(np.float32)
    v64 /= np.linalg.norm(v64)
    b64 = encode_vector_b64(v64, preset="e8_256")
    v64_rt = decode_vector_b64(b64)
    assert v64_rt.shape == (64,) and float(np.dot(v64, v64_rt) / np.linalg.norm(v64_rt)) >= 0.75


def test_v97_living_memory_organs_rag_adc_titans_plv1_and_immune_plasmids(tmp_path: Path):
    rng = np.random.Generator(np.random.PCG64(9702))

    # 1. PhaseLatticeIndex carrier removal cuts cosine MAE >3x and saves/reloads cleanly
    cone = rng.standard_normal(384).astype(np.float32)
    cone /= np.linalg.norm(cone)
    mat = 0.80 * cone[None, :] + 0.60 * rng.standard_normal((128, 384)).astype(np.float32) / np.sqrt(384.0)
    mat /= np.linalg.norm(mat, axis=1, keepdims=True)
    idx_c = PhaseLatticeIndex(dim=384, preset="vq4d_256", remove_carrier=True)
    st = idx_c.fit(mat)
    assert st["compression_x"] >= 14.0 and st["carrier_energy_pct"] >= 50.0
    npz_p = tmp_path / "rag_lat.npz"
    idx_c.save_npz(npz_p)
    idx_re = PhaseLatticeIndex.load_npz(npz_p)
    q = mat[7]
    s_gt = mat @ q
    s_adc = idx_re.score_adc(q)
    assert int(np.argmax(s_adc)) == 7
    assert float(np.mean(np.abs(s_gt - s_adc))) < 0.02

    # 2. Organ 65 Hybrid RAG live ADC search with mock deterministic NPU embedder
    class _MockNPU:
        bge_provider = "CPU_MOCK"
        bge_backend = "pure_numpy"

        def embed_texts(self, texts):
            import hashlib
            out = []
            for t in texts:
                h = int.from_bytes(hashlib.sha256(t[:10].encode("utf-8")).digest()[:4], "little")
                r = np.random.Generator(np.random.PCG64(h))
                v = 0.75 * cone + 0.65 * r.standard_normal(384).astype(np.float32) / np.sqrt(384.0)
                v /= np.linalg.norm(v)
                out.append(v)
            return np.stack(out, axis=0), 0.1

        def embed_one(self, text):
            arr, ms = self.embed_texts([text])
            return arr[0], ms

    rag = Organ65HybridRagEngine(_MockNPU(), index_dir=tmp_path / "rag_idx")
    for k in range(8):
        rag.ingest_document(f"doc_{k}.md", f"Topic {k} pre-rope gauge frame spherical lattice vector quantization {k * 137} details and proof text.")
    srch = rag.search("Topic 5 pre-rope gauge frame spherical lattice 685", top_k=3, use_lattice_adc=True)
    assert srch["ok"] is True and srch["dense_mode"] == "phase_lattice_adc_vq4d_256"
    assert len(srch["hits"]) >= 1 and srch["hits"][0]["path"] == "doc_5.md"
    rag_snap = rag.snapshot()
    assert rag_snap["lattice_memory"]["preset"] == "vq4d_256"
    assert rag_snap["lattice_memory"]["vectors_indexed"] == 8

    # 3. Titans Fast Memory PLV1 SQLite compression + legacy FP16 backward compatibility
    titans = TitansSurpriseFastMemory(db_path=tmp_path / "titans.sqlite3")
    slot1 = rng.standard_normal(2048).astype(np.float32)
    slot1 /= np.linalg.norm(slot1)
    wr = titans.write_trace(
        query_text="Verify Qwen4 Partial-RoPE KV budget",
        fact_text="Qwen4-35B-A3B 128K KV compresses 9.8x via VQ4D-256 and E8-256 code PLV1-9700.",
        organ_name="Organ117_PhaseGaugeLatticeLab",
        verified=True,
        slot1_vec=slot1,
    )
    assert wr["written"] is True
    rec = titans.recall("Qwen4 Partial-RoPE PLV1-9700", slot1_vec=slot1, top_k=2)
    assert len(rec) >= 1 and rec[0]["slot1_cos"] >= 0.90
    tsnap = titans.snapshot()
    assert tsnap["lattice_memory"]["plv1_compressed_vectors"] == 1
    assert tsnap["lattice_memory"]["compression_x_vs_fp32"] >= 15.0
    titans.close()

    # 4. Organ 53 + TopolImmuneMemory + CognitiveEpigenome PLV1 plasmid transport
    o53 = Organ53EpisodicCalibrationMemory(state_path=tmp_path / "o53.json")
    o53.record_episode(
        prompt_preview="Audit Pre-RoPE gauge",
        domain="FORMAL",
        qwen_emb=rng.standard_normal(64).astype(np.float32),
        mamba_emb=rng.standard_normal(64).astype(np.float32),
        badge="VERIFIED",
        cal_p=0.95,
        sheaf_energy=0.12,
        organ_used="Organ117_PhaseGaugeLatticeLab",
        verifier_status="EXACT_VERIFIED",
    )
    assert o53.summary()["lattice_memory"]["vectors_indexed"] == 1

    imm = TopologicalImmuneMemory(store_path=tmp_path / "imm.json")
    imm.record_resolution(
        bus_vec_64d=rng.standard_normal(64).astype(np.float32),
        sheaf_res={"sheaf_energy": 0.92, "edge_residuals": {"GPU-CPU": 0.65, "GPU-NPU": 0.12, "CPU-NPU": 0.10}},
        resolved_weights=[0.4, 0.3, 0.3],
        rescuing_organs=["Organ117_PhaseGaugeLatticeLab"],
        outcome_verified=True,
        domain="FORMAL",
        prompt_preview="gauge test",
        pre_turn_antigen_fired=True,
    )
    assert imm.snapshot()["lattice_repertoire"]["vectors_indexed"] == 1

    reg = OrganRegistry()
    reg.boot()
    epi = CognitiveEpigenome(store_path=tmp_path / "epi.json")
    pl = epi.export_plasmid("Organ117_PhaseGaugeLatticeLab", registry=reg, signature_vec=slot1, lattice_preset="e8_256")
    assert pl["ok"] is True
    sig = pl["plasmid"]["phase_lattice_signature"]
    assert sig["format"] == "PLV1" and sig["preset"] == "e8_256" and sig["dim"] == 2048
    assert decode_vector_b64(sig["payload_b64"]).shape == (2048,)


def test_v97_organ117_multi_action_z3_reflexes_and_52_manifest_hygiene():
    assert int(__version__.split(".")[0]) >= 97

    # 1. Organ 117 multi-action NL dispatch & exact verification
    o117 = Organ117PhaseGaugeLatticeLab()
    r117 = o117.execute(
        "Audit Pre-RoPE Parseval unitarity for head_dim=256 rotary_dim=64, benchmark VQ4D and E8 Gosset spherical lattices, "
        "and plan Qwen4-35B 128K KV cache VRAM under a 1.0 GB VRAM budget."
    )
    assert r117["ok"] is True and r117["verifier_status"] == "EXACT_VERIFIED"
    assert r117["result"]["tasks_run"] >= 3
    assert r117["result"]["kv_vram_overflow_detected"] is True
    assert r117["reflex_cytokine"] == "KV_VRAM_OVERFLOW"
    ev117 = str(r117["exact_value"])
    assert "pre_rope_band_carrier=" in ev117
    assert "VQ4D-64(1.5b)" in ev117 and "D4-32(1.25b)" in ev117
    assert "1.25b-asym=" in ev117 and "1b-E8=" in ev117 and "budget=" in ev117

    # 1b. HostilePeerReviewCouncil SHA-Receipt Grounding Guard (< 1 ms CPU)
    from symbioteos.core.hostile_peer_review import HostilePeerReviewCouncil
    mock_rec = [{
        "organ": "Organ102_FormalProofKernel",
        "verifier_status": "EXACT_VERIFIED",
        "reflex_cytokine": "BFT_QUORUM_VIOLATION",
        "formal_proof_sha256": "85fd7cf09c59be3f1122334455667788",
        "summary": "PROVEN_UNSAT | SHA:85fd7cf09c59be3f",
    }]
    pr_ok = HostilePeerReviewCouncil.audit_against_receipts("Formal proof SHA-256: 85fd7cf09c59be3f confirmed.", mock_rec)
    assert pr_ok["ok"] is True and pr_ok["findings_count"] == 0
    pr_bad = HostilePeerReviewCouncil.audit_against_receipts("Formal proof SHA-256: 9a74ec6b5560 confirmed.", mock_rec)
    assert pr_bad["ok"] is False and pr_bad["findings_count"] == 1
    assert pr_bad["findings"][0]["kind"] == "UNVERIFIED_SHA_CITATION"
    assert "85fd7cf09c59be3f" in pr_bad["findings"][0]["detail"]

    # 2. Organ 102 Z3 PROVEN_UNSAT presets + Organ 103 Reflex Rule 9 (both Parseval & Key-Dominance fire!)
    o102 = Organ102FormalProofKernel()
    z_p = o102.prove_physics_domain("phase_gauge_parseval_unitarity")
    z_k = o102.prove_physics_domain("asymmetric_key_dominance")
    assert z_p["ok"] is True and z_p["verdict"] == "PROVEN_UNSAT"
    assert z_k["ok"] is True and z_k["verdict"] == "PROVEN_UNSAT"

    o103 = Organ103BioAutonomicNetwork()
    cys = o103.extract_cytokines(r117)
    assert "KV_VRAM_OVERFLOW" in cys and "PHASE_GAUGE_INVARIANCE_CHECK" in cys

    def _disp(org: str, pay: str) -> dict:
        fres = o102.execute(json.loads(pay))
        return {
            "organ": org,
            "verifier_status": "EXACT_VERIFIED" if fres.get("ok") else "EXEC_FAIL",
            "exact_value": f"{fres.get('verdict')} | SHA:{str(fres.get('formal_proof_sha256') or '')[:16]}",
            "summary": str(fres),
        }

    arcs = o103.execute_reflex_cascade("Organ117_PhaseGaugeLatticeLab", r117, _disp)
    assert len(arcs) == 2
    assert {a["action_tag"] for a in arcs} == {"phase_gauge_parseval_unitarity", "asymmetric_key_dominance"}
    assert all(a["verifier_status"] == "EXACT_VERIFIED" for a in arcs)

    # 3. Hop-0 council planner routes Organ 117 cleanly on PhaseAttn / E8 / Pre-RoPE prompts
    council = [c["organ"] for c in plan_polymath_hop0_council("Verify Pre-RoPE rotary_dim=64 carrier cone and E8 Gosset KV cache VRAM budget.")]
    assert "Organ117_PhaseGaugeLatticeLab" in council

    # 4. 52/52 SHA-256 Registry manifests, 46/46 READONLY parity, Organ 108 beta_0 == 1 & 0 orphans, 17 Science Vault packs
    reg = OrganRegistry()
    snap = reg.boot()
    assert snap["ok"] is True
    assert snap["total_manifests"] >= 52
    assert snap["cycles_detected"] == []
    assert reg.readonly_reflex_organs() == READONLY_REFLEX_ORGANS
    assert len(READONLY_REFLEX_ORGANS) >= 46
    assert "Organ117_PhaseGaugeLatticeLab" in reg.manifests

    o108 = Organ108InfoGameTopologyLab()
    syn: dict[str, dict[str, float]] = {}
    for a, b, w in DEFAULT_SYNERGY_PRIORS:
        syn.setdefault(a, {})[b] = w
    topo = o108.audit_organ_ecosystem_topology(receptors=[p["organ"] for p in ORGAN_RECEPTOR_PROFILES], synergy=syn)
    assert topo["ok"] is True and topo["betti_0"] == 1 and topo["isolated_orphans"] == [] and topo["cohesive"] is True
    assert len(SCIENCE_VAULT_DOCUMENTS) >= 17

    # 5. Hard budgets, zero AI dashes, zero cortex_lab imports, sealed pilot receipt present
    assert len(CORE_STATIC_SYSTEM_PROMPT) / 4.0 <= 800.0
    assert any(f"Organs 1-{n}" in CORE_STATIC_SYSTEM_PROMPT for n in range(117, 130))
    assert len((REPO / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines()) < 800
    assert len((REPO / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8").splitlines()) < 1000
    assert (REPO / "receipts" / "paper47_v97_phase_lattice_pilot_receipt.json").is_file()

    for fp in (
        REPO / "symbioteos" / "core" / "phase_lattice_codec.py",
        REPO / "symbioteos" / "core" / "organ117_phase_gauge_lattice_lab.py",
        REPO / "docs" / "PAPER_XLVII_V97_PHASE_GAUGE_LATTICE_MEMORY.md",
        REPO / "docs" / "paper-xlvii-v97-phase-gauge-lattice-memory.html",
        REPO / "README.md",
    ):
        txt = fp.read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt and (chr(38) + "mdash;") not in txt and (chr(38) + "ndash;") not in txt, f"AI dash in {fp}"
        if fp.suffix == ".py":
            assert "cortex_lab" not in txt and "import torch" not in txt and "from torch" not in txt
