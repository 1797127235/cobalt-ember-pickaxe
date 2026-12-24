"""Validate item references, geometry and animated sprites for all releases."""

from pathlib import Path
from io import BytesIO
import json
import zipfile
from PIL import Image

dist = Path(__file__).resolve().parents[1] / "dist"
base = "assets/minecraft/"
for version, number in (
    ("1.21.4", 46),
    ("1.21.5", 55),
    ("1.21.10", [69, 0]),
    ("26.3", [97, 1]),
):
    with zipfile.ZipFile(dist / f"EmberFlow-{version}.zip") as pack:
        assert pack.testzip() is None
        meta = json.loads(pack.read("pack.mcmeta"))["pack"]
        if isinstance(number, int):
            assert meta["pack_format"] == number
        else:
            assert meta["min_format"] == meta["max_format"] == number
        for name in ("sword", "axe", "shovel", "hoe", "pickaxe"):
            item = json.loads(pack.read(base + f"items/diamond_{name}.json"))["model"]
            assert (
                item["type"] == "minecraft:condition"
                and item["property"] == "minecraft:has_component"
            )
            assert (
                item["component"] == "minecraft:enchantments"
                and item["ignore_default"] is True
            )
            coverage = []
            models = []
            for branch in ("on_false", "on_true"):
                ref = item[branch]["model"].split(":")[1]
                model = json.loads(pack.read(base + "models/" + ref + ".json"))
                models.append(model["elements"])
                for element in model["elements"]:
                    assert all(
                        -16 <= a <= b <= 32
                        for a, b in zip(element["from"], element["to"])
                    )
                    assert element.get("rotation", {}).get("angle", 0) in (
                        0,
                        22.5,
                        -22.5,
                        45,
                        -45,
                    )
                    for face in element["faces"].values():
                        assert face["texture"][1:] in model["textures"]
                        assert all(0 <= value <= 16 for value in face["uv"])
                for kind in ("metal", "dust"):
                    texture = model["textures"][kind].removeprefix("minecraft:")
                    key = base + "textures/" + texture + ".png"
                    image = Image.open(BytesIO(pack.read(key)))
                    anim = json.loads(pack.read(key + ".mcmeta"))["animation"]
                    w, h = anim["width"], anim["height"]
                    assert image.size == (10 * w, 6 * h) and anim["frametime"] == 1
                    if kind == "dust":
                        assert image.getchannel("A").getextrema() == (0, 255)
                        coverage.append(image.getchannel("A").histogram()[255])
                    assert (
                        len(
                            {
                                hash(image.crop((x, y, x + w, y + h)).tobytes())
                                for x in range(0, image.width, w)
                                for y in range(0, image.height, h)
                            }
                        )
                        == 60
                    )
            assert models[0] == models[1]
            assert coverage[1] > coverage[0] * 10
            print(version, name, round(coverage[1] / coverage[0], 1), "x dust coverage")
