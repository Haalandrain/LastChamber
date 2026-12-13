"""Paint the instrument faces into textures attached to physical consoles."""

from functools import lru_cache
from pathlib import Path
import os
from PIL import Image, ImageDraw, ImageFont
from panda3d.core import CardMaker, Texture, TransparencyAttrib, BitMask32

from ..ammunition import Shell
from ..player import Side
from ..items import ITEMS

AMBER = "#ffbf73"
CREAM = "#f3e5ce"
TEAL = "#87e7cf"
RED = "#ff7055"
BLUE = "#9ecaea"
DIM = "#b7afa1"
BLACK = "#0c1213"
FONTS = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"


@lru_cache(64)
def font(size, face="zh"):
    filenames = {
        "zh": "msyh.ttc",
        "bold": "msyhbd.ttc",
        "number": "consolab.ttf",
        "title": "bahnschrift.ttf",
    }
    try:
        return ImageFont.truetype(str(FONTS / filenames[face]), size)
    except OSError:
        return ImageFont.truetype(str(FONTS / "simhei.ttf"), size)


def label(draw, x, y, message, size=24, color=CREAM, face="zh", anchor="lm"):
    draw.text((x, y), str(message), font=font(size, face), fill=color, anchor=anchor)


class Display:
    def __init__(self, parent, name, size, frame, transparent=False):
        self.size = size
        card = CardMaker(name)
        card.setFrame(*frame)
        self.node = parent.attachNewNode(card.generate())
        self.tex = Texture(name)
        self.tex.setup2dTexture(*size, Texture.TUnsignedByte, Texture.FRgba8)
        self.tex.setMinfilter(Texture.FTLinear)
        self.tex.setMagfilter(Texture.FTLinear)
        self.tex.setWrapU(Texture.WMClamp)
        self.tex.setWrapV(Texture.WMClamp)
        self.node.setTexture(self.tex)
        self.node.setShaderOff(20)
        self.node.setLightOff()
        self.node.hide(BitMask32.bit(1))
        if transparent:
            self.node.setTransparency(TransparencyAttrib.MAlpha)
            self.node.setDepthWrite(False)
        self.key = None
        self.digits = None
        self.previous_digits = None

    def begin(self, color=BLACK):
        self.image = Image.new("RGBA", self.size, color)
        return ImageDraw.Draw(self.image)

    def upload(self, crt=False):
        if crt:
            self.image = Image.alpha_composite(self.image, scanlines(self.size))
        self.tex.setRamImageAs(self.image.tobytes("raw", "RGBA", 0, -1), "RGBA")
        self.image = None


@lru_cache(8)
def scanlines(size):
    mask = Image.new("RGBA", size)
    draw = ImageDraw.Draw(mask)
    for y in range(0, size[1], 5):
        draw.line((0, y, size[0], y), fill=(0, 0, 0, 32))
    return mask


def health(panel, side, player, active, clock, damaged):
    hp = player.hp
    frame = int(clock * 9) % 37 if hp else 0
    key = (player, active, frame, damaged)
    if key == panel.key:
        return
    panel.key = key
    color = TEAL if hp > player.maximum / 2 else AMBER
    if hp == 1:
        color = RED if frame % 8 < 5 else "#a84936"
    if not hp:
        color = "#585953"
    d = panel.begin("#441b16" if damaged else BLACK)
    name = "玩家" if side is Side.PLAYER else "庄家"
    label(d, 26, 40, name, 45, color, "bold")
    label(d, 570, 44, f"{hp:02} / {player.maximum:02}", 56, color, "number", "rm")
    for i in range(player.maximum):
        step = 546 / player.maximum
        x = 26 + i * step
        d.rounded_rectangle((x, 89, x + step - 8, 123), 5, fill=color if i < hp else "#323634")
    for x in range(28, 569, 23):
        d.line((x, 147, x, 204), fill="#1a2a28")
    trace = []
    for x in range(27, 570, 3):
        phase = (x - 8 * frame) % 180
        offset = {0: 0, 1: 4, 2: 8, 3: -3, 4: -25, 5: 27, 6: 4, 7: -3}.get(phase // 5, 0)
        trace.append((x, 176 + offset * bool(hp)))
    d.line(trace, fill=color, width=4)
    flags = []
    if player.boosted:
        flags.append("增伤 +1")
    if player.cuffed:
        flags.append("受限")
    if side is Side.DEALER:
        flags.append(f"库存 {sum(player.stock)}")
    label(
        d, 26, 242, "行动中" if active else ("待机" if hp else "离线"), 35, color if active else DIM, "bold"
    )
    label(d, 570, 241, "  ".join(flags), 32, AMBER, "bold", "rm")
    panel.upload(crt=True)


def counter(panel, view, probability, roll):
    key = (view.live, view.blank, view.round_number, view.known_shell, probability, roll)
    if panel.key == key:
        return
    panel.key = key
    current = (view.live, view.blank)
    if current != panel.digits:
        panel.previous_digits = panel.digits or (0, 0)
        panel.digits = current
    d = panel.begin("#141611")
    for x, title, count, color in ((28, "实弹", view.live, RED), (314, "空包弹", view.blank, BLUE)):
        label(d, x, 43, title, 38, color, "bold")
        d.rounded_rectangle((x + 141, 8, x + 248, 95), 7, fill="#292820", outline="#7c6c55", width=3)
        # Moving number drums show the previous digit above the incoming one.
        tile = Image.new("RGBA", (98, 78), "#292820")
        digits = ImageDraw.Draw(tile)
        previous = panel.previous_digits[0 if x == 28 else 1]
        offset = roll if previous != count else 0
        label(digits, 49, 38 + offset, f"{count:02}", 68, color, "number", "mm")
        if offset:
            label(digits, 49, 38 + offset - 78, f"{previous:02}", 68, color, "number", "mm")
        panel.image.paste(tile, (x + 146, 13))
        d.line((x + 142, 52, x + 248, 52), fill="#161714", width=2)
    d.line((22, 111, 578, 111), fill="#62533f", width=3)
    label(d, 28, 146, f"第 {view.round_number:02} 轮", 35, CREAM, "bold")
    label(d, 572, 146, f"剩余 {view.total} 发", 35, CREAM, "bold", "rm")
    known = view.known_shell
    if known:
        label(d, 28, 209, "待发  /  " + known.value, 36, RED if known is Shell.LIVE else BLUE, "bold")
    elif probability:
        label(d, 28, 209, "实弹概率", 35, DIM, "bold")
    else:
        label(d, 28, 209, "待发  /  未知", 35, DIM, "bold")
    if probability and view.total:
        label(d, 572, 210, f"{view.live_probability:.0%}", 49, AMBER, "number", "rm")
    panel.upload(crt=True)


def text_plate(panel, title, subtitle="", color=AMBER):
    if panel.key == (title, subtitle, color):
        return
    panel.key = (title, subtitle, color)
    d = panel.begin()
    w, h = panel.size
    label(
        d,
        w / 2,
        h * (0.32 if subtitle else 0.5),
        title,
        min(48, int(w * 0.87 / max(1, len(title)))),
        color,
        "bold",
        "mm",
    )
    if subtitle:
        label(d, w / 2, h * 0.76, subtitle, min(32, int(w * 0.94 / len(subtitle))), CREAM, "bold", "mm")
    panel.upload()


def inventory(panel, item, count):
    if panel.key == count:
        return
    panel.key = count
    info = ITEMS[item]
    d = panel.begin()
    color = CREAM if count else "#928c7f"
    label(d, 11, 34, str(item.value + 1), 34, AMBER, "number")
    label(d, 145, 32, info.name, 34, color, "bold", "mm")
    label(d, 285, 34, "×" + str(count), 32, TEAL if count else DIM, "bold", "rm")
    panel.upload()
