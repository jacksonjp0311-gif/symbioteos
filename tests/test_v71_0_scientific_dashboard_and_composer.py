"""
SymbioteOS v71.0 Tests: 3D-Off Scientific Command Dashboard (65/35 Adjustable Split),
Line-Only Smart Composer, Programmable Custom Scientific Functions & Adaptive Controls.
Strictly CPU (0.0 MB GPU VRAM), zero AI dashes.
"""
from __future__ import annotations

import pathlib
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent


class TestV71ScientificDashboardAndComposer(unittest.TestCase):
    def test_scidash_prefs_validation_persistence_and_security(self) -> None:
        from symbioteos.core.scidash_prefs import SciDashStateManager

        with tempfile.TemporaryDirectory() as td:
            mgr = SciDashStateManager(td)
            snap0 = mgr.snapshot()
            self.assertEqual(snap0["stage_mode"], "3d_on")
            self.assertEqual(snap0["split_pct_3d_off"], 65.0)
            self.assertEqual(snap0["split_pct_3d_on"], 47.0)
            self.assertTrue(snap0["dock_media_right"])
            self.assertTrue(snap0["dock_thinking_right"])
            self.assertGreaterEqual(len(snap0["builtin_functions"]), 6)

            # Update stage mode (remember last active), custom split ratio & custom function
            snap1 = mgr.update_prefs({
                "stage_mode": "3d_off",
                "split_pct_3d_off": 72.4,
                "right_layout": "split",
                "custom_functions": [
                    {
                        "id": "ufn_z3_mod",
                        "title": "Z3 Mod Check",
                        "category": "Math",
                        "color": "#00f5c4",
                        "kind": "api_probe",
                        "api_endpoint": "/api/organ102/prove",
                        "api_method": "POST",
                        "api_payload": {"action": "prove_modular", "lhs_expr": "7**100", "rhs_val": 9, "modulus": 13},
                    },
                    {
                        "id": "ufn_macro_1",
                        "title": "Quick Summary",
                        "category": "Custom",
                        "kind": "prompt_macro",
                        "mode": "fast",
                        "prompt_template": "Summarize concisely: {{input}}",
                    },
                ],
            })
            self.assertEqual(snap1["stage_mode"], "3d_off")
            self.assertEqual(snap1["split_pct_3d_off"], 72.4)
            self.assertEqual(len(snap1["custom_functions"]), 2)

            # Verify persistence across cold reload!
            mgr2 = SciDashStateManager(td)
            snap2 = mgr2.snapshot()
            self.assertEqual(snap2["stage_mode"], "3d_off")
            self.assertEqual(snap2["split_pct_3d_off"], 72.4)
            self.assertEqual(len(snap2["custom_functions"]), 2)

            # Security: reject XSS script tags & disallowed endpoints
            with self.assertRaises(ValueError):
                mgr2.update_prefs({
                    "custom_functions": [{
                        "id": "bad_xss",
                        "title": "<script>alert(1)</script>",
                        "kind": "prompt_macro",
                        "prompt_template": "hi",
                    }]
                })
            with self.assertRaises(ValueError):
                mgr2.update_prefs({
                    "custom_functions": [{
                        "id": "bad_ep",
                        "title": "Evil Endpoint",
                        "kind": "api_probe",
                        "api_endpoint": "/api/shutdown",
                        "api_method": "POST",
                    }]
                })

            # Adaptive controls clamping
            c1 = mgr2.update_controls({
                "max_thought_budget_override": 99999,
                "mti_sensitivity": "aggressive",
                "sheaf_actuation": False,
            })
            self.assertTrue(c1["ok"])
            self.assertEqual(c1["controls"]["max_thought_budget_override"], 2048)
            self.assertEqual(c1["controls"]["mti_sensitivity"], "aggressive")
            self.assertFalse(c1["controls"]["sheaf_actuation"])

            c2 = mgr2.update_controls({"max_thought_budget_override": 0})
            self.assertEqual(c2["controls"]["max_thought_budget_override"], 0)

    def test_portal_contracts_line_count_and_composer_ergonomics(self) -> None:
        pdir = REPO / "symbioteos" / "portal"
        idx = (pdir / "index.html").read_text(encoding="utf-8")
        sc_css = (pdir / "scidash.css").read_text(encoding="utf-8")
        sc_js = (pdir / "scidash.js").read_text(encoding="utf-8")
        app_js = (pdir / "app.js").read_text(encoding="utf-8")
        org_js = (pdir / "organism3d.js").read_text(encoding="utf-8")

        # Strict index.html line count contract (< 1000 lines!)
        self.assertLess(len(idx.splitlines()), 1000)
        self.assertIn('/static/scidash.css', idx)
        self.assertIn('/static/scidash.js', idx)
        self.assertIn('composerLineBadge', idx)

        # 65/35 Scientific Dashboard + Line-only composer + split handle contracts
        self.assertIn("65%", sc_css)
        self.assertIn("sci-dash-mode", sc_css)
        self.assertIn("SymbioteSciDash", sc_js)
        self.assertIn("split_pct_3d_off: 65.0", sc_js)
        self.assertIn("hasNewline", app_js)
        self.assertIn("SymbioteSciDash.toggleStageMode", org_js)
        self.assertIn("SymbioteSciDash.setSplitPct", org_js)


if __name__ == "__main__":
    unittest.main()
