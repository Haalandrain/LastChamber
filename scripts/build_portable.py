"""Build the offline Windows x64 app with an installed MSYS2 MinGW Python 3.10."""

import argparse
from pathlib import Path
from shutil import copyfile, copytree, ignore_patterns, make_archive, which
from stat import S_IREAD, S_IWRITE
import subprocess
import sys


PROJECT = Path(__file__).resolve().parents[1]
EXCLUDED = ignore_patterns("__pycache__", "*.pyc", "*.pyo")
DLLS = (
    "libpython3.10.dll", "libgcc_s_seh-1.dll", "libwinpthread-1.dll",
    "libffi-8.dll", "tcl86.dll", "tk86.dll", "zlib1.dll",
)
EXTENSIONS = {
    "_bisect", "_ctypes", "_json", "_multibytecodec", "_opcode", "_random", "_sha512", "_struct",
    "_tkinter", "_winapi", "math", "winsound", "zlib",
}


def copy_writable(source, target):
    target = Path(target)
    if target.exists():
        target.chmod(S_IREAD | S_IWRITE)
    return copyfile(source, target)


def copy_runtime(prefix: Path, runtime: Path) -> None:
    source_stdlib = prefix / "lib" / "python3.10"
    target_stdlib = runtime / "lib" / "python3.10"
    dynload = target_stdlib / "lib-dynload"
    dynload.mkdir(parents=True, exist_ok=True)
    for path in source_stdlib.glob("*.py"):
        copy_writable(path, target_stdlib / path.name)
    for name in ("collections", "ctypes", "encodings", "importlib", "json", "tkinter", "urllib"):
        copytree(source_stdlib / name, target_stdlib / name, dirs_exist_ok=True, ignore=EXCLUDED, copy_function=copy_writable)
    for path in (source_stdlib / "lib-dynload").glob("*.pyd"):
        module = path.name.split(".", 1)[0]
        if module in EXTENSIONS or module.startswith("_codecs_"):
            copy_writable(path, dynload / path.name)

    binaries = runtime / "bin"
    binaries.mkdir(parents=True, exist_ok=True)
    for name in ("pythonw.exe", *DLLS):
        copy_writable(prefix / "bin" / name, binaries / name)
    for name in ("tcl8.6", "tk8.6"):
        copytree(prefix / "lib" / name, runtime / "lib" / name, dirs_exist_ok=True, copy_function=copy_writable)

    licenses = runtime / "licenses"
    licenses.mkdir(parents=True, exist_ok=True)
    copy_writable(source_stdlib / "LICENSE.txt", licenses / "Python.txt")
    copy_writable(prefix / "lib" / "tk8.6" / "demos" / "license.terms", licenses / "Tcl-Tk.txt")
    for package in ("gcc-libs", "libffi", "winpthreads", "zlib"):
        copytree(prefix / "share" / "licenses" / package, licenses / package, dirs_exist_ok=True, copy_function=copy_writable)


def build(prefix: Path) -> Path:
    dist = PROJECT / "dist"
    release = dist / "LastChamber"
    app = release / "app"
    app.mkdir(parents=True, exist_ok=True)
    copy_writable(PROJECT / "main.py", app / "main.py")
    copytree(PROJECT / "last_chamber", app / "last_chamber", dirs_exist_ok=True, ignore=EXCLUDED, copy_function=copy_writable)
    copytree(PROJECT / "assets", app / "assets", dirs_exist_ok=True, ignore=ignore_patterns("steel_room.png"), copy_function=copy_writable)
    (release / "README.txt").write_text(
        "最后一发 · Last Chamber\n\n"
        "解压整个 LastChamber 文件夹，然后双击 LastChamber.exe。"
        "保留同目录的 app 和 runtime 文件夹。\n\n"
        "D 对准庄家，A 对准自己，1–6 使用道具，Esc 暂停，F11 切换全屏。"
        "在主菜单点击「规则」可查看所有玩法说明。\n\n"
        "运行时与许可位于 runtime 文件夹。游戏设置和战绩保存在 %LOCALAPPDATA%\\LastChamber。\n",
        encoding="utf-8-sig",
    )
    copy_runtime(prefix, release / "runtime")

    cc = prefix / "bin" / "gcc.exe"
    if not cc.is_file():
        cc = which("gcc")
    if cc is None:
        raise FileNotFoundError("MinGW-w64 gcc.exe")
    scratch = PROJECT / "build"
    scratch.mkdir(exist_ok=True)
    resource = scratch / "launcher.rc"
    resource.write_text('101 ICON "last_chamber.ico"\n', encoding="ascii")
    obj = scratch / "launcher.res.o"
    compiler = prefix / "bin" / "windres.exe"
    subprocess.run([compiler, "-I", PROJECT / "assets", resource, "-O", "coff", "-o", obj], check=True)
    subprocess.run([
        cc, "-municode", "-mwindows", "-Os", "-Wall", "-Wextra", "-s",
        PROJECT / "scripts" / "launcher.c", obj, "-o", release / "LastChamber.exe",
    ], check=True)
    return Path(make_archive(str(dist / "LastChamber-Windows-x64"), "zip", root_dir=dist, base_dir=release.name))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prefix", type=Path, default=Path(sys.base_prefix), help="MSYS2 MinGW64 installation prefix")
    args = parser.parse_args()
    print(build(args.prefix.resolve()))


if __name__ == "__main__":
    main()
