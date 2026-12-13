"""Tk application controller, timed effects, and keyboard / pointer input."""

from collections import deque
from dataclasses import dataclass
from pathlib import Path
from random import Random
from time import monotonic
import tkinter as tk

from . import screens
from .audio import Audio
from .dealer_ai import DealerAI, Difficulty
from .game import MODES, Action, Event, Match, Shot
from .items import Item
from .player import Side
from .statistics import ProfileStore
from .theme import Board
from .windows import dark_title_bar, system_scale


@dataclass
class Effect:
    event: Event
    duration: float
    started: float
    paused: float | None = None

    @property
    def progress(self) -> float:
        current_time = self.paused if self.paused is not None else monotonic()
        return min(1, (current_time - self.started) / self.duration)

    def freeze(self) -> None:
        self.paused = monotonic()

    def resume(self) -> None:
        if self.paused is not None:
            self.started += monotonic() - self.paused
            self.paused = None


class App:
    def __init__(self, root: tk.Tk, assets: Path, store: ProfileStore | None = None, *, seed: int | None = None):
        self.root = root
        self.store = store if store is not None else ProfileStore()
        self.profile = self.store.load()
        self.audio = Audio(assets)
        self.rng = Random(seed)
        self.match: Match | None = None
        self.dealer: DealerAI | None = None
        self.effect: Effect | None = None
        self.events: deque[Event] = deque()
        self.overlays: list[str] = []
        self.log_page = 0
        self.save_error = False
        self.timer: str | None = None
        self.redraw_job: str | None = None

        root.title("最后一发 · Last Chamber")
        root.configure(background="#090a0a")
        root.minsize(864, 540)
        scale = min(1.5, system_scale(), (root.winfo_screenwidth() - 55) / 1280, (root.winfo_screenheight() - 95) / 800)
        width, height = max(864, round(1280 * scale)), max(540, round(800 * scale))
        left = max(0, (root.winfo_screenwidth() - width) // 2)
        top = max(0, (root.winfo_screenheight() - height) // 2 - 16)
        root.geometry(f"{width}x{height}+{left}+{top}")
        self.canvas = tk.Canvas(root, background="#090a0a", highlightthickness=0, takefocus=True)
        self.canvas.pack(fill="both", expand=True)
        self.board = Board(self.canvas, assets)
        if (assets / "last_chamber.ico").is_file():
            try:
                root.iconbitmap(default=str(assets / "last_chamber.ico"))
            except tk.TclError:
                pass
        root.attributes("-fullscreen", self.profile.settings.fullscreen)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.canvas.bind("<Configure>", self._resize)
        self.canvas.bind("<Motion>", self._mouse_move)
        self.canvas.bind("<Leave>", self._mouse_leave)
        self.canvas.bind("<Button-1>", self._mouse_click)
        root.bind("<KeyPress>", self._key)
        root.bind("<Map>", self._dark_chrome)
        self.canvas.focus_set()

    @property
    def overlay(self) -> str:
        return self.overlays[-1] if self.overlays else ""

    @property
    def can_act(self) -> bool:
        if self.match is None or self.overlay or self.effect:
            return False
        state = self.match.view(Side.PLAYER)
        return state.actor is Side.PLAYER and state.winner is None

    def select(self, key: str, value) -> None:
        setattr(self.profile.settings, key, value)
        if key == "fullscreen":
            self.root.attributes("-fullscreen", value)
        if key == "sound" and not value:
            self.audio.stop()
        self._sound("select")
        self._save()
        self.draw()

    def _save(self) -> None:
        try:
            self.store.save(self.profile)
        except OSError:
            self.save_error = True
        else:
            self.save_error = False

    def _sound(self, name: str) -> None:
        self.audio.play(name, self.profile.settings.sound)

    def start_match(self) -> None:
        self._reset_flow()
        self.match = Match(MODES[self.profile.settings.mode], Random(self.rng.getrandbits(64)))
        self.dealer = DealerAI(Difficulty[self.profile.settings.difficulty], Random(self.rng.getrandbits(64)))
        self.events.extend(self.match.history(Side.PLAYER, 1))
        self._advance()

    def go_menu(self) -> None:
        self._reset_flow()
        self.match = None
        self.dealer = None
        self.draw()

    def _reset_flow(self) -> None:
        self._cancel_timer()
        self.events.clear()
        self.effect = None
        self.overlays.clear()
        self._clear_highlight()

    def open_overlay(self, name: str) -> None:
        self._cancel_timer()
        if not self.overlay and self.effect:
            self.effect.freeze()
        self.overlays.append(name)
        if name == "log":
            self.log_page = 0
        self._clear_highlight()
        self.draw()

    def close_overlay(self) -> None:
        if self.overlay == "result":
            self.go_menu()
            return
        if not self.overlays:
            return
        self.overlays.pop()
        self._clear_highlight()
        if self.overlay or self.match is None:
            self.draw()
        elif self.effect:
            self.effect.resume()
            self._tick()
        else:
            self._advance()

    def change_log_page(self, change: int) -> None:
        self.log_page += change
        self.draw()

    def human_action(self, action: Action) -> None:
        if self.can_act and not self.match.view(Side.PLAYER).invalid_reason(action):
            self._apply(Side.PLAYER, action)

    def _dealer_turn(self) -> None:
        state = self.match.view(Side.DEALER)
        self._apply(Side.DEALER, self.dealer.choose(state))

    def _apply(self, actor: Side, action: Action) -> None:
        events = self.match.act(actor, action)
        self.events.extend(event.for_viewer(Side.PLAYER) for event in events if event.kind != "finish")
        winner = self.match.view(Side.PLAYER).winner
        if winner is not None:
            self.profile.stats.record(winner is Side.PLAYER)
            self._save()
        self._advance()

    def _advance(self) -> None:
        if self.events:
            event = self.events.popleft()
            seconds = {"reload": .59, "shot": .67, "item": .53, "skip": .52}[event.kind]
            if self.profile.settings.reduced_motion:
                seconds = .20
            self.effect = Effect(event, seconds, monotonic())
            cue = {"reload": "reload", "item": "item", "skip": "select", "shot": "live" if event.damage else "blank"}[event.kind]
            self._sound(cue)
            self._tick()
            return
        state = self.match.view(Side.PLAYER)
        if state.winner is not None:
            self._sound("win" if state.winner is Side.PLAYER else "lose")
            self.open_overlay("result")
        else:
            self.draw()
            if state.actor is Side.DEALER:
                delay = 130 if self.profile.settings.reduced_motion else 600
                self._schedule(delay, self._dealer_turn)

    def _tick(self) -> None:
        if self.effect.progress >= 1:
            self.effect = None
            self._advance()
        else:
            self.draw()
            delay = 200 if self.profile.settings.reduced_motion else 32
            self._schedule(delay, self._tick)

    def _schedule(self, milliseconds, callback) -> None:
        def run():
            self.timer = None
            callback()

        self._cancel_timer()
        self.timer = self.root.after(milliseconds, run)

    def _cancel_timer(self) -> None:
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None

    def _clear_highlight(self) -> None:
        self.board.focus = self.board.hover = ""

    def _dark_chrome(self, event) -> None:
        if event.widget is self.root:
            dark_title_bar(self.root.winfo_id())

    def _resize(self, _event) -> None:
        if self.redraw_job is None:
            self.redraw_job = self.root.after_idle(self.draw)

    def draw(self) -> None:
        if self.redraw_job is not None:
            self.root.after_cancel(self.redraw_job)
            self.redraw_job = None
        width, height = self.canvas.winfo_width(), self.canvas.winfo_height()
        if width < 2 or height < 2:
            return
        self.board.start(width, height)
        screens.draw(self)

    def _mouse_move(self, event) -> None:
        hit = self.board.hit_at(*self.board.local(event.x, event.y))
        self.canvas.configure(cursor="hand2" if hit and hit.command else "")
        hover = hit.name if hit else ""
        if hover != self.board.hover or self.board.focus:
            self.board.hover = hover
            self.board.focus = ""
            self.draw()

    def _mouse_leave(self, _event) -> None:
        if self.board.hover:
            self.board.hover = ""
            self.draw()

    def _mouse_click(self, event) -> None:
        self.canvas.focus_set()
        hit = self.board.hit_at(*self.board.local(event.x, event.y))
        if hit and hit.command:
            hit.command()

    def _focus_next(self, direction: int) -> None:
        names = [hit.name for hit in self.board.hits if hit.command is not None]
        if names:
            current = self.board.focus
            self.board.focus = names[(names.index(current) + direction) % len(names)] if current in names else names[0 if direction > 0 else -1]
            self.board.hover = ""
            self.draw()

    def _key(self, event):
        key = event.keysym.lower()
        if key == "f11":
            self.select("fullscreen", not self.profile.settings.fullscreen)
        elif key == "escape":
            if self.overlay:
                self.close_overlay()
            elif self.match:
                self.open_overlay("pause")
        elif key in ("tab", "iso_left_tab"):
            self._focus_next(-1 if key == "iso_left_tab" or event.state & 1 else 1)
        elif key in ("return", "kp_enter", "space"):
            focused = next((hit for hit in self.board.hits if hit.name == self.board.focus), None)
            if focused and focused.command:
                focused.command()
            elif key != "space" and self.match is None and not self.overlay:
                self.start_match()
        elif not self.overlay and self.match:
            if key in ("a", "d"):
                self.human_action(Shot.SELF if key == "a" else Shot.OPPONENT)
            elif key in "123456" and len(key) == 1:
                self.human_action(Item(int(key) - 1))
            else:
                return None
        else:
            return None
        return "break"

    def close(self) -> None:
        self._cancel_timer()
        if self.redraw_job is not None:
            self.root.after_cancel(self.redraw_job)
        self.audio.stop()
        self.board.clear_images()
        self.root.destroy()
