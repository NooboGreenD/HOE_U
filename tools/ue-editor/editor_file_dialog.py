#!/usr/bin/env python3
"""Select a Python file in Unreal's native file picker using ordinary keyboard input."""
import ctypes
import sys
import time
from ctypes import wintypes

u = ctypes.WinDLL("user32", use_last_error=True)
dialog = u.FindWindowW(None, "Выполнить сценарий Python")
if not dialog:
    raise RuntimeError("Unreal Python file picker is not open")
EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
edits = []

def collect(hwnd, _):
    cls = ctypes.create_unicode_buffer(64)
    u.GetClassNameW(hwnd, cls, 64)
    if cls.value == "Edit":
        edits.append(hwnd)
    return True

u.EnumChildWindows(dialog, EnumProc(collect), 0)
if not edits:
    raise RuntimeError("File-name edit was not found")
u.SetForegroundWindow(dialog)
time.sleep(0.2)
rect = wintypes.RECT()
u.GetWindowRect(edits[0], ctypes.byref(rect))
u.SetCursorPos((rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2)
u.mouse_event(0x0002, 0, 0, 0, 0)
u.mouse_event(0x0004, 0, 0, 0, 0)

class KeyInput(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]
class InputUnion(ctypes.Union):
    _fields_ = [("ki", KeyInput), ("padding", ctypes.c_byte * 32)]
class Input(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("union", InputUnion)]

def send(vk, scan=0, flags=0):
    item = Input(type=1, union=InputUnion(ki=KeyInput(vk, scan, flags, 0, None)))
    if u.SendInput(1, ctypes.byref(item), ctypes.sizeof(item)) != 1:
        raise ctypes.WinError(ctypes.get_last_error())

def key(vk, down=True):
    send(vk, flags=0 if down else 2)

send(0x11)  # Ctrl
key(0x41)   # A
key(0x41, False)
send(0x11, flags=2)
for c in sys.argv[1]:
    code = ord(c)
    send(0, code, 4)
    send(0, code, 6)
key(0x0D)
key(0x0D, False)
print("Selected:", sys.argv[1])
