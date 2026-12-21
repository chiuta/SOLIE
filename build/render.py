import sys, os, json, math, wave, subprocess, random
sys.path.insert(0, os.path.dirname(__file__))
import cairocffi as cairo
import numpy as np, soundfile as sf

W, H, FPS = 1920, 1080, 24
BASE = os.environ.get("SOLIE_BASE", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUTD = os.environ.get("SOLIE_OUT", f"{BASE}/out")
NOCAP = os.environ.get("SOLIE_NOCAP") == "1"
TIMING = json.load(open(f"{BASE}/audio/timing.json"))
LEAD, GAP, TAIL = 0.7, 0.6, 1.1
ORDER = ['greet','land','honest','shepherds','forest','women','songs','plants','fragile','lessons','close']
PI = math.pi

CREAM, RED, OCHRE, GREEN, INK = "#f3e9d2", "#c0392b", "#e0a526", "#3f7d4e", "#1b1b24"
SANS, SERIF = "DejaVu Sans", "DejaVu Serif"

# ---------- helpers ----------
def rgb(h):
    h = h.lstrip("#")
    return int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255

def setc(c, h, a=1.0):
    r, g, b = rgb(h)
    c.set_source_rgba(r, g, b, max(0.0, min(1.0, a)))

def ss(a, b, t):
    x = min(1.0, max(0.0, (t - a) / (b - a)))
    return x * x * (3 - 2 * x)

def font(c, size, bold=False, face=SANS, italic=False):
    c.select_font_face(face, cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL,
                       cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)

def text(c, s, x, y, size, col, a=1.0, bold=False, face=SANS, align="l", italic=False):
    font(c, size, bold, face, italic)
    w = c.text_extents(s)[4]
    if align == "c": x -= w / 2
    elif align == "r": x -= w
    setc(c, col, a)
    c.move_to(x, y)
    c.show_text(s)
    return w

def twidth(c, s, size, bold=False, face=SANS):
    font(c, size, bold, face)
    return c.text_extents(s)[4]

def wrap(c, s, size, maxw, bold=False, face=SANS):
    font(c, size, bold, face)
    words, lines, cur = s.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if c.text_extents(t)[4] <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def rrect(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -PI / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, PI / 2)
    c.arc(x + r, y + h - r, r, PI / 2, PI)
    c.arc(x + r, y + r, r, PI, 3 * PI / 2)
    c.close_path()

def vgrad(c, top, bot, y0=0, y1=H):
    g = cairo.LinearGradient(0, y0, 0, y1)
    g.add_color_stop_rgb(0, *rgb(top)); g.add_color_stop_rgb(1, *rgb(bot))
    c.set_source(g); c.rectangle(0, 0, W, H); c.fill()

def chip(c, x, y, s, col, a=1.0, size=30, tcol=INK):
    w = twidth(c, s, size, True) + 44
    setc(c, col, a); rrect(c, x, y, w, 56, 28); c.fill()
    text(c, s, x + 22, y + 38, size, tcol, a, True)
    return w

def kicker(c, s, a=1.0):
    font(c, 34, True)
    w = c.text_extents(s)[4] + 48
    setc(c, "#000000", 0.55 * a); rrect(c, 60, 48, w, 62, 31); c.fill()
    text(c, s, 84, 90, 34, CREAM, a, True)

MOTIF = [".....X.....", "....XXX....", "...XX.XX...", "..XX...XX..", ".XX..X..XX.",
         "XX..XXX..XX", ".XX..X..XX.", "..XX...XX..", "...XX.XX...", "....XXX....", ".....X....."]

def strip(c, y, cell=8):
    setc(c, "#000000", 0.35); c.rectangle(0, y, W, cell * 11 + 12); c.fill()
    per = cell * 14
    x0 = 10
    k = 0
    while x0 < W:
        col = RED if k % 2 == 0 else OCHRE
        for r, row in enumerate(MOTIF):
            for q, ch in enumerate(row):
                if ch == "X":
                    setc(c, col); c.rectangle(x0 + q * cell, y + 6 + r * cell, cell - 1, cell - 1); c.fill()
        x0 += per; k += 1

def ridge(seed, amp, base, step=40):
    pts = []
    for x in range(-40, W + 80, step):
        n = (math.sin(x * 0.004 + seed) + 0.6 * math.sin(x * 0.011 + seed * 2.1) + 0.3 * math.sin(x * 0.027 + seed * 3.7))
        pts.append((x, base - amp * (0.55 + 0.45 * n / 1.9)))
    return pts

def poly(c, pts, bottom=H):
    c.move_to(pts[0][0], bottom)
    for x, y in pts: c.line_to(x, y)
    c.line_to(pts[-1][0], bottom); c.close_path()

# ---------- timeline ----------
def timeline(key):
    items = TIMING[key]
    s, e, cur = [], [], LEAD
    for it in items:
        s.append(cur); e.append(cur + it["dur"]); cur += it["dur"] + GAP
    return s, e, e[-1] + TAIL

# ---------- backgrounds ----------
BG = {
 "greet": ("#14213d", "#34406e"), "land": ("#173a4d", "#24543f"), "honest": ("#2a2438", "#473a5c"),
 "shepherds": ("#5b86b8", "#f0c58e"), "forest": ("#17332a", "#0c1a14"), "women": ("#4a1f22", "#2e1416"),
 "songs": ("#2d1b3d", "#503061"), "plants": ("#a9d0e8", "#d9ead0"), "fragile": ("#262a36", "#3d4358"),
 "lessons": ("#1d3a4c", "#2b6068"), "close": ("#14213d", "#3a3f72"),
}

def make_bg(key):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(s)
    top, bot = BG[key]
    vgrad(c, top, bot)
    if key == "shepherds":
        # sun glow
        g = cairo.RadialGradient(1380, 520, 20, 1380, 520, 520)
        g.add_color_stop_rgba(0, 1, 0.85, 0.5, 0.9); g.add_color_stop_rgba(1, 1, 0.85, 0.5, 0)
        c.set_source(g); c.rectangle(0, 0, W, H); c.fill()
        for seed, amp, base, col in ((1.0, 330, 640, "#7e92b5"), (2.3, 300, 690, "#546b8f"), (4.1, 240, 740, "#2f4a5c")):
            setc(c, col); poly(c, ridge(seed, amp, base)); c.fill()
        setc(c, "#4f8a4a"); poly(c, [(x, 700 + 25 * math.sin(x * 0.006)) for x in range(-40, W + 80, 40)]); c.fill()
    if key == "plants":
        setc(c, "#5c9a52"); poly(c, [(x, 690 + 18 * math.sin(x * 0.005 + 1)) for x in range(-40, W + 80, 40)]); c.fill()
        setc(c, "#4a8545"); poly(c, [(x, 730 + 14 * math.sin(x * 0.007)) for x in range(-40, W + 80, 40)]); c.fill()
    if key == "forest":
        setc(c, "#0b1510"); poly(c, [(x, 720 + 10 * math.sin(x * 0.01)) for x in range(-40, W + 80, 40)]); c.fill()
    if key in ("greet", "close"):
        g = cairo.RadialGradient(W / 2, 640, 40, W / 2, 640, 900)
        g.add_color_stop_rgba(0, 0.88, 0.65, 0.15, 0.28); g.add_color_stop_rgba(1, 0.88, 0.65, 0.15, 0)
        c.set_source(g); c.rectangle(0, 0, W, H); c.fill()
    strip(c, 0); strip(c, H - 100)
    return s

# ---------- scenes ----------
def bez(p0, p1, p2, u):
    a = (1 - u) ** 2; b = 2 * (1 - u) * u; d = u * u
    return a * p0[0] + b * p1[0] + d * p2[0], a * p0[1] + b * p1[1] + d * p2[1]

def sc_greet(c, t, T, E, D):
    text(c, "Greetings from Romania", W / 2, 250, 98, CREAM, ss(0.3, 1.4, t), True, SERIF, "c")
    text(c, "Johar   ·   Namaste   ·   Bună ziua", W / 2, 335, 52, OCHRE, ss(1.0, 2.0, t), False, SERIF, "c")
    p0, p1, p2 = (400, 640), (W / 2, 330), (1520, 640)
    pr = ss(T[1] + 0.6, T[1] + 5.5, t)
    na = ss(T[1] - 0.2, T[1] + 0.8, t)
    pulse = 1 + 0.08 * math.sin(t * 3)
    # nodes
    for (x, y), col, name, a in ((p0, RED, "Romania", na), (p2, OCHRE, "Jharkhand", ss(0.97, 1.0, pr))):
        setc(c, col, a); c.arc(x, y, 26 * pulse, 0, 2 * PI); c.fill()
        setc(c, CREAM, a); c.arc(x, y, 10, 0, 2 * PI); c.fill()
        text(c, name, x, y + 78, 44, CREAM, a, True, SERIF, "c")
    n = int(pr * 60)
    for k in range(n):
        x, y = bez(p0, p1, p2, k / 60)
        setc(c, CREAM, 0.85); c.arc(x, y, 5, 0, 2 * PI); c.fill()
    if 0 < pr < 1:
        x, y = bez(p0, p1, p2, pr)
        setc(c, OCHRE); c.arc(x, y, 12, 0, 2 * PI); c.fill()
    text(c, "about 5,900 km", W / 2, 470, 46, CREAM, ss(0.9, 1.0, pr), True, SANS, "c")

def sc_land(c, t, T, E, D):
    kicker(c, "Romania in brief", ss(0.2, 0.9, t))
    # sea
    a0 = ss(0.4, 1.4, t)
    setc(c, "#2d6a9f", 0.9 * a0); rrect(c, 850, 400, 90, 330, 30); c.fill()
    text(c, "Black Sea", 895, 385, 26, CREAM, a0, False, SANS, "c")
    # Carpathian arc
    C = (540, 430); R = 240
    n = 22
    shown = int(n * ss(T[0] + 0.2, T[0] + 3.5, t))
    for k in range(shown):
        ang = math.radians(-95 + (215 / (n - 1)) * k)
        h = 55 + 30 * math.sin(k * 2.1) ** 2
        cx, cy = C[0] + R * math.cos(ang), C[1] + R * math.sin(ang)
        nx, ny = math.cos(ang), math.sin(ang)
        tx, ty = -ny, nx
        pts = [(cx + tx * 34, cy + ty * 34), (cx + nx * h, cy + ny * h), (cx - tx * 34, cy - ty * 34)]
        setc(c, "#7d8f6f"); c.move_to(*pts[0]); c.line_to(*pts[1]); c.line_to(*pts[2]); c.close_path(); c.fill()
        setc(c, "#f3f3ee", 0.9)
        c.move_to(*pts[1]); c.line_to(pts[1][0] + (pts[0][0] - pts[1][0]) * 0.28, pts[1][1] + (pts[0][1] - pts[1][1]) * 0.28)
        c.line_to(pts[1][0] + (pts[2][0] - pts[1][0]) * 0.28, pts[1][1] + (pts[2][1] - pts[1][1]) * 0.28); c.close_path(); c.fill()
    text(c, "Carpathian Mountains", 330, 205, 30, CREAM, ss(T[0] + 1.5, T[0] + 3, t), True, SANS, "c")
    text(c, "Transylvania", 520, 440, 32, OCHRE, ss(T[0] + 2, T[0] + 3.5, t), False, SERIF, "c", True)
    # Danube
    dp = [(80, 690), (330, 735), (600, 725), (770, 690), (820, 625), (830, 580)]
    dprog = ss(T[0] + 3.0, T[0] + 7.0, t)
    if dprog > 0:
        setc(c, "#6cb4e8", 0.95); c.set_line_width(9); c.set_line_cap(cairo.LINE_CAP_ROUND)
        tot = len(dp) - 1
        c.move_to(*dp[0])
        for i in range(1, len(dp)):
            if dprog * tot >= i - 1:
                f = min(1, dprog * tot - (i - 1))
                c.line_to(dp[i - 1][0] + (dp[i][0] - dp[i - 1][0]) * f, dp[i - 1][1] + (dp[i][1] - dp[i - 1][1]) * f)
        c.stroke()
        if dprog > 0.98:
            for (ex, ey) in ((880, 530), (890, 580), (880, 635)):
                c.set_line_width(6); c.move_to(*dp[-1]); c.line_to(ex - 20, ey); c.stroke()
            text(c, "Danube Delta", 800, 770, 26, CREAM, 1, False, SANS, "c")
        text(c, "Danube", 330, 785, 28, "#bfe3fa", ss(0.5, 1, dprog), True, SANS, "c")
    text(c, "stylised sketch, not to scale", 80, 150, 22, CREAM, 0.6 * a0, False, SANS, "l", True)
    # right panel
    text(c, "19 million +", 1010, 280, 110, OCHRE, ss(T[1] - 0.2, T[1] + 1.0, t), True, SERIF)
    text(c, "people live in Romania", 1010, 345, 44, CREAM, ss(T[1] + 0.2, T[1] + 1.2, t), False, SANS)
    names = ["Romanians", "Hungarians", "Roma", "Germans", "Ukrainians", "Lipovans", "Tatars", "Turks", "…and many more"]
    cols = [RED, OCHRE, "#7fb685", "#e8c7a0", "#8fb7e0", "#d98fa7", "#c9b3e8", "#f0a36b", CREAM]
    x, y = 1010, 410
    t0 = T[2] + 0.3
    for i, nm in enumerate(names):
        a = ss(t0 + i * 0.55, t0 + i * 0.55 + 0.5, t)
        w = twidth(c, nm, 30, True) + 44
        if x + w > 1850: x = 1010; y += 76
        if a > 0:
            chip(c, x, y + (1 - a) * 18, nm, cols[i], a)
        x += w + 16
    text(c, "each with its own language, songs and ways of knowing", 1010, y + 150, 30, CREAM, ss(T[3], T[3] + 1.0, t) * 0.9, False, SANS, "l", True)

def sc_honest(c, t, T, E, D):
    kicker(c, "A word of honesty", ss(0.2, 0.9, t))
    d = 620 - 290 * ss(T[3] + 0.5, T[3] + 4.5, t) if t > T[2] else 620
    a1 = ss(0.4, 1.4, t)
    ax = W / 2 - d / 2 - 0; bx = W / 2 + d / 2
    r = 270
    setc(c, OCHRE, 0.38 * a1); c.arc(ax, 410, r, 0, 2 * PI); c.fill()
    setc(c, RED, 0.38 * ss(T[1] - 0.5, T[1] + 0.8, t)); c.arc(bx, 410, r, 0, 2 * PI); c.fill()
    setc(c, OCHRE, 0.9 * a1); c.set_line_width(5); c.arc(ax, 410, r, 0, 2 * PI); c.stroke()
    setc(c, RED, 0.9 * ss(T[1] - 0.5, T[1] + 0.8, t)); c.arc(bx, 410, r, 0, 2 * PI); c.stroke()
    la = ss(T[2] - 0.2, T[2] + 0.8, t)
    lx = ax - 120
    for i, ln in enumerate(["Jharkhand's", "tribal", "communities"]):
        text(c, ln, lx, 360 + i * 44, 34, CREAM, a1, True, SERIF, "c")
    text(c, "own histories, rights,", lx, 510, 25, CREAM, la, False, SANS, "c")
    text(c, "and struggles", lx, 542, 25, CREAM, la, False, SANS, "c")
    rx = bx + 120
    ra = ss(T[1] - 0.2, T[1] + 1.0, t)
    for i, ln in enumerate(["Romanian", "villages"]):
        text(c, ln, rx, 380 + i * 44, 34, CREAM, ra, True, SERIF, "c")
    text(c, "not usually called", rx, 510, 25, CREAM, ra, False, SANS, "c")
    text(c, "“indigenous peoples”", rx, 542, 25, CREAM, ra, False, SANS, "c")
    ov = ss(T[3] + 2.5, T[3] + 4.5, t)
    if ov > 0:
        text(c, "knowledge", W / 2, 382, 23, CREAM, ov, True, SERIF, "c")
        text(c, "held by", W / 2, 412, 23, CREAM, ov, True, SERIF, "c")
        text(c, "communities", W / 2, 442, 23, CREAM, ov, True, SERIF, "c")
    cg = ss(T[4], T[4] + 1.2, t)
    text(c, "Common ground: knowledge passed on by practice, family and community", W / 2, 745, 36, OCHRE, cg, True, SERIF, "c")

def sheep(c, x, y, s, ph):
    y += -abs(math.sin(ph)) * 4 * s
    setc(c, "#3a3535"); c.set_line_width(4 * s); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for k, dx in enumerate((-22, -9, 9, 22)):
        sw = math.sin(ph + k * 1.7) * 7 * s
        c.move_to(x + dx * s, y + 12 * s); c.line_to(x + dx * s + sw, y + 36 * s); c.stroke()
    setc(c, "#f7f2e8")
    for dx, dy, r in ((-20, -2, 17), (0, -12, 21), (20, -2, 17), (-4, 6, 17), (13, 6, 15)):
        c.arc(x + dx * s, y + dy * s, r * s, 0, 2 * PI); c.fill()
    setc(c, "#2e2a2a"); c.save(); c.translate(x + 38 * s, y - 4 * s); c.scale(1.15, 0.85); c.arc(0, 0, 12 * s, 0, 2 * PI); c.fill(); c.restore()

def house(c, x, y, s, roof=RED, a=1.0):
    setc(c, "#efe4cf", a); c.rectangle(x - 28 * s, y - 34 * s, 56 * s, 34 * s); c.fill()
    setc(c, roof, a); c.move_to(x - 36 * s, y - 34 * s); c.line_to(x, y - 66 * s); c.line_to(x + 36 * s, y - 34 * s); c.close_path(); c.fill()
    setc(c, "#5a3a24", a); c.rectangle(x - 6 * s, y - 20 * s, 12 * s, 20 * s); c.fill()

def sc_shepherds(c, t, T, E, D):
    kicker(c, "1 · Shepherds", ss(0.2, 0.9, t))
    # sun
    sy = 560 - 60 * ss(0, 6, t)
    setc(c, "#ffe29a"); c.arc(1380, sy, 70, 0, 2 * PI); c.fill()
    # villages
    house(c, 150, 700, 1.3, RED, ss(0.5, 1.3, t)); house(c, 235, 710, 1.0, RED, ss(0.6, 1.4, t))
    text(c, "winter village", 190, 795, 30, CREAM, ss(T[1], T[1] + 1, t), True, SANS, "c")
    text(c, "summer pasture", 1700, 795, 30, CREAM, ss(T[1], T[1] + 1, t), True, SANS, "c")
    # flock
    base = [(0, 690), (70, 712), (150, 688), (220, 716), (300, 694), (380, 710), (460, 690), (540, 714)]
    o = 140 + 38.0 * t
    for i, (dx, yy) in enumerate(base):
        sheep(c, o + dx, yy, 1.0, t * 6 + i)
    sx = o - 110
    if -100 < sx < W + 100:
        setc(c, "#4a2f1d"); c.set_line_width(5); c.move_to(sx + 26, 660); c.line_to(sx + 30, 735); c.stroke()
        setc(c, "#2f2f3a"); c.move_to(sx - 20, 735); c.line_to(sx, 655); c.line_to(sx + 20, 735); c.close_path(); c.fill()
        setc(c, "#e0b48a"); c.arc(sx, 643, 12, 0, 2 * PI); c.fill()
        setc(c, "#2b1d14"); c.rectangle(sx - 15, 629, 30, 6); c.fill(); c.rectangle(sx - 9, 619, 18, 12); c.fill()
    b = ss(T[3], T[3] + 1.2, t)
    if b > 0:
        setc(c, "#000000", 0.5 * b); rrect(c, 1010, 140, 810, 150, 24); c.fill()
        text(c, "Transhumance", 1050, 205, 52, OCHRE, b, True, SERIF)
        text(c, "UNESCO living heritage · inscribed for Romania in 2023", 1050, 255, 27, CREAM, b, False, SANS)
    w = ss(T[4], T[4] + 1.0, t)
    text(c, "knowledge that is walked, not written", W / 2, 180, 46, "#fff6dc", w, True, SERIF, "c", True)

def tree(c, x, y, h, col, sway=0.0):
    w = h * 0.42
    for k in range(3):
        yy = y - h * (0.18 + 0.26 * k)
        ww = w * (1 - 0.22 * k)
        setc(c, col)
        c.move_to(x - ww + sway * (0.3 + 0.25 * k), yy + h * 0.2)
        c.line_to(x + sway * (0.5 + 0.3 * k), yy - h * 0.2)
        c.line_to(x + ww + sway * (0.3 + 0.25 * k), yy + h * 0.2); c.close_path(); c.fill()
    setc(c, "#3a2616"); c.rectangle(x - 4, y, 8, h * 0.08); c.fill()

def sc_forest(c, t, T, E, D):
    kicker(c, "2 · Forests and commons", ss(0.2, 0.9, t))
    rows = [(640, 230, "#14402f", 0.6), (680, 270, "#1b5a40", 0.9), (715, 310, "#237350", 1.2)]
    random.seed(7)
    for ri, (y, h, col, sw) in enumerate(rows):
        for k in range(26):
            x = 40 + k * 76 + (ri * 31) % 60
            tree(c, x, y, h * (0.8 + 0.3 * ((k * 37 + ri * 11) % 10) / 10), col, 5 * math.sin(t * 0.8 + k + ri) * sw)
    # houses
    ha = ss(0.6, 1.6, t)
    for i in range(7):
        house(c, 650 + i * 100, 745, 0.9, RED if i % 2 == 0 else OCHRE, ha)
    # commons ring
    ox, oy, rx, ry = W / 2, 520, 800, 290
    ra = ss(T[2], T[2] + 2.5, t)
    lost = ss(T[3] + 0.4, T[3] + 1.6, t) * (1 - ss(T[3] + (E[3] - T[3]) * 0.55, T[3] + (E[3] - T[3]) * 0.55 + 1.2, t))
    col = RED if lost > 0.5 else OCHRE
    if ra > 0:
        c.save(); c.translate(ox, oy); c.scale(rx, ry)
        c.new_path(); c.arc(0, 0, 1, -PI / 2, -PI / 2 + 2 * PI * ra)
        c.restore()
        setc(c, col, 0.95); c.set_line_width(9)
        c.set_dash([26, 16]); c.stroke(); c.set_dash([])
    if lost > 0.05:
        setc(c, "#000000", 0.45 * lost); c.rectangle(0, 120, W, 660); c.fill()
        text(c, "taken away under communism", W / 2, 330, 54, "#ffd7d0", lost, True, SERIF, "c")
        c.set_line_width(14); setc(c, RED, lost)
        c.move_to(W / 2 - 60, 400); c.line_to(W / 2 + 60, 500); c.move_to(W / 2 + 60, 400); c.line_to(W / 2 - 60, 500); c.stroke()
    rs = ss(T[3] + (E[3] - T[3]) * 0.6 + 0.5, T[3] + (E[3] - T[3]) * 0.6 + 1.7, t)
    if rs > 0:
        text(c, "restored after communism", W / 2, 205, 46, OCHRE, rs, True, SERIF, "c")
    la = ss(T[2] + 0.5, T[2] + 1.8, t) * (1 - lost)
    text(c, "obștea — the forest belongs to the whole village", W / 2, 188, 44, CREAM, la * (1 - rs), True, SERIF, "c")
    if ss(T[4], T[4] + 1, t) > 0:
        text(c, "memory · identity", W / 2, 330, 62, "#fff6dc", ss(T[4], T[4] + 1.2, t), True, SERIF, "c", True)

def stitch_cells(x0, y0, cols, rows_, cell):
    cells = []
    # border bands
    for q in range(cols):
        cells.append((x0 + q * cell, y0, "#1b1b24" if q % 2 == 0 else RED))
        cells.append((x0 + q * cell, y0 + (rows_ - 1) * cell, "#1b1b24" if q % 2 == 0 else RED))
    per = 14
    reps_x = (cols - 2) // per
    reps_y = (rows_ - 4) // per
    ox = (cols - reps_x * per) // 2
    oy = 2 + ((rows_ - 4) - reps_y * per) // 2
    for ry in range(reps_y):
        for rx in range(reps_x):
            for r, row in enumerate(MOTIF):
                for q, chh in enumerate(row):
                    if chh == "X":
                        col = RED if (rx + ry) % 2 == 0 else "#1b1b24"
                        cells.append((x0 + (ox + rx * per + q + 1) * cell, y0 + (oy + ry * per + r) * cell, col))
                    elif chh == "." and 3 <= q <= 7 and 3 <= r <= 7 and (q + r) % 2 == 0 and (abs(q - 5) + abs(r - 5)) <= 2:
                        cells.append((x0 + (ox + rx * per + q + 1) * cell, y0 + (oy + ry * per + r) * cell, OCHRE))
    return cells

def sc_women(c, t, T, E, D):
    kicker(c, "3 · Women as knowledge keepers", ss(0.2, 0.9, t))
    # cloth (ia)
    cx0, cy0, cw, ch = 150, 150, 700, 520
    pa = ss(0.4, 1.4, t)
    setc(c, "#f1e6d0", pa); rrect(c, cx0, cy0, cw, ch, 16); c.fill()
    cell = 14
    cols, rows_ = 48, 36
    cells = stitch_cells(cx0 + 14, cy0 + 8, cols, rows_, cell)
    n = int(len(cells) * ss(T[2] - 0.5, T[3] + 1.5, t))
    for (x, y, col) in cells[:n]:
        setc(c, col); c.rectangle(x, y, cell - 2, cell - 2); c.fill()
    text(c, "The ia — embroidered blouse", cx0 + cw / 2, cy0 + ch + 52, 34, CREAM, ss(T[2], T[2] + 1, t), True, SERIF, "c")
    text(c, "UNESCO 2022 · shared with Moldova", cx0 + cw / 2, cy0 + ch + 88, 26, OCHRE, ss(T[4], T[4] + 1, t), False, SANS, "c")
    # carpet
    kx0 = 1070
    ca = ss(T[3] - 0.3, T[3] + 0.8, t)
    reveal = ss(T[3], T[3] + 4.0, t)
    if ca > 0:
        c.save(); c.rectangle(kx0, cy0, cw, ch * reveal); c.clip()
        setc(c, "#e8d9bb"); c.rectangle(kx0, cy0, cw, ch); c.fill()
        for i, col in enumerate((RED, "#1b1b24", OCHRE)):
            setc(c, col); c.rectangle(kx0 + 14 + i * 14, cy0 + 14 + i * 14, cw - 28 - i * 28, ch - 28 - i * 28); c.stroke() if False else None
        setc(c, RED); c.rectangle(kx0 + 20, cy0 + 20, cw - 40, ch - 40); c.fill()
        setc(c, "#1b1b24"); c.rectangle(kx0 + 44, cy0 + 44, cw - 88, ch - 88); c.fill()
        setc(c, "#e8d9bb"); c.rectangle(kx0 + 62, cy0 + 62, cw - 124, ch - 124); c.fill()
        for i in range(3):
            for j in range(2):
                px, py = kx0 + 130 + i * 220, cy0 + 150 + j * 210
                setc(c, RED if (i + j) % 2 == 0 else "#1b1b24")
                c.move_to(px, py - 80); c.line_to(px + 80, py); c.line_to(px, py + 80); c.line_to(px - 80, py); c.close_path(); c.fill()
                setc(c, OCHRE); c.move_to(px, py - 40); c.line_to(px + 40, py); c.line_to(px, py + 40); c.line_to(px - 40, py); c.close_path(); c.fill()
        c.restore()
        text(c, "Woven wall carpets — a bride's dowry", kx0 + cw / 2, cy0 + ch + 52, 34, CREAM, ca, True, SERIF, "c")
        text(c, "UNESCO 2016 · shared with Moldova", kx0 + cw / 2, cy0 + ch + 88, 26, OCHRE, ss(T[4], T[4] + 1, t), False, SANS, "c")
    if ss(T[5], T[5] + 1, t) > 0:
        text(c, "each pattern is a language", W / 2, 135, 40, "#fff6dc", ss(T[5], T[5] + 1.2, t), True, SERIF, "c", True)

def vase(c, cx, cy, s, a=1.0):
    pts = [(-52, -150), (-60, -120), (-110, -60), (-125, 20), (-95, 100), (-70, 150)]
    c.new_path(); c.move_to(cx + pts[0][0] * s, cy + pts[0][1] * s)
    for (x, y) in pts[1:]: c.line_to(cx + x * s, cy + y * s)
    for (x, y) in reversed(pts): c.line_to(cx - x * s, cy + y * s)
    c.close_path(); setc(c, "#efe3c8", a); c.fill_preserve(); setc(c, "#8b5a2b", a); c.set_line_width(4); c.stroke()
    for k in range(8):
        ang = -PI + (k + 0.5) * PI / 8
        setc(c, RED, a); c.arc(cx + 95 * s * math.cos(ang) * 0.8, cy + 10 * s + 28 * s * math.sin(ang) * 0.0 + (k % 2) * 18 * s - 40 * s, 9 * s, 0, 2 * PI); c.fill()
    setc(c, "#1b4a8a", a); c.set_line_width(7)
    c.move_to(cx - 100 * s, cy + 20 * s)
    for x in range(-100, 101, 10):
        c.line_to(cx + x * s, cy + (20 + 10 * math.sin(x * 0.12)) * s)
    c.stroke()
    setc(c, "#1b4a8a", a); c.set_line_width(7)
    c.move_to(cx - 80 * s, cy + 80 * s)
    for x in range(-80, 81, 10):
        c.line_to(cx + x * s, cy + (80 + 10 * math.sin(x * 0.15 + 1)) * s)
    c.stroke()

def sc_songs(c, t, T, E, D):
    kicker(c, "4 · Song, dance and craft", ss(0.2, 0.9, t))
    xs = [130, 710, 1290]
    names = [("Doina", "a sung poem"), ("Căluș", "a ritual dance"), ("Horezu ceramics", "painted clay")]
    for i, x in enumerate(xs):
        appear = ss(T[min(i + 1, len(T) - 1)] - 0.4, T[min(i + 1, len(T) - 1)] + 0.8, t) if i < 3 else 1
        if i == 0: appear = ss(0.4, 1.4, t) * 0.0 + ss(T[1] - 0.4, T[1] + 0.8, t)
        act = 1.0 if (t >= T[i + 1] - 0.3) else 0.0
        setc(c, "#000000", 0.45 * appear); rrect(c, x, 150, 500, 600, 28); c.fill()
        setc(c, OCHRE, 0.95 * appear * (1.0 if act else 0.4)); c.set_line_width(6 if act else 3); rrect(c, x, 150, 500, 600, 28); c.stroke()
        if appear <= 0: continue
        text(c, names[i][0], x + 250, 215, 44, CREAM, appear, True, SERIF, "c")
        text(c, names[i][1], x + 250, 255, 28, OCHRE, appear, False, SANS, "c", True)
        cx, cy = x + 250, 490
        if i == 0:
            c.set_line_width(5); setc(c, CREAM, appear)
            for amp, ph, wd in ((1.0, 0, 0.5), (0.6, 1.2, 0.35)):
                c.new_path()
                for px in range(-210, 211, 6):
                    env = math.sin((px + 210) / 420 * PI)
                    py = cy + 120 * amp * env * math.sin(px * 0.045 - t * 3 * wd * 2 + ph) * (0.6 + 0.4 * math.sin(t * 0.9 + px * 0.01))
                    c.line_to(cx + px, py)
                setc(c, CREAM if amp == 1.0 else OCHRE, appear * 0.9); c.stroke()
        elif i == 1:
            for k in range(8):
                ang = t * 0.6 + k * PI / 4
                dx, dy = cx + 175 * math.cos(ang), cy + 110 * math.sin(ang)
                bob = abs(math.sin(t * 5 + k)) * 10
                setc(c, RED, appear); c.move_to(dx - 14, dy + 30 - bob); c.line_to(dx, dy - 20 - bob); c.line_to(dx + 14, dy + 30 - bob); c.close_path(); c.fill()
                setc(c, "#e0b48a", appear); c.arc(dx, dy - 32 - bob, 11, 0, 2 * PI); c.fill()
                setc(c, OCHRE, appear); c.set_line_width(4); c.move_to(dx + 10, dy - bob); c.line_to(dx + 30, dy - 45 - bob); c.stroke()
        else:
            vase(c, cx, cy + 20, 1.35, appear)

def flower(c, x, y, h, sw, col, r=15):
    tx = x + sw
    ty = y - h
    setc(c, "#2f6a35"); c.set_line_width(5)
    c.move_to(x, y); c.curve_to(x, y - h * 0.5, x + sw * 0.4, y - h * 0.8, tx, ty); c.stroke()
    setc(c, col)
    for k in range(6):
        a = k * PI / 3
        c.arc(tx + r * math.cos(a), ty + r * math.sin(a), r * 0.8, 0, 2 * PI); c.fill()
    setc(c, "#ffd85a"); c.arc(tx, ty, r * 0.6, 0, 2 * PI); c.fill()

def butterfly(c, x, y, t, col):
    f = abs(math.sin(t * 9))
    setc(c, col)
    for sgn in (-1, 1):
        c.save(); c.translate(x, y); c.scale(sgn * (0.25 + 0.75 * f), 1)
        c.move_to(0, 0); c.curve_to(30, -30, 55, -10, 36, 8); c.curve_to(52, 25, 20, 30, 0, 6); c.close_path(); c.fill(); c.restore()
    setc(c, INK); c.rectangle(x - 2, y - 10, 4, 24); c.fill()

def sc_plants(c, t, T, E, D):
    kicker(c, "5 · Plants and meadows", ss(0.2, 0.9, t))
    random.seed(3)
    cols = [RED, "#ffffff", "#f2d13a", "#9b59b6", "#4a7fd1", "#ff8fa3"]
    fl = []
    for k in range(70):
        fl.append((70 + k * 26 + random.randint(-10, 10), 700 + random.randint(0, 60), random.randint(150, 360), cols[random.randint(0, 5)], random.random() * 6))
    grow = ss(0.3, 3.0, t)
    for (x, y, h, col, ph) in fl:
        flower(c, x, y, h * grow, 14 * math.sin(t * 1.3 + ph) * grow, col)
    for i, col in enumerate(("#ff9b3d", "#7fd0ff", "#ffb3e6")):
        bx = 300 + ((t * 70 + i * 520) % 1500)
        by = 420 + 80 * math.sin(t * 1.5 + i * 2) + i * 40
        butterfly(c, bx, by, t + i, col)
    labels = [("Healing herbs", RED, T[1]), ("Wild foods", "#f2d13a", T[1] + 3.3), ("Scythe-cut meadows", "#7fb685", T[2])]
    x = 120
    for nm, col, t0 in labels:
        a = ss(t0, t0 + 0.8, t)
        if a > 0:
            w = chip(c, x, 150 + (1 - a) * 20, nm, col, a, 36)
        x += twidth(c, nm, 36, True) + 44 + 24

def person(c, x, y, s, col, a=1.0, scarf=False):
    setc(c, col, a); c.move_to(x - 48 * s, y); c.line_to(x - 30 * s, y - 100 * s); c.line_to(x + 30 * s, y - 100 * s); c.line_to(x + 48 * s, y); c.close_path(); c.fill()
    setc(c, "#e0b48a", a); c.arc(x, y - 135 * s, 32 * s, 0, 2 * PI); c.fill()
    if scarf:
        setc(c, OCHRE, a); c.arc(x, y - 145 * s, 34 * s, PI, 2 * PI); c.fill()

def sc_fragile(c, t, T, E, D):
    kicker(c, "Keeping knowledge alive", ss(0.2, 0.9, t))
    xs = [480, 960, 1440]
    yb = 650
    broken = ss(T[1] + 0.5, T[1] + 1.5, t) * (1 - ss(T[2], T[2] + 1.2, t))
    # links
    for i in range(2):
        x1, x2 = xs[i] + 90, xs[i + 1] - 90
        isb = (i == 1) and broken > 0.3
        if isb:
            setc(c, RED, 0.9); c.set_line_width(5); c.set_dash([12, 14])
            c.move_to(x1, yb - 110); c.line_to(x1 + (x2 - x1) * 0.35, yb - 110); c.stroke()
            c.move_to(x2 - (x2 - x1) * 0.35, yb - 110); c.line_to(x2, yb - 110); c.stroke(); c.set_dash([])
            text(c, "✕", (x1 + x2) / 2, yb - 92, 54, RED, 0.9, True, SANS, "c")
        else:
            glow = 1.0 + (0.6 if t > T[2] else 0)
            setc(c, OCHRE, 0.8); c.set_line_width(5 * min(glow, 1.4)); c.move_to(x1, yb - 110); c.line_to(x2, yb - 110); c.stroke()
            for k in range(3):
                u = (t * 0.3 + k / 3 + i * 0.17) % 1
                px = x1 + (x2 - x1) * u
                setc(c, CREAM); c.move_to(px, yb - 110 - 14); c.line_to(px + 14, yb - 110); c.line_to(px, yb - 110 + 14); c.line_to(px - 14, yb - 110); c.close_path(); c.fill()
    a0 = ss(0.5, 1.5, t)
    person(c, xs[0], yb, 1.7, "#8c3b3b", a0, True)
    person(c, xs[1], yb, 1.45, "#3b6e8c", a0)
    person(c, xs[2], yb, 1.0, "#6e8c3b", a0)
    for x, nm in zip(xs, ("grandmother", "mother", "child")):
        text(c, nm, x, yb + 42, 30, CREAM, a0, False, SANS, "c")
    # threats
    ta = ss(T[1], T[1] + 1.0, t) * (1 - ss(T[2] - 0.3, T[2] + 0.6, t))
    if ta > 0:
        chip(c, 330, 170, "Millions working abroad", RED, ta, 34, CREAM)
        chip(c, 880, 170, "Ageing villages", "#8c8c99", ta, 34, INK)
        chip(c, 1280, 170, "“old ways are backward”", "#6c5b7b", ta, 34, CREAM)
    # revival
    items = ["Village museums", "Craft schools", "Festivals", "Grandmothers teaching children to weave"]
    x, y = 200, 160
    for i, nm in enumerate(items):
        a = ss(T[2] + 0.5 + i * 0.9, T[2] + 1.3 + i * 0.9, t)
        w = twidth(c, nm, 34, True) + 44
        if x + w > 1740: x = 200; y += 76
        if a > 0: chip(c, x, y + (1 - a) * 16, nm, OCHRE if i % 2 == 0 else "#7fb685", a, 34)
        x += w + 18
    if ss(T[3], T[3] + 1.2, t) > 0:
        text(c, "communities · researchers · schools — together", W / 2, 720, 42, "#fff6dc", ss(T[3], T[3] + 1.2, t), True, SERIF, "c", True)

def sc_lessons(c, t, T, E, D):
    kicker(c, "Three lessons from Romania's villages", ss(0.2, 0.9, t))
    cards = [("1", "Knowledge lives in practice", "It survives only where it is used.", T[1]),
             ("2", "Communities need rights", "over their land and forests, or the knowledge loses its home.", T[2]),
             ("3", "Elders and youth must meet", "or the chain of knowledge breaks.", T[3])]
    for i, (n, h1, h2, t0) in enumerate(cards):
        a = ss(t0 - 0.2, t0 + 0.9, t)
        x = 110 + i * 590
        y = 190 + (1 - a) * 40
        if a <= 0: continue
        setc(c, "#000000", 0.4 * a); rrect(c, x, y, 540, 520, 28); c.fill()
        setc(c, OCHRE, a); rrect(c, x, y, 540, 520, 28); c.set_line_width(4); c.stroke()
        text(c, n, x + 50, y + 150, 150, OCHRE, a, True, SERIF)
        for k, ln in enumerate(wrap(c, h1, 42, 460, True, SERIF)):
            text(c, ln, x + 40, y + 240 + k * 54, 42, CREAM, a, True, SERIF)
        base = y + 240 + len(wrap(c, h1, 42, 460, True, SERIF)) * 54 + 20
        for k, ln in enumerate(wrap(c, h2, 32, 460)):
            text(c, ln, x + 40, base + k * 44, 32, "#e9dfc8", a, False, SANS)

def sc_close(c, t, T, E, D):
    text(c, "Thank you", W / 2, 270, 130, CREAM, ss(0.3, 1.5, t), True, SERIF, "c")
    text(c, "Johar   ·   Namaste   ·   Mulțumesc", W / 2, 360, 56, OCHRE, ss(0.8, 1.8, t), False, SERIF, "c")
    x = 0
    names = [("Santal", RED), ("Munda", OCHRE), ("Oraon", "#7fb685"), ("Ho", "#8fb7e0")]
    tot = sum(twidth(c, n, 38, True) + 44 + 20 for n, _ in names) - 20
    x = W / 2 - tot / 2
    for i, (nm, col) in enumerate(names):
        a = ss(T[0] + i * 0.5, T[0] + i * 0.5 + 0.8, t)
        w = twidth(c, nm, 38, True) + 44
        if a > 0: chip(c, x, 450 + (1 - a) * 14, nm, col, a, 38)
        x += w + 20
    text(c, "…and the many other communities of Jharkhand", W / 2, 565, 34, CREAM, ss(T[0] + 2, T[0] + 3, t) * 0.9, False, SANS, "c", True)
    text(c, "Viksit Bharat: Tribal Perspectives and Contributions", W / 2, 690, 36, CREAM, ss(1.5, 2.5, t) * 0.85, True, SERIF, "c")
    text(c, "Message from Romania · narration is a computer-generated voice", W / 2, 740, 26, CREAM, ss(1.5, 2.5, t) * 0.6, False, SANS, "c")

SCENE_FN = {"greet": sc_greet, "land": sc_land, "honest": sc_honest, "shepherds": sc_shepherds, "forest": sc_forest,
            "women": sc_women, "songs": sc_songs, "plants": sc_plants, "fragile": sc_fragile, "lessons": sc_lessons, "close": sc_close}

def caption(c, t, T, E, key):
    items = TIMING[key]
    idx = None
    for i in range(len(items)):
        end = T[i + 1] - 0.1 if i + 1 < len(T) else E[i] + 1.0
        if T[i] - 0.05 <= t < end: idx = i
    if idx is None: return
    s0 = T[idx] - 0.05
    a = ss(s0, s0 + 0.25, t)
    size = 44
    lines = wrap(c, items[idx]["cap"], size, 1640)
    lh = 60
    bh = len(lines) * lh + 36
    by = 964 - bh
    wmax = max(twidth(c, ln, size) for ln in lines) + 70
    setc(c, "#0a0a12", 0.72 * a); rrect(c, W / 2 - wmax / 2, by, wmax, bh, 26); c.fill()
    for k, ln in enumerate(lines):
        text(c, ln, W / 2, by + 18 + 44 + k * lh - 8, size, "#ffffff", a, False, SANS, "c")

_BED = {}
def make_bed(total, sr):
    n = int(total * sr)
    t = np.arange(n) / sr
    chords = [(110.0, 130.81, 164.81, 220.0), (87.31, 110.0, 130.81, 174.61),
              (130.81, 164.81, 196.0, 261.63), (98.0, 123.47, 146.83, 196.0)]
    seg, xf = 15.0, 4.0
    out = np.zeros(n, dtype=np.float64)
    k = 0
    start = 0.0
    while start < total:
        ch = chords[k % 4]
        i0 = int(start * sr); i1 = min(n, int((start + seg + xf) * sr))
        tt = t[i0:i1]
        layer = np.zeros(len(tt))
        for j, f in enumerate(ch):
            for det in (-0.0017, 0.0, 0.0017):
                layer += (np.sin(2 * np.pi * f * (1 + det) * tt + j) + 0.25 * np.sin(2 * np.pi * 2 * f * (1 + det) * tt + 2 * j)) / (1 + 0.3 * j)
        layer *= 1 + 0.12 * np.sin(2 * np.pi * 0.13 * tt + k)
        L = len(tt)
        env = np.ones(L)
        nx = int(xf * sr)
        fin = 0.5 - 0.5 * np.cos(np.pi * np.arange(nx) / nx)
        fout = 0.5 + 0.5 * np.cos(np.pi * np.arange(nx) / nx)
        if k > 0:
            m = min(nx, L); env[:m] *= fin[:m]
        m = min(nx, L); env[L - m:] *= fout[nx - m:] if m < nx else fout
        out[i0:i1] += layer * env
        start += seg; k += 1
    # one-pole low-pass ~900 Hz
    a = math.exp(-2 * math.pi * 900 / sr)
    y = np.zeros(n); prev = 0.0
    from scipy.signal import lfilter
    y = lfilter([1 - a], [1, -a], out)
    y *= 0.016 / np.sqrt(np.mean(y ** 2))
    fade = np.minimum(1.0, np.minimum(t / 3.0, (total - t) / 4.0))
    return (y * fade).astype(np.float32)

def build_audio(key, D):
    items = TIMING[key]
    T, E, _ = timeline(key)
    sr = items[0]["sr"]
    total = int(round(D * sr))
    voice = np.zeros(total, dtype=np.float32)
    for it, s0 in zip(items, T):
        x, r = sf.read(os.path.join(BASE, "audio", os.path.basename(it["wav"])), dtype="float32")
        assert r == sr
        off = int(s0 * sr)
        voice[off:off + len(x)] += x[: total - off]
    allD = sum(timeline(k)[2] for k in ORDER)
    if "bed" not in _BED:
        _BED["bed"] = make_bed(allD + 2, sr)
    off0 = int(round(sum(timeline(k)[2] for k in ORDER[:ORDER.index(key)]) * sr))
    mix = voice + _BED["bed"][off0:off0 + total]
    mix = np.clip(mix, -0.98, 0.98)
    p = f"{BASE}/audio/scene_{key}.wav"
    sf.write(p, mix, sr, subtype="PCM_16")
    return p

def frame(c, bg, key, t, T, E, D):
    c.set_source_surface(bg, 0, 0); c.paint()
    SCENE_FN[key](c, t, T, E, D)
    if not NOCAP: caption(c, t, T, E, key)
    f = min(1.0, t / 0.6, (D - t) / 0.7)
    if f < 1:
        setc(c, "#05050a", 1 - max(0.0, f)); c.rectangle(0, 0, W, H); c.fill()

def main():
    key = sys.argv[1]
    T, E, D = timeline(key)
    bg = make_bg(key)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(surf)
    if len(sys.argv) > 2 and sys.argv[2] == "still":
        for tt in sys.argv[3:]:
            c.save(); frame(c, bg, key, float(tt), T, E, D); c.restore()
            surf.write_to_png(f"{OUTD}/still_{key}_{tt}.png")
        print(key, "D=", round(D, 2), "T=", [round(x, 1) for x in T])
        return
    wav = build_audio(key, D)
    os.makedirs(OUTD, exist_ok=True)
    out = f"{OUTD}/scene_{key}.mp4"
    tmp = f"{OUTD}/tmp_{key}.mp4"
    n = int(round(D * FPS))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", os.environ.get("SOLIE_CRF","20"), "-pix_fmt", "yuv420p", "-r", str(FPS),
           "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2", "-t", f"{n / FPS:.4f}", "-f", "mp4", tmp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        c.save(); frame(c, bg, key, i / FPS, T, E, D); c.restore()
        surf.flush()
        p.stdin.write(bytes(surf.get_data()))
    p.stdin.close()
    rc = p.wait()
    if rc == 0:
        os.replace(tmp, out)
        print("done", key, n, "frames")
    else:
        print("ffmpeg failed", key, rc); sys.exit(1)

main()
