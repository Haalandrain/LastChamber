"""Run in a real Windows window. Throughput depends on GPU, driver and power mode."""

import ctypes as ct
from ctypes import wintypes
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / ".deps")]
from last_chamber.windows import enable_dpi_awareness
from last_chamber.three.app import Trial, ProfileStore
from last_chamber.three.menu import RESOLUTIONS, LEVELS


class Counters(ct.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("PageFaultCount", wintypes.DWORD),
        ("PeakWorkingSetSize", ct.c_size_t),
        ("WorkingSetSize", ct.c_size_t),
        ("Remaining", ct.c_size_t * 6),
    ]


def working_set():
    counters = Counters()
    kernel = ct.windll.kernel32
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    handle = kernel.GetCurrentProcess()
    assert ct.windll.psapi.GetProcessMemoryInfo(
        wintypes.HANDLE(handle), ct.byref(counters), ct.sizeof(counters)
    )
    return round(counters.WorkingSetSize / 1048576, 1)


def run(app):
    gsg = app.win.getGsg()
    report = {"gpu": gsg.getDriverRenderer(), "driver": gsg.getDriverVersion(), "samples": []}
    print(report, flush=True)

    def spin(duration):
        start = perf_counter()
        frames = 0
        while perf_counter() - start < duration:
            app.taskMgr.step()
            frames += 1
        return frames, perf_counter() - start

    spin(0.6)
    app.command("fullscreen")
    spin(0.5)
    assert app.win.getProperties().getUndecorated()
    app.command("fullscreen")
    spin(0.5)
    assert not app.win.getProperties().getUndecorated()
    app.messenger.send("enter")
    spin(1.6)
    assert app.ready
    app.messenger.send("d")
    assert app.page == "confirm"
    app.messenger.send("escape")
    assert app.ready
    for size in RESOLUTIONS:
        app.command(size)
        spin(0.35)
        actual = f"{app.win.getXSize()}x{app.win.getYSize()}"
        assert actual == size, actual
        for level in LEVELS:
            app.command(level)
            spin(0.38)
            frames, seconds = spin(2.0)
            entry = dict(
                size=size,
                quality=level,
                frames=frames,
                seconds=round(seconds, 4),
                fps=round(frames / seconds, 1),
                working_set_mib=working_set(),
            )
            print(entry, flush=True)
            report["samples"].append(entry)
    destination = ROOT / "docs" / "3D" / "performance.json"
    destination.parent.mkdir(exist_ok=True)
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")


if __name__ == "__main__":
    enable_dpi_awareness()
    with TemporaryDirectory() as temp:
        app = Trial(ProfileStore(Path(temp) / "profile.json"), seed=113)
        try:
            run(app)
        finally:
            app.destroy()
