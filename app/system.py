
import asyncio
import ctypes
import subprocess
import sys
from pathlib import Path

WINDOWS = sys.platform == "win32"
KEY, NAME = r"Software\Microsoft\Windows\CurrentVersion\Run", "VEYRA"
STARTUP_TASK_ID = "VEYRAStartup"


def is_msix():
    """Check whether this process has an MSIX package identity."""
    if not WINDOWS:
        return False

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    get_package = kernel32.GetCurrentPackageFullName
    get_package.argtypes = [
        ctypes.POINTER(ctypes.c_uint32),
        ctypes.c_wchar_p,
    ]
    get_package.restype = ctypes.c_uint32

    length = ctypes.c_uint32(0)
    result = get_package(ctypes.byref(length), None)

    # ERROR_INSUFFICIENT_BUFFER means a package identity exists.
    return result in (0, 122)


async def _get_startup_task():
    from winrt.windows.applicationmodel import StartupTask
    return await StartupTask.get_async(STARTUP_TASK_ID)


def _run_async(coro):
    return asyncio.run(coro)


def _msix_startup_enabled():
    from winrt.windows.applicationmodel import StartupTaskState

    task = _run_async(_get_startup_task())
    return task.state in (
        StartupTaskState.ENABLED,
        StartupTaskState.ENABLED_BY_POLICY,
    )


def startup_enabled():
    if not WINDOWS:
        return False

    if is_msix():
        return _msix_startup_enabled()

    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY) as key:
            winreg.QueryValueEx(key, NAME)
        return True
    except OSError:
        return False


async def _set_msix_startup(on):
    from winrt.windows.applicationmodel import StartupTask, StartupTaskState

    task = await StartupTask.get_async(STARTUP_TASK_ID)

    if on:
        state = await task.request_enable_async()

        if state not in (
            StartupTaskState.ENABLED,
            StartupTaskState.ENABLED_BY_POLICY,
        ):
            raise RuntimeError(
                f"Windows did not enable VEYRA startup. Current state: {state}"
            )
    else:
        task.disable()


def set_startup(on):
    if not WINDOWS:
        raise OSError("Startup configuration is only supported on Windows.")

    if is_msix():
        _run_async(_set_msix_startup(on))
        return

    import winreg

    exe = Path(sys.executable)
    args = [str(exe)] if getattr(sys, "frozen", False) else [
        str(exe.with_name("pythonw.exe")),
        str(Path(__file__).parent.parent / "main.py"),
    ]

    with winreg.OpenKey(
        winreg.HKEY_CURRENT_USER,
        KEY,
        0,
        winreg.KEY_SET_VALUE,
    ) as key:
        if on:
            winreg.SetValueEx(
                key,
                NAME,
                0,
                winreg.REG_SZ,
                subprocess.list2cmdline(args),
            )
        elif startup_enabled():
            winreg.DeleteValue(key, NAME)
