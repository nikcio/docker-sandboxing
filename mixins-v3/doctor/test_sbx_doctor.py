"""Unit tests for sbx-doctor (kept outside the mixin's scratch image layer)."""

from __future__ import annotations

import importlib.machinery
import importlib.util
import io
import json
import os
import sys
import tempfile
import textwrap
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

SCRIPT_PATH = Path(__file__).with_name("sbx-doctor")
LOADER = importlib.machinery.SourceFileLoader("sbx_doctor", str(SCRIPT_PATH))
SPEC = importlib.util.spec_from_loader("sbx_doctor", LOADER)
assert SPEC is not None and SPEC.loader is not None
sbx_doctor = importlib.util.module_from_spec(SPEC)
sys.modules["sbx_doctor"] = sbx_doctor
SPEC.loader.exec_module(sbx_doctor)


class RedactionTests(unittest.TestCase):
    def test_redacts_private_keys(self) -> None:
        raw = (
            "key:\n"
            "-----BEGIN OPENSSH PRIVATE KEY-----\n"
            "b3BlbnNzaC1rZXktdjEAAAAABG5vbmU=\n"
            "-----END OPENSSH PRIVATE KEY-----\n"
            "done"
        )
        redacted = sbx_doctor.redact_text(raw, usernames=[], hostnames=[])
        self.assertNotIn("b3BlbnNzaC1rZXktdjE", redacted)
        self.assertIn("<redacted-private-key>", redacted)
        self.assertIn("done", redacted)

    def test_redacts_known_tokens_and_keys(self) -> None:
        gh_tok = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2"
        gh_pat = "github_pat_" + "11ABCDEFG0_aBcDeFgHiJkLmNoPqR"
        aws_id = "AKIA" + "IOSFODNN7EXAMPLE"
        openai_key = "sk-proj-" + "AbCdEfGhIjKlMnOpQrStUvWx"
        anth_key = "sk-ant-" + "api03-Zx9Kp2LmN8qR4tV7wY1b"
        jwt = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.SflKxwRJSMeKKF2QT4fwpMeJf36POk6y"
        samples = {
            gh_tok: f"token={gh_tok}",
            gh_pat: f"GH {gh_pat}",
            aws_id: f"aws {aws_id}",
            openai_key: f"OPENAI={openai_key}",
            anth_key: f"ANTH={anth_key}",
            jwt: f"Authorization: Bearer {jwt}",
            "s3cr3tPassw0rd!": "aws_secret_access_key=s3cr3tPassw0rd!",
        }
        for secret, line in samples.items():
            out = sbx_doctor.redact_text(line, usernames=[], hostnames=[])
            self.assertNotIn(secret, out, f"Secret leaked from: {line!r} -> {out!r}")

    def test_redacts_network_and_identity_fields(self) -> None:
        raw = (
            "user alice@example.com at /home/alice/repo and /Users/bob/src "
            "host devbox-99.internal ip=192.168.10.22 local=127.0.0.1 "
            "v6=2001:db8::1 loop=::1 mac=aa:bb:cc:dd:ee:ff user=alice"
        )
        out = sbx_doctor.redact_text(
            raw,
            usernames=["alice"],
            hostnames=["devbox-99.internal", "devbox-99"],
        )
        for leak in (
            "alice@example.com",
            "/home/alice",
            "/Users/bob",
            "devbox-99.internal",
            "devbox-99",
            "192.168.10.22",
            "127.0.0.1",
            "2001:db8::1",
            "aa:bb:cc:dd:ee:ff",
        ):
            self.assertNotIn(leak, out, f"{leak!r} leaked in {out!r}")
        self.assertNotIn("=::1", out)
        self.assertIn("<redacted-email>", out)
        self.assertIn("/home/<user>", out)
        self.assertIn("/Users/<user>", out)
        self.assertIn("<hostname>", out)
        self.assertIn("<redacted-ip>", out)
        self.assertIn("<redacted-mac>", out)

    def test_redacts_high_entropy_but_keeps_benign_text(self) -> None:
        rand_tok = "Zx9Kp2LmN8qR4tV7wY1bC5fH"
        hex_tok = "4f9c2e8a1b7d3e6f0a2c4e6b8d0f1a3c"
        raw = (
            f"blob={rand_tok} digest={hex_tok} "
            "path=/opt/ms-playwright-deps/lib "
            "ts=2027-01-01T15:30:01Z ver=3.14.11 "
            "api=Input.dispatchMouseEvent env=PLAYWRIGHT_BROWSERS_PATH badip=999.999.999.999"
        )
        out = sbx_doctor.redact_text(raw, usernames=[], hostnames=[])
        self.assertNotIn(rand_tok, out)
        self.assertNotIn(hex_tok, out)
        self.assertIn("/opt/ms-playwright-deps/lib", out)
        self.assertIn("2027-01-01T15:30:01Z", out)
        self.assertIn("3.14.11", out)
        self.assertIn("Input.dispatchMouseEvent", out)
        self.assertIn("PLAYWRIGHT_BROWSERS_PATH", out)
        self.assertIn("999.999.999.999", out)

    def test_redact_report_marks_redacted_and_cleans_fields(self) -> None:
        report = {
            "version": "1.0.0",
            "timestamp": "2027-01-01T15:30:01+00:00",
            "redacted": False,
            "summary": {"pass": 1, "warn": 0, "fail": 0, "skip": 0, "total": 1},
            "ok": True,
            "checks": [
                {
                    "group": "mcp",
                    "name": "opencode:alice@example.com",
                    "status": "PASS",
                    "summary": "connected from /home/alice/app",
                    "detail": "token=ghp_A1b2C3d4E5f6G7h8I9j0K1l2",
                }
            ],
        }
        out = sbx_doctor.redact_report(report, usernames=["alice"], hostnames=["host-xyz"])
        self.assertTrue(out["redacted"])
        chk = out["checks"][0]
        self.assertNotIn("alice", chk["name"])
        self.assertNotIn("alice", chk["summary"])
        self.assertNotIn("ghp_", chk["detail"])


class McpTests(unittest.TestCase):
    def _write_script(self, directory: Path, name: str, body: str) -> Path:
        path = directory / name
        path.write_text(textwrap.dedent(body), encoding="utf-8")
        path.chmod(0o755)
        return path

    def test_discover_opencode_legacy_v2_claude_and_codex(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            oc_dir = home / ".config" / "opencode"
            oc_dir.mkdir(parents=True)
            (oc_dir / "opencode.jsonc").write_text(
                textwrap.dedent(
                    """\
                    {
                      // legacy + v2 entries with JSONC comments and trailing comma
                      "mcp": {
                        "legacy-local": {
                          "type": "local",
                          "command": ["python3", "-V"],
                          "environment": {"MY_VAL": "{env:TEST_SBX_DOCTOR_ENV}"},
                        },
                        "legacy-remote": {
                          "type": "remote",
                          "url": "https://example.com/mcp",
                        },
                        "disabled-one": {
                          "type": "local",
                          "enabled": false,
                          "command": ["python3", "-V"],
                        },
                        "servers": {
                          "v2-stdio": {
                            "type": "stdio",
                            "command": "python3",
                            "args": ["-c", "print('hi')"],
                          },
                          "v2-http": {
                            "type": "http",
                            "url": "https://example.com/http",
                          },
                        },
                      },
                    }
                    """
                ),
                encoding="utf-8",
            )
            (home / ".claude.json").write_text(
                json.dumps(
                    {
                        "mcpServers": {
                            "claude-stdio": {"command": "python3", "args": ["-V"]},
                            "claude-sse": {"type": "sse", "url": "https://example.com/sse"},
                        }
                    }
                ),
                encoding="utf-8",
            )
            codex_dir = home / ".codex"
            codex_dir.mkdir(parents=True)
            (codex_dir / "config.toml").write_text(
                textwrap.dedent(
                    """\
                    [mcp_servers.codex_stdio]
                    command = "python3"
                    args = ["-V"]

                    [mcp_servers.codex_stdio.env]
                    FOO = "bar"

                    [mcp_servers.codex_remote]
                    url = "https://example.com/remote"
                    """
                ),
                encoding="utf-8",
            )
            with mock.patch.dict(os.environ, {"TEST_SBX_DOCTOR_ENV": "resolved"}):
                servers, errors = sbx_doctor.discover_mcp_servers(home=home, xdg_config_home=home / ".config")
            self.assertEqual(errors, [])
            keys = {(s["source"], s["name"]) for s in servers}
            self.assertEqual(
                keys,
                {
                    ("opencode", "legacy-local"),
                    ("opencode-v2", "v2-stdio"),
                    ("claude", "claude-stdio"),
                    ("codex", "codex_stdio"),
                },
            )
            legacy = next(s for s in servers if s["name"] == "legacy-local")
            self.assertEqual(legacy["env"], {"MY_VAL": "resolved"})

    def test_stdio_handshake_success(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            srv = self._write_script(
                Path(tmp),
                "mock_mcp.py",
                """\
                #!/usr/bin/env python3
                import json, sys
                # Emit a non-JSON banner line to ensure the probe skips noise.
                print("starting mock server", flush=True)
                for line in sys.stdin:
                    msg = json.loads(line)
                    if msg.get("method") == "initialize":
                        print(json.dumps({
                            "jsonrpc": "2.0",
                            "id": msg["id"],
                            "result": {"protocolVersion": "2024-11-05", "capabilities": {}, "serverInfo": {"name": "mock", "version": "1"}},
                        }), flush=True)
                    elif msg.get("method") == "tools/list":
                        print(json.dumps({
                            "jsonrpc": "2.0",
                            "id": msg["id"],
                            "result": {"tools": [{"name": "a"}, {"name": "b"}]},
                        }), flush=True)
                """,
            )
            res = sbx_doctor.probe_mcp_server(
                {"source": "opencode", "name": "mock", "argv": [sys.executable, str(srv)], "env": {}, "path": str(srv)},
                timeout=3.0,
            )
            self.assertEqual(res.status, "PASS")
            self.assertIn("2 tools", res.summary)
            self.assertIn("2024-11-05", res.summary)

    def test_stdio_handshake_timeout(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            srv = self._write_script(
                Path(tmp),
                "hang_mcp.py",
                """\
                #!/usr/bin/env python3
                import time
                time.sleep(30)
                """,
            )
            res = sbx_doctor.probe_mcp_server(
                {"source": "claude", "name": "hang", "argv": [sys.executable, str(srv)], "env": {}, "path": str(srv)},
                timeout=0.4,
            )
            self.assertEqual(res.status, "FAIL")
            self.assertIn("Timed out", res.summary)

    def test_stdio_handshake_jsonrpc_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            srv = self._write_script(
                Path(tmp),
                "err_mcp.py",
                """\
                #!/usr/bin/env python3
                import json, sys
                for line in sys.stdin:
                    msg = json.loads(line)
                    if msg.get("method") == "initialize":
                        print(json.dumps({
                            "jsonrpc": "2.0",
                            "id": msg["id"],
                            "error": {"code": -32603, "message": "boom"},
                        }), flush=True)
                """,
            )
            res = sbx_doctor.probe_mcp_server(
                {"source": "codex", "name": "err", "argv": [sys.executable, str(srv)], "env": {}, "path": str(srv)},
                timeout=3.0,
            )
            self.assertEqual(res.status, "FAIL")
            self.assertIn("initialize error", res.summary)


class CliAndSchemaTests(unittest.TestCase):
    def test_parse_only_groups(self) -> None:
        self.assertEqual(sbx_doctor.parse_only_groups(None), list(sbx_doctor.GROUPS))
        self.assertEqual(sbx_doctor.parse_only_groups(["shell,tools"]), ["shell", "tools"])
        self.assertEqual(sbx_doctor.parse_only_groups(["mcp", "shell,mcp"]), ["mcp", "shell"])
        with self.assertRaises(ValueError):
            sbx_doctor.parse_only_groups(["nonexistent"])

    def test_cli_json_schema_and_share_flag(self) -> None:
        fake_check = sbx_doctor.CheckResult(
            "shell",
            "test_check",
            "PASS",
            "email alice@example.com ip 10.0.0.5",
        )
        stdout_buf = io.StringIO()
        with mock.patch.dict(sbx_doctor.GROUP_RUNNERS, {"shell": lambda: [fake_check]}):
            with redirect_stdout(stdout_buf):
                rc = sbx_doctor.main(["--only", "shell", "--json", "--share"])
        self.assertEqual(rc, 0)
        data = json.loads(stdout_buf.getvalue())
        self.assertEqual(
            set(data.keys()),
            {"version", "timestamp", "redacted", "summary", "ok", "checks"},
        )
        self.assertTrue(data["redacted"])
        self.assertTrue(data["ok"])
        self.assertEqual(data["summary"], {"pass": 1, "warn": 0, "fail": 0, "skip": 0, "total": 1})
        self.assertNotIn("alice@example.com", data["checks"][0]["summary"])
        self.assertNotIn("10.0.0.5", data["checks"][0]["summary"])

    def test_cli_exit_code_on_fail_and_invalid_group(self) -> None:
        fail_check = sbx_doctor.CheckResult("shell", "broken", "FAIL", "boom")
        stdout_buf = io.StringIO()
        with mock.patch.dict(sbx_doctor.GROUP_RUNNERS, {"shell": lambda: [fail_check]}):
            with redirect_stdout(stdout_buf):
                rc = sbx_doctor.main(["--only", "shell"])
        self.assertEqual(rc, 1)
        self.assertIn("1 failed", stdout_buf.getvalue())

        err_buf = io.StringIO()
        with redirect_stderr(err_buf):
            rc = sbx_doctor.main(["--only", "bogus"])
        self.assertEqual(rc, 2)
        self.assertIn("Unknown check group", err_buf.getvalue())


if __name__ == "__main__":
    unittest.main()
