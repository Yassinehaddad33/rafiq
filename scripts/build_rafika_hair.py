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


CHIN_FILL = 300                         # layer rows above the mouth (catalog.js female mouth y=326): filled to the outline
EYE_HOLES = [(244, 214), (356, 212)]     # catalog.js CHARACTERS.female.eyes (layer pixels): never tinted as skin


def hair_mask(a):
    """her hair: dark warm brown, grown into its lighter strands (only those touching the dark core)"""
    hsv = cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2HSV)
    strong = (hsv[..., 2] < 110) & (hsv[..., 0] <= 25) & (hsv[..., 1] > 90)   # black clothes are far less saturated
    weak = (hsv[..., 2] < 140) & (hsv[..., 0] <= 25) & (hsv[..., 1] > 70)
    n, lab = cv2.connectedComponents(weak.astype(np.uint8))
    keep = np.intersect1d(np.unique(lab[strong]), np.unique(lab[:250]))   # connected to the top of her head
    keep = keep[keep > 0]
    out = cv2.dilate(np.isin(lab, keep).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    out[505:] = False                       # her hair ends above the chest: below is clothing, even black
    return out


def skin_weight(a, region):
    """B channel of the masks: where a skin tone applies (soft), inside `region` (the face, the neck)"""
    hsv = cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2HSV).astype(float)
    hh, ss, vv = hsv[..., 0], hsv[..., 1] / 255, hsv[..., 2] / 255
    # all of the region is skin except brows, lashes, the eyes and teeth (shine and lips take the tone too)
    yy = np.mgrid[0:a.shape[0], 0:a.shape[1]][0]
    teeth = (ss < 0.10) & (vv > 0.8) & (yy > 290) & (yy < 380)        # shine on the forehead stays skin
    m = region & (vv > 0.35) & ~teeth
    eyes = np.zeros(m.shape, np.uint8)
    for x, y in EYE_HOLES:
        cv2.ellipse(eyes, (x, y), (36, 26), 0, 0, 360, 1, -1)
    m &= eyes == 0
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    return cv2.GaussianBlur(m * 255, (0, 0), 1.2).astype(np.uint8)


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
    # Above the mouth an expression's face is filled to its convex outline: the forehead shine and shadowed eyes
    # aren't skin coloured, and a gap open to the edge stayed see-through, so the body's smile eye and forehead
    # showed through (thinking, encouraging). The smile itself stays as drawn: the body under it is the same face.
    hull = lambda m: cv2.fillPoly(np.zeros(m.shape, np.uint8), [cv2.convexHull(cv2.findNonZero(m.astype(np.uint8)))], 1).astype(bool)
    upper = yy < CHIN_FILL
    room = cv2.dilate((smile_face | (hull(smile_face) & upper)).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))).astype(bool)
    for n, cell in cells.items():
        al = smile if n == "smile" else B.align(cell, smile, TOP)[0]
        m = face_mask(al)
        if n != "smile":
            m |= hull(m) & upper
        m &= room
        alpha = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.2)
        alpha *= np.clip((G["cut"] + 20 - yy) / 8, 0, 1)
        rgba = np.dstack([np.asarray(al), (alpha * 255).astype(np.uint8)])
        B.save(Image.fromarray(rgba, "RGBA"), ART / f"head_{n}_hair.webp", q=90)
    head_skin(cells.keys())
    return smile


def head_skin(names):
    """headmask_<name>_hair.webp: B = skin (for the skin tone), on the stored head layer"""
    for n in names:
        rgba = np.asarray(Image.open(ART / f"head_{n}_hair.webp").convert("RGBA")).astype(float)
        m = np.zeros(rgba.shape[:2] + (3,), np.uint8)
        m[..., 2] = skin_weight(rgba[..., :3], rgba[..., 3] > 20)
        Image.fromarray(m).save(ART / f"headmask_{n}_hair.webp", "WEBP", quality=85, method=6)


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
    head_skin([f"m-{shape}" for shape in GM.SHAPES])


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
    yy, xx = np.mgrid[0:h, 0:w]
    for n, im, score in outfits:
        big = im.resize((w, h), Image.LANCZOS)
        big.filter(ImageFilter.UnsharpMask(1.4, 55, 2)).save(ART / f"body_{n}_hair.webp", "WEBP", quality=88, method=6)
        a = np.asarray(big).astype(float)
        hair = hair_mask(a)
        sil = B.silhouette(big, g)
        near = cv2.dilate(sil.astype(np.uint8), np.ones((31, 31), np.uint8)).astype(bool)
        sil |= near & (np.sqrt(((a - np.array(B.bg_color(big))) ** 2).sum(-1)) > 22)   # pale clothes at the edges
        # her neck: the skin connected to the face (a camel or sand garment is skin-coloured but not connected)
        k, lab = cv2.connectedComponents(B.skin_mask(a).astype(np.uint8))
        ids = np.unique(lab[: g["cut"] - 6][lab[: g["cut"] - 6] > 0])
        neck = np.isin(lab, ids) & (np.abs(xx - g["cx"]) < 75) & (yy < 480)
        neck = cv2.dilate(neck.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
        clothes = sil & (yy > g["cut"] - 6) & ~hair & ~neck
        clothes = cv2.morphologyEx(clothes.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)).astype(bool) & ~hair & ~neck
        k, lab, st, _ = cv2.connectedComponentsWithStats(clothes.astype(np.uint8))
        clothes = np.isin(lab, [i for i in range(1, k) if st[i, cv2.CC_STAT_AREA] > 600])   # no specks on the neck
        m = np.zeros((h, w, 3), np.uint8)
        m[..., 0] = cv2.GaussianBlur(clothes.astype(np.uint8) * 255, (5, 5), 0)
        oval = ((xx - 302) / 118.0) ** 2 + ((yy - 262) / 175.0) ** 2 < 1      # her face, not the backdrop beside the hair
        face = sil & oval & (yy < g["cut"] - 6) & ~hair
        m[..., 2] = skin_weight(a, (neck | face) & ~clothes & ~hair)
        Image.fromarray(m).save(ART / f"mask_{n}_hair.webp", "WEBP", quality=80, method=6)
        print(f"body {n}: match {score:.2f}")
    return len(outfits)


def hijab_head_skin():
    """headskin_<name>.webp: B = skin of the hijab look's heads (the face inside the scarf), for the skin tone"""
    for p in sorted(ART.glob("head_*.webp")):
        n = p.stem[5:]
        if n.endswith("_hair"):
            continue
        rgba = np.asarray(Image.open(p).convert("RGBA")).astype(float)
        scarf = np.asarray(Image.open(ART / f"headmask_{n}.webp").convert("L")) > 100
        scarf = cv2.dilate(scarf.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
        m = np.zeros(rgba.shape[:2] + (3,), np.uint8)
        m[..., 2] = skin_weight(rgba[..., :3], (rgba[..., 3] > 20) & ~scarf)
        Image.fromarray(m).save(ART / f"headskin_{n}.webp", "WEBP", quality=85, method=6)


def main():
    ref = B.cells("female_core", 3, 2)[0]          # the hijab reference: same layer geometry for both looks
    hijab_head_skin()
    smile = heads(ref)
    mouths()
    n = bodies(smile)
    print(f"{n} bodies, heads and mouths built")


if __name__ == "__main__":
    main()
