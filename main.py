"""Launch Last Chamber 3D."""

from pathlib import Path
import sys

from last_chamber.windows import enable_dpi_awareness


def main() -> None:
    enable_dpi_awareness()
    local = Path(__file__).resolve().parent / ".deps"
    if local.is_dir() and sys.version_info[:2] == (3, 13):
        sys.path.insert(0, str(local))
    if getattr(sys, "frozen", False):
        from panda3d.core import Filename, getPluginPath

        getPluginPath().prependDirectory(Filename.fromOsSpecific(sys._MEIPASS))
    from last_chamber.three.app import Trial

    Trial().run()


if __name__ == "__main__":
    main()
