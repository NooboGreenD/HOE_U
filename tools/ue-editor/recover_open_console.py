"""Open the project editor command console without touching viewport selection."""
import ctypes
from ctypes import wintypes
from pathlib import Path
from PIL import ImageGrab
import time
ROOT = Path(__file__).resolve().parents[2]
u = ctypes.WinDLL('user32', use_last_error=True)
u.SetProcessDPIAware()
u.GetForegroundWindow.restype = wintypes.HWND
found = []
@ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
def enum_window(hwnd, _):
    pid = wintypes.DWORD()
    u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if pid.value == 24564 and u.IsWindowVisible(hwnd):
        n = u.GetWindowTextLengthW(hwnd)
        title = ctypes.create_unicode_buffer(n + 1)
        u.GetWindowTextW(hwnd, title, len(title))
        if 'Unreal Editor' in title.value:
            found.append(hwnd)
    return True
u.EnumWindows(enum_window, 0)
if len(found) != 1:
    raise RuntimeError(repr(found))
u.ShowWindow(found[0], 9)
u.SetForegroundWindow(found[0])
time.sleep(1)
u.keybd_event(0xC0, 0, 0, 0)
u.keybd_event(0xC0, 0, 2, 0)
time.sleep(1)
out = ROOT / 'HOE/Saved/VisualQA/MountainSpline/RecoveryConsole.png'
ImageGrab.grab(all_screens=True).save(out)
print(out)
