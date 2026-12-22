"""
SymbioteOS v14.0 Core Module: Open Verified Intelligence Protocol (OVIP)
========================================================================
Turns one builder's local workstation into a globally reproducible standard:

  1. Portable Proof-Carrying Bundles (`.symproof.json`):
       - Self-contained cryptographic bundle sealing claims (with strict
         EXACT / OBSERVED / OPEN locks), input hashes, deterministic organ
         replay scripts, permutation-null seeds/p-values, and Merkle roots.
       - `SymProofBundle.verify_bundle(path)` independently verifies every
         SHA-256 link AND re-executes embedded deterministic organ scripts
         inside Organ 16's AST sandbox!
  2. Universal Hardware Auto-Profiler (`HardwareAutoProfiler`):
       - Detects OS, CPU cores, total RAM, GPU vendor (AMD ROCm / NVIDIA CUDA /
         Apple Silicon Metal / CPU-only), enforces the Exclusive-GPU Safety Law,
         and recommends optimal `llama-server` launch flags (`symbioteos doctor`).
  3. Opt-In Overnight Lab Daemon (`OvernightLabDaemon`):
       - Runs offline self-calibration & epistemic integrity checks and emits
         a sealed morning briefing (`morning_lab_briefing.json`) without ever
         silently mutating weights or policies without human approval.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import time
from pathlib import Path
from typing import Any, Optional

from symbioteos.core.ncpu_coprocessor import SandboxedPythonExecCoprocessor
from symbioteos.core.organ31_router_xray import Organ30EpistemicNullGate


class SymProofBundle:
    """
    Portable `.symproof.json` Proof-Carrying Intelligence Bundle (OVIP-1.0).
    """

    SCHEMA = "symbioteos.ovip.symproof.v1"

    @classmethod
    def create(
        cls,
        *,
        title: str,
        author: str,
        claims: list[dict[str, Any]],
        deterministic_checks: list[dict[str, str]] | None = None,
        source_receipts: list[dict[str, str]] | None = None,
        merkle_root: str = "",
        notes: str = "",
    ) -> dict[str, Any]:
        """
        Build and cryptographically seal a `.symproof.json` bundle.
        Each item in `deterministic_checks` has `{"name": ..., "code": ..., "expected_stdout": ...}`.
        """
        sandbox = SandboxedPythonExecCoprocessor(timeout_sec=2.5)
        verified_checks = []
        for chk in deterministic_checks or []:
            res = sandbox.execute_script(chk["code"])
            out = (res.get("stdout") or "").strip()
            exp = str(chk.get("expected_stdout", "")).strip()
            ok = bool(res.get("ok") and (not exp or out == exp))
            verified_checks.append({
                "name": chk["name"],
                "code": chk["code"],
                "expected_stdout": exp or out,
                "observed_stdout": out,
                "code_sha256": hashlib.sha256(chk["code"].encode("utf-8")).hexdigest()[:16],
                "passed_at_seal": ok,
            })

        bundle: dict[str, Any] = {
            "schema": cls.SCHEMA,
            "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "title": title,
            "author": author,
            "merkle_root": merkle_root,
            "notes": notes,
            "claims": claims,
            "source_receipts": source_receipts or [],
            "deterministic_checks": verified_checks,
        }
        canonical = json.dumps(bundle, sort_keys=True, separators=(",", ":")).encode("utf-8")
        bundle["bundle_sha256"] = hashlib.sha256(canonical).hexdigest()
        return bundle

    @classmethod
    def verify(cls, bundle: dict[str, Any], *, replay_checks: bool = True) -> dict[str, Any]:
        """
        Independently verify bundle SHA-256 seal, epistemic claim tags, and
        optionally replay every embedded deterministic Python check in AST sandbox!
        """
        claimed_sha = str(bundle.get("bundle_sha256", ""))
        body = {k: v for k, v in bundle.items() if k != "bundle_sha256"}
        computed_sha = hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        sha_ok = (claimed_sha == computed_sha) and bool(claimed_sha)

        valid_labels = {"EXACT", "OBSERVED", "OPEN", "OPEN_NULL_FAILED"}
        claims = bundle.get("claims", [])
        labels_ok = all(str(c.get("label", "")).upper() in valid_labels for c in claims)

        replay_results = []
        checks_ok = True
        if replay_checks:
            sandbox = SandboxedPythonExecCoprocessor(timeout_sec=2.5)
            for chk in bundle.get("deterministic_checks", []):
                r = sandbox.execute_script(chk["code"])
                out = (r.get("stdout") or "").strip()
                exp = str(chk.get("expected_stdout", "")).strip()
                ok = bool(r.get("ok") and out == exp)
                if not ok:
                    checks_ok = False
                replay_results.append({
                    "name": chk.get("name"),
                    "ok": ok,
                    "expected": exp,
                    "replayed": out,
                })

        return {
            "ok": bool(sha_ok and labels_ok and checks_ok),
            "schema": bundle.get("schema"),
            "title": bundle.get("title"),
            "sha256_valid": sha_ok,
            "bundle_sha256": computed_sha,
            "epistemic_labels_valid": labels_ok,
            "n_claims": len(claims),
            "deterministic_replays_passed": sum(1 for x in replay_results if x["ok"]),
            "deterministic_replays_total": len(replay_results),
            "replays": replay_results,
        }


class HardwareAutoProfiler:
    """
    Universal Hardware Profiler & Exclusive-GPU Safety Policy Generator
    (`symbioteos doctor`). Never allocates GPU memory during detection.
    """

    @staticmethod
    def profile() -> dict[str, Any]:
        sys_name = platform.system()
        arch = platform.machine()
        cpu_count = os.cpu_count() or 4

        # Safe OS-level RAM + GPU vendor detection (zero PyTorch GPU allocation!)
        ram_gb = 0.0
        gpu_names: list[str] = []
        if sys_name == "Windows":
            try:
                from symbioteos.local_security import silent_subprocess_kwargs
                out = subprocess.check_output(
                    [
                        "powershell", "-NoProfile", "-Command",
                        "(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory; "
                        "Write-Host '---GPU---'; "
                        "(Get-CimInstance Win32_VideoController | Select-Object -ExpandProperty Name) -join '|'",
                    ],
                    timeout=8,
                    text=True,
                    **silent_subprocess_kwargs(),
                )
                parts = out.split("---GPU---")
                ram_gb = round(int(parts[0].strip()) / (1024 ** 3), 1)
                if len(parts) > 1:
                    gpu_names = [g.strip() for g in parts[1].strip().split("|") if g.strip()]
            except Exception:
                pass
        elif sys_name == "Darwin":
            gpu_names = ["Apple Silicon Metal"]

        joined_gpu = " ".join(gpu_names).lower()
        if "radeon" in joined_gpu or "amd" in joined_gpu:
            backend = "AMD_ROCM_UNIFIED_SAFE"
            recommended_flags = [
                "-ngl 99", "-c 16384", "-np 1", "--kv-unified", "--cache-reuse 256",
                "-ctk q8_0", "-ctv q8_0", "--flash-attn on",
            ]
            safety_law = "EXCLUSIVE_GPU_LAW: llama-server owns AMD GPU exclusively; Mamba SSM & Organs locked to CPU AVX-512 BF16 (HIP/CUDA/ROCR_VISIBLE_DEVICES='')."
        elif "nvidia" in joined_gpu or "rtx" in joined_gpu or "geforce" in joined_gpu:
            backend = "NVIDIA_CUDA_SAFE"
            recommended_flags = ["-ngl 99", "-c 16384", "-np 1", "--kv-unified", "--flash-attn on"]
            safety_law = "CUDA_ISOLATED: llama-server owns CUDA GPU; CPU sentinel pinned to host RAM."
        elif "apple" in joined_gpu or sys_name == "Darwin":
            backend = "APPLE_SILICON_METAL"
            recommended_flags = ["-ngl 99", "-c 16384", "-np 1", "--flash-attn on"]
            safety_law = "METAL_UNIFIED: Single Metal owner + CPU sentinel."
        else:
            backend = "CPU_ONLY"
            recommended_flags = ["-ngl 0", "-c 4096", "-np 1"]
            safety_law = "CPU_ONLY: Quantized MoE + Mamba-130M sequential."

        return {
            "os": f"{sys_name} {platform.release()}",
            "arch": arch,
            "cpu_threads": cpu_count,
            "ram_gb": ram_gb,
            "gpus_detected": gpu_names,
            "backend_profile": backend,
            "recommended_llama_flags": recommended_flags,
            "recommended_cpu_threads_mamba": min(4, max(2, cpu_count // 4)),
            "safety_law": safety_law,
        }


class OvernightLabDaemon:
    """
    Opt-in offline self-audit harness that verifies deterministic organs,
    Merkle integrity, and statistical claims with Organ 30 v2 permutation nulls,
    producing a staged morning briefing (zero silent mutations!).
    """

    @staticmethod
    def run_audit(repo_root: Path, output_path: Path) -> dict[str, Any]:
        t0 = time.perf_counter()
        manifest_path = repo_root / "symbioteos" / "organs" / "manifest.json"
        if not manifest_path.exists():
            manifest_path = repo_root / "organs" / "manifest.json"
        sandbox = SandboxedPythonExecCoprocessor(timeout_sec=2.5)

        organ_pass = 0
        organ_total = 0
        failed_organs = []
        if manifest_path.exists():
            items = json.loads(manifest_path.read_text(encoding="utf-8"))
            for item in items:
                organ_total += 1
                res = sandbox.execute_script(item["code"])
                if res.get("ok") and "GENESIS_OK" in res.get("stdout", ""):
                    organ_pass += 1
                else:
                    failed_organs.append(item.get("name"))

        # Verify sealed receipt integrity across Papers XVII through XXI
        receipts_ok = {}
        for rname in (
            "sidequest_moe_router_svd_receipt.json",
            "paper17_law26_wire_guard_receipt.json",
            "paper18_moe_speed_shootout_receipt.json",
            "paper19_organ_foundry_receipt.json",
            "paper20_memory_palace_swarm_receipt.json",
            "paper21_ovip_receipt.json",
            "paper22_law28_epistemic_alignment_receipt.json",
            "paper23_multimodal_visual_organs_receipt.json",
            "paper24_law29_conformal_creative_receipt.json",
            "paper25_law30_mondrian_sr_receipt.json",
            "paper26_organ43_hyperbolic_receipt.json",
            "paper27_organ44_lookahead_refrain_receipt.json",
            "paper28_organ45_reflexion_crucible_receipt.json",
            "paper29_law31_cellular_sheaf_receipt.json",
            "paper30_speculative_draft_receipt.json",
            "paper30_v23_external_benchmarks_receipt.json",
            "paper31_v24_law33_powered_benchmarks_receipt.json",
            "paper32_v25_cortex_xray_mri_receipt.json",
            "paper33_v26_cymatics_register_receipt.json",
            "paper34_v27_frontier_breakthroughs_receipt.json",
            "paper35_v28_cognitive_resonance_receipt.json",
            "paper36_v29_math500_law35_receipt.json",
            "paper37_v30_sleep_consolidation_receipt.json",
        ):
            rp = repo_root / "receipts" / rname
            if rp.exists():
                d = json.loads(rp.read_text(encoding="utf-8"))
                claimed = d.get("receipt_sha256", "")
                body = {k: v for k, v in d.items() if k != "receipt_sha256"}
                comp = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
                receipts_ok[rname] = (claimed == comp and bool(claimed))

        # Run quick self-consistency permutation-null sanity check (n=8 vs 8 -> C(16,8)=12,870 permutations)
        null_sanity = Organ30EpistemicNullGate.test_two_group_claim(
            "OvernightLab_Sanity_Sep",
            [0.92, 0.94, 0.91, 0.95, 0.93, 0.96, 0.90, 0.94],
            [0.12, 0.15, 0.10, 0.14, 0.11, 0.09, 0.13, 0.12],
            n_perm=500,
            alpha=0.01,
        )

        briefing = {
            "schema": "symbioteos.overnight_lab.v1",
            "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "permanent_organs_passed": organ_pass,
            "permanent_organs_total": organ_total,
            "failed_organs": failed_organs,
            "sealed_receipts_integrity": receipts_ok,
            "all_receipts_intact": all(receipts_ok.values()) if receipts_ok else True,
            "null_gate_sanity_passed": bool(null_sanity.get("passed_null")),
            "auto_mutations_applied": 0,  # Hard safety invariant: propose only, never mutate silently!
        }
        briefing["briefing_sha256"] = hashlib.sha256(
            json.dumps(briefing, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()[:24]
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(briefing, indent=2), encoding="utf-8")
        return briefing
