"""Extract the delivery ZIP, launch from a relocated path, and close its window."""

import ctypes as ct
from ctypes import wintypes as wt
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from zipfile import ZipFile


PROJECT = Path(__file__).resolve().parents[1]
TITLE = "最后一发 · Last Chamber"


def wait_for_window(process, interpreter):
    user, kernel = ct.windll.user32, ct.windll.kernel32
    user.FindWindowW.argtypes = (wt.LPCWSTR, wt.LPCWSTR)
    user.FindWindowW.restype = wt.HWND
    user.GetWindowThreadProcessId.argtypes = (wt.HWND, ct.POINTER(wt.DWORD))
    kernel.OpenProcess.argtypes = (wt.DWORD, wt.BOOL, wt.DWORD)
    kernel.OpenProcess.restype = wt.HANDLE
    kernel.QueryFullProcessImageNameW.argtypes = (wt.HANDLE, wt.DWORD, wt.LPWSTR, ct.POINTER(wt.DWORD))
    kernel.CloseHandle.argtypes = (wt.HANDLE,)
    deadline = monotonic() + 15
    while monotonic() < deadline and process.poll() is None:
        window = user.FindWindowW(None, TITLE)
        if window:
            pid = wt.DWORD()
            user.GetWindowThreadProcessId(window, ct.byref(pid))
            handle = kernel.OpenProcess(0x1000, False, pid.value)
            if handle:
                try:
                    length = wt.DWORD(32768)
                    path = ct.create_unicode_buffer(length.value)
                    if kernel.QueryFullProcessImageNameW(handle, 0, path, ct.byref(length)):
                        if Path(path.value).resolve() == interpreter.resolve():
                            return window
                finally:
                    kernel.CloseHandle(handle)
        sleep(.05)
    raise AssertionError(f"No game window from the bundled Python. Launcher exit code: {process.poll()}")


def main():
    archive = PROJECT / "dist" / "LastChamber-Windows-x64.zip"
    with TemporaryDirectory() as temp, ZipFile(archive) as bundle:
        assert bundle.testzip() is None, "ZIP integrity check failed"
        temp = Path(temp)
        target = temp / "交付 验证"
        bundle.extractall(target)
        release = target / "LastChamber"
        env = os.environ.copy()
        windows = Path(os.environ.get("SystemRoot", r"C:\Windows"))
        env["PATH"] = os.pathsep.join((str(windows / "System32"), str(windows)))
        env["LOCALAPPDATA"] = str(temp / "appdata")
        for key in ("PYTHONHOME", "PYTHONPATH", "TCL_LIBRARY", "TK_LIBRARY", "VIRTUAL_ENV"):
            env.pop(key, None)
        process = subprocess.Popen([release / "LastChamber.exe"], cwd=temp, env=env)
        try:
            window = wait_for_window(process, release / "runtime" / "bin" / "pythonw.exe")
            user = ct.windll.user32
            user.PostMessageW.argtypes = (wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)
            assert user.PostMessageW(window, 0x0010, 0, 0), "WM_CLOSE could not be delivered"
            assert process.wait(timeout=10) == 0, "Nonzero launcher exit"
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=5)
    print("Portable smoke passed. ZIP CRC checked and bundled Python launched and closed the real game window.")


if __name__ == "__main__":
    main()
