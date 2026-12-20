"""Type one Python command into the visible Unreal console input.

Safety: no clipboard, no Ctrl+A, no Delete and no viewport selection. Only the
known project editor is foregrounded, and its visibly measured Cmd field is used.
"""
import ctypes
from ctypes import wintypes
import json
from pathlib import Path
import sys
import time
from PIL import ImageGrab

ROOT = Path(__file__).resolve().parents[2]
if len(sys.argv) != 2:
    raise SystemExit('Usage: recover_dispatch.py <script.py>')
script = Path(sys.argv[1]).resolve()
if not script.is_relative_to(ROOT) or not script.is_file():
    raise SystemExit('Expected an existing script inside the workspace')
u = ctypes.WinDLL('user32', use_last_error=True)
u.SetProcessDPIAware()
u.GetForegroundWindow.restype = wintypes.HWND
found = []
@ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
def enum_window(candidate, _):
    pid = wintypes.DWORD()
    u.GetWindowThreadProcessId(candidate, ctypes.byref(pid))
    if pid.value == 24564 and u.IsWindowVisible(candidate):
        n = u.GetWindowTextLengthW(candidate)
        title = ctypes.create_unicode_buffer(n + 1)
        u.GetWindowTextW(candidate, title, len(title))
        if 'Unreal Editor' in title.value:
            found.append(candidate)
    return True
u.EnumWindows(enum_window, 0)
if len(found) != 1:
    raise RuntimeError('Expected one project editor: ' + repr(found))
hwnd = found[0]
u.ShowWindow(hwnd, 9)
u.SetForegroundWindow(hwnd)
# Console commands are ASCII; prevent a Russian keyboard layout from turning `py` into `зн`.
u.LoadKeyboardLayoutW.restype = wintypes.HKL
u.ActivateKeyboardLayout.restype = wintypes.HKL
english = u.LoadKeyboardLayoutW('00000409', 1)
if english:
    u.ActivateKeyboardLayout(english, 0)
time.sleep(0.5)
pid = wintypes.DWORD()
u.GetWindowThreadProcessId(u.GetForegroundWindow(), ctypes.byref(pid))
if pid.value != 24564:
    title_point = wintypes.POINT(500, 10)
    u.ClientToScreen(hwnd, ctypes.byref(title_point))
    u.SetCursorPos(title_point.x, title_point.y)
    u.mouse_event(2, 0, 0, 0, 0)
    u.mouse_event(4, 0, 0, 0, 0)
    time.sleep(0.7)
    u.GetWindowThreadProcessId(u.GetForegroundWindow(), ctypes.byref(pid))
    if pid.value != 24564:
        raise RuntimeError('Project editor is not foreground: ' + str(pid.value))
# Open Unreal's console with its layout-independent OEM tilde key. This does
# not depend on whether the Output Log or Content Browser is currently docked.
window_rect = wintypes.RECT()
u.GetWindowRect(hwnd, ctypes.byref(window_rect))
screen_height = u.GetSystemMetrics(1)
original_window_top = window_rect.top
if window_rect.bottom > screen_height - 10:
    # Temporarily expose the off-screen drawer, then restore the owner's window
    # position after Enter has been delivered.
    u.SetWindowPos(hwnd, 0, window_rect.left, -240, 0, 0, 0x0001 | 0x0002)
    time.sleep(0.5)
client_rect = wintypes.RECT()
u.GetClientRect(hwnd, ctypes.byref(client_rect))
# The Output Log button is the second bottom-left drawer button.
console_button = wintypes.POINT(249, client_rect.bottom - 19)
u.ClientToScreen(hwnd, ctypes.byref(console_button))
u.SetCursorPos(console_button.x, console_button.y)
u.mouse_event(2, 0, 0, 0, 0)
u.mouse_event(4, 0, 0, 0, 0)
time.sleep(0.7)
u.keybd_event(0, 0x29, 0x0008, 0)  # Hardware tilde scan code, independent of layout.
u.keybd_event(0, 0x29, 0x0008 | 0x0002, 0)
time.sleep(0.6)
command = 'py "' + script.as_posix() + '"'
for char in command:
    u.keybd_event(0, ord(char), 0x0004, 0)  # KEYEVENTF_UNICODE
    u.keybd_event(0, ord(char), 0x0004 | 0x0002, 0)
    time.sleep(0.008)
time.sleep(0.2)
u.keybd_event(0x0D, 0, 0, 0)
u.keybd_event(0x0D, 0, 2, 0)
time.sleep(2)
u.SetWindowPos(hwnd, 0, window_rect.left, original_window_top, 0, 0, 0x0001 | 0x0002)
time.sleep(0.3)
out = ROOT / 'HOE/Saved/VisualQA/MountainSpline/RecoveryDispatch.png'
ImageGrab.grab(all_screens=True).save(out)
print(json.dumps({'command': command, 'screenshot': str(out)}, ensure_ascii=False))
