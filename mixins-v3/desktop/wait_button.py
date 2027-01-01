#!/usr/bin/env python3
"""Wait until all X11 pointer buttons are released using libX11 XQueryPointer."""

from __future__ import annotations

import ctypes
import os
import sys
import time

# X11 mask bits for Button1Mask..Button5Mask.
BUTTON_MASK = (1 << 8) | (1 << 9) | (1 << 10) | (1 << 11) | (1 << 12)


def _load_x11() -> ctypes.CDLL:
    lib = ctypes.CDLL("libX11.so.6")
    lib.XOpenDisplay.argtypes = [ctypes.c_char_p]
    lib.XOpenDisplay.restype = ctypes.c_void_p
    lib.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
    lib.XDefaultRootWindow.restype = ctypes.c_ulong
    lib.XQueryPointer.argtypes = [
        ctypes.c_void_p,
        ctypes.c_ulong,
        ctypes.POINTER(ctypes.c_ulong),
        ctypes.POINTER(ctypes.c_ulong),
        ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_uint),
    ]
    lib.XQueryPointer.restype = ctypes.c_int
    lib.XCloseDisplay.argtypes = [ctypes.c_void_p]
    lib.XCloseDisplay.restype = ctypes.c_int
    return lib


def wait_for_button_release(
    display: str | None = None,
    timeout: float = 2.0,
    poll_interval: float = 0.01,
) -> bool:
    """Return True once no pointer button is held, False on timeout."""
    disp_name = display if display is not None else os.environ.get("DISPLAY")
    if not disp_name:
        raise RuntimeError("DISPLAY is not set")

    lib = _load_x11()
    dpy = lib.XOpenDisplay(disp_name.encode("utf-8"))
    if not dpy:
        raise RuntimeError(f"failed to open X display {disp_name!r}")

    try:
        root = lib.XDefaultRootWindow(dpy)
        root_ret = ctypes.c_ulong()
        child_ret = ctypes.c_ulong()
        root_x = ctypes.c_int()
        root_y = ctypes.c_int()
        win_x = ctypes.c_int()
        win_y = ctypes.c_int()
        mask = ctypes.c_uint()

        deadline = time.monotonic() + max(0.0, timeout)
        while True:
            ok = lib.XQueryPointer(
                dpy,
                root,
                ctypes.byref(root_ret),
                ctypes.byref(child_ret),
                ctypes.byref(root_x),
                ctypes.byref(root_y),
                ctypes.byref(win_x),
                ctypes.byref(win_y),
                ctypes.byref(mask),
            )
            if not ok:
                return False
            if (mask.value & BUTTON_MASK) == 0:
                return True
            if time.monotonic() >= deadline:
                return False
            time.sleep(poll_interval)
    finally:
        lib.XCloseDisplay(dpy)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    timeout = 2.0
    if args:
        try:
            timeout = float(args[0])
        except ValueError:
            print(f"invalid timeout: {args[0]!r}", file=sys.stderr)
            return 2
    try:
        released = wait_for_button_release(timeout=timeout)
    except Exception as exc:
        print(f"wait_button: {exc}", file=sys.stderr)
        return 1
    return 0 if released else 1


if __name__ == "__main__":
    raise SystemExit(main())
