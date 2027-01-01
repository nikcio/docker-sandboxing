#!/usr/bin/env python3
"""Lifecycle controller, RFB keep-awake client, port publisher, and MCP registrar."""

from __future__ import annotations

import ctypes
import http.client
import json
import os
import re
import shutil
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit

MCP_COMMAND = "/usr/local/bin/sbx-desktop-mcp"
OPENBOX_RC = "/etc/xdg/sbx-desktop/openbox-rc.xml"
NOVNC_WEB_CANDIDATES = ("/usr/share/novnc", "/usr/share/novnc/utils/websockify")
DEFAULT_STATE_DIR = Path(os.environ.get("SBX_DESKTOP_STATE_DIR", "/tmp/sbx-desktop"))

# Unreversed VNC fixed DES key used by vncpasswd to obfuscate saved passwords.
# Bit-reversal yields E8 4A D6 60 C4 72 1A E0.
_VNC_PASSWD_KEY = bytes((23, 82, 107, 6, 35, 78, 88, 7))
_RFB_PSEUDO_DESKTOP_SIZE = -223
_RFB_SEC_NONE = 1
_RFB_SEC_VNC_AUTH = 2


@dataclass(frozen=True)
class DesktopConfig:
    display: str
    resolution: str
    vnc_port: int
    novnc_port: int
    enable_novnc: bool
    depth: int = 24
    state_dir: Path = DEFAULT_STATE_DIR
    bind_vnc_all: bool = False

    @property
    def logs_dir(self) -> Path:
        return self.state_dir / "logs"

    @property
    def state_file(self) -> Path:
        return self.state_dir / "state.json"

    @property
    def display_num(self) -> int:
        raw = self.display.split(".")[0].lstrip(":")
        return int(raw) if raw.isdigit() else 99


def load_config() -> DesktopConfig:
    display = os.environ.get("SBX_DESKTOP_DISPLAY", ":99").strip() or ":99"
    if not display.startswith(":"):
        display = f":{display}"
    resolution = os.environ.get("SBX_DESKTOP_RESOLUTION", "1440x900").strip() or "1440x900"
    vnc_port = int(os.environ.get("SBX_DESKTOP_VNC_PORT", "5999"))
    novnc_port = int(os.environ.get("SBX_DESKTOP_NOVNC_PORT", "6080"))
    enable_raw = os.environ.get("SBX_DESKTOP_ENABLE_NOVNC", "true").strip().lower()
    enable_novnc = enable_raw not in ("0", "false", "no", "off")
    depth = int(os.environ.get("SBX_DESKTOP_DEPTH", "24"))
    state_dir = Path(os.environ.get("SBX_DESKTOP_STATE_DIR", "/tmp/sbx-desktop"))
    bind_all = os.environ.get("SBX_DESKTOP_VNC_BIND", "").strip() in ("0.0.0.0", "*")
    return DesktopConfig(
        display=display,
        resolution=resolution,
        vnc_port=vnc_port,
        novnc_port=novnc_port,
        enable_novnc=enable_novnc,
        depth=depth,
        state_dir=state_dir,
        bind_vnc_all=bind_all,
    )


def _ensure_dirs(cfg: DesktopConfig) -> None:
    cfg.state_dir.mkdir(parents=True, exist_ok=True)
    cfg.logs_dir.mkdir(parents=True, exist_ok=True)


def _load_state(cfg: DesktopConfig) -> dict[str, Any]:
    try:
        data = json.loads(cfg.state_file.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _save_state(cfg: DesktopConfig, state: dict[str, Any]) -> None:
    _ensure_dirs(cfg)
    _atomic_write_text(cfg.state_file, json.dumps(state, indent=2, sort_keys=True) + "\n", mode=0o644)


def _atomic_write_text(path: Path, content: str, mode: int = 0o644) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        try:
            mode = path.stat().st_mode & 0o777
        except OSError:
            pass
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(content)
        os.chmod(tmp_name, mode)
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def _pid_alive(pid: int | None) -> bool:
    if not isinstance(pid, int) or pid <= 1:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    stat_path = Path(f"/proc/{pid}/stat")
    if stat_path.exists():
        try:
            fields = stat_path.read_text(encoding="utf-8").rsplit(")", 1)
            if len(fields) == 2 and fields[1].strip().startswith("Z"):
                return False
        except OSError:
            pass
    return True


def _tcp_ready(host: str, port: int, timeout: float = 0.5) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _bit_reverse_bytes(data: bytes) -> bytes:
    return bytes(int(f"{b:08b}"[::-1], 2) for b in data)


def _load_libcrypto() -> ctypes.CDLL:
    for candidate in ("libcrypto.so.3", "libcrypto.so"):
        try:
            lib = ctypes.CDLL(candidate)
            break
        except OSError:
            continue
    else:
        raise RuntimeError("libcrypto.so.3 is not available")
    lib.EVP_CIPHER_CTX_new.argtypes = []
    lib.EVP_CIPHER_CTX_new.restype = ctypes.c_void_p
    lib.EVP_CIPHER_CTX_free.argtypes = [ctypes.c_void_p]
    lib.EVP_CIPHER_CTX_free.restype = None
    lib.EVP_des_ede3_ecb.argtypes = []
    lib.EVP_des_ede3_ecb.restype = ctypes.c_void_p
    lib.EVP_CipherInit_ex.argtypes = [
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_char_p,
        ctypes.c_char_p,
        ctypes.c_int,
    ]
    lib.EVP_CipherInit_ex.restype = ctypes.c_int
    lib.EVP_CIPHER_CTX_set_padding.argtypes = [ctypes.c_void_p, ctypes.c_int]
    lib.EVP_CIPHER_CTX_set_padding.restype = ctypes.c_int
    lib.EVP_CipherUpdate.argtypes = [
        ctypes.c_void_p,
        ctypes.c_char_p,
        ctypes.POINTER(ctypes.c_int),
        ctypes.c_char_p,
        ctypes.c_int,
    ]
    lib.EVP_CipherUpdate.restype = ctypes.c_int
    lib.EVP_CipherFinal_ex.argtypes = [
        ctypes.c_void_p,
        ctypes.c_char_p,
        ctypes.POINTER(ctypes.c_int),
    ]
    lib.EVP_CipherFinal_ex.restype = ctypes.c_int
    return lib


def rfb_des_crypt(key: bytes, data: bytes, encrypt: bool = True) -> bytes:
    """Apply RFB bit-reversed single-DES ECB via OpenSSL 3's default-provider 3DES."""
    if len(data) % 8 != 0:
        raise ValueError("DES ECB input length must be a multiple of 8 bytes")
    rev_key8 = _bit_reverse_bytes(key.ljust(8, b"\x00")[:8])
    # K1=K2=K3 in 3DES EDE reduces identically to single DES while staying in
    # OpenSSL 3's default provider (single DES lives in the optional legacy provider).
    key24 = rev_key8 * 3

    lib = _load_libcrypto()
    ctx = lib.EVP_CIPHER_CTX_new()
    if not ctx:
        raise RuntimeError("EVP_CIPHER_CTX_new failed")
    try:
        cipher = lib.EVP_des_ede3_ecb()
        if not cipher:
            raise RuntimeError("EVP_des_ede3_ecb unavailable")
        if lib.EVP_CipherInit_ex(ctx, cipher, None, key24, None, 1 if encrypt else 0) != 1:
            raise RuntimeError("EVP_CipherInit_ex failed")
        lib.EVP_CIPHER_CTX_set_padding(ctx, 0)
        out_buf = ctypes.create_string_buffer(len(data) + 16)
        out_len = ctypes.c_int(0)
        if lib.EVP_CipherUpdate(ctx, out_buf, ctypes.byref(out_len), data, len(data)) != 1:
            raise RuntimeError("EVP_CipherUpdate failed")
        final_len = ctypes.c_int(0)
        tail = ctypes.cast(ctypes.byref(out_buf, out_len.value), ctypes.c_char_p)
        if lib.EVP_CipherFinal_ex(ctx, tail, ctypes.byref(final_len)) != 1:
            raise RuntimeError("EVP_CipherFinal_ex failed")
        return out_buf.raw[: out_len.value + final_len.value]
    finally:
        lib.EVP_CIPHER_CTX_free(ctx)


def decrypt_vnc_passwd(raw: bytes) -> bytes:
    """Decrypt an 8-byte TigerVNC password file payload."""
    if len(raw) < 8:
        raise ValueError("VNC password file must be at least 8 bytes")
    return rfb_des_crypt(_VNC_PASSWD_KEY, raw[:8], encrypt=False).rstrip(b"\x00")


def _find_vnc_passwd_file() -> Path | None:
    home = Path.home()
    for candidate in (home / ".config" / "sbx-desktop" / "vnc.passwd", home / ".vnc" / "passwd"):
        if candidate.is_file():
            return candidate
    return None


def _recv_exact(sock: socket.socket, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("RFB peer closed connection")
        buf.extend(chunk)
    return bytes(buf)


def keep_awake(
    host: str = "127.0.0.1",
    port: int = 5999,
    password: bytes | None = None,
    passwd_file: Path | None = None,
    stop_event: threading.Event | None = None,
    timeout: float = 5.0,
) -> None:
    """Hold a lightweight shared RFB session with DesktopSize (-223) advertised.

    TigerVNC drops idle frame rates when no viewer is attached; keeping this
    minimal viewer connected prevents throttling without heavy framebuffer traffic.
    """
    with socket.create_connection((host, port), timeout=timeout) as sock:
        sock.settimeout(timeout)
        server_ver = _recv_exact(sock, 12)
        if not server_ver.startswith(b"RFB "):
            raise RuntimeError(f"invalid RFB greeting: {server_ver!r}")
        major_minor = server_ver[4:11]
        is_33 = major_minor == b"003.003"
        client_ver = b"RFB 003.003\n" if is_33 else b"RFB 003.008\n"
        sock.sendall(client_ver)

        if is_33:
            sec_type = struct.unpack(">I", _recv_exact(sock, 4))[0]
            if sec_type == 0:
                msg_len = struct.unpack(">I", _recv_exact(sock, 4))[0]
                raise RuntimeError(_recv_exact(sock, msg_len).decode("utf-8", "replace"))
            chosen = sec_type
        else:
            n_types = _recv_exact(sock, 1)[0]
            if n_types == 0:
                msg_len = struct.unpack(">I", _recv_exact(sock, 4))[0]
                raise RuntimeError(_recv_exact(sock, msg_len).decode("utf-8", "replace"))
            types = list(_recv_exact(sock, n_types))
            if _RFB_SEC_NONE in types:
                chosen = _RFB_SEC_NONE
            elif _RFB_SEC_VNC_AUTH in types:
                chosen = _RFB_SEC_VNC_AUTH
            else:
                raise RuntimeError(f"no supported RFB security type in {types}")
            sock.sendall(bytes((chosen,)))

        if chosen == _RFB_SEC_VNC_AUTH:
            challenge = _recv_exact(sock, 16)
            pw = password
            if pw is None:
                env_pw = os.environ.get("SBX_DESKTOP_VNC_PASSWORD")
                if env_pw is not None:
                    pw = env_pw.encode("utf-8")
                else:
                    pf = passwd_file or _find_vnc_passwd_file()
                    if pf is None or not pf.is_file():
                        raise RuntimeError("VncAuth requested but no VNC password configured")
                    pw = decrypt_vnc_passwd(pf.read_bytes())
            sock.sendall(rfb_des_crypt(pw, challenge, encrypt=True))
            result = struct.unpack(">I", _recv_exact(sock, 4))[0]
            if result != 0:
                raise RuntimeError(f"VncAuth rejected (code {result})")
        elif chosen == _RFB_SEC_NONE and not is_33:
            result = struct.unpack(">I", _recv_exact(sock, 4))[0]
            if result != 0:
                raise RuntimeError(f"RFB None auth rejected (code {result})")

        # ClientInit: shared=1 so real viewers can attach alongside us.
        sock.sendall(b"\x01")
        # ServerInit: width(2), height(2), pixel_format(16), name_len(4), name.
        _recv_exact(sock, 20)
        name_len = struct.unpack(">I", _recv_exact(sock, 4))[0]
        if name_len:
            _recv_exact(sock, name_len)

        # Advertise DesktopSize (-223) pseudo-encoding so resize events stay clean.
        sock.sendall(struct.pack(">BxHi", 2, 1, _RFB_PSEUDO_DESKTOP_SIZE))
        # Minimal 1x1 incremental request keeps the server engaged without heavy reads.
        sock.sendall(struct.pack(">BBHHHH", 3, 1, 0, 0, 1, 1))

        sock.settimeout(1.0)
        while stop_event is None or not stop_event.is_set():
            try:
                data = sock.recv(4096)
                if not data:
                    return
            except socket.timeout:
                continue


def _run_keep_awake_daemon(port: int) -> int:
    stop = threading.Event()

    def _handle_stop(_signum: int, _frame: Any) -> None:
        stop.set()

    signal.signal(signal.SIGTERM, _handle_stop)
    signal.signal(signal.SIGINT, _handle_stop)

    delay = 0.5
    while not stop.is_set():
        try:
            keep_awake(port=port, stop_event=stop)
            delay = 0.5
        except Exception as exc:
            print(f"keep_awake: {exc}", file=sys.stderr, flush=True)
            delay = min(delay * 2, 5.0)
        if not stop.is_set():
            stop.wait(delay)
    return 0


def _clean_stale_x_locks(display_num: int) -> None:
    lock_file = Path(f"/tmp/.X{display_num}-lock")
    sock_file = Path(f"/tmp/.X11-unix/X{display_num}")
    if lock_file.exists():
        try:
            pid = int(lock_file.read_text(encoding="utf-8").strip())
        except (OSError, ValueError):
            pid = 0
        if not _pid_alive(pid):
            try:
                lock_file.unlink()
            except OSError:
                pass
            if sock_file.exists():
                try:
                    sock_file.unlink()
                except OSError:
                    pass
    elif sock_file.exists():
        try:
            sock_file.unlink()
        except OSError:
            pass


def _find_novnc_web() -> str | None:
    for candidate in NOVNC_WEB_CANDIDATES:
        if Path(candidate).is_dir() and (Path(candidate) / "vnc.html").is_file():
            return candidate
    for candidate in NOVNC_WEB_CANDIDATES:
        if Path(candidate).is_dir():
            return candidate
    return None


def _spawn_detached(cmd: list[str], log_path: Path, env: dict[str, str]) -> int:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("ab") as log_fh:
        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=log_fh,
            stderr=log_fh,
            env=env,
            start_new_session=True,
            close_fds=True,
        )
    return proc.pid


def _kill_process_group(pid: int | None, timeout: float = 3.0) -> None:
    if not _pid_alive(pid):
        return
    assert pid is not None
    try:
        os.killpg(pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    except PermissionError:
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            return
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not _pid_alive(pid):
            return
        time.sleep(0.05)
    try:
        os.killpg(pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def get_status(cfg: DesktopConfig | None = None) -> dict[str, Any]:
    cfg = cfg or load_config()
    state = _load_state(cfg)
    pids = state.get("pids") if isinstance(state.get("pids"), dict) else {}
    components: dict[str, dict[str, Any]] = {}
    for name in ("xvnc", "openbox", "keep_awake", "websockify"):
        pid = pids.get(name)
        components[name] = {"pid": pid, "running": _pid_alive(pid)}

    xvnc_port = int(state.get("vnc_port", cfg.vnc_port))
    novnc_port = int(state.get("novnc_port", cfg.novnc_port))
    enable_novnc = bool(state.get("enable_novnc", cfg.enable_novnc))
    display = str(state.get("display", cfg.display))
    resolution = str(state.get("resolution", cfg.resolution))
    vnc_listening = _tcp_ready("127.0.0.1", xvnc_port)
    novnc_listening = _tcp_ready("127.0.0.1", novnc_port) if enable_novnc else False
    running = bool(components["xvnc"]["running"] and vnc_listening)
    published = state.get("published") if isinstance(state.get("published"), dict) else {}

    novnc_entry = published.get("novnc") if isinstance(published.get("novnc"), dict) else None
    vnc_entry = published.get("vnc") if isinstance(published.get("vnc"), dict) else None

    return {
        "running": running,
        "display": display,
        "resolution": resolution,
        "vnc_port": xvnc_port,
        "novnc_port": novnc_port,
        "novnc_enabled": enable_novnc,
        "vnc_listening": vnc_listening,
        "novnc_listening": novnc_listening,
        "novnc_url": novnc_entry.get("url") if novnc_entry else None,
        "vnc_url": vnc_entry.get("url") if vnc_entry else None,
        "published": published,
        "components": components,
        "logs_dir": str(cfg.logs_dir),
    }


def start_desktop(cfg: DesktopConfig | None = None) -> dict[str, Any]:
    cfg = cfg or load_config()
    _ensure_dirs(cfg)
    current = get_status(cfg)
    if current["running"]:
        return current

    state = _load_state(cfg)
    old_pids = state.get("pids") if isinstance(state.get("pids"), dict) else {}
    for name in ("websockify", "keep_awake", "openbox", "xvnc"):
        _kill_process_group(old_pids.get(name), timeout=1.5)
    _clean_stale_x_locks(cfg.display_num)

    xvnc_bin = shutil.which("Xvnc")
    if not xvnc_bin:
        raise RuntimeError("Xvnc is not installed")

    localhost_flag = "no" if (cfg.bind_vnc_all or not cfg.enable_novnc) else "yes"
    xvnc_cmd = [
        xvnc_bin,
        cfg.display,
        "-geometry",
        cfg.resolution,
        "-depth",
        str(cfg.depth),
        "-rfbport",
        str(cfg.vnc_port),
        "-AcceptSetDesktopSize=1",
        "-AlwaysShared=1",
        "-localhost",
        localhost_flag,
        "-desktop",
        "sbx-desktop",
    ]
    passwd_file = _find_vnc_passwd_file()
    if passwd_file is not None:
        xvnc_cmd.extend(["-SecurityTypes", "VncAuth", "-rfbauth", str(passwd_file)])
    else:
        xvnc_cmd.extend(["-SecurityTypes", "None"])

    base_env = os.environ.copy()
    pids: dict[str, int] = {}
    pids["xvnc"] = _spawn_detached(xvnc_cmd, cfg.logs_dir / "xvnc.log", base_env)

    x_sock = Path(f"/tmp/.X11-unix/X{cfg.display_num}")
    deadline = time.monotonic() + 10.0
    while time.monotonic() < deadline:
        if not _pid_alive(pids["xvnc"]):
            raise RuntimeError(f"Xvnc exited early; see {cfg.logs_dir / 'xvnc.log'}")
        if _tcp_ready("127.0.0.1", cfg.vnc_port) and x_sock.exists():
            break
        time.sleep(0.1)
    else:
        _kill_process_group(pids["xvnc"])
        raise RuntimeError(f"Xvnc did not open port {cfg.vnc_port}; see {cfg.logs_dir / 'xvnc.log'}")

    wm_env = base_env.copy()
    wm_env["DISPLAY"] = cfg.display
    wm_env["XDG_SESSION_TYPE"] = "x11"
    openbox_bin = shutil.which("openbox")
    if openbox_bin:
        ob_cmd = [openbox_bin]
        if Path(OPENBOX_RC).is_file():
            ob_cmd.extend(["--config-file", OPENBOX_RC])
        pids["openbox"] = _spawn_detached(ob_cmd, cfg.logs_dir / "openbox.log", wm_env)

    ka_cmd = [sys.executable, str(Path(__file__).resolve()), "_keep-awake", str(cfg.vnc_port)]
    pids["keep_awake"] = _spawn_detached(ka_cmd, cfg.logs_dir / "keep-awake.log", base_env)

    websockify_bin = shutil.which("websockify")
    novnc_web = _find_novnc_web()
    if cfg.enable_novnc and websockify_bin and novnc_web:
        ws_cmd = [
            websockify_bin,
            f"--web={novnc_web}",
            f"0.0.0.0:{cfg.novnc_port}",
            f"127.0.0.1:{cfg.vnc_port}",
        ]
        pids["websockify"] = _spawn_detached(ws_cmd, cfg.logs_dir / "websockify.log", base_env)
        ws_deadline = time.monotonic() + 5.0
        while time.monotonic() < ws_deadline:
            if not _pid_alive(pids["websockify"]):
                print(
                    f"warning: websockify exited early; see {cfg.logs_dir / 'websockify.log'}",
                    file=sys.stderr,
                )
                break
            if _tcp_ready("127.0.0.1", cfg.novnc_port):
                break
            time.sleep(0.1)
    elif cfg.enable_novnc:
        print("warning: websockify or noVNC web assets missing; starting VNC only", file=sys.stderr)

    new_state = {
        "display": cfg.display,
        "resolution": cfg.resolution,
        "vnc_port": cfg.vnc_port,
        "novnc_port": cfg.novnc_port,
        "enable_novnc": cfg.enable_novnc,
        "pids": pids,
        "published": state.get("published") if isinstance(state.get("published"), dict) else {},
        "started_at": time.time(),
    }
    _save_state(cfg, new_state)
    return get_status(cfg)


def stop_desktop(cfg: DesktopConfig | None = None) -> dict[str, Any]:
    cfg = cfg or load_config()
    state = _load_state(cfg)
    pids = state.get("pids") if isinstance(state.get("pids"), dict) else {}
    for name in ("websockify", "keep_awake", "openbox", "xvnc"):
        _kill_process_group(pids.get(name))
    _clean_stale_x_locks(cfg.display_num)
    if cfg.state_file.exists():
        try:
            cfg.state_file.unlink()
        except OSError:
            pass
    return {"stopped": True, "display": cfg.display}


def build_publish_request(proxy_url: str, container_port: int, name: str) -> tuple[str, int, str, bytes]:
    """Build direct HTTP host, port, path, and JSON body bypassing proxy routing."""
    parsed = urlsplit(proxy_url.strip())
    if parsed.scheme != "http" or not parsed.hostname:
        raise ValueError(f"unsupported HTTP_PROXY URL: {proxy_url!r}")
    host = parsed.hostname
    port = parsed.port or 80
    base_path = parsed.path.rstrip("/")
    path = f"{base_path}/_sbx/api/ports"
    body = json.dumps({"containerPort": container_port, "protocol": "tcp", "name": name}).encode("utf-8")
    return host, port, path, body


def publish_port(
    target: str | None = None,
    proxy_url: str | None = None,
    cfg: DesktopConfig | None = None,
    conn_factory: Callable[[str, int], Any] | None = None,
) -> dict[str, Any]:
    cfg = cfg or load_config()
    status = get_status(cfg)
    effective_target = (target or ("novnc" if status["novnc_enabled"] else "vnc")).strip().lower()
    if effective_target == "novnc":
        container_port = int(status["novnc_port"])
        label = "novnc"
    elif effective_target == "vnc":
        container_port = int(status["vnc_port"])
        label = "vnc"
    elif effective_target.isdigit():
        container_port = int(effective_target)
        label = f"port-{container_port}"
    else:
        raise ValueError(f"unknown publish target: {target!r}")

    effective_proxy = (
        (os.environ.get("HTTP_PROXY") or os.environ.get("http_proxy") or "")
        if proxy_url is None
        else proxy_url
    )
    if not effective_proxy.strip():
        raise RuntimeError("HTTP_PROXY is not set; port publishing requires the sandbox runtime API")

    host, port, path, body = build_publish_request(effective_proxy, container_port, f"sbx-desktop-{label}")
    conn = (
        conn_factory(host, port)
        if conn_factory is not None
        else http.client.HTTPConnection(host, port, timeout=10)
    )
    try:
        conn.request(
            "POST",
            path,
            body=body,
            headers={"Content-Type": "application/json", "Content-Length": str(len(body))},
        )
        resp = conn.getresponse()
        raw_body = resp.read().decode("utf-8", "replace")
    finally:
        conn.close()

    if resp.status < 200 or resp.status >= 300:
        raise RuntimeError(f"port publish failed ({resp.status}): {raw_body}")

    try:
        payload = json.loads(raw_body) if raw_body.strip() else {}
    except json.JSONDecodeError:
        payload = {"raw": raw_body}

    item: dict[str, Any] = {}
    if isinstance(payload, list):
        for candidate in payload:
            if isinstance(candidate, dict) and candidate.get("containerPort") == container_port:
                item = candidate
                break
        if not item and payload and isinstance(payload[0], dict):
            item = payload[0]
    elif isinstance(payload, dict):
        item = payload

    host_url = item.get("url") or item.get("hostUrl")
    host_port = item.get("hostPort") or item.get("port")
    if not host_url and host_port:
        if label == "novnc":
            host_url = f"http://127.0.0.1:{host_port}/vnc.html?autoconnect=1&resize=scale"
        elif label == "vnc":
            host_url = f"vnc://127.0.0.1:{host_port}"
        else:
            host_url = f"http://127.0.0.1:{host_port}"

    entry = {
        "target": label,
        "container_port": container_port,
        "host_port": host_port,
        "url": host_url,
        "response": payload,
    }
    state = _load_state(cfg)
    published = state.get("published") if isinstance(state.get("published"), dict) else {}
    published[label] = entry
    state["published"] = published
    _save_state(cfg, state)
    return entry


def _update_json_file(
    path: Path,
    mutator: Callable[[dict[str, Any]], bool],
    default_doc: dict[str, Any],
    label: str,
) -> bool:
    if path.exists():
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"warning [{label}]: could not parse {path} ({exc}); leaving untouched", file=sys.stderr)
            return False
        if not isinstance(doc, dict):
            print(f"warning [{label}]: {path} is not a JSON object; leaving untouched", file=sys.stderr)
            return False
    else:
        doc = dict(default_doc)

    changed = mutator(doc)
    if changed or not path.exists():
        _atomic_write_text(path, json.dumps(doc, indent=2) + "\n", mode=0o644)
        return True
    return False


def update_codex_toml(content: str, command: str = MCP_COMMAND) -> str:
    """Idempotently set [mcp_servers.desktop].command while preserving all other TOML."""
    section_re = re.compile(r"^\s*\[mcp_servers\.desktop\]\s*(?:#.*)?$")
    any_section_re = re.compile(r"^\s*\[[^\]]+\]\s*(?:#.*)?$")
    cmd_re = re.compile(r"^(\s*command\s*=\s*).*$")
    desired_line = f'command = "{command}"'

    lines = content.splitlines(keepends=True)
    for idx, line in enumerate(lines):
        if section_re.match(line):
            end = len(lines)
            for j in range(idx + 1, len(lines)):
                if any_section_re.match(lines[j]):
                    end = j
                    break
            for j in range(idx + 1, end):
                if cmd_re.match(lines[j]):
                    nl = "\n" if lines[j].endswith("\n") else ""
                    if lines[j].rstrip("\r\n") == desired_line:
                        return content
                    lines[j] = f"{desired_line}{nl}"
                    return "".join(lines)
            insert_at = idx + 1
            if not lines[idx].endswith("\n"):
                lines[idx] = lines[idx] + "\n"
            lines.insert(insert_at, f"{desired_line}\n")
            return "".join(lines)

    prefix = content
    if prefix and not prefix.endswith("\n"):
        prefix += "\n"
    if prefix:
        prefix += "\n"
    return f"{prefix}[mcp_servers.desktop]\n{desired_line}\n"


def register_mcp(
    home: Path | None = None,
    xdg_config_home: str | None = None,
    which: Callable[[str], str | None] = shutil.which,
) -> dict[str, bool]:
    """Idempotently register the desktop stdio MCP server in agent configs."""
    home_dir = home if home is not None else Path.home()
    xdg_raw = os.environ.get("XDG_CONFIG_HOME", "") if xdg_config_home is None else xdg_config_home
    config_root = Path(xdg_raw) if xdg_raw else home_dir / ".config"

    results: dict[str, bool] = {}

    # OpenCode 2 config: mcp.servers.desktop
    oc_dir = config_root / "opencode"
    oc_file = oc_dir / "opencode.json"
    if not oc_file.exists() and (oc_dir / "opencode.jsonc").exists():
        oc_file = oc_dir / "opencode.jsonc"

    def _mutate_opencode(doc: dict[str, Any]) -> bool:
        mcp = doc.get("mcp")
        if mcp is None:
            mcp = {}
            doc["mcp"] = mcp
        if not isinstance(mcp, dict):
            raise ValueError("mcp is not an object")
        servers = mcp.get("servers")
        if servers is None:
            servers = {}
            mcp["servers"] = servers
        if not isinstance(servers, dict):
            raise ValueError("mcp.servers is not an object")
        desired = {"type": "local", "command": [MCP_COMMAND]}
        existing = servers.get("desktop")
        if existing == desired:
            return False
        servers["desktop"] = desired
        return True

    try:
        results["opencode"] = _update_json_file(
            oc_file,
            _mutate_opencode,
            {"$schema": "https://opencode.ai/config.json"},
            "opencode",
        )
    except ValueError as exc:
        print(f"warning [opencode]: invalid mcp schema in {oc_file} ({exc}); leaving untouched", file=sys.stderr)
        results["opencode"] = False

    # Claude Code config: only when claude CLI or config dir/file exists.
    claude_file = home_dir / ".claude.json"
    if which("claude") or (home_dir / ".claude").exists() or claude_file.exists():
        def _mutate_claude(doc: dict[str, Any]) -> bool:
            servers = doc.get("mcpServers")
            if servers is None:
                servers = {}
                doc["mcpServers"] = servers
            if not isinstance(servers, dict):
                raise ValueError("mcpServers is not an object")
            desired = {"type": "stdio", "command": MCP_COMMAND, "args": []}
            if servers.get("desktop") == desired:
                return False
            servers["desktop"] = desired
            return True

        try:
            results["claude"] = _update_json_file(claude_file, _mutate_claude, {}, "claude")
        except ValueError as exc:
            print(f"warning [claude]: invalid mcpServers in {claude_file} ({exc}); leaving untouched", file=sys.stderr)
            results["claude"] = False

    # Codex config: only when codex CLI or ~/.codex exists.
    codex_dir = home_dir / ".codex"
    if which("codex") or codex_dir.exists():
        codex_file = codex_dir / "config.toml"
        existing_text = codex_file.read_text(encoding="utf-8") if codex_file.exists() else ""
        updated_text = update_codex_toml(existing_text, MCP_COMMAND)
        if updated_text != existing_text or not codex_file.exists():
            _atomic_write_text(codex_file, updated_text, mode=0o644)
            results["codex"] = True
        else:
            results["codex"] = False

    return results


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    cmd = args[0] if args else "status"

    try:
        if cmd == "start":
            print(json.dumps(start_desktop(), indent=2))
            return 0
        if cmd == "stop":
            print(json.dumps(stop_desktop(), indent=2))
            return 0
        if cmd == "status":
            st = get_status()
            print(json.dumps(st, indent=2))
            return 0 if st["running"] else 1
        if cmd == "info":
            print(json.dumps(get_status(), indent=2))
            return 0
        if cmd == "publish":
            target = args[1] if len(args) > 1 else None
            print(json.dumps(publish_port(target=target), indent=2))
            return 0
        if cmd == "register-mcp":
            print(json.dumps(register_mcp(), indent=2))
            return 0
        if cmd == "_keep-awake":
            port = int(args[1]) if len(args) > 1 else load_config().vnc_port
            return _run_keep_awake_daemon(port)
        print(
            "usage: sbx-desktop <start|stop|status|info|publish [novnc|vnc|PORT]|register-mcp>",
            file=sys.stderr,
        )
        return 2
    except Exception as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
