#!/usr/bin/env python3
"""List visible desktop windows relevant to the current Unreal/Live Coding build."""
import ctypes
from ctypes import wintypes
user = ctypes.windll.user32
rows = []
@ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
def visit(hwnd, _):
    if user.IsWindowVisible(hwnd):
        text = ctypes.create_unicode_buffer(1024)
        user.GetWindowTextW(hwnd, text, len(text))
        if text.value and any(word in text.value for word in ("Live", "HOE", "Unreal")):
            rows.append((hwnd, text.value))
    return True
user.EnumWindows(visit, 0)
for hwnd, title in rows:
    print(str(hwnd) + " " + title)
