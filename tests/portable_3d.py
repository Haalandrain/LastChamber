"""Validate a clean extraction, the packaged app's event loop and settings persistence."""

from ctypes import windll, WINFUNCTYPE
from ctypes import wintypes as wt
import ctypes as ct
import os
import subprocess
from pathlib import Path
from zipfile import ZipFile
import json
from tempfile import TemporaryDirectory
from time import monotonic, sleep

ROOT = Path(__file__).resolve().parents[1]
USER = windll.user32
Callback = WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
USER.GetWindowThreadProcessId.argtypes = [wt.HWND, ct.POINTER(wt.DWORD)]
USER.GetWindowTextW.argtypes = [wt.HWND, wt.LPWSTR, ct.c_int]
USER.IsWindowVisible.argtypes = [wt.HWND]
USER.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]


def get_window(process):
    matches = []

    @Callback
    def visit(hwnd, unused):
        pid = wt.DWORD()
        USER.GetWindowThreadProcessId(hwnd, ct.byref(pid))
        if pid.value == process.pid and USER.IsWindowVisible(hwnd):
            title = ct.create_unicode_buffer(256)
            USER.GetWindowTextW(hwnd, title, len(title))
            matches.append((hwnd, title.value))
        return True

    until = monotonic() + 15
    while monotonic() < until and process.poll() is None:
        matches.clear()
        USER.EnumWindows(visit, 0)
        for hwnd, title in matches:
            if "Last Chamber" in title:
                return hwnd
        sleep(0.1)
    raise AssertionError((matches, process.poll()))


def send_key(hwnd, key):
    scan = USER.MapVirtualKeyW(key, 0)
    assert USER.PostMessageW(hwnd, 0x100, key, 1 | scan << 16)
    assert USER.PostMessageW(hwnd, 0x101, key, 0xC0000001 | scan << 16)
    sleep(0.42)


def run():
    archive = ROOT / "dist" / "LastChamber3D-Windows-x64.zip"
    with TemporaryDirectory() as temp, ZipFile(archive) as z:
        assert z.testzip() is None
        folder = Path(temp) / "中文 目录"
        z.extractall(folder)
        exe = folder / "LastChamber3D" / "LastChamber3D.exe"
        env = os.environ.copy()
        system = Path(os.environ.get("SystemRoot", r"C:\Windows"))
        env["PATH"] = os.pathsep.join([str(system / "System32"), str(system)])
        for key in ("PYTHONHOME", "PYTHONPATH", "VIRTUAL_ENV", "PANDA_PRC_DIR"):
            env.pop(key, None)
        env["LOCALAPPDATA"] = temp
        profile = Path(temp) / "LastChamber" / "profile.json"
        process = subprocess.Popen([exe], env=env, cwd=temp)
        try:
            window = get_window(process)
            sleep(1.6)
            send_key(window, 0x7A)
            assert profile.is_file(), "F11 did not create a settings file"
            assert json.loads(profile.read_text())["settings"]["fullscreen"]
            send_key(window, 0x7A)
            assert not json.loads(profile.read_text())["settings"]["fullscreen"]
            send_key(window, 13)
            sleep(1.4)
            send_key(window, ord("D"))
            send_key(window, 13)
            sleep(2.2)
            assert process.poll() is None
            assert USER.PostMessageW(window, 0x10, 0, 0)
            assert process.wait(timeout=8) == 0
            print(
                "OK: ZIP, relocated EXE, F11 settings round trip, start, target selection, confirm, close."
            )
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=5)


if __name__ == "__main__":
    run()
