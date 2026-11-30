"""Build the 2.5D companion's image layers from the generated character sheets.

    python scripts/build_avatar25d.py            (needs numpy, Pillow and opencv-python; dev-time only)

Input:  design/avatar25d/sheets/*.png   character sheets (grids of the same character, see design/avatar25d/README.md)
Output: app/static/avatar/art/<character>/   WebP layers + manifest.json

How the layers fit:
  * every cell is aligned to the character's reference cell (its first expression) by multi-scale
    template matching on the top of the head (chechia or hijab), which never changes between cells;
  * expression cells become HEAD layers: the head (cap/hijab, face, beard) with a transparent
    background, cut just under the chin with a soft edge;
  * outfit and gesture cells become BODY layers: the full aligned cell;
  * at runtime a head layer sits on a body layer, so every outfit and gesture shows the same face,
    and blinking or talking only swaps the head layer (all heads come from aligned cells);
  * a mask per body marks the clothes (recolouring) and, for the female character, the hijab.
"""
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "design" / "avatar25d" / "sheets"
OUT = ROOT / "app" / "static" / "avatar" / "art"
SCALE = 1.5          # stored size relative to the generated cells (slight upscale + sharpening)

# name -> (sheet, columns, rows, [cell names in reading order])
SHEETS = {
    "male": {
        "core": ("male_core", 3, 2, ["smile", "blink", "ah", "oh", "ee", "listening"]),
        "expr": ("male_expr_b", 3, 2, ["thinking", "laughing", "concerned", "surprised", "encouraging", "happy"]),
        "outfits_a": ("male_outfits_a", 3, 2, ["hoodie_black", "hoodie_cream", "sweater_green", "suit_black", "shirt_tie", "sweater_navy"]),
        "outfits_b": ("male_outfits_b", 4, 2, ["jebba_sand", "jebba_burgundy", "jebba_teal", "shirt_lavender", "linen_sky", "linen_beige", "shirt_red", "polo_olive"]),
        "gestures": ("male_gestures_a", 4, 2, ["jebba_white:wave", "jebba_white:thumbs", "jebba_white:celebrate", "jebba_white:heart",
                                                "jebba_burgundy:wave", "jebba_burgundy:thumbs", "jebba_burgundy:celebrate", "jebba_burgundy:heart"]),
    },
    "female": {
        "core": ("female_core", 3, 2, ["smile", "blink", "ah", "oh", "ee", "listening"]),
        "expr": ("female_expr_b", 3, 2, ["thinking", "laughing", "concerned", "surprised", "encouraging", "happy"]),
        "outfits_a": ("female_outfits_a", 3, 2, ["hoodie_cream", "cardigan_rose", "sweater_sage", "blazer_navy", "blouse_black", "coat_camel"]),
        "outfits_b": ("female_outfits_b", 3, 2, ["kaftan_burgundy", "kaftan_teal", "dress_white", "tunic_sky", "blouse_yellow", "tunic_white"]),
    },
}
# per character, in the reference cell's pixels: the stable part of the head used for alignment,
# the head layer's window (centre x, half width) and the cut line under the chin
GEOM = {
    "male": {"template": (91, 16, 279, 150), "cx": 185, "half": 112, "cut": 296, "default_body": "jebba_white", "collar_band": 42, "erase_stop": 40},
    "female": {"template": (108, 20, 298, 128), "cx": 202, "half": 128, "cut": 252, "default_body": "dress_cream", "erase": False},
}


def cells(name, cols, rows, inset=5):
    im = Image.open(SRC / f"{name}.png").convert("RGB")
    W, H = im.size
    out = []
    for r in range(rows):
        for c in range(cols):
            x0, y0 = round(c * W / cols) + inset, round(r * H / rows) + inset
            x1, y1 = round((c + 1) * W / cols) - inset, round((r + 1) * H / rows) - inset
            out.append(im.crop((x0, y0, x1, y1)))
    return out


def bg_color(im):
    a = np.asarray(im).astype(float)
    pts = np.concatenate([a[3:18, 3:18].reshape(-1, 3), a[3:18, -18:-3].reshape(-1, 3)])
    return pts.mean(0)


def align(cell, ref, box):
    """scale and move `cell` so the top of its head lands on the reference's"""
    g_ref = cv2.cvtColor(np.asarray(ref), cv2.COLOR_RGB2GRAY)
    x0, y0, x1, y1 = box
    tpl = g_ref[y0:y1, x0:x1]
    g = cv2.cvtColor(np.asarray(cell), cv2.COLOR_RGB2GRAY)
    best = (-2, 1, 0, 0)
    for s in np.arange(0.70, 1.42, 0.01):
        gs = cv2.resize(g, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
        if gs.shape[0] < tpl.shape[0] or gs.shape[1] < tpl.shape[1]:
            continue
        res = cv2.matchTemplate(gs, tpl, cv2.TM_CCOEFF_NORMED)
        _, mx, _, loc = cv2.minMaxLoc(res)
        if mx > best[0]:
            best = (mx, s, loc[0], loc[1])
    score, s, lx, ly = best
    # scale + move in one warp; the edges are extended (not filled flat) where the cell had to shrink
    M = np.float32([[s, 0, x0 - lx], [0, s, y0 - ly]])
    align.last = (M, ref.size)
    return Image.fromarray(warp_soft(np.asarray(cell), M, ref.size, bg_color(cell))), float(s), float(score)


def warp_soft(a, M, size, bg):
    """move a cell; where the moved cell does not reach the edge, fade into the backdrop colour instead
    of stretching the last row of pixels (which smeared arms that touch the edge)"""
    out = cv2.warpAffine(a, M, size, flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    inside = cv2.warpAffine(np.ones(a.shape[:2], np.float32), M, size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    fade = cv2.GaussianBlur((inside > 0.99).astype(np.float32), (0, 0), 6)
    fade = np.minimum(fade * 1.6, 1)[..., None]
    return (out * fade + np.array(bg, np.float32) * (1 - fade)).clip(0, 255).astype(np.uint8)


def warp_mask(mask_img):
    """a mask made on the original cell, moved like the cell; nothing is invented at the stretched edges"""
    M, size = align.last
    return Image.fromarray(cv2.warpAffine(np.asarray(mask_img), M, size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0))


def head_sil(im, g):
    """the head's silhouette (above the chin cut, inside the head window)"""
    sil = silhouette(im, g)
    h, w = sil.shape
    yy, xx = np.mgrid[0:h, 0:w]
    return sil & (yy < g["cut"]) & (np.abs(xx - g["cx"]) < g["half"])


def refine(cell, al, ref_sil, g):
    """second pass for head cells: match the head's silhouette (size and position) to the reference's,
    so switching expressions never makes the head jump or change size"""
    sil = head_sil(al, g)
    a0, a1 = ref_sil.sum(), sil.sum()
    if a1 < 1000:
        return al
    k = float(np.sqrt(a0 / a1))
    ys0, xs0 = np.nonzero(ref_sil); ys1, xs1 = np.nonzero(sil)
    # anchor on the top of the head and the centre line (the chin side is cut and changes with the mouth)
    c0 = np.array([xs0.mean(), np.percentile(ys0, 2)]); c1 = np.array([xs1.mean(), np.percentile(ys1, 2)])
    if not (0.88 < k < 1.12) or np.abs(c0 - c1).max() > 40:
        return al
    M, size = align.last
    M2 = M.copy()
    M2[:, :2] *= k
    M2[0, 2] = k * M[0, 2] + c0[0] - k * c1[0]
    M2[1, 2] = k * M[1, 2] + c0[1] - k * c1[1]
    align.last = (M2, size)
    return Image.fromarray(warp_soft(np.asarray(cell), M2, size, bg_color(cell)))


def erase_head(im, zone, g, mask=None):
    """paint the backdrop over the body's own head, so when the head layer tilts or nods nothing
    underneath can show (no double chechia, no double hijab). The neck under the chin stays."""
    m = zone.copy()
    if g.get("erase") is False:
        m[:] = False                      # the hijab: nothing to erase (the head stays still on the body)
    m[g["cut"] - g.get("erase_stop", 6):, :] = False   # keep the body's own neck and lower beard
    m8 = m.astype(np.uint8) * 255
    out = Image.fromarray(cv2.inpaint(np.asarray(im), m8, 9, cv2.INPAINT_TELEA))
    if mask is not None:
        mk = np.asarray(mask).copy(); mk[m] = 0
        mask = Image.fromarray(mk)
    return out, mask


def head_layer(im, g):
    a = np.asarray(im).astype(float)
    bg = bg_color(im)
    d = np.sqrt(((a - bg) ** 2).sum(-1))
    fg = np.clip((d - 16) / 20, 0, 1)
    # solid silhouette: everything that is not the backdrop is the head, even bright highlights close to
    # the backdrop's colour (so nothing underneath can show through)
    inside = silhouette(im, g)
    fg = cv2.GaussianBlur(inside.astype(np.float32), (0, 0), 1.0)
    h, w = fg.shape
    yy, xx = np.mgrid[0:h, 0:w]
    keep = np.clip((g["cut"] - yy) / 9 + 0.5, 0, 1)
    win = np.clip((g["half"] - np.abs(xx - g["cx"])) / 7 + 0.5, 0, 1)
    alpha = fg * keep * win
    if g.get("collar_band"):
        # the heads were drawn wearing the white jebba: under the beard keep only skin and beard, so no
        # piece of its cream and gold collar shows over a hoodie, a shirt or a suit
        hsv = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2HSV).astype(float)
        hh, ss, vv = hsv[..., 0], hsv[..., 1], hsv[..., 2]
        body = vv < 95                    # the beard (the neck under it comes from each outfit's own picture)
        body = cv2.morphologyEx(body.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        body = cv2.GaussianBlur(body.astype(np.float32), (0, 0), 1.2)
        band = np.clip((yy - (g["cut"] - g["collar_band"])) / 8, 0, 1)
        alpha = alpha * (1 - band * (1 - body))
    alpha = (alpha * 255).astype(np.uint8)
    rgba = im.convert("RGBA")
    rgba.putalpha(Image.fromarray(alpha).filter(ImageFilter.GaussianBlur(0.7)))
    return rgba


def skin_mask(a):
    hsv = cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2HSV).astype(float)
    hh, ss, vv = hsv[..., 0], hsv[..., 1] / 255, hsv[..., 2] / 255
    return (hh >= 2) & (hh <= 22) & (ss > 0.36) & (ss < 0.8) & (vv > 0.3)


def background(im):
    """the backdrop: grown from the left, right and top edges pixel by pixel (follows its soft gradient)"""
    a = cv2.GaussianBlur(np.asarray(im), (5, 5), 0).copy()
    h, w = a.shape[:2]
    flood = np.zeros((h + 2, w + 2), np.uint8)
    seeds = [(0, y) for y in range(0, h, 8)] + [(w - 1, y) for y in range(0, h, 8)] + [(x, 0) for x in range(0, w, 8)]
    for x, y in seeds:
        if flood[y + 1, x + 1] == 0:
            cv2.floodFill(a, flood, (x, y), (0, 0, 0), (3, 3, 3), (3, 3, 3), cv2.FLOODFILL_MASK_ONLY | (255 << 8) | 8)
    # never further than this from the backdrop's own colours (stops leaks into cream and white clothes)
    ref = np.concatenate([np.asarray(im)[:, :6].reshape(-1, 3), np.asarray(im)[:, -6:].reshape(-1, 3)]).astype(float)
    lo, hi = ref.min(0) - 6, ref.max(0) + 6
    px = np.asarray(im).astype(float)
    in_range = ((px >= lo) & (px <= hi)).all(-1)
    bgm = (flood[1:-1, 1:-1] > 0) & in_range
    return cv2.morphologyEx(bgm.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)


def silhouette(im, g):
    """the character (not the backdrop), by GrabCut: certain backdrop at the outer edges, certain
    character down the middle of the head and chest, the rest decided by colour and contours together.
    Works for cream and white clothes, which a colour threshold alone confuses with the backdrop."""
    a = np.asarray(im).copy()
    h, w = a.shape[:2]
    bgm = background(im)
    mask = np.full((h, w), cv2.GC_PR_FGD, np.uint8)
    mask[bgm] = cv2.GC_PR_BGD
    # certain backdrop: the outer edges, but only where they really are backdrop (raised arms and
    # waving hands can reach the edge of a gesture cell)
    edge = np.zeros((h, w), bool); edge[:, :8] = True; edge[:, -8:] = True; edge[:6, :] = True
    mask[edge & bgm] = cv2.GC_BGD
    cx = g["cx"]
    mask[g["cut"] - 120:g["cut"] - 30, cx - 25:cx + 25] = cv2.GC_FGD      # the face
    mask[g["cut"] + 25:h - 4, cx - 45:cx + 45] = cv2.GC_FGD               # the chest
    bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(a, mask, None, bgd, fgd, 6, cv2.GC_INIT_WITH_MASK)
    fg = (mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD)
    fg = cv2.morphologyEx(fg.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    # keep the biggest connected piece (the character), fill its holes
    n, lab, stats, _ = cv2.connectedComponentsWithStats(fg)
    if n > 1:
        big = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        fg = (lab == big).astype(np.uint8)
    cnts, _ = cv2.findContours(fg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    out = np.zeros_like(fg); cv2.drawContours(out, cnts, -1, 1, -1)
    return out.astype(bool)


ZONE = {}


def match_backdrop(im, ref_bg):
    """give every picture the reference's backdrop colour (only the backdrop changes), so swapping
    outfits or gesture poses never shows a slightly different cream rectangle"""
    a = np.asarray(im).astype(np.float32)
    bgm = background(im).astype(np.float32)
    soft = cv2.GaussianBlur(bgm, (0, 0), 3)[..., None]
    shift = (np.array(ref_bg, np.float32) - np.array(bg_color(im), np.float32))
    return Image.fromarray((a + shift * soft).clip(0, 255).astype(np.uint8))


FACE = {}
def face_mask(ref, char):
    """the face inside the hijab opening: one oval measured on the reference cell. Every head is aligned
    to that cell, so the same oval serves all of them and the hijab colour never reaches the face."""
    h, w = ref.size[1], ref.size[0]
    m = np.zeros((h, w), np.uint8)
    cv2.ellipse(m, (201, 168), (71, 84), 0, 0, 360, 255, -1)
    FACE[char] = m > 0
    return FACE[char]


def masks_for_body(im, g, char):
    """R: clothes, G: hijab (female). Background, skin, beard and the head stay out."""
    a = np.asarray(im).astype(float)
    fg = silhouette(im, g)
    h, w = fg.shape
    yy, xx = np.mgrid[0:h, 0:w]
    skin = skin_mask(a)
    r, gg, b = a[..., 0], a[..., 1], a[..., 2]
    cap = (r > 80) & (r > gg * 1.7) & (r > b * 1.5) & (yy < g["cut"] - 40)
    hijab = np.zeros_like(fg)
    if char == "female":
        # hijab: the beige of the reference hijab, around the head and over the shoulders
        ref = np.array([196, 168, 146.0])
        hsv = cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2HSV).astype(float)
        # the drape: the beige's hue at any brightness (shaded folds included), not too saturated
        near = (np.abs(hsv[..., 0] - 14) < 7) & (hsv[..., 1] > 30) & (hsv[..., 1] < 120) & (hsv[..., 2] > 70)
        face = FACE.get(char, np.zeros_like(fg))
        hijab = fg & ~face & (((yy < g["cut"]) & ~skin) | (near & (yy < g["cut"] + 110)))
        hijab = cv2.morphologyEx(hijab.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((11, 11), np.uint8)).astype(bool) & fg & ~face
    below = yy > g["cut"] - 6
    if ZONE.get(char) is not None:
        below = below | ~ZONE[char]          # raised arms in a gesture pose are clothes too
    clothes = fg & below & ~hijab & ~cap
    clothes = cv2.morphologyEx(clothes.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)).astype(bool) & fg & ~skin
    m = np.zeros((h, w, 3), np.uint8)
    m[..., 0] = cv2.GaussianBlur((clothes * 255).astype(np.uint8), (5, 5), 0)
    m[..., 1] = cv2.GaussianBlur((hijab * 255).astype(np.uint8), (5, 5), 0)
    return Image.fromarray(m)


def head_hijab_mask(head_rgba, g):
    """in a head layer everything but the face oval is the headscarf"""
    alpha = np.asarray(head_rgba.getchannel("A")) > 100
    m = (alpha & ~FACE["female"]).astype(np.uint8) * 255
    return Image.fromarray(cv2.GaussianBlur(m, (5, 5), 0))


def save(im, path, alpha=False, q=88):
    w, h = im.size
    im = im.resize((round(w * SCALE), round(h * SCALE)), Image.LANCZOS)
    if im.mode == "RGBA":
        rgb, a = im.convert("RGB").filter(ImageFilter.UnsharpMask(1.4, 55, 2)), im.getchannel("A")
        im = rgb.convert("RGBA"); im.putalpha(a)
    elif im.mode == "RGB":
        im = im.filter(ImageFilter.UnsharpMask(1.4, 55, 2))
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, "WEBP", quality=q, method=6)


def build(char):
    spec, g = SHEETS[char], GEOM[char]
    out = globals()["OUT"] / char
    core = cells(*spec["core"][:3])
    ref = core[0]
    if char == "female":
        face_mask(ref, char)
    manifest = {"size": [round(ref.size[0] * SCALE), round(ref.size[1] * SCALE)], "heads": [], "bodies": [], "gestures": {},
                "geom": {k: (v * SCALE if isinstance(v, (int, float)) else v) for k, v in g.items() if k in ("cx", "half", "cut")},
                "alignment": {}}
    # heads (expressions), all aligned to the reference
    ref_sil = head_sil(ref, g)
    zone = np.zeros(ref_sil.shape, bool)
    for key in ("core", "expr"):
        name, cols, rows, names = spec[key]
        for n, cell in zip(names, cells(name, cols, rows)):
            if key == "core" and n == "smile":
                al, s, score = cell, 1.0, 1.0
            else:
                al, s, score = align(cell, ref, g["template"])
                al = refine(cell, al, ref_sil, g)
            hl = head_layer(al, g)
            zone |= np.asarray(hl.getchannel("A")) > 20
            save(hl, out / f"head_{n}.webp", q=90)
            if char == "female":
                save(head_hijab_mask(head_layer(al, g), g).convert("L").convert("RGB"), out / f"headmask_{n}.webp", q=80)
            manifest["heads"].append(n)
            manifest["alignment"][f"head:{n}"] = [round(s, 3), round(score, 3)]
    # bodies: the reference outfit, then the outfit sheets
    bodies = [(g["default_body"], ref, 1.0, 1.0, None)]
    warp_inside = {}
    for key in ("outfits_a", "outfits_b"):
        name, cols, rows, names = spec[key]
        for n, cell in zip(names, cells(name, cols, rows)):
            al, s, score = align(cell, ref, g["template"])
            # the cut line is in the reference's pixels: measure the mask on the aligned image, keep only
            # what lies inside the original cell (the stretched border is not clothing)
            warp_inside[n] = warp_mask(Image.new("L", cell.size, 255))
            bodies.append((n, al, s, score, None))
    # bodies: a margin that covers a head tilt of about 1.5 degrees. Gesture poses: almost none, so arms
    # raised beside the head stay whole (the head does not move on its own during a drawn pose)
    zone_pose = cv2.dilate(zone.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) > 0
    ZONE[char] = zone_pose
    zone = cv2.dilate(zone.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17))) > 0
    ref_bg = bg_color(ref)
    for n, im, s, score, mask in bodies:
        mask = masks_for_body(im, g, char)
        if n != g["default_body"]:
            m2 = np.asarray(mask).copy(); m2[np.asarray(warp_inside[n]) < 250] = 0; mask = Image.fromarray(m2)
        im, mask = erase_head(im, zone, g, mask)
        im = match_backdrop(im, ref_bg)
        save(im, out / f"body_{n}.webp")
        save(mask, out / f"mask_{n}.webp", q=80)
        manifest["bodies"].append(n)
        manifest["alignment"][f"body:{n}"] = [round(s, 3), round(score, 3)]
    # gesture frames (bodies with arms in a pose)
    if "gestures" in spec:
        name, cols, rows, names = spec["gestures"]
        for n, cell in zip(names, cells(name, cols, rows)):
            outfit, gesture = n.split(":")
            al, s, score = align(cell, ref, g["template"])
            inside = warp_mask(Image.new("L", cell.size, 255))
            m = np.asarray(masks_for_body(al, g, char)).copy()
            m[np.asarray(inside) < 250] = 0
            al, gm = erase_head(al, zone_pose, g, Image.fromarray(m))
            al = match_backdrop(al, bg_color(ref))
            save(al, out / f"gesture_{outfit}_{gesture}.webp")
            save(gm, out / f"gmask_{outfit}_{gesture}.webp", q=80)
            manifest["gestures"].setdefault(outfit, []).append(gesture)
            manifest["alignment"][f"gesture:{n}"] = [round(s, 3), round(score, 3)]
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    low = {k: v for k, v in manifest["alignment"].items() if v[1] < 0.6}
    print(char, len(manifest["heads"]), "heads,", len(manifest["bodies"]), "bodies,", sum(len(v) for v in manifest["gestures"].values()), "gestures; weak matches:", low)


if __name__ == "__main__":
    # build into a fresh folder next to the real one, then swap: the app never sees a half-built set
    import shutil
    final, tmp = OUT, OUT.with_name("art.building")
    shutil.rmtree(tmp, ignore_errors=True)
    OUT = tmp
    for c in SHEETS:
        build(c)
    old = final.with_name("art.old")
    shutil.rmtree(old, ignore_errors=True)
    if final.exists():
        final.rename(old)
    tmp.rename(final)
    shutil.rmtree(old, ignore_errors=True)
    print("art updated:", final)
