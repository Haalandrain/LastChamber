"""Exercise real rendering, world-space ray picks and the application state machine."""

from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from time import sleep
from dataclasses import replace

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / ".deps")]
from panda3d.core import Point2, Filename
from last_chamber.three.app import Trial, ProfileStore, Side, Item, Shot
from last_chamber.ammunition import Magazine, Shell

OUT = ROOT / "docs" / "3D"
NEUTRAL = Point2(0.97, -0.94)


def run(a):
    def frame(count=1, dt=0.07):
        for _ in range(count):
            a.step(dt, NEUTRAL)
            a.graphicsEngine.renderFrame()

    def snap(name):
        frame(2, 0.01)
        assert a.win.saveScreenshot(Filename.fromOsSpecific(str(OUT / (name + ".png"))))

    def press(name):
        a.menu.update()
        _, x, y, w, h = next(button for button in a.menu.controls if button[0] == name)
        a.dispatch(Point2((x + w / 2) / 800 - 1, 1 - (y + h / 2) / 450))

    def pick(name):
        projected = a.room.project(name)
        assert a.room.pick(projected) == name, name
        a.dispatch(projected)

    def wait():
        for _ in range(300):
            if a.ready or a.page == "result":
                frame(3, 0.025)
                return
            frame(dt=0.14)
            if a.future:
                sleep(0.002)
        raise AssertionError("AI did not yield")

    frame(14)
    snap("menu")
    press("settings")
    press("probability")
    assert not a.settings.probability
    press("probability")
    for quality in ("high", "low", "medium"):
        press(quality)
        frame(2)
        assert a.room.quality == quality
    snap("settings")
    press("back")
    press("rules")
    snap("rules")
    press("back")
    press("endurance")
    press("HARD")
    press("start")
    wait()
    frame(9)
    snap("arena")
    for name in a.room.targets:
        point = a.room.project(name)
        assert a.room.pick(point) == name
    for name in ("player", "dealer", "meter", "turn", "log"):
        pick(name)
        frame(12)
        assert a.page == ("log" if name == "log" else "inspect")
        if name in ("meter", "log"):
            snap(name)
        press("back")
        frame(12)
    pick("dial")
    assert a.page == "target"
    pick("self")
    assert a.selection is Shot.SELF
    press("back")
    assert a.match.totals.shots == 0
    # Independent fixtures guarantee all item animations are exercised.
    for item in Item:
        view = a.match.view(Side.PLAYER)
        a.match._magazine = Magazine([Shell.BLANK, Shell.LIVE, Shell.BLANK])
        player = replace(view.players[0], hp=3, stock=(1,) * 6, boosted=False)
        other = replace(view.players[1], cuffed=False)
        a.match._position = replace(
            view, players=(player, other), live=1, blank=2, public_shell=None, private_shell=None
        )
        frame(12)
        pick("item" + str(item.value))
        assert a.page == "item"
        if item is Item.LENS:
            frame(12)
            snap("lens")
        press("apply")
        assert a.event.item is item
        a.on_pick("opponent")
        assert a.page == "play"
        wait()
        assert a.match.view(Side.PLAYER).players[0].stock[item] == 0
    assert a.match.totals.items_used == 6
    a.reset()
    a.settings.mode = "quick"
    for difficulty, seed, winner in [("EASY", 0, Side.PLAYER), ("HARD", 8962, Side.DEALER)]:
        a.settings.difficulty = difficulty
        a.rng.seed(seed)
        a.start()
        wait()
        frame(10)
        pick("dial")
        pick("opponent")
        assert a.page == "confirm"
        snap("confirm")
        press("apply")
        a.enter()
        assert a.match.totals.shots == 1
        a.open_page("pause")
        progress = a.progress
        frame(3)
        assert a.progress == progress and not a.ready
        a.back()
        for turn in range(40):
            wait()
            if a.page == "result":
                break
            a.on_pick("opponent")
            a.enter()
        assert a.page == "result"
        view = a.match.view(Side.PLAYER)
        assert view.winner is winner, (difficulty, view.winner)
        frame(12)
        snap("win" if winner is Side.PLAYER else "loss")
        print(difficulty, view.winner.name, view.round_number, a.match.totals)
        press("start")
        assert a.match.totals.shots == 0
        a.back()
        press("leave")
        press("home")
        assert a.page == "home"
    stats = a.store.load().stats
    assert (stats.wins, stats.losses) == (1, 1)
    print("OK: all 14 world targets, 6 items, all quality settings, pause, logs, outcomes, reset")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    with TemporaryDirectory() as temp:
        app = Trial(ProfileStore(Path(temp) / "profile.json"), seed=113, offscreen=True)
        try:
            run(app)
        finally:
            app.destroy()
