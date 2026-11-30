"""Builds the wardrobe layers for Rafik's customization studio from his talk-screen picture.

Every layer is the same size as rafik-listen-person.webp (1035x1024), so it lines up with the
blink and mouth overlays. Run from the repository root:  python scripts/build_rafik_look.py
Needs Pillow and numpy (development only; the app just serves the PNG/WebP files it writes).
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

IMG = Path("app/static/img")
OUT = IMG / "look"
OUT.mkdir(exist_ok=True)
rng = np.random.default_rng(7)

person = np.asarray(Image.open(IMG / "rafik-listen-person.webp").convert("RGBA")).astype(np.float32) / 255
H, W = person.shape[:2]
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
rgb, alpha = person[..., :3], person[..., 3]
lum = rgb @ np.array([0.3, 0.59, 0.11], np.float32)


def poly(points, blur=0.0):
    im = Image.new("L", (W, H), 0)
    ImageDraw.Draw(im).polygon([tuple(map(float, p)) for p in points], fill=255)
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(im, np.float32) / 255


def blur(a, r):
    if a.ndim == 3:
        return np.stack([blur(a[..., i], r) for i in range(a.shape[2])], -1)
    im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)) if a.max() <= 1.001 and a.min() >= 0 else None
    if im is not None:
        return np.asarray(im.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255
    lo, hi = float(a.min()), float(a.max())
    n = (a - lo) / (hi - lo + 1e-6)
    return blur(n, r) * (hi - lo) + lo


def smooth_noise(scale, octaves=3, aniso=(1, 1)):
    """Smooth value noise in [0,1]: random grid, blurred; aniso stretches it (x, y)."""
    out = np.zeros((H, W), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        s = max(1, int(scale / 2 ** o))
        gw, gh = max(2, int(W / (s * aniso[0])) + 2), max(2, int(H / (s * aniso[1])) + 2)
        g = Image.fromarray((rng.random((gh, gw)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
        out += amp * np.asarray(g, np.float32) / 255
        tot += amp
        amp *= 0.5
    return out / tot


def save(name, rgba, q=90):
    rgba = np.clip(rgba * 255, 0, 255).astype(np.uint8)
    im = Image.fromarray(rgba, "RGBA" if rgba.shape[-1] == 4 else None)
    if name.endswith(".webp"):
        im.save(OUT / name, quality=q, method=6)
    else:
        im.save(OUT / name, optimize=True)


def save_mask(name, m):
    Image.fromarray(np.clip(m * 255, 0, 255).astype(np.uint8), "L").save(OUT / name, optimize=True)


# ---------------------------------------------------------------- landmarks (pixels in the 1035x1024 picture)
NECK = [(300, 690), (284, 735), (279, 770), (287, 810), (305, 848), (345, 884), (400, 905), (450, 912), (505, 905),
        (552, 880), (585, 842), (597, 800), (597, 760), (592, 720), (590, 690)]          # skin inside the t-shirt collar
TEE = [(250, 700), (256, 800), (282, 862), (328, 912), (398, 950), (452, 957), (522, 946), (580, 906),
       (612, 850), (620, 790), (614, 720)]                                    # outer edge of the t-shirt collar
EYES = [(440, 418), (608, 452)]
TILT = np.degrees(np.arctan2(452 - 418, 608 - 440))                           # head roll, ~11 degrees

neck = poly(NECK)
green = ((rgb[..., 1] >= rgb[..., 0] - 0.016) & (rgb[..., 1] > rgb[..., 2] + 0.008) & (alpha > 0.5) & (YY > 660)).astype(np.float32)
green = (blur(green, 6) > 0.35).astype(np.float32)                           # close the knit's dark grooves
tee = poly(TEE + NECK[::-1])
skin = (rgb[..., 0] > rgb[..., 1] + 0.07) & (rgb[..., 0] > rgb[..., 2] + 0.12) & (alpha > 0.5)
hand_zone = poly([(0, 850), (270, 850), (270, H), (0, H)])
hand = (skin & (hand_zone > 0.5)).astype(np.float32)
hand = (blur(hand, 2) > 0.5).astype(np.float32)
hand = np.maximum(hand, (blur(hand, 3) > 0.6) * 1.0)
garment = np.clip(np.maximum(green, tee) - neck, 0, 1) * (alpha > 0.5) * (1 - hand) * (YY > 680)
garment = blur(garment, 1.2) * alpha

# body lighting taken from the real sweater (its knit blurred away), so every outfit sits in the same light
knit = green * (1 - hand) * (YY > 700)
Lb = blur(lum * knit, 22) / np.maximum(blur(knit, 22), 1e-3)
SHADE = np.clip(Lb / np.median(Lb[knit > 0.5]), 0.5, 1.35)
SHADE = SHADE * (1 + 0.10 * np.clip((W * 0.5 - XX) / W, -0.5, 0.5))         # a little brighter towards the light (left)
NECK_EXT = np.maximum(neck, poly([(300, 600), (640, 600), (640, 740), (300, 740)]))
torso = (alpha > 0.4) * (YY > 690) * (1 - NECK_EXT)
SIL0 = (blur(np.maximum(torso, hand), 16) > 0.5).astype(np.float32)
NEAR_NECK = (blur(neck, 18) > 0.03) * (1 - neck)
COLLAR_GAP = blur(torso * NEAR_NECK * (1 - SIL0), 0.8)                            # where smoothing pulled the cloth off the neck
SIL = blur(SIL0, 1.0) * (1 - poly(NECK, 0.8))
ERASE = (blur(np.maximum(torso, (alpha > 0.01) * (YY > 690) * (1 - NECK_EXT)), 3) > 0.02) * (1 - neck) * (1 - hand)          # original sweater + t-shirt, removed under a new outfit        # original sweater + t-shirt, removed under a new outfit


class Layer:
    """Painter's canvas: colour, coverage and which pixels take the user's colour."""

    def __init__(self):
        self.c = np.zeros((H, W, 3), np.float32)
        self.a = np.zeros((H, W), np.float32)
        self.t = np.zeros((H, W), np.float32)

    def paint(self, color, m, tint=0.0):
        m = np.clip(m, 0, 1)
        self.c = self.c * (1 - m[..., None]) + np.asarray(color, np.float32) * m[..., None]
        self.a = self.a + m * (1 - self.a)
        self.t = self.t * (1 - m) + tint * m

    def darken(self, amount, m):
        k = 1 - np.clip(amount * m, 0, 0.95)
        self.c *= k[..., None]

    def lighten(self, amount, m):
        self.c = self.c + (1 - self.c) * np.clip(amount * m, 0, 1)[..., None]

    def color(self):
        return self.c / np.maximum(self.a, 1e-4)[..., None]       # paint() keeps colour premultiplied by coverage

    def rgba(self):
        return np.concatenate([self.color(), self.a[..., None]], -1)


def fabric(base, sil, rough=0.06, folds=0.10, fold_scale=90, aniso=(1, 1), grain=None, shade=None):
    """Cloth colour = base * body light * soft folds * fine weave."""
    f = 1 + folds * (smooth_noise(fold_scale, 2, aniso) - 0.5) * 2
    n = 1 + rough * (rng.random((H, W)).astype(np.float32) - 0.5)
    n = blur(n * 0.5, 0.6) * 2
    g = 1 if grain is None else grain
    return np.clip(np.asarray(base, np.float32) * ((SHADE if shade is None else shade) * f * n * g)[..., None], 0, 1)


def curve(points, n=400):
    """Dense samples along a Catmull-Rom curve through the points."""
    P = np.asarray(points, np.float32)
    P = np.vstack([P[0], P, P[-1]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0, 1, max(2, n // (len(P) - 3)), endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[-2])
    return np.asarray(out, np.float32)


def curve_field(points, pad=80):
    """Distance from every pixel to the curve, and how far along the curve (0..1) the nearest point is."""
    C = curve(points)
    seg = np.r_[0, np.cumsum(np.hypot(*np.diff(C, axis=0).T))]
    seg /= seg[-1]
    x0, x1 = int(max(0, C[:, 0].min() - pad)), int(min(W, C[:, 0].max() + pad))
    y0, y1 = int(max(0, C[:, 1].min() - pad)), int(min(H, C[:, 1].max() + pad))
    d = np.full((H, W), 1e4, np.float32)
    t = np.zeros((H, W), np.float32)
    xs, ys = XX[y0:y1, x0:x1], YY[y0:y1, x0:x1]
    best, bt = np.full(xs.shape, 1e9, np.float32), np.zeros(xs.shape, np.float32)
    for (cx, cy), s in zip(C, seg):
        dd = (xs - cx) ** 2 + (ys - cy) ** 2
        k = dd < best
        best[k], bt[k] = dd[k], s
    d[y0:y1, x0:x1], t[y0:y1, x0:x1] = np.sqrt(best), bt
    return d, t


def band(points, width, soft=1.0):
    d, t = curve_field(points, pad=width + 10)
    return np.clip((width / 2 - d) / soft + 0.5, 0, 1), d, t


def drop_shadow(m, dx=0, dy=6, r=7):
    s = Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).transform((W, H), Image.AFFINE, (1, 0, -dx, 0, 1, -dy))
    return np.asarray(s.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255


GOLD = np.array([0.93, 0.72, 0.36], np.float32)


def gold_trim(L, m, u, v, period=26.0, width=40.0):
    """Tunisian 'sfifa' braid: diamonds and cords along a band (u along, v across), embossed in gold thread."""
    half = width / 2
    diamond = np.clip(1 - (np.abs((u % period) - period / 2) / (period / 2) + np.abs(v) / (half * 0.62)), 0, 1)
    cords = np.exp(-((np.abs(v) - half * 0.80) ** 2) / 6.0)
    dots = np.exp(-(((u + period / 2) % period - period / 2) ** 2 + (np.abs(v) - half * 0.80) ** 2) / 4.0)
    height = np.clip(diamond * 1.4, 0, 1) * 0.8 + cords * 0.6 + dots * 0.3
    thread = 0.9 + 0.2 * np.sin(u * 2.4 + v * 1.3) * np.sin(v * 3.1)
    gy, gx = np.gradient(blur(height * 0.5, 0.8) * 2)
    light = np.clip(1 + (-gx * 0.7 - gy * 0.9) * 3.0, 0.55, 1.6)
    base = GOLD * (0.7 + 0.45 * height)[..., None] * (thread * light * np.clip(SHADE, 0.8, 1.2))[..., None]
    sheen = np.clip(light - 1.15, 0, 1)[..., None] * 0.9
    col = np.clip(base + sheen * np.array([1, 0.92, 0.7]), 0, 1)
    fabric_gap = np.clip(1 - height * 1.6, 0, 1)                     # cloth shows between the motifs
    L.paint(col, m * (1 - fabric_gap * 0.35))


def neck_cover(top_curve):
    """Region of the neck opening that lies below a collar's top edge (so the collar hides it)."""
    pts = list(top_curve) + [(top_curve[-1][0] + 40, 1024), (top_curve[0][0] - 40, 1024)]
    return poly(pts, 0.8)

def back_of_collar(L, color, tint=1):
    """The inside of the collar, seen behind the neck on both sides."""
    L.paint(fabric(np.asarray(color) * 0.7, COLLAR_GAP, rough=0.04, folds=0.05), COLLAR_GAP, tint=tint)


NEUTRAL = np.array([0.9, 0.9, 0.9], np.float32)     # tintable cloth is painted in this grey; the app multiplies in the colour


def outfit_jebba():
    L = Layer()
    CT = [(277, 772), (288, 826), (332, 868), (398, 893), (452, 899), (506, 891), (556, 866), (588, 826), (597, 778)]
    body = np.maximum(SIL, neck_cover(CT))
    L.paint(fabric(NEUTRAL, body, rough=0.05, folds=0.12, fold_scale=90, aniso=(0.4, 3)), body, tint=1)
    # placket with gold braid down the front
    xc = 452 + (YY - 915) * 0.12
    v = XX - xc
    pm = np.clip(22 - np.abs(v), 0, 1) * (YY > 912) * body
    L.darken(0.45, drop_shadow(pm, 3, 2, 4) * (1 - pm) * body)
    gold_trim(L, pm, YY, v, period=27, width=44)
    # standing collar: the cloth lit a little more, gold cord on both edges
    CC = [(x, y + 17) for x, y in CT]
    cm, d, t = band(CC, 32)
    L.darken(0.35, drop_shadow(cm, 2, 7, 6) * (1 - cm) * body)
    L.paint(fabric(NEUTRAL * 1.03, cm, rough=0.04, folds=0.03), cm, tint=1)
    side = np.sign(YY - np.interp(XX, [p[0] for p in CC], [p[1] for p in CC]))
    edge = np.clip(1 - np.abs(d - 13.5) / 2.8, 0, 1) * cm
    gold_trim(L, edge, t * 900, (d - 13.5) * side, period=9, width=7)
    L.lighten(0.18, np.clip(1 - np.abs(YY - np.interp(XX, [p[0] for p in CT], [p[1] for p in CT]) - 4) / 3, 0, 1) * cm)
    back_of_collar(L, NEUTRAL)
    # the collar's soft contact shadow on the neck
    ring = drop_shadow(cm, 0, -6, 5) * (1 - cm) * poly(NECK)
    L.paint(np.zeros(3), ring * 0.35)
    return L


def outfit_hoodie():
    L, back = Layer(), Layer()
    HT = [(279, 760), (287, 810), (305, 850), (345, 880), (400, 898), (450, 904), (505, 898), (552, 875), (585, 840), (597, 795), (597, 760)]
    body = np.maximum(SIL, neck_cover(HT))
    tex = dict(rough=0.035, folds=0.14, fold_scale=110, aniso=(1, 1.6))
    # the hood, bunched up behind the neck
    hood = np.maximum(poly([(150, 840), (172, 770), (212, 728), (262, 712), (298, 720), (288, 760), (284, 800), (300, 850)], 14),
                      poly([(594, 740), (612, 714), (660, 712), (712, 740), (748, 800), (760, 850), (600, 850)], 14))
    hood = (hood > 0.5) * 1.0
    hood = blur(hood, 1.2)
    roll = blur(hood, 14)
    back.paint(fabric(NEUTRAL, hood, shade=0.92 + 0.1 * np.clip((500 - XX) / 500, -1, 1), **tex), hood, tint=1)
    back.c *= (0.62 + 0.4 * roll)[..., None]
    L.paint(fabric(NEUTRAL, body, **tex), body, tint=1)
    # thick rolled rim of the hood around the neck, crossing at the front
    for pts, bias in ((HT[:8] + [(530, 918)], -1), ([(372, 916)] + HT[3:], 1)):
        rim, d, t = band([(x, y + 16) for x, y in pts], 34)
        L.darken(0.4, drop_shadow(rim, 0, 8, 7) * (1 - rim) * body)
        tube = np.clip(1 - (d / 17) ** 2, 0, 1)
        col = fabric(NEUTRAL, rim, rough=0.03, folds=0.04) * (0.72 + 0.34 * np.sqrt(tube))[..., None]
        L.paint(col, rim, tint=1)
    # drawstrings with metal eyelets
    for pts in ([(418, 930), (412, 965), (403, 1000), (398, 1030)], [(492, 926), (497, 962), (503, 1000), (507, 1030)]):
        cord, d, t = band(pts, 11)
        L.darken(0.35, drop_shadow(cord, 3, 4, 3) * (1 - cord))
        L.paint(fabric(NEUTRAL * 1.04, cord, rough=0.05, folds=0.02) * (0.75 + 0.3 * np.clip(1 - d / 5.5, 0, 1))[..., None], cord, tint=1)
        ex, ey = pts[0]
        ring = np.clip(9 - np.hypot(XX - ex, YY - ey), 0, 1) * np.clip(np.hypot(XX - ex, YY - ey) - 4, 0, 1)
        L.paint(np.array([0.78, 0.76, 0.72]) * (0.8 + 0.4 * np.clip((ex - XX) / 9, -1, 1))[..., None], ring)
    return L, back


def collar_wings(L, color, tint, ST):
    """Pointed shirt collar meeting at the tie knot."""
    wl = poly([(272, 768), (281, 800), (300, 850), (340, 905), (392, 962), (414, 940), (436, 906), (392, 888), (340, 862), (306, 826), (290, 790)], 0.9)
    wr = poly([(603, 768), (602, 800), (590, 850), (563, 903), (528, 958), (507, 936), (486, 904), (528, 884), (566, 856), (588, 818), (597, 788)], 0.9)
    for w in (wl, wr):
        L.darken(0.45, drop_shadow(w, 4, 7, 6) * (1 - w))
        L.paint(fabric(np.asarray(color) * 1.04, w, rough=0.03, folds=0.05), w, tint=tint)
        edge = np.clip(blur(w, 2.5) * 2 - 1, 0, 1)
        L.darken(0.18, w - edge)
    return wl, wr


def tie(L, color=(0.42, 0.08, 0.13)):
    knot = poly([(434, 896), (490, 893), (482, 946), (446, 949)], 0.9)
    blade = poly([(446, 944), (482, 941), (506, 1030), (424, 1030)], 0.9)
    stripes = 0.86 + 0.14 * (np.sin((XX + YY) * 0.21) > 0.55)
    for m, shade in ((blade, 1.0), (knot, 1.08)):
        L.darken(0.4, drop_shadow(m, 3, 5, 5) * (1 - m))
        roundness = np.clip(1 - np.abs(XX - (np.where(m > 0, XX, 0).sum() / max(m.sum(), 1))) / 40, 0.4, 1)
        L.paint(np.asarray(color, np.float32) * (SHADE * stripes * shade * (0.75 + 0.3 * roundness))[..., None], m)
    L.darken(0.3, np.clip(1 - np.abs(YY - 946) / 3, 0, 1) * blade)


SHIRT_TOP = [(279, 760), (290, 812), (320, 852), (372, 880), (430, 893), (470, 893), (520, 878), (560, 850), (588, 812), (597, 765)]


def outfit_shirt():
    L = Layer()
    body = np.maximum(SIL, neck_cover(SHIRT_TOP))
    L.paint(fabric(NEUTRAL, body, rough=0.03, folds=0.12, fold_scale=80, aniso=(0.6, 2)), body, tint=1)
    back_of_collar(L, NEUTRAL)
    stand, _, _ = band([(x, y + 6) for x, y in SHIRT_TOP], 16)
    L.paint(fabric(NEUTRAL * 0.97, stand, rough=0.02, folds=0.02), stand, tint=1)
    tie(L)
    collar_wings(L, NEUTRAL, 1, SHIRT_TOP)
    return L


def outfit_suit():
    L = Layer()
    WHITE = np.array([0.95, 0.95, 0.94])
    body = np.maximum(SIL, neck_cover(SHIRT_TOP))
    L.paint(fabric(WHITE, body, rough=0.03, folds=0.06), body)
    back_of_collar(L, NEUTRAL)
    stand, _, _ = band([(x, y + 6) for x, y in SHIRT_TOP], 16)
    L.paint(fabric(WHITE * 0.96, stand, rough=0.02, folds=0.02), stand)
    tie(L, (0.10, 0.13, 0.24))
    collar_wings(L, WHITE, 0, SHIRT_TOP)
    # jacket: everything but a V down the front
    v = poly([(292, 845), (598, 840), (512, 1030), (418, 1030)], 1)
    jacket = SIL * (1 - v)
    wool = 1 + 0.05 * (np.sin((XX * 0.7 - YY) * 0.9) > 0)                     # faint twill
    L.paint(fabric(NEUTRAL, jacket, rough=0.04, folds=0.09, fold_scale=100, grain=wool), jacket, tint=1)
    for pts in ([(296, 846), (330, 905), (372, 965), (410, 1030)], [(594, 842), (566, 900), (536, 962), (512, 1030)]):
        lap, d, t = band(pts, 1)
    lapl = poly([(292, 845), (418, 1030), (352, 1030), (300, 946), (262, 918), (284, 905), (258, 862)], 0.9)
    lapr = poly([(598, 840), (512, 1030), (580, 1030), (622, 940), (660, 912), (636, 900), (652, 858)], 0.9)
    for lap in (lapl, lapr):
        lap = lap * SIL
        L.darken(0.55, drop_shadow(lap, 5, 6, 6) * (1 - lap) * jacket)
        L.paint(fabric(NEUTRAL * 1.08, lap, rough=0.03, folds=0.04), lap, tint=1)
        edge = np.clip(blur(lap, 2.0) * 2 - 1, 0, 1)
        L.lighten(0.12, lap - edge)
    # pocket square
    sq = poly([(700, 968), (742, 950), (760, 976), (735, 990), (712, 992)], 0.8)
    L.darken(0.5, drop_shadow(sq, 2, 4, 3) * (1 - sq))
    L.paint(np.array([0.96, 0.95, 0.93]) * SHADE[..., None], sq)
    welt = poly([(686, 990), (790, 982), (792, 990), (688, 998)], 0.8)
    L.darken(0.45, welt)
    return L


def outfit_summer():
    L = Layer()
    slub = 1 + 0.06 * (smooth_noise(3, 1, (6, 0.3)) - 0.5) + 0.05 * (smooth_noise(3, 1, (0.3, 6)) - 0.5)
    L.paint(fabric(NEUTRAL, SIL, rough=0.05, folds=0.16, fold_scale=70, aniso=(0.8, 1.5), grain=slub), SIL, tint=1)
    back_of_collar(L, NEUTRAL)
    wl = poly([(279, 766), (262, 790), (266, 845), (300, 905), (362, 968), (398, 930), (420, 908), (380, 896), (330, 868), (296, 822), (284, 790)], 0.9)
    wr = poly([(597, 766), (614, 790), (612, 845), (586, 900), (532, 962), (500, 925), (484, 908), (528, 888), (566, 856), (590, 818), (596, 790)], 0.9)
    for w in (wl, wr):
        L.darken(0.45, drop_shadow(w, 5, 7, 7) * (1 - w) * SIL)
        L.paint(fabric(NEUTRAL * 1.05, w, rough=0.05, folds=0.06, grain=slub), w, tint=1)
        L.darken(0.15, w - np.clip(blur(w, 2.5) * 2 - 1, 0, 1))
    pl = poly([(444, 912), (466, 912), (474, 1030), (450, 1030)], 0.8) * (1 - wl) * (1 - wr)
    L.darken(0.25, np.clip(1 - np.abs(XX - (446 + (YY - 912) * 0.05)) / 1.6, 0, 1) * pl)
    for by in (962, 1012):
        bx = 459 + (by - 912) * 0.06
        b = np.clip(7.5 - np.hypot(XX - bx, YY - by), 0, 1)
        L.darken(0.4, drop_shadow(b, 1, 2, 2) * (1 - b))
        L.paint(np.array([0.93, 0.9, 0.84]) * (0.85 + 0.25 * np.clip((bx - XX) / 7, -1, 1))[..., None], b)
    return L


# ---------------------------------------------------------------- beard
def lips_union():
    """Lips, teeth and open mouth in every mouth shape, so a beard never covers them."""
    zone = poly([(380, 578), (600, 578), (610, 720), (380, 720)])
    out = np.zeros((H, W), np.float32)
    for v in ("rest", "cons", "e", "a", "o", "u", "fv", "mbp", None):
        if v:
            ov = np.asarray(Image.open(IMG / f"rafik-mouth-{v}.png").convert("RGBA")).astype(np.float32) / 255
            c = rgb * (1 - ov[..., 3:]) + ov[..., :3] * ov[..., 3:]
        else:
            c = rgb
        l = c @ np.array([0.3, 0.59, 0.11], np.float32)
        lip = (c[..., 1] / np.maximum(c[..., 0], 1e-3) < 0.63) & (c[..., 0] > 0.3)
        hole = (l < 0.22) | ((l > 0.72) & (c[..., 0] - c[..., 2] < 0.15))
        out = np.maximum(out, ((lip | hole) * zone).astype(np.float32))
    out = (blur(out, 3) > 0.25).astype(np.float32)
    return blur((blur(out, 5) > 0.08).astype(np.float32), 2)


LIPS = lips_union()
JAW = [(296, 470), (300, 540), (318, 610), (346, 676), (392, 738), (446, 776), (490, 784), (540, 768), (590, 722), (632, 660), (664, 600), (690, 540), (700, 500)]
CHEEK = [(700, 500), (684, 548), (652, 584), (606, 598), (572, 580), (540, 560), (420, 556), (392, 568), (360, 556), (332, 510), (310, 470), (296, 450)]


def beard(style):
    grow = {"short": 6, "full": 22}[style]
    outer = [(x + (x - 490) * grow / 300, y + grow * (0.6 + 0.4 * (y > 700))) for x, y in JAW]
    region = poly(outer + CHEEK, 10 if style == "full" else 12)
    mous = poly([(414, 566), (450, 552), (490, 556), (532, 556), (566, 576), (570, 600), (530, 586), (470, 584), (418, 596)], 4)
    D = np.clip(np.maximum(region, mous) * (1 - LIPS * 1.2), 0, 1)
    D *= (0.75 + 0.25 * smooth_noise(18, 2))
    S = 2
    canvas = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(canvas)
    n = 60000 if style == "full" else 42000
    ys, xs = rng.integers(440, 820, n), rng.integers(280, 730, n)
    keep = rng.random(n) < D[ys, xs]
    ang = np.radians(TILT)
    for x, y in zip(xs[keep], ys[keep]):
        if mous[y, x] > 0.5 and region[y, x] < 0.5:
            dx, dy = (1.0 if x > 490 else -1.0) * 0.9, 0.7                 # moustache: down and out from the middle
        else:
            dx, dy = (x - 490) * 0.004, 1.0                                  # beard: down, fanning out from the chin
        dx, dy = dx * np.cos(ang) - dy * np.sin(ang), dx * np.sin(ang) + dy * np.cos(ang)
        k = np.hypot(dx, dy)
        ln = (rng.uniform(7, 15) if style == "full" else rng.uniform(4, 8)) * (0.7 + 0.5 * D[y, x])
        curl = rng.normal(0, 0.35)
        ex, ey = x + ln * (dx / k + curl * dy / k), y + ln * (dy / k - curl * dx / k)
        lit = np.clip((560 - x) / 300 + rng.normal(0, 0.35), 0, 1)
        base = np.array([0.09, 0.065, 0.05]) + lit * np.array([0.13, 0.10, 0.075]) * rng.uniform(0.3, 1)
        col = tuple(int(v * 255) for v in base) + (int(255 * rng.uniform(0.55, 0.95)),)
        dr.line([(x * S, y * S), (ex * S, ey * S)], fill=col, width=int(rng.integers(2, 4)))
    strands = np.asarray(canvas.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
    L = Layer()
    under = D * (0.7 if style == "full" else 0.45)
    L.paint(np.array([0.12, 0.085, 0.065]) * (0.85 + 0.3 * np.clip((560 - XX) / 300, 0, 1))[..., None], under)
    L.paint(strands[..., :3] / np.maximum(strands[..., 3:], 1e-4), strands[..., 3] * np.clip(D * 1.6, 0, 1))
    L.darken(0.25, np.clip((YY - 700) / 90, 0, 1) * D)                      # under the chin is in shadow
    return L


# ---------------------------------------------------------------- chechia, glasses, scarf
def to_head(u, v, cx=528.0, cy=206.0):
    """Head-aligned coordinates (u right, v down) to picture pixels, following the head's roll."""
    a = np.radians(TILT)
    return cx + u * np.cos(a) - v * np.sin(a), cy + u * np.sin(a) + v * np.cos(a)


def from_head(cx=528.0, cy=206.0):
    a = np.radians(TILT)
    dx, dy = XX - cx, YY - cy
    return dx * np.cos(a) + dy * np.sin(a), -dx * np.sin(a) + dy * np.cos(a)


def chechia():
    L = Layer()
    u, v = from_head()
    hb, ht, hh = 222.0, 206.0, 172.0                         # half width at the brim, at the top; height
    brim = 24 * (1 - np.clip(u / hb, -1, 1) ** 2)              # front of the brim dips towards us
    top = -hh + 22 * (u / ht) ** 2
    frac = np.clip((v - top) / (brim - top + 1e-3), 0, 1)
    half = ht + (hb - ht) * frac
    inside = np.clip(half - np.abs(u), 0, 1.5) / 1.5 * np.clip(brim - v, 0, 1.5) / 1.5 * np.clip(v - top, 0, 1.5) / 1.5
    R = 56
    corner = np.clip(1 - np.maximum(np.abs(u) - (ht - R), 0) ** 2 / R ** 2 - np.maximum(top + R - v, 0) ** 2 / R ** 2, 0, 1)
    hat = blur((inside * (corner > 0)).astype(np.float32), 0.9)
    # felt: round body lit from the front-left, soft fibres, darker crown
    th = np.arcsin(np.clip(u / np.maximum(half, 1), -0.999, 0.999))
    light = 0.5 + 0.55 * np.clip(np.cos(th + 0.42), 0, 1) ** 1.4
    crown = 1 - 0.22 * np.clip((top + 40 - v) / 40, 0, 1)
    rim = 1 - 0.25 * np.exp(-((brim - v) / 6) ** 2)
    fibres = 1 + 0.07 * (rng.random((H, W)).astype(np.float32) - 0.5) + 0.06 * (smooth_noise(12, 2) - 0.5)
    shade = light * crown * rim * fibres
    L.darken(0, hat)
    sh = drop_shadow(hat, -4, 12, 10) * (1 - hat)
    L.paint(np.zeros(3), sh * 0.5)                             # shade on the hair and forehead below
    L.paint(np.clip(NEUTRAL[None, None] * shade[..., None], 0, 1), hat, tint=1)
    # black silk tassel from the top, falling to the back
    S = 2
    canvas = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(canvas)
    for i in range(260):
        t = np.linspace(0, 1, 14)
        spread = rng.normal(0, 1)
        us = 10 + t * (120 + 22 * spread) + 18 * np.sin(t * 2.2)
        vs = top_at(0) - 2 + t * t * (78 + 14 * abs(spread)) - 10 * np.sin(t * 3.1)
        px, py = to_head(us, vs)
        g = int(14 + 50 * rng.random() ** 3)
        dr.line(list(zip(px * S, py * S)), fill=(g, g, g + 4, 235), width=2)
    tas = np.asarray(canvas.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
    L.darken(0.4, drop_shadow(tas[..., 3], 3, 6, 4) * hat)
    L.paint(tas[..., :3] / np.maximum(tas[..., 3:], 1e-4), tas[..., 3])
    # hair above the brim, outside the hat, is pressed under it: cut it from the picture
    brim_ext = np.where(np.abs(u) < hb, brim, 24 * 0 - (np.abs(u) - hb) * 0.35)
    cut = (v < brim_ext - 4) * (1 - hat) * (YY < 360)
    return L, blur(cut.astype(np.float32), 2)


def top_at(u):
    return -172 + 22 * (u / 206) ** 2


def glasses(style):
    L = Layer()
    S = 3
    canvas = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    lens = Image.new("L", (W * S, H * S), 0)
    dr, dl = ImageDraw.Draw(canvas), ImageDraw.Draw(lens)
    a = np.radians(TILT)
    if style == "round":
        frame, width, size, rad = (150, 108, 46, 255), 4, (62, 58), 56
    else:
        frame, width, size, rad = (34, 26, 22, 255), 8, (70, 50), 22
    centers = [(440, 426), (612, 460)]
    pts_all = []
    for cx, cy in centers:
        w, h = size
        # rounded rectangle outline, rotated with the head
        ts = np.linspace(0, 2 * np.pi, 160)
        n = 2 if style == "round" else 5
        px = w * np.sign(np.cos(ts)) * np.abs(np.cos(ts)) ** (2 / n)
        py = h * np.sign(np.sin(ts)) * np.abs(np.sin(ts)) ** (2 / n)
        X = cx + px * np.cos(a) - py * np.sin(a)
        Y = cy + px * np.sin(a) + py * np.cos(a)
        pts = list(zip(X * S, Y * S))
        dl.polygon(pts, fill=255)
        dr.line(pts + [pts[0]], fill=frame, width=width * S, joint="curve")
        pts_all.append((X, Y))
    # bridge and the arms towards the ears
    (lx, ly), (rx, ry) = pts_all
    bl = (lx[0] * S, (ly[0] - 6) * S)                       # inner side of the left lens
    br_ = (rx[80] * S, (ry[80] - 6) * S)                     # inner side of the right lens
    mid = ((bl[0] + br_[0]) / 2, (bl[1] + br_[1]) / 2 - 12 * S)
    dr.line([bl, mid, br_], fill=frame, width=max(3, width - 2) * S, joint="curve")
    dr.line([(lx[80] * S, (ly[80] - 14) * S), (300 * S, 440 * S)], fill=frame, width=max(3, width - 2) * S)
    dr.line([(rx[0] * S, (ry[0] - 14) * S), (694 * S, 470 * S)], fill=frame, width=max(3, width - 2) * S)
    fr = np.asarray(canvas.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
    ln = np.asarray(lens.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
    # glass: faint cool tint and a diagonal reflection
    streak = np.clip(1 - np.abs((XX - 440) * 0.6 + (YY - 400) - 0) / 26, 0, 1) + np.clip(1 - np.abs((XX - 612) * 0.6 + (YY - 430)) / 22, 0, 1)
    L.paint(np.array([0.85, 0.92, 1.0]), ln * (0.06 + 0.22 * streak))
    col = fr[..., :3] / np.maximum(fr[..., 3:], 1e-4)
    hi = np.clip((fr[..., 3] - blur(fr[..., 3], 1.5)) * 3, 0, 1)
    L.darken(0.35, drop_shadow(fr[..., 3], 2, 7, 4) * (1 - fr[..., 3]) * (alpha > 0.5))
    L.paint(np.clip(col + hi[..., None] * 0.35, 0, 1), fr[..., 3])
    return L



def hair_mask():
    zone = poly([(352, 276), (530, 284), (726, 340), (724, 520), (380, 486), (346, 380)], 6)
    dark = (lum < 0.34) * (alpha > 0.5) * (YY < 620) * (1 - zone) * (1 - poly(JAW + [(700, 470), (296, 470)]))
    return blur(dark.astype(np.float32), 1.2)


if __name__ == "__main__":
    save_mask("erase.png", ERASE)
    save_mask("hand.png", hand)
    save_mask("sweater.png", blur(green * (1 - hand) * torso, 1.0))
    save_mask("hair.png", hair_mask())
    for name in ("jebba", "hoodie", "shirt", "suit", "summer"):
        L = globals()["outfit_" + name]()
        if isinstance(L, tuple):
            L, back = L
            save(f"outfit-{name}-back.webp", back.rgba())
            save_mask(f"outfit-{name}-back-tint.png", back.t * (back.a > 0.01))
        save(f"outfit-{name}.webp", L.rgba())
        save_mask(f"outfit-{name}-tint.png", L.t * (L.a > 0.01))
    for style in ("short", "full"):
        save(f"beard-{style}.webp", beard(style).rgba())
    hat, cut = chechia()
    save("chechia.webp", hat.rgba())
    save_mask("chechia-tint.png", hat.t * (hat.a > 0.01))
    save_mask("chechia-cut.png", cut)
    for style in ("classic", "round"):
        save(f"glasses-{style}.webp", glasses(style).rgba())
    print("written to", OUT)
