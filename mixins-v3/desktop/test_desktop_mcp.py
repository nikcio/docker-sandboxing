#!/usr/bin/env python3
"""Unit tests for the desktop mixin helpers (no X11 display required)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import desktop_ctl  # noqa: E402
import desktop_mcp  # noqa: E402


class FakeResponse:
    def __init__(self, status: int, body: str) -> None:
        self.status = status
        self._body = body.encode("utf-8")

    def read(self) -> bytes:
        return self._body


class FakeConn:
    def __init__(self, response: FakeResponse) -> None:
        self.response = response
        self.requests: list[tuple[str, str, bytes, dict[str, str]]] = []
        self.closed = False

    def request(self, method: str, path: str, body: bytes = b"", headers: dict[str, str] | None = None) -> None:
        self.requests.append((method, path, body, headers or {}))

    def getresponse(self) -> FakeResponse:
        return self.response

    def close(self) -> None:
        self.closed = True


class DesktopMcpTests(unittest.TestCase):
    def test_initialize_and_ping_and_tools_list(self) -> None:
        init = desktop_mcp.handle_request(
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}}
        )
        assert init is not None
        self.assertEqual(init["result"]["protocolVersion"], "2025-03-26")
        self.assertEqual(init["result"]["serverInfo"]["name"], "sbx-desktop")

        notif = desktop_mcp.handle_request({"jsonrpc": "2.0", "method": "notifications/initialized"})
        self.assertIsNone(notif)

        ping = desktop_mcp.handle_request({"jsonrpc": "2.0", "id": 2, "method": "ping"})
        assert ping is not None
        self.assertEqual(ping["result"], {})

        tools_resp = desktop_mcp.handle_request({"jsonrpc": "2.0", "id": 3, "method": "tools/list"})
        assert tools_resp is not None
        names = {t["name"] for t in tools_resp["result"]["tools"]}
        expected = {
            "screen_info",
            "screenshot",
            "click",
            "double_click",
            "right_click",
            "move",
            "drag",
            "scroll",
            "type_text",
            "key",
            "windows",
            "open_url",
            "launch",
            "wait",
        }
        self.assertEqual(names, expected)

    def test_unknown_tool_and_method(self) -> None:
        bad_tool = desktop_mcp.handle_request(
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "nope", "arguments": {}}}
        )
        assert bad_tool is not None
        self.assertEqual(bad_tool["error"]["code"], -32602)

        bad_method = desktop_mcp.handle_request({"jsonrpc": "2.0", "id": 5, "method": "unknown/method"})
        assert bad_method is not None
        self.assertEqual(bad_method["error"]["code"], -32601)

    def test_without_alt_f_keys_and_keypad(self) -> None:
        pke = "\n".join(
            [
                "keycode  71 = F5 F5 F5 F5",
                "keycode 104 = KP_Enter NoSymbol KP_Enter",
            ]
        )
        f5 = desktop_mcp.without_alt("F5", pke)
        self.assertTrue(f5["clear_alt"])
        self.assertEqual(f5["keycode"], 71)
        self.assertEqual(f5["key"], "F5")

        kp = desktop_mcp.without_alt("KP_Enter", pke)
        self.assertTrue(kp["clear_alt"])
        self.assertEqual(kp["keycode"], 104)

        alt_f4 = desktop_mcp.without_alt("alt+F4", pke)
        self.assertFalse(alt_f4["clear_alt"])
        self.assertEqual(alt_f4["combo"], "alt+F4")

        plain = desktop_mcp.without_alt("ctrl+c", pke)
        self.assertFalse(plain["clear_alt"])
        self.assertEqual(plain["combo"], "ctrl+c")

    def test_unicode_segmentation_and_spare_keycode(self) -> None:
        segs = desktop_mcp.segment_text("hi café\n\t!")
        self.assertEqual(
            segs,
            [("ascii", "hi caf"), ("unicode", "é"), ("newline", "\n"), ("tab", "\t"), ("ascii", "!")],
        )
        self.assertEqual(desktop_mcp.unicode_keysym("é"), "U00E9")

        pke_existing = "keycode 240 = NoSymbol NoSymbol 0x10005342\nkeycode 241 =\n"
        self.assertEqual(desktop_mcp.find_spare_keycode(pke_existing), 240)

        pke_fresh = "keycode 200 = NoSymbol\nkeycode 245 =\n"
        self.assertEqual(desktop_mcp.find_spare_keycode(pke_fresh), 245)

    def test_parsers(self) -> None:
        self.assertEqual(
            desktop_mcp.parse_client_list("_NET_CLIENT_LIST(WINDOW): window id # 0x1200003, 0x1400007"),
            ["0x1200003", "0x1400007"],
        )
        self.assertEqual(
            desktop_mcp.parse_client_list("_NET_CLIENT_LIST(WINDOW): window id # = 0x1200003, 0x1400007"),
            ["0x1200003", "0x1400007"],
        )
        self.assertEqual(
            desktop_mcp.parse_client_list("_NET_CLIENT_LIST:  not found."),
            [],
        )
        props = desktop_mcp.parse_xprop_window(
            '_NET_WM_NAME(UTF8_STRING) = "My Window"\nWM_CLASS(STRING) = "app", "App"\n_NET_WM_PID(CARDINAL) = 4242\n'
        )
        self.assertEqual(props, {"title": "My Window", "wm_class": ["app", "App"], "pid": 4242})
        geo = desktop_mcp.parse_xwininfo_geometry(
            "  Absolute upper-left X:  10\n  Absolute upper-left Y:  20\n  Width: 800\n  Height: 600\n  Map State: IsViewable\n"
        )
        self.assertEqual(geo, {"x": 10, "y": 20, "width": 800, "height": 600, "map_state": "IsViewable"})

    def test_rfb_des_roundtrip_and_passwd_decrypt(self) -> None:
        challenge = bytes(range(16))
        ct = desktop_ctl.rfb_des_crypt(b"secret", challenge, encrypt=True)
        self.assertNotEqual(ct, challenge)
        pt = desktop_ctl.rfb_des_crypt(b"secret", ct, encrypt=False)
        self.assertEqual(pt, challenge)

        # Standard VNC fixed key bit-reversal check.
        self.assertEqual(
            desktop_ctl._bit_reverse_bytes(desktop_ctl._VNC_PASSWD_KEY),
            bytes.fromhex("e84ad660c4721ae0"),
        )
        enc_pw = desktop_ctl.rfb_des_crypt(desktop_ctl._VNC_PASSWD_KEY, b"hunter2\x00", encrypt=True)
        self.assertEqual(desktop_ctl.decrypt_vnc_passwd(enc_pw), b"hunter2")

    def test_build_publish_request_and_publish_state(self) -> None:
        host, port, path, body = desktop_ctl.build_publish_request("http://172.17.0.1:3128/", 6080, "sbx-desktop-novnc")
        self.assertEqual((host, port, path), ("172.17.0.1", 3128, "/_sbx/api/ports"))
        self.assertEqual(
            json.loads(body.decode("utf-8")),
            {"containerPort": 6080, "protocol": "tcp", "name": "sbx-desktop-novnc"},
        )

        with tempfile.TemporaryDirectory() as td:
            cfg = desktop_ctl.DesktopConfig(
                display=":99",
                resolution="1440x900",
                vnc_port=5999,
                novnc_port=6080,
                enable_novnc=True,
                state_dir=Path(td),
            )
            fake = FakeConn(FakeResponse(200, json.dumps({"hostPort": 45123})))
            entry = desktop_ctl.publish_port(
                target="novnc",
                proxy_url="http://127.0.0.1:9999",
                cfg=cfg,
                conn_factory=lambda h, p: fake,
            )
            self.assertTrue(fake.closed)
            self.assertEqual(entry["url"], "http://127.0.0.1:45123/vnc.html?autoconnect=1&resize=scale")
            self.assertEqual(fake.requests[0][0], "POST")
            self.assertEqual(fake.requests[0][1], "/_sbx/api/ports")
            status = desktop_ctl.get_status(cfg)
            self.assertEqual(status["novnc_url"], entry["url"])

            fake_list = FakeConn(
                FakeResponse(
                    200,
                    json.dumps(
                        [
                            {"containerPort": 3000, "hostPort": 40000},
                            {"containerPort": 5999, "hostPort": 45999},
                        ]
                    ),
                )
            )
            with mock.patch.dict("os.environ", {"http_proxy": "http://127.0.0.1:8888"}, clear=True):
                vnc_entry = desktop_ctl.publish_port(
                    target="vnc",
                    cfg=cfg,
                    conn_factory=lambda h, p: fake_list,
                )
            self.assertEqual(vnc_entry["host_port"], 45999)
            self.assertEqual(vnc_entry["url"], "vnc://127.0.0.1:45999")

    def test_register_mcp_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)
            (home / ".claude").mkdir()
            (home / ".codex").mkdir()
            (home / ".codex" / "config.toml").write_text(
                'model = "gpt-5"\n\n[mcp_servers.other]\ncommand = "/bin/other"\n',
                encoding="utf-8",
            )
            (home / ".claude.json").write_text(
                json.dumps({"mcpServers": {"other": {"command": "/bin/other"}}}),
                encoding="utf-8",
            )
            first = desktop_ctl.register_mcp(home=home, xdg_config_home=str(home / ".config"), which=lambda _: None)
            self.assertEqual(first, {"opencode": True, "claude": True, "codex": True})

            oc_data = json.loads((home / ".config" / "opencode" / "opencode.json").read_text(encoding="utf-8"))
            self.assertEqual(
                oc_data["mcp"]["servers"]["desktop"],
                {"type": "local", "command": ["/usr/local/bin/sbx-desktop-mcp"]},
            )
            claude_data = json.loads((home / ".claude.json").read_text(encoding="utf-8"))
            self.assertEqual(claude_data["mcpServers"]["other"], {"command": "/bin/other"})
            self.assertEqual(
                claude_data["mcpServers"]["desktop"],
                {"type": "stdio", "command": "/usr/local/bin/sbx-desktop-mcp", "args": []},
            )
            codex_text = (home / ".codex" / "config.toml").read_text(encoding="utf-8")
            self.assertIn('[mcp_servers.other]\ncommand = "/bin/other"', codex_text)
            self.assertIn('[mcp_servers.desktop]\ncommand = "/usr/local/bin/sbx-desktop-mcp"', codex_text)

            second = desktop_ctl.register_mcp(home=home, xdg_config_home=str(home / ".config"), which=lambda _: None)
            self.assertEqual(second, {"opencode": False, "claude": False, "codex": False})

    def test_register_mcp_skips_absent_claude_and_codex(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)
            res = desktop_ctl.register_mcp(home=home, xdg_config_home=str(home / ".config"), which=lambda _: None)
            self.assertEqual(res, {"opencode": True})
            self.assertFalse((home / ".claude.json").exists())
            self.assertFalse((home / ".codex" / "config.toml").exists())

    def test_open_url_rejects_bad_scheme(self) -> None:
        res = desktop_mcp._tool_open_url({"url": "javascript:alert(1)"})
        self.assertTrue(res["isError"])

    def test_wait_tool(self) -> None:
        with mock.patch("desktop_mcp.time.sleep") as sleep_mock:
            res = desktop_mcp._tool_wait({"seconds": 0.25})
        sleep_mock.assert_called_once_with(0.25)
        self.assertFalse(res["isError"])


if __name__ == "__main__":
    unittest.main()
