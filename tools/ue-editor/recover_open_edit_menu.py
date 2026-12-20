"""Foreground the one project editor and open its Edit menu without editing anything."""
import ctypes
from ctypes import wintypes
from pathlib import Path
from PIL import ImageGrab
import time

ROOT = Path(__file__).resolve().parents[2]
u = ctypes.WinDLL('user32', use_last_error=True)
u.SetProcessDPIAware()
u.SetForegroundWindow.argtypes = [wintypes.HWND]
u.SetForegroundWindow.restype = wintypes.BOOL
u.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
u.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
u.GetForegroundWindow.restype = wintypes.HWND
found = []
@ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
def enum_window(hwnd, _):
    if not u.IsWindowVisible(hwnd):
        return True
    n = u.GetWindowTextLengthW(hwnd)
    title = ctypes.create_unicode_buffer(n + 1)
    u.GetWindowTextW(hwnd, title, len(title))
    pid = wintypes.DWORD()
    u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if pid.value == 24564 and 'Unreal Editor' in title.value:
        found.append((hwnd, title.value))
    return True
u.EnumWindows(enum_window, 0)
if len(found) != 1:
    raise RuntimeError('Expected exactly one project editor: ' + repr(found))
hwnd, title = found[0]
u.ShowWindow(hwnd, 9)
u.SetForegroundWindow(hwnd)
time.sleep(1)
if u.GetForegroundWindow() != hwnd:
    raise RuntimeError('Project editor did not receive foreground focus')
rect = wintypes.RECT()
u.GetWindowRect(hwnd, ctypes.byref(rect))
print('title', title, 'rect', rect.left, rect.top, rect.right, rect.bottom, flush=True)
# Menu text is in the level editor client area, measured on the full 3200x1080 desktop.
p = wintypes.POINT(120, 20)
u.ClientToScreen(hwnd, ctypes.byref(p))
print('edit_click_screen', p.x, p.y, flush=True)
u.SetCursorPos(p.x, p.y)
u.mouse_event(2, 0, 0, 0, 0)
u.mouse_event(4, 0, 0, 0, 0)
time.sleep(1)
out = ROOT / 'HOE/Saved/VisualQA/MountainSpline/RecoveryEditMenu.png'
ImageGrab.grab(all_screens=True).save(out)
print(out, flush=True)
