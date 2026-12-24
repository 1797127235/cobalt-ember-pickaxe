from forge import forge, base64, Image, io, json, np, out, root, zipfile
from PIL import ImageDraw
import math
from copy import deepcopy

# Paths use item-space coordinates relative to the handle center and y=8.
paths = {
    "sword": [
        [0, -2.8],
        [1.36, -0.88],
        [1.48, 1],
        [1.48, 3],
        [1.48, 5],
        [1.48, 7],
        [0, 8.98],
    ],
    "axe": [
        [0, 5.4],
        [-3.3, 6.5],
        [-5.5, 7.5],
        [-6.9, 6],
        [-7.1, 4.3],
        [-6.8, 2.7],
        [-5.4, 1.5],
        [-4.65, 1],
    ],
    "shovel": [
        [0, 2.6],
        [1.8, 3.1],
        [3, 4.1],
        [3, 5.9],
        [3, 7.3],
        [1.55, 8.65],
        [0, 9.98],
    ],
    "hoe": [
        [0, 5.2],
        [-2.9, 5.8],
        [-4.7, 5.5],
        [-5.55, 4.4],
        [-6, 3],
        [-6.2, 1.4],
        [-6.26, -0.4],
        [-6.36, -1.6],
    ],
    "pickaxe": [
        [0, 6],
        [2.5, 6.2],
        [4.35, 5.4],
        [5.7, 4.4],
        [6.6, 3.3],
        [7.4, 2.2],
        [8, 1.1],
    ],
}


def path(tool, u, side):
    points = paths[tool]
    f = u * (len(points) - 1)
    i = min(int(f), len(points) - 2)
    x, y = np.array(points[i]) * (1 - f + i) + np.array(points[i + 1]) * (f - i)
    return (side * x if tool in ("shovel", "pickaxe", "sword") else x), y


def png(im):
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def textures(tool, atlas, cache):
    N = 60
    tiles = Image.new("RGB", (512 * 10, 512 * 6))

    rng = np.random.default_rng(450)
    p = rng.random((365, 8))
    raw = np.array(atlas, dtype=float)
    Y, X = np.mgrid[:512, :512]
    phase = np.full((512, 512), 0.05)
    power = np.zeros_like(phase)
    speck = rng.uniform(0.55, 1.1, phase.shape)
    for (w, h, m, s, section), uvs in cache.items():
        x, y, b, c = [round(a * 32) for a in uvs]
        sl = np.s_[y - 2 : c + 2, x - 2 : b + 2]
        u = (X[sl] - x + 0.5) / (b - x)
        v = (Y[sl] - y + 0.5) / (c - y)
        if m == "blade":
            cx, cy, bw, bh, angle = section
            # Transform the texture coordinates into the model plane.
            dx = (u - 0.5) * bw * (-1 if cx < 8 else 1) if s != "side" else 0
            dy = (
                (0.5 - v) * bh
                if s not in ("up", "down")
                else (0.5 if s == "up" else -0.5) * bh
            )
            theta = np.deg2rad(angle)
            xx = cx - 8 + dx * np.cos(theta) - dy * np.sin(theta)
            yy = cy - 8 + dx * np.sin(theta) + dy * np.cos(theta)
            if tool == "sword":
                progress = (yy + 2.8) / 11.78
            elif tool == "axe":
                progress = np.where(
                    xx > -4, 0.27 * (-xx) / 4, 0.28 + 0.72 * (7.7 - yy) / 6.7
                )
            elif tool == "shovel":
                progress = (yy - 2.6) / 7.4
            elif tool == "hoe":
                progress = np.where(
                    xx > -5, -xx * 0.37 / 5, 0.37 + 0.63 * (5.3 - yy) / 6.9
                )
            else:
                progress = (abs(xx) + np.maximum(0, 5.9 - yy) * 0.55) / 10.6
            phase[sl] = 0.05 + 0.66 * np.clip(progress, 0, 1)
            power[sl] = 0.91 if s == "up" else 0.38 + 0.66 * np.exp(-v * 3.3)
        elif (
            tool == "sword"
            and m == "gold"
            and w in (0.15, 0.38, 2.24, 0.36)
            and h in (9.37, 0.16)
        ):
            phase[sl] = (
                0.05
                + 0.66
                * ((9.88 - 9.37 * v) if h == 9.37 else (11.65 - 1.58 * u))
                / 11.78
            )
            power[sl] = 1.25
        elif tool == "hoe" and m == "gold" and w in (0.16, 0.39):
            phase[sl] = 0.44 + 0.16 * v if w == 0.16 else 0.65 + 0.06 * v
            power[sl] = 1.1
        elif m == "core":
            power[sl] = 1.2
        elif m == "gold" or m == "rim":
            phase[sl] = (0.71 if w == 0.98 else 0.02 if w < 2 else 0.15) + 0.1 * u
            power[sl] = 0.94
        elif m in ["shaft", "wrap"]:
            phase[sl] = 0.55 + 0.35 * v
            power[sl] = 0.28
    for frame in range(N):
        t = frame / N
        dt = (t - phase + 0.5) % 1 - 0.5
        shine = (
            (
                np.exp(-((dt / 0.042) ** 2))
                + 0.42 * np.exp(-(((dt - 0.047) / 0.091) ** 2))
            )
            * power
            * speck
        )
        rgb = (
            raw
            + shine[..., None] * [282, 161, 39]
            + np.maximum(0, shine - 0.78)[..., None] * [100, 136, 245]
        )
        tiles.paste(
            Image.fromarray(np.minimum(255, rgb).astype("uint8")),
            (frame % 10 * 512, frame // 10 * 512),
        )
    return tiles, phase, power


def awaken(tool, tiles, cache, phase, power):
    """Add a secondary sweep to existing UVs, retaining the original finish."""
    tiles = tiles.copy()
    c = cache
    for (w, h, mat, side, sect), uv in c.items():
        edge = (
            tool == "sword"
            and mat == "gold"
            and h in (9.37, 0.16)
            and w in (0.15, 0.38, 2.24, 0.36)
        )
        ridge = tool == "sword" and mat == "blade" and sect[2] == 0.13
        if mat not in ["gold", "core"] and not (
            mat == "blade" and (tool != "sword" or ridge)
        ):
            continue
        x, y, X, Y = [int(q * 32) for q in uv]
        u, v = np.meshgrid(
            (np.arange(X - x) + 0.5) / (X - x), (np.arange(Y - y) + 0.5) / (Y - y)
        )
        for i in range(60):
            t = i / 60
            ox, oy = i % 10 * 512, i // 10 * 512
            src = np.asarray(tiles.crop((ox + x, oy + y, ox + X, oy + Y)), float)
            if mat == "blade" and tool != "sword":
                pulse = np.exp(
                    -((((2 * t - phase[y:Y, x:X] + 0.5) % 1 - 0.5) / 0.07) ** 2)
                )
                gain = (0.055 + 0.96 * pulse) * power[y:Y, x:X]
            elif edge or ridge:
                progress = (
                    0.87 - v * 0.79
                    if h == 9.37
                    else (0.93 + 0.066 * (1 - u) if edge else 0.89 - v * 0.46)
                )
                pulse = np.exp(-((((t * 2 - progress + 0.5) % 1 - 0.5) / 0.095) ** 2))
                gain = (0.36 if edge else 0.16) + pulse * 1.12
            elif mat == "core":
                index = round((0.48 - h) / 0.065) if 0.27 < h < 0.5 else -1
                gain = 0.23 + 1.15 * np.exp(
                    -((((t * 2 - 0.21 - index * 0.069 + 0.5) % 1 - 0.5) / 0.11) ** 2)
                )
            else:
                gain = 0.08 + 0.41 * np.exp(
                    -((((t * 2 - u * 0.14 + 0.5) % 1 - 0.5) / 0.075) ** 2)
                )
            glow = np.asarray(gain)[..., None] * [133, 84, 28] + np.maximum(
                np.asarray(gain) - 0.6, 0
            )[..., None] * [55, 88, 126]
            tiles.paste(
                Image.fromarray(np.minimum(255, src + glow).astype("uint8")),
                (x + ox, y + oy),
            )
    return png(tiles)


def sparks(tool, awake):
    rng = np.random.default_rng(520)
    count = 1550 if awake else 64
    seeds = rng.random((count, 9))
    origins = [path(tool, u, 1 if i % 2 else -1) for i, (u, *_) in enumerate(seeds)]
    frames = []
    sheet = Image.new("RGBA", (5120, 1536))
    for f in range(60):
        t = f / 60
        im = Image.new("RGBA", (512, 256))
        g = ImageDraw.Draw(im)
        pts = []
        for i, (u, v, q, l, b, h, m, k, j) in enumerate(seeds):
            side = 1 if i % 2 else -1
            speed = 2 if awake else 1
            birth = (
                ((0.05 + 0.66 * u + (i // 2) % speed + (b - 0.5) * 0.24) / speed)
                if awake and i % 5 < 2
                else b
            )
            age = ((t - birth) % 1) / (0.19 + 0.23 * l if awake else 0.19 + 0.16 * l)
            if age >= 1:
                continue
            envelope = min(1, age * 9, (1 - age) * 2.45)
            fade = envelope * (0.7 + 0.3 * math.sin(11 * age + 6 * k) ** 2)
            x0 = 1.5 * min(1, (1 - u) * 6)
            x = side * (
                x0
                + (
                    0.15
                    + age * (0.5 + q**2 * 4.3)
                    + age * 0.54 * math.sin(6 * v + age * 7)
                )
                * (1 if awake else 0.6)
            )
            y = (
                -2.02
                + 10.98 * u
                + age * (1.4 + 2.2 * v)
                + 0.16 * math.sin(age * 9 + q * 6)
            )
            if tool != "sword":
                sx, sy = origins[i]
                # Flow out from the contour. The axe and hoe only cut to the left.
                direction = side if tool in ("pickaxe", "shovel") else -1
                drift = age * (0.6 + q * q * 3.5) + 0.42 * age * math.sin(
                    age * 6 + v * 6
                )
                x = sx + direction * (drift + 0.06) * (1 if awake else 0.55)
                y = sy + age * (1.05 + 2.55 * v) + 0.24 * math.sin(age * 7 + q * 6)
            z = (j - 0.5) * (1.8 + age * 3)
            if y > 11.5:
                fade *= max(0, 12.45 - y)
            if fade < 0.08:
                continue
            gold = h < 0.40
            color = (
                (255, 191, 82)
                if gold
                else ((108, 184, 255) if h > 0.83 else (40, 113, 255))
            )
            size = (0.065 + 0.132 * m**4) if awake else (0.06 + 0.06 * m)
            lum = fade * (1 if awake else 0.64)
            pts.append(
                [
                    int(x * 100),
                    int(y * 100),
                    int(z * 100),
                    int(size * 1000),
                    *[int(c * lum) for c in color],
                ]
            )
            if fade < 0.27:
                continue
            px = round(256 + x * 512 / 34)
            py = round((12.5 - y) * 256 / 17)
            r = int(size * 512 / 34 * min(fade * 1.6, 1))
            g.rectangle(
                [px, py, px + r, py + r],
                fill=tuple(int(c * lum) for c in color) + (255,),
            )
        frames.append(pts)
        sheet.paste(im, (f % 10 * 512, f // 10 * 256))
    return png(sheet), frames


def build():
    previews = {}
    files = {}
    for tool in paths:
        model, atlas, cache = forge(tool)
        tiles, phase, power = textures(tool, atlas, cache)
        previews[tool] = dict(model=model, path=paths[tool])
        item = "diamond_" + tool
        choices = {}
        for active in (False, True):
            variant = "awake" if active else "normal"
            target = item + ("_awake" if active else "")
            name = "ember_" + target
            choices["on_true" if active else "on_false"] = {
                "type": "minecraft:model",
                "model": "minecraft:item/" + target,
            }
            metal = awaken(tool, tiles, cache, phase, power) if active else png(tiles)
            particles, frames = sparks(tool, active)
            previews[tool][variant] = dict(
                texture=base64.b64encode(metal).decode(), sparks=frames
            )
            game = deepcopy(model)
            bottom = -4.5
            game["textures"] = {
                "metal": "minecraft:item/" + name,
                "particle": "minecraft:item/" + name,
                "dust": "minecraft:item/" + name + "_dust",
            }
            for z in [7.31, 8.69]:
                game["elements"].append(
                    {
                        "from": [-9, 8 + bottom, z],
                        "to": [25, 25 + bottom, z],
                        "shade": False,
                        "faces": {
                            side: {
                                "texture": "#dust",
                                "uv": (
                                    [0, 0, 16, 16]
                                    if side == "south"
                                    else [16, 0, 0, 16]
                                ),
                            }
                            for side in ["north", "south"]
                        },
                    }
                )
            files["models/item/" + target + ".json"] = json.dumps(game, indent=2)
            for tag, im, height in [
                (name, metal, 512),
                (name + "_dust", particles, 256),
            ]:
                key = "textures/item/" + tag + ".png"
                files[key] = im
                files[key + ".mcmeta"] = json.dumps(
                    dict(animation=dict(width=512, height=height, frametime=1))
                )
        files["items/" + item + ".json"] = json.dumps(
            dict(
                model=dict(
                    type="minecraft:condition",
                    property="minecraft:has_component",
                    component="minecraft:enchantments",
                    ignore_default=True,
                    **choices,
                )
            )
        )
        print(tool, len(model["elements"]), flush=True)
    for version, num in [
        ("1.21.4", 46),
        ("1.21.5", 55),
        ("1.21.10", [69, 0]),
        ("26.3", [97, 1]),
    ]:
        with zipfile.ZipFile(out / ("EmberFlow-" + version + ".zip"), "w", 8) as z:
            z.writestr(
                "pack.mcmeta",
                json.dumps(
                    {
                        "pack": {
                            **(
                                {"pack_format": num}
                                if isinstance(num, int)
                                else {"min_format": num, "max_format": num}
                            ),
                            "description": "Cobalt Ember | Enchantment Surge",
                        }
                    }
                ),
            )
            for key, value in files.items():
                z.writestr("assets/minecraft/" + key, value)
    return previews


def viewer(previews):
    tpl = (root / "src/viewer.html").read_text(encoding="utf-8")
    vendor = (
        "/*"
        + (root / "vendor/three.LICENSE").read_text()
        + "*/"
        + (root / "vendor/three.js").read_text()
    )
    (out / "EmberFlow.html").write_text(
        tpl.replace("@lib", vendor)
        .replace("@tools", json.dumps(previews, separators=(",", ":")))
        .replace("@fx", (root / "src/fx.js").read_text()),
        encoding="utf-8",
    )


if __name__ == "__main__":
    viewer(build())
