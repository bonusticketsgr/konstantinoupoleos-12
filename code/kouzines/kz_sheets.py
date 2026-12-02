"""Φύλλο «Η ΚΟΥΖΙΝΑ ΩΣ ΧΩΡΟΣ»: κάτοψη + όψεις των πλευρών, A3 οριζόντιο, ένα φύλλο ανά κουζίνα.

Κάτοψη: το σχέδιο τοιχοποιιών του ορόφου (sheet_t01.draw_plan) κομμένο στην κουζίνα, με τα γύρω ξεθωριασμένα.
Όψεις: από τη μηχανή kz_engine (ό,τι φαίνεται κοιτώντας κάθε πλευρά) – παρειές με το υλικό τους, κουφώματα με ποδιά /
πρέκι, ψευδοροφή, πλάκα και δοκοί πάνω της, η ενδεικτική διάταξη διακεκομμένη, πρίζες και σημείο αποχέτευσης.
Στα φύλλα μόνο σχέδιο, διαστάσεις, υπόμνημα και πίνακας στοιχείων (κανόνας 24/11: όχι σημειώσεις).
"""
import math
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen.canvas import FILL_EVEN_ODD
from shapely.geometry import box as sbox
from shapely.ops import unary_union

import kz_model as KM
from kz_engine import Scene, VIEWS
from lt_draw import V2, fm, marker
from draw import View, PAGE_W, PAGE_H, DARK, GREY, DIMC, frame_and_title, north_arrow
import sheet_t01

C_BRICK, C_GYP, C_CONC, C_CAB = (0.975, 0.945, 0.915), (0.94, 0.955, 0.975), (0.80, 0.80, 0.83), (0.94, 0.90, 0.82)
C_GLASS, P_WALL, P_CONC, C_SLAB = (0.84, 0.92, 0.97), (0.56, 0.56, 0.60), (0.34, 0.34, 0.38), (0.74, 0.74, 0.77)
LAY, RED, SOCK, ALU = (0.25, 0.42, 0.68), (0.78, 0.13, 0.10), (0.85, 0.40, 0.02), (0.30, 0.33, 0.40)
BRICKS = ("T1", "T4", "T4A", "T5", "T10")
LOOK = {"N": "βόρεια", "S": "νότια", "E": "ανατολικά", "W": "δυτικά"}
# R01 (Γιάννης 02/12 «δείξε μου ποια είναι κάθε όψη πάνω στην κάτοψη»): κάθε όψη έχει το χρώμα της – στην κάτοψη χρωματιστή γραμμή
# κατά μήκος των παρειών που δείχνει + ετικέτα «ΟΨΗ Α» + βέλος θέασης· στην όψη ίδιο χρώμα στο σήμα του τίτλου και στη λωρίδα του δαπέδου
ECOL = {"Α": (0.00, 0.47, 0.55), "Β": (0.74, 0.13, 0.46), "Γ": (0.17, 0.52, 0.15), "Δ": (0.43, 0.29, 0.80)}


def badge(c, X, Y, letter, col, r=7.0, ang=None):
    """Χρωματιστό σήμα όψης (κύκλος με το γράμμα)· με ang και βέλος προς την κατεύθυνση θέασης."""
    c.setFillColorRGB(*col); c.setStrokeColorRGB(*col); c.setLineWidth(0.6)
    if ang is not None:
        t = math.radians(ang)
        tip = (X + (r + 7.0) * math.cos(t), Y + (r + 7.0) * math.sin(t))
        b1 = (X + r * 0.98 * math.cos(t + 0.80), Y + r * 0.98 * math.sin(t + 0.80))
        b2 = (X + r * 0.98 * math.cos(t - 0.80), Y + r * 0.98 * math.sin(t - 0.80))
        pth = c.beginPath(); pth.moveTo(*tip); pth.lineTo(*b1); pth.lineTo(*b2); pth.close()
        c.drawPath(pth, stroke=0, fill=1)
    c.circle(X, Y, r, stroke=0, fill=1)
    c.setFillColorRGB(1, 1, 1); c.setFont("Inter-Bold", r * 1.2); c.drawCentredString(X, Y - r * 0.42, letter)


def view_runs(K, E, off=0.07):
    """Η «γραμμή όψης» στην κάτοψη: για κάθε τμήμα που φαίνεται (u0, u1, βάθος − off, είδος) – 7 cm μπροστά από την παρειά."""
    segs = elev_data(K, E)["segs"]; out = []
    for i, sg in enumerate(segs):
        if sg.kind == "cut":
            continue
        if sg.kind == "open":
            prev = [q for q in segs[:i] if q.kind == "face"]; nxt = [q for q in segs[i + 1:] if q.kind == "face"]
            d = prev[-1].depth if prev else nxt[0].depth
        else:
            d = sg.depth
        out.append((sg.u0, sg.u1, d - off, sg.kind))
    return out
SLAB_T = 0.10          # η πλάκα οροφής σχεδιάζεται ως λωρίδα 10 cm (το πάχος της δεν ενδιαφέρει την κουζίνα)


def f2(v):
    return ("%.2f" % (v + 1e-9)).replace(".", ",")


def labs(pts):
    pts = sorted(pts)
    return [f2(b - a) for a, b in zip(pts[:-1], pts[1:])]
LININGS = ("T3", "T3M", "T9", "T3A")


def sw(s, font, size):
    return pdfmetrics.stringWidth(s, font, size)


class Placer:
    """Ορθογώνια (pt σελίδας) όσων κειμένων / συμβόλων έχουν μπει – για να μην πέφτει το ένα πάνω στο άλλο."""
    def __init__(self):
        self.r = []

    def rect(self, X, Y, s, font, size, anchor="c", rot=0):
        w = sw(s, font, size); h = size + 1.6
        if rot:
            return (X - h / 2, Y - w / 2, X + h / 2, Y + w / 2)
        x0 = {"c": X - w / 2, "l": X, "r": X - w}[anchor]
        return (x0, Y - h / 2, x0 + w, Y + h / 2)

    def free(self, r, m=1.2):
        return all(not (r[0] < q[2] + m and r[2] > q[0] - m and r[1] < q[3] + m and r[3] > q[1] - m) for q in self.r)

    def add(self, r):
        self.r.append(r)


def material(K, s):
    """(κατηγορία, κείμενο) της παρειάς ενός στερεού."""
    if s.kind == "col":
        return "conc", "σκυρόδεμα"
    if s.kind == "cab":
        return "cab", ""
    if s.kind == "win":
        return "brick", ""
    t = K["W"].TYPES[s.type]; cm = t["thick"] * 100
    cm = ("%d" % round(cm)) if abs(cm - round(cm)) < 0.05 else ("%.1f" % cm).replace(".", ",")
    if s.type in BRICKS:
        return "brick", "τούβλο %s" % cm
    if s.type in LININGS:
        return "gyp", "γυψοσανίδα σε σκελετό"
    mdf = " · MDF" if s.id in getattr(K["W"], "KITCHEN_SIDES", {}) else ""
    return "gyp", "γυψοσανίδα %s%s" % (cm, mdf)


FILLS = {"brick": C_BRICK, "gyp": C_GYP, "conc": C_CONC, "cab": C_CAB}


def scene(K):
    if "_scene" not in K:
        K["_scene"] = Scene(K["W"], K["wins"], K["cols"])
    return K["_scene"]


def elev_data(K, E):
    """Τμήματα της όψης + προφίλ οροφής / πλάκας ανά cm κατά μήκος της."""
    if "_d" in E.get("_cache", {}).get(K["key"], {}):
        return E["_cache"][K["key"]]["_d"]
    V = VIEWS[E["view"]]; u0, u1 = E["u"]; at = E["at"]
    segs = [s for s in scene(K).cast(E["view"], at, u0, u1, ignore=E.get("ignore", ()))]
    clean = []
    for s in segs:                                   # ψίχουλα < 4 mm (στρογγυλέματα του μοντέλου) απορροφώνται από τον γείτονα
        if s.u1 - s.u0 < 0.004 and clean:
            clean[-1].u1 = s.u1
        elif s.u1 - s.u0 < 0.004:
            continue
        else:
            if clean and clean[-1].u1 < s.u0:
                s.u0 = clean[-1].u1
            clean.append(s)
    segs = clean
    n = max(1, int(round((u1 - u0) / 0.01)))
    vals = []
    for i in range(n):
        ua = u0 + (u1 - u0) * i / n; ub = u0 + (u1 - u0) * (i + 1) / n; um = (ua + ub) / 2
        k = next((j for j, s in enumerate(segs) if s.u0 - 1e-9 <= um <= s.u1 + 1e-9), len(segs) - 1)
        d = 0.0
        if K.get("ceil_mode") == "face":             # κεκλιμένη πλάκα: το ύψος μετριέται πάνω στην παρειά (για τα κομμένα άκρα: της διπλανής)
            fc = sorted((abs(j - k), j) for j, s in enumerate(segs) if s.kind == "face")
            if fc:
                d = max(segs[fc[0][1]].depth - 0.03, 0.0)
        x, y = (um, at + V["ds"] * d) if V["u"] == "x" else (at + V["ds"] * d, um)
        vals.append([ua, ub, K["ceil"](x, y)])
    first = next(v[2] for v in vals if v[2] is not None)
    last = first
    for v in vals:
        if v[2] is None:
            v[2] = last
        last = v[2]
    runs = []
    for ua, ub, val in vals:
        val = (round(val[0], 3), round(val[1], 3), round(val[1] + SLAB_T, 3))
        if runs and runs[-1][2] == val:
            runs[-1][1] = ub
        else:
            runs.append([ua, ub, val])
    d = dict(segs=segs, runs=runs)
    E.setdefault("_cache", {}).setdefault(K["key"], {})["_d"] = d
    return d


def breaks(K, E):
    """Σημεία της αλυσίδας διαστάσεων μιας όψης (u): όπου αλλάζει παρειά / υλικό / βάθος / κούφωμα."""
    segs = elev_data(K, E)["segs"]
    pts = [segs[0].u0]
    for a, b in zip(segs[:-1], segs[1:]):
        same = (a.kind == b.kind == "face" and a.solid.kind == b.solid.kind == "wall" and abs(a.depth - b.depth) < 0.004
                and material(K, a.solid)[0] == material(K, b.solid)[0])
        if not same:
            pts.append(a.u1)
    pts.append(segs[-1].u1)
    return pts


def draw_elev(c, K, E, X0, Y0, s):
    """(X0, Y0) = η θέση στο φύλλο του αριστερού άκρου της όψης στη στάθμη του τελικού δαπέδου."""
    V = VIEWS[E["view"]]; u0, u1 = E["u"]; at = E["at"]; Wd = u1 - u0
    D = elev_data(K, E); segs, runs = D["segs"], D["runs"]
    A = K["A"]; W = K["W"]
    fa = (lambda u: u1 - u) if V["flip"] else (lambda u: u - u0)
    v = V2(c, X0, Y0, s)
    PL = Placer()
    top_all = max(r[2][2] for r in runs)

    def span(ua, ub):
        a, b = fa(ua), fa(ub)
        return (a, b) if a <= b else (b, a)

    def runs_in(ua, ub):
        for ra, rb, val in runs:
            a, b = max(ra, ua), min(rb, ub)
            if b - a > 1e-6:
                yield a, b, val

    def ceil_at(u):
        for ra, rb, val in runs:
            if ra - 1e-6 <= u <= rb + 1e-6:
                return val
        return runs[-1][2]

    # ---- πλάκα οροφής (και στη σοφίτα η κεκλιμένη πλάκα)
    for ra, rb, (cl, sof, top) in runs:
        a, b = span(ra, rb)
        v.rect(a, sof, b, top, fill=C_SLAB)
    # ---- δοκοί πάνω από την ψευδοροφή: κομμένες (γεμάτες) / πιο πίσω (διακεκομμένες)
    ax = 0 if V["u"] == "x" else 1
    beam_labels = []
    for bm in getattr(A, "BEAMS", []) if not K.get("exposed") else []:
        name, sec, bx0, by0, bx1, by1 = bm[:6]
        lo, hi = (bx0, bx1) if ax == 0 else (by0, by1)
        dl, dh = (by0, by1) if ax == 0 else (bx0, bx1)
        ua, ub = max(lo, u0), min(hi, u1)
        if ub - ua < 0.02:
            continue
        cut = dl < at < dh
        ahead = (dh <= at and at - dh < 3.2) if V["ds"] < 0 else (dl >= at and dl - at < 3.2)
        if not (cut or ahead):
            continue
        bs = A.beam_soffit(sec)
        sof = ceil_at((ua + ub) / 2)[1]
        a, b = span(ua, ub)
        if cut:
            v.rect(a, bs, b, sof, fill=C_SLAB, stroke=DARK, lw=0.5)
        else:
            v.rect(a, bs, b, sof, stroke=GREY, lw=0.4, dash=[2.2, 1.6])
        if (b - a) * s > sw(name + " " + sec, "Inter", 4.4) + 6:
            bl = "%s %s" % (name, sec); am = (a + b) / 2
            for am in (a + (b - a) * 0.80, a + (b - a) * 0.20, (a + b) / 2, a + (b - a) * 0.64, a + (b - a) * 0.36):
                r = PL.rect(*v.p(am, (bs + sof) / 2), bl, "Inter", 4.4)
                if PL.free(r, 3):
                    break
            PL.add(r)
            beam_labels.append((am, (bs + sof) / 2, bl, cut))
    # ---- παρειές
    def behind(i):
        """Πόσο πιο πίσω είναι η παρειά i από τη διπλανή της (τη βαθύτερη από όσες είναι πιο μπροστά)."""
        sg = segs[i]; c_ = []
        for step in (-1, 1):
            j = i + step
            while 0 <= j < len(segs) and segs[j].kind == "face" and abs(segs[j].depth - sg.depth) < 0.004:
                j += step
            if 0 <= j < len(segs) and segs[j].kind == "face" and segs[j].depth < sg.depth - 0.03:
                c_.append(segs[j].depth)
        return (sg.depth - max(c_)) if c_ else 0.0
    for sg in segs:
        if sg.kind == "open":
            continue
        for ra, rb, (cl, sof, top) in runs_in(sg.u0, sg.u1):
            a, b = span(ra, rb)
            if sg.kind == "cut":
                if sg.solid.kind == "win":
                    sl, hd = sg.solid.info.get("sill", 0.0), sg.solid.info.get("head", cl)
                    if sl > 0:
                        v.rect(a, 0, b, sl, fill=P_WALL)
                    v.rect(a, hd, b, sof, fill=P_WALL)
                else:
                    v.rect(a, 0, b, sof, fill=P_CONC if sg.solid.kind == "col" else P_WALL)
            else:
                v.rect(a, 0, b, cl, fill=FILLS[material(K, sg.solid)[0]])
    for sg in segs:                                   # κομμένα κουφώματα στα άκρα: κάσα + τζάμι
        if sg.kind == "cut" and sg.solid.kind == "win":
            a, b = span(sg.u0, sg.u1); sl, hd = sg.solid.info.get("sill", 0.0), sg.solid.info.get("head", 2.4)
            v.rect(a, sl, b, hd, fill=(1, 1, 1), stroke=ALU, lw=0.5)
            v.line((a + b) / 2, sl + 0.03, (a + b) / 2, hd - 0.03, color=(0.25, 0.50, 0.80), lw=0.8)
    # ---- κουφώματα σε όψη
    wins_here = []
    for sg in segs:
        if sg.kind == "face" and sg.solid.kind == "win":
            info = sg.solid.info; cl = ceil_at((sg.u0 + sg.u1) / 2)[0]
            sl, hd = info.get("sill", 0.0), info.get("head", cl)
            a, b = span(sg.u0, sg.u1)
            wins_here.append((a, b, sl, hd, info, behind(segs.index(sg))))
            v.rect(a, sl, b, hd, fill=(1, 1, 1), stroke=DARK, lw=0.9)
            parts = info.get("parts") or ([("S", (b - a) / 2), ("S", (b - a) / 2)] if (b - a) >= 1.2 else [("C", b - a)])
            if V["flip"]:
                parts = parts[::-1]
            q = a
            for kind, L in parts:
                f = 0.045
                v.rect(q + f, sl + f, q + L - f, hd - f, fill=C_GLASS, stroke=ALU, lw=0.5)
                if kind == "D":
                    v.text(q + L / 2, sl + 0.55, "θύρα", size=4.6, color=ALU)
                elif kind == "F":
                    v.text(q + L / 2, sl + 0.55, "σταθερό", size=4.6, color=ALU)
                q += L
    # ---- γραμμές: όρια παρειών, δάπεδο, ψευδοροφή
    for a_, b_ in zip(segs[:-1], segs[1:]):
        if a_.kind == "cut" or b_.kind == "cut":
            continue
        cl = min(ceil_at(a_.u1 - 0.005)[0], ceil_at(a_.u1 + 0.005)[0]) if a_.kind != "open" and b_.kind != "open" else ceil_at(a_.u1)[0]
        step = (a_.kind == "face" and b_.kind == "face" and abs(a_.depth - b_.depth) > 0.004) or "open" in (a_.kind, b_.kind)
        v.line(fa(a_.u1), 0, fa(a_.u1), cl, color=DARK, lw=0.85 if step else 0.3)
    v.rect(0, -0.055, Wd, 0, fill=ECOL[E["L"]])
    v.line(0, 0, Wd, 0, color=DARK, lw=1.3)
    prev = None
    for ra, rb, (cl, sof, top) in runs:
        a, b = span(ra, rb)
        v.line(a, cl, b, cl, color=DARK, lw=1.1)
        if prev is not None and abs(prev - cl) > 1e-4:
            xa = fa(ra)
            v.line(xa, prev, xa, cl, color=DARK, lw=1.1)
        prev = cl
        v.line(a, top, b, top, color=DARK, lw=0.5)
    for sg in segs:
        if sg.kind == "cut":
            a, b = span(sg.u0, sg.u1); sof = ceil_at((sg.u0 + sg.u1) / 2)[1]
            v.rect(a, 0, b, sof, stroke=DARK, lw=0.7)
    for am, bz, bl, cut in beam_labels:               # ονόματα δοκών – μετά τις παρειές, για να μην τα σκεπάζει τίποτα
        if bz > ceil_at(u1 - am if V["flip"] else u0 + am)[0] + 0.03:
            v.text(am, bz, bl, size=4.4, color=GREY, bg=(1, 1, 1) if not cut else None)
    # ---- ενδεικτική διάταξη (διακεκομμένη): ό,τι είναι μπροστά από τη γραμμή τομής ή τη διασχίζει
    items = []
    for it in K["layout"]:
        x0, y0, x1, y1 = it["r"]
        lo, hi = (x0, x1) if ax == 0 else (y0, y1)
        dl, dh = (y0, y1) if ax == 0 else (x0, x1)
        dd = sorted((V["ds"] * (dl - at), V["ds"] * (dh - at)))
        ua, ub = max(lo, u0), min(hi, u1)
        if dd[1] < 0.02 or ub - ua < 0.02:
            continue
        cl = ceil_at((ua + ub) / 2)[0]
        a, b = span(ua, ub)
        z1 = cl if it["z1"] is None else it["z1"]
        frontal = it["axis"] == V["u"] or it["kind"] == "tall"
        if it["kind"] in ("hob", "sink", "appl") and not frontal:
            continue
        items.append((max(dd[0], 0.0), dd[1], a, b, it["z0"], z1, it, frontal))
    items.sort(key=lambda q: q[0])
    kept = []
    for q in items:
        d0, d1_, a, b, z0, z1, it, frontal = q
        if it["kind"] in ("rect", "upper") and any(k[2] - 1e-3 <= a and b <= k[3] + 1e-3 and k[4] - 1e-3 <= z0 and z1 <= k[5] + 1e-3 and k[6]["kind"] in ("rect", "upper", "tall")
                                                    for k in kept):
            continue
        kept.append(q)
    lay_labels = []
    for d0, d1_, a, b, z0, z1, it, frontal in sorted(kept, key=lambda q: -q[0]):
        if it["kind"] in ("rect", "upper", "tall"):
            v.rect(a, z0, b, z1, stroke=LAY, lw=0.7, dash=[3.2, 2.0])
            if it["kind"] == "rect":
                v.line(a, z1 - 0.04, b, z1 - 0.04, color=LAY, lw=0.35, dash=[1.5, 1.5])
            if it["kind"] == "tall":
                lay_labels.append(((a + b) / 2, 1.20, it["lab"]))
        elif it["kind"] == "hob":
            v.rect(a + 0.03, z1 - 0.012, b - 0.03, z1 + 0.012, fill=LAY)
            lay_labels.append(((a + b) / 2, 0.62, it["lab"]))
        elif it["kind"] == "sink":
            v.rect(a + 0.08, z1 - 0.20, b - 0.08, z1, stroke=LAY, lw=0.45, dash=[2, 1.4])
            v.line((a + b) / 2, z1, (a + b) / 2, z1 + 0.22, color=LAY, lw=0.6)
            lay_labels.append(((a + b) / 2, 0.50, it["lab"]))
        elif it["kind"] == "appl":
            v.rect(a + 0.01, 0.10, b - 0.01, z1 - 0.04, stroke=LAY, lw=0.45, dash=[2, 1.4])
            lay_labels.append(((a + b) / 2, 0.40, it["lab"]))
    # ---- πρίζες (πρόβλεψη των ηλεκτρολογικών) πάνω στις παρειές που φαίνονται
    side_of = {"N": "S", "E": "W", "S": "N", "W": "E"}[E["view"]]
    drawn = []
    for sk in K.get("sockets", []):
        name, x, y, side, n, kind, h = sk[:7]
        if side != side_of:
            continue
        u = x if ax == 0 else y; dep = V["ds"] * ((y if ax == 0 else x) - at)
        sg = next((q for q in segs if q.u0 <= u <= q.u1), None)
        if not sg or sg.kind != "face" or abs(sg.depth - dep) > 0.10:
            continue
        a = fa(u); drawn.append(name)
        for k in range(n):
            aa = a + (k - (n - 1) / 2) * 0.085
            v.rrect(aa - 0.036, h - 0.036, aa + 0.036, h + 0.036, 0.008, fill=(1.0, 0.93, 0.82), stroke=SOCK, lw=0.6)
        X, Y = v.p(a, h)
        PL.add((X - n * 4.4, Y - 4.2, X + n * 4.4, Y + 4.2))
        lab = "%s +%s" % (name, fm(h))
        for dx, dy, anc in ((0, 8.2, "c"), (0, -8.2, "c"), (n * 4.6 + 2, 0, "l"), (-n * 4.6 - 2, 0, "r"), (0, 14.6, "c"), (0, -14.6, "c")):
            r = PL.rect(X + dx, Y + dy, lab, "Inter-Medium", 4.3, anc)
            if PL.free(r, 0.6):
                break
        PL.add(r)
        v.text(a, h, lab, size=4.3, font="Inter-Medium", color=SOCK, anchor=anc, dx=dx, dy=dy, bg=(1, 1, 1))
    # ---- σημείο αποχέτευσης στο δάπεδο
    for u, txt in K["drain"].get("marks", {}).get(E["L"], []):
        a = fa(u)
        v.circle(a, 0.045, 0.04, fill=(1, 1, 1), stroke=RED, lw=0.9)
        X, Y = v.p(a, 0.045)
        PL.add((X - 5, Y - 5, X + 5, Y + 5))
        anc = "l" if a < Wd * 0.6 else "r"
        dx = 6.5 if anc == "l" else -6.5
        r = PL.rect(X + dx, Y + 4.5, txt, "Inter-Medium", 4.4, anc); PL.add(r)
        v.text(a, 0.045, txt, size=4.4, font="Inter-Medium", color=RED, anchor=anc, dx=dx, dy=4.5, bg=(1, 1, 1))

    # ---- κείμενα
    def put(a, z, txt, size, font="Inter", color=DARK, rot=0, bg=(1, 1, 1), zs=None, force=False):
        for zz in ([z] + list(zs or [])):
            X, Y = v.p(a, zz)
            r = PL.rect(X, Y, txt, font, size, "c", rot)
            if PL.free(r):
                PL.add(r); v.text(a, zz, txt, size=size, font=font, color=color, rot=rot, bg=bg); return True
        if force:
            X, Y = v.p(a, z); PL.add(PL.rect(X, Y, txt, font, size, "c", rot))
            v.text(a, z, txt, size=size, font=font, color=color, rot=rot, bg=bg)
        return force

    for a, b, sl, hd, info, bk in wins_here:
        size = info.get("size") or "%s × %s" % (f2(b - a), f2(hd - sl))
        zc = (sl + hd) / 2 if hd - sl < 1.0 else sl + (hd - sl) * 0.62
        put((a + b) / 2, zc + (0.06 if hd - sl < 1.0 else 0.07), info.get("name", ""), 6.0, "Inter-SemiBold", bg=C_GLASS, force=True)
        put((a + b) / 2, zc - (0.07 if hd - sl < 1.0 else 0.08), size, 4.8, "Inter-Medium", bg=C_GLASS, force=True)
        if bk > 0.03 and sl > 0.3:
            put((a + b) / 2, sl - 0.10, "πίσω %s" % f2(bk), 4.5, "Inter-Medium", color=(0.20, 0.35, 0.60), zs=[sl - 0.24, hd + 0.10])
    for i_, sg in enumerate(segs):
        a, b = span(sg.u0, sg.u1); wpt = (b - a) * s; mid = (a + b) / 2
        cl = ceil_at((sg.u0 + sg.u1) / 2)[0]
        if sg.kind == "open":
            v.line(a, 0, b, cl, color=(0.72, 0.72, 0.75), lw=0.3, dash=[4, 3]); v.line(a, cl, b, 0, color=(0.72, 0.72, 0.75), lw=0.3, dash=[4, 3])
            put(mid, 1.70, "ΑΝΟΙΓΜΑ", 6.0, "Inter-SemiBold", force=True)
            if E.get("open"):
                put(mid, 1.58, E["open"], 4.8, "Inter", color=GREY, force=True)
            continue
        if sg.kind != "face" or sg.solid.kind == "win":
            continue
        mat, mtxt = material(K, sg.solid)
        back = behind(i_)
        btxt = ("πίσω %s" % f2(back)) if back > 0.03 else ""
        far = K.get("far_txt", {}).get(sg.solid.id, "")
        if wpt < 9:
            continue
        zs = (1.72, 2.02, 1.28, 0.62, 2.28, 0.30)
        if wpt >= max(sw(sg.solid.id, "Inter-SemiBold", 5.4), sw(mtxt, "Inter", 4.5)) + 5:
            for z in zs:
                X, Y = v.p(mid, z)
                r1 = PL.rect(X, Y, sg.solid.id, "Inter-SemiBold", 5.4); r2 = PL.rect(X, Y - 7.2, mtxt or " ", "Inter", 4.5)
                if PL.free(r1) and PL.free(r2):
                    break
            PL.add(r1); v.text(mid, z, sg.solid.id, size=5.4, font="Inter-SemiBold", bg=(1, 1, 1))
            if mtxt:
                PL.add(r2); v.text(mid, z, mtxt, size=4.5, color=GREY, dy=-7.2, bg=(1, 1, 1))
            for t_, k in ((btxt, 1), (far, 2)):
                if t_ and wpt >= sw(t_, "Inter-Medium", 4.5) + 4:
                    put(mid, z, t_, 4.5, "Inter-Medium", color=(0.20, 0.35, 0.60), zs=[z - 0.155 * k - 0.02, z + 0.14 * k, cl - 0.09 * k])
        else:
            txt = sg.solid.id + (" · " + mtxt if mtxt else "") + (" · " + btxt if btxt else "")
            if not put(mid, 1.75, txt, 4.6, "Inter-Medium", rot=90, zs=[1.45, 2.0, 1.15, 0.8]):
                put(mid, 1.75, sg.solid.id, 4.6, "Inter-Medium", rot=90, zs=[1.2, 2.1, 0.7], force=True)
    for a, z, txt in lay_labels:
        if txt:
            put(a, z, txt, 4.4, "Inter", color=LAY, bg=None, zs=[z - 0.14, z + 0.14, z - 0.28])
    # στάθμη ψευδοροφής / πλάκας μέσα στο κενό
    cl0, sof0, top0 = ceil_at((u0 + u1) / 2)
    if K.get("exposed"):
        ctxt = "ΕΜΦΑΝΗΣ ΚΕΚΛΙΜΕΝΗ ΠΛΑΚΑ – ύψος στον τοίχο %s" % f2(cl0) if Wd * s > 200 else "εμφανής πλάκα"
        v.text(Wd / 2, (sof0 + top0) / 2, ctxt, size=4.8, font="Inter-Medium", color=DARK)
    elif sof0 - cl0 > 0.12:
        ctxt = "ΨΕΥΔΟΡΟΦΗ +%s · κενό %s" % (f2(cl0), f2(sof0 - cl0))
        if Wd * s < sw(ctxt, "Inter-Medium", 4.9) + 30:
            ctxt = "ΨΕΥΔΟΡΟΦΗ +%s" % f2(cl0)
        for k_ in (0.5, 0.32, 0.68, 0.22, 0.78, 0.5):
            um = u0 + (u1 - u0) * k_; cz = ceil_at(um)
            r = PL.rect(*v.p(fa(um), (cz[0] + cz[1]) / 2), ctxt, "Inter-Medium", 4.9)
            if PL.free(r, 3) and cz[1] - cz[0] > 0.12:
                break
        PL.add(r)
        v.text(fa(um), (cz[0] + cz[1]) / 2, ctxt, size=4.9, font="Inter-Medium", color=GREY, bg=(1, 1, 1))
    # ---- διαστάσεις
    pts = sorted(set(round(fa(u), 4) for u in breaks(K, E)))
    v.chain_h(pts, 0, off=-15, size=6.0, labels=labs(pts))
    faces = [sg for sg in segs if sg.kind != "cut"]
    if faces:
        ends = sorted((fa(faces[0].u0), fa(faces[-1].u1)))
        if any(ends[0] + 1e-4 < q < ends[1] - 1e-4 for q in pts):     # συνολικό μήκος μόνο όταν η πρώτη αλυσίδα έχει ενδιάμεσα σημεία
            v.chain_h(ends, 0, off=-31, size=6.4, ext=False, labels=labs(ends))
    clL, sofL, topL = ceil_at(u0 + 0.005 if not V["flip"] else u1 - 0.005)
    clR, sofR, topR = ceil_at(u1 - 0.005 if not V["flip"] else u0 + 0.005)
    zl = [0.0, clL]
    if wins_here:
        a, b, sl, hd, info, bk = wins_here[0]
        zl = sorted(set([0.0, clL] + [q for q in (sl, hd) if 0.02 < q < clL - 0.02]))
    v.chain_v(zl, 0, off=-15, size=6.0, labels=labs(zl))
    zr = [0.0, clR] + ([sofR] if sofR - clR > 0.02 else [])
    v.chain_v(zr, Wd, off=15, size=6.0, labels=labs(zr))
    # ---- τίτλος
    X, Y = v.p(0, top_all)
    wt = sw("ΟΨΗ %s" % E["L"], "Inter-Bold", 9.5)
    sub = "%s · κοιτώντας %s · 1:%d" % (E["wall"], LOOK[E["view"]], K["den"])
    wide = wt + 24 + sw(sub, "Inter-Medium", 6.6) <= Wd * s + 34
    badge(c, X - 7, Y + (12.4 if wide else 30.4), E["L"], ECOL[E["L"]], r=7.0)
    c.setFillColorRGB(*DARK); c.setFont("Inter-Bold", 9.5); c.drawString(X + 4, Y + (9 if wide else 27), "ΟΨΗ %s" % E["L"])
    c.setFont("Inter-Medium", 6.6); c.setFillColorRGB(*GREY)
    if wide:
        c.drawString(X + 4 + wt + 6, Y + 9.6, sub)
    else:                                            # στενή όψη: ο υπότιτλος σε δύο γραμμές κάτω από τον τίτλο
        c.drawString(X - 14, Y + 17.5, E["wall"]); c.drawString(X - 14, Y + 9, "κοιτώντας %s · 1:%d" % (LOOK[E["view"]], K["den"]))
    assert abs(sum(q.u1 - q.u0 for q in segs) - Wd) < 1e-6, "όψη %s: τα τμήματα δεν καλύπτουν όλο το εύρος" % E["L"]
    return drawn


def draw_plan(c, K, X, Y, s):
    """(X, Y) = πάνω-αριστερή γωνία του αποσπάσματος της κάτοψης στο φύλλο."""
    W = K["W"]; cx0, cy0, cx1, cy1 = K["clip"]
    v = View(c, X - cx0 * s, (PAGE_H - Y) - cy0 * s, s)
    wpt, hpt = (cx1 - cx0) * s, (cy1 - cy0) * s
    c.saveState()
    p = c.beginPath(); p.rect(X, Y - hpt, wpt, hpt); c.clipPath(p, stroke=0, fill=0)
    keys = ("SITE", "ROOMS")
    saved = {k: getattr(W, k) for k in keys if hasattr(W, k)}
    if hasattr(W, "SITE"):
        W.SITE = None
    sheet_t01.M = W
    try:
        sheet_t01.draw_plan(v, with_labels=False, with_dims=False, with_furniture=True, with_text=False)
    finally:
        for k, val in saved.items():
            setattr(W, k, val)
    # ό,τι δεν είναι η κουζίνα και οι τοίχοι της ξεθωριάζει
    keep = unary_union([sbox(r[0] - K["pad"], r[1] - K["pad"], r[2] + K["pad"], r[3] + K["pad"]) for r in K["room"]])
    p = c.beginPath(); p.rect(X, Y - hpt, wpt, hpt)
    for g in (keep.geoms if hasattr(keep, "geoms") else [keep]):
        pts = list(g.exterior.coords)
        p.moveTo(*v.p(*pts[0]))
        for q in pts[1:]:
            p.lineTo(*v.p(*q))
        p.close()
    c.setFillColorRGB(1, 1, 1); c.setFillAlpha(0.62)
    c.drawPath(p, stroke=0, fill=1, fillMode=FILL_EVEN_ODD)
    c.setFillAlpha(1)
    # αποχέτευση
    for pts, lab, at in K["drain"].get("pipes", []):
        c.setStrokeColorRGB(*RED); c.setLineWidth(1.3); c.setDash([4, 2.2])
        pp = c.beginPath(); pp.moveTo(*v.p(*pts[0]))
        for q in pts[1:]:
            pp.lineTo(*v.p(*q))
        c.drawPath(pp, stroke=1, fill=0); c.setDash([])
        v.text(at[0], at[1], lab, size=4.6, font="Inter-Medium", color=RED, bg=True, rot=90 if abs(pts[0][0] - pts[1][0]) < 0.01 else 0)
    for name, dia, (px, py), (ox, oy), anc in K["drain"].get("stacks", []):
        v.circle(px, py, 0.055, fill=(1, 1, 1), stroke=RED, lw=1.3)
        v.circle(px, py, 0.018, fill=RED)
        v.text(px + ox, py + oy, "%s %s" % (name, dia), size=5.2, font="Inter-SemiBold", color=RED, anchor=anc, bg=True)
    # γραμμές όψεων: χρωματιστή γραμμή 7 cm μπροστά από κάθε παρειά που δείχνει η όψη (διακεκομμένη στα ανοίγματα)
    for E in K["elevs"]:
        V = VIEWS[E["view"]]; col = ECOL[E["L"]]; runs = view_runs(K, E)
        P = (lambda u, d: (u, E["at"] + V["ds"] * d)) if V["u"] == "x" else (lambda u, d: (E["at"] + V["ds"] * d, u))
        c.setStrokeColorRGB(*col); c.setLineWidth(2.3); c.setLineCap(0); c.setStrokeAlpha(0.85)
        for j, (ua, ub, d, kind) in enumerate(runs):
            c.setDash([4, 2.5] if kind == "open" else [])
            c.line(*v.p(*P(ua, d)), *v.p(*P(ub, d)))
            if j + 1 < len(runs) and abs(runs[j + 1][2] - d) > 1e-4 and abs(runs[j + 1][0] - ub) < 1e-4:
                c.setDash([]); c.line(*v.p(*P(ub, d)), *v.p(*P(ub, runs[j + 1][2])))
        c.setDash([]); c.setStrokeAlpha(1)
    c.restoreState()
    c.setStrokeColorRGB(0.70, 0.70, 0.72); c.setLineWidth(0.4); c.rect(X, Y - hpt, wpt, hpt, stroke=1, fill=0)
    # κουφώματα – όνομα μέσα στον χώρο, δίπλα στο κούφωμα
    xs = [q for r in K["room"] for q in (r[0], r[2])]; ys = [q for r in K["room"] for q in (r[1], r[3])]
    rcx, rcy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    for i, info in K["wins"].items():
        b = sheet_t01.M.bbox(W.WINS[i])
        if (b[2] - b[0]) >= (b[3] - b[1]):
            yy = b[3] + 0.13 if (b[1] + b[3]) / 2 < rcy else b[1] - 0.13
            v.text((b[0] + b[2]) / 2, yy, info["name"], size=5.4, font="Inter-SemiBold", color=(0.20, 0.35, 0.60), bg=True)
        else:
            xx = b[2] + 0.13 if (b[0] + b[2]) / 2 < rcx else b[0] - 0.13
            v.text(xx, (b[1] + b[3]) / 2, info["name"], size=5.4, font="Inter-SemiBold", color=(0.20, 0.35, 0.60), rot=90, bg=True)
    # αλυσίδες διαστάσεων: μία ανά όψη, έξω από τον τοίχο που δείχνει
    for E in K["elevs"]:
        pts = breaks(K, E)
        v.dim_chain("H" if VIEWS[E["view"]]["u"] == "x" else "V", E["dim"], pts, size=5.6, font="Inter-Medium")
    # όνομα χώρου · στάθμη ψευδοροφής
    nx, ny = K["name_at"]
    cl = K["ceil"](*[(r[0] + r[2]) / 2 for r in K["room"][:1]] + [(K["room"][0][1] + K["room"][0][3]) / 2])
    v.text(nx, ny, "ΚΟΥΖΙΝΑ" if K["key"] != "s" else "KITCHENETTE", size=8.0, font="Inter-Bold", bg=True)
    v.text(nx, ny + 15.5 / s, K["area"], size=5.2, color=GREY, bg=True)
    v.text(nx, ny + 15.5 / s + 9.5 / s, "οροφή: εμφανής κεκλιμένη πλάκα" if K.get("exposed") else "ψευδοροφή +%s" % f2(cl[0]),
           size=5.2, color=GREY, bg=True)
    # σημάνσεις όψεων
    ang = {"N": 90, "E": 0, "S": -90, "W": 180}
    for E in K["elevs"]:
        mx, my = v.p(*E["mark"])
        badge(c, mx, my, E["L"], ECOL[E["L"]], r=6.6, ang=ang[E["view"]])
        v.placed.append((E["mark"][0] - 0.16, E["mark"][1] - 0.16, E["mark"][0] + 0.16, E["mark"][1] + 0.16))
    # ετικέτα «ΟΨΗ Χ» πάνω στη γραμμή της, στο μακρύτερο τμήμα όπου δεν πέφτει σε άλλο κείμενο
    for E in K["elevs"]:
        V = VIEWS[E["view"]]; col = ECOL[E["L"]]; txt = "ΟΨΗ %s" % E["L"]
        horiz = V["u"] == "x"
        tw, th = (sw(txt, "Inter-Bold", 6.4) + 8) / s, 11.0 / s
        cands = []
        for ua, ub, d, kind in sorted(view_runs(K, E), key=lambda q: -(q[1] - q[0])):
            if ub - ua < tw + 0.04:
                continue
            for f in (0.5, 0.3, 0.7, 0.18, 0.82):
                u = min(max(ua + (ub - ua) * f, ua + tw / 2 + 0.02), ub - tw / 2 - 0.02)
                cands.append((u, d - 0.045))
        if not cands:
            ua, ub, d, kind = max(view_runs(K, E), key=lambda q: q[1] - q[0]); cands = [((ua + ub) / 2, d - 0.045)]
        pick = None
        for u, d in cands:
            x, y = (u, E["at"] + V["ds"] * d) if horiz else (E["at"] + V["ds"] * d, u)
            r = (x - tw / 2, y - th / 2, x + tw / 2, y + th / 2) if horiz else (x - th / 2, y - tw / 2, x + th / 2, y + tw / 2)
            if cx0 < r[0] and r[2] < cx1 and cy0 < r[1] and r[3] < cy1 and v.free(r, 0.015):
                pick = (x, y, r); break
        if pick is None:
            u, d = cands[0]; x, y = (u, E["at"] + V["ds"] * d) if horiz else (E["at"] + V["ds"] * d, u)
            pick = (x, y, (x - tw / 2, y - th / 2, x + tw / 2, y + th / 2) if horiz else (x - th / 2, y - tw / 2, x + th / 2, y + tw / 2))
        x, y, r = pick; v.placed.append(r)
        Xc, Yc = v.p(x, y)
        c.saveState(); c.translate(Xc, Yc); c.rotate(0 if horiz else 90)
        c.setFillColorRGB(*col); c.roundRect(-tw * s / 2, -5.5, tw * s, 11.0, 2.2, stroke=0, fill=1)
        c.setFillColorRGB(1, 1, 1); c.setFont("Inter-Bold", 6.4); c.drawCentredString(0, -2.3, txt)
        c.restoreState()
    north_arrow(c, X + 17, Y - 20, r=8)
    c.setFillColorRGB(*DARK); c.setFont("Inter-Bold", 9.5); c.drawString(X, Y + 5, "ΚΑΤΟΨΗ")
    c.setFont("Inter-Medium", 6.6); c.setFillColorRGB(*GREY)
    c.drawString(X + sw("ΚΑΤΟΨΗ", "Inter-Bold", 9.5) + 6, Y + 5.6, "1:%d · χρωματιστή γραμμή = η πλευρά που δείχνει κάθε όψη · διαστάσεις ίδιες με την όψη" % K["den"])


def draw_key(c, K, X, Y, cols=1, colw=150):
    """Υπόμνημα (X, Y = πάνω-αριστερά)· cols στήλες."""
    c.setFillColorRGB(*DARK); c.setFont("Inter-Bold", 7.6); c.drawString(X, Y - 7, "ΥΠΟΜΝΗΜΑ")

    def swatch(fill, stroke=DARK, lw=0.5, dash=None):
        def d(x, yy):
            if fill: c.setFillColorRGB(*fill)
            c.setStrokeColorRGB(*stroke); c.setLineWidth(lw); c.setDash(dash or [])
            c.rect(x, yy, 20, 9, stroke=1, fill=1 if fill else 0); c.setDash([])
        return d

    def circ(col, fill=(1, 1, 1)):
        def d(x, yy):
            c.setFillColorRGB(*fill); c.setStrokeColorRGB(*col); c.setLineWidth(1.0); c.circle(x + 10, yy + 4.5, 3.6, stroke=1, fill=1)
        return d

    def linesym(col, dash, lw=1.3):
        def d(x, yy):
            c.setStrokeColorRGB(*col); c.setLineWidth(lw); c.setDash(dash); c.line(x, yy + 4.5, x + 20, yy + 4.5); c.setDash([])
        return d

    rows = [(swatch(C_CONC), "Σκυρόδεμα (κολόνα)", "σε τομή: σκούρο"),
            (swatch(C_BRICK), "Τούβλο", "σοβάς ≈ 2 cm, δεν μετριέται"),
            (swatch(C_GYP), "Γυψοσανίδα", "MDF = φύλλο για κρεμαστά"),
            (swatch(C_GLASS, ALU), "Κούφωμα αλουμινίου", "ποδιά / πρέκι από το δάπεδο"),
            (swatch(C_SLAB), "Πλάκα / δοκός οροφής", "διακεκομμένη = δοκός πιο πίσω"),
            (swatch(None, LAY, 0.7, [3.2, 2.0]), "Ενδεικτική διάταξη", "πάγκος +0,90 · επάνω από +1,45")]
    if K.get("sockets"):
        rows.append((circ(SOCK, (1.0, 0.93, 0.82)), "Πρίζα – πρόβλεψη", "όνομα · ύψος (ηλεκτρολογικά)"))
    rows.append((linesym(RED, [4, 2.2]), "Αποχέτευση νεροχύτη", "Φ50 μέσα στο γέμισμα δαπέδου"))

    def viewsym(x, yy):
        ls = [e["L"] for e in K["elevs"]]; w_ = 20.0 / len(ls)
        for i, L in enumerate(ls):
            c.setStrokeColorRGB(*ECOL[L]); c.setLineWidth(2.3); c.line(x + i * w_, yy + 4.5, x + (i + 1) * w_ - 1, yy + 4.5)
    rows.insert(0, (viewsym, "Γραμμή όψης στην κάτοψη", "ίδιο χρώμα και γράμμα στην όψη"))
    per = int(math.ceil(len(rows) / float(cols)))
    for i, (draw, txt, txt2) in enumerate(rows):
        x = X + (i // per) * colw; y = Y - 16 - (i % per) * 14.5
        draw(x, y - 8)
        c.setFillColorRGB(*DARK); c.setFont("Inter", 5.8); c.drawString(x + 27, y - 3.4, txt)
        c.setFillColorRGB(*GREY); c.setFont("Inter", 4.9); c.drawString(x + 27, y - 9.6, txt2)
    return Y - 16 - per * 14.5


def draw_facts(c, K, X, Y, w=132):
    """Πίνακας στοιχείων του χώρου (X, Y = πάνω-αριστερά)."""
    y = Y
    c.setFillColorRGB(*DARK); c.setFont("Inter-Bold", 7.6); c.drawString(X, y - 7, "ΣΤΟΙΧΕΙΑ ΧΩΡΟΥ"); y -= 17
    cl = K["ceil"]((K["room"][0][0] + K["room"][0][2]) / 2, (K["room"][0][1] + K["room"][0][3]) / 2)
    facts = [("Όροφοι", K["floors"]), ("Τελικό δάπεδο", K["level"]), ("Εμβαδόν", K["area"]),
             ("Ύψος", K["height_txt"] if K.get("exposed") else "ψευδοροφή +%s (καθαρό %s)" % (f2(cl[0]), f2(cl[0]))),
             ("Δάπεδο", "γέμισμα " + K["fill"])]
    for i, info in sorted(K["wins"].items()):
        b = sheet_t01.M.bbox(K["W"].WINS[i]); L = max(b[2] - b[0], b[3] - b[1])
        facts.append((info["name"], (info.get("size") or "%s × %s" % (f2(L), f2(info["head"] - info["sill"])))
                      + " · ποδιά +%s · πρέκι +%s" % (f2(info["sill"]), f2(info["head"]))))
    facts += [("Αποχέτευση", K["drain_txt"]), ("Επιχρίσματα", KM.PLASTER)]
    for k, val in facts:
        c.setFillColorRGB(*GREY); c.setFont("Inter-Medium", 5.0); c.drawString(X, y, k.upper())
        y -= 7.4
        words = val.split(" "); line = ""
        c.setFillColorRGB(*DARK); c.setFont("Inter", 5.8)
        for wd in words:
            t = (line + " " + wd).strip()
            if sw(t, "Inter", 5.8) > w:
                c.drawString(X, y, line); y -= 7.2; line = wd
            else:
                line = t
        if line:
            c.drawString(X, y, line); y -= 7.2
        y -= 3.4
    return y


def draw_legend(c, K, X, Y, w=132):
    y = draw_key(c, K, X, Y) - 8
    c.setStrokeColorRGB(0.70, 0.70, 0.72); c.setLineWidth(0.4); c.line(X, y, X + w, y)
    return draw_facts(c, K, X, y - 6, w)


def sheet(c, K, total):
    s = 72 / 25.4 * 1000 / K["den"]
    sheet_t01.M = K["W"]
    socks = []
    for key, (X, Y) in K["pos"].items():
        if key == "plan":
            draw_plan(c, K, X, Y, s)
        elif key == "legend":
            draw_legend(c, K, X, Y, w=K.get("legend_w", 132))
        elif key == "key":
            draw_key(c, K, X, Y, cols=K.get("key_cols", 1), colw=K.get("key_colw", 150))
        elif key == "facts":
            draw_facts(c, K, X, Y, w=K.get("facts_w", 132))
        else:
            E = next(e for e in K["elevs"] if e["L"] == key)
            socks += draw_elev(c, K, E, X, Y, s)
    want = sorted(q[0] for q in K.get("sockets", []))
    assert sorted(socks) == want, "%s: πρίζες που δεν μπήκαν σε ακριβώς μία όψη: %s" % (K["key"], sorted(set(want) ^ set(socks)) or socks)
    for E in K["elevs"]:                              # κάθε όψη πρέπει να έχει παρειές· άνοιγμα μόνο όπου δηλώνεται
        segs = elev_data(K, E)["segs"]
        assert any(q.kind == "face" for q in segs), "%s όψη %s χωρίς παρειά" % (K["key"], E["L"])
        assert E.get("open") or not any(q.kind == "open" for q in segs), "%s όψη %s: άνοιγμα που δεν έχει δηλωθεί" % (K["key"], E["L"])
    frame_and_title(c, K["no"], "ΚΟΥΖΙΝΑ %s – Ο ΧΩΡΟΣ" % K["floor"],
                    "Κάτοψη και όψεις των πλευρών · για τον σχεδιασμό της κουζίνας",
                    "Ενδεικτική διάταξη διακεκομμένη · ύψη από το τελικό δάπεδο",
                    K["base"], "1:%d · A3" % K["den"], KM.REV, KM.DATE, total=total)
    c.showPage()
