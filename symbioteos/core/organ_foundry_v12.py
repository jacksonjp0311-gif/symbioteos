"""
SymbioteOS v12.0 Core Module: Adversarial Organ Foundry & Self-Compiling Cortex
===============================================================================
Upgrades Organ Genesis from single-pass self-testing into an Adversarial Crucible
with:
  1. Static AST Security Audit (zero filesystem/network/subprocess escapes)
  2. Embedded Self-Test Verification (`GENESIS_OK`)
  3. Adversarial Edge-Case Fuzzing & Deterministic Bit-for-Bit Replay Check
  4. Automatic Portable `OBP-QR-1.0` QR Cartridge Compilation & Round-Trip
     Decode-Execute Verification
  5. Permanent Skill Tree & Runtime Health Registry

Runs 100% on CPU inside Organ 16's AST sandbox (0 MB GPU VRAM).
"""
from __future__ import annotations

import ast
import hashlib
import json
import time
from pathlib import Path
from typing import Any, Callable

from symbioteos.core.ncpu_coprocessor import SandboxedPythonExecCoprocessor
from symbioteos.qr_codec import decode_qr_png_to_organ, encode_organ_to_qr_png


class AdversarialOrganCrucible:
    """
    Four-gate formal promotion crucible for permanent SymbioteOS organs:
      Gate 1 (AST Safety): Strict stdlib-only whitelist, zero dangerous calls/dunders.
      Gate 2 (Self-Test): Embedded asserts execute cleanly and emit `GENESIS_OK`.
      Gate 3 (Determinism & Fuzz Replay): Candidate executes twice on supplied
          fuzz inputs with bit-for-bit identical SHA-256 outputs.
      Gate 4 (OBP-QR-1.0 Round-Trip): Encodes into a physical QR PNG (< 2953B),
          decodes back, verifies Reed-Solomon & SHA-256 integrity, and re-executes.
    """

    FORBIDDEN_IMPORTS = {
        "os", "sys", "subprocess", "socket", "urllib", "http", "shutil", "pathlib",
        "ctypes", "importlib", "builtins", "pickle", "marshal", "tempfile", "glob",
        "multiprocessing", "threading", "signal", "webbrowser", "ftplib", "ssl",
    }
    FORBIDDEN_CALLS = {"eval", "exec", "compile", "open", "__import__", "getattr", "setattr", "delattr", "globals", "locals"}

    def __init__(self, timeout_sec: float = 2.5) -> None:
        self.sandbox = SandboxedPythonExecCoprocessor(timeout_sec=timeout_sec)

    @classmethod
    def static_ast_audit(cls, code: str) -> dict[str, Any]:
        try:
            tree = ast.parse(code)
        except SyntaxError as exc:
            return {"ok": False, "error": f"SyntaxError: {exc}"}

        has_solve = False
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name == "solve":
                has_solve = True
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    if root in cls.FORBIDDEN_IMPORTS:
                        return {"ok": False, "error": f"Forbidden import: {root}"}
            elif isinstance(node, ast.ImportFrom):
                root = (node.module or "").split(".")[0]
                if root in cls.FORBIDDEN_IMPORTS:
                    return {"ok": False, "error": f"Forbidden import-from: {root}"}
            elif isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name) and node.func.id in cls.FORBIDDEN_CALLS:
                    return {"ok": False, "error": f"Forbidden builtin call: {node.func.id}"}
            elif isinstance(node, ast.Attribute):
                if node.attr.startswith("__") and node.attr.endswith("__"):
                    return {"ok": False, "error": f"Forbidden dunder attribute: {node.attr}"}
        if not has_solve:
            return {"ok": False, "error": "Missing required entrypoint `def solve(x):`"}
        return {"ok": True, "error": None}

    def certify_and_compile_qr(
        self,
        name: str,
        spec: str,
        code: str,
        fuzz_inputs: list[str] | None = None,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        # Gate 1: Static AST audit
        ast_res = self.static_ast_audit(code)
        if not ast_res["ok"]:
            return {"ok": False, "gate_failed": "GATE1_AST", "error": ast_res["error"]}

        # Gate 2: Embedded self-test execution
        run1 = self.sandbox.execute_script(code)
        if not (run1.get("ok") and "GENESIS_OK" in run1.get("stdout", "")):
            return {"ok": False, "gate_failed": "GATE2_SELFTEST", "error": run1.get("error") or "Missing GENESIS_OK"}

        # Gate 3: Deterministic replay & fuzz suite (must match bit-for-bit across 2 runs)
        fuzz_list = list(fuzz_inputs or [])
        fuzz_hashes = []
        if fuzz_list:
            harness_lines = [code, "_f_out = []"]
            for expr in fuzz_list:
                harness_lines.append(f"_f_out.append(repr(solve({expr})))")
            harness_lines.append("print('__FUZZ__' + '|'.join(_f_out))")
            harness = "\n".join(harness_lines) + "\n"
            r_a = self.sandbox.execute_script(harness)
            r_b = self.sandbox.execute_script(harness)
            if not (r_a.get("ok") and r_b.get("ok")):
                return {"ok": False, "gate_failed": "GATE3_FUZZ", "error": r_a.get("error") or r_b.get("error")}
            out_a = r_a.get("stdout", "").strip()
            out_b = r_b.get("stdout", "").strip()
            if out_a != out_b:
                return {"ok": False, "gate_failed": "GATE3_NONDETERMINISTIC", "error": "Output differed across deterministic replays"}
            fuzz_hashes.append(hashlib.sha256(out_a.encode("utf-8")).hexdigest()[:16])

        # Gate 4: OBP-QR-1.0 Cartridge compile + round-trip decode + re-execute
        png_bytes, enc_meta = encode_organ_to_qr_png(name, spec, code)
        obj, dec_meta = decode_qr_png_to_organ(png_bytes)
        if obj.get("code") != code or not dec_meta.get("rs_valid"):
            return {"ok": False, "gate_failed": "GATE4_QR_ROUNDTRIP", "error": "QR roundtrip mismatch"}
        run_qr = self.sandbox.execute_script(obj["code"])
        if not (run_qr.get("ok") and "GENESIS_OK" in run_qr.get("stdout", "")):
            return {"ok": False, "gate_failed": "GATE4_QR_EXEC", "error": run_qr.get("error") or "QR exec failed"}

        code_sha = hashlib.sha256(code.encode("utf-8")).hexdigest()[:16]
        res = {
            "ok": True,
            "name": name,
            "spec": spec,
            "code_sha256": code_sha,
            "fuzz_count": len(fuzz_list),
            "fuzz_replay_sha256": fuzz_hashes[0] if fuzz_hashes else None,
            "qr_version": dec_meta["version"],
            "qr_payload_bytes": dec_meta["payload_bytes"],
            "qr_rs_valid": bool(dec_meta["rs_valid"]),
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "png_bytes": png_bytes,
        }
        return res

    def promote_to_disk(
        self,
        organs_dir: Path,
        name: str,
        spec: str,
        code: str,
        fuzz_inputs: list[str] | None = None,
    ) -> dict[str, Any]:
        """Certify via all 4 gates and persist .py + .qr.png + manifest.json entry."""
        cert = self.certify_and_compile_qr(name, spec, code, fuzz_inputs=fuzz_inputs)
        if not cert.get("ok"):
            return cert
        png_bytes = cert.pop("png_bytes")
        organs_dir.mkdir(parents=True, exist_ok=True)
        py_path = organs_dir / f"{name}.py"
        qr_path = organs_dir / f"{name}.qr.png"
        py_path.write_text(code.rstrip() + "\n", encoding="utf-8")
        qr_path.write_bytes(png_bytes)

        manifest_path = organs_dir / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else []
        entry = {
            "name": name,
            "spec": spec,
            "sha": cert["code_sha256"][:12],
            "code": code,
            "qr_version": cert["qr_version"],
            "qr_bytes": cert["qr_payload_bytes"],
            "source": "AdversarialCrucible-v12",
            "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        manifest = [m for m in manifest if m.get("name") != name]
        manifest.append(entry)
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        cert["py_path"] = str(py_path)
        cert["qr_path"] = str(qr_path)
        return cert
