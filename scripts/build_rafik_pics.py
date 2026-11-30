"""Cut the Gemini picture grids into single looks for the studio.

Usage: python scripts/build_rafik_pics.py SRC_DIR
SRC_DIR holds combos/beards/expressions/glasses/headwear/clothes/hair .webp grids.
Writes app/static/img/pics/<id>.webp (stage picture, 1035x1024, background keyed out,
face lined up with the animated Rafik) and <id>-t.webp (square thumbnail).
"""
import sys, json
from pathlib import Path
import numpy as np, cv2
from PIL import Image, ImageFilter

OUT = Path(__file__).resolve().parent.parent / "app/static/img/pics"
W, H = 1035, 1024
# x0, y0, x1, y1 of each cell in its grid
CELLS = {
  "combos": [("fez-tassel-glasses-x", (0, 0, 455, 768))],
  "beards": [("beard-none", (16, 11, 453, 376)), ("beard-stubble", (469, 11, 906, 376)), ("beard-short", (921, 11, 1359, 376)),
             ("beard-full", (16, 391, 453, 754)), ("beard-moustache", (469, 391, 906, 754)), ("beard-grey", (921, 391, 1359, 754))],
  "clothes": [("jebba-white", (3, 1, 343, 383)), ("jebba-sand", (346, 1, 686, 383)), ("jebba-green", (689, 1, 1028, 383)), ("sweater-navy", (1032, 1, 1372, 383)),
              ("sweater-burgundy", (3, 385, 343, 766)), ("suit", (346, 385, 686, 766)), ("linen", (689, 385, 1028, 766)), ("burnous", (1032, 385, 1372, 766))],
  "expressions": [("x-content", (0, 0, 341, 380)), ("x-laugh", (349, 0, 686, 380)), ("x-calm", (692, 0, 1026, 380)), ("x-shy", (1034, 0, 1376, 380)),
                  ("x-thinking", (0, 388, 341, 768)), ("x-surprised", (435, 388, 935, 768)), ("x-smile", (1034, 388, 1376, 768))],
  "glasses": [("glasses-tortoise", (12, 11, 343, 756)), ("glasses-gold", (352, 11, 683, 756)), ("glasses-black", (692, 11, 1023, 756)), ("glasses-reading", (1032, 11, 1362, 756))],
  "headwear": [("chechia-tassel", (4, 0, 344, 766)), ("chechia", (347, 0, 686, 766)), ("kufi", (689, 0, 1028, 766)), ("cap", (1031, 0, 1371, 766))],
  "hair": [("hair-black", (5, 2, 275, 765)), ("hair-salt", (279, 2, 548, 765)), ("hair-short", (553, 2, 822, 765)), ("hair-grey", (826, 2, 1096, 765)), ("hair-grey-thin", (1100, 2, 1370, 765))],
}
CELLS["combos"] = [("combo-chechia", (0, 0, 455, 768)), ("combo-glasses", (460, 0, 915, 768)), ("combo-both", (920, 0, 1376, 768))]


def bg_alpha(c):
    """Alpha that keys out the plain cream background (with its soft gradient) connected to the cell border."""
    lab = cv2.cvtColor(c, cv2.COLOR_RGB2LAB).astype(np.float32)
    h, w = c.shape[:2]
    k = max(8, w // 8)
    seed = np.zeros((h, w), np.float32); seed[:8, :k] = 1; seed[:8, -k:] = 1
    ref = np.median(lab[seed > 0], 0)
    est = np.broadcast_to(ref, lab.shape).copy()
    for it in range(3):
        d = np.sqrt(((lab - est) ** 2).sum(-1))
        near = (d < (9 if it < 2 else 8)).astype(np.uint8)
        n, lbl = cv2.connectedComponents(near)
        keep = set(np.unique(np.concatenate([lbl[0], lbl[:, 0], lbl[:, -1], lbl[seed > 0]]))) - {0}
        bg = np.isin(lbl, list(keep)).astype(np.float32)
        # the background colour as it drifts across the picture (normalised blur of the known background)
        sg = max(h, w) / 12
        wsum = cv2.GaussianBlur(bg, (0, 0), sg) + 1e-4
        est = np.dstack([cv2.GaussianBlur(lab[..., i] * bg, (0, 0), sg) / wsum for i in range(3)])
        est = np.where((wsum < 0.02)[..., None], ref, est)
    bg = cv2.morphologyEx(bg, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    soft = np.clip((d - 5) / 10, 0, 1)                   # soft edge on hair strands
    grow = cv2.dilate(bg, np.ones((5, 5), np.uint8))
    a = np.where(grow > 0, np.where(bg > 0, 0, soft), 1).astype(np.float32)
    a = cv2.GaussianBlur(a, (0, 0), 0.8)
    return a, ref

def head(c, a):
    """Centre x, ear-level y and width of the face skin."""
    hsv = cv2.cvtColor(c, cv2.COLOR_RGB2HSV).astype(np.float32)
    h, w = c.shape[:2]
    skin = ((hsv[..., 0] >= 3) & (hsv[..., 0] <= 22) & (hsv[..., 1] > 70) & (hsv[..., 1] < 200) & (hsv[..., 2] > 90) & (a > 0.5))
    skin[int(h * 0.72):] = False
    skin = cv2.morphologyEx(skin.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lbl, st, cen = cv2.connectedComponentsWithStats(skin)
    i = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    m = lbl == i
    rows = np.where(m.any(1))[0]
    top, bot = rows[0], rows[-1]
    widths = []
    for y in range(top, top + int((bot - top) * 0.6)):
        xs = np.where(m[y])[0]; widths.append((xs[-1] - xs[0], y, (xs[-1] + xs[0]) / 2))
    wmax, y, cx = max(widths)
    return cx, y, wmax, top

CREAM = np.array([240, 235, 222], np.float32)   # the stage backdrop behind every picture
FACE_W, EAR_Y = 330, 440                          # where the face sits on the 1035x1024 frame

def frame(c, a, hd):
    """Scale and place one cell on the cream frame, feathering its edges into the cream."""
    cx, y, fw, _ = hd
    h, w = c.shape[:2]
    lab = cv2.cvtColor(c, cv2.COLOR_RGB2LAB).astype(np.float32)
    k = max(8, w // 8)
    ref = np.median(np.concatenate([c[:8, :k].reshape(-1, 3), c[:8, -k:].reshape(-1, 3)]).astype(np.float32), 0)
    s = FACE_W / fw
    M = np.float32([[s, 0, W / 2 - cx * s], [0, s, EAR_Y - y * s]])
    img = c.astype(np.float32) + (CREAM - ref)  # match the backdrop tone
    img = img * a[..., None] + CREAM * (1 - a[..., None])   # the plain background becomes exactly the backdrop cream
    out = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT, borderValue=CREAM.tolist())
    # feather every cell edge softly into the cream
    m = np.ones((h, w), np.float32)
    f = max(8, int(min(h, w) * 0.09))
    # below the chin the sides fade much wider, so clothes cut by the cell edge melt into the cream
    yy = np.arange(h, dtype=np.float32)[:, None]
    u = np.clip((yy - (y + fw * 0.35)) / (fw * 0.35), 0, 1)
    fs = f + (w * 0.32 - f) * (u * u * (3 - 2 * u))
    xs = np.arange(w, dtype=np.float32)[None, :]
    ramp = np.minimum.reduce([xs / fs, (w - 1 - xs) / fs,
                              np.arange(h)[:, None].repeat(w, 1) / f, (h - 1 - np.arange(h))[:, None].repeat(w, 1) / (4 * f)])
    m = np.clip(ramp, 0, 1)
    m = m * m * (3 - 2 * m)
    mm = cv2.warpAffine(m, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    # every picture fades out at the same height, like a portrait vignette, so all looks frame alike
    yy = np.arange(H, dtype=np.float32)[:, None]
    u = np.clip((yy - (EAR_Y + FACE_W * 1.05)) / 220, 0, 1)
    mm = mm * (1 - u * u * (3 - 2 * u))
    # only feather where the picture is not plain background anyway
    if s > 1.3:                                  # upscaled: a gentle unsharp mask keeps lines crisp
        bl = cv2.GaussianBlur(out, (0, 0), 0.6 * s)
        out = out + (out - bl) * min(0.55, 0.18 * s)
    out = out * mm[..., None] + CREAM * (1 - mm[..., None])
    return np.clip(out, 0, 255).astype(np.uint8), s

def main(src):
    OUT.mkdir(parents=True, exist_ok=True)
    meta = {}
    for grid, cells in CELLS.items():
        im = np.asarray(Image.open(Path(src) / f"{grid}.webp").convert("RGB"))
        for name, (x0, y0, x1, y1) in cells:
            c = np.ascontiguousarray(im[y0 + 4:y1 - 4, x0 + 4:x1 - 4])  # drop the white grid lines
            a, ref = bg_alpha(c)
            hd = head(c, a)
            out, s = frame(c, a, hd)
            Image.fromarray(out).save(OUT / f"{name}.webp", quality=88, method=6)
            t = Image.fromarray(out).crop((W // 2 - 255, 70, W // 2 + 255, 692)).resize((264, 322), Image.LANCZOS)
            t.save(OUT / f"{name}-t.webp", quality=82, method=6)
            if grid == "clothes":                       # outfit tiles show the clothes, not just the face
                Image.fromarray(out).crop((W // 2 - 330, 150, W // 2 + 330, 955)).resize((264, 322), Image.LANCZOS).save(OUT / f"{name}-b.webp", quality=82, method=6)
            meta[name] = round(s, 2)
    return meta

if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1])))
