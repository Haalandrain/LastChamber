"""Exercise the running Tk interface with mouse and keyboard events on Windows."""

import argparse
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic, sleep
import traceback
import tkinter as tk

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))

from last_chamber.interface import App
from last_chamber.items import Item
from last_chamber.player import Side
from last_chamber.statistics import Profile, ProfileStore
from last_chamber.windows import enable_dpi_awareness


def wait_until(root, condition, description, timeout=20):
    deadline = monotonic() + timeout
    while monotonic() < deadline:
        root.update()
        if condition():
            return
        sleep(.02)
    raise AssertionError(f"Timed out waiting for {description}")


def click(app, name):
    hit = next(item for item in app.board.hits if item.name == name)
    assert hit.command is not None, f"{name} is disabled"
    left, top, width, height = hit.box
    x, y = app.board.position(left + width / 2, top + height / 2)
    app.canvas.event_generate("<Button-1>", x=round(x), y=round(y), when="tail")
    app.root.update()


def keypress(app, key):
    app.canvas.event_generate("<KeyPress>", keysym=key, when="tail")
    app.root.update()


def screenshot(app, output, name):
    if output is None:
        return
    output.mkdir(parents=True, exist_ok=True)
    app.root.update()
    x, y = app.canvas.winfo_rootx(), app.canvas.winfo_rooty()
    width, height = app.canvas.winfo_width(), app.canvas.winfo_height()
    target = str(output / (name + ".png")).replace("'", "''")
    capture = (
        "Add-Type -AssemblyName System.Drawing\n"
        "Add-Type 'using System; using System.Runtime.InteropServices; public class CaptureDpi {"
        "[DllImport(\"user32.dll\")] public static extern bool SetProcessDpiAwarenessContext(IntPtr context); }'\n"
        "[CaptureDpi]::SetProcessDpiAwarenessContext([IntPtr](-4)) | Out-Null\n"
        f"$image = [Drawing.Bitmap]::new({width}, {height})\n"
        "$graphics = [Drawing.Graphics]::FromImage($image)\n"
        f"$graphics.CopyFromScreen({x}, {y}, 0, 0, $image.Size)\n"
        f"$image.Save('{target}', [Drawing.Imaging.ImageFormat]::Png)\n"
        "$graphics.Dispose()\n$image.Dispose()\n"
    )
    subprocess.run(["powershell.exe", "-NoProfile", "-Command", capture], check=True)


def exercise(app, store, screenshots):
    root = app.root
    wait_until(root, lambda: bool(app.board.hits), "menu")
    assert root.title().startswith("最后一发")
    if screenshots:
        root.attributes("-topmost", True)
    app.canvas.focus_force()
    screenshot(app, screenshots, "menu")

    click(app, "rules")
    assert app.overlay == "rules"
    screenshot(app, screenshots, "rules")
    keypress(app, "Escape")
    assert app.overlay == ""
    click(app, "settings")
    screenshot(app, screenshots, "settings")
    click(app, "toggle-reduced_motion")
    assert not store.load().settings.reduced_motion
    click(app, "toggle-reduced_motion")
    assert store.load().settings.reduced_motion
    keypress(app, "F11")
    assert app.profile.settings.fullscreen
    wait_until(root, lambda: bool(root.attributes("-fullscreen")), "fullscreen")
    keypress(app, "F11")
    assert not app.profile.settings.fullscreen
    click(app, "close")

    click(app, "mode-quick")
    click(app, "level-HARD")
    click(app, "start")
    wait_until(root, lambda: app.can_act, "first reload")
    initial = app.match.view(Side.PLAYER)
    assert initial.players[Side.PLAYER].maximum == 3
    assert app.dealer.difficulty.name == "HARD"
    screenshot(app, screenshots, "arena")

    keypress(app, "Escape")
    assert app.overlay == "pause"
    click(app, "pause-settings")
    assert app.overlay == "settings"
    keypress(app, "Escape")
    assert app.overlay == "pause"
    keypress(app, "d")
    assert app.match.view(Side.PLAYER) == initial
    click(app, "resume")
    click(app, "log")
    assert app.overlay == "log"
    click(app, "close")

    for item in Item:
        if not app.match.view(Side.PLAYER).invalid_reason(item):
            keypress(app, str(item.value + 1))
            assert app.match.totals.items_used == 1
            wait_until(root, lambda: app.can_act, "item feedback")
            break
    else:
        raise AssertionError("Seeded starting hand must have a usable item")

    keypress(app, "d")
    assert app.match.totals.shots == 1
    while app.overlay != "result":
        wait_until(root, lambda: app.can_act or app.overlay == "result", "AI turn or result")
        if app.overlay != "result":
            assert app.match.totals.shots < 50
            click(app, "shoot-opponent")
    assert store.load().stats.completed == 1
    assert app.match.view(Side.PLAYER).winner is Side.DEALER
    screenshot(app, screenshots, "result")
    previous = app.match
    click(app, "rematch")
    wait_until(root, lambda: app.can_act, "rematch reload")
    assert app.match is not previous and app.match.totals.shots == 0
    assert app.match.view(Side.PLAYER).round_number == 1

    root.geometry("960x600+0+0")
    wait_until(root, lambda: app.canvas.winfo_width() == 960 and app.canvas.winfo_height() == 600, "compact window")
    screenshot(app, screenshots, "arena-960x600")
    keypress(app, "Escape")
    click(app, "leave")
    assert app.overlay == "leave"
    click(app, "cancel-leave")
    assert app.overlay == "pause"
    click(app, "leave")
    click(app, "confirm-leave")
    assert app.match is None and app.overlay == ""
    assert store.load().stats.completed == 1

    app.canvas.focus_force()
    keypress(app, "Tab")
    assert app.board.focus == "rules"
    keypress(app, "Return")
    assert app.overlay == "rules"
    keypress(app, "Escape")

    click(app, "level-EASY")
    click(app, "settings")
    click(app, "toggle-reduced_motion")
    click(app, "close")
    app.rng.seed(0)
    click(app, "start")
    wait_until(root, lambda: app.can_act, "animated reload")
    click(app, "shoot-opponent")
    assert app.effect.event.kind == "shot" and app.effect.duration > .5
    assert not app.can_act
    while app.overlay != "result":
        wait_until(root, lambda: app.can_act or app.overlay == "result", "easy match or result")
        if app.overlay != "result":
            assert app.match.totals.shots < 50
            click(app, "shoot-opponent")
    assert app.match.view(Side.PLAYER).winner is Side.PLAYER
    stats = store.load().stats
    assert (stats.wins, stats.losses, stats.current_streak) == (1, 1, 1)
    screenshot(app, screenshots, "victory")
    return previous.view(Side.PLAYER).round_number, app.match.view(Side.PLAYER).round_number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    errors = []
    with TemporaryDirectory() as temp:
        store = ProfileStore(Path(temp) / "profile.json")
        profile = Profile()
        profile.settings.sound = False
        profile.settings.reduced_motion = True
        store.save(profile)
        enable_dpi_awareness()
        root = tk.Tk()
        root.report_callback_exception = lambda *error: errors.append(error)
        app = App(root, PROJECT / "assets", store, seed=8962)
        root.geometry("1280x800+100+80")
        try:
            defeat_rounds, victory_rounds = exercise(app, store, args.screenshots)
        finally:
            app.close()
            for error in errors:
                traceback.print_exception(*error)
        assert not errors, "Tk reported callback errors"
        print(f"GUI smoke passed. Hard defeat: {defeat_rounds} reloads. Easy victory: {victory_rounds} reloads.")


if __name__ == "__main__":
    main()
