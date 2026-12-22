"""Behavioral security tests for SymbioteOS local HTTP server, QR import, X-Ray, and torch.load."""
from __future__ import annotations

import http.client
import http.server
import json
import pickle
import tempfile
import threading
import unittest
import zlib
from pathlib import Path
from types import SimpleNamespace

from symbioteos.local_security import (
    MAX_QR_DECOMPRESSED_BYTES,
    is_trusted_host,
    is_trusted_local_request,
    is_trusted_origin,
    safe_resolve_under,
    safe_torch_load,
    sanitize_organ_name,
    scrub_subprocess_env,
    validate_hf_redirect_url,
    validate_hf_repo_id,
    validate_hf_shard_name,
)
from symbioteos.qr_codec import decode_qr_png_to_organ, encode_bytes_to_qr_grid, grid_to_png_bytes
from symbioteos.server import _is_trusted_local_origin, make_handler


class _FakeWorkspaceAgent:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.pytest_calls = 0
        self.apply_calls = 0

    def list_files(self, subpath: str = "", max_files: int = 120):
        return []

    def list_proposals(self):
        return []

    def run_pytest_readonly(self, target: str = "tests"):
        self.pytest_calls += 1
        return {"ok": True, "returncode": 0, "elapsed_ms": 1.0, "stdout": "ok"}

    def apply_proposal(self, proposal_id: str):
        self.apply_calls += 1
        return {"ok": False, "error": "not found"}


class _FakeDag:
    def summary(self):
        return {"root_hash": "0" * 64}

    def verify_merkle_chain(self):
        return True


class _FakeEngine:
    def __init__(self, root: Path) -> None:
        self.workspace_agent = _FakeWorkspaceAgent(root)
        self.dag = _FakeDag()
        self.dag_log: list = []
        self.hop_counter = 0

    def _record_dag_hop(self, *a, **kw):
        self.hop_counter += 1
        return "0" * 64


class _ServerFixture:
    def __init__(self, engine: _FakeEngine, token: str = "test-session-token-123456") -> None:
        handler_cls = make_handler(engine, session_token=token)  # type: ignore[arg-type]
        self.token = token
        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
        self.port = int(self.httpd.server_address[1])
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def request(
        self,
        method: str,
        path: str,
        *,
        host: str | None = "default",
        headers: dict[str, str] | None = None,
        body: bytes | None = None,
    ) -> tuple[int, bytes]:
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            conn.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
            if host == "default":
                conn.putheader("Host", f"127.0.0.1:{self.port}")
            elif host is not None:
                conn.putheader("Host", host)
            for k, v in (headers or {}).items():
                conn.putheader(k, v)
            if body is not None:
                conn.putheader("Content-Type", "application/json")
                conn.putheader("Content-Length", str(len(body)))
            conn.endheaders(body)
            resp = conn.getresponse()
            return resp.status, resp.read()
        finally:
            conn.close()

    def close(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()


class TestSymbioteOSSecurityHardening(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._td = tempfile.TemporaryDirectory()
        cls.engine = _FakeEngine(Path(cls._td.name))
        cls.srv = _ServerFixture(cls.engine)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.srv.close()
        cls._td.cleanup()

    def test_get_enforces_host_and_origin_pinning(self) -> None:
        p = self.srv.port
        other = p + 1 if p < 65535 else p - 1
        # Valid GET succeeds and injects the scoped fetch wrapper
        st, body = self.srv.request("GET", "/")
        self.assertEqual(st, 200)
        self.assertIn(b"X-Symbiote-Token", body)

        # Bad Host headers (DNS rebinding / wrong port / missing) blocked on GET
        for bad_host in ("evil.example", f"evil.example:{p}", f"127.0.0.1:{other}", "127.0.0.1", None):
            with self.subTest(bad_host=bad_host):
                st, _ = self.srv.request("GET", "/api/workspace/files", host=bad_host)
                self.assertEqual(st, 403)

        # Cross-port or null Origin blocked on GET
        for bad_origin in ("null", "https://evil.example", f"http://localhost:{other}", f"http://127.0.0.1:{other}"):
            with self.subTest(bad_origin=bad_origin):
                st, _ = self.srv.request("GET", "/api/workspace/files", headers={"Origin": bad_origin})
                self.assertEqual(st, 403)

        # Cross-site fetch metadata blocked, top-level navigation allowed
        st, _ = self.srv.request("GET", "/api/workspace/files", headers={"Sec-Fetch-Site": "cross-site", "Sec-Fetch-Mode": "cors"})
        self.assertEqual(st, 403)
        st, _ = self.srv.request("GET", "/", headers={"Sec-Fetch-Site": "cross-site", "Sec-Fetch-Mode": "navigate"})
        self.assertEqual(st, 200)

    def test_post_requires_session_token_and_exact_port(self) -> None:
        p = self.srv.port
        other = p + 1 if p < 65535 else p - 1
        before = self.engine.workspace_agent.pytest_calls

        # Missing token -> 403 (blocks unauthenticated localhost processes)
        st, _ = self.srv.request("POST", "/api/workspace/pytest", body=b'{"target":"tests"}')
        self.assertEqual(st, 403)
        self.assertEqual(self.engine.workspace_agent.pytest_calls, before)

        # Wrong token -> 403
        st, _ = self.srv.request("POST", "/api/workspace/pytest", headers={"X-Symbiote-Token": "wrong"}, body=b'{"target":"tests"}')
        self.assertEqual(st, 403)

        # Cross-port origin even with valid token -> 403
        st, _ = self.srv.request(
            "POST",
            "/api/workspace/pytest",
            headers={"X-Symbiote-Token": self.srv.token, "Origin": f"http://localhost:{other}"},
            body=b'{"target":"tests"}',
        )
        self.assertEqual(st, 403)
        self.assertEqual(self.engine.workspace_agent.pytest_calls, before)

        # Valid token + exact bound origin -> 200
        st, body = self.srv.request(
            "POST",
            "/api/workspace/pytest",
            headers={"X-Symbiote-Token": self.srv.token, "Origin": f"http://127.0.0.1:{p}"},
            body=b'{"target":"tests"}',
        )
        self.assertEqual(st, 200)
        self.assertTrue(json.loads(body.decode("utf-8"))["ok"])
        self.assertEqual(self.engine.workspace_agent.pytest_calls, before + 1)

    def test_origin_helper_rejects_cross_port(self) -> None:
        self.assertTrue(_is_trusted_local_origin("127.0.0.1:8789", "http://127.0.0.1:8789"))
        self.assertFalse(_is_trusted_local_origin("127.0.0.1:8789", "http://localhost:3000"))
        self.assertFalse(_is_trusted_local_origin("127.0.0.1:8789", "http://127.0.0.1:8790"))
        self.assertFalse(is_trusted_host("evil.test:8789", 8789))
        self.assertFalse(is_trusted_origin("http://localhost:9999", 8789))
        self.assertTrue(is_trusted_local_request({"Host": "127.0.0.1:8789", "Origin": "http://127.0.0.1:8789"}, 8789))

    def test_qr_import_blocks_path_traversal_and_zlib_bomb(self) -> None:
        for bad_name in ("../pwned", "..\\pwned", "a/b", "C:\\temp\\x", "bad.name", "", "a" * 65):
            with self.subTest(bad_name=bad_name):
                with self.assertRaises(ValueError):
                    sanitize_organ_name(bad_name)
        self.assertEqual(sanitize_organ_name("Organ_21_ModInv"), "Organ_21_ModInv")

        # Craft a structurally valid QR PNG with a traversal organ name
        import hashlib

        code = "def solve(x): return x\nprint('GENESIS_OK')\n"
        payload = {
            "v": "OBP-QR-1.0",
            "name": "../../escaped_organ",
            "spec": "test",
            "sha256": hashlib.sha256(code.encode("utf-8")).hexdigest(),
            "code": code,
        }
        comp = zlib.compress(json.dumps(payload).encode("utf-8"), level=9)
        grid, _ = encode_bytes_to_qr_grid(comp, mask_id=3)
        png = grid_to_png_bytes(grid, mod_px=4, quiet_mods=4)
        with self.assertRaises(ValueError):
            decode_qr_png_to_organ(png)

        # Craft a zlib bomb (> MAX_QR_DECOMPRESSED_BYTES of zeros compresses tiny enough to fit a QR)
        bomb = zlib.compress(b"A" * (MAX_QR_DECOMPRESSED_BYTES + 4096), level=9)
        grid_b, _ = encode_bytes_to_qr_grid(bomb, mask_id=3)
        png_b = grid_to_png_bytes(grid_b, mod_px=4, quiet_mods=4)
        with self.assertRaises(ValueError):
            decode_qr_png_to_organ(png_b)

    def test_safe_resolve_under_blocks_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            good = root / "ok.png"
            good.write_bytes(b"png")
            self.assertEqual(safe_resolve_under(root, "ok.png"), good.resolve())
            for bad in ("../ok.png", "sub/ok.png", "..\\ok.png", "missing.png", ""):
                self.assertIsNone(safe_resolve_under(root, bad))

    def test_safe_torch_load_blocks_pickle_rce(self) -> None:
        import numpy as np
        import torch

        class _Evil:
            def __reduce__(self):
                return (eval, ("1+1",))

        with tempfile.TemporaryDirectory() as td:
            evil_p = Path(td) / "evil.pt"
            evil_p.write_bytes(pickle.dumps(_Evil()))
            with self.assertRaises(pickle.UnpicklingError):
                safe_torch_load(evil_p, map_location="cpu")

            good_p = Path(td) / "good.pt"
            torch.save({"w": torch.zeros(2, 2), "meta": np.float64(0.75)}, str(good_p))
            loaded = safe_torch_load(good_p, map_location="cpu")
            self.assertAlmostEqual(float(loaded["meta"]), 0.75)

    def test_hf_url_and_redirect_validation(self) -> None:
        self.assertEqual(validate_hf_repo_id("Qwen/Qwen2.5-7B-Instruct"), "Qwen/Qwen2.5-7B-Instruct")
        for bad_repo in ("../etc/passwd", "org/repo?x=1", "http://evil.com/a", "single", "a/b/c"):
            with self.assertRaises(ValueError):
                validate_hf_repo_id(bad_repo)

        self.assertEqual(validate_hf_shard_name("model-00001-of-00002.safetensors"), "model-00001-of-00002.safetensors")
        for bad_shard in ("../secret", "/etc/passwd", "http://evil.com/x", "a?b=c"):
            with self.assertRaises(ValueError):
                validate_hf_shard_name(bad_shard)

        self.assertTrue(validate_hf_redirect_url("https://cdn-lfs.hf.co/repos/x", resolve=False))
        for bad_redir in (
            "http://huggingface.co/x",
            "https://169.254.169.254/latest",
            "https://127.0.0.1/x",
            "https://evil.example/x",
            "file:///etc/passwd",
        ):
            with self.assertRaises(ValueError):
                validate_hf_redirect_url(bad_redir, resolve=False)

    def test_scrub_subprocess_env_strips_secrets(self) -> None:
        fake = {
            "PATH": "C:\\Windows",
            "SYSTEMROOT": "C:\\Windows",
            "OPENAI_API_KEY": "sk-secret",
            "ANTHROPIC_API_KEY": "sk-ant-secret",
            "HF_TOKEN": "hf_secret",
            "ANTIGRAVITY_CSRF_TOKEN": "tok",
            "AWS_SECRET_ACCESS_KEY": "aws",
            "GITHUB_TOKEN": "ghp_xxx",
            "MY_CUSTOM_PASSWORD": "pw",
        }
        cleaned = scrub_subprocess_env(fake, extra={"CUDA_VISIBLE_DEVICES": ""})
        self.assertEqual(cleaned["PATH"], "C:\\Windows")
        self.assertEqual(cleaned["CUDA_VISIBLE_DEVICES"], "")
        for k in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "HF_TOKEN", "ANTIGRAVITY_CSRF_TOKEN", "AWS_SECRET_ACCESS_KEY", "GITHUB_TOKEN", "MY_CUSTOM_PASSWORD"):
            self.assertNotIn(k, cleaned)


if __name__ == "__main__":
    unittest.main()
