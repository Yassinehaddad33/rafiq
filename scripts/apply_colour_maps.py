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
MOUTH = {"female": (302, 326, 58, 44), "male": (312, 366, 64, 62)}   # gen_mouths.py CHAR.<ch>.mouth
SHAPES = ["a", "cons", "e", "fv", "mbp", "o", "u"]
CORE = B.SHEETS["female"]["core"][3]


def map_cells(name, root=MAPS, cols=3):
    im = Image.open(root / f"{name}.png").convert("RGB")
    W, H = im.size
    return [im.crop((round(c * W / cols) + 5, round(r * H / 2) + 5, round((c + 1) * W / cols) - 5, round((r + 1) * H / 2) - 5))
            for r in range(2) for c in range(cols)]


def old_skin(path, layer_file):
    """the skin mask there was: the stored one, else the colour rule the app used (B.skin_mask)"""
    if (ART / path).exists():
        return np.asarray(Image.open(ART / path).convert("RGB"))[..., 2]
    lay = Image.open(ART / layer_file).convert("RGBA")
    m = B.skin_mask(np.asarray(lay.convert("RGB")).astype(float)) & (np.asarray(lay.getchannel("A")) > 20)
    return cv2.GaussianBlur(m.astype(np.uint8) * 255, (3, 3), 0)


def read(cell, orig, layer_file, box=EYES):
    """(clothes, skin) weights 0..255 on the layer's pixels. Gemini keeps the sheet's geometry, so the
    original cell (true colours, a sure match) is lined up on the layer and the map cell is moved the same way"""
    lay = Image.open(ART / layer_file).convert("RGBA")
    flat = Image.new("RGB", lay.size, (245, 233, 214)); flat.paste(lay, (0, 0), lay)
    big = orig.resize((round(cell.width * 1.5), round(cell.height * 1.5)), Image.LANCZOS)
    al, _, score = B.align(big, Image.fromarray(np.asarray(flat)), box)
    a = cv2.warpAffine(np.asarray(cell.resize(big.size, Image.LANCZOS)), B.align.last[0], lay.size,
                       flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    clothes = (r > 170) & (g < 110) & (b > 170)
    skin = (r < 110) & (g > 170) & (b > 170)
    soft = lambda m: cv2.GaussianBlur(cv2.morphologyEx(m.astype(np.uint8) * 255, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), (5, 5), 0)
    print(f"{layer_file}: match {score:.2f}")
    return soft(clothes), soft(skin), np.asarray(lay.getchannel("A"))


def write(path, r=None, b=None, layer_file=None):
    """b is added to the old skin mask: the map fixes its holes (shine) and the old one its edges at the hairline"""
    m = np.zeros((621, 616, 3), np.uint8)
    if r is not None: m[..., 0] = r
    if b is not None: m[..., 2] = np.maximum(b, old_skin(path, layer_file))
    Image.fromarray(m).save(ART / path, "WEBP", quality=85, method=6)


def mouths(skin, mask_name, ch):
    """lip-sync heads: the smile's skin, with each shape's own old mask inside the mouth"""
    cx, cy, rx, ry = MOUTH[ch]
    yy, xx = np.mgrid[0:621, 0:616]
    inside = ((xx - cx) / (rx + 6.0)) ** 2 + ((yy - cy) / (ry + 6.0)) ** 2 < 1
    for s in SHAPES:
        old = old_skin(mask_name(f"m-{s}"), f"head_m-{s}.webp" if ch == "male" else None)
        write(mask_name(f"m-{s}"), b=np.where(inside, old, skin), layer_file=f"head_m-{s}.webp")


def main():
    for sheet in ("outfits_a", "outfits_b"):
        if (MAPS / f"{sheet}.png").exists():
            for n, cell, o in zip(B.SHEETS["female"][sheet][3], map_cells(sheet), map_cells(f"female_{sheet}_hair", B.SRC)):
                c, s, _ = read(cell, o, f"body_{n}_hair.webp")
                write(f"mask_{n}_hair.webp", c, s)
    if (MAPS / "core_hair.png").exists():
        for n, cell, o in zip(CORE, map_cells("core_hair"), map_cells("female_core_hair", B.SRC)):
            c, s, alpha = read(cell, o, f"head_{n}_hair.webp")
            write(f"headmask_{n}_hair.webp", b=np.minimum(s, alpha))
            if n == "smile":
                mouths(np.minimum(s, alpha), lambda k: f"headmask_{k}_hair.webp", "female")
                c, s, _ = read(cell, o, "body_dress_cream_hair.webp")
                write("mask_dress_cream_hair.webp", c, s)
    if (MAPS / "core_hijab.png").exists():
        for n, cell, o in zip(CORE, map_cells("core_hijab"), map_cells("female_core", B.SRC)):
            c, s, alpha = read(cell, o, f"head_{n}.webp")
            write(f"headskin_{n}.webp", b=np.minimum(s, alpha))
            if n == "smile":
                mouths(np.minimum(s, alpha), lambda k: f"headskin_{k}.webp", "female")

    rafik()


def rafik():
    """Rafik: mask_<outfit> (R = clothes, B = skin) and headskin_<head> (B = skin) for every head"""
    global ART
    ART = ART.parent / "male"
    spec = B.SHEETS["male"]
    for sheet in ("outfits_a", "outfits_b"):
        name, cols, _, names = spec[sheet]
        if (MAPS / f"male_{sheet}.png").exists():
            for n, cell, o in zip(names, map_cells(f"male_{sheet}", cols=cols), map_cells(name, B.SRC, cols)):
                c, s, _ = read(cell, o, f"body_{n}.webp", TORSO)
                write(f"mask_{n}.webp", c, s, f"body_{n}.webp")
    if (MAPS / "male_core.png").exists():
        for n, cell, o in zip(spec["core"][3], map_cells("male_core"), map_cells("male_core", B.SRC)):
            c, s, alpha = read(cell, o, f"head_{n}.webp")
            write(f"headskin_{n}.webp", b=np.minimum(s, alpha), layer_file=f"head_{n}.webp")
            if n == "smile":
                mouths(np.minimum(s, alpha), lambda k: f"headskin_{k}.webp", "male")
                c, s, _ = read(cell, o, f"body_{G_DEFAULT}.webp", TORSO)
                write(f"mask_{G_DEFAULT}.webp", c, s, f"body_{G_DEFAULT}.webp")
        for n in spec["expr"][3]:                     # no map for these: the colour rule as before, now stored
            write(f"headskin_{n}.webp", b=np.zeros((621, 616), np.uint8), layer_file=f"head_{n}.webp")


TORSO = (150, 400, 470, 580)                  # Rafik's bodies have no face (the head layer covers it): collar and chest
G_DEFAULT = B.GEOM["male"]["default_body"]

if __name__ == "__main__":
    main()
