"""Rafika's skin and clothes masks from Gemini colour maps (2026-12-04).

Each map in design/avatar25d/colourmaps/ is one of her sheets repainted by Gemini: clothes flat magenta,
skin flat cyan, everything else as drawn. Each cell is lined up on the finished layer by the eyes (which the
map keeps), and the masks are read straight off the colours:
  outfits_a.png / outfits_b.png -> mask_<outfit>_hair  (R = clothes, B = skin)
  core_hair.png                 -> headmask_<core>_hair, mask_dress_cream_hair, and the lip-sync heads
  core_hijab.png                -> headskin_<core> and the hijab lip-sync heads
A missing map is skipped; the masks it would replace stay as build_rafika_hair.py made them.
"""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import build_avatar25d as B  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
MAPS = ROOT / "design" / "avatar25d" / "colourmaps"
ART = ROOT / "app" / "static" / "avatar" / "art" / "female"
EYES = (210, 180, 398, 308)                  # eyes and nose, layer pixels
MOUTH = (300, 322, 48, 36)                   # gen_mouths.py CHAR.female.mouth
SHAPES = ["a", "cons", "e", "fv", "mbp", "o", "u"]
CORE = B.SHEETS["female"]["core"][3]


def map_cells(name):
    im = Image.open(MAPS / f"{name}.png").convert("RGB")
    W, H = im.size
    return [im.crop((round(c * W / 3) + 5, round(r * H / 2) + 5, round((c + 1) * W / 3) - 5, round((r + 1) * H / 2) - 5))
            for r in range(2) for c in range(3)]


def read(cell, layer_file):
    """(clothes, skin) weights 0..255 on the layer's pixels"""
    lay = Image.open(ART / layer_file).convert("RGBA")
    flat = Image.new("RGB", lay.size, (245, 233, 214)); flat.paste(lay, (0, 0), lay)
    big = cell.resize((round(cell.width * 1.5), round(cell.height * 1.5)), Image.LANCZOS)
    big = Image.fromarray(cv2.cvtColor(np.asarray(big), cv2.COLOR_RGB2HSV)[..., [2, 2, 2]])   # grey by value: cyan reads like skin
    al, _, score = B.align(big, Image.fromarray(np.asarray(flat)), EYES)
    a = cv2.warpAffine(np.asarray(cell.resize(big.size, Image.LANCZOS)), B.align.last[0], lay.size,
                       flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    clothes = (r > 170) & (g < 110) & (b > 170)
    skin = (r < 110) & (g > 170) & (b > 170)
    soft = lambda m: cv2.GaussianBlur(cv2.morphologyEx(m.astype(np.uint8) * 255, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), (5, 5), 0)
    print(f"{layer_file}: match {score:.2f}")
    return soft(clothes), soft(skin), np.asarray(lay.getchannel("A"))


def write(path, r=None, b=None):
    """b is added to the old skin mask: the map fixes its holes (shine) and the old one its edges at the hairline"""
    m = np.zeros((621, 616, 3), np.uint8)
    if r is not None: m[..., 0] = r
    if b is not None: m[..., 2] = np.maximum(b, np.asarray(Image.open(ART / path).convert("RGB"))[..., 2])
    Image.fromarray(m).save(ART / path, "WEBP", quality=85, method=6)


def mouths(skin, mask_name):
    """lip-sync heads: the smile's skin, with each shape's own old mask inside the mouth"""
    cx, cy, rx, ry = MOUTH
    yy, xx = np.mgrid[0:621, 0:616]
    inside = ((xx - cx) / (rx + 6.0)) ** 2 + ((yy - cy) / (ry + 6.0)) ** 2 < 1
    for s in SHAPES:
        old = np.asarray(Image.open(ART / mask_name(f"m-{s}")).convert("RGB"))[..., 2]
        write(mask_name(f"m-{s}"), b=np.where(inside, old, skin))


def main():
    for sheet in ("outfits_a", "outfits_b"):
        if (MAPS / f"{sheet}.png").exists():
            for n, cell in zip(B.SHEETS["female"][sheet][3], map_cells(sheet)):
                c, s, _ = read(cell, f"body_{n}_hair.webp")
                write(f"mask_{n}_hair.webp", c, s)
    if (MAPS / "core_hair.png").exists():
        for n, cell in zip(CORE, map_cells("core_hair")):
            c, s, alpha = read(cell, f"head_{n}_hair.webp")
            write(f"headmask_{n}_hair.webp", b=np.minimum(s, alpha))
            if n == "smile":
                mouths(np.minimum(s, alpha), lambda k: f"headmask_{k}_hair.webp")
                c, s, _ = read(cell, "body_dress_cream_hair.webp")
                write("mask_dress_cream_hair.webp", c, s)
    if (MAPS / "core_hijab.png").exists():
        for n, cell in zip(CORE, map_cells("core_hijab")):
            c, s, alpha = read(cell, f"head_{n}.webp")
            write(f"headskin_{n}.webp", b=np.minimum(s, alpha))
            if n == "smile":
                mouths(np.minimum(s, alpha), lambda k: f"headskin_{k}.webp")


if __name__ == "__main__":
    main()
