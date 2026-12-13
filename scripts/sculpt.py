"""Build original articulated assets in metres. +Z is up, player looks along +Y."""

from math import sin, cos, tau
from pathlib import Path
from random import Random
from panda3d.core import NodePath, Filename
from mesh import Mesh

OUT = Path(__file__).resolve().parents[1] / "assets" / "models"
STEEL = "716d63ba"
RIM = "a5987fbd"
COPPER = "a7653d98"
GOLD = "d39852bc"
BLACK = "191b1b30"
IRON = "383d3ca0"
RUST = "72423571"
BONE = "ccac8080"
RED = "b8412960"
LIGHT = "ffad52ff"
FRONT = (0, 90, 0)
SIDE = (0, 0, 90)


def save(mesh):
    root = NodePath(mesh.data.getName())
    mesh.finish(root)
    path = OUT / (root.getName() + ".bam")
    assert root.writeBamFile(Filename.fromOsSpecific(str(path)))


def room():
    m = Mesh("room")
    rng = Random(726)
    m.box((0, 6.55, 1), (26, 0.3, 14), "544c4220")
    m.box((0, 0, -2.9), (25, 14, 0.25), IRON)
    for i in range(-5, 6):
        x = i * 2.05
        m.box((x, 6.23, 1.5), (2.04, 0.16, 9), rng.choice(["47443b19", "54514920", "5c554b22"]), 0.03)
        m.box((x - 1, 6.04, 1.8), (0.12, 0.23, 9), IRON)
        for h in (0, 2.8, 5):
            m.box((x, 6.04, h), (2, 0.05, 0.05), STEEL)
            for side in (-1, 1):
                m.cyl((x + 0.88 * side, 5.99, h + 0.11), 0.047, 0.045, RIM, FRONT, 6)
    for side in (-1, 1):
        m.box((side * 8, 2, 1), (0.3, 12, 12), "383a3730")
        for i in range(4):
            x = side * (2.68 + i * 0.49)
            r = (0.14, 0.22, 0.089, 0.11)[i]
            m.cyl((x, 5.5, 1.9), r, 10, RUST if i % 2 else STEEL)
            for z in (0.2, 1.27 + i * 0.42, 4.8):
                m.cyl((x, 5.5, z), r * 1.36, 0.14, IRON)
                m.cyl((x, 5.5, z + 0.08), r * 1.39, 0.03, COPPER)
        for z in (1.2, 1.53, 4.65):
            m.cyl((side * 5.6, 5, z), 0.12, 6, RUST, SIDE)
        for k in range(2):
            x = side * (4.55 + k * 1.38)
            m.box((x, 4.54, 1.46), (1.24, 0.62, 3.75), "454843")
            m.box((x, 4.2, 1.9), (1.08, 0.08, 2.41), IRON)
            for j in range(7):
                m.box((x, 4.14, 1.23 + j * 0.09), (0.76, 0.06, 0.032), BLACK, 0)
            for j in range(3):
                m.cyl((x - 0.28 + j * 0.28, 4.1, 2.32), 0.067, 0.12, [LIGHT, RED, "7cdaccff"][j], FRONT)
            for dz in (0.0, 0.19):
                m.box((x, 4.12, 2.78 + dz), (0.86, 0.06, 0.08), BLACK)
        # Caged vertical fluorescent tubes
        x = side * 2.16
        m.box((x, 5.27, 2.79), (0.34, 0.34, 2.32), IRON)
        m.cyl((x, 5.02, 2.79), 0.077, 2.11, "ff9259ff" if side < 0 else "8bd6ceff")
        for j in range(6):
            m.cyl((x, 5.02, 1.8 + j * 0.395), 0.117, 0.038, STEEL)
    m.cyl((0, 5.82, 2.96), 1.97, 0.41, IRON, FRONT, 64)
    m.cyl((0, 5.57, 2.96), 1.78, 0.12, BLACK, FRONT, 64)
    for radius in (1.66, 1.81, 1.96):
        m.hoop((0, 5.14, 2.96), radius, 0.046, STEEL, FRONT, 64)
    for i in range(16):
        a = tau * i / 16
        m.cyl((1.87 * cos(a), 5.10, 2.96 + 1.87 * sin(a)), 0.066, 0.1, RIM, FRONT, 6)
    for i in range(-6, 7):
        m.cyl((i * 0.24, 5.11, 2.96), 0.013, 2 * (1.7**2 - (i * 0.24) ** 2) ** 0.5, IRON)
    for i in range(-4, 5):
        m.cyl((i * 1.42, 4.42, 5.25), 0.047, 9, BLACK, FRONT)
    save(m)
    fan = Mesh("fan")
    for i in range(8):
        a = tau * i / 8
        fan.box((1.01 * sin(a), 0, 1.01 * cos(a)), (0.48, 0.09, 1.18), "6862559a", 0.04, (23, 0, i * 45))
    fan.cyl((0, 0, 0), 0.52, 0.26, STEEL, FRONT, 32, 0.04)
    save(fan)


def table():
    m = Mesh("bench")
    m.box((0, 0, -0.27), (9.35, 5.97, 0.5), IRON, 0.105)
    m.box((0, 0, -0.05), (9.2, 5.82, 0.10), "56524975", 0.03)
    for side in (-1, 1):
        m.box((side * 4.51, 0, 0.02), (0.12, 5.72, 0.065), RIM)
        m.box((0, side * 2.78, 0.021), (9.04, 0.095, 0.072), STEEL)
        for i in range(14):
            m.cyl((side * 4.38, i * 0.39 - 2.51, 0.014), 0.044, 0.03, STEEL, n=6)
        for i in range(8):
            m.box((side * (3.09 + i * 0.15), -2.49, 0.012), (0.083, 0.36, 0.013), COPPER, 0, (26, 0, 0))
        for y in (1.7, -0.01):
            m.box((side * 3.65, y, 0.025), (1.52, 0.035, 0.03), STEEL)
        for i in range(5):
            m.box((side * 3.84, 0.25 + i * 0.17, 0.03), (0.66, 0.055, 0.05), BLACK)
    m.box((0, -2.06, 0.036), (6.16, 1.16, 0.073), IRON, 0.033)
    for i in range(6):
        x = i - 2.5
        m.box((x, -2.02, 0.077), (0.94, 1.0, 0.04), STEEL)
        m.box((x, -2.02, 0.10), (0.89, 0.95, 0.047), "23272520")
        for dx in (-0.39, 0.39):
            m.cyl((x + dx, -2.43, 0.126), 0.023, 0.024, RIM, n=6)
    for x in (-0.97, 0.97):
        m.cyl((x, 1.67, 0.025), 0.042, 1.34, COPPER, FRONT)
    for y in (-1.36, 1.95):
        m.box((0, y, 0.01), (5.84, 0.024, 0.02), GOLD, 0)
    for x in (-1.52, 1.52):
        m.box((x, -0.83, 0.1), (1.04, 0.65, 0.20), BLACK, 0.06)
        m.box((x, -0.83, 0.194), (0.97, 0.58, 0.063), STEEL, 0.029)
    save(m)
    m = Mesh("relay")
    for z, r, h, c in (
        (0.055, 0.82, 0.11, IRON),
        (0.14, 0.74, 0.1, COPPER),
        (0.22, 0.63, 0.09, BLACK),
        (0.31, 0.51, 0.10, RIM),
        (0.38, 0.43, 0.13, IRON),
        (0.47, 0.38, 0.09, BLACK),
    ):
        m.cyl((0, 0, z), r, h, c, n=48, bevel=0.022)
    for k in range(20):
        a = k * tau / 20
        m.cyl((0.68 * cos(a), 0.68 * sin(a), 0.193), 0.031, 0.037, RIM, n=6)
        m.box((0.55 * sin(a), 0.55 * cos(a), 0.32), (0.048, 0.088, 0.015), GOLD, 0, (-k * 18, 0, 0))
    save(m)
    m = Mesh("dial")
    m.lathe((0, 0, 0), [(0, 0.33), (0.12, 0.33), (0.176, 0.28), (0.18, 0.22)], RED, n=48)
    m.hoop((0, 0, 0.18), 0.215, 0.019, LIGHT)
    for i in (-1, 0, 1):
        m.box((i * 0.079, 0, 0.184), (0.029, 0.145, 0.015), BONE, 0, (-22, 0, 0))
    save(m)


def dealer():
    coat = "37332e26"
    m = Mesh("coat")
    m.lathe(
        (0, 0, 0),
        [(-0.55, 0.82), (0.05, 0.95), (0.58, 1.10), (1.02, 1.33), (1.21, 1.17), (1.42, 0.65), (1.52, 0.48)],
        coat,
        ratio=0.57,
    )
    m.lathe((0, 0, 1.18), [(0, 0.52), (0.45, 0.73), (0.52, 0.69)], "53463950", ratio=0.84)
    m.cyl((0, 0, 1.59), 0.32, 0.64, IRON)
    for j in range(5):
        m.cyl((0, 0, 1.38 + 0.095 * j), 0.35, 0.034, COPPER)
    for side in (-1, 1):
        m.box((side * 0.38, -0.555, 0.98), (0.38, 0.16, 1.19), "65513c50", 0.077, (0, 8, side * 31))
        m.box((side * 0.87, -0.31, 1.18), (0.74, 0.32, 0.21), IRON, 0.062, (0, -12, side * 16))
        for j in range(3):
            m.box(
                (side * (0.69 + j * 0.10), -0.496, 1.23 - j * 0.029),
                (0.05, 0.02, 0.1),
                GOLD,
                0,
                (0, 0, side * 16),
            )
        m.lathe(
            (side * 1.14, 0, 0.03),
            [(0, 0.28), (0.53, 0.41), (0.89, 0.44), (1.08, 0.36), (1.17, 0.14)],
            coat,
        )
        for j in range(3):
            m.cyl((side * 1.14, 0, 0.16 + 0.13 * j), 0.389, 0.053, IRON)
    for j in range(4):
        m.cyl((0, -0.63, 0.18 + j * 0.18), 0.038, 0.077, GOLD, FRONT, 8)
    save(m)
    m = Mesh("mask")
    m.lathe(
        (0, 0, 0),
        [
            (-0.60, 0.23, -0.12),
            (-0.52, 0.385, -0.11),
            (-0.22, 0.51, -0.04),
            (0.16, 0.57),
            (0.43, 0.52),
            (0.62, 0.39),
            (0.702, 0.20),
            (0.715, 0.055),
        ],
        BONE,
        n=40,
        ratio=0.94,
    )
    m.box((0, -0.493, 0.081), (0.98, 0.154, 0.197), IRON, 0.075)
    m.box((0, -0.579, 0.08), (0.834, 0.063, 0.099), BLACK, 0.026)
    for side in (-1, 1):
        m.cyl((side * 0.545, 0.01, 0.012), 0.255, 0.174, IRON, SIDE, 32, 0.03)
        m.cyl((side * 0.65, 0.01, 0.012), 0.193, 0.066, COPPER, SIDE, 28, 0.02)
        m.cyl((side * 0.69, 0.01, 0.012), 0.138, 0.024, BLACK, SIDE)
        m.box((side * 0.346, -0.47, -0.166), (0.153, 0.105, 0.35), "8d765c90", 0.045, (0, 0, side * 23))
        for j in range(3):
            m.box(
                (side * 0.28, -0.46, 0.28 + j * 0.055),
                (0.14, 0.034, 0.021),
                IRON,
                0.004,
                (0, 0, -side * 15),
            )
        for i in range(12):
            a = i * 0.13
            m.cyl(
                (side * (0.26 + 0.31 * sin(a)), -0.315 + 0.23 * a, -0.4 - 0.34 * a),
                0.095,
                0.092,
                IRON if i % 2 else STEEL,
                (0, 21, -side * (35 - 18 * a)),
            )
    for radius, depth, y, c in (
        (0.265, 0.22, -0.51, IRON),
        (0.222, 0.092, -0.65, COPPER),
        (0.18, 0.047, -0.715, BLACK),
    ):
        m.cyl((0, y, -0.337), radius, depth, c, FRONT, 32, 0.019)
    for j in range(-3, 4):
        m.box((j * 0.042, -0.741, -0.337), (0.018, 0.028, 0.30 - 0.018 * abs(j)), STEEL, 0.006)
    for j in range(-2, 3):
        m.cyl((j * 0.095, -0.396, 0.494 - 0.018 * abs(j)), 0.022, 0.043, IRON, FRONT, 6)
    save(m)
    m = Mesh("arm")
    m.lathe(
        (0, 0, 0), [(-0.09, 0.25), (0.06, 0.365), (0.34, 0.33), (0.68, 0.27), (0.84, 0.215)], coat, FRONT
    )
    for i in range(4):
        m.cyl((0, -0.68 - i * 0.064, 0), 0.263 - i * 0.016, 0.051, STEEL if i % 2 else IRON, FRONT)
    m.box((0, -1.04, -0.05), (0.48, 0.46, 0.22), RIM, 0.073)
    for i in range(4):
        x = (i - 1.5) * 0.118
        for j in range(3):
            m.box(
                (x, -1.26 - j * 0.114, -0.063 - j * 0.042),
                (0.104, 0.135, 0.122),
                BONE if j != 1 else STEEL,
                0.024,
                (18 - 5 * i, 16, 0),
            )
        m.cyl((x, -1.121, 0.054), 0.043, 0.03, COPPER)
    save(m)


def instruments():
    m = Mesh("meter")
    m.box((0, 0.215, 0), (1.13, 0.385, 1.225), "45474095", 0.055)
    m.box((0, 0.052, 0), (1.096, 0.15, 1.16), STEEL, 0.043)
    m.box((0, 0.011, 0), (1.034, 0.126, 1.055), BLACK, 0.024)
    for side in (-1, 1):
        for k in (-1, 1):
            m.cyl((side * 0.524, -0.03, k * 0.528), 0.016, 0.04, RIM, FRONT, 6)
        m.box((side * 0.556, 0.19, 0), (0.041, 0.25, 0.86), COPPER)
    save(m)
    m = Mesh("lamp")
    m.lathe((0, 0, 0), [(0, 0.72), (0.054, 0.72), (0.19, 0.56), (0.46, 0.26), (0.64, 0.25)], IRON)
    m.cyl((0, 0, 0.19), 0.54, 0.07, COPPER)
    m.cyl((0, 0, -0.023), 0.6, 0.055, LIGHT)
    m.cyl((0, 0, 1.6), 0.054, 2, BLACK)
    save(m)


def items():
    m = Mesh("item0")
    m.hoop((0, 0.104, 0.042), 0.236, 0.032, GOLD)
    m.cyl((0, 0.104, 0.042), 0.213, 0.015, "75b8b9d0")
    m.cyl((0, -0.271, 0.042), 0.055, 0.31, IRON, FRONT)
    for y in (-0.406, -0.18, -0.138):
        m.cyl((0, y, 0.042), 0.062, 0.027, COPPER, FRONT)
    save(m)
    m = Mesh("item1")
    m.box((-0.046, 0.005, 0.084), (0.432, 0.61, 0.154), "bfa17a30", 0.025)
    m.box((-0.046, 0.101, 0.166), (0.429, 0.27, 0.022), RED)
    for i in (-1, 0, 1):
        m.box((-0.05 + i * 0.069, 0.11, 0.18), (0.033, 0.13, 0.009), BONE, 0, (-21, 0, 0))
    for x in (0.22, 0.294):
        m.cyl((x, 0.02, 0.042), 0.032, 0.56, BONE, FRONT)
        m.cyl((x, -0.226, 0.043), 0.034, 0.14, COPPER, FRONT)
    save(m)
    m = Mesh("item2")
    m.lathe(
        (0, 0, 0.186),
        [(-0.408, 0.13), (-0.346, 0.18), (0.096, 0.18), (0.194, 0.084), (0.385, 0.072)],
        "744224ae",
        FRONT,
    )
    m.cyl((0, 0.112, 0.186), 0.19, 0.278, "e1be8780", FRONT, n=24)
    m.cyl((0, 0.126, 0.186), 0.202, 0.105, RED, FRONT, n=24)
    m.cyl((0, -0.384, 0.186), 0.086, 0.065, GOLD, FRONT, 14)
    save(m)
    m = Mesh("item3")
    for side in (-1, 1):
        m.hoop((side * 0.212, side * 0.085, 0.04), 0.17, 0.033, RIM)
        m.box((side * 0.088, side * 0.085, 0.054), (0.113, 0.139, 0.088), STEEL)
        m.cyl((side * 0.088, side * 0.085, 0.104), 0.023, 0.016, BLACK)
    m.hoop((0, 0, 0.047), 0.068, 0.018, GOLD)
    save(m)
    m = Mesh("item4")
    m.box((0, 0.085, 0.084), (0.28, 0.56, 0.058), RIM)
    for j in range(7):
        m.box((-0.154, -0.136 + j * 0.073, 0.085), (0.077, 0.07, 0.044), STEEL, 0.005, (42, 0, 0))
    m.box((0, -0.248, 0.09), (0.409, 0.235, 0.151), RUST, 0.05)
    m.box((0, -0.248, 0.17), (0.21, 0.08, 0.02), BLACK)
    for x in (-0.158, 0.158):
        m.cyl((x, -0.25, 0.17), 0.029, 0.022, GOLD, n=6)
    save(m)
    m = Mesh("item5")
    m.box((0, 0, 0.116), (0.505, 0.665, 0.23), IRON, 0.065)
    m.box((0, 0, 0.228), (0.436, 0.585, 0.062), COPPER)
    m.box((0, 0.075, 0.268), (0.365, 0.314, 0.043), BLACK)
    for j in range(4):
        m.box((j * 0.075 - 0.114, 0.067, 0.30), (0.034, 0.218, 0.034), "78e5deff")
    for x in (-0.129, 0.129):
        m.cyl((x, -0.172, 0.284), 0.063, 0.07, RED if x > 0 else RIM)
    save(m)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    room()
    table()
    dealer()
    instruments()
    items()
