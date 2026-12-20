"""Invoke the editor's standard Ctrl+Alt+F11 Live Coding build."""
import ctypes
from ctypes import wintypes
import time
import sys

expected_pid = int(sys.argv[1]) if len(sys.argv) > 1 else None
u = ctypes.WinDLL("user32", use_last_error=True)
u.SetProcessDPIAware()
u.GetForegroundWindow.restype = wintypes.HWND
found = []
@ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
def enum_window(candidate, _):
    pid = wintypes.DWORD()
    u.GetWindowThreadProcessId(candidate, ctypes.byref(pid))
    if (expected_pid is None or pid.value == expected_pid) and u.IsWindowVisible(candidate):
        n = u.GetWindowTextLengthW(candidate)
        title = ctypes.create_unicode_buffer(n + 1)
        u.GetWindowTextW(candidate, title, len(title))
        if "Unreal Editor" in title.value:
            found.append(candidate)
    return True
u.EnumWindows(enum_window, 0)
if len(found) != 1:
    raise RuntimeError("Expected one project editor; pass its PID as an argument")
hwnd = found[0]
u.ShowWindow(hwnd, 9)
u.SetForegroundWindow(hwnd)
time.sleep(0.5)
pid = wintypes.DWORD()
u.GetWindowThreadProcessId(u.GetForegroundWindow(), ctypes.byref(pid))
if expected_pid is not None and pid.value != expected_pid:
    point = wintypes.POINT(500, 10)
    u.ClientToScreen(hwnd, ctypes.byref(point))
    u.SetCursorPos(point.x, point.y)
    u.mouse_event(2, 0, 0, 0, 0)
    u.mouse_event(4, 0, 0, 0, 0)
    time.sleep(0.7)
u.keybd_event(0x11, 0, 0, 0)
u.keybd_event(0x12, 0, 0, 0)
u.keybd_event(0x7A, 0, 0, 0)
u.keybd_event(0x7A, 0, 2, 0)
u.keybd_event(0x12, 0, 2, 0)
u.keybd_event(0x11, 0, 2, 0)
u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
print("Ctrl+Alt+F11 sent to PID", pid.value)
