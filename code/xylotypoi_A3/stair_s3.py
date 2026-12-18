"""Σ3β – ΣΚΑΛΑ ΙΣΟΓΕΙΟΥ → Α΄ ΟΡΟΦΟΥ (φύλλο Α3, μία μεγάλη κάτοψη).

    python3 stair_s3.py [preview.png [dpi]]

Αντίγραφο του stair_s2.py με το μοντέλο της σκάλας ισογείου → Α΄ (ίδιο κλιμακοστάσιο 2,20 × 2,50, κλάδοι 1,20, φανάρι 1,00 × 0,10 –
Σ3_ΕΦ / A-10-GF / A-10-1F). ΚΡΙΤΗΡΙΑ ΓΙΑΝΝΗ 14/11/2026: πλάτη / πλατύσκαλα 1,20 · πάτημα ≥ 25 · ρίχτι ≤ 19.
Λύση: χωλ ισογείου στο +0,60 (ένα σκαλί ακόμη στην εξωτερική σκάλα της εισόδου) → 3,20 m = 17 ρίχτια × 18,82, όλα μέσα στο
κλιμακοστάσιο της μελέτης (φανάρι 1,00 × 0,10, κλάδοι και στροφή 1,20)· 1ο ρίχτι στο 10,90, 17ο στο 10,885."""
import os, sys, math
import pymupdf
from shapely.geometry import LineString, Point
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "xylotypoi_S1_S2"))
import lib
from lib import MM, FONT_R, FONT_B, BLACK, GRAY, BLUE

# ---------------------------------------------------------------- ποια σκάλα: STAIR_FLOOR = gf (προεπιλογή) | a | b | c
# Οι σκάλες των ορόφων (17/11/2026, «πάμε να δουλέψουμε όλες τις σκάλες») έχουν ΤΗΝ ΙΔΙΑ χάραξη με τη σκάλα ισογείου → Α΄
# (17 ρίχτια, φανάρι 1,00 × 0,10, 1ο και 17ο ρίχτι στο 10,90)· αλλάζουν μόνο οι στάθμες και ο τοίχος του κάτω πλατύσκαλου (9,55).
FLOOR = os.environ.get("STAIR_FLOOR", "gf")
T_FLOOR = 0.12                           # ΓΕΜΙΣΜΑ δαπέδων διαμερισμάτων / πλατύσκαλων ορόφων: 12 cm (Γιάννης 17/11/2026· η μελέτη 15)
CFGS = {
    "gf": dict(sheet="Σ3β", rev="R12", lo="ΙΣΟΓΕΙΟΥ", hi="Α΄ ΟΡΟΦΟΥ", lo_s="ισόγειο", hi_s="Α΄", file="Σ3β_Σκάλα_ισογείου_Α_ορόφου", ssl0=0.30, ffl0=0.74,
               ffl0_study=0.45, ssl1=3.65, wall=9.70, beam="Δ13.1  25/40", east="τοίχος / Δ10.2 25/50", base="Σ3_ΕΦ · A-10-GF · A-10-1F"),
    "a": dict(sheet="Σ4β", rev="R03", lo="Α΄ ΟΡΟΦΟΥ", hi="Β΄ ΟΡΟΦΟΥ", lo_s="Α΄", hi_s="Β΄", file="Σ4β_Σκάλα_Α_Β_ορόφου", ssl0=3.65, ssl1=6.75,
              wall=9.55, beam="Δ12.2  25/40", east="τοίχος / Δ10.2 25/40", base="Σ4_ΕΦ · A-10-1F · A-10-2F"),
    "b": dict(sheet="Σ5β", rev="R03", lo="Β΄ ΟΡΟΦΟΥ", hi="Γ΄ ΟΡΟΦΟΥ", lo_s="Β΄", hi_s="Γ΄", file="Σ5β_Σκάλα_Β_Γ_ορόφου", ssl0=6.75, ssl1=9.85,
              wall=9.55, beam="Δ12.2  25/40", east="τοίχος / Δ10.2 25/40", base="Σ5_ΕΦ · A-10-2F · A-10-3F"),
    "c": dict(sheet="Σ6β", rev="R03", lo="Γ΄ ΟΡΟΦΟΥ", hi="Δ΄ ΟΡΟΦΟΥ", lo_s="Γ΄", hi_s="Δ΄", file="Σ6β_Σκάλα_Γ_Δ_ορόφου", ssl0=9.85, ssl1=12.95,
              wall=9.55, beam="Δ12.2  25/40", east="τοίχος / Δ10.2 25/40", base="Σ6_ΕΦ · A-10-3F · A-10-4F"),
}
CFG = CFGS[FLOOR]; TYP = FLOOR != "gf"
REV, DATE = CFG["rev"], "24/11/2026"
SHOW_NOTES = False   # 24/11/2026 (Γιάννης: «βγάλε από όλα τα σχέδια τις σημειώσεις, να υπάρχουν μόνο σχέδια») – στη στήλη μένουν τίτλος, κλίμακα, επεξήγηση χρωμάτων, έργο
OUT = os.path.join(HERE, "..", "..", "ΚΩΝΣΤΑΝΤΙΝΟΥΠΟΛΕΩΣ_12_ΑΡΓΥΡΟΥΠΟΛΗ", "ΞΥΛΟΤΥΠΟΙ")
# 18/12/2026 (Γιάννης: «να τα τυπώσω μεγάλα σε Α2, σε κλίμακα»): STAIR_PAPER=A2 → ίδιο φύλλο σε Α2 στη μεγαλύτερη στρογγυλή κλίμακα, στον φάκελο ΕΡΓΟΤΑΞΙΟΥ_A2
PAPER = os.environ.get("STAIR_PAPER", "A3"); PGW, PGH = (594, 420) if PAPER == "A2" else (420, 297); GB = 0.3 if PAPER == "A2" else 0.4
if PAPER == "A2": OUT = os.path.join(OUT, "ΕΡΓΟΤΑΞΙΟΥ_A2")
NAME = "%s_%s_%s.pdf" % (CFG["file"], PAPER, REV)

# ---------------------------------------------------------------- μοντέλο
N = 17                                   # R02 (Γιάννης 17/11/2026 «ξανακάνε το πάτημα 25 τελικά»): και οι όροφοι 17 ρίχτια (× 18,24), πάτημα 25,0· το R01 με 18 ρίχτια / πάτημα 24,3 ΑΚΥΡΟ
N_DESIGN = 16
NL = 0
NS = N
FFL_STUDY = CFG.get("ffl0_study", CFG["ssl0"] + 0.15)      # τελικό κάτω στάθμης κατά τη μελέτη (χωλ ισογείου +0,45 · όροφοι πλάκα + 15)
FFL1_STUDY = CFG["ssl1"] + 0.15
FFL0, FFL1 = CFG.get("ffl0", CFG["ssl0"] + T_FLOOR), CFG["ssl1"] + T_FLOOR                  # τελικό χωλ ισογείου (ΝΕΟ: +13 cm, 6 εξωτερικά σκαλιά × 17,2 από το −0,45) / τελικό Α΄
SSL0, SSL1 = CFG["ssl0"], CFG["ssl1"]                  # άνω στάθμη μπετού: Π6 ισογείου ΝΕΟ +0,45 (γέμισμα 15 όπως τα σπίτια – Κόγιας· Σ2_ΕΦ: +0,30) / Π6 Α΄ (Σ3)
SSL0_STUDY = CFG["ssl0"]
T_STEP = 0.05                            # επένδυση σκαλιών: μάρμαρο 3 + λάσπη 2 (Γιάννης 16/11/2026)· τα πλατύσκαλα / χωλ γεμίζουν όσο τα δάπεδα
H_SLAB = 0.15
RISE = (FFL1 - FFL0) / N
XL, XE = 10.90, 13.10                    # αρχή φαναριού / παρειά ανατολικού τοίχου
YN, YS = 5.10, 7.60                      # παρειά τοιχείου ανελκυστήρα Κ6 / παρειά δοκού Δ13.1
W0, W1, WX = 6.30, 6.40, 11.90           # φανάρι 1,06 × 0,10 (μελέτη 1,00): 6 cm μακρύτερο → στη στροφή 1,14· οι κλάδοι μένουν 1,20
WALL_X = CFG["wall"]                            # παρειά τοίχου χωλ ισογείου (Τ6-01) – πέρασμα είσοδος → ασανσέρ 1,20
WALL1_X = 9.55                           # παρειά τοίχου πλατύσκαλου Α΄ (Τ6Α)
X1 = 10.885 if TYP else XL              # όροφοι: 1ο ρίχτι 1,5 cm έξω από την ακμή της πλάκας (10,90) → γραμμή ανάβασης 4,00 = 16 × 25,0· ως τον τοίχο 9,55 μένουν 1,335
XTOP = 10.90                             # 18ο ρίχτι: 15 cm μέσα στο πλατύσκαλο του Α΄ → μένει 1,20 ως τον τοίχο 9,55
K3_Y = 5.15
YC = (W0 + W1) / 2
RW = 0.60
ARCH_NUM = True
# 18 ρίχτια, πάτημα 25 στη γραμμή ανάβασης: ευθύγραμμα 1–3 (Ν) και 15–18 (Β)· σφηνοειδή 4–14 από σημείο στο φανάρι (INNER_X / INNER_END)
# μέσα από το σημείο της γραμμής ανάβασης ως τη δοκό / το τοιχείο – τα εξωτερικά άκρα στρογγυλεμένα στο 0,5 cm για τη χάραξη
G = ((WX - X1) + (WX - XTOP) + math.pi * RW + (W1 - W0)) / (N - 1)          # ΙΔΙΟ πάτημα παντού: 3,985 / 16 = 24,9 cm (1ο και 17ο ρίχτι ακριβώς στο 10,90 → 1,20 κάτω και πάνω)
STRAIGHT = {1: XL, 2: round(XL + G, 3), 3: round(XL + 2 * G, 3), 15: round(XL + 2 * G, 3), 16: round(XL + G, 3), 17: XL}
INNER_PT = {4: (11.54, W1), 5: (11.64, W1), 6: (11.72, W1), 7: (11.80, W1), 8: (11.88, W1), 9: (WX, 6.35),
            10: (11.88, W0), 11: (11.80, W0), 12: (11.72, W0), 13: (11.64, W0), 14: (11.54, W0)}   # συμμετρικά – το ρίχτι 9 πάνω στον άξονα του φαναριού
if TYP: STRAIGHT = {1: X1, 2: round(X1 + G, 3), 3: round(X1 + 2 * G, 3), 15: round(XTOP + 2 * G, 3), 16: round(XTOP + G, 3), 17: XTOP}


def _walk_pts():
    pts = [(X1, W1 + RW), (WX, W1 + RW)]
    for i in range(1, 46): a = math.radians(90 - 2 * i); pts.append((WX + RW * math.cos(a), W1 + RW * math.sin(a)))
    for i in range(0, 46): a = math.radians(-2 * i); pts.append((WX + RW * math.cos(a), W0 + RW * math.sin(a)))
    pts.append((XTOP, W0 - RW))
    return LineString(pts)


def _make_risers():
    """ευθύγραμμα από STRAIGHT· σφηνοειδή: από σημείο του φαναριού μέσα από το σημείο της γραμμής ανάβασης ως τη δοκό / το τοιχείο.
    Το εξωτερικό άκρο στρογγυλεύεται στο 1 mm ώστε το πάτημα στη γραμμή ανάβασης να βγαίνει ΙΔΙΟ σε όλα τα σκαλοπάτια."""
    wl = _walk_pts(); g = wl.length / (NS - 1); out = {}
    for j, x in STRAIGHT.items(): out[j + NL] = ((x, W1), (x, YS)) if j <= 3 else ((x, W0), (x, YN))
    r5 = lambda v_: round(v_, 3)
    def cast(ix, iy, w):
        dx, dy = w.x - ix, w.y - iy; cand = []
        if dy > 1e-9: cand.append((YS - iy) / dy)
        if dy < -1e-9: cand.append((YN - iy) / dy)
        if dx > 1e-9: cand.append((XE - ix) / dx)
        t = min(c for c in cand if c > 0); ox, oy = ix + t * dx, iy + t * dy
        return (ox, r5(oy)) if abs(ox - XE) < 1e-6 else (r5(ox), oy)
    for j, (ix, iy) in INNER_PT.items():
        tgt = (j - 1) * g; w = wl.interpolate(tgt); best = None
        for d in (0.0,):
            on_end = abs(ix - WX) < 1e-9
            cx, cy = (ix, iy + d) if on_end else (ix + d, iy)
            if (on_end and not (W0 <= cy <= W1)) or (not on_end and not (XL < cx <= WX)): continue
            o = cast(cx, cy, w); ip = wl.intersection(LineString([(cx, cy), o]))
            if ip.is_empty: continue
            err = abs(wl.project(ip if ip.geom_type == "Point" else ip.centroid) - tgt)
            if best is None or err < best[0] - 1e-9: best = (err, (round(cx, 4), round(cy, 4)), o)
        out[j + NL] = (best[1], best[2])
    return out


RISERS = _make_risers()
assert sorted(RISERS) == list(range(1, N + 1))


def walk_path():
    pts = [(X1, W1 + RW), (WX, W1 + RW)]
    for i in range(1, 46): a = math.radians(90 - 2 * i); pts.append((WX + RW * math.cos(a), W1 + RW * math.sin(a)))
    for i in range(0, 46): a = math.radians(-2 * i); pts.append((WX + RW * math.cos(a), W0 + RW * math.sin(a)))
    pts.append((XTOP, W0 - RW))
    return LineString(pts)


WALK = walk_path()
SPOS = {}
for k_, (a_, b_) in RISERS.items():
    ip = WALK.intersection(LineString([a_, b_]))
    SPOS[k_] = WALK.project(ip if ip.geom_type == "Point" else ip.centroid)
GOING = {k: SPOS[k + 1] - SPOS[k] for k in range(NL + 1, N)}                   # πάτημα στη γραμμή ανάβασης (σκάλα)
STEP_GO = 0.0                                                    # πάτημα του σκαλιού του χωλ
# πλάτος πατήματος ΣΤΟ ΦΑΝΑΡΙ (εσωτερικό πλάτος): απόσταση διαδοχικών ριχτιών πάνω στην ακμή του φαναριού· το 8 = το στενό άκρο 0,10
def _inner_t(p):
    """θέση πάνω στην περίμετρο του φαναριού (m): νότια ακμή → άκρο → βόρεια ακμή."""
    if abs(p[1] - W1) < 1e-9: return p[0] - XL
    if abs(p[1] - W0) < 1e-9: return (WX - XL) + (W1 - W0) + (WX - p[0])
    return (WX - XL) + (W1 - p[1])
INNER = {k: _inner_t(RISERS[k + 1][0]) - _inner_t(RISERS[k][0]) for k in range(NL + 1, N)}
FFL = {k: FFL0 + k * RISE for k in range(0, N + 1)}
SSL = {k: (FFL[k] - T_STEP if k < N else SSL1) for k in range(1, N + 1)}


def cm(v, d=1):
    s = ("%.*f" % (d, v * 100)).rstrip("0").rstrip(".") if d else "%.0f" % (v * 100)
    return s.replace(".", ",")
def mt(v):
    v = round(v, 3)
    return (("%.2f" % v) if abs(v * 100 - round(v * 100)) < 1e-6 else ("%.3f" % v)).replace(".", ",")
def lv(v): return ("%+.2f" % v).replace(".", ",").replace("-", "−")
def lv3(v): return ("%+.3f" % v).replace(".", ",").replace("-", "−")


# ---------------------------------------------------------------- σχεδίαση
CONC = (0.80, 0.80, 0.80); WALLC = (0.90, 0.90, 0.90); RED = (0.80, 0.05, 0.05); FIN = (0.55, 0.36, 0.10)
PLATC = (0.975, 0.90, 0.74); STEPC = (0.99, 0.955, 0.87); DOORC = (0.10, 0.35, 0.60)


class View:
    """τοπικό σύστημα: (x, y) σε m → pt χαρτιού, κλίμακα 1:sc, flip = ο άξονας y του μοντέλου προς τα πάνω (ανάπτυγμα)."""
    def __init__(self, sh, x0_mm, y0_mm, mx0, my0, sc, flip=False):
        self.sh, self.x0, self.y0, self.mx0, self.my0, self.k, self.flip = sh, x0_mm * MM, y0_mm * MM, mx0, my0, 1000.0 / sc * MM, flip
    def X(self, x): return self.x0 + (x - self.mx0) * self.k
    def Y(self, y): return self.y0 - (y - self.my0) * self.k if self.flip else self.y0 + (y - self.my0) * self.k
    def line(self, a, b, w=0.5, color=BLACK, dashes=None): self.sh.oline(self.X(a[0]), self.Y(a[1]), self.X(b[0]), self.Y(b[1]), w, color, dashes)
    def poly(self, pts, w=0.5, color=BLACK, fill=None, dashes=None, close=True):
        self.sh.shape.draw_polyline([pymupdf.Point(self.X(x), self.Y(y)) for x, y in pts]); self.sh.shape.finish(width=w, color=color, fill=fill, dashes=dashes, closePath=close)
    def rect(self, x0, y0, x1, y1, w=0.5, color=BLACK, fill=None): self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], w, color, fill)
    def text(self, x, y, s, size=7, dx=0.0, dy=0.0, **kw): self.sh.otext(self.X(x) + dx, self.Y(y) + dy, s, size=size, **kw)
    def hdim(self, xs, y, vals=None, off=0.0, size=7.2, color=BLACK, side=-1, unit=None):
        """οριζόντια αλυσίδα στο y (m) + off (pt)· vals = κείμενα (αλλιώς αποστάσεις σε m)."""
        yo = self.Y(y) + off; sh = self.sh
        sh.oline(self.X(xs[0]) - 3, yo, self.X(xs[-1]) + 3, yo, 0.35, color)
        for x in xs: sh.tick(self.X(x), yo, color)
        for i, (a, b) in enumerate(zip(xs[:-1], xs[1:])):
            s = vals[i] if vals else mt(abs(b - a)); w = FONT_R.text_length(s, fontsize=size); L = abs(self.X(b) - self.X(a))
            sz = size if w + 3 <= L else max(5.0, size * (L - 1.5) / max(w, 1));
            if FONT_R.text_length(s, fontsize=sz) + 2 > L: sz = 5.6; sh.otext((self.X(a) + self.X(b)) / 2, yo + side * (2.2 + (7.4 if i % 2 else 0)) + (sz * 0.72 if side > 0 else 0), s, size=sz, align="center", color=color, mask=True)
            else: sh.otext((self.X(a) + self.X(b)) / 2, yo + side * 2.2 + (sz * 0.72 if side > 0 else 0), s, size=sz, align="center", color=color)
    def vdim(self, ys, x, vals=None, off=0.0, size=7.2, color=BLACK, side=-1, mask=False, tight=False):
        xo = self.X(x) + off; sh = self.sh
        y0, y1 = sorted((self.Y(ys[0]), self.Y(ys[-1])))
        sh.oline(xo, y0 - 3, xo, y1 + 3, 0.35, color)
        for y in ys: sh.tick(xo, self.Y(y), color)
        for i, (a, b) in enumerate(zip(ys[:-1], ys[1:])):
            s = vals[i] if vals else mt(abs(b - a)); w = FONT_R.text_length(s, fontsize=size); L = abs(self.Y(b) - self.Y(a)); ym = (self.Y(a) + self.Y(b)) / 2
            if w + 3 <= L: sh.otext(xo + side * 2.2 + (size * 0.72 if side > 0 else 0), ym + w / 2, s, size=size, rot=90, color=color, mask=mask)
            elif tight and FONT_R.text_length(s, fontsize=5.8) + 1 <= L: sh.otext(xo + side * 2.2, ym + FONT_R.text_length(s, fontsize=5.8) / 2, s, size=5.8, rot=90, color=color)
            else: sh.otext(xo + side * 3.0 - (w if side < 0 else 0), ym + size * 0.36, s, size=min(size, 6.4), color=color, mask=True)


def level_mark(sh, x, y, s, size=7.0, color=BLACK, right=True, bold=True):
    """σύμβολο στάθμης (τρίγωνο) με την τιμή δίπλα· (x, y) = η μύτη πάνω στη στάθμη."""
    sh.shape.draw_polyline([pymupdf.Point(x, y), pymupdf.Point(x - 3.2, y - 5.0), pymupdf.Point(x + 3.2, y - 5.0)]); sh.shape.finish(width=0.4, color=color, fill=color, closePath=True)
    w = (FONT_B if bold else FONT_R).text_length(s, fontsize=size)
    if right: sh.oline(x, y - 5.0, x + w + 6, y - 5.0, 0.4, color); sh.otext(x + 5, y - 6.6, s, size=size, bold=bold, color=color)
    else: sh.oline(x - w - 6, y - 5.0, x, y - 5.0, 0.4, color); sh.otext(x - 5 - w, y - 6.6, s, size=size, bold=bold, color=color)


def hatch_rect(v, x0, y0, x1, y1, step=0.07, w=0.2, color=(0.35, 0.35, 0.35)):
    c = x0 - (y1 - y0)
    while c < x1:
        ax, ay = c, y1; bx, by = c + (y1 - y0), y0
        if ax < x0: ay = y1 - (x0 - ax); ax = x0
        if bx > x1: by = y0 + (bx - x1); bx = x1
        if ay > by: v.line((ax, ay), (bx, by), w, color)
        c += step


def draw_plan(sh, big=False):
    """big = μόνη της σε Α3: χωρίς επικεφαλίδα / σημειώσεις, πιο σφιχτές σειρές διαστάσεων."""
    v = View(sh, 30.0, 33.0, 9.25, 4.72, 20); yb = 4.85 if big else 4.72
    if not big: sh.otext(14 * MM, 17 * MM, "ΚΑΤΟΨΗ ΣΚΑΛΑΣ", size=12, bold=True); sh.otext(14 * MM + 104, 17 * MM, "κλίμακα 1:20 · διαστάσεις σε m, από παρειές μπετού", size=7.5, color=GRAY)
    # χωλ ισογείου (πέρασμα είσοδος → ασανσέρ)
    v.rect(WALL_X, yb, XL, YS, 0, (1, 1, 1), (0.955, 0.955, 0.93)); v.rect(WALL_X, yb, 11.05, YN, 0, (1, 1, 1), (0.955, 0.955, 0.93))
    # τοιχεία / υποστυλώματα
    v.rect(9.40, yb, 9.70, 5.15, 1.3, BLACK, CONC); v.rect(11.05, 4.85, 13.35, YN, 1.3, BLACK, CONC)
    if not big: v.rect(11.05, 4.72, 11.30, 4.85, 1.3, BLACK, CONC); v.rect(13.10, 4.72, 13.35, 4.85, 1.3, BLACK, CONC)
    v.rect(XE, YN, 13.35, 7.85, 0.9, BLACK, WALLC)
    # τοίχοι: χωλ ισογείου (παρειά 9,70) και πλατύσκαλο Α΄ (παρειά 9,55, διακεκομμένη)· δοκός Δ13.1 νότια
    if TYP:                                                                              # τοίχος διαμερίσματος Τ6Α 9,40–9,55 με την πόρτα εισόδου 5,30–6,30
        v.rect(9.40, K3_Y, WALL_X, 5.30, 0.5, BLACK, (0.80, 0.86, 0.93)); v.rect(9.40, 6.30, WALL_X, 8.02, 0.5, BLACK, (0.80, 0.86, 0.93))
        v.line((9.40, 5.30), (9.40, 6.30), 0.3, GRAY, "[2 2] 0"); v.line((WALL_X, 5.30), (WALL_X, 6.30), 0.3, GRAY, "[2 2] 0")
        sh.otext(v.X(9.475) + 2.0, v.Y(5.80) + 26, "πόρτα διαμερίσματος", size=5.2, rot=90, color=DOORC)
    else:
        v.rect(9.54, K3_Y, WALL_X, 8.02, 0.5, BLACK, (0.80, 0.86, 0.93))
        v.line((WALL1_X, K3_Y), (WALL1_X, YS), 0.5, DOORC, "[4 2.5] 0")
    for y in (YS, 7.85): v.line((WALL_X, y), (XE, y), 0.8)
    # ρίχτια
    for k, (a, b) in RISERS.items(): v.line(a, b, 0.85 if k in (1, N) else 0.55)
    v.line((XL, YN), (XL, W0), 0.45, GRAY, "[3 2] 0")                                    # αρχή φαναριού (ακμή της μελέτης) – το 18ο ρίχτι είναι 25 cm δυτικότερα
    if X1 < XL: v.line((X1, W1), (XL, W1), 0.85); v.line((XL, W1), (XL, YS), 0.45, GRAY, "[3 2] 0")      # 1ο σκαλί πάνω στο κάτω πλατύσκαλο (ακμή πλάκας 10,90)
    v.line((XTOP, W0), (XL, W0), 0.85)                                                   # πλαϊνό του τελευταίου πατήματος προς το πλατύσκαλο του Α΄
    # φανάρι
    v.rect(XL, W0, WX, W1, 0.85, BLACK, (1, 1, 1))
    # γραμμή ανάβασης
    sh.shape.draw_polyline([pymupdf.Point(v.X(x), v.Y(y)) for x, y in WALK.coords]); sh.shape.finish(width=0.45, color=BLUE, dashes="[6 2 1 2] 0", closePath=False)
    v.line((X1 - 0.30, W1 + RW), (X1, W1 + RW), 0.45, BLUE)
    ax, ay = v.X(XTOP - 0.20), v.Y(W0 - RW); v.line((XTOP, W0 - RW), (XTOP - 0.18, W0 - RW), 0.45, BLUE)
    sh.shape.draw_polyline([pymupdf.Point(ax, ay), pymupdf.Point(ax + 7, ay - 2.6), pymupdf.Point(ax + 7, ay + 2.6)]); sh.shape.finish(width=0.3, color=BLUE, fill=BLUE, closePath=True)
    sh.flush()
    # αρίθμηση πατημάτων + στάθμη μπετού
    def num(cx, cy, lab): sh.ocircle(v.X(cx), v.Y(cy), 5.6, 0.5, BLACK, (1, 1, 1)); sh.otext(v.X(cx), v.Y(cy) + 2.7, str(lab), size=7.6, bold=True, align="center")
    num(X1 - 0.16, W1 + RW, 1)
    for k in range(NL + 1, N):
        s = SPOS[k] + GOING[k] / 2
        p = WALK.interpolate(s); q = WALK.interpolate(min(WALK.length, s + 0.02)); q0 = WALK.interpolate(max(0, s - 0.02))
        tx, ty = q.x - q0.x, q.y - q0.y; L = math.hypot(tx, ty) or 1; nx, ny = ty / L, -tx / L            # κάθετη προς τα έξω (μακριά από το φανάρι)
        if (p.x + nx - WX) ** 2 + (p.y + ny - YC) ** 2 < (p.x - nx - WX) ** 2 + (p.y - ny - YC) ** 2: nx, ny = -nx, -ny
        num(p.x + nx * 0.02, p.y + ny * 0.02, k + 1)
        pts_ = []                                                                        # στάθμη: στη μέση ανάμεσα στα δύο ρίχτια του πατήματος, 0,34 έξω από τη γραμμή ανάβασης
        for kk in (k, k + 1):
            w_ = WALK.interpolate(SPOS[kk]); o_ = RISERS[kk][1]; L_ = math.hypot(o_[0] - w_.x, o_[1] - w_.y) or 1; d_ = min(0.34, 0.8 * L_)
            pts_.append((w_.x + (o_[0] - w_.x) / L_ * d_, w_.y + (o_[1] - w_.y) / L_ * d_))
        lx, ly = (pts_[0][0] + pts_[1][0]) / 2, (pts_[0][1] + pts_[1][1]) / 2
        sh.otext(v.X(lx), v.Y(ly) + 0.2, lv(SSL[k]), size=6.2, bold=True, color=RED, align="center", mask=True)
        sh.otext(v.X(lx), v.Y(ly) + 6.4, "(%s)" % lv(FFL[k]), size=5.4, color=FIN, align="center", mask=True)        # ΤΕΛΙΚΗ στάθμη του πατήματος
    # ετικέτες
    v.text(10.28, 7.22, ("ΠΛΑΤΥΣΚΑΛΟ %s" % CFG["lo_s"]) if TYP else "ΧΩΛ ΙΣΟΓΕΙΟΥ", size=7.4, bold=True, align="center")
    v.text(10.28, 7.22, ("%s ως τον τοίχο" if TYP else "πέρασμα προς ασανσέρ %s") % mt(X1 - WALL_X), size=5.8, dy=7.6, align="center", color=GRAY)
    level_mark(sh, v.X(9.80), v.Y(7.47), lv(SSL0) + " μπετό", 7.2, RED); v.text(10.30, 7.47, "(τελικό %s)" % lv(FFL0), size=6.6, bold=True, dy=-6.6, color=FIN)
    v.text(10.13 if TYP else 10.28, 7.56, ("πλάκα Π6 · γέμισμα %s cm (μελέτη %s)" % (cm(FFL0 - SSL0, 0), lv(FFL_STUDY))) if TYP else
           "πλάκα Π6 · γέμισμα %s cm (μελέτη: μπετό %s · τελικό %s)" % (cm(FFL0 - SSL0, 0), lv(SSL0_STUDY), lv(FFL_STUDY)), size=5.4, align="center", color=GRAY)
    v.text(10.10, 5.36, "ΠΛΑΤΥΣΚΑΛΟ %s (από πάνω)" % CFG["hi_s"], size=6.4, bold=True, align="center", color=DOORC)
    v.text(10.10, 5.36, "%s από την Κ3 · %s από τον τοίχο του %s" % (mt(XTOP - 9.70), mt(XTOP - WALL1_X), CFG["hi_s"]), size=5.6, dy=7.4, align="center", color=DOORC)
    v.text(10.10, 5.36, "μπετό %s · τελικό %s" % (lv(SSL1), lv(FFL1)), size=5.6, dy=14.4, align="center", color=DOORC)
    v.text(12.90, 7.49, "Π9  h=15", size=8.5, bold=True, align="center", mask=True)
    v.text(10.375, 4.94, "ΑΣΑΝΣΕΡ ↑", size=6.2, align="center", color=GRAY)
    # ΠΛΑΤΟΣ ΣΚΑΛΙΩΝ ΣΤΟ ΦΑΝΑΡΙ (cm): η ακμή του φαναριού είναι η γραμμή διάστασης, οι τιμές γράφονται μέσα στο κενό
    for k in range(NL + 1, N):
        a, b = RISERS[k][0], RISERS[k + 1][0]; t_ = cm(INNER[k])
        if abs(a[1] - W1) < 1e-9 and abs(b[1] - W1) < 1e-9: sh.otext(v.X((a[0] + b[0]) / 2), v.Y(W1) - 1.4, t_, size=6.4, bold=True, align="center")
        elif abs(a[1] - W0) < 1e-9 and abs(b[1] - W0) < 1e-9: sh.otext(v.X((a[0] + b[0]) / 2), v.Y(W0) + 6.0, t_, size=6.4, bold=True, align="center")
        else:                                                                             # γύρω από τη γωνία του φαναριού: στη μέση της σφήνας, 9 cm ανατολικά
            xq = WX + 0.09; ya, yb_ = [r_[0][1] + (r_[1][1] - r_[0][1]) * (xq - r_[0][0]) / (r_[1][0] - r_[0][0]) for r_ in (RISERS[k], RISERS[k + 1])]
            sh.otext(v.X(xq), v.Y((ya + yb_) / 2) + 2.2, t_, size=6.0, bold=True, align="center")
    v.text(9.55, 5.02, "Κ3", size=8.5, bold=True, align="center", dy=0); v.text(12.20, 4.975, "Κ6  230/25", size=8.5, bold=True, align="center", dy=3)
    sh.otext(v.X(13.225) + 2.6, v.Y(6.35) + 34, CFG["east"], size=6.2, rot=90)
    if TYP: sh.otext(v.X(9.475) + 2.0, v.Y(7.20) + 30, "τοίχος διαμερίσματος", size=5.2, rot=90, color=GRAY)
    else: sh.otext(v.X(9.62) + 2.2, v.Y(6.35) + 34, "τοίχος χωλ ισογείου", size=5.4, rot=90, color=GRAY)
    v.text(11.75, 7.725, CFG["beam"], size=7.6, bold=True, align="center", dy=2.6)
    v.text(X1 - 0.36, W1 + RW + 0.16, ("ΑΝΟΔΟΣ από τον %s" % CFG["lo_s"]) if TYP else "ΑΝΟΔΟΣ από το χωλ", size=6.0, color=BLUE, align="center")
    v.text(XTOP - 0.04, W0 - RW - 0.13, "ΑΦΙΞΗ στον %s" % CFG["hi_s"], size=6.0, color=BLUE, align="right")
    # διαστάσεις: πάνω (ευθύγραμμα + σημεία στο τοιχείο Κ6), κάτω (σημεία στη δοκό Δ12.1), αριστερά, δεξιά (σημεία στο ανατολικό τοιχείο)
    sx = sorted(b[0] for a, b in RISERS.values() if abs(b[1] - YS) < 1e-9)              # σημεία ριχτιών στη δοκό Δ12.1
    nx_ = sorted(b[0] for a, b in RISERS.values() if abs(b[1] - YN) < 1e-9)             # … στο τοιχείο Κ6
    ey = sorted(b[1] for a, b in RISERS.values() if abs(b[0] - XE) < 1e-9)              # … στο ανατολικό τοιχείο
    top = [WALL1_X, 9.70] + nx_ + [XE, 13.35]
    o1, o2 = (13, 27) if big else (14, 34); b1 = 15 if big else 22; l1, l2 = (13, 36) if big else (16, 38)
    v.hdim(top, yb, off=-o1)
    if big: v.hdim([WALL_X, XL, WX, XE], yb, off=-o2, vals=[mt(XL - WALL_X), mt(WX - XL) + " φανάρι", mt(XE - WX)])
    else: v.hdim([9.70, XL, XE], yb, off=-o2); v.hdim([XL, WX, XE], 7.85, off=44, side=1, vals=["1,00 φανάρι", "1,20"])
    v.hdim([WALL_X] + sx + [XE], 7.85, off=b1, side=1)
    sh.oline(v.X(WALL_X), v.Y(8.02) + 1, v.X(WALL_X), v.Y(7.85) + b1 + 2, 0.2, GRAY); sh.oline(v.X(WALL1_X), v.Y(yb) - o1 - 2, v.X(WALL1_X), v.Y(K3_Y), 0.2, DOORC, "[1 1.5] 0")
    v.vdim([4.85, YN, W0, W1, YS, 7.85], 9.40, off=-l1, tight=True)
    v.vdim([YN] + ey + [YS], 13.35, off=17, side=1)
    # βοηθητικές γραμμές προέκτασης
    for x in sx:
        sh.oline(v.X(x), v.Y(7.85) + 2, v.X(x), v.Y(7.85) + b1 + 2, 0.2, GRAY)
        if not big and x in nx_: sh.oline(v.X(x), v.Y(yb) - o1 - 2, v.X(x), v.Y(4.85) - 2, 0.2, GRAY, "[1 1.5] 0")
    for y in ey: sh.oline(v.X(13.35) + 2, v.Y(y), v.X(13.35) + 19, v.Y(y), 0.2, GRAY)
    if not big:
        yn = v.Y(7.85) + 64
        for i, ln in enumerate(("Μέσα στο φανάρι: πλάτος κάθε σκαλιού στο φανάρι (cm).",
                                "Κόκκινο = στάθμη ΜΠΕΤΟΥ πατήματος.   Μπλε = γραμμή ανάβασης, 60 cm από το φανάρι (πάτημα 26,5 cm σε όλα τα σκαλοπάτια).",
                                "Ανατολικό τοιχείο, διαγραμμισμένο τμήμα 6,40–7,10: έως το ύψος της σκάλας (μελετητής).")):
            sh.otext(14 * MM, yn + i * 9.2, ln, size=6.6)
    sh.flush()


def draw_dev(sh):
    """ανάπτυγμα στη γραμμή ανάβασης 1:20"""
    s0 = -0.62; z0 = -3.36
    v = View(sh, 274.0, 236.0, s0, z0, 20, flip=True)
    sh.otext(262 * MM, 17 * MM, "ΑΝΑΠΤΥΓΜΑ ΣΤΗ ΓΡΑΜΜΗ ΑΝΑΒΑΣΗΣ", size=12, bold=True); sh.otext(262 * MM + 228, 17 * MM, "κλίμακα 1:20 · στάθμες ΜΠΕΤΟΥ (κόκκινο) και τελικές (καφέ)", size=7.5, color=GRAY)
    sN = SPOS[N]; send = sN + 0.95
    # προφίλ μπετού (πάνω)
    top = [(s0, SSL0), (SPOS[1], SSL0)]
    for k in range(1, N + 1): top += [(SPOS[k], SSL[k])] + ([(SPOS[k + 1], SSL[k])] if k < N else [(send, SSL1)])
    # κάτω παρειά πλάκας σκάλας: παράλληλη στη γραμμή των εσωτερικών γωνιών, h = 15 κάθετα
    base = [(SPOS[k], SSL0 if k == 1 else SSL[k - 1]) for k in range(1, N + 1)]
    soff = []
    for i, (s, z) in enumerate(base):
        a = base[max(0, i - 1)]; b = base[min(len(base) - 1, i + 1)]
        ang = math.atan2(b[1] - a[1], b[0] - a[0]); soff.append((s + H_SLAB * math.sin(ang), z - H_SLAB * math.cos(ang)))
    soff = [p for p in soff if p[1] > SSL0 + 0.001]
    # σημείο όπου η κάτω παρειά συναντά την κοιτόστρωση
    p0, p1 = soff[0], soff[1]; tx = p0[0] - (p0[1] - SSL0) * (p1[0] - p0[0]) / (p1[1] - p0[1])
    bot_land = SSL1 - H_SLAB
    last = soff[-1]; soff_top = [q for q in soff if q[1] < bot_land - 0.001]
    pa, pb = soff_top[-1], soff[len(soff_top)] if len(soff_top) < len(soff) else (sN + 0.2, bot_land)
    jx = pa[0] + (bot_land - pa[1]) * (pb[0] - pa[0]) / (pb[1] - pa[1]) if pb[1] != pa[1] else pa[0]
    under = [(tx, SSL0)] + soff_top + [(jx, bot_land), (send, bot_land)]
    # κοιτόστρωση
    v.poly([(s0, SSL0), (send, SSL0), (send, z0), (s0, z0)], 0, (1, 1, 1), (0.86, 0.86, 0.86)); v.line((s0, SSL0), (send, SSL0), 1.0)
    hatch = [(x / 10.0) for x in range(int(s0 * 10), 44, 3)]
    # σκάλα + πλατύσκαλο
    v.poly(top[1:] + under[::-1], 1.1, BLACK, CONC)
    # τελικές επιφάνειες
    fin = [(s0, FFL0), (SPOS[1], FFL0)]
    for k in range(1, N + 1): fin += [(SPOS[k], FFL[k])] + ([(SPOS[k + 1], FFL[k])] if k < N else [(send, FFL1)])
    sh.shape.draw_polyline([pymupdf.Point(v.X(x), v.Y(y)) for x, y in fin]); sh.shape.finish(width=0.45, color=FIN, dashes="[3 1.6] 0", closePath=False)
    sh.flush()
    # στάθμες ανά πάτημα
    for k in range(1, N):
        xm = (v.X(SPOS[k]) + v.X(SPOS[k + 1])) / 2
        sh.otext(xm + 2.3, v.Y(FFL[k]) - 4, lv3(SSL[k]), size=6.4, bold=True, color=RED, rot=90)
        sh.ocircle(xm, v.Y(SSL[k]) + 7.2, 4.6, 0.4, BLACK, (1, 1, 1)); sh.otext(xm, v.Y(SSL[k]) + 9.6, str(k), size=6.4, bold=True, align="center")
    xm = v.X(sN) + 44; sh.ocircle(xm, v.Y(SSL1) + 7.2, 4.6, 0.4, BLACK, (1, 1, 1)); sh.otext(xm, v.Y(SSL1) + 9.6, str(N), size=6.4, bold=True, align="center")
    level_mark(sh, v.X(s0 + 0.10), v.Y(SSL0), lv(SSL0) + " μπετό", 7.0, RED); level_mark(sh, v.X(s0 + 0.10), v.Y(FFL0), lv(FFL0) + " τελικό", 6.6, FIN)
    level_mark(sh, v.X(sN + 0.38), v.Y(SSL1), lv(SSL1) + " μπετό", 7.0, RED); level_mark(sh, v.X(sN + 0.38), v.Y(FFL1), lv(FFL1) + " τελικό", 6.6, FIN)
    v.text(sN + 0.50, (SSL1 + bot_land) / 2, "Π6  h=15", size=7.0, bold=True, dy=2.4)
    # ρίχτια μπετού: πρώτο / ενδιάμεσα / τελευταίο
    r1 = SSL[1] - SSL0; rN = SSL1 - SSL[N - 1]
    for (za, zb, sx, txt) in ((SSL0, SSL[1], SPOS[1], cm(r1)), (SSL[N - 1], SSL1, SPOS[N], cm(rN))):      # 1ο και τελευταίο ρίχτι μπετού: η τιμή μέσα στη βαθμίδα
        xo = v.X(sx) + 5.5; sh.oline(xo, v.Y(za), xo, v.Y(zb), 0.4, RED); sh.tick(xo, v.Y(za), RED); sh.tick(xo, v.Y(zb), RED)
        sh.otext(xo + 3.5, (v.Y(za) + v.Y(zb)) / 2 + 2.4, txt, size=6.6, bold=True, color=RED)
    # αλυσίδα πατημάτων στη γραμμή ανάβασης
    xs = [SPOS[k] for k in range(1, N + 1)]
    v.hdim(xs, z0, off=6, vals=[cm(GOING[k]) for k in range(1, N)], size=6.6, side=1); v.hdim([xs[0], xs[-1]], z0, off=25, vals=[mt(xs[-1] - xs[0]) + " m στη γραμμή ανάβασης"], side=1)
    for x in xs: sh.oline(v.X(x), v.Y(z0) + 8, v.X(x), v.Y(SSL0) + 3, 0.18, GRAY, "[1 2] 0")
    # ύψος ορόφου
    v.vdim([FFL0, FFL1], send, off=20, vals=["%d × %s = %s m (τελικό)" % (N, cm(RISE, 2), mt(FFL1 - FFL0))], side=1, color=FIN)
    v.vdim([SSL0, SSL1], send, off=42, vals=[mt(SSL1 - SSL0) + " m μπετό με μπετό"], side=1, color=RED)
    # πάχος πλάκας σκάλας
    k = 11; a = (SPOS[k], SSL[k - 1]); ang = math.atan2(SSL[k] - SSL[k - 2], SPOS[k + 1] - SPOS[k - 1]); b = (a[0] + H_SLAB * math.sin(ang), a[1] - H_SLAB * math.cos(ang))
    v.line(a, b, 0.5, BLACK); sh.tick(v.X(a[0]), v.Y(a[1])); sh.tick(v.X(b[0]), v.Y(b[1]))
    v.text(b[0], b[1], "Π9  h=15 (κάθετα)", size=6.8, bold=True, dx=6, dy=9)
    v.text(2.6, SSL0 - 0.15, "ΚΟΙΤΟΣΤΡΩΣΗ ΥΠΟΓΕΙΟΥ", size=6.6, color=GRAY, align="center")
    sh.flush()


def draw_step(sh):
    """τυπική ευθύγραμμη βαθμίδα 1:10"""
    g = 0.265; n = 3
    v = View(sh, 46.0, 334.0, 0.0, 0.0, 10, flip=True)
    sh.otext(14 * MM, 243 * MM, "ΤΥΠΙΚΗ ΒΑΘΜΙΔΑ (ευθύγραμμη)", size=12, bold=True); sh.otext(14 * MM + 190, 243 * MM, "κλίμακα 1:10 · cm", size=7.5, color=GRAY)
    ang = math.atan2(RISE, g); hv = H_SLAB / math.cos(ang); xl = -0.10
    top = [(xl, 0), (0, 0)] + [p for i in range(n) for p in ((i * g, (i + 1) * RISE), ((i + 1) * g, (i + 1) * RISE))]
    v.poly(top + [(n * g, n * RISE - hv), (xl, xl * math.tan(ang) - hv)], 1.1, BLACK, CONC)
    fin = [(xl, T_STEP), (0, T_STEP)] + [p for i in range(n) for p in ((i * g, T_STEP + (i + 1) * RISE), ((i + 1) * g, T_STEP + (i + 1) * RISE))]
    sh.shape.draw_polyline([pymupdf.Point(v.X(x), v.Y(y)) for x, y in fin]); sh.shape.finish(width=0.5, color=FIN, dashes="[3 1.6] 0", closePath=False)
    sh.flush()
    v.hdim([g, 2 * g], 2 * RISE + T_STEP, off=-13, vals=["πάτημα " + cm(g)], size=7.2)
    v.vdim([RISE, 2 * RISE], g, off=-24, vals=["ρίχτι " + cm(RISE, 2)], size=7.2, mask=True)
    for z in (RISE, 2 * RISE): sh.oline(v.X(g) - 27, v.Y(z), v.X(g) - 2, v.Y(z), 0.2, GRAY)
    xo = v.X(n * g) + 12; sh.oline(xo, v.Y(n * RISE), xo, v.Y(n * RISE + T_STEP), 0.4, FIN); sh.tick(xo, v.Y(n * RISE), FIN); sh.tick(xo, v.Y(n * RISE + T_STEP), FIN)
    sh.otext(xo + 5, v.Y(n * RISE + T_STEP / 2) + 2.4, "επένδυση " + cm(T_STEP) + " *", size=6.8, color=FIN)
    a0 = (2 * g, 2 * RISE); a1 = (a0[0] + H_SLAB * math.sin(ang), a0[1] - H_SLAB * math.cos(ang))
    v.line(a0, a1, 0.5); sh.tick(v.X(a0[0]), v.Y(a0[1])); sh.tick(v.X(a1[0]), v.Y(a1[1]))
    v.text(a1[0], a1[1], "πλάκα h = 15", size=7.4, bold=True, dx=6, dy=9)
    v.text(xl, 0.0, "μπετό", size=6.2, color=RED, dx=0, dy=-2.5); v.text(xl, T_STEP, "τελικό", size=6.2, color=FIN, dx=0, dy=-2.5)
    x = 152 * MM; y = 282 * MM
    for i, ln in enumerate(("* ΠΑΡΑΔΟΧΗ: επένδυση βαθμίδας 5 cm", "  (μάρμαρο 3 + κονίαμα 2).", "  Αν αλλάξει, οι στάθμες μπετού των", "  πατημάτων 1–15 μετακινούνται ισόποσα·",
                            "  οι στάθμες −3,10 και +0,30 δεν αλλάζουν.", "", "Τελικό ρίχτι παντού %s cm." % cm(RISE, 2), "Ρίχτια ΜΠΕΤΟΥ: 1ο %s · 2ο–15ο %s ·" % (cm(SSL[1] - SSL0), cm(RISE, 2)), "16ο (στο πλατύσκαλο) %s cm." % cm(SSL1 - SSL[N - 1]))):
        sh.otext(x, y + i * 9.4, ln, size=6.9, bold=(i in (0, 7, 8)))


def draw_table(sh):
    x0, y0 = 300 * MM, 266 * MM
    sh.otext(x0, y0 - 9, "ΣΤΑΘΜΕΣ ΠΑΤΗΜΑΤΩΝ", size=12, bold=True)
    cols = [0, 62, 150, 226, 302]; heads = [["πάτημα"], ["πάτημα στη γραμμή", "ανάβασης (cm)"], ["στάθμη ΜΠΕΤΟΥ", "(m)"], ["τελική στάθμη", "(m)"]]
    rh = 12.6; W = cols[-1]
    sh.orect(x0, y0, x0 + W, y0 + 22, 0.6, BLACK, (0.92, 0.92, 0.92))
    for i, h in enumerate(heads):
        for j, ln in enumerate(h): sh.otext(x0 + (cols[i] + cols[i + 1]) / 2, y0 + (9 if len(h) == 2 else 14) + j * 8.6, ln, size=6.6, bold=True, align="center", color=RED if i == 2 else FIN if i == 3 else BLACK)
    y = y0 + 22
    rows = [("0", "δάπεδο υπογείου", lv(SSL0), lv(FFL0))] + [(str(k), cm(GOING[k]) if k < N else "πλατύσκαλο Π6", lv3(SSL[k]) if k < N else lv(SSL1), lv3(FFL[k]) if k < N else lv(FFL1)) for k in range(1, N + 1)]
    for r, row in enumerate(rows):
        if r % 2 == 1: sh.orect(x0, y, x0 + W, y + rh, 0, (1, 1, 1), (0.965, 0.965, 0.965))
        for i, s in enumerate(row):
            sh.otext(x0 + (cols[i] + cols[i + 1]) / 2, y + rh - 3.6, s, size=7.4 if i != 1 else 6.8, bold=(i in (0, 2)), align="center", color=RED if i == 2 else FIN if i == 3 else BLACK)
        y += rh
    sh.orect(x0, y0, x0 + W, y, 0.6, BLACK)
    for c in cols[1:-1]: sh.oline(x0 + c, y0, x0 + c, y, 0.3)
    sh.oline(x0, y0 + 22, x0 + W, y0 + 22, 0.6)
    xr = x0 + W + 9 * MM; y = y0 + 8
    sh.otext(xr, y, "ΣΤΟΙΧΕΙΑ ΣΚΑΛΑΣ", size=9, bold=True); y += 13
    for ln, b in (("%d ρίχτια · τελικό ρίχτι %s cm" % (N, cm(RISE, 2)), True),
                  ("τελικά δάπεδα %s (υπόγειο) → %s (ισόγειο) = %s m" % (lv(FFL0), lv(FFL1), mt(FFL1 - FFL0)), False),
                  ("μπετό %s (κοιτόστρωση) → %s (Π6) = %s m" % (lv(SSL0), lv(SSL1), mt(SSL1 - SSL0)), False),
                  ("πάτημα στη γραμμή ανάβασης 26,5 cm", False),
                  ("πλάτος κλάδου 1,20 m · φανάρι 1,00 × 0,10 m", False),
                  ("πλάκα σκάλας Π9 h=15 · πλατύσκαλο Π6 h=15", False),
                  ("", False),
                  ("Γεωμετρία / πάχη: Σ2_ΕΦ (μελετητής).", False),
                  ("Ρίχτια / στάθμες: A-10-B, Α-30-ΑΑ R01 (αρχιτέκτονας).", False),
                  ("Οπλισμοί ΜΟΝΟ από το σχέδιο του μελετητή.", True)):
        sh.otext(xr, y, ln, size=7.0, bold=b); y += 9.8


def title(sh):
    PW, PH = 594 * MM, 420 * MM; m = 10 * MM; fr = 8 * MM
    sh.orect(fr, fr, PW - fr, PH - fr, 0.6)
    TH = 11 * MM; x0, x1, y1 = m, PW - m, PH - m; y0 = y1 - TH; yc = (y0 + y1) / 2
    sh.orect(x0, y0, x1, y1, 0.9)
    def cap(x, s_): sh.otext(x, y0 + 8.2, s_, size=5.6, color=GRAY)
    def big(x, s_, size): sh.otext(x, y1 - 6.4, s_, size=size, bold=True); return x + FONT_B.text_length(s_, fontsize=size)
    def sep(x): sh.oline(x, y0, x, y1, 0.4); return x + 3.2 * MM
    x = x0 + 3.0 * MM
    sh.otext(x, yc + 20 * 0.36, "Σ2α", size=20, bold=True); x = sep(x + FONT_B.text_length("Σ2α", fontsize=20) + 3.2 * MM)
    cap(x, "ΞΥΛΟΤΥΠΟΣ ΕΡΓΟΤΑΞΙΟΥ – ΛΕΠΤΟΜΕΡΕΙΑ"); x = sep(big(x, "ΣΚΑΛΑ ΥΠΟΓΕΙΟΥ → ΙΣΟΓΕΙΟΥ", 12.5) + 3.2 * MM)
    cap(x, "ΣΤΑΘΜΕΣ ΜΠΕΤΟΥ"); x = sep(big(x, "%s → %s" % (lv(SSL0), lv(SSL1)), 12.5) + 3.2 * MM)
    cap(x, "ΚΛΙΜΑΚΑ"); x = sep(big(x, "1:20 · 1:10", 12.5) + 3.2 * MM)
    cap(x, "ΕΡΓΟ"); big(x, "ΚΩΝΣΤΑΝΤΙΝΟΥΠΟΛΕΩΣ 12 & ΑΓ. ΒΑΡΒΑΡΑΣ, ΑΡΓΥΡΟΥΠΟΛΗ", 10.5)
    sh.otext(x1 - 2.6 * MM, y1 - 6.4, "%s · %s" % (REV, DATE), size=6.4, align="right", color=GRAY)
    sh.otext(x1 - 2.6 * MM, y0 + 8.2, "Α2 – εκτύπωση 100 %", size=5.6, align="right", color=GRAY)


def info_a3(sh, x, y0, y1, scale_txt):
    """στενή στήλη στοιχείων δεξιά (Α3): τίτλος, κλίμακα, υπόμνημα χρωμάτων, στάθμες, έργο."""
    sh.orect(x, y0, x + 40 * MM, y1, 0.9); xx = x + 2.4 * MM; y = y0 + 11 * MM
    sh.otext(xx, y, CFG["sheet"], size=26, bold=True); y += 8 * MM
    for ln in ("ΣΚΑΛΑ " + CFG["lo"], "→ " + CFG["hi"]): sh.otext(xx, y, ln, size=9.6, bold=True); y += 4.4 * MM
    sh.otext(xx, y + 1, "ΚΑΤΟΨΗ ΞΥΛΟΤΥΠΟΥ", size=7.4); y += 8 * MM
    sh.otext(xx, y, "ΚΛΙΜΑΚΑ", size=5.8, color=GRAY); y += 5.2 * MM; sh.otext(xx, y, scale_txt, size=13, bold=True); y += 3.6 * MM
    sh.otext(xx, y, "%s – εκτύπωση 100 %%" % PAPER.replace("A", "Α"), size=5.8, color=GRAY); y += 3.2 * MM
    k = 1000.0 / float(scale_txt.split(":")[1].replace(",", ".")) * MM * GB        # γραφική κλίμακα 0,40 m (Α2: 0,30 m – χωρά στη στήλη)
    yb = y + 2.2 * MM; sh.oline(xx, yb, xx + k, yb, 0.8)
    for i in range(0, 5): sh.oline(xx + k * i / 4, yb, xx + k * i / 4, yb - (5 if i in (0, 4) else 2.8), 0.4)
    sh.otext(xx, yb + 7.2, "0", size=5.6); sh.otext(xx + k / 2, yb + 7.2, "%d" % (GB * 50), size=5.6, align="center"); sh.otext(xx + k, yb + 7.2, "%d cm" % (GB * 100), size=5.6, align="right")
    y = yb + 9 * MM; sh.oline(x, y - 4 * MM, x + 40 * MM, y - 4 * MM, 0.4)
    def blk(head, lines, color=BLACK):
        nonlocal y
        if not SHOW_NOTES and not head.startswith(('ΜΕΣΑ ΣΤΟ ΦΑΝΑΡΙ', 'ΚΟΚΚΙΝΟ', 'ΚΑΦΕ', 'ΜΠΛΕ')):
            return
        sh.otext(xx, y, head, size=7.0, bold=True, color=color); y += 3.5 * MM
        for ln in lines: sh.otext(xx, y, ln, size=6.5); y += 3.2 * MM
        y += 2.0 * MM
    if TYP:
        blk("ΑΛΛΑΓΗ: %d ΡΙΧΤΙΑ" % N, ("αντί %d της μελέτης (%s cm)" % (N_DESIGN, cm((FFL1_STUDY - FFL_STUDY) / N_DESIGN, 1)), "ρίχτι %s · πάτημα %s παντού" % (cm(RISE, 2), cm(G)), "1,20 ΠΑΝΤΟΥ (και από την Κ3)", "ίδια χάραξη με το Σ3β", "ΜΕ ΕΓΚΡΙΣΗ ΜΕΛΕΤΗΤΩΝ"), RED)
        blk("%s (κάτω)" % CFG["lo"].replace("ΟΡΟΦΟΥ", "ΟΡΟΦΟΣ"), ("ΤΕΛΙΚΟ %s · ΜΠΕΤΟ %s" % (lv(FFL0), lv(SSL0)), "γέμισμα %s cm (μελέτη %s)" % (cm(FFL0 - SSL0, 0), lv(FFL_STUDY))))
        blk("%s (πάνω)" % CFG["hi"].replace("ΟΡΟΦΟΥ", "ΟΡΟΦΟΣ"), ("ΤΕΛΙΚΟ %s · ΜΠΕΤΟ %s" % (lv(FFL1), lv(SSL1)), "γέμισμα %s cm (μελέτη %s)" % (cm(FFL1 - SSL1, 0), lv(FFL1_STUDY))))
        blk("ΠΛΑΤΥΣΚΑΛΑ", ("κάτω: %s ως τον τοίχο" % mt(X1 - WALL_X), "(1ο ρίχτι %s cm έξω από την" % cm(XL - X1, 1), "ακμή της πλάκας 10,90)", "πάνω: %s από την Κ3" % mt(XTOP - 9.70)))
    else:
        blk("ΑΛΛΑΓΗ: %d ΡΙΧΤΙΑ" % N, ("αντί %d της μελέτης (%s cm)" % (N_DESIGN, cm((FFL1 - FFL_STUDY) / N_DESIGN, 1)), "ρίχτι %s · ΠΑΤΗΜΑ %s ΠΑΝΤΟΥ" % (cm(RISE, 2), cm(G)), "1,20 ΠΑΝΤΟΥ (και από την Κ3)", "ΜΕ ΕΓΚΡΙΣΗ ΜΕΛΕΤΗΤΩΝ"), RED)
        blk("ΧΩΛ ΙΣΟΓΕΙΟΥ", ("ΤΕΛΙΚΟ %s · ΜΠΕΤΟ %s" % (lv(FFL0), lv(SSL0)), "γέμισμα %s cm · ίδια στο Σ2α" % cm(FFL0 - SSL0, 0), "(μελέτη: τελικό %s · μπετό" % lv(FFL_STUDY), "%s) → χωλ %s cm ψηλότερα:" % (lv(SSL0_STUDY), cm(FFL0 - FFL_STUDY, 0)), "έξω 7 σκαλιά × %s (μελέτη 5)" % cm((FFL0 + 0.45) / 7, 0)), RED)
        blk("Α΄ ΟΡΟΦΟΣ", ("ΤΕΛΙΚΟ %s · ΜΠΕΤΟ %s" % (lv(FFL1), lv(SSL1)), "γέμισμα %s cm (μελέτη %s)" % (cm(FFL1 - SSL1, 0), lv(FFL1_STUDY))))
        blk("ΠΛΑΤΥΣΚΑΛΑ", ("ισόγειο: %s ως τον τοίχο" % mt(XL - WALL_X), "Α΄: %s ως τον τοίχο" % mt(XTOP - WALL1_X)))
    blk("ΦΑΝΑΡΙ %s × %s" % (mt(WX - XL), mt(W1 - W0)), ("όπως η μελέτη · κλάδοι 1,20", "στη στροφή %s" % mt(XE - WX)))
    blk("ΜΕΣΑ ΣΤΟ ΦΑΝΑΡΙ", ("πλάτος κάθε σκαλιού", "στο φανάρι, σε cm"))
    blk("ΚΟΚΚΙΝΟ", ("στάθμη ΜΠΕΤΟΥ πατήματος", "(τελικό − %s cm:" % cm(T_STEP), "μάρμαρο 3 + λάσπη 2)"), RED)
    blk("ΚΑΦΕ (σε παρένθεση)", ("ΤΕΛΙΚΗ στάθμη πατήματος",), FIN)
    blk("ΜΠΛΕ", ("γραμμή ανάβασης, 60 cm από", "το φανάρι · πάτημα %s cm" % cm(G), "ΙΔΙΟ σε όλα τα σκαλοπάτια"), BLUE)
    blk("ΡΙΧΤΙΑ", ("%d × %s cm (τελικό)" % (N, cm(RISE, 2)), "μπετό: 1ο %s · 2ο–%dο %s" % (cm(SSL[1] - SSL0), N - 1, cm(RISE, 2)), "%dο %s cm" % (N, cm(SSL1 - SSL[N - 1]))))
    y = y1 - 18.5 * MM; sh.oline(x, y - 4.2 * MM, x + 40 * MM, y - 4.2 * MM, 0.4)
    for ln in ("ΚΩΝΣΤΑΝΤΙΝΟΥΠΟΛΕΩΣ 12", "& ΑΓ. ΒΑΡΒΑΡΑΣ", "ΑΡΓΥΡΟΥΠΟΛΗ"): sh.otext(xx, y, ln, size=6.6, bold=True); y += 3.3 * MM
    sh.otext(xx, y + 1.2 * MM, "Βάση: " + CFG["base"], size=5.4, color=GRAY); sh.otext(xx, y + 4.2 * MM, "%s · %s" % (REV, DATE), size=5.8, color=GRAY)


def main():
    """Α3: ΜΙΑ μεγάλη κάτοψη (η κάτοψη 1:20 μεγεθύνεται διανυσματικά ώστε να γεμίζει το φύλλο) + στενή στήλη στοιχείων."""
    tmp = lib.Sheet({"region": (0, 0, 0, 0)}, [], scale=20, page_w=594, page_h=420, sx0=0, sy0=0)
    draw_plan(tmp, big=True); tmp.flush()
    bb = pymupdf.Rect()
    for d in tmp.page.get_drawings(): bb |= d["rect"]
    for r, _ in tmp.texts_out: bb |= r
    bb = bb + (-2, -2, 2, 2)
    PW, PH = PGW * MM, PGH * MM; m = (7 if PAPER == "A2" else 8) * MM; col = 40 * MM; gap = 3 * MM
    aw, ah = PW - 2 * m - col - gap, PH - 2 * m
    f = min(aw / bb.width, ah / bb.height)
    for sc in ((5, 7.5, 8, 8.5, 9, 10, 12.5, 15, 20) if PAPER == "A2" else (10, 12.5, 15, 20)):                                                       # η μεγαλύτερη «στρογγυλή» κλίμακα που χωράει
        if 20.0 / sc <= f + 1e-6: f = 20.0 / sc; break
    scale_txt = "1:" + ("%g" % sc).replace(".", ",")
    sh = lib.Sheet({"region": (0, 0, 0, 0)}, [], scale=sc, page_w=PGW, page_h=PGH, sx0=0, sy0=0)
    w, h = bb.width * f, bb.height * f; x0 = m + (aw - w) / 2; y0 = m + (ah - h) / 2
    src = pymupdf.open("pdf", tmp.doc.tobytes())
    sh.page.show_pdf_page(pymupdf.Rect(x0, y0, x0 + w, y0 + h), src, 0, clip=bb)
    sh.shape = sh.page.new_shape()
    sh.orect(m - 2 * MM, m - 2 * MM, PW - m + 2 * MM, PH - m + 2 * MM, 0.6)
    info_a3(sh, PW - m - col, m, PH - m, scale_txt); sh.flush()
    os.makedirs(OUT, exist_ok=True)
    for d_ in (OUT,):
        for fn in os.listdir(d_):
            if fn.startswith(CFG["sheet"] + "_") and fn != NAME and REV in fn: os.remove(os.path.join(d_, fn))
    path = os.path.join(OUT, NAME)
    sh.doc.set_metadata(dict(title="%s – Σκάλα %s → %s, κάτοψη" % (CFG["sheet"], CFG["lo"].lower(), CFG["hi"].lower()), author="ARKAD Ι.Κ.Ε."))
    sh.doc.save(path, garbage=4, deflate=True)
    print("->", NAME, "· κλίμακα", scale_txt, "· κάτοψη %.0f × %.0f mm σε %.0f × %.0f" % (w / MM, h / MM, aw / MM, ah / MM))
    print("πάτημα στη γραμμή ανάβασης (cm):", " ".join("%d:%.1f" % (k, GOING[k] * 100) for k in range(NL + 1, N)), "· σύνολο %.3f" % (SPOS[N] - SPOS[NL + 1]), "")
    print("στάθμες μπετού:", " ".join("%d:%+.3f" % (k, SSL[k]) for k in range(1, N + 1)), "· ρίχτι %.4f" % RISE)
    print("πλάτος στο φανάρι (cm):", " ".join("%d:%s" % (k, cm(INNER[k])) for k in range(NL + 1, N)), "· σύνολο %s" % cm(sum(INNER.values())))
    if len(sys.argv) > 1: pymupdf.open(path)[0].get_pixmap(dpi=int(sys.argv[2]) if len(sys.argv) > 2 else 110).save(sys.argv[1])


if __name__ == "__main__":
    main()
