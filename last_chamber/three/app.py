"""Interactive application, guarded input and a single timed presentation queue."""

from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from random import Random

from panda3d.core import ClockObject, Point2, WindowProperties, loadPrcFileData
from direct.showbase.ShowBase import ShowBase

from ..dealer_ai import DealerAI, Difficulty
from ..game import Match, MODES, Shot
from ..items import Item
from ..player import Side
from ..statistics import ProfileStore
from .menu import Menu, RESOLUTIONS, LEVELS
from .scene import Room, filename

ROOT = Path(__file__).resolve().parents[2]
ACTIVE = ("play", "target", "confirm", "item", "inspect")


class Trial(ShowBase):
    def __init__(self, store=None, seed=None, offscreen=False):
        self.store = store or ProfileStore()
        self.profile = self.store.load()
        self.settings = self.profile.settings
        self.rng = Random(seed)
        width, height = map(int, self.settings.resolution.split("x"))
        loadPrcFileData(
            "",
            f"""window-title 最后一发   /   Last Chamber 3D
win-size {width} {height}
load-display pandagl
textures-power-2 none
sync-video false
show-frame-rate-meter false
model-cache-dir
audio-library-name {"null" if offscreen else "p3openal_audio"}
notify-level warning
""",
        )
        super().__init__(windowType="offscreen" if offscreen else "onscreen")
        if not offscreen:
            clock = ClockObject.getGlobalClock()
            clock.setMode(ClockObject.MLimited)
            clock.setFrameRate(120)
        self.disableMouse()
        self.setBackgroundColor(0.026, 0.032, 0.034)
        self.camLens.setNearFar(0.1, 45)
        self.camLens.setFov(74, 46)
        self.assets = ROOT / "assets"
        self.offscreen = offscreen
        self.save_failed = False
        self.page = "home"
        self.stack = []
        self.hover = self.notice = self.focus = ""
        self.selection = None
        self.event = None
        self.events = deque()
        self.match = None
        self.future = None
        self.worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="Dealer")
        self.elapsed = self.time = self.progress = self.timer = self.notice_time = 0
        self.revision = self.log_page = 0
        self.sounds = {}
        for path in (self.assets / "audio").glob("*.wav"):
            self.sounds[path.stem] = self.loader.loadSfx(filename(path))
        self.hum = self.sounds["ambient"]
        self.hum.setLoop(True)
        self.hum.setVolume(0.37)
        if self.settings.sound:
            self.hum.play()
        self.room = Room(self)
        self.menu = Menu(self)
        if not offscreen:
            self._window()
        self.accept("mouse1", self.click)
        self.accept("escape", self.back)
        self.accept("mouse3", self.back)
        self.accept("enter", self.enter)
        self.accept("f11", self.command, ["fullscreen"])
        self.accept("l", self.on_pick, ["log"])
        for i in range(6):
            self.accept(str(i + 1), self.on_pick, ["item" + str(i)])
        for key, name in (("a", "self"), ("d", "opponent")):
            self.accept(key, self.on_pick, [name])
        self.taskMgr.add(self._tick, "chamber update", sort=12)

    def _window(self):
        props = WindowProperties()
        width, height = map(int, self.settings.resolution.split("x"))
        if self.settings.fullscreen:
            width, height = self.pipe.getDisplayWidth(), self.pipe.getDisplayHeight()
        props.setSize(width, height)
        origin = 0 if self.settings.fullscreen else -2
        props.setOrigin(origin, origin)
        props.setUndecorated(self.settings.fullscreen)
        self.win.requestProperties(props)

    @property
    def ready(self):
        if not self.match or self.event or self.page not in ("play", "target", "confirm", "item"):
            return False
        view = self.match.view(Side.PLAYER)
        return view.winner is None and view.actor is Side.PLAYER

    def save(self):
        try:
            self.store.save(self.profile)
            self.save_failed = False
        except OSError:
            self.save_failed = True

    def play(self, cue):
        if self.settings.sound:
            self.sounds[cue].play()

    def reset(self):
        if self.future:
            self.future.cancel()
        self.future = self.match = self.event = self.selection = None
        self.stack.clear()
        self.events.clear()
        self.elapsed = self.progress = self.timer = 0
        self.hover = self.notice = self.focus = ""
        self.page = "home"

    def start(self):
        self.reset()
        self.match = Match(MODES[self.settings.mode], Random(self.rng.getrandbits(64)))
        self.ai = DealerAI(Difficulty[self.settings.difficulty], Random(self.rng.getrandbits(64)))
        self.page = "play"
        self.events.extend(self.match.history(Side.PLAYER, 1))
        self._advance()

    def _apply(self, actor, action):
        # Commit exactly once. The following animations only read the resulting state.
        records = self.match.act(actor, action)
        self.events.extend(e.for_viewer(Side.PLAYER) for e in records if e.kind != "finish")
        winner = self.match.view(Side.PLAYER).winner
        if winner is not None:
            self.profile.stats.record(winner is Side.PLAYER)
            self.save()
        self.page = "play"
        self.selection = None
        self.notice = self.hover = ""
        self.revision += 1
        self._advance()

    def _advance(self):
        self.event = None
        self.progress = 0
        self.timer = 0
        if self.events:
            e = self.event = self.events.popleft()
            self.duration = (
                0.42
                if self.settings.reduced_motion
                else {"reload": 1.02, "item": 1.14, "skip": 0.77, "shot": 1.01}[e.kind]
            )
            if e.kind == "shot":
                cue = "live" if e.damage else "blank"
            elif e.kind == "item":
                cue = "use" + str(e.item.value)
            else:
                cue = "reload" if e.kind == "reload" else "select"
            self.play(cue)
            return
        state = self.match.view(Side.DEALER)
        if state.winner is not None:
            self.page = "result"
            self.play("win" if state.winner is Side.PLAYER else "lose")
        elif state.actor is Side.DEALER:
            self.future = self.worker.submit(self.ai.choose, state)
        self.play("relay")

    def open_page(self, name):
        self.stack.append(self.page)
        self.page = name
        self.hover = ""
        self.log_page = 0
        self.play("select")

    def back(self):
        if self.page == "result":
            self.reset()
        elif self.page in ("target", "item", "confirm"):
            self.selection = None
            self.page = "play"
        elif self.stack:
            self.page = self.stack.pop()
            self.hover = ""
        elif self.page == "play":
            self.open_page("pause")
        self.menu.hot = ""

    def enter(self):
        if self.page == "home":
            self.start()
        elif self.page in ("confirm", "item"):
            self.command("apply")

    def command(self, key):
        s = self.settings
        if key == "quit":
            self.userExit()
        elif key == "start":
            self.start()
        elif key == "home":
            self.reset()
        elif key == "back":
            self.back()
        elif key in ("rules", "stats", "pause", "leave", "settings"):
            self.open_page(key)
        elif key in ("older", "newer"):
            self.log_page += 1 if key == "older" else -1
        elif key == "apply":
            if self.page in ("confirm", "item") and self.ready and self.selection is not None:
                self._apply(Side.PLAYER, self.selection)
        else:
            if key in MODES:
                s.mode = key
            elif key in Difficulty.__members__:
                s.difficulty = key
            elif key in LEVELS:
                s.quality = key
                self.room.set_quality(key)
            elif key in RESOLUTIONS:
                s.resolution = key
                s.fullscreen = False
                if not self.offscreen:
                    self._window()
            elif key in ("fullscreen", "sound", "probability", "reduced_motion"):
                setattr(s, key, not getattr(s, key))
                if key == "fullscreen" and not self.offscreen:
                    self._window()
                elif key == "sound":
                    if s.sound:
                        self.hum.play()
                    else:
                        for clip in self.sounds.values():
                            clip.stop()
            else:
                return
            self.play("select")
            self.save()

    def on_pick(self, name):
        if self.page not in ("play", "target") or self.event or self.future:
            return
        if name in ("player", "meter", "dealer", "turn", "log"):
            self.focus = name
            self.open_page("log" if name == "log" else "inspect")
            return
        if not self.ready:
            return
        if name == "dial":
            self.page = "target"
        elif name in ("self", "opponent"):
            self.selection = Shot.SELF if name == "self" else Shot.OPPONENT
            self.page = "confirm"
        elif name.startswith("item"):
            item = Item(int(name[-1]))
            reason = self.match.view(Side.PLAYER).invalid_reason(item)
            if reason:
                self.notice = reason
                self.notice_time = 1.2
                return
            self.selection = item
            self.page = "item"
        else:
            return
        self.play("select")

    def click(self):
        if not self.mouseWatcherNode.hasMouse():
            return
        self.dispatch(self.mouseWatcherNode.getMouse())

    def dispatch(self, mouse):
        self.menu.update()
        action = self.menu.hit(mouse)
        if action:
            self.command(action)
        elif self.page in ("play", "target"):
            self.on_pick(self.room.pick(mouse))

    def _tick(self, task):
        mouse = Point2(0.99, -0.99)
        if self.mouseWatcherNode and self.mouseWatcherNode.hasMouse():
            mouse = self.mouseWatcherNode.getMouse()
        self.step(ClockObject.getGlobalClock().getDt(), mouse)
        return task.cont

    def step(self, dt, mouse):
        self.time += dt
        self.notice_time -= dt
        if self.notice_time <= 0:
            self.notice = ""
        if self.match and self.page in ACTIVE:
            if self.match.view(Side.PLAYER).winner is None:
                self.elapsed += dt
            self.timer += dt
            if self.event:
                self.progress = min(1, self.timer / self.duration)
                if self.progress >= 1:
                    self._advance()
            elif (
                self.future
                and self.future.done()
                and self.timer > (0.35 if self.settings.reduced_motion else 0.85)
            ):
                action = self.future.result()
                self.future = None
                self._apply(Side.DEALER, action)
        self.menu.hot = self.menu.hit(mouse)
        self.hover = ""
        if self.page in ("play", "target") and not self.event and not self.menu.hot:
            self.hover = self.room.pick(mouse)
        self.room.frame(min(0.15, dt), self.time, mouse)
        self.menu.update()

    def destroy(self):
        if hasattr(self, "worker"):
            self.worker.shutdown(wait=True, cancel_futures=True)
        if hasattr(self, "room") and self.room.filters:
            self.room.filters.cleanup()
            self.room.filters = None
        super().destroy()
