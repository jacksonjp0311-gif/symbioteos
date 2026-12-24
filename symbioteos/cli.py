"""Command-line interface for SymbioteOS v14.0 (`python -m symbioteos` or `symbioteos`)."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

from symbioteos import __version__
from symbioteos.core.ncpu_coprocessor import SandboxedPythonExecCoprocessor
from symbioteos.core.organ31_router_xray import Organ31RouterXRay
from symbioteos.core.ovip_protocol_v14 import HardwareAutoProfiler, OvernightLabDaemon, SymProofBundle
from symbioteos.qr_codec import decode_qr_png_to_organ, encode_organ_to_qr_png

REPO_ROOT = Path(__file__).resolve().parent.parent


def cmd_verify(args: argparse.Namespace) -> int:
    organs_dir = Path(args.organs_dir).resolve()
    manifest_path = organs_dir / "manifest.json"
    if not manifest_path.exists():
        print(f"ERROR: manifest.json not found in {organs_dir}")
        return 1
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    org16 = SandboxedPythonExecCoprocessor(timeout_sec=3.0)
    ok_count = 0
    for item in manifest:
        name = item["name"]
        qr_path = organs_dir / f"{name}.qr.png"
        if not qr_path.exists():
            print(f"[FAIL] {name}: missing {qr_path.name}")
            continue
        obj, meta = decode_qr_png_to_organ(qr_path.read_bytes())
        res = org16.execute_script(obj["code"])
        passed = bool(res.get("ok") and "GENESIS_OK" in (res.get("stdout") or ""))
        sha = hashlib.sha256(obj["code"].encode("utf-8")).hexdigest()[:12]
        status = "PASS" if passed else "FAIL"
        print(f"[{status}] {name:28s} | QR V{meta['version']:2d} | {meta['payload_bytes']:4d} B | RS={meta['rs_valid']} | SHA={sha}")
        if passed:
            ok_count += 1
    print(f"\nVerified {ok_count}/{len(manifest)} permanent OBP-QR-1.0 organs.")
    return 0 if ok_count == len(manifest) else 1


def cmd_verify_proof(args: argparse.Namespace) -> int:
    p = Path(args.bundle).resolve()
    if not p.exists():
        print(f"ERROR: proof bundle not found: {p}")
        return 1
    if p.is_dir():
        bundles = sorted(p.glob("*.symproof.json"))
        if not bundles:
            print(f"ERROR: no .symproof.json bundles found in {p}")
            return 1
        all_ok = True
        rows = []
        for bp in bundles:
            bundle = json.loads(bp.read_text(encoding="utf-8"))
            res = SymProofBundle.verify(bundle, replay_checks=not args.no_replay)
            if not res.get("ok"):
                all_ok = False
            rows.append({
                "file": bp.name,
                "ok": bool(res.get("ok")),
                "sha256_valid": bool(res.get("sha256_valid")),
                "replays": f"{res.get('deterministic_replays_passed', 0)}/{res.get('deterministic_replays_total', 0)}",
            })
        print(json.dumps({"ok": all_ok, "verified": sum(1 for r in rows if r["ok"]), "total": len(rows), "bundles": rows}, indent=2))
        return 0 if all_ok else 1
    bundle = json.loads(p.read_text(encoding="utf-8"))
    res = SymProofBundle.verify(bundle, replay_checks=not args.no_replay)
    print(json.dumps(res, indent=2))
    return 0 if res.get("ok") else 1


def cmd_doctor(args: argparse.Namespace) -> int:
    prof = HardwareAutoProfiler.profile()
    print(json.dumps(prof, indent=2))
    return 0


def cmd_xray(args: argparse.Namespace) -> int:
    xray = Organ31RouterXRay(REPO_ROOT / "receipts")
    if args.repo == "atlas":
        res = xray.get_atlas_summary()
    else:
        res = xray.xray_remote_hf_repo(args.repo, max_layers=args.layers, n_perm=args.n_perm)
    print(json.dumps(res, indent=2))
    return 0 if res.get("ok") else 1


def cmd_xray_diff(args: argparse.Namespace) -> int:
    xray = Organ31RouterXRay(REPO_ROOT / "receipts")
    out_p = Path(args.output).resolve() if args.output else None
    res = xray.xray_diff_checkpoints(
        args.model_a,
        args.model_b,
        top_k=int(args.top_k),
        max_layers=int(args.max_layers) if args.max_layers else None,
        output_path=out_p,
    )
    print(json.dumps(res, indent=2))
    return 0 if res.get("ok") else 1


def cmd_lab_audit(args: argparse.Namespace) -> int:
    out_p = Path(args.output).resolve() if args.output else (REPO_ROOT / "receipts" / "morning_lab_briefing.json")
    briefing = OvernightLabDaemon.run_audit(REPO_ROOT, out_p)
    print(json.dumps(briefing, indent=2))
    return 0 if briefing.get("all_receipts_intact") and briefing.get("null_gate_sanity_passed") else 1


def cmd_qr_encode(args: argparse.Namespace) -> int:
    code = Path(args.input_py).read_text(encoding="utf-8")
    png_bytes, meta = encode_organ_to_qr_png(args.name, args.spec, code)
    out = Path(args.output_png)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(png_bytes)
    print(f"Encoded {args.name} -> {out} (QR V{meta['version']}, {meta['compressed_bytes']} B payload, {len(png_bytes)} B PNG)")
    return 0


def cmd_qr_decode(args: argparse.Namespace) -> int:
    obj, meta = decode_qr_png_to_organ(Path(args.input_png).read_bytes())
    print(json.dumps({"name": obj["name"], "spec": obj["spec"], "qr_meta": meta, "code_lines": len(obj["code"].splitlines())}, indent=2))
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    if args.mamba_model:
        os.environ["SYMBIOTE_MAMBA_MODEL"] = args.mamba_model
    if args.workspace:
        os.environ["SYMBIOTE_WORKSPACE"] = str(Path(args.workspace).resolve())
    if getattr(args, "turbo_k4", False):
        os.environ["SYMBIOTE_TURBO_K4"] = "1"
    from symbioteos import server
    if args.host:
        server.HOST = args.host
    if args.port:
        server.PORT = int(args.port)
    return server.main()


def cmd_launch(args: argparse.Namespace) -> int:
    from symbioteos.desktop_launcher import launch_desktop_app
    return launch_desktop_app(port=int(args.port), mamba_model=args.mamba_model)


def cmd_stop(args: argparse.Namespace) -> int:
    from symbioteos.desktop_launcher import stop_desktop_server
    res = stop_desktop_server(port=int(args.port))
    print(json.dumps(res, indent=2))
    return 0 if res.get("ok") else 1


def cmd_install_desktop(args: argparse.Namespace) -> int:
    from symbioteos.desktop_launcher import install_desktop_shortcut
    res = install_desktop_shortcut(port=int(args.port), name=args.name)
    print(json.dumps(res, indent=2))
    return 0


def cmd_bench(args: argparse.Namespace) -> int:
    import sys
    scripts_dir = str(REPO_ROOT / "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    import z13_roofline_bench
    return int(z13_roofline_bench.run_cli([
        "--mode", str(args.mode),
        "--port", str(args.port),
        *(["--stop-live"] if args.stop_live else []),
        *(["--logprobs-only"] if args.logprobs_only else []),
        *(["--output", str(args.output)] if args.output else []),
    ]))


def cmd_npu_bench(args: argparse.Namespace) -> int:
    from symbioteos.core.xdna2_npu_sidecar import run_npu_benchmark

    out_p = Path(args.output) if args.output else (REPO_ROOT / "receipts" / "paper45_v39_xdna2_npu_bench_receipt.json")
    res = run_npu_benchmark(
        include_bge_npu=bool(args.include_bge_npu),
        iters=int(args.iters),
        save_receipt_path=out_p,
    )
    print(json.dumps(res, indent=2))
    return 0 if res.get("aie2p_dpu_kernel_bench", {}).get("parity_ok") else 1


def cmd_container_probe(args: argparse.Namespace) -> int:
    from symbioteos.core.container_self_probe import Organ67ContainerSelfProbe

    probe = Organ67ContainerSelfProbe(host="127.0.0.1", port=int(args.port), workspace_root=REPO_ROOT)
    print(json.dumps(probe.snapshot(probe_llama=True), indent=2))
    return 0


def cmd_verify_sleep_candidate(args: argparse.Namespace) -> int:
    from symbioteos.core.cortex_sleep_gate import evaluate_sleep_candidate_gate

    verdict = evaluate_sleep_candidate_gate(
        candidate_label=str(args.label),
        gguf_path=args.gguf,
        crucible_pass_rate=float(args.crucible),
        ece_calibrated=float(args.ece),
        calibration_monotonic=not bool(args.non_monotonic),
        slot1_dim=int(args.slot1_dim),
        ood_kl_delta=float(args.ood_kl),
        shrunk_blocks=int(args.shrunk_blocks),
        nonfinite_count=int(args.nonfinite),
        heldout_skill_pass_rate=float(args.heldout_skill),
        baseline_skill_pass_rate=float(args.baseline_skill),
        working_buffer_sha256=str(args.working_buffer_sha or ""),
        require_gguf_file=bool(args.gguf),
    )
    print(json.dumps(verdict, indent=2))
    return 0 if verdict.get("passed_all_gates") else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="symbioteos", description=f"SymbioteOS v{__version__} Glass-Box Cognitive OS")
    parser.add_argument("--version", action="version", version=f"SymbioteOS {__version__}")
    sub = parser.add_subparsers(dest="cmd")

    p_serve = sub.add_parser("serve", help="Launch SymbioteOS v14.0 Glass-Box Portal (exclusive GPU + CPU SSM)")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8789)
    p_serve.add_argument("--mamba-model", default=None, help="CPU SSM model id (mamba-370m-hf or mamba-130m-hf)")
    p_serve.add_argument("--workspace", default=None, help="Sandboxed workspace root for Diff Studio")
    p_serve.add_argument("--turbo-k4", action="store_true", help="Optional opt-in k=4 MoE routing (+9.5% raw tok/s; default is full k=8 intelligence)")
    p_serve.set_defaults(func=cmd_serve)

    p_ver = sub.add_parser("verify", help="Verify all OBP-QR-1.0 permanent organ stickers offline on CPU")
    p_ver.add_argument("--organs-dir", default=str(REPO_ROOT / "organs"))
    p_ver.set_defaults(func=cmd_verify)

    p_vp = sub.add_parser("verify-proof", help="Independently verify a portable OVIP .symproof.json bundle")
    p_vp.add_argument("bundle", help="Path to .symproof.json file")
    p_vp.add_argument("--no-replay", action="store_true", help="Verify SHA-256 & epistemic tags without re-running Python checks")
    p_vp.set_defaults(func=cmd_verify_proof)

    p_doc = sub.add_parser("doctor", help="Run universal hardware auto-profiler and Exclusive-GPU Safety Law check")
    p_doc.set_defaults(func=cmd_doctor)

    p_xr = sub.add_parser("xray", help="Run Organ 31 MoE Router SVD X-Ray on 'atlas' or any public HF repo")
    p_xr.add_argument("repo", default="atlas", nargs="?")
    p_xr.add_argument("--layers", type=int, default=3)
    p_xr.add_argument("--n-perm", type=int, default=120)
    p_xr.set_defaults(func=cmd_xray)

    p_xd = sub.add_parser("xray-diff", help="Offline Organ 31 MoE router SVD subspace & principal-angle diff across two checkpoints")
    p_xd.add_argument("model_a", help="Path to checkpoint A (.gguf, shard, directory, or .npz)")
    p_xd.add_argument("model_b", help="Path to checkpoint B (.gguf, shard, directory, or .npz)")
    p_xd.add_argument("--top-k", type=int, default=16, help="SVD subspace rank k for principal angles (default 16)")
    p_xd.add_argument("--max-layers", type=int, default=0, help="Optional cap on matched layers (0 = all layers)")
    p_xd.add_argument("--output", default=None, help="Optional path to save sealed JSON receipt")
    p_xd.set_defaults(func=cmd_xray_diff)

    p_lab = sub.add_parser("lab-audit", help="Run opt-in offline Overnight Lab Daemon audit (0 silent mutations)")
    p_lab.add_argument("--output", default=None)
    p_lab.set_defaults(func=cmd_lab_audit)

    p_enc = sub.add_parser("qr-encode", help="Encode a verified Python organ into an OBP-QR-1.0 PNG sticker")
    p_enc.add_argument("--name", required=True)
    p_enc.add_argument("--spec", default="Verified Python organ")
    p_enc.add_argument("--input-py", required=True)
    p_enc.add_argument("--output-png", required=True)
    p_enc.set_defaults(func=cmd_qr_encode)

    p_dec = sub.add_parser("qr-decode", help="Decode & cryptographically verify an OBP-QR-1.0 PNG sticker")
    p_dec.add_argument("input_png")
    p_dec.set_defaults(func=cmd_qr_decode)

    p_lch = sub.add_parser("launch", help="Silently boot SymbioteOS if needed and open the standalone desktop app window")
    p_lch.add_argument("--port", type=int, default=8789)
    p_lch.add_argument("--mamba-model", default="state-spaces/mamba-370m-hf")
    p_lch.set_defaults(func=cmd_launch)

    p_stop = sub.add_parser("stop", help="Gracefully shut down a running silent SymbioteOS background server")
    p_stop.add_argument("--port", type=int, default=8789)
    p_stop.set_defaults(func=cmd_stop)

    p_desk = sub.add_parser("install-desktop", help="Generate the SymbioteOS icon and install a silent Desktop app shortcut")
    p_desk.add_argument("--port", type=int, default=8789)
    p_desk.add_argument("--name", default="SymbioteOS")
    p_desk.set_defaults(func=cmd_install_desktop)

    p_bn = sub.add_parser("bench", help="Run Exclusive-GPU-safe z13-bench Strix Halo roofline & logprobs profiler")
    p_bn.add_argument("--mode", choices=("quick", "full"), default="quick")
    p_bn.add_argument("--port", type=int, default=8789)
    p_bn.add_argument("--stop-live", action="store_true", help="Gracefully stop live SymbioteOS server before running llama-bench")
    p_bn.add_argument("--logprobs-only", action="store_true", help="Run non-disruptive top_logprobs=0/2/5 speed micro-benchmark against live llama-server")
    p_bn.add_argument("--output", default=None)
    p_bn.set_defaults(func=cmd_bench)

    p_nb = sub.add_parser("npu-bench", help="Benchmark AMD XDNA 2 NPU VitisAIExecutionProvider vs Zen 5 CPU parity (0 MB VRAM)")
    p_nb.add_argument("--include-bge-npu", action="store_true", help="Also run full VAIP compile benchmark for bge-small-en-v1.5 (~85s)")
    p_nb.add_argument("--iters", type=int, default=30)
    p_nb.add_argument("--output", default=None, help="Optional receipt output path")
    p_nb.set_defaults(func=cmd_npu_bench)

    p_cp = sub.add_parser("container-probe", help="Run Organ 67 Structured Container & Runtime Probe (0 MB GPU VRAM)")
    p_cp.add_argument("--port", type=int, default=8789)
    p_cp.set_defaults(func=cmd_container_probe)

    p_vsc = sub.add_parser("verify-sleep-candidate", help="Evaluate a post-sleep CORTEX 4-bit .gguf candidate against all 5 survival gates (0 MB VRAM)")
    p_vsc.add_argument("--gguf", default=None, help="Path to candidate 4-bit .gguf file")
    p_vsc.add_argument("--label", default="cortex_sleep_candidate")
    p_vsc.add_argument("--crucible", type=float, default=0.96, help="Measured 50-prompt Epistemic Crucible pass rate")
    p_vsc.add_argument("--ece", type=float, default=0.022, help="Measured calibrated ECE")
    p_vsc.add_argument("--non-monotonic", action="store_true", help="Flag if calibration bins are non-monotonic")
    p_vsc.add_argument("--slot1-dim", type=int, default=2048)
    p_vsc.add_argument("--ood-kl", type=float, default=0.005, help="Measured OOD KL delta")
    p_vsc.add_argument("--shrunk-blocks", type=int, default=0)
    p_vsc.add_argument("--nonfinite", type=int, default=0)
    p_vsc.add_argument("--heldout-skill", type=float, default=0.90)
    p_vsc.add_argument("--baseline-skill", type=float, default=0.80)
    p_vsc.add_argument("--working-buffer-sha", default="")
    p_vsc.set_defaults(func=cmd_verify_sleep_candidate)

    args = parser.parse_args(argv)
    if not args.cmd:
        args = parser.parse_args(["serve"])
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
