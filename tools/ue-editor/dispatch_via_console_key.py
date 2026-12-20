"""Run a workspace Python file through the editor's tilde console."""
import ctypes
from ctypes import wintypes
from pathlib import Path
import sys
import time

root = Path(__file__).resolve().parents[2]
if len(sys.argv) not in (2, 3):
    raise SystemExit("Usage: dispatch_via_console_key.py <script.py> [editor_pid]")
script = Path(sys.argv[1]).resolve()
expected_pid = int(sys.argv[2]) if len(sys.argv) > 2 else None
if not script.is_relative_to(root) or not script.is_file():
    raise SystemExit("Expected an existing script inside the workspace")
u = ctypes.WinDLL("user32", use_last_error=True)
u.SetProcessDPIAware()
u.GetForegroundWindow.restype = wintypes.HWND
found = []
@ctypes.WINFUNCTYPE(ctypes.wintypes.BOOL, ctypes.wintypes.HWND, ctypes.wintypes.LPARAM)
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
    raise RuntimeError("Expected one project editor: " + repr(found))
hwnd = found[0]
u.ShowWindow(hwnd, 9)
u.SetForegroundWindow(hwnd)
time.sleep(0.5)
pid = wintypes.DWORD()
u.GetWindowThreadProcessId(u.GetForegroundWindow(), ctypes.byref(pid))
if expected_pid is not None and pid.value != expected_pid:
    title_point = wintypes.POINT(500, 10)
    u.ClientToScreen(hwnd, ctypes.byref(title_point))
    u.SetCursorPos(title_point.x, title_point.y)
    u.mouse_event(2, 0, 0, 0, 0)
    u.mouse_event(4, 0, 0, 0, 0)
    time.sleep(0.7)
    u.GetWindowThreadProcessId(u.GetForegroundWindow(), ctypes.byref(pid))
    if expected_pid is not None and pid.value != expected_pid:
        raise RuntimeError("Project editor is not foreground: " + str(pid.value))
rect = wintypes.RECT()
u.GetWindowRect(hwnd, ctypes.byref(rect))
print("editor_rect", rect.left, rect.top, rect.right, rect.bottom)
# Focus the viewport, then let Unreal create and focus its own console field.
point = wintypes.POINT(750, 400)
u.ClientToScreen(hwnd, ctypes.byref(point))
u.SetCursorPos(point.x, point.y)
u.mouse_event(2, 0, 0, 0, 0)
u.mouse_event(4, 0, 0, 0, 0)
time.sleep(0.2)
u.keybd_event(0xC0, 0, 0, 0)
u.keybd_event(0xC0, 0, 2, 0)
time.sleep(0.6)
command = 'py "' + script.as_posix() + '"'
for char in command:
    u.keybd_event(0, ord(char), 0x0004, 0)
    u.keybd_event(0, ord(char), 0x0004 | 0x0002, 0)
    time.sleep(0.008)
u.keybd_event(0x0D, 0, 0, 0)
u.keybd_event(0x0D, 0, 2, 0)
print(command)
