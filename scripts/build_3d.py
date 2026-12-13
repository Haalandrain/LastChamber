"""Create a relocatable Windows desktop build from the active CPython environment."""

from pathlib import Path
import shutil
import sys
from importlib.metadata import distribution

ROOT = Path(__file__).resolve().parents[1]
if (ROOT / ".deps").is_dir():
    sys.path.insert(0, str(ROOT / ".deps"))

import panda3d
import PyInstaller.__main__


def build():
    engine = Path(panda3d.__file__).parent
    target = ROOT / "dist" / "LastChamber3D"
    console = "--debug-console" in sys.argv
    args = [
        "--noconfirm",
        "--onedir",
        "--console" if console else "--windowed",
        "--name",
        "LastChamber3D",
        "--specpath",
        str(ROOT / "build"),
        "--workpath",
        str(ROOT / "build" / "freeze"),
        "--distpath",
        str(ROOT / "dist"),
        "--icon",
        str(ROOT / "assets" / "last_chamber.ico"),
        "--paths",
        str(ROOT),
        "--paths",
        str(engine.parent),
        "--log-level",
        "WARN",
        "--exclude-module",
        "tkinter",
        "--exclude-module",
        "numpy",
    ]
    for part in ("audio", "models", "surface", "shaders"):
        args += ["--add-data", f"{ROOT / 'assets' / part}:assets/{part}"]
    args += ["--add-data", f"{ROOT / 'assets' / 'last_chamber.ico'}:assets"]
    for dll in ("libpandagl.dll", "libp3openal_audio.dll"):
        args += ["--add-binary", f"{engine / dll}:."]
    PyInstaller.__main__.run([*args, str(ROOT / "main.py")])
    if console:
        return
    licenses = target / "licenses"
    licenses.mkdir(exist_ok=True)
    for package in ("panda3d", "pillow"):
        dist = distribution(package)
        for file in dist.files:
            if "license" in file.name.lower() and ".dist-info" in str(file):
                shutil.copyfile(dist.locate_file(file), licenses / (package + "-" + file.name))
    shutil.copyfile(Path(sys.base_prefix) / "LICENSE.txt", licenses / "Python.txt")
    (target / "启动说明.txt").write_text(
        "最后一发 · 3D 版\n\n请完整解压文件夹，双击 LastChamber3D.exe。\n"
        "保留同目录下的 _internal。建议使用带独立显卡的 Windows 10/11 x64 电脑。\n"
        "点击脉冲盘选择目标，或按 A / D 选择目标。Enter 确认，右键取消。\n"
        "1–6 选择道具，L 打开日志，Esc 暂停，F11 切换全屏。\n",
        encoding="utf-8-sig",
    )
    print(
        shutil.make_archive(
            str(target) + "-Windows-x64", "zip", root_dir=target.parent, base_dir=target.name
        )
    )


if __name__ == "__main__":
    build()
