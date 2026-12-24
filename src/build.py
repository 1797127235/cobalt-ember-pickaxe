from forge import forge, base64, Image, io, json, np, out, root, zipfile
from PIL import ImageDraw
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
    dust = Image.new("RGBA", (256 * 10, 128 * 6))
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
    bottom = {"sword": -3.4, "hoe": -3, "shovel": 1.4}.get(tool, -0.75)
    scale = 256 / 26
    sources = [path(tool, b, (-1) ** j) for j, (b, *_) in enumerate(p)]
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
        a = Image.new("RGBA", (256, 128))
        g = ImageDraw.Draw(a)
        for j, (b, q, r, s, z, o, f, l) in enumerate(p):
            side = (-1) ** j
            u = 8 * b
            birth = (0.04 + 0.085 * u + (r - 0.5) * (0.19 if j < 215 else 1)) % 1
            age = ((t - birth) % 1) / (0.23 + 0.36 * z)
            if age >= 1:
                continue
            sx, sy = sources[j]
            x = 128 + scale * (
                sx
                + np.sign(sx) * (age * (q * 3 - 0.45) + 0.37 * np.sin(age * 6 + o * 6))
            )
            y = 128 - scale * (sy - bottom + age * (1.2 + s * 2.1) + (l - 0.5) * 1.4)
            fade = min(1, age * 10, (1 - age) * 2.1)
            if fade < 0.17:
                continue
            color = (255, 197, 96) if f < 0.46 else (66, 143, 255)
            rr = int(fade * (1.1 if j % 6 else 2.1))
            g.rectangle(
                (int(x), int(y), int(x) + rr, int(y) + rr),
                fill=tuple(int(ch * fade) for ch in color) + (255,),
            )
        dust.paste(a, (frame % 10 * 256, frame // 10 * 128))

    return png(tiles), png(dust), bottom


def build():
    previews = {}
    files = {}
    for tool in paths:
        model, atlas, cache = forge(tool)
        metal, particles, bottom = textures(tool, atlas, cache)
        previews[tool] = dict(
            model=model, texture=base64.b64encode(metal).decode(), path=paths[tool]
        )
        game = deepcopy(model)
        name = "ember_" + tool
        game["textures"] = {
            "metal": "minecraft:item/" + name,
            "particle": "minecraft:item/" + name,
            "dust": "minecraft:item/" + name + "_dust",
        }
        for z in [7.31, 8.69]:
            game["elements"].append(
                {
                    "from": [-5, 8 + bottom, z],
                    "to": [21, 21 + bottom, z],
                    "shade": False,
                    "faces": {
                        side: {
                            "texture": "#dust",
                            "uv": (
                                [0, 0, 16, 16] if side == "south" else [16, 0, 0, 16]
                            ),
                        }
                        for side in ["north", "south"]
                    },
                }
            )
        item = "diamond_" + tool
        files["models/item/" + item + ".json"] = json.dumps(game, indent=2)
        files["items/" + item + ".json"] = json.dumps(
            {"model": {"type": "minecraft:model", "model": "minecraft:item/" + item}}
        )
        for n, im, w, h in [
            (name, metal, 512, 512),
            (name + "_dust", particles, 256, 128),
        ]:
            key = "textures/item/" + n + ".png"
            files[key] = im
            files[key + ".mcmeta"] = json.dumps(
                {"animation": dict(width=w, height=h, frametime=1, interpolate=False)}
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
                            "description": "Cobalt Ember | Animated 3D Diamond Tools",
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
        .replace("@tools", json.dumps(previews))
        .replace("@fx", (root / "src/fx.js").read_text()),
        encoding="utf-8",
    )


if __name__ == "__main__":
    viewer(build())
