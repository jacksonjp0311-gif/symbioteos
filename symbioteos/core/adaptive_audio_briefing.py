"""
SymbioteOS v110.0 Core Module: Local Offline Dual-Voice Audio Briefing Engine
==============================================================================
Synthesizes NotebookLM-style Executive Audio Briefings (single-voice OR dual-voice
Host + Technical Analyst using local Windows SAPI voices such as Microsoft Zira
and Microsoft David) strictly offline (`0.0 MB` extra GPU VRAM, zero cloud APIs,
strictly `CREATE_NO_WINDOW`, zero shell string interpolation).

Strictly pure CPU (`0.0 MB` extra GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any

from symbioteos.local_security import silent_subprocess_kwargs

AUDIO_BRIEFING_SCHEMA = "symbioteos.adaptive_audio_briefing.v1"

_PS_SYNTH_SCRIPT = r"""
param(
  [Parameter(Mandatory=$true)][string]$SpecPath,
  [Parameter(Mandatory=$true)][string]$OutWav
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$spec = Get-Content -LiteralPath $SpecPath -Raw -Encoding UTF8 | ConvertFrom-Json
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
  $installed = @($synth.GetInstalledVoices() | Where-Object { $_.Enabled } | ForEach-Object { $_.VoiceInfo.Name })
  $hostVoice = ($installed | Where-Object { $_ -match 'Zira' } | Select-Object -First 1)
  $analystVoice = ($installed | Where-Object { $_ -match 'David' } | Select-Object -First 1)
  if (-not $hostVoice -and $installed.Count -gt 0) { $hostVoice = $installed[0] }
  if (-not $analystVoice -and $installed.Count -gt 1) { $analystVoice = $installed[1] }
  if (-not $analystVoice) { $analystVoice = $hostVoice }

  $synth.Rate = 1
  $synth.SetOutputToWaveFile($OutWav)
  $pb = New-Object System.Speech.Synthesis.PromptBuilder
  foreach ($turn in $spec.turns) {
    $v = if ($turn.role -eq 'analyst' -and $analystVoice) { $analystVoice } else { $hostVoice }
    if ($v) { $pb.StartVoice($v) }
    $pb.AppendText([string]$turn.text)
    if ($v) { $pb.EndVoice() }
    $pb.AppendBreak([TimeSpan]::FromMilliseconds(220))
  }
  $synth.Speak($pb)
  $used = if ($spec.mode -eq 'dual' -and $hostVoice -ne $analystVoice) { "$hostVoice + $analystVoice" } else { "$hostVoice" }
  Write-Output ("VOICES=" + $used)
} finally {
  $synth.Dispose()
}
"""


def _clean_text_for_speech(raw: str, *, max_chars: int = 2400) -> str:
    """Convert Markdown/LaTeX/code into clean spoken English prose."""
    s = str(raw or "")
    s = re.sub(r"```[\s\S]*?```", " (visual or code block included on screen). ", s)
    s = re.sub(r"\$\$[\s\S]*?\$\$", " (verified mathematical formula shown on screen). ", s)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    s = re.sub(r"\[glow:[a-z]+\]|\[/glow\]", "", s, flags=re.I)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"^\s*#{1,6}\s*", "", s, flags=re.M)
    s = re.sub(r"[*_~|>]+", " ", s)
    s = re.sub(r"https?://\S+", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s[: max(120, int(max_chars))]


def build_spoken_briefing_script(
    text: str,
    *,
    mode: str = "dual",
    max_chars: int = 2200,
) -> list[dict[str, str]]:
    """Build clean single-voice or dual-voice Host/Analyst spoken turns."""
    clean = _clean_text_for_speech(text, max_chars=max_chars)
    if not clean:
        return [{"role": "host", "text": "SymbioteOS local briefing ready. No text content was provided."}]

    sentences = [seg.strip() for seg in re.split(r"(?<=[.!?])\s+", clean) if seg.strip()]
    if not sentences:
        sentences = [clean]

    m = str(mode or "dual").strip().lower()
    if m != "dual" or len(sentences) < 2:
        return [{"role": "host", "text": "SymbioteOS briefing. " + " ".join(sentences[:14])}]

    turns: list[dict[str, str]] = [
        {"role": "host", "text": "Welcome to your local SymbioteOS briefing. Here are the key verified findings."}
    ]
    buf: list[str] = []
    role_idx = 0
    roles = ("analyst", "host")
    for sent in sentences[:14]:
        buf.append(sent)
        if len(" ".join(buf)) >= 210 or len(buf) >= 2:
            turns.append({"role": roles[role_idx % 2], "text": " ".join(buf)})
            buf = []
            role_idx += 1
    if buf:
        turns.append({"role": roles[role_idx % 2], "text": " ".join(buf)})
    turns.append({"role": "host", "text": "End of local SymbioteOS briefing."})
    return turns


def synthesize_offline_audio_briefing(
    text: str,
    *,
    media_dir: Path,
    mode: str = "dual",
    timeout_s: float = 25.0,
) -> dict[str, Any]:
    """
    Render a 100% local offline `.wav` Audio Briefing inside `media_dir`
    strictly on CPU (`0.0 MB` extra GPU VRAM, `CREATE_NO_WINDOW`).
    """
    t0 = time.perf_counter()
    turns = build_spoken_briefing_script(text, mode=mode)
    out_dir = Path(media_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    fname = f"briefing_{int(time.time())}_{uuid.uuid4().hex[:6]}.wav"
    out_wav = out_dir / fname

    if os.name != "nt":
        return {
            "ok": False,
            "schema": AUDIO_BRIEFING_SCHEMA,
            "error": "Offline SAPI speech synthesis is available on Windows hosts.",
            "gpu_vram_mb": 0.0,
        }

    spec_p = None
    ps_p = None
    try:
        with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8", delete=False) as tf:
            json.dump({"mode": str(mode or "dual"), "turns": turns}, tf, ensure_ascii=False)
            spec_p = Path(tf.name)
        with tempfile.NamedTemporaryFile("w", suffix=".ps1", encoding="utf-8", delete=False) as pf:
            pf.write(_PS_SYNTH_SCRIPT)
            ps_p = Path(pf.name)

        env = dict(os.environ)
        env["HIP_VISIBLE_DEVICES"] = "-1"
        env["CUDA_VISIBLE_DEVICES"] = "-1"
        env["ROCR_VISIBLE_DEVICES"] = "-1"
        cmd = [
            "powershell.exe",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(ps_p),
            "-SpecPath",
            str(spec_p),
            "-OutWav",
            str(out_wav),
        ]
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=max(5.0, float(timeout_s)),
            env=env,
            **silent_subprocess_kwargs(),
        )
        if proc.returncode != 0 or not out_wav.is_file() or out_wav.stat().st_size < 100:
            err_msg = (proc.stderr or proc.stdout or f"exit={proc.returncode}").strip()[:240]
            return {
                "ok": False,
                "schema": AUDIO_BRIEFING_SCHEMA,
                "error": f"SAPI synthesis failed: {err_msg}",
                "gpu_vram_mb": 0.0,
            }
        voices_used = "Windows SAPI"
        for line in (proc.stdout or "").splitlines():
            if line.startswith("VOICES="):
                voices_used = line[len("VOICES="):].strip()
                break
        raw_bytes = out_wav.read_bytes()
        sha16 = hashlib.sha256(raw_bytes).hexdigest()[:16]
        return {
            "ok": True,
            "schema": AUDIO_BRIEFING_SCHEMA,
            "filename": fname,
            "url": f"/api/media/{fname}",
            "mode": str(mode or "dual"),
            "voices_used": voices_used,
            "turns": len(turns),
            "bytes": len(raw_bytes),
            "audio_sha16": sha16,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "gpu_vram_mb": 0.0,
        }
    except Exception as exc:
        return {
            "ok": False,
            "schema": AUDIO_BRIEFING_SCHEMA,
            "error": f"{type(exc).__name__}: {exc}",
            "gpu_vram_mb": 0.0,
        }
    finally:
        for p in (spec_p, ps_p):
            if p is not None:
                try:
                    p.unlink(missing_ok=True)
                except Exception:
                    pass
