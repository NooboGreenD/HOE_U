"""Click the visibly confirmed Undo Delete Actors menu item once; never save."""
import ctypes
from ctypes import wintypes
from pathlib import Path
from PIL import ImageGrab
import time

ROOT = Path(__file__).resolve().parents[2]
u = ctypes.WinDLL('user32', use_last_error=True)
u.SetProcessDPIAware()
u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
u.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
u.GetForegroundWindow.restype = wintypes.HWND
found = []
@ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
def enum_window(hwnd, _):
    if not u.IsWindowVisible(hwnd):
        return True
    pid = wintypes.DWORD()
    u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if pid.value == 24564:
        n = u.GetWindowTextLengthW(hwnd)
        title = ctypes.create_unicode_buffer(n + 1)
        u.GetWindowTextW(hwnd, title, len(title))
        if 'Unreal Editor' in title.value:
            found.append(hwnd)
    return True
u.EnumWindows(enum_window, 0)
if len(found) != 1 or u.GetForegroundWindow() != found[0]:
    raise RuntimeError('Expected the already foregrounded project editor with Edit menu open')
# RecoveryEditMenu.png confirms that Ctrl+Z is exactly "Undo: Delete Actors".
# The focused window receives the shortcut; no viewport selection or deletion is sent.
print('dispatch_confirmed_ctrl_z', flush=True)
u.keybd_event(0x11, 0, 0, 0)
u.keybd_event(0x5A, 0, 0, 0)
u.keybd_event(0x5A, 0, 2, 0)
u.keybd_event(0x11, 0, 2, 0)
time.sleep(150)
out = ROOT / 'HOE/Saved/VisualQA/MountainSpline/AfterUndoDelete.png'
ImageGrab.grab(all_screens=True).save(out)
print(out, flush=True)
print((ROOT / 'HOE/Saved/Logs/HOE.log').read_text(encoding='utf-8', errors='replace')[-5000:], flush=True)
