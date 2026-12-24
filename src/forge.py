import sys, math, io, json, base64, zipfile, pathlib

import numpy as np
from PIL import Image

root = pathlib.Path(__file__).resolve().parents[1]
out = root / "dist"
out.mkdir(exist_ok=True)
PALETTES = {
    "cobaltEmber": [
        [0, 0, 0],
        [0.05, 0.24, 0.56],
        [0.18, 0.50, 0.85],
        [0.92, 0.54, 0.22],
        [1, 0.78, 0.44],
    ]
}


def bayer(n):
    if n == 2:
        return np.array([[0, 2], [3, 1]], dtype=float)
    b = bayer(n // 2)
    return np.block([[4 * b, 4 * b + 2], [4 * b + 3, 4 * b + 1]])


def make_head(tool, box):
    # Local X is measured from the grip, Y from the base of the model.
    def part(x, y, w, h, d, material="blade", angle=0, z=0):
        box(8 + x, y, 8 + z, w, h, d, material, angle, x < 0)

    if tool == "axe":
        part(2, 13.08, 1.55, 1.95, 1.86, "rim")
        part(2.83, 13.08, 0.36, 2.15, 2.03, "gold")
        part(3.23, 13.08, 0.54, 1.91, 1.84, "onyx")
        part(-2.15, 13.08, 1.8, 2.42, 1.96)
        part(-2.38, 13.08, 0.29, 2.57, 2.03, "gold")
        # Flared axe cheek and a stepped, convex cutting bevel.
        part(-3.32, 13.18, 1.43, 3.38, 1.78)
        part(-4.37, 13.02, 1.15, 4.58, 1.62)
        part(-5.38, 12.59, 1.12, 6.22, 1.38)
        part(-6.15, 12.42, 0.78, 5.05, 1.06)
        part(-6.73, 12.4, 0.58, 3.61, 0.75, "rim")
        part(-7.11, 12.4, 0.25, 3.08, 0.44, "gold")
        for sign in [-1, 1]:
            part(-6.63, 12.4 + sign * 2.33, 0.34, 1.96, 0.56, "gold", -sign * 22.5)
            part(-5.57, 12.4 + sign * 2.99, 1.7, 0.39, 1.04, "rim", -sign * 22.5)
            for face in [-1, 1]:
                part(
                    -4.42, 13.0 + sign * 1.6, 0.67, 0.67, 0.15, "gold", 45, face * 0.84
                )
            for z in [-0.96, 0.96]:
                part(-3.47, 13 + sign * 0.89, 1.77, 0.16, 0.14, "gold", -sign * 22.5, z)
        part(-4.92, 9.59, 0.87, 1.37, 1.01, "blade", -22.5)
    elif tool == "shovel":
        # Central embossed rib and symmetric spade shoulders.
        part(0, 10.7, 2.54, 2.31, 1.95, "onyx")
        part(0, 13.92, 2.26, 5.29, 1.31)
        part(0, 16.36, 2.22, 2.22, 0.92, "blade", 45)
        for s in [-1, 1]:
            part(1.69 * s, 13.93, 1.31, 4.61, 1.08)
            part(2.63 * s, 13.86, 0.77, 3.41, 0.85)
            part(3.06 * s, 13.79, 0.18, 3.39, 0.69, "gold")
            part(1.04 * s, 15.98, 4.19, 1.55, 0.79, "blade", -s * 45)
            part(1.49 * s, 16.59, 4.23, 0.21, 0.64, "gold", -s * 45)
            part(2.16 * s, 11.45, 2.22, 0.55, 1.21, "rim", s * 45)
            part(1.83 * s, 11.11, 2.56, 0.18, 1.26, "gold", s * 45)
            part(0, 14.21, 0.55, 4.42, 0.25, "rim", 0, s * 0.7)
            part(0, 14.18, 0.14, 4.06, 0.14, "gold", 0, s * 0.87)
            part(0, 16.02, 0.55, 0.55, 0.16, "core", 45, s * 0.86)
    elif tool == "hoe":
        part(1.96, 13.08, 1.26, 1.48, 1.63, "rim")
        part(2.56, 13.08, 0.27, 1.56, 1.69, "gold")
        part(-2.98, 13.14, 3.57, 1.38, 1.57)
        part(-3.08, 13.89, 3.01, 0.23, 1.46, "gold")
        part(-4.78, 12.83, 1.86, 1.37, 1.32, "blade", 22.5)
        part(-5.32, 12.29, 1.49, 1.38, 1.18, "blade", 45)
        part(-5.8, 11.26, 1.12, 2.06, 1.06, "blade", -22.5)
        part(-6.18, 9.47, 0.91, 2.34, 0.83)
        part(-6.29, 7.81, 0.69, 1.36, 0.58, "rim")
        part(-6.36, 6.84, 0.39, 1.12, 0.45, "gold")
        part(-6.58, 9.37, 0.16, 2.42, 0.86, "gold")
        part(-2.09, 13.13, 0.28, 1.7, 1.77, "gold")
        for z in [-0.84, 0.84]:
            for x in [-2.72, -3.39, -4.06]:
                part(x, 13.1, 0.29, 0.29, 0.12, "core", 45, z)


def sword(box):
    """Double-edged blade, stepped bevels and a swept crossguard."""

    def part(x, y, w, h, d, m, angle=0, z=0):
        box(8 + x, y, 8 + z, w, h, d, m, angle, x < 0)

    part(0, 2.94, 0.92, 4.7, 0.95, "shaft")
    for j in range(5):
        part(0, 1.4 + 0.62 * j, 1.04, 0.44, 1.1, "wrap")
    for y in (1.05, 4.12):
        part(0, y, 1.36, 0.26, 1.32, "gold")
    part(0, 0.74, 1.21, 1.21, 1.25, "rim", 45)
    part(0, 5.05, 3.5, 0.87, 1.44, "onyx")
    part(0, 10.68, 1.78, 10.5, 1.05, "blade")
    part(0, 15.82, 1.83, 1.83, 0.82, "blade", 45)
    for side in (-1, 1):

        def wing(x, y, w, h, d, m, angle=0):
            part(side * x, y, w, h, d, m, side * angle)

        # Blade shoulders, long bevel and a gold cutting line.
        wing(1.13, 10.44, 0.62, 9.43, 0.68, "blade")
        wing(1.48, 10.36, 0.15, 9.37, 0.38, "gold")
        wing(0.81, 15.68, 1.93, 0.84, 0.62, "blade", -45)
        wing(0.76, 16.05, 2.24, 0.16, 0.36, "gold", -45)
        wing(1.47, 6.26, 0.62, 1.86, 0.89, "rim", -22.5)
        wing(1.72, 6.06, 0.17, 1.48, 0.92, "gold", -22.5)
        wing(2.3, 5.48, 2.5, 0.84, 1.26, "rim", 22.5)
        wing(2.43, 5.13, 2.37, 0.21, 1.31, "gold", 22.5)
        wing(3.45, 6.12, 1.17, 0.65, 0.96, "blade", 45)
        wing(3.9, 6.62, 0.62, 0.42, 0.72, "gold", 45)
        wing(1.61, 5.1, 0.3, 1.23, 1.49, "gold", 22.5)
        for size, z, mat in [
            (1.96, 0.74, "rim"),
            (1.62, 0.86, "gold"),
            (1.32, 0.97, "onyx"),
            (0.84, 1.07, "core"),
        ]:
            part(0, 5.16, size, size, 0.17, mat, 45, side * z)
        part(0, 0.74, 0.68, 0.68, 0.16, "gold", 45, side * 0.65)
        part(0, 0.74, 0.38, 0.38, 0.12, "core", 45, side * 0.77)
        part(0, 10.71, 0.56, 8.76, 0.14, "onyx", 0, side * 0.54)
        part(0, 12.82, 0.13, 5.46, 0.12, "blade", 0, side * 0.64)
        for j in range(4):
            size = 0.48 - 0.065 * j
            part(0, 7.2 + 0.84 * j, size, size, 0.14, "core", 45, side * 0.65)
        for x in (-1, 1):
            part(x * 2.57, 5.61, 0.39, 0.39, 0.16, "core", 45, side * 0.65)


def forge(tool):
    R = np.random.default_rng(315)
    B = bayer(4)
    pal = np.array(
        [
            [2, 3, 9],
            [4, 10, 24],
            [7, 24, 58],
            *np.array(PALETTES["cobaltEmber"][1:3]) * 255,
            [114, 177, 254],
            [107, 49, 19],
            [214, 117, 44],
            [255, 193, 97],
            [255, 223, 154],
            [255, 244, 211],
        ]
    )
    atlas = Image.new("RGB", (512, 512), (3, 6, 14))
    pos = [2, 2, 0]
    cache = {}

    def uv(w, h, mat, side, flip):
        key = w, h, mat, side, section if mat == "blade" else None
        if key not in cache:
            W, H = max(3, round(w * 11)), max(3, round(h * 11))
            if pos[0] + W + 2 > 512:
                pos[:] = [2, pos[1] + pos[2] + 4, 0]
            x, y = pos[:2]
            assert y + H + 2 < 512, (x, y, W, H)
            pos[0] += W + 4
            pos[2] = max(pos[2], H)
            j, i = np.mgrid[:H, :W]
            u = (i + 0.5) / W
            v = (j + 0.5) / H
            edge = np.minimum.reduce([i, j, W - 1 - i, H - 1 - j])
            grain = R.normal(size=(H, W))
            noise = np.array(
                Image.fromarray(
                    R.normal(size=(H // 4 + 1, W // 4 + 1)).astype("f")
                ).resize((W, H), Image.Resampling.BICUBIC)
            )
            s = 0.76 * grain + 0.6 * noise + B[j % 4, i % 4] / 16
            a = 1.2 + s + 0.85 * (edge < 1) + 0.6 * (side == "up")
            if mat == "blade":
                a += 0.65 + 1.5 * np.exp(-v * 6) + 0.6 * np.sin(8 * u + 3 * v) - 1.6 * v
                a = np.where((j <= 1) & (s > 0.35), 8 + s, a)
                a = np.where((j < 4) & (s > 1.35), 7 + s, a)
            if mat == "gold":
                a = 7.9 + s * 0.88 - 1.8 * v + 0.7 * np.cos(7 * u)
            if mat == "rim":
                a += 1.6
            if mat == "core":
                a = 10 - 5 * np.hypot(u - 0.5, v - 0.5) + 0.76 * s
            if mat == "wrap":
                a += 0.5 + 1.4 * (i == 1) - 1.0 * (i > W * 0.72)
            if mat == "shaft":
                a += 1.2 * np.cos(12 * u) + 0.4 * np.cos(41 * v)
            if mat == "onyx":
                a -= 0.8
            if mat not in ["gold", "core"]:
                a = np.where(
                    (a > 2.5) & (grain > 1.91),
                    8 + noise,
                    np.where(a > 6, a, np.minimum(a, 5))
                    if mat == "blade"
                    else np.minimum(a, 5),
                )
            rgb = pal[np.clip(np.floor(a).astype(int), 0, 10)]
            tile = Image.fromarray(
                np.pad(rgb.astype("uint8"), ((2, 2), (2, 2), (0, 0)), mode="edge")
            )
            atlas.paste(tile, (x - 2, y - 2))
            cache[key] = [z / 32 for z in [x, y, x + W, y + H]]
        a, b, c, d = cache[key]
        return [c, b, a, d] if flip else [a, b, c, d]

    E = []
    section = None

    def box(x, y, z, w, h, d, m, angle=0, flip=False):
        nonlocal section
        section = (x, y, w, h, angle)
        F = {}
        for face in ["east", "west", "up", "down", "south", "north"]:
            s = (
                "side"
                if face in ("east", "west")
                else ("front" if face in ("north", "south") else face)
            )
            F[face] = {
                "texture": "#metal",
                "uv": uv(
                    d if s == "side" else w, d if s in ("up", "down") else h, m, s, flip
                ),
            }
        p = [x, y, z]
        dims = [w, h, d]
        e = {
            "from": [round(t - r / 2, 5) for t, r in zip(p, dims)],
            "to": [round(t + r / 2, 5) for t, r in zip(p, dims)],
            "faces": F,
        }
        if angle:
            e["rotation"] = {"origin": p, "axis": "z", "angle": angle}
        E.append(e)

    if tool == "sword":
        sword(box)
    else:
        box(
            8,
            6.10 if tool == "shovel" else 7.68,
            8,
            1.02,
            11.14 if tool == "shovel" else 14.3,
            1.02,
            "shaft",
        )
        for j in range(8):
            box(8, 1.95 + 0.72 * j, 8, 1.16, 0.49, 1.15, "wrap")
        for y in [0.8, 1.38, 7.52, 8.13] + (
            [9.25] if tool == "shovel" else [10.85, 11.41, 14.85]
        ):
            box(8, y, 8, 1.4, 0.28, 1.38, "gold")
        box(8, 1.09, 8, 1.56, 0.34, 1.54, "onyx")
        box(8, 0.5, 8, 1, 0.48, 1, "rim")
        box(8, 7.84, 8, 1.56, 0.35, 1.52, "onyx")
        if tool != "shovel":
            box(8, 11.15, 8, 1.68, 0.34, 1.63, "rim")
        if tool != "shovel":
            box(8, 15.21, 8, 1.2, 0.48, 1.22, "rim")
            box(8, 13.06, 8, 3.1, 2.72, 2.26, "onyx")
        make_head(tool, box)
        for sign in (-1, 1):

            def wing(x, y, w, h, d, m, angle=0):
                box(8 + sign * x, y, 8, w, h, d, m, -sign * angle, sign < 0)

            if tool == "pickaxe":
                wing(2.3, 13.13, 2.44, 2.08, 1.8, "blade")
                wing(3.26, 13.12, 0.33, 2.29, 1.95, "gold")
                wing(4.45, 12.62, 2.55, 1.78, 1.49, "blade", 22.5)
                wing(5.66, 11.9, 1.88, 1.4, 1.23, "blade", 45)
                wing(6.62, 10.9, 1.62, 1.05, 1, "blade", 45)
                wing(7.33, 9.82, 1.54, 0.64, 0.69, "blade", 45)
                wing(7.89, 9.13, 0.98, 0.34, 0.4, "gold", 45)
                wing(2.17, 12.15, 1.55, 0.29, 1.9, "rim")
                wing(1.42, 13.06, 0.25, 2.83, 2.43, "gold")
                wing(2.08, 14.30, 1.5, 0.4, 1.53, "rim")
                wing(1.97, 14.56, 1.12, 0.16, 1.3, "gold")
                wing(1.25, 11.96, 0.9, 0.49, 1.94, "rim", 45)
            elif tool != "shovel":
                wing(1.42, 13.06, 0.25, 2.83, 2.43, "gold")
                wing(1.25, 11.96, 0.9, 0.49, 1.94, "rim", 45)
            for size, depth, m in [
                (2.21, 1.19, "rim"),
                (1.86, 1.31, "onyx"),
                (1.44, 1.42, "gold"),
                (1.12, 1.53, "onyx"),
                (0.74, 1.64, "core"),
            ]:
                box(
                    8,
                    10.7 if tool == "shovel" else 13.08,
                    8 + sign * depth,
                    size,
                    size,
                    0.17,
                    m,
                    45,
                )
            for y in [1.08, 7.84] if tool == "shovel" else [1.08, 7.84, 11.15]:
                box(8, y, 8 + sign * 0.8, 0.43, 0.43, 0.16, "core", 45)
            for j in range(0 if tool == "shovel" else 3):
                box(
                    8,
                    10.37 - j * 0.54,
                    8 + sign * 0.52,
                    0.26,
                    0.26,
                    0.065,
                    "gold" if not j else "rim",
                    45,
                )

    def pose(r, t, s):
        return dict(rotation=r, translation=t, scale=[s] * 3)

    model = dict(
        gui_light="front",
        textures={
            "particle": "minecraft:item/ember_head",
            "metal": "minecraft:item/ember_head",
        },
        elements=E,
        display={
            "gui": pose([14, -24, -38], [0, -0.4, 0], 1.04),
            "ground": pose([0, 0, -35], [0, 3, 0], 0.53),
            "fixed": pose([0, 180, 38], [0, 0, 0], 0.92),
        },
    )
    for hand, s in [("right", 1), ("left", -1)]:
        model["display"]["firstperson_" + hand + "hand"] = pose(
            [0, -58 * s, -18 * s],
            [-1.25, 3.4, -0.65],
            0.624,
        )
        model["display"]["thirdperson_" + hand + "hand"] = pose(
            [0, -90 * s, -12 * s], [0, 2.8, 1], 0.89
        )
    if tool == "pickaxe":
        for hand, side in [("right", 1), ("left", -1)]:
            model["display"]["firstperson_" + hand + "hand"] = pose(
                [0, -48 * side, -7 * side], [-2.4, 3.05, -1.12], 0.5928
            )
    if tool == "sword":
        model["display"]["gui"] = pose([6, -12, -44], [-0.5, -0.6, 0], 1.03)
        for hand, side in [("right", 1), ("left", -1)]:
            model["display"]["firstperson_" + hand + "hand"] = pose(
                [0, -42 * side, -16 * side], [-0.8, 3.3, -0.5], 0.64
            )
            model["display"]["thirdperson_" + hand + "hand"] = pose(
                [0, -90 * side, -12 * side], [0, 4.6, 1], 0.89
            )
    return model, atlas, cache
