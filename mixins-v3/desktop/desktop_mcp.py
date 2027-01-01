#!/usr/bin/env python3
"""Zero-dependency stdio JSON-RPC 2.0 MCP server for the virtual X11 desktop."""

from __future__ import annotations

import base64
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import desktop_ctl  # noqa: E402

VENDOR_MARK_HEX = "0x10005342"
VENDOR_MARK_INT = 0x10005342
SUPPORTED_PROTOCOL_VERSIONS = ("2025-03-26", "2024-11-05")
_KEY_MAP = {
    "ctrl": "ctrl",
    "control": "ctrl",
    "alt": "alt",
    "meta": "alt",
    "shift": "shift",
    "super": "super",
    "win": "super",
    "enter": "Return",
    "return": "Return",
    "esc": "Escape",
    "escape": "Escape",
    "tab": "Tab",
    "space": "space",
    "backspace": "BackSpace",
    "delete": "Delete",
    "del": "Delete",
    "up": "Up",
    "down": "Down",
    "left": "Left",
    "right": "Right",
    "home": "Home",
    "end": "End",
    "pageup": "Prior",
    "pagedown": "Next",
}
_MODIFIER_KEYS = {"ctrl", "alt", "shift", "super"}
_F_OR_KP_RE = re.compile(r"^(F([1-9]|[12][0-9]|3[0-5])|KP_.+)$")
_BUTTON_MAP = {"left": 1, "middle": 2, "right": 3}
_SCROLL_MAP = {"up": 4, "down": 5, "left": 6, "right": 7}


def _desktop_env(display: str) -> dict[str, str]:
    env = os.environ.copy()
    env["DISPLAY"] = display
    env["XDG_SESSION_TYPE"] = "x11"
    return env


def _ensure_desktop() -> dict[str, Any]:
    return desktop_ctl.start_desktop()


def _run(cmd: list[str], display: str, timeout: float = 15.0) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        env=_desktop_env(display),
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def _wait_button_release(display: str, timeout: float = 2.0) -> None:
    wait_script = SCRIPT_DIR / "wait_button.py"
    if not wait_script.is_file():
        return
    subprocess.run(
        [sys.executable, str(wait_script), str(timeout)],
        env=_desktop_env(display),
        capture_output=True,
        text=True,
        timeout=timeout + 2.0,
        check=False,
    )


def _parse_button(value: Any) -> int:
    if isinstance(value, int):
        if 1 <= value <= 7:
            return value
        raise ValueError(f"button must be 1..7, got {value}")
    if isinstance(value, str):
        key = value.strip().lower()
        if key in _BUTTON_MAP:
            return _BUTTON_MAP[key]
        if key.isdigit() and 1 <= int(key) <= 7:
            return int(key)
    raise ValueError(f"invalid button: {value!r}")


def find_spare_keycode(pke_output: str) -> int | None:
    """Find a previously tagged vendor-mark keycode or an unused high keycode."""
    unused: list[int] = []
    for raw_line in pke_output.splitlines():
        m = re.match(r"^\s*keycode\s+(\d+)\s*=\s*(.*)$", raw_line)
        if not m:
            continue
        code = int(m.group(1))
        rest = m.group(2).strip()
        tokens = rest.split()
        for tok in tokens:
            if tok.lower() == VENDOR_MARK_HEX.lower():
                return code
        if not tokens or all(tok == "NoSymbol" for tok in tokens):
            if 150 <= code <= 247:
                unused.append(code)
    if unused:
        return unused[-1]
    return None


def unicode_keysym(ch: str) -> str:
    """Format a single Unicode character as an X11 keysym name (UXXXX)."""
    if len(ch) != 1:
        raise ValueError("expected a single character")
    return f"U{ord(ch):04X}"


def segment_text(text: str) -> list[tuple[str, str]]:
    """Split text into ('ascii'|'newline'|'tab'|'unicode', value) chunks."""
    segments: list[tuple[str, str]] = []
    ascii_buf: list[str] = []

    def _flush() -> None:
        if ascii_buf:
            segments.append(("ascii", "".join(ascii_buf)))
            ascii_buf.clear()

    for ch in text:
        if ch == "\n":
            _flush()
            segments.append(("newline", "\n"))
        elif ch == "\t":
            _flush()
            segments.append(("tab", "\t"))
        elif ch == "\r":
            continue
        elif 32 <= ord(ch) <= 126:
            ascii_buf.append(ch)
        else:
            _flush()
            segments.append(("unicode", ch))
    _flush()
    return segments


def normalize_key_combo(combo: str) -> list[str]:
    parts = [p.strip() for p in combo.split("+") if p.strip()]
    normalized: list[str] = []
    for part in parts:
        lower = part.lower()
        normalized.append(_KEY_MAP.get(lower, part))
    return normalized


def without_alt(combo: str, pke_output: str = "") -> dict[str, Any]:
    """Prepare a key combo so bare F-keys and keypad keys never pick up Alt.

    Under TigerVNC/Openbox, xdotool can synthesize an Alt level for keysyms
    mapped on secondary modifier columns. For bare F-keys and KP_* keys this
    returns clear_alt=True and resolves the primary keycode when present.
    """
    parts = normalize_key_combo(combo)
    if not parts:
        raise ValueError("empty key combo")
    mods = [p for p in parts[:-1] if p.lower() in _MODIFIER_KEYS]
    key = parts[-1]
    explicit_alt = any(m.lower() == "alt" for m in mods)
    is_special = bool(_F_OR_KP_RE.match(key))
    needs_guard = is_special and not explicit_alt

    keycode: int | None = None
    if needs_guard and pke_output:
        for line in pke_output.splitlines():
            m = re.match(r"^\s*keycode\s+(\d+)\s*=\s*(.*)$", line)
            if not m:
                continue
            tokens = m.group(2).split()
            if tokens and tokens[0] == key:
                keycode = int(m.group(1))
                break

    return {
        "combo": "+".join(parts),
        "modifiers": mods,
        "key": key,
        "clear_alt": needs_guard,
        "keycode": keycode,
    }


def parse_client_list(xprop_root: str) -> list[str]:
    for line in xprop_root.splitlines():
        if line.startswith("_NET_CLIENT_LIST("):
            return re.findall(r"0x[0-9a-fA-F]+", line)
    return []


def parse_xprop_window(output: str) -> dict[str, Any]:
    info: dict[str, Any] = {}
    for line in output.splitlines():
        if line.startswith("_NET_WM_NAME(") or (line.startswith("WM_NAME(") and "title" not in info):
            m = re.search(r'=\s*"(.*)"\s*$', line)
            if m:
                info["title"] = m.group(1)
        elif line.startswith("WM_CLASS("):
            classes = re.findall(r'"([^"]*)"', line)
            if classes:
                info["wm_class"] = classes
        elif line.startswith("_NET_WM_PID("):
            m = re.search(r"=\s*(\d+)", line)
            if m:
                info["pid"] = int(m.group(1))
    return info


def parse_xwininfo_geometry(output: str) -> dict[str, Any]:
    geo: dict[str, Any] = {}
    patterns = (
        ("x", r"Absolute upper-left X:\s*(-?\d+)"),
        ("y", r"Absolute upper-left Y:\s*(-?\d+)"),
        ("width", r"Width:\s*(\d+)"),
        ("height", r"Height:\s*(\d+)"),
    )
    for key, pat in patterns:
        m = re.search(pat, output)
        if m:
            geo[key] = int(m.group(1))
    m_state = re.search(r"Map State:\s*(\S+)", output)
    if m_state:
        geo["map_state"] = m_state.group(1)
    return geo


def detect_browser() -> str | None:
    for candidate in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        found = shutil.which(candidate)
        if found:
            return found
    for pattern in ("/opt/ms-playwright/chromium-*/chrome-linux*/chrome",):
        matches = sorted(glob.glob(pattern))
        for match in matches:
            if os.access(match, os.X_OK):
                return match
    return None


def _log_file(prefix: str) -> Path:
    cfg = desktop_ctl.load_config()
    cfg.logs_dir.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^A-Za-z0-9_.-]+", "-", prefix).strip("-") or "app"
    ts = time.strftime("%Y%m%d-%H%M%S")
    return cfg.logs_dir / f"{slug}-{ts}.log"


def _spawn_gui(cmd: list[str], display: str, log_path: Path, cwd: str | None = None, extra_env: dict[str, str] | None = None) -> int:
    env = _desktop_env(display)
    if extra_env:
        env.update({str(k): str(v) for k, v in extra_env.items()})
    setsid_bin = shutil.which("setsid")
    full_cmd = [setsid_bin, "-f", *cmd] if setsid_bin else cmd
    with log_path.open("ab") as fh:
        proc = subprocess.Popen(
            full_cmd,
            cwd=cwd,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=fh,
            stderr=fh,
            start_new_session=not bool(setsid_bin),
            close_fds=True,
        )
    return proc.pid


def _text_result(payload: Any, is_error: bool = False) -> dict[str, Any]:
    text = payload if isinstance(payload, str) else json.dumps(payload, indent=2)
    return {"content": [{"type": "text", "text": text}], "isError": is_error}


def _tool_screen_info(args: dict[str, Any]) -> dict[str, Any]:
    info = _ensure_desktop()
    if args.get("publish"):
        try:
            pub = desktop_ctl.publish_port()
            info = desktop_ctl.get_status()
            info["publish_result"] = pub
        except Exception as exc:
            info["publish_error"] = str(exc)
    return _text_result(info)


def _tool_screenshot(args: dict[str, Any]) -> dict[str, Any]:
    info = _ensure_desktop()
    display = info["display"]
    fd, tmp_path = tempfile.mkstemp(prefix="sbx-shot-", suffix=".png")
    os.close(fd)
    try:
        os.unlink(tmp_path)
    except OSError:
        pass
    try:
        cmd = ["scrot", "-o", "-z"]
        region = args.get("region")
        if isinstance(region, dict):
            rx = int(region["x"])
            ry = int(region["y"])
            rw = int(region["width"])
            rh = int(region["height"])
            cmd.extend(["-a", f"{rx},{ry},{rw},{rh}"])
        cmd.append(tmp_path)
        res = _run(cmd, display, timeout=15.0)
        if res.returncode != 0:
            return _text_result(f"scrot failed ({res.returncode}): {res.stderr.strip()}", is_error=True)
        data = Path(tmp_path).read_bytes()
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            return _text_result("scrot did not produce a valid PNG file", is_error=True)
        return {
            "content": [
                {
                    "type": "image",
                    "data": base64.b64encode(data).decode("ascii"),
                    "mimeType": "image/png",
                }
            ],
            "isError": False,
        }
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def _tool_click(args: dict[str, Any]) -> dict[str, Any]:
    info = _ensure_desktop()
    display = info["display"]
    x = int(args["x"])
    y = int(args["y"])
    button = _parse_button(args.get("button", 1))
    count = max(1, min(int(args.get("count", 1)), 5))
    res = _run(["xdotool", "mousemove", "--sync", str(x), str(y), "click", "--repeat", str(count), "--delay", "60", str(button)], display)
    _wait_button_release(display)
    if res.returncode != 0:
        return _text_result(f"click failed: {res.stderr.strip()}", is_error=True)
    return _text_result({"clicked": True, "x": x, "y": y, "button": button, "count": count})


def _tool_double_click(args: dict[str, Any]) -> dict[str, Any]:
    return _tool_click({**args, "count": 2})


def _tool_right_click(args: dict[str, Any]) -> dict[str, Any]:
    return _tool_click({**args, "button": 3, "count": 1})


def _tool_move(args: dict[str, Any]) -> dict[str, Any]:
    info = _ensure_desktop()
    x = int(args["x"])
    y = int(args["y"])
    res = _run(["xdotool", "mousemove", "--sync", str(x), str(y)], info["display"])
    if res.returncode != 0:
        return _text_result(f"move failed: {res.stderr.strip()}", is_error=True)
    return _text_result({"moved": True, "x": x, "y": y})


def _tool_drag(args: dict[str, Any]) -> dict[str, Any]:
    info = _ensure_desktop()
    display = info["display"]
    fx, fy = int(args["from_x"]), int(args["from_y"])
    tx, ty = int(args["to_x"]), int(args["to_y"])
    button = _parse_button(args.get("button", 1))
    steps = max(1, min(int(args.get("steps", 10)), 100))

    res = _run(["xdotool", "mousemove", "--sync", str(fx), str(fy), "mousedown", str(button)], display)
    if res.returncode != 0:
        _wait_button_release(display)
        return _text_result(f"drag start failed: {res.stderr.strip()}", is_error=True)
    try:
        for step in range(1, steps + 1):
            ix = round(fx + (tx - fx) * (step / steps))
            iy = round(fy + (ty - fy) * (step / steps))
            _run(["xdotool", "mousemove", "--sync", str(ix), str(iy)], display)
            time.sleep(0.01)
    finally:
        _run(["xdotool", "mouseup", str(button)], display)
        _wait_button_release(display)
    return _text_result({"dragged": True, "from": [fx, fy], "to": [tx, ty], "button": button})


def _tool_scroll(args: dict[str, Any]) -> dict[str, Any]:
    info = _ensure_desktop()
    display = info["display"]
    x = int(args["x"])
    y = int(args["y"])
    direction = str(args["direction"]).strip().lower()
    if direction not in _SCROLL_MAP:
        return _text_result(f"invalid direction: {direction!r}", is_error=True)
    amount = max(1, min(int(args.get("amount", 3)), 50))
    btn = _SCROLL_MAP[direction]
    res = _run(["xdotool", "mousemove", "--sync", str(x), str(y), "click", "--repeat", str(amount), "--delay", "30", str(btn)], display)
    if res.returncode != 0:
        return _text_result(f"scroll failed: {res.stderr.strip()}", is_error=True)
    return _text_result({"scrolled": True, "direction": direction, "amount": amount})


def _type_unicode_char(display: str, ch: str, spare_keycode: int, delay_ms: int) -> None:
    ks = unicode_keysym(ch)
    _run(["xmodmap", "-e", f"keycode {spare_keycode} = {ks} {ks} {VENDOR_MARK_HEX}"], display)
    time.sleep(0.01)
    _run(["xdotool", "key", "--clearmodifiers", "--delay", str(delay_ms), "--", ks], display)


def _tool_type_text(args: dict[str, Any]) -> dict[str, Any]:
    info = _ensure_desktop()
    display = info["display"]
    text = str(args["text"])
    delay_ms = max(0, min(int(args.get("delay_ms", 12)), 500))
    segments = segment_text(text)

    spare_keycode: int | None = None
    has_unicode = any(kind == "unicode" for kind, _ in segments)
    if has_unicode:
        pke = _run(["xmodmap", "-pke"], display)
        spare_keycode = find_spare_keycode(pke.stdout)
        if spare_keycode is None:
            return _text_result("no spare X11 keycode available for Unicode typing", is_error=True)

    try:
        for kind, val in segments:
            if kind == "ascii":
                res = _run(["xdotool", "type", "--clearmodifiers", "--delay", str(delay_ms), "--", val], display)
                if res.returncode != 0:
                    return _text_result(f"type_text failed: {res.stderr.strip()}", is_error=True)
            elif kind == "newline":
                _run(["xdotool", "key", "--clearmodifiers", "Return"], display)
            elif kind == "tab":
                _run(["xdotool", "key", "--clearmodifiers", "Tab"], display)
            elif kind == "unicode" and spare_keycode is not None:
                _type_unicode_char(display, val, spare_keycode, delay_ms)
    finally:
        if spare_keycode is not None:
            _run(["xmodmap", "-e", f"keycode {spare_keycode} = NoSymbol NoSymbol {VENDOR_MARK_HEX}"], display)

    return _text_result({"typed": len(text)})


def _tool_key(args: dict[str, Any]) -> dict[str, Any]:
    info = _ensure_desktop()
    display = info["display"]
    raw_keys = args["keys"]
    combos = [raw_keys] if isinstance(raw_keys, str) else [str(k) for k in raw_keys]
    pke_out = ""
    if any(_F_OR_KP_RE.match(normalize_key_combo(c)[-1]) for c in combos if c.strip()):
        pke_out = _run(["xmodmap", "-pke"], display).stdout

    sent: list[str] = []
    for combo in combos:
        plan = without_alt(combo, pke_out)
        if plan["clear_alt"]:
            _run(["xdotool", "keyup", "Alt_L", "Alt_R"], display)
            target = str(plan["keycode"]) if plan["keycode"] is not None else plan["key"]
            res = _run(["xdotool", "key", "--clearmodifiers", "--", target], display)
        else:
            res = _run(["xdotool", "key", "--clearmodifiers", "--", plan["combo"]], display)
        if res.returncode != 0:
            return _text_result(f"key {combo!r} failed: {res.stderr.strip()}", is_error=True)
        sent.append(plan["combo"])
    return _text_result({"sent": sent})


def _tool_windows(_args: dict[str, Any]) -> dict[str, Any]:
    info = _ensure_desktop()
    display = info["display"]
    root_res = _run(["xprop", "-root", "_NET_CLIENT_LIST"], display)
    wids = parse_client_list(root_res.stdout)
    windows: list[dict[str, Any]] = []
    for wid in wids:
        entry: dict[str, Any] = {"id": wid}
        prop = _run(["xprop", "-id", wid, "_NET_WM_NAME", "WM_NAME", "WM_CLASS", "_NET_WM_PID"], display)
        if prop.returncode == 0:
            entry.update(parse_xprop_window(prop.stdout))
        wininfo = _run(["xwininfo", "-id", wid], display)
        if wininfo.returncode == 0:
            entry.update(parse_xwininfo_geometry(wininfo.stdout))
        windows.append(entry)
    return _text_result({"display": display, "windows": windows})


def _tool_open_url(args: dict[str, Any]) -> dict[str, Any]:
    url = str(args["url"]).strip()
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https", "file") and url != "about:blank":
        return _text_result(f"unsupported URL scheme: {url!r}", is_error=True)
    browser = detect_browser()
    if not browser:
        return _text_result("no Chrome or Chromium binary detected in sandbox", is_error=True)
    info = _ensure_desktop()
    log_path = _log_file("browser")
    cmd = [
        browser,
        "--new-window",
        "--no-first-run",
        "--no-default-browser-check",
        "--password-store=basic",
        "--force-dark-mode",
        "--",
        url,
    ]
    pid = _spawn_gui(cmd, info["display"], log_path)
    return _text_result({"launched": True, "browser": browser, "url": url, "pid": pid, "log_file": str(log_path)})


def _tool_launch(args: dict[str, Any]) -> dict[str, Any]:
    raw_cmd = args["command"]
    extra_args = [str(a) for a in (args.get("args") or [])]
    if isinstance(raw_cmd, list):
        cmd = [str(x) for x in raw_cmd] + extra_args
        name = Path(cmd[0]).name if cmd else "app"
    elif isinstance(raw_cmd, str) and raw_cmd.strip():
        if extra_args:
            cmd = [raw_cmd] + extra_args
            name = Path(raw_cmd).name
        else:
            cmd = ["sh", "-c", raw_cmd]
            name = raw_cmd.split()[0]
    else:
        return _text_result("command must be a non-empty string or argv list", is_error=True)

    info = _ensure_desktop()
    log_path = _log_file(name)
    cwd = args.get("cwd")
    extra_env = args.get("env") if isinstance(args.get("env"), dict) else None
    pid = _spawn_gui(cmd, info["display"], log_path, cwd=cwd, extra_env=extra_env)
    return _text_result({"launched": True, "pid": pid, "display": info["display"], "log_file": str(log_path)})


def _tool_wait(args: dict[str, Any]) -> dict[str, Any]:
    seconds = max(0.0, min(float(args.get("seconds", 1.0)), 60.0))
    time.sleep(seconds)
    return _text_result({"waited": seconds})


TOOLS: list[dict[str, Any]] = [
    {
        "name": "screen_info",
        "description": "Start the virtual desktop if needed and return DISPLAY, VNC/noVNC ports, and published URLs.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "publish": {"type": "boolean", "description": "Attempt to publish the noVNC/VNC port via the sandbox runtime API."}
            },
        },
    },
    {
        "name": "screenshot",
        "description": "Capture the virtual desktop (or a region) as a PNG image.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "region": {
                    "type": "object",
                    "properties": {
                        "x": {"type": "integer"},
                        "y": {"type": "integer"},
                        "width": {"type": "integer", "minimum": 1},
                        "height": {"type": "integer", "minimum": 1},
                    },
                    "required": ["x", "y", "width", "height"],
                }
            },
        },
    },
    {
        "name": "click",
        "description": "Move the pointer to (x, y) and click a mouse button.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "x": {"type": "integer"},
                "y": {"type": "integer"},
                "button": {"oneOf": [{"type": "integer", "minimum": 1, "maximum": 7}, {"type": "string", "enum": ["left", "middle", "right"]}]},
                "count": {"type": "integer", "minimum": 1, "maximum": 5},
            },
            "required": ["x", "y"],
        },
    },
    {
        "name": "double_click",
        "description": "Double-click at (x, y).",
        "inputSchema": {
            "type": "object",
            "properties": {"x": {"type": "integer"}, "y": {"type": "integer"}},
            "required": ["x", "y"],
        },
    },
    {
        "name": "right_click",
        "description": "Right-click at (x, y).",
        "inputSchema": {
            "type": "object",
            "properties": {"x": {"type": "integer"}, "y": {"type": "integer"}},
            "required": ["x", "y"],
        },
    },
    {
        "name": "move",
        "description": "Move the pointer to (x, y).",
        "inputSchema": {
            "type": "object",
            "properties": {"x": {"type": "integer"}, "y": {"type": "integer"}},
            "required": ["x", "y"],
        },
    },
    {
        "name": "drag",
        "description": "Drag from (from_x, from_y) to (to_x, to_y).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "from_x": {"type": "integer"},
                "from_y": {"type": "integer"},
                "to_x": {"type": "integer"},
                "to_y": {"type": "integer"},
                "button": {"oneOf": [{"type": "integer", "minimum": 1, "maximum": 7}, {"type": "string", "enum": ["left", "middle", "right"]}]},
                "steps": {"type": "integer", "minimum": 1, "maximum": 100},
            },
            "required": ["from_x", "from_y", "to_x", "to_y"],
        },
    },
    {
        "name": "scroll",
        "description": "Scroll at (x, y) in a cardinal direction.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "x": {"type": "integer"},
                "y": {"type": "integer"},
                "direction": {"type": "string", "enum": ["up", "down", "left", "right"]},
                "amount": {"type": "integer", "minimum": 1, "maximum": 50},
            },
            "required": ["x", "y", "direction"],
        },
    },
    {
        "name": "type_text",
        "description": "Type ASCII or Unicode text into the focused window.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string"},
                "delay_ms": {"type": "integer", "minimum": 0, "maximum": 500},
            },
            "required": ["text"],
        },
    },
    {
        "name": "key",
        "description": "Send a key or key combination (e.g. 'Return', 'ctrl+c', 'F5').",
        "inputSchema": {
            "type": "object",
            "properties": {
                "keys": {"oneOf": [{"type": "string"}, {"type": "array", "items": {"type": "string"}}]},
            },
            "required": ["keys"],
        },
    },
    {
        "name": "windows",
        "description": "List top-level X11 windows with titles, classes, PIDs, and geometry.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "open_url",
        "description": "Open an HTTP, HTTPS, or file URL in a detected Chrome/Chromium window on the virtual desktop.",
        "inputSchema": {
            "type": "object",
            "properties": {"url": {"type": "string"}},
            "required": ["url"],
        },
    },
    {
        "name": "launch",
        "description": "Launch a detached GUI command on the virtual desktop with logs under /tmp/sbx-desktop/logs/.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "command": {"oneOf": [{"type": "string"}, {"type": "array", "items": {"type": "string"}}]},
                "args": {"type": "array", "items": {"type": "string"}},
                "cwd": {"type": "string"},
                "env": {"type": "object", "additionalProperties": {"type": "string"}},
            },
            "required": ["command"],
        },
    },
    {
        "name": "wait",
        "description": "Wait for the specified number of seconds (0 to 60).",
        "inputSchema": {
            "type": "object",
            "properties": {"seconds": {"type": "number", "minimum": 0, "maximum": 60}},
        },
    },
]

HANDLERS = {
    "screen_info": _tool_screen_info,
    "screenshot": _tool_screenshot,
    "click": _tool_click,
    "double_click": _tool_double_click,
    "right_click": _tool_right_click,
    "move": _tool_move,
    "drag": _tool_drag,
    "scroll": _tool_scroll,
    "type_text": _tool_type_text,
    "key": _tool_key,
    "windows": _tool_windows,
    "open_url": _tool_open_url,
    "launch": _tool_launch,
    "wait": _tool_wait,
}


def handle_request(req: dict[str, Any]) -> dict[str, Any] | None:
    """Process one JSON-RPC 2.0 message and return a response dict, or None for notifications."""
    msg_id = req.get("id")
    method = req.get("method")
    params = req.get("params") if isinstance(req.get("params"), dict) else {}

    if msg_id is None:
        return None

    if method == "initialize":
        requested = params.get("protocolVersion")
        version = requested if requested in SUPPORTED_PROTOCOL_VERSIONS else SUPPORTED_PROTOCOL_VERSIONS[-1]
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "protocolVersion": version,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "sbx-desktop", "version": "1.0.0"},
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": TOOLS}}

    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") if isinstance(params.get("arguments"), dict) else {}
        handler = HANDLERS.get(name) if isinstance(name, str) else None
        if handler is None:
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": -32602, "message": f"unknown tool: {name!r}"},
            }
        try:
            result = handler(arguments)
        except Exception as exc:
            result = _text_result(str(exc), is_error=True)
        return {"jsonrpc": "2.0", "id": msg_id, "result": result}

    return {
        "jsonrpc": "2.0",
        "id": msg_id,
        "error": {"code": -32601, "message": f"method not found: {method!r}"},
    }


def main() -> int:
    for line in sys.stdin:
        stripped = line.strip()
        if not stripped:
            continue
        try:
            msg = json.loads(stripped)
        except json.JSONDecodeError as exc:
            resp = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"parse error: {exc}"},
            }
        else:
            if not isinstance(msg, dict):
                resp = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32600, "message": "invalid request"},
                }
            else:
                resp = handle_request(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
