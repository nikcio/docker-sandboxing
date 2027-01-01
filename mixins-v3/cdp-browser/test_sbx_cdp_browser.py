"""Unit and lifecycle tests for sbx-cdp-browser (Python stdlib only)."""

from __future__ import annotations

import contextlib
import importlib.machinery
import importlib.util
import io
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

SCRIPT_PATH = Path(__file__).with_name("sbx-cdp-browser")


def _load_module():
    loader = importlib.machinery.SourceFileLoader("sbx_cdp_browser", str(SCRIPT_PATH))
    spec = importlib.util.spec_from_loader("sbx_cdp_browser", loader)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    loader.exec_module(module)
    return module


cdp = _load_module()


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _make_executable(path: Path, body: str = "#!/bin/sh\nexit 0\n") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    path.chmod(0o755)
    return path


class _VersionServer:
    def __init__(self, payload: bytes, status: int = 200):
        self.payload = payload
        self.status = status
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                if self.path == "/json/version":
                    self.send_response(outer.status)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(outer.payload)
                else:
                    self.send_response(404)
                    self.end_headers()

            def log_message(self, format, *args):  # noqa: A002
                return

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = int(self.server.server_address[1])
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, exc_type, exc, tb):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)


class TestPortAndCommand(unittest.TestCase):
    def test_port_resolution(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(cdp._resolve_port(None), 9222)
        with mock.patch.dict(os.environ, {"SBX_CDP_PORT": "9333"}, clear=True):
            self.assertEqual(cdp._resolve_port(None), 9333)
            self.assertEqual(cdp._resolve_port(9444), 9444)
        for bad in (0, -1, 65536):
            with self.assertRaises(cdp.CdpBrowserError):
                cdp._resolve_port(bad)
        with mock.patch.dict(os.environ, {"SBX_CDP_PORT": "nope"}, clear=True):
            with self.assertRaises(cdp.CdpBrowserError):
                cdp._resolve_port(None)

    def test_build_launch_command_flags(self):
        profile = Path("/home/agent/.cache/cdp-browser/profile")

        headless_full = cdp.build_launch_command(
            "/opt/ms-playwright/chromium-1200/chrome-linux/chrome",
            "chromium",
            9222,
            profile,
        )
        self.assertIn("--user-data-dir=/home/agent/.cache/cdp-browser/profile", headless_full)
        self.assertIn("--remote-debugging-address=127.0.0.1", headless_full)
        self.assertIn("--remote-debugging-port=9222", headless_full)
        self.assertIn("--no-first-run", headless_full)
        self.assertIn("--no-default-browser-check", headless_full)
        self.assertIn("--password-store=basic", headless_full)
        self.assertIn("--disable-background-networking", headless_full)
        self.assertIn("--headless=new", headless_full)
        self.assertNotIn("--no-sandbox", headless_full)

        headed_full = cdp.build_launch_command(
            "/usr/bin/chromium",
            "chromium",
            9223,
            profile,
            headed=True,
            no_sandbox=True,
        )
        self.assertNotIn("--headless=new", headed_full)
        self.assertIn("--no-sandbox", headed_full)

        shell_cmd = cdp.build_launch_command(
            "/opt/ms-playwright/chromium_headless_shell-1200/chrome-headless-shell-linux64/chrome-headless-shell",
            "chrome-headless-shell",
            9222,
            profile,
        )
        self.assertNotIn("--headless=new", shell_cmd)
        self.assertNotIn("--no-sandbox", shell_cmd)


class TestBrowserDiscovery(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.pw = self.root / "pw"
        self.home = self.root / "home"
        self.bindir = self.root / "bin"
        self.pw.mkdir()
        self.home.mkdir()
        self.bindir.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def _env(self, pw_path: str | None = None, path_dir: Path | None = None):
        env = {
            "HOME": str(self.home),
            "PATH": str(path_dir or self.bindir),
        }
        if pw_path is not None:
            env["PLAYWRIGHT_BROWSERS_PATH"] = pw_path
        return env

    def test_prefers_newest_playwright_full_chromium(self):
        _make_executable(self.pw / "chromium-999" / "chrome-linux" / "chrome")
        newest = _make_executable(self.pw / "chromium-1208" / "chrome-linux64" / "chrome")
        _make_executable(
            self.pw / "chromium_headless_shell-1300" / "chrome-headless-shell-linux64" / "chrome-headless-shell"
        )
        _make_executable(self.bindir / "chromium")
        with mock.patch.dict(os.environ, self._env(str(self.pw)), clear=True):
            binary, kind = cdp.locate_browser()
        self.assertEqual((binary, kind), (str(newest), "chromium"))

    def test_falls_back_to_system_chromium_before_headless_shell(self):
        sys_bin = _make_executable(self.bindir / "google-chrome-stable")
        _make_executable(
            self.pw / "chromium_headless_shell-1300" / "chrome-headless-shell-linux64" / "chrome-headless-shell"
        )
        with mock.patch.dict(os.environ, self._env(str(self.pw)), clear=True):
            binary, kind = cdp.locate_browser()
        self.assertEqual((binary, kind), (str(sys_bin), "chromium"))

    def test_falls_back_to_headless_shell_variants(self):
        direct = _make_executable(self.pw / "chromium_headless_shell-1200" / "chrome-headless-shell")
        with mock.patch.dict(os.environ, self._env(str(self.pw)), clear=True):
            binary, kind = cdp.locate_browser()
        self.assertEqual((binary, kind), (str(direct), "chrome-headless-shell"))

    def test_uses_home_cache_ms_playwright(self):
        cached = _make_executable(
            self.home / ".cache" / "ms-playwright" / "chromium-1150" / "chrome-linux" / "chrome"
        )
        with mock.patch.dict(os.environ, self._env(str(self.pw)), clear=True):
            binary, kind = cdp.locate_browser()
        self.assertEqual((binary, kind), (str(cached), "chromium"))

    def test_headed_rejects_headless_shell_only(self):
        _make_executable(
            self.pw / "chromium_headless_shell-1200" / "chrome-headless-shell-linux64" / "chrome-headless-shell"
        )
        with mock.patch.dict(os.environ, self._env(str(self.pw)), clear=True):
            with self.assertRaisesRegex(cdp.CdpBrowserError, "headed mode requires full Chromium"):
                cdp.locate_browser(headed=True)

    def test_headed_requires_display(self):
        with mock.patch.dict(os.environ, self._env(str(self.pw)), clear=True):
            with self.assertRaisesRegex(cdp.CdpBrowserError, "DISPLAY is unset"):
                cdp.cmd_start(_free_port(), headed=True)

    def test_missing_browser_errors_loudly(self):
        with mock.patch.dict(os.environ, self._env(str(self.pw)), clear=True):
            with self.assertRaisesRegex(cdp.CdpBrowserError, "no Chromium or chrome-headless-shell"):
                cdp.locate_browser()


class TestProbeCdp(unittest.TestCase):
    def test_probe_bypasses_proxy_env(self):
        payload = json.dumps(
            {
                "Browser": "HeadlessChrome/130.0",
                "webSocketDebuggerUrl": "ws://127.0.0.1:9222/devtools/browser/abc",
            }
        ).encode("utf-8")
        with _VersionServer(payload) as srv:
            with mock.patch.dict(
                os.environ,
                {"HTTP_PROXY": "http://127.0.0.1:1", "http_proxy": "http://127.0.0.1:1"},
                clear=True,
            ):
                data = cdp.probe_cdp(srv.port)
        assert data is not None
        self.assertEqual(data["webSocketDebuggerUrl"], "ws://127.0.0.1:9222/devtools/browser/abc")

    def test_probe_rejects_invalid_responses(self):
        for status, body in (
            (500, b'{"webSocketDebuggerUrl":"ws://127.0.0.1:1/x"}'),
            (200, b"not-json"),
            (200, b'{"Browser":"X"}'),
            (200, b'{"webSocketDebuggerUrl":"http://not-ws"}'),
        ):
            with _VersionServer(body, status=status) as srv:
                self.assertIsNone(cdp.probe_cdp(srv.port))


FAKE_BROWSER_SCRIPT = r"""#!/usr/bin/env python3
import json
import os
import signal
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

port = 0
profile = ""
for arg in sys.argv[1:]:
    if arg.startswith("--remote-debugging-port="):
        port = int(arg.split("=", 1)[1])
    elif arg.startswith("--user-data-dir="):
        profile = arg.split("=", 1)[1]

mode = os.environ.get("FAKE_BROWSER_MODE", "normal")
if mode == "crash":
    print("fatal startup failure", file=sys.stderr, flush=True)
    sys.exit(42)

sentinel = os.path.join(profile, "clean-shutdown")
if mode == "ignore-term":
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
else:
    def _handle_term(signum, frame):
        with open(sentinel, "w", encoding="utf-8") as fh:
            fh.write("sigterm\n")
        os._exit(0)
    signal.signal(signal.SIGTERM, _handle_term)

os.makedirs(profile, exist_ok=True)
with open(os.path.join(profile, "profile-marker"), "w", encoding="utf-8") as fh:
    fh.write(f"pid={os.getpid()}\n")

ws_url = f"ws://127.0.0.1:{port}/devtools/browser/fake-{os.getpid()}"
body = json.dumps({"Browser": "FakeChromium/1.0", "webSocketDebuggerUrl": ws_url}).encode("utf-8")

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/json/version":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self.end_headers()
    def log_message(self, format, *args):
        return

srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
srv.serve_forever()
"""


class TestLifecycle(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.profile = self.root / "profile"
        self.state = self.root / "state"
        self.pw = self.root / "pw"
        self.home = self.root / "home"
        self.bindir = self.root / "bin"
        self.pw.mkdir()
        self.home.mkdir()
        self.bindir.mkdir()
        self.fake_bin = _make_executable(
            self.pw / "chromium-1200" / "chrome-linux" / "chrome",
            FAKE_BROWSER_SCRIPT,
        )
        self.port = _free_port()

    def tearDown(self):
        pidfile = self.state / f"browser-{self.port}.json"
        if pidfile.exists():
            meta = cdp._read_metadata(pidfile)
            if meta and isinstance(meta.get("pgid"), int):
                cdp._terminate_pgid(meta["pgid"], timeout=0.5)
        self.tmp.cleanup()

    def _env(self, **extra: str) -> dict[str, str]:
        env = {
            "HOME": str(self.home),
            "PATH": f"{self.bindir}:{os.environ.get('PATH', '/usr/bin:/bin')}",
            "PLAYWRIGHT_BROWSERS_PATH": str(self.pw),
            "SBX_CDP_PROFILE_DIR": str(self.profile),
            "SBX_CDP_STATE_DIR": str(self.state),
        }
        env.update(extra)
        return env

    def _run_main(self, argv: list[str], **extra_env: str) -> tuple[int, str, str]:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with mock.patch.dict(os.environ, self._env(**extra_env), clear=True):
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                try:
                    rc = cdp.main(argv)
                except cdp.CdpBrowserError as exc:
                    rc = 1
                    stderr.write(f"sbx-cdp-browser: {exc}\n")
        return rc, stdout.getvalue().strip(), stderr.getvalue().strip()

    def test_start_idempotent_status_ws_restart_stop(self):
        rc, out, _ = self._run_main(["status", "--port", str(self.port), "--json"])
        self.assertEqual(rc, 1)
        self.assertFalse(json.loads(out)["running"])

        rc, _, _ = self._run_main(["ws-url", "--port", str(self.port)])
        self.assertEqual(rc, 1)

        rc, ws1, err = self._run_main(["start", "--port", str(self.port)])
        self.assertEqual(rc, 0, err)
        self.assertTrue(ws1.startswith(f"ws://127.0.0.1:{self.port}/devtools/browser/"))

        rc, status_raw, _ = self._run_main(["status", "--port", str(self.port), "--json"])
        self.assertEqual(rc, 0)
        status1 = json.loads(status_raw)
        self.assertTrue(status1["running"])
        self.assertTrue(status1["managed"])
        self.assertEqual(status1["kind"], "chromium")
        self.assertEqual(status1["ws_url"], ws1)
        pid1 = status1["pid"]

        rc, ws2, _ = self._run_main(["start", "--port", str(self.port)])
        self.assertEqual(rc, 0)
        self.assertEqual(ws2, ws1)
        pidfile = self.state / f"browser-{self.port}.json"
        self.assertEqual(json.loads(pidfile.read_text(encoding="utf-8"))["pid"], pid1)

        rc, ws_only, _ = self._run_main(["ws-url", "--port", str(self.port)])
        self.assertEqual(rc, 0)
        self.assertEqual(ws_only, ws1)

        rc, ws3, err = self._run_main(["restart", "--port", str(self.port)])
        self.assertEqual(rc, 0, err)
        self.assertNotEqual(ws3, ws1)
        self.assertTrue((self.profile / "clean-shutdown").exists())
        (self.profile / "clean-shutdown").unlink()

        rc, _, err = self._run_main(["stop", "--port", str(self.port)])
        self.assertEqual(rc, 0, err)
        self.assertTrue((self.profile / "clean-shutdown").exists())
        self.assertFalse(pidfile.exists())

        rc, _, err = self._run_main(["stop", "--port", str(self.port)])
        self.assertEqual(rc, 0, err)

    def test_stop_escalates_to_sigkill_when_sigterm_ignored(self):
        rc, _, err = self._run_main(
            ["start", "--port", str(self.port)],
            FAKE_BROWSER_MODE="ignore-term",
        )
        self.assertEqual(rc, 0, err)
        started = time.monotonic()
        rc, _, err = self._run_main(["stop", "--port", str(self.port), "--timeout", "0.3"])
        elapsed = time.monotonic() - started
        self.assertEqual(rc, 0, err)
        self.assertGreaterEqual(elapsed, 0.25)
        self.assertFalse((self.state / f"browser-{self.port}.json").exists())
        self.assertIsNone(cdp.probe_cdp(self.port))

    def test_start_fails_fast_with_log_tail_on_early_exit(self):
        rc, _, err = self._run_main(
            ["start", "--port", str(self.port)],
            FAKE_BROWSER_MODE="crash",
        )
        self.assertEqual(rc, 1)
        self.assertIn("exited early with code 42", err)
        self.assertIn("fatal startup failure", err)
        self.assertFalse((self.state / f"browser-{self.port}.json").exists())

    def test_stop_refuses_unmanaged_listener(self):
        payload = json.dumps(
            {"webSocketDebuggerUrl": f"ws://127.0.0.1:{self.port}/devtools/browser/unmanaged"}
        ).encode("utf-8")
        with _VersionServer(payload) as srv:
            rc, _, err = self._run_main(["stop", "--port", str(srv.port)])
        self.assertEqual(rc, 1)
        self.assertIn("no pidfile exists", err)

    def test_stop_refuses_mismatched_pid_group(self):
        sleeper = subprocess.Popen(
            [sys.executable, "-c", "import time; time.sleep(30)"],
            start_new_session=True,
        )
        try:
            pgid = os.getpgid(sleeper.pid)
            self.state.mkdir(parents=True, exist_ok=True)
            pidfile = self.state / f"browser-{self.port}.json"
            cdp._write_metadata(
                pidfile,
                {
                    "pid": sleeper.pid,
                    "pgid": pgid,
                    "port": self.port,
                    "binary": "/opt/ms-playwright/chromium-1200/chrome-linux/chrome",
                    "profile_dir": str(self.profile),
                },
            )
            rc, _, err = self._run_main(["stop", "--port", str(self.port)])
            self.assertEqual(rc, 1)
            self.assertIn("no longer matches metadata", err)
            self.assertIsNone(sleeper.poll())
        finally:
            os.killpg(os.getpgid(sleeper.pid), signal.SIGKILL)
            sleeper.wait(timeout=2)


if __name__ == "__main__":
    unittest.main()
