"""Rafika without the hijab: the "_hair" art layers. The hijab stays as an accessory (catalog.js HEADWEAR).

Source: design/avatar25d/hair/kontext_dress_cream.jpg, the cream-dress body picture with the hijab replaced by
her hair, made with FLUX.1 Kontext [dev] (image editing, same camera: the face stays exactly in place).
Her hair and neck from that picture go on every outfit, so she looks the same in all of them:
  * body_<outfit>_hair.webp  the outfit with her hair; where the hijab covered the neckline, a plain round
                             neckline in the outfit's colour
  * mask_<outfit>_hair.webp  R: clothes (outfit recolouring), G: empty (no hijab)
  * head_<name>_hair.webp    every head (expressions and mouth shapes) cut down to the face, so lip sync and
                             expressions are the drawn ones, unchanged
Run: python scripts/build_rafika_hair.py
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_avatar25d import silhouette  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "design" / "avatar25d" / "hair" / "kontext_dress_cream.jpg"
ART = ROOT / "app" / "static" / "avatar" / "art" / "female"


def save(im, path, q=88, alpha=False):
    im.save(path, "WEBP", quality=q, method=6)   # already at the art size (the layers' sharpening is in them)


def scarf(name, grow):
    m = np.asarray(Image.open(ART / f"mask_{name}.webp").convert("RGB"))[..., 1] > 40
    return cv2.dilate(m.astype(np.uint8), np.ones((grow, grow), np.uint8)).astype(bool)


def main():
    man = json.loads((ART / "manifest.json").read_text())
    w, h = man["size"]
    g = {k: int(v) for k, v in man["geom"].items()}
    gen = Image.open(SRC).convert("RGB").resize((w, h), Image.LANCZOS)
    ga = np.asarray(gen).astype(float)
    hsv = cv2.cvtColor(ga.astype(np.uint8), cv2.COLOR_RGB2HSV).astype(float)
    yy, xx = np.mgrid[0:h, 0:w]
    hair = (hsv[..., 2] < 120) & (hsv[..., 0] <= 25)
    hair = cv2.morphologyEx(hair.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)).astype(bool)
    # the round neckline of the source dress: above it neck, hair and backdrop come from the source,
    # below it (where the hijab hung) the outfit's own colour is painted
    collar = 462 - ((xx - 303) / 72.0) ** 2 * 22
    dress = silhouette(gen, g) & ~(hair & (hsv[..., 2] < 95)) & (yy >= collar)
    dress = cv2.morphologyEx(dress.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)).astype(bool)
    ref = scarf("dress_cream", 25)
    head = np.asarray(Image.open(ART / "head_smile.webp"))[..., 3] > 20
    shade = (0.86 + 0.14 * np.clip((yy - collar) / 12.0, 0, 1))[..., None]   # a soft shadow under the neckline
    beside = np.zeros((h, w), bool); beside[522:550, 180:250] = True; beside[522:550, 356:426] = True
    for name in man["bodies"]:
        body = np.asarray(Image.open(ART / f"body_{name}.webp").convert("RGB")).astype(float)
        mask = np.asarray(Image.open(ART / f"mask_{name}.webp").convert("RGB"))
        region = (scarf(name, 15) & ref & (yy < 516)) | head | hair | (ref & (yy < 440))
        fill = region & dress & (yy < 516)
        out = body.copy()
        take = region & ~dress
        out[take] = ga[take]
        colour = np.median(body[beside], axis=0)            # the outfit just below, either side of the chest
        soft = cv2.GaussianBlur(fill.astype(np.float32), (0, 0), 3)[..., None]
        out = out * (1 - soft) + np.clip(colour * shade, 0, 255) * soft
        save(Image.fromarray(out.astype(np.uint8)), ART / f"body_{name}_hair.webp")
        clothes = (mask[..., 0] > 128) & ~region | fill
        m = np.zeros((h, w, 3), np.uint8)
        m[..., 0] = cv2.GaussianBlur(clothes.astype(np.uint8) * 255, (5, 5), 0)
        save(Image.fromarray(m), ART / f"mask_{name}_hair.webp", q=80)
    core = np.clip((1.0 - np.sqrt(((xx - 302) / 104.0) ** 2 + ((yy - 282) / 104.0) ** 2)) / 0.12, 0, 1)
    heads = sorted(p.stem[5:] for p in ART.glob("head_*.webp") if not p.stem.endswith("_hair"))
    for n in heads:
        rgba = np.asarray(Image.open(ART / f"head_{n}.webp").convert("RGBA")).copy()
        s = np.asarray(Image.open(ART / f"headmask_{n}.webp").convert("L"))
        bare = 1 - cv2.GaussianBlur(s, (0, 0), 2).astype(float) / 255
        s = cv2.dilate(s, np.ones((25, 25), np.uint8))       # the scarf, its rim and shadow: the face fades into the body's face well inside that edge
        keep = cv2.GaussianBlur(255 - s, (0, 0), 9).astype(float) / 255
        keep = np.maximum(keep, core * bare)                # eyes, mouth and chin always fully drawn
        rgba[..., 3] = (rgba[..., 3] * keep).astype(np.uint8)
        save(Image.fromarray(rgba, "RGBA"), ART / f"head_{n}_hair.webp", alpha=True)
    print(f"{len(man['bodies'])} bodies, {len(heads)} heads")


if __name__ == "__main__":
    main()
