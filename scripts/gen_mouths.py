"""Make Rafik's (and Rafika's) talking mouths: one head per mouth shape, on the SAME face.

The drawn "ah/ee/oh" heads also changed the eyes, brows and beard, so the whole face jumped while he talked.
This asks Gemini to redraw only the mouth of the smile head, lines each answer up with the smile head
(template matching on the eyes and nose, which never change), and keeps ONLY a soft oval around the mouth
from it: everything else is the smile head, pixel for pixel.

Run on the owner's computer (needs the Gemini key, which is never printed):
    pip install numpy pillow opencv-python
    python scripts/gen_mouths.py --env PATH/TO/.env            (all shapes, both characters; skips ones made)
    python scripts/gen_mouths.py --env PATH/TO/.env --only male:a --force
    python scripts/gen_mouths.py --build                       (no Gemini: rebuild heads from design/avatar25d/mouths/)
    python scripts/gen_mouths.py --grid design/avatar25d/mouths/grid.png
        (no Gemini: one picture made in the Gemini app, 7 columns in SHAPES order, top row male, bottom row female,
         separated by white lines; each cell is found, lined up with the smile head and built)
Raw answers go to design/avatar25d/mouths/<character>_<shape>.png; heads to app/static/avatar/art/<character>/head_m-<shape>.webp
"""
import base64, json, os, shutil, sys, time, urllib.error, urllib.request
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "app" / "static" / "avatar" / "art"
RAW = ROOT / "design" / "avatar25d" / "mouths"
MODELS = ["gemini-2.5-flash-image", "gemini-3-pro-image-preview"]
BACKDROP = (241, 230, 214)
# mouth oval [cx, cy, rx, ry] per character, same as catalog.js; eyes+nose box used to line answers up
# The app shows the oval fully only out to 0.75 of its radius (fading to 1.2), so the oval is sized for that
# core to hold the whole mouth line: x 244-358 y 326-351 plus the open shapes' jaw (male: his heads differ from
# the smile only there, see MALE_LIPS); x 248-352 y 296-312 (female, whose redraws also move the mouth corners).
CHAR = {"male": {"mouth": (302, 352, 90, 60), "anchor": (200, 190, 412, 320), "who": "the bearded man"},
        "female": {"mouth": (302, 326, 76, 50), "anchor": (190, 175, 410, 290), "who": "the woman"}}
SHAPES = {   # the sound groups voice-sync.js uses
    "mbp": "lips gently pressed together and closed, as when saying 'm', 'b' or 'p'; relaxed, not smiling widely",
    "cons": "mouth slightly open, relaxed and neutral, lips a little apart with only a hint of the upper teeth, as in the middle of saying 't', 'd', 'n' or 's'",
    "a": "mouth open wide in a relaxed way, jaw dropped, as when saying 'aah'; tongue low, upper teeth visible",
    "e": "mouth open and spread sideways, teeth visible, as when saying 'ee' or 'eh'",
    "o": "lips rounded into an open 'O', as when saying 'oh'",
    "u": "lips pushed forward and rounded into a small tight circle, as when saying 'oo'",
    "fv": "upper front teeth resting lightly on the lower lip, as when saying 'f' or 'v'",
}
KEEP = ("Change ONLY the mouth and lips (and the jaw just as much as that mouth needs). Keep EVERYTHING else exactly "
        "identical: the same eyes, eyelids and gaze, the same eyebrows, the same nose, hair, {beard}head angle, size and "
        "position, the same lighting, colours and stylised 3D animated-film rendering, the same plain background. "
        "Do not crop, zoom, shift or rotate. Square image.")


def key_from(env_path):
    k = os.environ.get("GEMINI_API_KEY")
    if k:
        return k.strip()
    if env_path:
        for line in Path(env_path).read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("GEMINI_API_KEY") and "=" in line:
                return line.split("=", 1)[1].strip().strip('"').strip("'") or None
    return None


def call(model, key, png, prompt):
    body = {"contents": [{"parts": [{"inline_data": {"mime_type": "image/png", "data": base64.b64encode(png).decode()}}, {"text": prompt}]}],
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "1:1"}}}
    req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                                 data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "x-goog-api-key": key})
    with urllib.request.urlopen(req, timeout=180) as r:
        data = json.load(r)
    for c in data.get("candidates", []):
        for p in c.get("content", {}).get("parts", []):
            d = p.get("inlineData") or p.get("inline_data")
            if d and d.get("data"):
                return base64.b64decode(d["data"])
    raise RuntimeError("no image in the answer: " + json.dumps(data)[:300])


def base_rgb(ch):
    """the smile head on the plain backdrop, padded to a square (what Gemini sees)"""
    head = Image.open(ART / ch / "head_smile.webp").convert("RGBA")
    side = max(head.size)
    sq = Image.new("RGB", (side, side), BACKDROP)
    sq.paste(head, (0, 0), head)
    return head, sq


def line_up(answer, ref, box):
    """scale and move the answer so its eyes and nose land on the reference's (multi-scale template match)"""
    a = np.asarray(answer.convert("RGB").resize(ref.size, Image.LANCZOS))
    g, gr = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY), cv2.cvtColor(np.asarray(ref), cv2.COLOR_RGB2GRAY)
    x0, y0, x1, y1 = box
    tpl = gr[y0:y1, x0:x1]
    best = (-2, 1.0, 0, 0)
    for s in np.arange(0.90, 1.105, 0.005):
        gs = cv2.resize(g, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
        if gs.shape[0] < tpl.shape[0] or gs.shape[1] < tpl.shape[1]:
            continue
        _, mx, _, loc = cv2.minMaxLoc(cv2.matchTemplate(gs, tpl, cv2.TM_CCOEFF_NORMED))
        if mx > best[0]:
            best = (mx, s, loc[0], loc[1])
    score, s, lx, ly = best
    M = np.float32([[s, 0, x0 - lx], [0, s, y0 - ly]])
    out = cv2.warpAffine(a, M, ref.size, flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return Image.fromarray(out), float(score)


def from_grid(path):
    """cut a 2 x 7 grid (white separator lines) into design/avatar25d/mouths/<character>_<shape>.png, each
    scaled and moved onto the smile head (cells are smaller and framed differently from the stored heads)"""
    g = np.asarray(Image.open(path).convert("RGB"))
    grey = g.mean(axis=2)

    def spans(line_is_white):
        out, start = [], None
        for i, w in enumerate(list(line_is_white) + [True]):
            if not w and start is None:
                start = i
            elif w and start is not None:
                if i - start > 40:
                    out.append((start, i))
                start = None
        return out
    rows, cols = spans(grey.mean(1) > 250), spans(grey.mean(0) > 250)
    assert len(rows) == 2 and len(cols) == len(SHAPES), f"expected 2 x {len(SHAPES)} cells, found {len(rows)} x {len(cols)}"
    for (y0, y1), ch in zip(rows, ["male", "female"]):
        _, sq = base_rgb(ch)
        ref = cv2.cvtColor(np.asarray(sq), cv2.COLOR_RGB2GRAY)
        ax0, ay0, ax1, ay1 = CHAR[ch]["anchor"]
        for (x0, x1), shape in zip(cols, SHAPES):
            cell = g[y0:y1, x0:x1]
            gc = cv2.cvtColor(cell, cv2.COLOR_RGB2GRAY)
            best = (-2, 1.0, 0, 0)
            for t in np.arange(0.35, 1.4, 0.005):   # size of the stored head's eyes+nose inside the cell
                tpl = cv2.resize(ref[ay0:ay1, ax0:ax1], None, fx=t, fy=t, interpolation=cv2.INTER_AREA)
                if tpl.shape[0] > gc.shape[0] or tpl.shape[1] > gc.shape[1]:
                    continue
                _, mx, _, loc = cv2.minMaxLoc(cv2.matchTemplate(gc, tpl, cv2.TM_CCOEFF_NORMED))
                if mx > best[0]:
                    best = (mx, t, loc[0], loc[1])
            score, t, lx, ly = best
            M = np.float32([[1 / t, 0, ax0 - lx / t], [0, 1 / t, ay0 - ly / t]])
            out = cv2.warpAffine(cell, M, sq.size, flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
            # fine-tune (small turn and shift) on the face, then sharpen what the upscale softened
            try:
                W = np.eye(2, 3, dtype=np.float32)
                fm = np.zeros(ref.shape, np.uint8); fm[ay0:CHAR[ch]["mouth"][1] - CHAR[ch]["mouth"][3], ax0:ax1] = 255
                _, W = cv2.findTransformECC(ref.astype(np.float32), cv2.cvtColor(out, cv2.COLOR_RGB2GRAY).astype(np.float32), W,
                                            cv2.MOTION_EUCLIDEAN, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6), fm, 5)
                out = cv2.warpAffine(out, W, sq.size, flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
            except cv2.error:
                pass
            if t < 1:
                blur = cv2.GaussianBlur(out, (0, 0), 1.2 / t)
                out = cv2.addWeighted(out, 1.6, blur, -0.6, 0)
            Image.fromarray(out).save(RAW / f"{ch}_{shape}.png")
            print(f"cut {ch}_{shape}.png (scale {1 / t:.2f}, match {score:.2f})")


# Rafik only: his redraws reshape the beard and moustache around the lips, and any of that in the oval showed
# as a second moustache or grey smudges. So each redraw is kept only inside a tight ellipse around its own
# lips [cx, cy, rx, ry], on the smile head with the smile's lips painted out; beard and moustache stay the
# smile's. Measured by eye on the lined-up design/avatar25d/mouths/male_*.png (layer pixels).
MALE_LIPS = {"mbp": (300, 340, 55, 11), "cons": (305, 344, 49, 16), "a": (306, 362, 47, 28), "e": (304, 351, 57, 25),
             "o": (302, 358, 29, 32), "u": (305, 354, 33, 28), "fv": (306, 351, 50, 23)}
SMILE_LIPS = [(244, 327), (270, 333), (300, 330), (330, 333), (356, 326), (356, 338), (330, 347), (300, 351), (270, 348), (244, 340)]


def smile_lips(a):
    """where the male smile head's lips are (inside SMILE_LIPS, minus the moustache hairs hanging over them)"""
    grey, red = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY), cv2.cvtColor(a, cv2.COLOR_RGB2LAB)[..., 1]
    poly = np.zeros(grey.shape, np.uint8)
    cv2.fillPoly(poly, [np.array(SMILE_LIPS)], 1)
    return (poly > 0) & ~((grey < 100) & (red < 150))


def paint_out(a, m):
    """a (picture or mask) with region m filled, column by column, by what is just below it"""
    fill = a.copy()
    for x in np.unique(np.where(m)[1]):
        ys = np.where(m[:, x])[0]
        fill[ys, x] = a[ys.max() + 3, x]
    w = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.2)
    w = w[..., None] if a.ndim == 3 else w
    return a * (1 - w) + cv2.GaussianBlur(fill, (0, 0), 2.5) * w


def build(ch, shape):
    raw = RAW / f"{ch}_{shape}.png"
    if not raw.exists():
        return print("missing", raw.name)
    head, sq = base_rgb(ch)
    lined, score = line_up(Image.open(raw), sq, CHAR[ch]["anchor"])
    if score < 0.8:
        print(f"WARNING {ch} {shape}: the answer's face doesn't match the smile head (score {score:.2f}); check it or --force a new one")
    if ch == "male":
        lx, ly, lrx, lry = MALE_LIPS[shape]
        w = np.zeros(sq.size[::-1], np.float32)
        cv2.ellipse(w, (lx, ly), (lrx, lry), 0, 0, 360, 1, -1)
        w = cv2.GaussianBlur(w, (0, 0), 2.5)
        band = smile_lips(np.asarray(sq))
        lined = Image.fromarray((paint_out(np.asarray(sq), band) * (1 - w[..., None]) + np.asarray(lined) * w[..., None]).astype(np.uint8))
    cx, cy, rx, ry = CHAR[ch]["mouth"]
    m = Image.new("L", sq.size, 0)
    ImageDraw.Draw(m).ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(9))
    out = head.copy()
    patch = lined.convert("RGBA").crop((0, 0) + head.size)
    out.paste(patch, (0, 0), Image.fromarray((np.asarray(m.crop((0, 0) + head.size)) * (np.asarray(head.getchannel("A")) / 255)).astype("uint8")))
    dst = ART / ch / f"head_m-{shape}.webp"
    out.save(dst, "WEBP", quality=90, method=6)
    if ch == "male":   # his skin-tone mask made the same way: the smile's, lips painted out, the colour rule in the new lips
        from build_avatar25d import skin_mask
        H, W = head.size[1], head.size[0]
        smile = np.asarray(Image.open(ART / ch / "headskin_smile.webp").convert("RGB"))[..., 2].astype(np.float32)
        rule = (skin_mask(np.asarray(out.convert("RGB")).astype(float)) & (np.asarray(out.getchannel("A")) > 20)) * 255.0
        skin = np.zeros((H, W, 3), np.uint8)
        skin[..., 2] = np.clip(paint_out(smile, band[:H, :W]) * (1 - w[:H, :W]) + rule * w[:H, :W], 0, 255)
        Image.fromarray(skin).save(ART / ch / f"headskin_m-{shape}.webp", "WEBP", quality=85, method=6)
    mask = ART / ch / "headmask_smile.webp"   # same head outline: the hijab recolouring mask is the smile's
    if mask.exists():
        shutil.copyfile(mask, ART / ch / f"headmask_m-{shape}.webp")
    print(f"built {dst.relative_to(ROOT)} (match {score:.2f})")


def main():
    args = sys.argv[1:]
    jobs = [(c, s) for c in CHAR for s in SHAPES]
    if "--only" in args:
        jobs = [tuple(j.split(":")) for j in args[args.index("--only") + 1].split(",")]
    RAW.mkdir(parents=True, exist_ok=True)
    if "--grid" in args:
        from_grid(args[args.index("--grid") + 1])
    elif "--build" not in args:
        key = key_from(args[args.index("--env") + 1] if "--env" in args else None)
        if not key:
            sys.exit("No GEMINI_API_KEY found (environment or --env file)")
        model_ok = None
        for ch, shape in jobs:
            dst = RAW / f"{ch}_{shape}.png"
            if dst.exists() and "--force" not in args:
                print("skip", dst.name); continue
            _, sq = base_rgb(ch)
            buf = __import__("io").BytesIO(); sq.save(buf, "PNG")
            beard = "beard, moustache, " if ch == "male" else "hijab, "
            prompt = f"Redraw {CHAR[ch]['who']}'s mouth: {SHAPES[shape]}. " + KEEP.format(beard=beard)
            for model in ([model_ok] if model_ok else MODELS):
                try:
                    dst.write_bytes(call(model, key, buf.getvalue(), prompt)); model_ok = model
                    print("ok", dst.name, "with", model); break
                except urllib.error.HTTPError as e:
                    print("fail", dst.name, model, e.code, e.read().decode(errors="replace")[:300].replace(key, "***"))
                except Exception as e:
                    print("fail", dst.name, model, str(e)[:300].replace(key, "***"))
            time.sleep(2)
    for ch, shape in jobs:
        build(ch, shape)


if __name__ == "__main__":
    main()
