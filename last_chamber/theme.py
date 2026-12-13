"""Design tokens, responsive canvas primitives, and small UI illustrations."""

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import tkinter as tk
import tkinter.font as tkfont
from typing import Callable

from .items import Item


WIDTH, HEIGHT = 1280, 800
BG = "#0e1011"
PLATE = "#161919"
PANEL = "#1c1e1d"
LIGHT_PANEL = "#262927"
LINE = "#383b36"
TEXT = "#f0e8d8"
MUTED = "#b0ad9e"
DIM = "#92958b"
AMBER = "#e6b675"
RED = "#d6765f"
RUST = "#9c3e2c"
TEAL = "#9bbcb4"


@dataclass
class Hit:
    name: str
    box: tuple[float, float, float, float]
    command: Callable[[], None] | None
    hint: str = ""

    def contains(self, px: float, py: float) -> bool:
        x, y, width, height = self.box
        return x <= px < x + width and y <= py < y + height


class Board:
    def __init__(self, canvas: tk.Canvas, assets: Path):
        self.canvas = canvas
        self.assets = assets
        self.scale = 1.0
        self.xoff = self.yoff = 0
        self.hits: list[Hit] = []
        self.hover = ""
        self.focus = ""
        self._frame_images: list[tk.PhotoImage] = []
        self.display_sizes = {
            name: sorted(int(file.stem.rsplit("-", 1)[1]) for file in (assets / "display").glob(f"{name}-*.png"))
            for name in ("arena", "menu")
        }
        families = set(tkfont.families(canvas))
        self.zh = next((font for font in ("Microsoft YaHei UI", "Microsoft YaHei", "Noto Sans CJK SC") if font in families), "TkDefaultFont")
        self.latin = "Bahnschrift" if "Bahnschrift" in families else "Arial"

    def start(self, width: int, height: int) -> None:
        self.scale = min(width / WIDTH, height / HEIGHT, 1.5)
        self.xoff = (width - WIDTH * self.scale) / 2
        self.yoff = (height - HEIGHT * self.scale) / 2
        self.canvas.delete("all")
        self.hits.clear()
        self._frame_images.clear()

    def local(self, x: float, y: float) -> tuple[float, float]:
        return (x - self.xoff) / self.scale, (y - self.yoff) / self.scale

    def position(self, x: float, y: float) -> tuple[float, float]:
        return self.xoff + x * self.scale, self.yoff + y * self.scale

    def point_list(self, coords):
        return tuple(value for index in range(0, len(coords), 2) for value in self.position(*coords[index:index + 2]))

    def hit_at(self, x: float, y: float) -> Hit | None:
        return next((hit for hit in reversed(self.hits) if hit.contains(x, y)), None)

    def rect(self, x, y, w, h, fill="", border="", *, stroke=1, stipple="") -> None:
        self.canvas.create_rectangle(
            *self.position(x, y), *self.position(x + w, y + h),
            fill=fill, outline=border, width=max(1, self.scale * stroke), stipple=stipple,
        )

    def oval(self, x, y, w, h, fill="", border="", *, stroke=1) -> None:
        self.canvas.create_oval(
            *self.position(x, y), *self.position(x + w, y + h),
            fill=fill, outline=border, width=max(1, self.scale * stroke),
        )

    def polygon(self, coords, fill="", border="", *, stroke=1) -> None:
        self.canvas.create_polygon(
            *self.point_list(coords), fill=fill, outline=border, width=max(1, self.scale * stroke),
        )

    def line(self, *coords, color=LINE, stroke=1) -> None:
        self.canvas.create_line(
            *self.point_list(coords), fill=color, width=max(1, self.scale * stroke), capstyle="round", joinstyle="round",
        )

    def text(self, x, y, value, *, size=16, color=TEXT, bold=False, anchor="nw", width=None, latin=False) -> None:
        family = self.latin if latin else self.zh
        pixels = max(1, round(size * self.scale))
        options = {"width": round(width * self.scale)} if width else {}
        self.canvas.create_text(
            *self.position(x, y), text=value, fill=color, anchor=anchor,
            font=(family, -pixels, "bold" if bold else "normal"), **options,
        )

    @lru_cache(maxsize=16)
    def _source(self, name: str, size: int) -> tk.PhotoImage:
        return tk.PhotoImage(master=self.canvas, file=str(self.assets / "display" / f"{name}-{size}.png"))

    @lru_cache(maxsize=10)
    def _art_crop(self, name: str, size: int, width: int, height: int) -> tk.PhotoImage:
        source = self._source(name, size)
        left = max(0, (source.width() - width) // 2)
        top = max(0, (source.height() - height) // 2)
        image = tk.PhotoImage(master=self.canvas)
        self.canvas.tk.call(
            image, "copy", source, "-from", left, top,
            min(left + width, source.width()), min(top + height, source.height()),
        )
        return image

    def clear_images(self) -> None:
        self._frame_images.clear()
        self._art_crop.cache_clear()
        self._source.cache_clear()

    def art(self, name: str, x: int, y: int, w: int, h: int) -> None:
        sizes = self.display_sizes[name]
        if not sizes:
            self.rect(x, y, w, h, "#24231f")
            return
        left, top = self.position(x, y)
        right, bottom = self.position(x + w, y + h)
        width, height = max(1, round(right) - round(left)), max(1, round(bottom) - round(top))
        size = next((size for size in sizes if size >= width), sizes[-1])
        try:
            image = self._art_crop(name, size, width, height)
        except tk.TclError:
            self.rect(x, y, w, h, "#24231f")
            return
        self._frame_images.append(image)
        self.canvas.create_image(round(left), round(top), image=image, anchor="nw")

    def button(self, name, x, y, w, h, label, command, *, style="plain", key="", hint="", size=16) -> None:
        active = command is not None and name in (self.hover, self.focus)
        if style == "primary":
            fill, border, text = ("#b94d36" if active else RUST), ("#ef9a78" if active else "#c45e49"), TEXT
        elif style == "selected":
            fill, border, text = ("#524132" if active else "#3d3024"), AMBER, AMBER
        else:
            fill, border, text = (LIGHT_PANEL if active else PLATE), (AMBER if active else LINE), TEXT
        if command is None:
            fill, border, text = "#141616", "#292b28", "#84867c"
        self.rect(x, y, w, h, fill, border)
        if style == "primary" and command is not None:
            self.rect(x, y, 3, h, "#eb9d78")
        self.text(x + w / 2, y + h / 2, label, size=size, color=text, bold=style != "plain", anchor="center")
        if key:
            self.key(x + w - 36, y + (h - 21) / 2, key, enabled=command is not None)
        if self.focus == name and command is not None:
            self.rect(x + 4, y + 4, w - 8, h - 8, "", "#d2b78c")
        self.hits.append(Hit(name, (x, y, w, h), command, hint))

    def key(self, x, y, value, *, enabled=True) -> None:
        self.rect(x, y, 22, 21, "#202220", "#4f5147" if enabled else "#363933")
        self.text(x + 11, y + 11, value, size=12, color=TEXT if enabled else DIM, anchor="center", latin=True)

    def shell(self, x, y, fill, *, scale=1) -> None:
        self.polygon(
            (x, y + 5 * scale, x + 4 * scale, y, x + 13 * scale, y,
             x + 17 * scale, y + 5 * scale, x + 17 * scale, y + 24 * scale, x, y + 24 * scale), fill,
        )
        self.rect(x, y + 25 * scale, 17 * scale, 4 * scale, "#8a775f")
        self.line(x + 4 * scale, y + 7 * scale, x + 4 * scale, y + 20 * scale, color="#171b1a")

    def item_icon(self, item: Item, x, y, color) -> None:
        def line(*coords):
            points = tuple(value + (x if index % 2 == 0 else y) for index, value in enumerate(coords))
            self.line(*points, color=color, stroke=2)

        if item is Item.LENS:
            self.oval(x + 4, y + 3, 17, 17, border=color, stroke=2)
            line(18, 17, 28, 27)
            line(8, 10, 11, 7, 14, 7)
        elif item is Item.CIGARETTE:
            line(3, 19, 24, 19, 24, 25, 3, 25, 3, 19)
            line(10, 19, 10, 25)
            line(21, 14, 25, 11, 25, 6, 29, 2)
            line(17, 13, 20, 9, 20, 6)
        elif item is Item.BEER:
            line(11, 3, 20, 3, 20, 12, 24, 16, 24, 29, 7, 29, 7, 16, 11, 12, 11, 3)
            line(11, 7, 20, 7)
            line(8, 19, 23, 19)
            line(8, 25, 23, 25)
        elif item is Item.CUFFS:
            self.oval(x + 2, y + 10, 12, 12, border=color, stroke=2)
            self.oval(x + 19, y + 10, 12, 12, border=color, stroke=2)
            line(13, 14, 20, 14)
            line(13, 18, 20, 18)
        elif item is Item.SAW:
            line(5, 22, 17, 8, 25, 5, 28, 8, 27, 13, 22, 12, 21, 17, 16, 16, 15, 21, 11, 20, 10, 25, 5, 27, 3, 25, 5, 22)
        else:
            line(4, 10, 27, 10, 22, 5)
            line(27, 10, 22, 15)
            line(27, 22, 4, 22, 9, 17)
            line(4, 22, 9, 27)


def mix_color(first: str, second: str, progress: float) -> str:
    channels = (round(int(first[i:i + 2], 16) * (1 - progress) + int(second[i:i + 2], 16) * progress) for i in (1, 3, 5))
    return "#" + "".join(f"{channel:02x}" for channel in channels)
