"""
SymbioteOS v41.0 Test Suite: Organ 69 Symbiote Imagine Studio & Standalone imagine_engine
=========================================================================================
CPU-only (0.0 MB GPU VRAM) tests verifying:
  1. Zero-pickle weight security (.gguf/.safetensors/.onnx allowed; .ckpt/.pkl/.pt blocked).
  2. Strict path jailing (safe_resolve_under rejects traversal & null bytes).
  3. Standalone-first architecture (symbioteos/imagine_engine has ZERO imports from symbioteos.server).
  4. ImagineGPUArbiter state machine: Tier A lock serialization, Tier B 64 GB Cinema Lease Handoff
     (suspend -> render -> auto-wake + keep_cinema_warm batch hold), and Organ 63 battery/watchdog gating.
  5. CLI command construction for T2I, multi-reference editing (-r), I2V/FLF2V (-M vid_gen, --end-img),
     EasyCache speedup, and live projection previews (--preview proj).
  6. HTTP 206 Partial Content byte-range media streaming & provenance receipt verification.
  7. Organ 69 Chat-in-Flow payload parser, slash pre-dispatch, 0-MB-VRAM 2x upscale, and monolith ceilings.
"""
from __future__ import annotations

import io
import json
import os
import tempfile
from pathlib import Path
from typing import Any

import pytest

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos.core.cognitive_bus_64d import DynamicOrganSchemaRouter
from symbioteos.core.law35_mti_interruption import detect_explicit_named_organ
from symbioteos.core.organ69_imagine_studio import Organ69ImagineStudio
from symbioteos.imagine_engine.arbiter import ImagineGPUArbiter
from symbioteos.imagine_engine.http_api import serve_range_media
from symbioteos.imagine_engine.models import MODEL_PACKS, ModelRegistry
from symbioteos.imagine_engine.pipeline import ImagineEngine, _clamp_video_frames
from symbioteos.imagine_engine.security import (
    is_safe_filename,
    safe_resolve_under,
    sha256_file,
    validate_safe_weight_path,
)

REPO = Path(__file__).resolve().parent.parent


class _FakeHostAdapter:
    def __init__(self, *, profile: str = "AC_TURBO", battery_pct: int | None = None, watchdog: bool = False) -> None:
        self.locked = False
        self.llm_running = True
        self.suspend_calls = 0
        self.resume_calls = 0
        self.profile = profile
        self.battery_pct = battery_pct
        self.watchdog = watchdog
        self.provenance_events: list[tuple[str, str, str]] = []

    def acquire_gpu_lock(self, timeout: float = 180.0) -> bool:
        self.locked = True
        return True

    def release_gpu_lock(self) -> None:
        self.locked = False

    def is_host_llm_running(self) -> bool:
        return self.llm_running

    def suspend_host_llm(self) -> bool:
        self.suspend_calls += 1
        self.llm_running = False
        return True

    def resume_host_llm(self) -> bool:
        self.resume_calls += 1
        self.llm_running = True
        return True

    def get_power_profile(self) -> dict[str, Any]:
        return {
            "profile": self.profile,
            "on_ac": self.profile == "AC_TURBO",
            "battery_pct": self.battery_pct,
            "ram_pct": 95.0 if self.watchdog else 42.0,
            "watchdog_tripped": self.watchdog,
        }

    def complete_director_prompt(self, system_prompt: str, user_prompt: str, max_tokens: int = 380) -> str | None:
        return "cinematic biomechanical glass observatory on a glacial ridge, emerald rim light, 35mm lens"

    def record_provenance(self, kind: str, title: str, detail: str) -> dict[str, Any]:
        self.provenance_events.append((kind, title, detail))
        return {"recorded": True}


def test_standalone_engine_has_zero_symbiote_server_coupling() -> None:
    import ast

    eng_dir = REPO / "symbioteos" / "imagine_engine"
    py_files = list(eng_dir.glob("*.py"))
    assert len(py_files) >= 6
    for pf in py_files:
        txt = pf.read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt, f"AI dash found in {pf.name}"
        tree = ast.parse(txt)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert not alias.name.startswith("symbioteos.server"), f"{pf.name} imports {alias.name}"
                    assert not alias.name.startswith("symbioteos.http_routes"), f"{pf.name} imports {alias.name}"
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                assert not mod.startswith("symbioteos.server"), f"{pf.name} imports from {mod}"
                assert not mod.startswith("symbioteos.http_routes"), f"{pf.name} imports from {mod}"


def test_zero_pickle_security_and_path_jailing(tmp_path: Path) -> None:
    assert validate_safe_weight_path(tmp_path / "flux-2-klein.gguf").suffix == ".gguf"
    assert validate_safe_weight_path(tmp_path / "flux2-vae.safetensors").suffix == ".safetensors"
    assert validate_safe_weight_path(tmp_path / "realesrgan.onnx").suffix == ".onnx"

    for bad in ("evil.ckpt", "payload.pkl", "trojan.pt", "legacy.pth", "raw.bin"):
        with pytest.raises(ValueError, match="Security rejection"):
            validate_safe_weight_path(tmp_path / bad)

    assert is_safe_filename("img_12345.png")
    assert not is_safe_filename("../escape.png")
    assert not is_safe_filename("sub/file.png")
    with pytest.raises(ValueError):
        safe_resolve_under(tmp_path, "../../Windows/System32/cmd.exe")

    # Local weight audit flags forbidden pickle files without loading them
    (tmp_path / "safe_model.gguf").write_bytes(b"GGUF" + b"\x00" * 32)
    (tmp_path / "danger.ckpt").write_bytes(b"pickle")
    reg = ModelRegistry(bin_dir=tmp_path / "bin", models_dir=tmp_path)
    audit = reg.scan_local_weights()
    assert any(f["name"] == "safe_model.gguf" for f in audit["safe_files"])
    assert "danger.ckpt" in audit["blocked_pickle_files"]


def test_gpu_arbiter_tier_a_tier_b_and_organ63_power_governor(tmp_path: Path) -> None:
    reg = ModelRegistry(bin_dir=tmp_path / "bin", models_dir=tmp_path / "models")
    host = _FakeHostAdapter(profile="AC_TURBO")
    arb = ImagineGPUArbiter(reg, host=host)

    # Tier A serializes behind host lock while keeping LLM alive
    arb.acquire_tier_a()
    assert host.locked is True
    assert host.llm_running is True
    assert arb.lease_state == "TIER_A_HOT"
    arb.release_tier_a()
    assert host.locked is False
    assert arb.lease_state == "IDLE"

    # Tier B Cinema Lease suspends LLM cleanly and restores it automatically
    arb.acquire_tier_b_cinema()
    assert host.suspend_calls == 1
    assert host.llm_running is False
    assert arb.host_llm_suspended_by_us is True
    arb.release_tier_b_cinema()
    assert host.resume_calls == 1
    assert host.llm_running is True
    assert arb.lease_state == "IDLE"

    # Keep Cinema Warm Batch Hold keeps 64 GB free until explicit wake
    arb.keep_cinema_warm = True
    arb.acquire_tier_b_cinema()
    arb.release_tier_b_cinema()
    assert arb.lease_state == "CINEMA_WARM_HOLD"
    assert host.llm_running is False
    arb.wake_host_llm()
    assert host.llm_running is True
    assert arb.lease_state == "IDLE"

    # Organ 63 BATTERY_ECO requires confirmation for Tier B Cinema, allows Tier A
    host_batt = _FakeHostAdapter(profile="BATTERY_ECO", battery_pct=38)
    arb_batt = ImagineGPUArbiter(reg, host=host_batt)
    p_a = arb_batt.check_power_policy(lease_tier="TIER_A_HOT")
    assert p_a["allowed"] is True
    p_b = arb_batt.check_power_policy(lease_tier="TIER_B_CINEMA", force_on_battery=False)
    assert p_b["allowed"] is False and p_b["requires_confirm"] is True
    p_b_ok = arb_batt.check_power_policy(lease_tier="TIER_B_CINEMA", force_on_battery=True)
    assert p_b_ok["allowed"] is True

    # Organ 63 PRE_CRASH_WATCHDOG blocks all renders safely
    host_wd = _FakeHostAdapter(profile="PRE_CRASH_WATCHDOG", watchdog=True)
    arb_wd = ImagineGPUArbiter(reg, host=host_wd)
    assert arb_wd.check_power_policy(lease_tier="TIER_A_HOT")["allowed"] is False


def test_cli_command_builders_and_video_frame_clamping(tmp_path: Path) -> None:
    bin_dir = tmp_path / "bin"
    mod_dir = tmp_path / "models"
    bin_dir.mkdir()
    mod_dir.mkdir()
    (bin_dir / "sd-cli.exe").write_bytes(b"MZ")
    (bin_dir / "sd-server.exe").write_bytes(b"MZ")

    # Stub installed pack files (> 1 MB check)
    for pid in ("flux2_klein_turbo", "wan22_ti2v_fast"):
        for wf in MODEL_PACKS[pid].files:
            p = mod_dir / wf.filename
            with open(p, "wb") as fh:
                fh.seek(1024 * 1024 + 8)
                fh.write(b"\x00")

    eng = ImagineEngine(media_dir=tmp_path / "media", bin_dir=bin_dir, models_dir=mod_dir, host=_FakeHostAdapter())
    ref_img = tmp_path / "ref.png"
    end_img = tmp_path / "end.png"
    ref_img.write_bytes(b"PNG")
    end_img.write_bytes(b"PNG")

    cmd_edit = eng.build_sd_cli_cmd(
        pack_id="flux2_klein_turbo",
        mode="edit",
        prompt="turn jacket emerald",
        negative_prompt="",
        output_path=tmp_path / "out.png",
        width=1024,
        height=1024,
        steps=4,
        cfg_scale=1.0,
        seed=42,
        sampler="euler",
        ref_images=[ref_img],
        preview_path=tmp_path / "prev.png",
    )
    assert "-M" in cmd_edit and "img_gen" in cmd_edit
    assert "-r" in cmd_edit and str(ref_img) in cmd_edit
    assert "--preview" in cmd_edit and "proj" in cmd_edit
    assert "--vae-format" in cmd_edit and "flux2" in cmd_edit

    cmd_vid = eng.build_sd_cli_cmd(
        pack_id="wan22_ti2v_fast",
        mode="i2v",
        prompt="slow dolly in",
        negative_prompt="blurry",
        output_path=tmp_path / "out.webm",
        width=832,
        height=480,
        steps=20,
        cfg_scale=5.0,
        seed=99,
        sampler="euler",
        init_img=ref_img,
        end_img=end_img,
        video_frames=34,
        fps=24,
        use_easycache=True,
    )
    assert "vid_gen" in cmd_vid
    assert "--video-frames" in cmd_vid and "33" in cmd_vid  # 4k+1 temporal alignment
    assert "-i" in cmd_vid and "--end-img" in cmd_vid
    assert "--cache-mode" in cmd_vid and "easycache" in cmd_vid
    assert _clamp_video_frames(34) == 33
    assert _clamp_video_frames(50) == 49


def _write_tiny_png(path: Path, width: int = 64, height: int = 48) -> None:
    import struct
    import zlib

    def _chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw_rows = b"".join(b"\x00" + (b"\x0a\xdc\xb4" * width) for _ in range(height))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", zlib.compress(raw_rows)) + _chunk(b"IEND", b"")
    path.write_bytes(png)


def test_http_206_range_streaming_and_0mb_upscale(tmp_path: Path) -> None:
    media_dir = tmp_path / "media"
    media_dir.mkdir()
    mp4 = media_dir / "clip_test.mp4"
    mp4.write_bytes(b"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ")

    class _FakeHandler:
        def __init__(self, range_hdr: str) -> None:
            self.headers = {"Range": range_hdr}
            self.status = 0
            self.resp_headers: dict[str, str] = {}
            self.wfile = io.BytesIO()

        def send_response(self, code: int) -> None:
            self.status = code

        def send_header(self, k: str, v: str) -> None:
            self.resp_headers[k] = v

        def end_headers(self) -> None:
            pass

    h = _FakeHandler("bytes=4-13")
    serve_range_media(h, media_dir, "clip_test.mp4")
    assert h.status == 206
    assert h.resp_headers["Content-Range"] == "bytes 4-13/36"
    assert h.wfile.getvalue() == b"456789ABCD"

    # Reject traversal cleanly
    h_bad = _FakeHandler("")
    serve_range_media(h_bad, media_dir, "../secret.mp4")
    assert h_bad.status == 400

    # Test 0-MB-VRAM 2x upscale (uses pinned ffmpeg.exe in %LOCALAPPDATA%\SymbioteOS\bin\imagine) + provenance + cast pin
    eng = ImagineEngine(media_dir=media_dir, models_dir=tmp_path / "m", host=_FakeHostAdapter())
    src_img = media_dir / "img_seed1.png"
    _write_tiny_png(src_img, 64, 48)
    eng._record_asset({
        "id": "img_seed1",
        "kind": "image",
        "filename": "img_seed1.png",
        "url": "/api/media/imagine/img_seed1.png",
        "prompt": "emerald test",
        "width": 64,
        "height": 48,
        "seed": 7,
        "sha256": sha256_file(src_img),
    })
    if eng.registry.find_binary("ffmpeg.exe"):
        up = eng.upscale_asset("img_seed1", scale=2)
        assert up["width"] == 128 and up["height"] == 96
        assert (media_dir / up["filename"]).is_file()
    pin = eng.pin_cast_asset("img_seed1", label="Hero Subject")
    assert pin["id"] == "img_seed1" and len(eng.cast_slots) == 1


def test_organ69_chat_routing_and_monolith_ceilings() -> None:
    assert Organ69ImagineStudio.parse_organ_payload("status")["mode"] == "status"
    assert Organ69ImagineStudio.parse_organ_payload("edit: make it rain") == {"mode": "edit", "prompt": "make it rain"}
    assert Organ69ImagineStudio.parse_organ_payload("animate: slow dolly in") == {"mode": "animate", "prompt": "slow dolly in"}

    # Natural conversational visual detection (zero slash commands required!)
    r_pic = Organ69ImagineStudio.detect_natural_imagine_request("Make me a picture of a glowing glass owl on a neon rooftop")
    assert r_pic is not None and r_pic["mode"] == "image" and "glass owl" in r_pic["prompt"]
    r_gfx = Organ69ImagineStudio.detect_natural_imagine_request("Can you create a wide graphic of a tri-species quantum core?")
    assert r_gfx is not None and r_gfx["mode"] == "image" and r_gfx["aspect"] in ("16:9", "fast_wide")
    r_vid = Organ69ImagineStudio.detect_natural_imagine_request("Animate that with a slow dolly-in")
    assert r_vid is not None and r_vid["mode"] == "animate"
    r_ed = Organ69ImagineStudio.detect_natural_imagine_request("Edit that image to golden sunset", has_session_image=True)
    assert r_ed is not None and r_ed["mode"] == "edit"
    # Never hijack conceptual questions or data charts
    assert Organ69ImagineStudio.detect_natural_imagine_request("How does diffusion image generation work?") is None
    assert Organ69ImagineStudio.detect_natural_imagine_request("Make a bar chart of quarterly sales") is None

    det = detect_explicit_named_organ("Invoke Organ69_Imagine right now to check status")
    assert det is not None and det[0] == "Organ69_Imagine"

    sel = DynamicOrganSchemaRouter.select_schemas(
        "Generate an image of a cyberpunk aurora and animate it into a video clip",
        prompt_domain="CREATIVE",
        register="OPEN",
    )
    selected_names = sel.get("selected_names") or sel.get("selected_tools") or sel.get("selected") or []
    assert "Organ69_Imagine" in selected_names or "Organ69_Imagine" in str(sel.get("schema_block", ""))

    # Hard SymbioteOS monolith ceilings remain respected
    assert len((REPO / "symbioteos" / "server.py").read_text(encoding="utf-8").splitlines()) < 2450
    assert len((REPO / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8").splitlines()) < 1000


def test_v42_archived_stream_chart_visual_buffer_and_organism_synapse() -> None:
    idx = (REPO / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8")
    org = (REPO / "symbioteos" / "portal" / "organism3d.js").read_text(encoding="utf-8")
    im_js = (REPO / "symbioteos" / "portal" / "imagine.js").read_text(encoding="utf-8")

    # Legacy stream chart cleanly archived and detached from live Chat DOM
    assert (REPO / "symbioteos" / "portal" / "archive" / "biowave_chart_legacy.js").is_file()
    assert (REPO / "docs" / "archived_tech" / "biowave_telemetry_chart_v40.md").is_file()
    assert 'id="bioWaveCanvas"' not in idx
    assert 'id="visBufRail"' in idx
    assert 'id="sheafDriftToast"' not in idx

    # Centered enlarged 3D organism + Organ 69 photonic satellite + bio:imagine_sync bridge
    assert "Organ69_Imagine" in org
    assert "bio:imagine_sync" in org
    assert "handleChatStreamEvent" in im_js
    assert "refreshBufferRail" in im_js


def test_v43_adaptive_visual_router_critic_and_model_packs(tmp_path: Path) -> None:
    import numpy as np
    import struct
    import zlib
    from symbioteos.imagine_engine.router import analyze_and_route, build_director_system_prompt
    from symbioteos.imagine_engine.visual_critic import analyze_png_bytes

    # 1. Every SHA-256 pin in MODEL_PACKS is valid 64-hex and strictly zero-pickle (.gguf/.safetensors/.onnx)
    for pid, spec in MODEL_PACKS.items():
        assert len(spec.files) >= 1, pid
        for wf in spec.files:
            assert len(wf.sha256) == 64 and all(c in "0123456789abcdef" for c in wf.sha256.lower()), wf.filename
            validate_safe_weight_path(tmp_path / wf.filename)

    full_packs = {
        "flux2_klein_turbo",
        "z_image_turbo_hero",
        "neural_upscalers_vulkan",
        "wan22_ti2v_turbo_q8",
        "ltx23_cinema_av",
    }

    # 2. Adaptive Router: humans / hands / drama -> Z-Image-Turbo 6B Hero
    r_hum = analyze_and_route(
        prompt="two people fighting over politics in a tense TV studio",
        mode="image",
        installed_packs=full_packs,
        has_neural_upscaler=True,
    )
    assert r_hum.pack_id == "z_image_turbo_hero"
    assert r_hum.has_human_cues is True
    assert r_hum.director_focus == "human_drama"

    # 3. Adaptive Router: typography / poster -> Z-Image-Turbo 6B Hero + 4x-UltraSharp
    r_typ = analyze_and_route(
        prompt='Neon cyber poster saying "SYMBIOTE OS v43"',
        mode="image",
        installed_packs=full_packs,
        has_neural_upscaler=True,
    )
    assert r_typ.pack_id == "z_image_turbo_hero"
    assert r_typ.has_typography_cues is True
    assert r_typ.recommended_upscaler == "4x-UltraSharp.safetensors"

    # 4. Adaptive Router: sci-fi abstract concept -> instant 4-step FLUX.2-klein-4B Q8_0
    r_sci = analyze_and_route(
        prompt="bioluminescent obsidian crystal nebula floating in deep space",
        mode="image",
        installed_packs=full_packs,
        has_neural_upscaler=True,
    )
    assert r_sci.pack_id == "flux2_klein_turbo"
    assert r_sci.recommended_turbo_2stage is True

    # 5. Adaptive Router: multi-ref edit -> FLUX.2-klein-4B pixel-locked hot server
    r_ed = analyze_and_route(
        prompt="Change the sky to crimson sunset while keeping the exact person",
        mode="edit",
        installed_packs=full_packs,
        has_refs=True,
    )
    assert r_ed.pack_id == "flux2_klein_turbo"
    assert r_ed.reason_code == "MULTI_REF_LOCKED_EDIT"

    # 6. Adaptive Router: video -> Wan 2.2 Q8_0 + 4-Step Turbo LoRA; cinema -> LTX-2.3 22B AV
    r_vid = analyze_and_route(
        prompt="slow camera orbit around glowing glass cheetah",
        mode="i2v",
        installed_packs=full_packs,
        has_video_turbo_lora=True,
    )
    assert r_vid.pack_id == "wan22_ti2v_turbo_q8"
    assert r_vid.use_video_turbo_lora is True
    assert r_vid.recommended_steps == 4 and r_vid.recommended_cfg == 1.0

    r_cin = analyze_and_route(
        prompt="epic storm waves crashing on volcanic cliffs with thunder",
        mode="cinema",
        installed_packs=full_packs,
    )
    assert r_cin.pack_id == "ltx23_cinema_av"

    # 7. Director prompt rules forbid unsolicited random text and guide human staging
    sys_hum = build_director_system_prompt(mode="image", focus="human_drama")
    assert "separated body language" in sys_hum and "\u2014" not in sys_hum

    # 8. 0-MB-VRAM Visual Sheaf H^1 & 2D FFT Conformal Critic
    def _encode_png(arr: np.ndarray) -> bytes:
        h, w, _ = arr.shape
        raw = b"".join(b"\x00" + arr[y].tobytes() for y in range(h))
        def _ck(tag: bytes, data: bytes) -> bytes:
            return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
        return b"\x89PNG\r\n\x1a\n" + _ck(b"IHDR", ihdr) + _ck(b"IDAT", zlib.compress(raw)) + _ck(b"IEND", b"")

    blank_png = _encode_png(np.zeros((64, 64, 3), dtype=np.uint8))
    c_blank = analyze_png_bytes(blank_png, stage="final")
    assert c_blank["ok"] is True
    assert c_blank["smell_verdict"] == "COLLAPSED_ABORT"
    assert c_blank["should_abort"] is True

    # Structured crisp synthetic scene (smooth lighting gradient + crisp geometric shapes)
    yy, xx = np.mgrid[0:64, 0:64]
    rich = np.zeros((64, 64, 3), dtype=np.uint8)
    rich[:, :, 0] = np.clip(xx * 3 + ((xx // 8 + yy // 8) % 2) * 55, 0, 255).astype(np.uint8)
    rich[:, :, 1] = np.clip(yy * 3 + ((xx // 12) % 2) * 45, 0, 255).astype(np.uint8)
    rich[:, :, 2] = np.clip(180 - xx * 2 + ((yy // 10) % 2) * 40, 0, 255).astype(np.uint8)
    c_rich = analyze_png_bytes(
        _encode_png(rich),
        historical_scores=[0.42, 0.55, 0.61, 0.70, 0.78],
        stage="final",
    )
    assert c_rich["ok"] is True
    assert c_rich["should_abort"] is False
    assert c_rich["quality_score"] >= 0.45
    assert c_rich["conformal_pct"] is not None
    assert "sheaf_h1_vis" in c_rich and "fft_hf_ratio" in c_rich

    # 9. Natural poster/typography phrase triggers Hop-0 streaming
    r_post = Organ69ImagineStudio.detect_natural_imagine_request('Make me a poster saying "SYMBIOTE OS"')
    assert r_post is not None and r_post["mode"] == "image"

    # 10. Alienware v43 UI hooks present
    im_js = (REPO / "symbioteos" / "portal" / "imagine.js").read_text(encoding="utf-8")
    assert "AUTO-ADAPT" in im_js and "HERO 6B" in im_js and "formatCriticPill" in im_js
    assert "Neural 2x" in im_js and "4x UltraSharp" in im_js


def test_v50_1_adaptive_visual_intent_schema_and_refusal_self_heal() -> None:
    """
    Regression suite preventing base-model 'cannot generate pictures/graphics' reversion:
      1. Static prompt explicitly grounds Organ69_Imagine within <= 800 tokens.
      2. DynamicOrganSchemaRouter keeps Organ69_Imagine alive on CASUAL and follow-up turns.
      3. Natural adaptive detector catches everyday phrasings with zero false positives.
      4. Follow-up affirmative after image offer is never hijacked to Organ69 status.
      5. False visual refusal detector catches text-only LLM slips cleanly.
    """
    from symbioteos.core.cognitive_bus_64d import CORE_STATIC_SYSTEM_PROMPT
    from symbioteos.core.law35_mti_interruption import detect_followup_offered_organ

    # 1. Static prompt grounding + token diet lock
    toks = DynamicOrganSchemaRouter.estimate_tokens(CORE_STATIC_SYSTEM_PROMPT)
    assert 200 <= toks <= 800, f"CORE_STATIC_SYSTEM_PROMPT drifted to {toks} tokens"
    assert "Organ69_Imagine" in CORE_STATIC_SYSTEM_PROMPT
    assert "NEVER say you are text-only" in CORE_STATIC_SYSTEM_PROMPT

    # 2. Schema router preserves Organ69_Imagine even under CASUAL register + GENERAL domain
    for casual_vis in (
        "I want a photo of a glowing wolf",
        "Can you make pictures?",
        "Give me a sleek cybernetic graphic",
        "Show me what an underwater glass train would look like",
        "Sketch a futuristic helmet",
    ):
        sel = DynamicOrganSchemaRouter.select_schemas(casual_vis, prompt_domain="GENERAL", register="CASUAL")
        assert "Organ69_Imagine" in sel["selected_tools"], f"Dropped Organ69_Imagine on: {casual_vis}"

    # Pure casual greeting still injects zero schemas
    sel_hi = DynamicOrganSchemaRouter.select_schemas("Hey how are you doing today?", prompt_domain="GENERAL", register="CASUAL")
    assert sel_hi["selected_tools"] == []

    # 1-turn follow-up affirmative after visual offer forces Organ69_Imagine (and is NOT hijacked into status)
    prev_offer = "Your image is ready (rendered via Organ 69). Want me to re-render with golden hour lighting?"
    sel_yes = DynamicOrganSchemaRouter.select_schemas("yes", prompt_domain="GENERAL", register="CASUAL", prev_assistant_text=prev_offer)
    assert "Organ69_Imagine" in sel_yes["forced_tools"]
    assert detect_followup_offered_organ("yes", prev_offer) is None

    # 3. Adaptive natural visual request detection (everyday phrasings!)
    should_match = (
        "I want a picture of a rainy neon Tokyo alley",
        "I'd like a sleek cybernetic wolf graphic",
        "Can I get a golden retriever in snow photo?",
        "How about a wallpaper of Mars at sunset?",
        "A photograph of an ancient library floating in clouds",
        "Hey Symbiote, whip up a poster for a jazz night in Paris",
        "Sketch a sleek titanium watch",
        "Show me what a Dyson sphere would look like",
        "Use Organ 69 to create a picture of a glowing phoenix",
    )
    for p in should_match:
        r = Organ69ImagineStudio.detect_natural_imagine_request(p)
        assert r is not None and r["mode"] == "image" and len(r["prompt"]) >= 4, f"Missed visual request: {p!r} -> {r}"

    # Non-visual, capability-only, scientific SVG, declarative, and Organ 70 inspection prompts must NOT false-trigger
    must_not_match = (
        "Can you make pictures?",
        "Are you able to generate graphics?",
        "Do you have an image generator?",
        "How does diffusion image generation work?",
        "Make a bar chart of quarterly sales",
        "A black hole is an interesting cosmic scene",
        "A picture of a cell is worth a thousand words",
        "Analyze the last picture",
        "Analyze aspirin SMILES CC(=O)Oc1ccccc1C(=O)O and render its 2D molecular structure",
        "Show me what the JSON output looks like",
        "Invoke Organ69_Imagine right now to check status",
    )
    for p in must_not_match:
        r = Organ69ImagineStudio.detect_natural_imagine_request(p)
        assert r is None, f"False-triggered Organ 69 on: {p!r} -> {r}"

    # 4. False visual refusal detector
    assert Organ69ImagineStudio.detect_false_visual_refusal("I'm sorry, I cannot generate images or pictures directly.") is True
    assert Organ69ImagineStudio.detect_false_visual_refusal("As a text-based AI model, I am unable to produce graphics or photos.") is True
    assert Organ69ImagineStudio.detect_false_visual_refusal("I don't have the ability to create pictures.") is True
    assert Organ69ImagineStudio.detect_false_visual_refusal("Yes, I can generate pictures locally using Organ 69 Imagine.") is False
    assert Organ69ImagineStudio.detect_false_visual_refusal("Here is your verified photo rendered on the Radeon 8060S.") is False


def test_v51_adaptive_sanctuary_ui_and_os_vitals_telemetry() -> None:
    """
    Verify v51.0 Adaptive Sanctuary UI + Unified OS-AI Telemetry Coupling:
      1. Clean minimal composer placeholder ('Send your transmission to Symbiote').
      2. Floating 0px-idle Visual Buffer drawer & focus-triggered Organ 55 predictions.
      3. Live zero-subprocess, 0.0 MB VRAM host OS vitals sampler & /api/os/vitals route.
      4. Human attention states (READING/COMPOSING/SYNTHESIZING/AMBIENT_IDLE) coupled to organism3d.js.
      5. Monolith ceiling (< 1000 lines on index.html) and zero AI dashes.
    """
    from symbioteos.core.organ63_hardware_governor import Organ63HardwareGovernor

    gov = Organ63HardwareGovernor()
    vit = gov.sample_os_vitals(engine=None, cache_sec=0.0)
    assert vit["ok"] is True
    assert vit["gpu_vram_mb"] == 0.0
    for key in ("cpu_pct", "ram_used_pct", "ram_free_gb", "python_rss_mb", "disk_free_gb", "active_profile", "imagine_state", "uptime_s"):
        assert key in vit, f"Missing OS vital field: {key}"

    idx = (REPO / "symbioteos" / "portal" / "index.html").read_text(encoding="utf-8")
    assert len(idx.splitlines()) < 1000
    assert 'placeholder="Send your transmission to Symbiote"' in idx
    assert 'id="visBufRail"' in idx and 'id="visBufToggleBtn"' in idx and 'id="predCueBtn"' in idx
    assert 'id="adaptiveCalmToggle"' in idx

    app_js = (REPO / "symbioteos" / "portal" / "app.js").read_text(encoding="utf-8")
    im_js = (REPO / "symbioteos" / "portal" / "imagine.js").read_text(encoding="utf-8")
    org_js = (REPO / "symbioteos" / "portal" / "organism3d.js").read_text(encoding="utf-8")
    im_css = (REPO / "symbioteos" / "portal" / "imagine.css").read_text(encoding="utf-8")
    st_css = (REPO / "symbioteos" / "portal" / "styles.css").read_text(encoding="utf-8")
    routes = (REPO / "symbioteos" / "http_routes.py").read_text(encoding="utf-8")

    assert "/api/os/vitals" in routes and "/api/os/vitals" in app_js
    assert "openPredictionsDrawer" in app_js and "setHumanAttentionState" in app_js
    assert "bio:os_vitals" in app_js and "bio:os_vitals" in org_js
    assert "bio:human_state" in app_js and "bio:human_state" in org_js
    assert "_syncVisBufToggleBtn" in im_js
    assert ".vis-buf-rail.has-items.open" in im_css
    assert "position: absolute;" in im_css and "position: absolute;" in st_css
    for src in (idx, app_js, im_js, org_js, im_css, st_css):
        assert "\u2014" not in src and "\u2013" not in src



