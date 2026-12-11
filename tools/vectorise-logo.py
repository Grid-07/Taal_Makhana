"""Vectorise the Taal cartouche logo from the pack artwork -> assets/taal-logo.svg"""
from PIL import Image, ImageFilter, ImageDraw
import numpy as np

SRC = "assets/pouch.jpg"
BOX = (268, 358, 802, 652)
SCALE = 3
N_ANG = 1200                      # angular samples around the badge

im = Image.open(SRC).convert("RGB").crop(BOX)
im = im.resize((im.width * SCALE, im.height * SCALE), Image.LANCZOS)
W, H = im.size
a = np.asarray(im).astype(np.int16)
r_, g_, b_ = a[:, :, 0], a[:, :, 1], a[:, :, 2]

# teal background has green >> red; maroon and gold both have red >= green
mask = (g_ - r_) < 42
mask = np.asarray(Image.fromarray((mask * 255).astype(np.uint8))
                  .filter(ImageFilter.MedianFilter(5))) > 127
# seal pinholes so the outside flood cannot leak in
mask = np.asarray(Image.fromarray((mask * 255).astype(np.uint8))
                  .filter(ImageFilter.MaxFilter(5))
                  .filter(ImageFilter.MinFilter(5))) > 127
m = Image.fromarray((mask * 255).astype(np.uint8))
ImageDraw.floodfill(m, (0, 0), 128, thresh=10)
badge = (np.asarray(m) != 128) & mask


def erode(mk, px):
    img = Image.fromarray((mk * 255).astype(np.uint8))
    for _ in range(max(1, int(round(px / 4)))):
        img = img.filter(ImageFilter.MinFilter(9))
    return np.asarray(img) > 127


def blur(mk, rad):
    img = Image.fromarray((mk * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(rad))
    return np.asarray(img) > 128


# ── radial boundary of a star-shaped mask ────────────────────────
def radial(mk, n=N_ANG):
    ys, xs = np.nonzero(mk)
    cx, cy = xs.mean(), ys.mean()
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    maxr = float(np.hypot(*mk.shape))
    rs = np.arange(0, maxr, 0.4)
    X = cx + np.cos(th)[:, None] * rs[None, :]
    Y = cy + np.sin(th)[:, None] * rs[None, :]
    inside = mk[np.clip(Y.astype(int), 0, mk.shape[0] - 1),
                np.clip(X.astype(int), 0, mk.shape[1] - 1)]
    # first exit from the centre (ignores stray blobs further out)
    exit_ = (~inside[:, 1:]) & inside[:, :-1]
    idx = np.where(exit_.any(axis=1), np.argmax(exit_, axis=1), inside.shape[1] - 1)
    rad = rs[idx]
    return cx, cy, th, rad


def median_ring(v, k=3):
    n = len(v)
    idx = (np.arange(n)[:, None] + np.arange(-k, k + 1)[None, :]) % n
    return np.median(v[idx], axis=1)


def smooth_ring(v, k=7):
    n = len(v)
    pad = np.concatenate([v[-k:], v, v[:k]])
    ker = np.ones(2 * k + 1) / (2 * k + 1)
    return np.convolve(pad, ker, mode="valid")


def symmetrise(th, rad):
    """average the left and right halves about the vertical axis"""
    n = len(th)
    mir = (np.pi - th) % (2 * np.pi)
    j = np.round(mir / (2 * np.pi) * n).astype(int) % n
    return (rad + rad[j]) / 2


def ring_path(cx, cy, th, rad):
    rad = median_ring(symmetrise(th, rad), 2)
    # the left/right tips are near-tangent, so noise there becomes a step:
    # smooth those arcs much harder than the rest of the outline
    soft = smooth_ring(rad, 6)
    hard = smooth_ring(rad, 30)
    d0 = np.minimum(np.abs(th), np.abs(th - np.pi))
    d0 = np.minimum(d0, np.abs(th - 2 * np.pi))
    w = np.exp(-((d0 / 0.30) ** 2))
    rad = (1 - w) * soft + w * hard
    pts = np.stack([cx + rad * np.cos(th), cy + rad * np.sin(th)], axis=1)[::2]
    d = "M" + " ".join(f"{x:.1f} {y:.1f}" for x, y in pts[:1])
    d += " L" + " ".join(f"{x:.1f} {y:.1f}" for x, y in pts[1:])
    return d + " Z"


# ── marching squares for the letterforms (with holes) ────────────
def contours(binary):
    p = np.pad(binary.astype(np.uint8), 1, constant_values=0)
    h, w = p.shape
    segs = {}
    for y in range(h - 1):
        row0, row1 = p[y], p[y + 1]
        for x in range(w - 1):
            v = (row0[x] << 0) | (row0[x + 1] << 1) | (row1[x + 1] << 2) | (row1[x] << 3)
            if v in (0, 15):
                continue
            T = (x + 0.5, y); R = (x + 1, y + 0.5); B = (x + 0.5, y + 1); L = (x, y + 0.5)
            for s0, s1 in {
                1: [(L, T)], 2: [(T, R)], 4: [(R, B)], 8: [(B, L)],
                3: [(L, R)], 6: [(T, B)], 12: [(R, L)], 9: [(B, T)],
                7: [(L, B)], 11: [(B, R)], 13: [(R, T)], 14: [(T, L)],
                5: [(L, T), (R, B)], 10: [(T, R), (B, L)],
            }[v]:
                segs.setdefault(s0, []).append(s1)
    loops = []
    while segs:
        start = next(iter(segs))
        loop = [start]
        cur = start
        while True:
            nxts = segs.get(cur)
            if not nxts:
                break
            nxt = nxts.pop()
            if not nxts:
                del segs[cur]
            loop.append(nxt)
            cur = nxt
            if cur == start:
                break
        if len(loop) > 8:
            lp = np.asarray(loop)
            area = 0.5 * abs(np.sum(lp[:, 0] * np.roll(lp[:, 1], 1) -
                                    np.roll(lp[:, 0], 1) * lp[:, 1]))
            if area > 600:
                loops.append(loop)
    return [[(x - 1, y - 1) for (x, y) in lp] for lp in loops]


def rdp(pts, eps):
    pts = np.asarray(pts, dtype=float)
    if len(pts) < 3:
        return [tuple(p) for p in pts]
    keep = np.zeros(len(pts), bool)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue
        seg = pts[j] - pts[i]
        L = np.hypot(*seg)
        rel = pts[i + 1:j] - pts[i]
        d = np.hypot(*rel.T) if L == 0 else np.abs(seg[0] * rel[:, 1] - seg[1] * rel[:, 0]) / L
        k = int(np.argmax(d))
        if d[k] > eps:
            idx = i + 1 + k
            keep[idx] = True
            stack += [(i, idx), (idx, j)]
    return [tuple(p) for p in pts[keep]]


def med(pts, k=9):
    p = np.asarray(pts, dtype=float)
    n = len(p)
    if n < k * 2:
        return pts
    idx = (np.arange(n)[:, None] + np.arange(-k, k + 1)[None, :]) % n
    return list(zip(np.median(p[idx, 0], axis=1), np.median(p[idx, 1], axis=1)))


def chaikin(pts, it=2):
    for _ in range(it):
        out = []
        for i in range(len(pts)):
            p0, p1 = pts[i], pts[(i + 1) % len(pts)]
            out.append((0.75 * p0[0] + 0.25 * p1[0], 0.75 * p0[1] + 0.25 * p1[1]))
            out.append((0.25 * p0[0] + 0.75 * p1[0], 0.25 * p0[1] + 0.75 * p1[1]))
        pts = out
    return pts


def to_path(loops):
    d = []
    for lp in loops:
        lp = rdp(med(lp, 9) + [med(lp, 9)[0]], 1.1)[:-1]
        lp = chaikin(lp, 1)
        d.append("M" + " ".join(f"{x:.1f} {y:.1f}" for x, y in lp[:1]) +
                 " L" + " ".join(f"{x:.1f} {y:.1f}" for x, y in lp[1:]) + " Z")
    return " ".join(d)


# ── build the three rings ────────────────────────────────────────
badge_s = blur(badge, 3.0)
er1 = erode(badge_s, 20)
er2 = erode(er1, 9)
field = erode(er2, 8)

cx, cy, th, r_out = radial(badge_s)
_, _, _, r_1 = radial(er1)
_, _, _, r_2 = radial(er2)

d_outer = ring_path(cx, cy, th, r_out)
d_inner1 = ring_path(cx, cy, th, r_1)
d_inner2 = ring_path(cx, cy, th, r_2)

# ── gold letters ─────────────────────────────────────────────────
gold = (r_ > 130) & (g_ > 100) & (b_ < 130) & (r_ - b_ > 55) & field
gold = np.asarray(Image.fromarray((gold * 255).astype(np.uint8))
                  .filter(ImageFilter.MedianFilter(5))) > 127
gold = np.asarray(Image.fromarray((gold * 255).astype(np.uint8))
                  .filter(ImageFilter.MaxFilter(5))) > 127
gold = blur(gold, 1.2)
d_letters = to_path(contours(gold))

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="Taal — Premium Makhana">
  <defs>
    <linearGradient id="taalBand" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#f4d78d"/>
      <stop offset="40%" stop-color="#e2bb5c"/>
      <stop offset="100%" stop-color="#c79a33"/>
    </linearGradient>
    <linearGradient id="taalField" x1="0" y1="0" x2="0.25" y2="1">
      <stop offset="0%" stop-color="#7d2129"/>
      <stop offset="45%" stop-color="#6b1a21"/>
      <stop offset="100%" stop-color="#521019"/>
    </linearGradient>
    <linearGradient id="taalGold" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#f8de9d"/>
      <stop offset="36%" stop-color="#efc766"/>
      <stop offset="100%" stop-color="#d2a132"/>
    </linearGradient>
  </defs>
  <path d="{d_outer}" fill="url(#taalBand)"/>
  <path d="{d_inner1}" fill="url(#taalField)"/>
  <path d="{d_inner2}" fill="url(#taalField)" stroke="url(#taalBand)" stroke-width="3"/>
  <path d="{d_letters}" fill="url(#taalGold)" fill-rule="evenodd" stroke="#b8871f" stroke-width="2.2"/>
</svg>
'''
open("assets/taal-logo.svg", "w", encoding="utf-8").write(svg)
print("viewBox", W, H, "bytes", len(svg))
print("mean radius outer/inner1/inner2:", round(r_out.mean(), 1), round(r_1.mean(), 1), round(r_2.mean(), 1))
