"""Generate a repeatable packed wear / scuff / roughness material map."""

from pathlib import Path
from random import Random
from PIL import Image, ImageDraw

rng = Random(45)
size = (512, 512)


def grain(n):
    return Image.frombytes("L", (n, n), rng.randbytes(n * n)).resize(size, Image.Resampling.BICUBIC)


wear = Image.blend(grain(512), Image.blend(grain(36), grain(12), 0.6), 0.5)
scuffs = Image.new("L", size, 62)
draw = ImageDraw.Draw(scuffs)
for _ in range(1900):
    x, y = rng.randrange(512), rng.randrange(512)
    draw.line((x, y, x + rng.randrange(-31, 31), y + rng.randrange(-4, 5)), rng.randint(7, 241))
gloss = Image.blend(grain(170), Image.new("L", size, 220), 0.67)
packed = Image.merge("RGB", (wear, scuffs, gloss))
out = Path(__file__).resolve().parents[1] / "assets" / "surface"
out.mkdir(exist_ok=True)
packed.save(out / "patina.png")
