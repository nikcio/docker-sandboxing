#!/usr/bin/env python3
"""Unit tests for sbx-job."""

from __future__ import annotations

import http.server
import importlib.machinery
import importlib.util
import json
import os
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

SCRIPT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sbx-job")


def load_module():
    loader = importlib.machinery.SourceFileLoader("sbx_job", SCRIPT_PATH)
    spec = importlib.util.spec_from_loader("sbx_job", loader)
    assert spec is not None
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


sbx_job = load_module()


def free_port(host: str = "127.0.0.1") -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind((host, 0))
        return sock.getsockname()[1]


class MockPortsServer:
    def __init__(self, handler_fn):
        self.requests: list[tuple[str, bytes]] = []
        outer = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers.get("Content-Length", "0"))
                body = self.rfile.read(length)
                outer.requests.append((self.path, body))
                status, payload = handler_fn(self.path, body)
                encoded = json.dumps(payload).encode("utf-8") if not isinstance(payload, bytes) else payload
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(encoded)))
                self.end_headers()
                self.wfile.write(encoded)

            def log_message(self, format, *args):
                pass

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        self.url = f"http://127.0.0.1:{self.port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, exc_type, exc, tb):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)


class SbxJobUnitTests(unittest.TestCase):
    def test_validate_job_name(self):
        for valid in ("web", "api-1.0_dev", "A0"):
            self.assertEqual(sbx_job.validate_job_name(valid), valid)
        for invalid in ("", ".", "..", "a/b", "web server", "../x", "web$1"):
            with self.assertRaises(ValueError):
                sbx_job.validate_job_name(invalid)

    def test_parse_proc_net_listen_addrs_ipv4_and_ipv6(self):
        tcp4 = "\n".join(
            [
                "  sl  local_address rem_address   st tx_queue rx_queue tr tm->when retrnsmt   uid  timeout inode",
                "   0: 0100007F:1F90 00000000:0000 0A 00000000:00000000 00:00000000 00000000  1000        0 1",
                "   1: 00000000:1F91 00000000:0000 0A 00000000:00000000 00:00000000 00000000  1000        0 2",
                "   2: 0100007F:1F90 0100007F:9999 01 00000000:00000000 00:00000000 00000000  1000        0 3",
            ]
        )
        self.assertEqual(sbx_job.parse_proc_net_listen_addrs(tcp4, 8080, ipv6=False), ["127.0.0.1"])
        self.assertEqual(sbx_job.parse_proc_net_listen_addrs(tcp4, 8081, ipv6=False), ["0.0.0.0"])

        tcp6 = "\n".join(
            [
                "  sl  local_address                         remote_address                        st",
                "   0: 00000000000000000000000001000000:1F90 00000000000000000000000000000000:0000 0A",
                "   1: 00000000000000000000000000000000:1F91 00000000000000000000000000000000:0000 0A",
                "   2: 0000000000000000FFFF00000100007F:1F92 00000000000000000000000000000000:0000 0A",
                "   3: 0000000000000000FFFF000000000000:1F93 00000000000000000000000000000000:0000 0A",
            ]
        )
        self.assertEqual(sbx_job.parse_proc_net_listen_addrs(tcp6, 8080, ipv6=True), ["::1"])
        self.assertEqual(sbx_job.parse_proc_net_listen_addrs(tcp6, 8081, ipv6=True), ["::"])
        self.assertTrue(sbx_job.is_loopback_addr("::1"))
        self.assertFalse(sbx_job.is_loopback_addr("::"))
        self.assertTrue(sbx_job.is_loopback_addr(sbx_job.parse_proc_net_listen_addrs(tcp6, 8082, ipv6=True)[0]))
        self.assertFalse(sbx_job.is_loopback_addr(sbx_job.parse_proc_net_listen_addrs(tcp6, 8083, ipv6=True)[0]))

    def test_zombie_pid_reported_not_running(self):
        with mock.patch.object(sbx_job, "proc_stat", return_value=("Z", 12345)):
            self.assertFalse(sbx_job.is_pid_running(12345))
        with mock.patch.object(sbx_job, "proc_stat", return_value=("S", 12345)):
            self.assertTrue(sbx_job.is_pid_running(12345))

    def test_extract_published_endpoint_shapes(self):
        self.assertEqual(
            sbx_job.extract_published_endpoint(
                [{"sandbox_port": 3000, "host_ip": "127.0.0.1", "host_port": 41000}], 3000
            ),
            ("127.0.0.1", 41000),
        )
        self.assertEqual(
            sbx_job.extract_published_endpoint(
                {"host_ip": "127.0.0.1", "host_port": 41001}, 3000
            ),
            ("127.0.0.1", 41001),
        )
        self.assertEqual(sbx_job.format_url("::1", 41002), "http://[::1]:41002")

    def test_proc_stat_handles_parens_and_spaces_in_comm(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as tf:
            tf.write("42 (my (weird) proc) S 1 42 42 0 -1 0\n")
            tmp = tf.name
        open_real = open
        try:
            with mock.patch("builtins.open", side_effect=lambda p, *a, **kw: open_real(tmp, *a, **kw)):
                self.assertEqual(sbx_job.proc_stat(42), ("S", 42))
        finally:
            os.unlink(tmp)


class SbxJobCLITests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory(prefix="sbx-job-test-")
        self.jobs_dir = os.path.join(self.tmpdir.name, "jobs")

    def tearDown(self):
        self.run_cli("stop", "--all", "--timeout", "1", env_extra={})
        self.tmpdir.cleanup()

    def run_cli(self, *args: str, env_extra: dict[str, str | None] | None = None) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        env["SBX_JOBS_DIR"] = self.jobs_dir
        env.pop("HTTP_PROXY", None)
        env.pop("http_proxy", None)
        if env_extra:
            for k, v in env_extra.items():
                if v is None:
                    env.pop(k, None)
                else:
                    env[k] = v
        return subprocess.run(
            [sys.executable, SCRIPT_PATH, *args],
            env=env,
            capture_output=True,
            text=True,
            timeout=20,
        )

    def test_start_list_logs_publish_and_stop(self):
        port = free_port("0.0.0.0")
        with MockPortsServer(
            lambda path, body: (
                200,
                [{"sandbox_port": json.loads(body)[0]["sandbox_port"], "host_ip": "127.0.0.1", "host_port": 54321}],
            )
        ) as mock_api:
            res = self.run_cli(
                "start",
                "--name",
                "web",
                "--port",
                str(port),
                "--",
                sys.executable,
                "-u",
                "-c",
                f"import http.server, sys; print('booting', flush=True); "
                f"http.server.ThreadingHTTPServer(('0.0.0.0', {port}), http.server.SimpleHTTPRequestHandler).serve_forever()",
                env_extra={"HTTP_PROXY": mock_api.url},
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("http://127.0.0.1:54321", res.stdout)
            self.assertNotIn("loopback", res.stderr.lower())
            self.assertEqual(len(mock_api.requests), 1)
            self.assertEqual(mock_api.requests[0][0], "/_sbx/api/ports")
            self.assertEqual(json.loads(mock_api.requests[0][1]), [{"sandbox_port": port}])

            dup = self.run_cli("start", "--name", "web", "--", sys.executable, "-c", "import time; time.sleep(30)")
            self.assertNotEqual(dup.returncode, 0)
            self.assertIn("already running", dup.stderr)

            listed = self.run_cli("list", "--json")
            self.assertEqual(listed.returncode, 0, listed.stderr)
            jobs = json.loads(listed.stdout)
            self.assertEqual(len(jobs), 1)
            self.assertEqual(jobs[0]["status"], "running")
            self.assertEqual(jobs[0]["port"], port)
            self.assertEqual(jobs[0]["published_url"], "http://127.0.0.1:54321")

            logs = self.run_cli("logs", "web", "-n", "10")
            self.assertEqual(logs.returncode, 0, logs.stderr)
            self.assertIn("booting", logs.stdout)

        # Manual publish with object response shape updates job metadata.
        with MockPortsServer(lambda path, body: (200, {"host_ip": "127.0.0.1", "host_port": 54322})) as mock_obj:
            pub = self.run_cli("publish", "web", env_extra={"HTTP_PROXY": mock_obj.url})
            self.assertEqual(pub.returncode, 0, pub.stderr)
            self.assertEqual(pub.stdout.strip(), "http://127.0.0.1:54322")

            jobs = json.loads(self.run_cli("list", "--json").stdout)
            self.assertEqual(jobs[0]["published_url"], "http://127.0.0.1:54322")

            num_pub = self.run_cli("publish", "9090", env_extra={"HTTP_PROXY": mock_obj.url})
            self.assertEqual(num_pub.returncode, 0, num_pub.stderr)
            self.assertEqual(num_pub.stdout.strip(), "http://127.0.0.1:54322")
            self.assertEqual(json.loads(mock_obj.requests[-1][1]), [{"sandbox_port": 9090}])

        stopped = self.run_cli("stop", "web")
        self.assertEqual(stopped.returncode, 0, stopped.stderr)
        jobs = json.loads(self.run_cli("list", "--json").stdout)
        self.assertEqual(jobs[0]["status"], "exited")
        self.assertIsNone(jobs[0]["published_url"])

    def test_loopback_warning_and_graceful_publish_fallbacks(self):
        port1 = free_port("127.0.0.1")
        res_unset = self.run_cli(
            "start",
            "--name",
            "loop-unset",
            "--port",
            str(port1),
            "--",
            sys.executable,
            "-m",
            "http.server",
            str(port1),
            "--bind",
            "127.0.0.1",
        )
        self.assertEqual(res_unset.returncode, 0, res_unset.stderr)
        self.assertIn("loopback", res_unset.stderr.lower())
        self.assertIn("HTTP_PROXY is not set", res_unset.stderr)

        jobs = json.loads(self.run_cli("list", "--json").stdout)
        self.assertEqual(jobs[0]["status"], "running")
        self.assertIsNone(jobs[0]["published_url"])

        port2 = free_port("0.0.0.0")
        with MockPortsServer(lambda path, body: (404, {"error": "not found"})) as mock_404:
            res_404 = self.run_cli(
                "start",
                "--name",
                "srv-404",
                "--port",
                str(port2),
                "--",
                sys.executable,
                "-m",
                "http.server",
                str(port2),
                "--bind",
                "0.0.0.0",
                env_extra={"HTTP_PROXY": mock_404.url},
            )
            self.assertEqual(res_404.returncode, 0, res_404.stderr)
            self.assertIn("HTTP 404", res_404.stderr)

            pub_fail = self.run_cli("publish", "srv-404", env_extra={"HTTP_PROXY": mock_404.url})
            self.assertNotEqual(pub_fail.returncode, 0)

        by_name = {j["name"]: j for j in json.loads(self.run_cli("list", "--json").stdout)}
        self.assertEqual(by_name["srv-404"]["status"], "running")

    def test_early_exit_fails_fast_with_log_tail(self):
        port = free_port("127.0.0.1")
        started = time.monotonic()
        res = self.run_cli(
            "start",
            "--name",
            "boom",
            "--port",
            str(port),
            "--wait-port",
            "10",
            "--",
            sys.executable,
            "-c",
            "import sys; print('kaboom-reason', flush=True); sys.exit(7)",
        )
        elapsed = time.monotonic() - started
        self.assertNotEqual(res.returncode, 0)
        self.assertLess(elapsed, 5.0)
        self.assertIn("exited with code 7", res.stderr)
        self.assertIn("kaboom-reason", res.stderr)

    def test_stop_kills_spawned_child_process_group(self):
        child_pid_file = os.path.join(self.tmpdir.name, "child.pid")
        res = self.run_cli(
            "start",
            "--name",
            "pgid-test",
            "--",
            "sh",
            "-c",
            f"sleep 60 & echo $! > {child_pid_file}; wait",
        )
        self.assertEqual(res.returncode, 0, res.stderr)

        deadline = time.monotonic() + 5.0
        while not os.path.exists(child_pid_file) and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertTrue(os.path.exists(child_pid_file))
        with open(child_pid_file, "r", encoding="utf-8") as fh:
            child_pid = int(fh.read().strip())
        os.kill(child_pid, 0)

        stop_res = self.run_cli("stop", "pgid-test", "--timeout", "2")
        self.assertEqual(stop_res.returncode, 0, stop_res.stderr)
        self.assertFalse(sbx_job.is_pid_running(child_pid))

    def test_auto_generated_name(self):
        res = self.run_cli("start", "--", sys.executable, "-c", "import time; time.sleep(30)")
        self.assertEqual(res.returncode, 0, res.stderr)
        jobs = json.loads(self.run_cli("list", "--json").stdout)
        self.assertEqual(len(jobs), 1)
        self.assertRegex(jobs[0]["name"], sbx_job.JOB_NAME_RE)
        self.assertEqual(jobs[0]["status"], "running")

    def test_logs_follow_handles_sigint_cleanly(self):
        res = self.run_cli("start", "--name", "logger", "--", sys.executable, "-u", "-c", "import time; print('line1', flush=True); time.sleep(30)")
        self.assertEqual(res.returncode, 0, res.stderr)
        env = os.environ.copy()
        env["SBX_JOBS_DIR"] = self.jobs_dir
        proc = subprocess.Popen(
            [sys.executable, SCRIPT_PATH, "logs", "logger", "-f"],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        time.sleep(0.4)
        proc.send_signal(signal.SIGINT)
        out, err = proc.communicate(timeout=5)
        self.assertEqual(proc.returncode, 0, err)
        self.assertIn("line1", out)


if __name__ == "__main__":
    unittest.main()
