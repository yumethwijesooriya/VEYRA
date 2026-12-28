import subprocess, sys
from pathlib import Path

WINDOWS = sys.platform == "win32"
KEY, NAME = r"Software\Microsoft\Windows\CurrentVersion\Run", "VEYRA"

def startup_enabled():
    if not WINDOWS:
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY) as k:
            winreg.QueryValueEx(k, NAME)
        return True
    except OSError:
        return False

def set_startup(on):
    import winreg
    exe = Path(sys.executable)
    args = [str(exe)] if getattr(sys, "frozen", False) else [
        str(exe.with_name("pythonw.exe")), str(Path(__file__).parent.parent / "main.py")]
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY, 0, winreg.KEY_SET_VALUE) as k:
        if on:
            winreg.SetValueEx(k, NAME, 0, winreg.REG_SZ, subprocess.list2cmdline(args))
        elif startup_enabled():
            winreg.DeleteValue(k, NAME)
