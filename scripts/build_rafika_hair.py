"""Rafika without the hijab: the "_hair" art layers. The hijab pictures stay; the person chooses (studio).

Sources (made in the Gemini app from the hijab sheets, same grid, only the hijab replaced by hair):
  design/avatar25d/sheets/female_core_hair.png, female_expr_b_hair.png   (same cells as female_core / _expr_b)
  design/avatar25d/sheets/female_outfits_a_hair.png, female_outfits_b_hair.png (same cells as the outfit sheets)
  design/avatar25d/mouths/grid_hair.png                                   (same 2 x 7 grid as mouths/grid.png)
Outputs in app/static/avatar/art/female/:
  head_<name>_hair.webp     every expression: the drawn face (and neck) of that cell, the hair comes from the body
  head_m-<shape>_hair.webp  the lip-sync mouths, each on the smile face (as scripts/gen_mouths.py does)
  body_<outfit>_hair.webp   every outfit as drawn with her hair (sheets female_outfits_a_hair / _b_hair)
  mask_<outfit>_hair.webp   R: clothes (outfit recolouring)
Every cell is lined up on the eyes and nose of the hijab reference, so glasses, mouths and the portrait crop
are in the same place in both looks.
Run: python scripts/build_rafika_hair.py
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_avatar25d as B  # noqa: E402
import gen_mouths as GM  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "app" / "static" / "avatar" / "art" / "female"
EYES = (140, 120, 265, 205)            # eyes and nose (cell pixels): lines the hair look up on the hijab look
TOP = B.GEOM["female"]["template"]     # the top of the head: lines each expression up on the smile cell
G = B.GEOM["female"]


def face_mask(al):
    """the face, ears and neck of one cell (the skin, filled), cut under the neck"""
    a = np.asarray(al).astype(float)
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    skin = B.skin_mask(a) & (yy < G["cut"] + 20) & (np.abs(xx - G["cx"]) < G["half"])
    skin = cv2.morphologyEx(skin.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(skin)
    big = (lab == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))).astype(np.uint8)
    # fill the eyes, brows and mouth (not skin coloured) but not the hair beside the face
    big = cv2.morphologyEx(big, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
    cnts, _ = cv2.findContours(big, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    out = np.zeros_like(big); cv2.drawContours(out, cnts, -1, 1, -1)
    return out.astype(bool)


def heads(ref):
    spec = B.SHEETS["female"]
    cells = {}
    for key in ("core", "expr"):
        name, cols, rows, names = spec[key]
        cells.update(zip(names, B.cells(name + "_hair", cols, rows)))
    smile, _, _ = B.align(cells["smile"], ref, EYES)
    smile_face = face_mask(smile)
    h, w = smile_face.shape
    yy = np.mgrid[0:h, 0:w][0]
    room = cv2.dilate(smile_face.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))).astype(bool)
    for n, cell in cells.items():
        al = smile if n == "smile" else B.align(cell, smile, TOP)[0]
        m = face_mask(al) & room
        alpha = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.2)
        alpha *= np.clip((G["cut"] + 20 - yy) / 8, 0, 1)
        rgba = np.dstack([np.asarray(al), (alpha * 255).astype(np.uint8)])
        B.save(Image.fromarray(rgba, "RGBA"), ART / f"head_{n}_hair.webp", q=90)
    return smile


def mouths():
    """the 7 lip-sync mouths from grid_hair.png, each on the smile face (same steps as gen_mouths.py)"""
    GM.RAW = ROOT / "design" / "avatar25d" / "mouths" / "hair"
    GM.RAW.mkdir(parents=True, exist_ok=True)
    real_base = GM.base_rgb

    def base_hair(ch):
        if ch != "female":
            return real_base(ch)
        head = Image.open(ART / "head_smile_hair.webp").convert("RGBA")
        side = max(head.size)
        sq = Image.new("RGB", (side, side), GM.BACKDROP)
        sq.paste(head, (0, 0), head)
        return head, sq
    GM.base_rgb = base_hair
    GM.CHAR["female"]["anchor"] = (210, 185, 395, 290)   # eyes and nose only: her hair frames the face differently in the grid
    GM.from_grid(ROOT / "design" / "avatar25d" / "mouths" / "grid_hair.png")
    head, sq = base_hair("female")
    cx, cy, rx, ry = GM.CHAR["female"]["mouth"]
    for shape in GM.SHAPES:
        lined, score = GM.line_up(Image.open(GM.RAW / f"female_{shape}.png"), sq, GM.CHAR["female"]["anchor"])
        m = Image.new("L", sq.size, 0)
        ImageDraw.Draw(m).ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=255)
        m = np.asarray(m.filter(ImageFilter.GaussianBlur(9)).crop((0, 0) + head.size)).astype(float)
        out = head.copy()
        out.paste(lined.convert("RGBA").crop((0, 0) + head.size), (0, 0),
                  Image.fromarray((m * np.asarray(head.getchannel("A")) / 255).astype("uint8")))
        out.save(ART / f"head_m-{shape}_hair.webp", "WEBP", quality=90, method=6)
        print(f"mouth {shape}: match {score:.2f}")


def bodies(smile):
    """every outfit as drawn with her hair (sheets female_outfits_a_hair / _b_hair), lined up on the smile
    cell's eyes and nose so the face layers sit exactly on it"""
    man = json.loads((ART / "manifest.json").read_text())
    w, h = man["size"]
    g = {k: int(v) for k, v in man["geom"].items()}
    ref_bg = B.bg_color(smile)
    spec = B.SHEETS["female"]
    outfits = [("dress_cream", smile, 1.0)]
    for key in ("outfits_a", "outfits_b"):
        name, cols, rows, names = spec[key]
        for n, cell in zip(names, B.cells(name + "_hair", cols, rows)):
            al, _, score = B.align(cell, smile, EYES)
            outfits.append((n, al if n in ("hoodie_cream", "dress_white", "tunic_white") else B.match_backdrop(al, ref_bg), score))   # cream clothes pass for backdrop there
    yy = np.mgrid[0:h, 0:w][0]
    for n, im, score in outfits:
        big = im.resize((w, h), Image.LANCZOS)
        big.filter(ImageFilter.UnsharpMask(1.4, 55, 2)).save(ART / f"body_{n}_hair.webp", "WEBP", quality=88, method=6)
        a = np.asarray(big).astype(float)
        hsv = cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2HSV)
        hair = (hsv[..., 2] < 110) & (hsv[..., 0] <= 25) & (hsv[..., 1] > 60)
        clothes = B.silhouette(big, g) & (yy > g["cut"] - 6) & ~B.skin_mask(a) & ~hair
        clothes = cv2.morphologyEx(clothes.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        m = np.zeros((h, w, 3), np.uint8)
        m[..., 0] = cv2.GaussianBlur(clothes * 255, (5, 5), 0)
        Image.fromarray(m).save(ART / f"mask_{n}_hair.webp", "WEBP", quality=80, method=6)
        print(f"body {n}: match {score:.2f}")
    return len(outfits)


def main():
    ref = B.cells("female_core", 3, 2)[0]          # the hijab reference: same layer geometry for both looks
    smile = heads(ref)
    mouths()
    n = bodies(smile)
    print(f"{n} bodies, heads and mouths built")


if __name__ == "__main__":
    main()
