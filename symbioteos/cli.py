"""Command-line interface for SymbioteOS v7.0 (`python -m symbioteos` or `symbioteos`)."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

from symbioteos import __version__
from symbioteos.core.ncpu_coprocessor import SandboxedPythonExecCoprocessor
from symbioteos.qr_codec import decode_qr_png_to_organ, encode_organ_to_qr_png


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
    from symbioteos import server
    if args.host:
        server.HOST = args.host
    if args.port:
        server.PORT = int(args.port)
    return server.main()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="symbioteos", description=f"SymbioteOS v{__version__} Cognitive Operating System")
    parser.add_argument("--version", action="version", version=f"SymbioteOS {__version__}")
    sub = parser.add_subparsers(dest="cmd")

    p_serve = sub.add_parser("serve", help="Launch SymbioteOS v7.0 Spatial Portal (exclusive GPU + CPU SSM)")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8789)
    p_serve.add_argument("--mamba-model", default=None, help="CPU SSM model id (e.g. state-spaces/mamba-130m-hf or state-spaces/mamba-370m-hf)")
    p_serve.add_argument("--workspace", default=None, help="Sandboxed workspace root for Diff Studio")
    p_serve.set_defaults(func=cmd_serve)

    p_ver = sub.add_parser("verify", help="Verify all OBP-QR-1.0 permanent organ stickers offline on CPU")
    p_ver.add_argument("--organs-dir", default=str(Path(__file__).resolve().parent.parent / "organs"))
    p_ver.set_defaults(func=cmd_verify)

    p_enc = sub.add_parser("qr-encode", help="Encode a verified Python organ into an OBP-QR-1.0 PNG sticker")
    p_enc.add_argument("--name", required=True)
    p_enc.add_argument("--spec", default="Verified Python organ")
    p_enc.add_argument("--input-py", required=True)
    p_enc.add_argument("--output-png", required=True)
    p_enc.set_defaults(func=cmd_qr_encode)

    p_dec = sub.add_parser("qr-decode", help="Decode & cryptographically verify an OBP-QR-1.0 PNG sticker")
    p_dec.add_argument("input_png")
    p_dec.set_defaults(func=cmd_qr_decode)

    args = parser.parse_args(argv)
    if not args.cmd:
        args = parser.parse_args(["serve"])
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
