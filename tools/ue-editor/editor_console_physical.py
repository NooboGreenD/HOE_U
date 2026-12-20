#!/usr/bin/env python3
"""Dispatch one read-only Python file through the visible Unreal console input."""
import ctypes
from ctypes import wintypes
import json
from pathlib import Path
import subprocess
import sys
import time
from PIL import ImageGrab

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if len(sys.argv) != 2:
    raise SystemExit("Usage: editor_console_physical.py <script.py>")
path = Path(sys.argv[1]).resolve()
if not path.is_relative_to(ROOT) or not path.is_file():
    raise SystemExit("Expected an existing script in the workspace")

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
kernel32.GlobalAlloc.restype = wintypes.HANDLE
kernel32.GlobalLock.argtypes = [wintypes.HANDLE]
kernel32.GlobalLock.restype = ctypes.c_void_p
kernel32.GlobalUnlock.argtypes = [wintypes.HANDLE]
kernel32.GlobalUnlock.restype = wintypes.BOOL
user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
user32.SetClipboardData.restype = wintypes.HANDLE
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.SetForegroundWindow.restype = wintypes.BOOL
user32.GetForegroundWindow.restype = wintypes.HWND
user32.SetProcessDPIAware()
found = []

@ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
def enum_window(hwnd, _):
    if not user32.IsWindowVisible(hwnd):
        return True
    size = user32.GetWindowTextLengthW(hwnd)
    text = ctypes.create_unicode_buffer(size + 1)
    user32.GetWindowTextW(hwnd, text, len(text))
    if "HOE" in text.value and "Unreal Editor" in text.value:
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        found.append((hwnd, pid.value))
    return True

user32.EnumWindows(enum_window, 0)
if len(found) != 1:
    raise SystemExit("Expected exactly one visible project editor: " + repr(found))
hwnd, pid = found[0]
launch = json.loads((ROOT / "HOE/Saved/HoeEditorLaunch.json").read_text(encoding="utf-8"))
if pid != int(launch["pid"]):
    raise SystemExit("Refusing unexpected editor process: " + str(pid))
user32.keybd_event(0x12, 0, 0, 0)
user32.keybd_event(0x12, 0, 2, 0)
user32.SetForegroundWindow(hwnd)
time.sleep(0.5)
if user32.GetForegroundWindow() != hwnd:
    raise SystemExit("The project editor did not receive foreground focus")
# Bottom Cmd input of the main level editor, not the Output Log's secondary input.
origin = wintypes.POINT(260, 1005)
if not user32.ClientToScreen(hwnd, ctypes.byref(origin)):
    raise SystemExit("Could not locate the console input")
out = ROOT / "HOE/Saved/VisualQA/ConsoleDispatcher"
out.mkdir(parents=True, exist_ok=True)
ImageGrab.grab(all_screens=True).save(out / "before.png")
user32.SetCursorPos(origin.x, origin.y)
user32.mouse_event(2, 0, 0, 0, 0)
user32.mouse_event(4, 0, 0, 0, 0)
time.sleep(0.3)

def key(code, down=True):
    flags = 0 if down else 2
    user32.keybd_event(code, 0, flags, 0)

def chord(*codes):
    for code in codes:
        key(code)
    for code in reversed(codes):
        key(code, False)
    time.sleep(0.2)

chord(0x11, 0x41)  # Ctrl+A replaces the text when pasted; never send Delete to the editor.
command = 'py "' + path.as_posix() + '"'
# Use a temporary process-wide clipboard owner, close it before dispatching Enter.
if not user32.OpenClipboard(hwnd):
    raise SystemExit("Could not open the clipboard")
try:
    user32.EmptyClipboard()
    data = ctypes.create_unicode_buffer(command)
    handle = kernel32.GlobalAlloc(0x2002, ctypes.sizeof(data))
    if not handle:
        raise SystemExit("Could not allocate clipboard text")
    pointer = kernel32.GlobalLock(handle)
    if not pointer:
        raise SystemExit("Could not lock clipboard text")
    ctypes.memmove(pointer, data, ctypes.sizeof(data))
    kernel32.GlobalUnlock(handle)
    if not user32.SetClipboardData(13, handle):
        raise SystemExit("Could not set clipboard text")
    handle = None
finally:
    user32.CloseClipboard()
chord(0x11, 0x56)  # Ctrl+V
key(0x0D)
key(0x0D, False)
time.sleep(1)
ImageGrab.grab(all_screens=True).save(out / "after.png")
log = ROOT / "HOE/Saved/Logs/HOE.log"
recent = log.read_text(encoding="utf-8", errors="replace")[-120000:]
print(json.dumps({"pid": pid, "command": command, "command_seen": command in recent,
                  "screenshots": [str(out / "before.png"), str(out / "after.png")]}, ensure_ascii=False))
