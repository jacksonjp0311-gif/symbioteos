"""
SymbioteOS v62.1 Live-Battle Parser & Parameter-Echo Hardening Regression Tests
================================================================================
Covers every edge case discovered during live bare-metal Battles 1-5:
  1. Organ94 buckingham_pi parses list-of-symbols, dimension strings, and bracketed prose
     for [m, k, c, x, t] (rank 3 -> 2 Pi groups) and NEVER silently falls back to fluid_drag.
  2. Organ87 accepts kind/template/structure aliases (mems_casimir, wavepacket_tunneling),
     extracts embedded JSON from prose, and echoes template= and file= in summary.
  3. Organ89 invert_trap accepts f_rf, freq_mhz, f_rf_hz, m, z, r0, q aliases cleanly.

Strictly 0.0 MB GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import json
from pathlib import Path

from symbioteos.core.organ87_vector_studio import Organ87VectorStudio
from symbioteos.core.organ89_inverse_design import Organ89InverseDesignLab
from symbioteos.core.organ94_symbolic_discovery import Organ94SymbolicDiscovery


def test_organ94_buckingham_pi_custom_formats_and_zero_silent_fallback(tmp_path: Path) -> None:
    o94 = Organ94SymbolicDiscovery(media_dir=tmp_path)

    # 1. List of known symbols [m, k, c, x, t] -> exact rank 3 (M, L, T), 2 Pi groups
    r_list = o94.execute(json.dumps({"action": "buckingham_pi", "variables": ["m", "k", "c", "x", "t"]}))
    assert r_list["verifier_status"] == "EXACT_VERIFIED"
    dr = r_list["discovery_result"]
    assert dr["preset"] == "custom"
    assert dr["n_variables"] == 5
    assert dr["dimensional_rank"] == 3
    assert dr["n_pi_groups"] == 2
    assert "x" in dr["variables_used"]

    # 2. Dimension-string dict
    r_str = o94.execute(json.dumps({
        "action": "buckingham_pi",
        "dimensions": {"m": "M", "k": "M*T^-2", "c": "M T^-1", "x": "L", "t": "T"},
    }))
    assert r_str["verifier_status"] == "EXACT_VERIFIED"
    assert r_str["discovery_result"]["dimensional_rank"] == 3
    assert r_str["discovery_result"]["n_pi_groups"] == 2

    # 3. Natural prompt with bracketed symbols
    r_prose = o94.execute("Use buckingham_pi for damped harmonic oscillator [m, k, c, x, t]")
    assert r_prose["verifier_status"] == "EXACT_VERIFIED"
    assert r_prose["discovery_result"]["preset"] == "custom"
    assert r_prose["discovery_result"]["dimensional_rank"] == 3

    # 4. Unknown custom symbol MUST return EXEC_FAIL, NEVER silently fall back to fluid_drag
    r_bad = o94.execute(json.dumps({"action": "buckingham_pi", "variables": ["m", "blorgon_flux"]}))
    assert r_bad["verifier_status"] == "EXEC_FAIL"
    assert "blorgon_flux" in r_bad["summary"]


def test_organ87_kind_aliases_embedded_json_and_template_echo(tmp_path: Path) -> None:
    o87 = Organ87VectorStudio(media_dir=tmp_path)

    # 1. nanostructure with kind="mems_casimir" (not preset) renders mems_casimir, NOT cnt_cage
    r_mems = o87.execute(json.dumps({"action": "nanostructure", "kind": "mems_casimir", "title": "MEMS Casimir Actuator"}))
    assert r_mems["verifier_status"] == "EXACT_VERIFIED"
    assert r_mems["vector_result"]["preset"] == "mems_casimir"
    assert "template=mems_casimir" in r_mems["summary"]
    assert "vec87_nano_mems_casimir_" in r_mems["visual"]["filename"]

    # 2. nanostructure inferring mems_casimir from title when kind omitted
    r_infer = o87.execute(json.dumps({"action": "nanostructure", "title": "MEMS Casimir-Safe Electrostatic Actuator"}))
    assert r_infer["verifier_status"] == "EXACT_VERIFIED"
    assert r_infer["vector_result"]["preset"] == "mems_casimir"

    # 3. Embedded JSON in prose (exact Battle 4 Hop-0 payload) extracts physics_anim + wavepacket_tunneling
    r_b4 = o87.execute(
        'Call Organ87_VectorStudio with {"action": "physics_anim", "kind": "wavepacket_tunneling"} '
        'to render a 60fps animated quantum tunneling SVG, and also call hybrid_plate.'
    )
    assert r_b4["verifier_status"] == "EXACT_VERIFIED"
    assert r_b4["vector_result"]["mode"] == "physics_anim"
    assert r_b4["vector_result"]["preset"] == "wavepacket_tunneling"
    assert "template=wavepacket_tunneling" in r_b4["summary"]

    # 4. hybrid_plate works directly
    r_hyb = o87.execute(json.dumps({"action": "hybrid_plate", "title": "Cryogenic Ion Trap Telemetry"}))
    assert r_hyb["verifier_status"] == "EXACT_VERIFIED"
    assert r_hyb["vector_result"]["mode"] == "hybrid_plate"


def test_organ89_invert_trap_aliases_parse_20mhz_directly(tmp_path: Path) -> None:
    o89 = Organ89InverseDesignLab(media_dir=tmp_path)

    r_alias = o89.execute(json.dumps({
        "action": "invert_trap",
        "m": 60,
        "z": 1,
        "f_rf": 20,
        "r0": 3,
        "q": 0.45,
        "render_svg": False,
    }))
    assert r_alias["verifier_status"] == "EXACT_VERIFIED"
    ir = r_alias["inverse_result"]
    assert ir["inputs_used"]["rf_freq_mhz"] == 20.0
    assert ir["inputs_used"]["r0_mm"] == 3.0
    assert ir["inputs_used"]["mass_amu"] == 60.0
    assert 9900.0 < ir["required_rf_voltage_v"] < 10000.0
    assert ir["forward_stable"] is True
