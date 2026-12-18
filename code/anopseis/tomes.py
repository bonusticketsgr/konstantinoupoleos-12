"""ΤΥΠΙΚΕΣ ΤΟΜΕΣ (κατακόρυφες) – κοινή μηχανή για τα τεύχη ανόψεων και τοιχοποιιών (Γιάννης 10/12/2026: «στις ανόψεις να έχουμε και
κάποιες τυπικές τομές · στις τοιχοποιίες να μπουν και εκεί κάποιες τομές»).

Η τομή ΔΕΝ σχεδιάζεται με το χέρι: κόβει τα ίδια μοντέλα που βγάζουν τις κατόψεις –
  τοιχοποιίες (W = *_model.py): WALLS · COLS · WINS · TYPES        ανόψεις (A = *_anopsi.py): ZONES · SLABS · BEAMS · TOP_SLAB · TALL · UNITS
σε μια γραμμή x = σταθ. ή y = σταθ. Ό,τι αλλάξει στα μοντέλα αλλάζει και στην τομή στο επόμενο build.

Προδιαγραφή τομής (A.SECTIONS):
  dict(id="Α-Α", axis="y", at=7.00, span=(1.20, 10.95), open=[…], notes=[…])
  axis "y": γραμμή y = at, από δύση (αριστερά) προς ανατολή – βλέπουμε προς βορρά · axis "x": γραμμή x = at, από βορρά (αριστερά) προς νότο – βλέπουμε προς ανατολή
  open: ανοίγματα πάνω στη γραμμή που δεν είναι στο μοντέλο ως ύψη – dict(u=(a, b), head=2.20, sill=0.0, type="T2", label="θύρα 0,70 × 2,20")
        (head=None → ως την κάτω παρειά της δοκού / πλάκας· type = είδος τοίχου πάνω από το άνοιγμα / κάτω από την ποδιά· win=True → κούφωμα αλουμινίου)
Στάθμες από το τελικό δάπεδο του ορόφου (±0,00 = Τ.Δ.), όπως στις ανόψεις.
mode "ceil": έμφαση στην ψευδοροφή (στάθμες, κενά, μετώπες) · mode "wall": έμφαση στους τοίχους (είδος, από πού ως πού, ύψος)."""
import math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "toixopoiies"))
from draw import View, PAGE_W, PAGE_H, DARK, GREY, LIGHT, DIMC, frame_and_title
from reportlab.pdfbase import pdfmetrics

EPS = 1e-6
CONC = (0.78, 0.78, 0.80)            # κομμένο σκυρόδεμα
CONC_H = (0.58, 0.58, 0.62)
FILL_C = (0.93, 0.91, 0.86)          # γέμισμα δαπέδου
BOARD = (0.55, 0.36, 0.12)           # γυψοσανίδα οροφής
BOARD_W = (0.10, 0.50, 0.38)         # ανθυγρή (λουτρά)
VOID_F = (0.985, 0.975, 0.95)        # κενό ψευδοροφής
WIN_C = (0.25, 0.40, 0.70)
UNIT_C = (0.05, 0.36, 0.66)
BRICK_T = ("T1", "T4", "T4A", "T5", "T10")
GYP_T = ("T2", "T2N", "T2A", "T6", "T6A", "T6B", "T7", "T7A", "T8", "T3", "T3M")   # τοίχοι / επενδύσεις με φύλλο γυψοσανίδας στην παρειά τους
TB = 0.0125                          # πάχος φύλλου γυψοσανίδας
FLUSH_TOL = 0.015                    # «περασιά»: παρειά τοίχου ως 1,5 cm από την παρειά της δοκού
OVER_C = (0.05, 0.15, 0.50)          # φύλλο γυψοσανίδας του τοίχου που περνά ΜΠΡΟΣΤΑ από τη δοκό (Γιάννης 11/12/2026)
SHOW_UNITS = False                   # 11/12/2026 («από τις ανόψεις βγάλε φωτισμό και κλιματισμό»): οι μονάδες κλιματισμού δεν σχεδιάζονται στις τομές
SLAB_FLOOR_SHOW = 0.12               # πόσο από την πλάκα του δαπέδου φαίνεται κάτω από το γέμισμα (με γραμμή θραύσης)
ABOVE = 0.02                         # περιθώριο πάνω από την άνω στάθμη της πλάκας
SCALES = (25, 30, 35, 40, 50)
BELOW = 56                           # pt κάτω από κάθε τομή: κωδικοί τοίχων (2 σειρές) + αλυσίδα διαστάσεων


def fmt(v, sign=True):
    return (("%+.2f" if sign else "%.2f") % (v + (1e-9 if v >= 0 else -1e-9))).replace(".", ",")


def cm(v):
    return "%d" % round(v * 100)


# ------------------------------------------------------------------ γεωμετρία τομής
def _poly_cut(pts, axis, at):
    """Τομές πολυγώνου με τη γραμμή → [(u0, u1)] (άρτιος – περιττός)."""
    k = 1 if axis == "y" else 0          # συντεταγμένη που κρατά η γραμμή
    j = 1 - k
    us = []
    n = len(pts)
    for i in range(n):
        p, q = pts[i], pts[(i + 1) % n]
        a, b = p[k] - at, q[k] - at
        if (a > 0) != (b > 0):
            t = a / (a - b)
            us.append(p[j] + t * (q[j] - p[j]))
    us.sort()
    return [(us[i], us[i + 1]) for i in range(0, len(us) - 1, 2) if us[i + 1] - us[i] > 1e-4]


def _rect_cut(r, axis, at):
    x0, y0, x1, y1 = r
    if axis == "y":
        return (x0, x1) if y0 < at < y1 else None
    return (y0, y1) if x0 < at < x1 else None


def _clip(iv, span):
    a, b = max(iv[0], span[0]), min(iv[1], span[1])
    return (a, b) if b - a > 1e-4 else None


def _sub(iv, cuts):
    """iv μείον τα διαστήματα cuts → λίστα διαστημάτων."""
    out = [iv]
    for c0, c1 in cuts:
        nxt = []
        for a, b in out:
            if c1 <= a + EPS or c0 >= b - EPS:
                nxt.append((a, b)); continue
            if c0 > a + 1e-4:
                nxt.append((a, c0))
            if c1 < b - 1e-4:
                nxt.append((c1, b))
        out = nxt
    return out


tomes_sub = _sub


def _pt(axis, at, u):
    return (u, at) if axis == "y" else (at, u)


def _zone_slab(A, z, x, y):
    for r, name in z.get("slab_parts", []):
        if r[0] - EPS <= x <= r[2] + EPS and r[1] - EPS <= y <= r[3] + EPS:
            return name
    return z["slab"]


class Cut:
    """Όλα όσα κόβει η γραμμή της τομής."""
    def __init__(self, A, spec):
        self.A, self.W, self.spec = A, A.W, spec
        ax, at, span = spec["axis"], spec["at"], tuple(spec["span"])
        self.axis, self.at, self.span = ax, at, span
        W = self.W
        self.fill = getattr(A, "FILL", 0.12)
        self.opens = [dict(o) for o in spec.get("open", [])]
        # σκυρόδεμα: κολόνες / τοιχεία
        self.cols = []
        for poly in W.COLS:
            for iv in _poly_cut(poly, ax, at):
                iv = _clip(iv, span)
                if iv:
                    self.cols.append(iv)
        self.cols.sort()
        # δοκοί
        self.beams = []
        for name, sec, x0, y0, x1, y1 in A.BEAMS:
            iv = _rect_cut((x0, y0, x1, y1), ax, at)
            iv = iv and _clip(iv, span)
            if iv:
                self.beams.append(dict(u=iv, name=name, sec=sec, soffit=A.beam_soffit(sec)))
        self.beams.sort(key=lambda b: b["u"])
        # τοίχοι
        self.walls = []
        for w in W.WALLS:
            for iv in _poly_cut(w["pts"], ax, at):
                iv = _clip(iv, span)
                if iv:
                    self.walls.append(dict(u=iv, type=w["type"], id=w["id"]))
        self.walls.sort(key=lambda w: w["u"])
        # θερμοπρόσοψη
        self.etics = []
        for polys, th in ((W.ETICS, 10), (getattr(W, "ETICS5", []), 5)):
            for poly in polys:
                for iv in _poly_cut(poly, ax, at):
                    iv = _clip(iv, span)
                    if iv:
                        self.etics.append(dict(u=iv, th=th))
        # κουφώματα πάνω στη γραμμή (μόνο θέση – τα ύψη από το spec["open"])
        self.wins = []
        for poly in W.WINS:
            for iv in _poly_cut(poly, ax, at):
                iv = _clip(iv, span)
                if iv:
                    self.wins.append(iv)
        # ζώνες ψευδοροφής
        self.zones = []
        for z in A.ZONES:
            for r in z["rects"]:
                iv = _rect_cut(r, ax, at)
                iv = iv and _clip(iv, span)
                if iv:
                    self.zones.append(dict(u=iv, z=z))
        self.zones.sort(key=lambda d: d["u"])
        # ντουλάπες έως την οροφή, μονάδες κλιματισμού
        self.talls = []
        for name, r in getattr(A, "TALL", []):
            if not name.startswith(("ντουλάπα", "πλυντήριο", "στήλ", "ψυγείο")):      # τα επάνω ντουλάπια κουζίνας δεν είναι «έως την οροφή από το δάπεδο»
                continue
            iv = _rect_cut(r, ax, at)
            iv = iv and _clip(iv, span)
            if iv:
                self.talls.append(dict(u=iv, name=name))
        self.units = []
        for u_ in getattr(A, "UNITS", []):
            iv = _rect_cut(u_["rect"], ax, at)
            iv = iv and _clip(iv, span)
            if iv:
                self.units.append(dict(u=iv, id=u_["id"], h=u_.get("hmax", 0.245), kind="duct"))
        for u_ in getattr(A, "SPLITS", []):
            iv = _rect_cut(u_["rect"], ax, at)
            iv = iv and _clip(iv, span)
            if iv:
                self.units.append(dict(u=iv, id=u_["id"], h=u_.get("h", 0.29), bottom=u_.get("bottom", 2.29), kind="split"))
        self.solids = sorted(self.cols + [w["u"] for w in self.walls])
        # σκοτίες στο κούτελο χαμηλής οροφής (12/12/2026): η τομή τις κόβει όταν είναι κάθετη στην ακμή τους
        self.coves = []
        for cv in getattr(A, "COVES", []):
            if cv["axis"] != ax and cv["span"][0] - 1e-6 <= at <= cv["span"][1] + 1e-6 and span[0] < cv["at"] < span[1]:
                slot = None
                for d_ in getattr(A, "DIFFUSERS", []):
                    if d_.get("cove") == cv["id"]:
                        r_ = d_["rect"]
                        lo_, hi_ = (r_[1], r_[3]) if cv["axis"] == "x" else (r_[0], r_[2])
                        if lo_ - 1e-6 <= at <= hi_ + 1e-6:
                            slot = tuple(d_["z"])
                self.coves.append(dict(u=cv["at"], cv=cv, into=cv["into"], slot=slot))

    # ---- φέρων οργανισμός
    def slab_bot(self, u):
        A = self.A
        x, y = _pt(self.axis, self.at, u)
        if hasattr(A, "SLAB_FN"):
            return A.SLAB_FN(x, y)
        best, bd = None, 1e9
        for d in self.zones:
            a, b = d["u"]
            dist = 0 if a - EPS <= u <= b + EPS else min(abs(u - a), abs(u - b))
            if dist < bd:
                um = min(max(u, a + 1e-3), b - 1e-3)
                best, bd = A.SLABS[_zone_slab(A, d["z"], *_pt(self.axis, self.at, um))], dist
        if best is None:
            best = max(A.SLABS.values())
        return best

    def slab_top(self, u):
        A = self.A
        if hasattr(A, "SLAB_FN"):
            return self.slab_bot(u) + getattr(A, "SLAB_H", 0.20)
        return A.TOP_SLAB

    def slab_name(self, u):
        A = self.A
        for d in self.zones:
            a, b = d["u"]
            if a - EPS <= u <= b + EPS:
                return _zone_slab(A, d["z"], *_pt(self.axis, self.at, u))
        return None

    def slab_name_near(self, u):
        """R35: όνομα της πλάκας πάνω από το u – και πάνω από τοίχο (η κοντινότερη ζώνη, όπως η slab_bot)."""
        best, bd = None, 1e9
        for d in self.zones:
            a, b = d["u"]
            dist = 0 if a - EPS <= u <= b + EPS else min(abs(u - a), abs(u - b))
            if dist < bd:
                um = min(max(u, a + 1e-3), b - 1e-3)
                best, bd = _zone_slab(self.A, d["z"], *_pt(self.axis, self.at, um)), dist
        return best

    def soffit(self, u):
        """Χαμηλότερο σημείο του φέροντα οργανισμού πάνω από το u (δοκός ή πλάκα)."""
        s = self.slab_bot(u)
        for b in self.beams:
            if b["u"][0] - EPS <= u <= b["u"][1] + EPS:
                s = min(s, b["soffit"])
        return s

    def breaks(self):
        """Σημεία όπου αλλάζει η κάτω παρειά του φέροντα οργανισμού."""
        bs = {self.span[0], self.span[1]}
        for b in self.beams:
            bs.update(b["u"])
        for d in self.zones:
            bs.update(d["u"])
        return sorted(bs)

    # ---- ψευδοροφή: τμήματα ανάμεσα στους τοίχους
    def ceilings(self):
        out = []
        for d in self.zones:
            z = d["z"]
            if z.get("exposed"):
                continue
            for a, b in _sub(d["u"], self.solids):
                if b - a < 0.015:
                    continue
                out.append(dict(u=(a, b), level=z["level"], z=z))
        out.sort(key=lambda c: c["u"])
        merged = []
        for cl in out:                     # δύο ορθογώνια της ίδιας ζώνης που ακουμπούν = ένα τμήμα οροφής
            if merged and merged[-1]["z"] is cl["z"] and abs(merged[-1]["u"][1] - cl["u"][0]) < 0.004:
                merged[-1] = dict(merged[-1], u=(merged[-1]["u"][0], cl["u"][1]))
            else:
                merged.append(cl)
        return merged

    def exposed(self):
        out = []
        for d in self.zones:
            if d["z"].get("exposed"):
                for a, b in _sub(d["u"], self.solids):
                    if b - a > 0.05:
                        out.append(dict(u=(a, b), z=d["z"]))
        out.sort(key=lambda c: c["u"])
        merged = []
        for ex in out:
            if merged and merged[-1]["z"] is ex["z"] and abs(merged[-1]["u"][1] - ex["u"][0]) < 0.004:
                merged[-1] = dict(merged[-1], u=(merged[-1]["u"][0], ex["u"][1]))
            else:
                merged.append(ex)
        return merged

    def is_solid(self, u):
        return any(a - 1e-3 <= u <= b + 1e-3 for a, b in self.solids)

    def flush(self, a, b):
        """Παρειές του τοίχου (a, b) που είναι ΠΕΡΑΣΙΑ με πλαϊνή παρειά δοκού από πάνω του: [(u παρειάς δοκού, −1 | +1 προς τα έξω, δοκός)].
        Κανόνας (Γιάννης 11/12/2026): εκεί το εξωτερικό φύλλο γυψοσανίδας του τοίχου περνά ΜΠΡΟΣΤΑ από τη δοκό, ως την πλάκα."""
        out = []
        for bm in self.beams:
            p, q = bm["u"]
            if min(b, q) - max(a, p) < 0.02:
                continue
            for face, d, wf in ((p, -1, a), (q, +1, b)):
                if abs(wf - face) > FLUSH_TOL:
                    continue
                if not (self.span[0] + 0.03 < face < self.span[1] - 0.03):
                    continue
                if self.soffit(face + d * 0.03) < bm["soffit"] + 0.03:          # δίπλα άλλη δοκός / χαμηλότερο στοιχείο: δεν υπάρχει ελεύθερη παρειά δοκού
                    continue
                if any(c0 - 1e-3 <= face + d * 0.03 <= c1 + 1e-3 for c0, c1 in self.cols):
                    continue
                out.append((face, d, bm))
        return out

    def bays(self):
        """Ελεύθερα διαστήματα ανάμεσα σε τοίχους / κολόνες."""
        return [iv for iv in _sub(self.span, self.solids) if iv[1] - iv[0] > 0.30]


# ------------------------------------------------------------------ σχεδίαση
class SV:
    """Όψη τομής: u οριζόντια (m), z κατακόρυφα προς τα πάνω (m) – πάνω σε View με y = −z."""
    def __init__(self, c, x0, y0, k, u0):
        self.c, self.k, self.u0 = c, k, u0
        self.v = View(c, x0, PAGE_H - y0, k)       # p(u − u0, −z) → (x0 + (u − u0)·k, y0 + z·k)

    def P(self, u, z):
        return self.v.p(u - self.u0, -z)

    def rect(self, u0, z0, u1, z1, **kw):
        self.v.rect(u0 - self.u0, -z1, u1 - self.u0, -z0, **kw)

    def poly(self, pts, **kw):
        self.v.poly([[u - self.u0, -z] for u, z in pts], **kw)

    def line(self, u0, z0, u1, z1, **kw):
        self.v.line(u0 - self.u0, -z0, u1 - self.u0, -z1, **kw)

    def hatch(self, pts, sp, ang, col, lw=0.3):
        self.v.hatch([[u - self.u0, -z] for u, z in pts], sp, ang, col, lw)

    def text(self, u, z, s, **kw):
        return self.v.text(u - self.u0, -z, s, **kw)

    def text_rect(self, u, z, s, size, font="Inter", anchor="c", rot=0):
        return self.v.text_rect(u - self.u0, -z, s, size, font, anchor, rot)

    def free(self, r, margin=0.0):
        return self.v.free(r, margin)

    def tw(self, s, size, font="Inter"):
        return pdfmetrics.stringWidth(s, font, size) / self.k

    def dim_h(self, z, us, **kw):
        self.v.dim_chain("H", -z, [u - self.u0 for u in us], **kw)

    def dim_v(self, u, zs, **kw):
        self.v.dim_chain("V", u - self.u0, [-z for z in zs], **kw)


def _level_tag(sv, u, z, s, size=6.0, color=DARK, below=True, tri=True):
    """Ένδειξη στάθμης: τρίγωνο με την κορυφή πάνω στη στάθμη + τιμή."""
    c = sv.c
    X, Y = sv.P(u, z)
    w = pdfmetrics.stringWidth(s, "Inter-Bold", size)
    d = -1 if below else 1
    if tri:
        c.setFillColorRGB(*color)
        p = c.beginPath(); p.moveTo(X, Y); p.lineTo(X - 2.6, Y + d * 4.0); p.lineTo(X + 2.6, Y + d * 4.0); p.close()
        c.drawPath(p, stroke=0, fill=1)
    ty = Y + d * (5.2 + size * 0.5) - size * 0.35
    c.setFillColorRGB(1, 1, 1); c.rect(X - w / 2 - 1.5, ty - 1.5, w + 3, size + 2, stroke=0, fill=1)
    c.setFillColorRGB(*color); c.setFont("Inter-Bold", size); c.drawCentredString(X, ty, s)
    sv.v.placed.append(((X - w / 2 - 2 - sv.v.ox) / sv.k, (PAGE_H - (ty + size + 1) - sv.v.oy) / sv.k,
                        (X + w / 2 + 2 - sv.v.ox) / sv.k, (PAGE_H - (ty - 2) - sv.v.oy) / sv.k))


def _board_col(z):
    r = z.get("room", "")
    return BOARD_W if ("ΛΟΥΤΡΟ" in r or "WC" in r) else BOARD


def _short(z):
    if z.get("sec_name"):
        return z["sec_name"]
    r = z.get("room", "")
    if z.get("beam_board"):
        return "γυψοσανίδα κάτω από τη δοκό"
    if z.get("box"):
        return "κούτελο" if "ΚΟΥΤΕΛΟ" in r else ("ψευδοδοκός" if "ΨΕΥΔΟΔΟΚ" in r else "κουτί γυψοσανίδας")
    return r.split(" (")[0]


def _slab_alt(A, mode):
    """R36: οι τομές ανόψεων του b1 είναι «Β΄ · Γ΄» (ο Α΄ έχει δικά του φύλλα – a1_anopsi) → SLAB_ALT_CEIL· οι τομές τοιχοποιιών (ένα σχέδιο Α΄ · Β΄ · Γ΄) → SLAB_ALT."""
    if mode == "ceil" and hasattr(A, "SLAB_ALT_CEIL"):
        return A.SLAB_ALT_CEIL
    return getattr(A, "SLAB_ALT", {})


def draw_section(c, A, spec, X0, Y0, k, mode="ceil"):
    """Σχεδιάζει την τομή με το (u = span[0], z = 0) στο (X0, Y0) pt, k pt/m. Επιστρέφει το Cut."""
    W = A.W
    cut = Cut(A, spec)
    u0, u1 = cut.span
    sv = SV(c, X0, Y0, k, u0)
    F = cut.fill
    zb = -F - SLAB_FLOOR_SHOW
    wall_mode = mode == "wall"
    bs = cut.breaks()
    # ---------------- πλάκα οροφής + δοκοί (ένα σώμα σκυροδέματος)
    us = sorted(set(bs + [u0 + i * (u1 - u0) / 60.0 for i in range(61)]))
    top = [(u, cut.slab_top(u)) for u in us]
    bot = []
    for a, b in zip(us, us[1:]):
        m = (a + b) / 2
        s = cut.soffit(m) if not hasattr(A, "SLAB_FN") else None
        if s is None:
            bot += [(a, cut.soffit(a + 1e-4)), (b, cut.soffit(b - 1e-4))]
        else:
            bot += [(a, s), (b, s)]
    body = top + bot[::-1]
    sv.poly(body, fill=CONC)
    sv.hatch(body, 0.09, 45, CONC_H, 0.25)
    sv.poly(body, stroke=DARK, lw=0.9)
    # ---------------- δάπεδο: πλάκα + γέμισμα
    sv.rect(u0, zb, u1, -F, fill=CONC)
    sv.hatch([(u0, zb), (u1, zb), (u1, -F), (u0, -F)], 0.09, 45, CONC_H, 0.25)
    sv.line(u0, -F, u1, -F, color=DARK, lw=0.9)
    sv.line(u0, zb, u1, zb, color=GREY, lw=0.4, dash=[6, 2, 1.5, 2])        # γραμμή θραύσης – η πλάκα συνεχίζει
    # ---------------- κολόνες / τοιχεία (ως την πλάκα)
    for a, b in cut.cols:
        zt = max(cut.slab_bot((a + b) / 2), cut.soffit((a + b) / 2))
        pts = [(a, -F), (b, -F), (b, zt + 0.004), (a, zt + 0.004)]
        sv.poly(pts, fill=CONC); sv.hatch(pts, 0.09, 45, CONC_H, 0.25)
        sv.line(a, -F, a, zt, color=DARK, lw=0.9); sv.line(b, -F, b, zt, color=DARK, lw=0.9)
    # ---------------- ανοίγματα πάνω στη γραμμή
    def opening_at(a, b):
        for o in cut.opens:
            if o["u"][0] - 0.02 <= a and b <= o["u"][1] + 0.02:
                return o
        return None
    # κουφώματα του μοντέλου χωρίς δηλωμένα ύψη → πλήρες ύψος ως τη δοκό
    for iv in cut.wins:
        if not opening_at(*iv):
            cut.opens.append(dict(u=iv, sill=0.0, head=None, win=True, auto=True))
    # ---------------- τοίχοι
    wl = []          # (u κέντρο, id, ύψος, πλάτος)
    for w in cut.walls:
        a, b = w["u"]
        t = W.TYPES[w["type"]]
        pcs = [a] + [x for x in bs if a + 1e-4 < x < b - 1e-4] + [b]
        ztop = []
        for p, q in zip(pcs, pcs[1:]):
            zt = cut.soffit((p + q) / 2)
            ztop.append(zt)
            pts = [(p, -F), (q, -F), (q, zt), (p, zt)]
            sv.poly(pts, fill=t["fill"] if wall_mode else _pale(t["fill"]))
            if w["type"] in BRICK_T:
                _courses(sv, p, q, -F, zt, 0.20 if w["type"] in ("T1", "T5", "T10") else 0.10, wall_mode)
            sv.poly(pts, stroke=DARK, lw=0.75 if t["thick"] >= 0.09 else 0.5)
        um_ = (a + b) / 2
        alt_ = getattr(A, "SLAB_ALT", {}).get(cut.slab_name_near(um_)) if abs(min(ztop) - cut.slab_bot(um_)) < 0.002 else None
        wl.append(dict(u=um_, id=w["id"], h=min(ztop) + F, w=b - a, type=w["type"], top=min(ztop),
                       alt=(alt_[0].replace(" ", ""), alt_[2] + F) if alt_ else None))      # R35: ύψος του τοίχου και στον όροφο με την άλλη πλάκα
    # θερμοπρόσοψη
    for e in cut.etics:
        a, b = e["u"]
        zt = cut.slab_top((a + b) / 2)
        sv.rect(a, zb, b, zt, fill=W.ETICS_FILL if e["th"] == 10 else getattr(W, "ETICS5_FILL", W.ETICS_FILL), stroke=(0.60, 0.50, 0.25), lw=0.3)
    # ανοίγματα: πάνω / κάτω κομμάτι τοίχου + κούφωμα
    for o in cut.opens:
        a, b = o["u"]
        m = (a + b) / 2
        st = cut.soffit(m)
        head = o.get("head")
        head = st if head is None else min(head, st)
        sill = o.get("sill", 0.0)
        typ = o.get("type")
        if typ and head < st - 0.01:
            t = W.TYPES[typ]
            pts = [(a, head), (b, head), (b, st), (a, st)]
            sv.poly(pts, fill=t["fill"] if wall_mode else _pale(t["fill"]))
            if typ in BRICK_T:
                _courses(sv, a, b, head, st, 0.20 if typ in ("T1", "T5", "T10") else 0.10, wall_mode)
            sv.poly(pts, stroke=DARK, lw=0.6)
        if sill > 0.02:
            ptyp = o.get("sill_type", typ)
            if ptyp == "conc":
                pts = [(a, -F), (b, -F), (b, sill), (a, sill)]
                sv.poly(pts, fill=CONC); sv.hatch(pts, 0.09, 45, CONC_H, 0.25); sv.poly(pts, stroke=DARK, lw=0.8)
            elif ptyp:
                t = W.TYPES[ptyp]
                pts = [(a, -F), (b, -F), (b, sill), (a, sill)]
                sv.poly(pts, fill=t["fill"] if wall_mode else _pale(t["fill"]))
                if ptyp in BRICK_T:
                    _courses(sv, a, b, -F, sill, 0.20 if ptyp in ("T1", "T5", "T10") else 0.10, wall_mode)
                sv.poly(pts, stroke=DARK, lw=0.6)
        if o.get("head_type") == "conc" and head < st - 0.01:
            pts = [(a, head), (b, head), (b, st), (a, st)]
            sv.poly(pts, fill=CONC); sv.hatch(pts, 0.09, 45, CONC_H, 0.25); sv.poly(pts, stroke=DARK, lw=0.8)
        if o.get("in_conc"):                    # άνοιγμα μέσα σε τοιχείο (κρατιέται στον ξυλότυπο): λευκό κενό ποδιά → πρέκι
            sv.rect(a - 0.003, sill, b + 0.003, head, fill=(1, 1, 1))
            sv.line(a, sill, b, sill, color=DARK, lw=0.9); sv.line(a, head, b, head, color=DARK, lw=0.9)
        if o.get("win"):
            wd = min(0.07, (b - a) * 0.6)
            sv.rect(m - wd / 2, sill, m + wd / 2, head, fill=(0.93, 0.96, 1.0), stroke=WIN_C, lw=0.6)
            sv.line(m, sill + 0.03, m, head - 0.03, color=WIN_C, lw=0.4)
        else:          # θύρα: κάσα στο πρέκι + αχνό περίγραμμα του ανοίγματος
            sv.line(a, head, b, head, color=DARK, lw=0.8)
            sv.line(a, 0, a, head, color=GREY, lw=0.35, dash=[2, 1.5]); sv.line(b, 0, b, head, color=GREY, lw=0.35, dash=[2, 1.5])
    # ---------------- γέμισμα δαπέδου (ανάμεσα στους τοίχους)
    for a, b in _sub((u0, u1), cut.solids + [e["u"] for e in cut.etics]):
        if any(o.get("win") and o["u"][0] - 0.02 <= a and b <= o["u"][1] + 0.02 for o in cut.opens):
            pass
        sv.rect(a, -F, b, 0, fill=FILL_C)
        sv.hatch([(a, -F), (b, -F), (b, 0), (a, 0)], 0.035, 0, (0.80, 0.77, 0.70), 0.2)
        sv.line(a, 0, b, 0, color=DARK, lw=0.7)
    # ---------------- ντουλάπες έως την οροφή (αχνά)
    ceils = cut.ceilings()

    def ceil_level(u):
        best, bd = None, 1e9
        for cl in ceils:
            if cl["z"].get("box") or cl["z"].get("beam_board"):
                continue
            a_, b_ = cl["u"]
            d_ = 0 if a_ - EPS <= u <= b_ + EPS else min(abs(u - a_), abs(u - b_))
            if d_ < bd:
                best, bd = cl["level"], d_
        return best if best is not None and bd < 0.75 else cut.soffit(u)
    for t_ in cut.talls:
        a, b = t_["u"]
        zt = ceil_level((a + b) / 2)
        c.setDash([2.5, 1.5]); sv.rect(a + 0.01, 0, b - 0.01, zt - 0.005, stroke=(0.60, 0.60, 0.64), lw=0.4); c.setDash([])
        nm = t_["name"]
        kind = "στήλες κουζίνας" if nm.startswith("στήλ") else ("ψυγείο (στήλη)" if nm.startswith("ψυγείο") else "ντουλάπα")
        if (b - a) * k > 34:
            sv.text((a + b) / 2, 1.15, kind, size=4.6, color=(0.42, 0.42, 0.47))
            sv.text((a + b) / 2, 1.02, "ως την ψευδοροφή" if not all(z.get("exposed") for z in A.ZONES) else "έως την οροφή", size=4.2, color=(0.42, 0.42, 0.47))
        else:
            sv.text((a + b) / 2, 1.10, "%s ως την ψευδοροφή" % kind if not all(z.get("exposed") for z in A.ZONES) else "%s έως την οροφή" % kind, size=4.2, color=(0.42, 0.42, 0.47), rot=90)
    # ---------------- ψευδοροφή
    TH = 0.0125
    for i, cl in enumerate(ceils):
        a, b = cl["u"]; L = cl["level"]; z = cl["z"]
        col = _board_col(z) if not wall_mode else (0.55, 0.50, 0.42)
        m = (a + b) / 2
        st_pts = sorted({a, b} | {x for x in bs if a < x < b})
        for p, q in zip(st_pts, st_pts[1:]):                   # κενό
            st = cut.soffit((p + q) / 2)
            if st - L > 0.02 and not wall_mode:
                sv.rect(p, L + TH, q, st, fill=VOID_F)
        sv.rect(a, L, b, L + TH, fill=col)
        sv.line(a, L, b, L, color=col, lw=1.1 if not wall_mode else 0.7)
        if not wall_mode:                                      # αναρτήσεις
            n = max(1, int((b - a) / 0.90))
            for j in range(n):
                uu = a + (j + 0.5) * (b - a) / n
                st = cut.soffit(uu)
                if st - L > 0.07:
                    sv.line(uu, L + TH, uu, st, color=(0.70, 0.62, 0.50), lw=0.3)
        # άκρα: μετώπη προς τον διπλανό ή προς τον φέροντα οργανισμό
        for end, nb in ((a, ceils[i - 1] if i > 0 else None), (b, ceils[i + 1] if i + 1 < len(ceils) else None)):
            if cut.is_solid(end - 0.004) or cut.is_solid(end + 0.004):
                continue
            adj = nb is not None and abs((nb["u"][1] if end == a else nb["u"][0]) - end) < 0.004
            if adj:
                if nb["level"] > L + 0.004:
                    _cc = next((q for q in cut.coves if abs(q["u"] - end) < 0.006), None)
                    if _cc:
                        _draw_cove(sv, _cc, end, L, nb["level"], col, _board_col(nb["z"]) if not wall_mode else col, TH, wall_mode)
                        continue
                    sv.rect(end - TH / 2, L, end + TH / 2, nb["level"] + TH, fill=col)
                    sv.line(end, L, end, nb["level"], color=col, lw=1.1 if not wall_mode else 0.7)
            else:
                uu = end + (0.01 if end == a else -0.01)
                st = cut.soffit(uu)
                if st - L > 0.02 and u0 + 0.02 < end < u1 - 0.02:
                    sv.line(end, L, end, st, color=col, lw=1.1 if not wall_mode else 0.7)
    # ---------------- φύλλο γυψοσανίδας του τοίχου ΜΠΡΟΣΤΑ από τη δοκό (τοίχος / επένδυση περασιά με δοκό): από το δάπεδο ως την πλάκα
    cut.over = []
    for w in cut.walls:
        if w["type"] not in GYP_T:
            continue
        for face, d, bm in cut.flush(*w["u"]):
            ua, ub = (face - TB, face) if d < 0 else (face, face + TB)
            zt = cut.slab_bot(face + d * 0.03)
            sv.rect(ua, 0.0, ub, zt, fill=OVER_C)
            sv.line((ua + ub) / 2, 0.0, (ua + ub) / 2, zt, color=OVER_C, lw=0.5)
            cut.over.append(dict(u=face, d=d, wall=w["id"], beam=bm["name"], z0=bm["soffit"], z1=zt))
    # ---------------- R39 (Γιάννης 18/12: «και στο 55άρι δοκάρι πρέπει να περνάει από κάτω μια γυψοσανίδα»): πάνω από κάθε κούφωμα αλουμινίου
    # κάτω από δοκό, φύλλο κολλητά στην κάτω παρειά της δοκού (από την κάσα ως την εσωτερική παρειά) + φύλλο στην εσωτερική παρειά της ως την οροφή
    cut.under = []
    for o in cut.opens:
        if not o.get("win") or o.get("in_conc"):
            continue
        a, b = o["u"]; m = (a + b) / 2
        bm = next((q for q in cut.beams if q["u"][0] - 0.02 <= m <= q["u"][1] + 0.02), None)
        if not bm:
            continue
        st = bm["soffit"]
        if o.get("head") is not None and o["head"] < st - 0.03:
            continue
        if b - a > 0.45:                                        # η τομή τρέχει κατά μήκος του κουφώματος
            sv.rect(a, st - TH, b, st, fill=OVER_C)
            cut.under.append(dict(u=m, z=st, beam=bm["name"], along=True))
            continue
        for d in (-1, 1):
            face = bm["u"][0] if d < 0 else bm["u"][1]
            near = [cl for cl in ceils if 0 <= ((face - cl["u"][1]) if d < 0 else (cl["u"][0] - face)) <= 0.45]
            if not near:
                continue                                        # εξωτερική πλευρά
            sv.rect(min(m, face), st - TH, max(m, face), st, fill=OVER_C)
            nb = min(near, key=lambda cl: (face - cl["u"][1]) if d < 0 else (cl["u"][0] - face))
            gap = (face - nb["u"][1]) if d < 0 else (nb["u"][0] - face)
            zt = nb["level"] if gap < 0.02 else cut.slab_bot(face + d * 0.03)
            if zt > st + 0.02:
                ua, ub = (face - TH, face) if d < 0 else (face, face + TH)
                sv.rect(ua, st - TH, ub, zt, fill=OVER_C)
            cut.under.append(dict(u=face, z=st, beam=bm["name"], d=d, z1=zt))
    # ---------------- μονάδες κλιματισμού (μόνο στις ανόψεις – SHOW_UNITS)
    if not wall_mode and SHOW_UNITS:
        for un in cut.units:
            a, b = un["u"]
            if un["kind"] == "duct":
                zt = cut.slab_bot((a + b) / 2) - getattr(A, "HANG", 0.01)
                z0 = zt - un["h"]
            else:
                z0 = un["bottom"]; zt = z0 + un["h"]
            sv.rect(a, z0, b, zt, fill=(0.86, 0.92, 0.98), stroke=UNIT_C, lw=0.6)
            sv.text((a + b) / 2, (z0 + zt) / 2, un["id"], size=4.6, color=UNIT_C, font="Inter-SemiBold")
    # ---------------- ΕΤΙΚΕΤΕΣ
    # δοκοί
    for b_ in cut.beams:
        a, b = b_["u"]; m = (a + b) / 2
        zt = cut.slab_top(m)
        if (b - a) * k >= 20:
            # R31 (Γιάννης 11/12/2026: «γενικά δείχνε και ύψη των δοκών»): όνομα · πλάτος/ύψος · κάτω παρειά από το τελικό δάπεδο
            mid = (b_["soffit"] + zt) / 2
            if (zt - b_["soffit"]) * k >= 27:
                sv.text(m, mid + 0.095, b_["name"], size=4.6, font="Inter-SemiBold", color=DARK, bg=True)
                sv.text(m, mid + 0.005, b_["sec"], size=4.2, color=DARK, bg=True)
                sv.text(m, mid - 0.085, "κ.π. " + fmt(b_["soffit"]), size=3.7 if (b - a) * k < 30 else 4.0, color=DARK, font="Inter-Medium", bg=True)
            else:
                sv.text(m, mid + 0.045, b_["name"], size=4.6, font="Inter-SemiBold", color=DARK, bg=True)
                sv.text(m, mid - 0.06, "%s · κ.π. %s" % (b_["sec"], fmt(b_["soffit"])) if (b - a) * k >= 60 else b_["sec"], size=4.2, color=DARK, bg=True)
        else:
            sv.text(m, (b_["soffit"] + zt) / 2, "%s %s" % (b_["name"], b_["sec"]), size=4.0, font="Inter-SemiBold", color=DARK, bg=True, rot=90)
    # πλάκες
    seen = []
    for d in cut.zones:
        a, b = d["u"]
        segs = [a] + [x for x in bs if a < x < b] + [b]
        for p, q in zip(segs, segs[1:]):
            m = (p + q) / 2
            nm = cut.slab_name(m)
            if not nm or any(bb["u"][0] - EPS <= m <= bb["u"][1] + EPS for bb in cut.beams) or (q - p) * k < 60:
                continue
            if any(abs(m - s_) < 1.6 and n_ == nm for s_, n_ in seen):
                continue
            seen.append((m, nm))
            zc = (cut.slab_bot(m) + cut.slab_top(m)) / 2
            alt = _slab_alt(A, mode).get(nm)          # R35: η ίδια πλάκα με άλλο πάχος σε άλλον όροφο του τυπικού (Α΄ Π8 h24 …)
            sv.text(m, zc, "πλάκα %s · κάτω παρειά %s" % (getattr(A, "SLAB_LABELS", {}).get(nm, nm), fmt(cut.slab_bot(m))) + (" (%s: %s · %s)" % (alt[0], alt[1], fmt(alt[2])) if alt else ""),
                    size=4.2, color=DARK, bg=True)
    return cut, sv, ceils, wl


LED_C = (0.95, 0.58, 0.05)           # ταινία LED
SLOT_C = (0.20, 0.40, 0.75)          # πλαίσιο στομίου κλιματισμού


def _draw_cove(sv, cc, end, L, hi, col_lo, col_hi, TH, wall_mode):
    """Σκοτία στο κούτελο (12/12/2026): το κούτελο σταματά cv["h"] κάτω από την ψηλή οροφή· η ψηλή οροφή συνεχίζει cv["d"] πίσω του· πλάτη με το άνοιγμα του στομίου·
    ταινία LED στον πάτο, πίσω από το κούτελο. end = u της όψης του κούτελου · L / hi = χαμηλή / ψηλή στάθμη."""
    cv, sg = cc["cv"], cc["into"]
    zf = hi - cv["h"]
    ub = end + sg * cv["d"]
    a_, b_ = sorted((end, ub))
    lw = 1.1 if not wall_mode else 0.7
    sv.rect(a_, L + TH, b_, hi, fill=(1, 1, 1))                                            # το εσωτερικό της σκοτίας = αέρας του χώρου
    sv.rect(end - TH / 2, L, end + TH / 2, zf, fill=col_lo); sv.line(end, L, end, zf, color=col_lo, lw=lw)      # κούτελο
    sv.rect(a_, hi, b_, hi + TH, fill=col_hi); sv.line(a_, hi, b_, hi, color=col_hi, lw=lw)                    # η ψηλή οροφή πάνω από τη σκοτία
    z0, z1 = cc.get("slot") or (None, None)
    for p_, q_ in ([(L + TH, hi + TH)] if z0 is None else [(L + TH, z0), (z1, hi + TH)]):
        if q_ - p_ > 0.003:
            sv.rect(ub - TH / 2, p_, ub + TH / 2, q_, fill=col_lo); sv.line(ub, p_, ub, q_, color=col_lo, lw=lw)   # πλάτη της σκοτίας
    if z0 is not None:
        sv.rect(ub - 0.012, z0, ub + 0.012, z1, fill=(0.86, 0.92, 0.98), stroke=SLOT_C, lw=0.45)                   # άνοιγμα / πλαίσιο του στομίου
    X, Y = sv.P(end + sg * 0.032, L + TH + 0.012)
    sv.c.setFillColorRGB(*LED_C); sv.c.circle(X, Y, 1.5, stroke=0, fill=1)                                         # ταινία LED


def _pale(col, t=0.55):
    return tuple(c_ + (1 - c_) * t for c_ in col)


def _courses(sv, a, b, z0, z1, step, strong):
    col = (0.55, 0.30, 0.20) if strong else (0.75, 0.62, 0.55)
    z = z0 + step
    while z < z1 - 0.01:
        sv.line(a, z, b, z, color=col, lw=0.2)
        z += step


def annotate(c, A, cut, sv, ceils, wl, mode="ceil"):
    """Στάθμες, κενά, ονόματα χώρων, αλυσίδες."""
    k = sv.k
    u0, u1 = cut.span
    F = cut.fill
    wall_mode = mode == "wall"
    spec = cut.spec
    # ---- στάθμες ψευδοροφής (κάτω από κάθε τμήμα) + κενό
    rows = []
    for cl in ceils:
        a, b = cl["u"]; L = cl["level"]; z = cl["z"]; m = (a + b) / 2
        st = min(cut.soffit(a + 0.01), cut.soffit(m), cut.soffit(b - 0.01))
        s = A.LEVEL_FMT(L) if hasattr(A, "LEVEL_FMT") else fmt(L)
        alt_l = getattr(A, "LEVEL_ALT", {}).get(z["id"]) if wall_mode else None     # R36: τομές τοιχοποιιών Α΄ · Β΄ · Γ΄ – η στάθμη του καθιστικού του Α΄
        if alt_l:
            s += " (%s %s)" % (alt_l[0], fmt(alt_l[1]))
        size = 6.2 if not wall_mode else 4.8
        w = sv.tw(s, size, "Inter-Bold") + 0.06
        if b - a >= w:
            _level_tag(sv, m, L, s, size=size, color=DARK if not wall_mode else (0.40, 0.36, 0.30))
            if not wall_mode:
                void = cut.slab_bot(m) - L
                sub = "κενό %s cm" % cm(void) if not any(bb["u"][0] - EPS <= m <= bb["u"][1] + EPS for bb in cut.beams) else "κάτω από δοκό"
                alt = _slab_alt(A, mode).get(cut.slab_name(m))      # R35: κενό και στον όροφο με την άλλη πλάκα (Α΄ 31 cm) · R36: στις ανόψεις μόνο ο Γ΄
                if alt and sub.startswith("κενό"):
                    sub += " (%s %s)" % (alt[0], cm(alt[2] - L))
                if b - a >= sv.tw(sub, 4.2) + 0.04:
                    sv.text(m, L - 0.235, sub, size=4.2, color=GREY, bg=True)
        else:
            rows.append((m, L, s, cl))
    # στενά τμήματα (σανίδες κάτω από δοκό, κούτελα): διαδοχικά με την ίδια στάθμη → ΜΙΑ ένδειξη με οδηγό, κλιμακωτά
    groups = []
    for m, L, s, cl in rows:
        g = groups[-1] if groups else None
        if g and abs(g["L"] - L) < 1e-6 and cl["u"][0] - g["b"] < 0.12:
            g["b"] = cl["u"][1]; g["names"].append(_short(cl["z"]))
        else:
            groups.append(dict(a=cl["u"][0], b=cl["u"][1], L=L, s=s, names=[_short(cl["z"])]))
    for j, g in enumerate(groups):
        m = (g["a"] + g["b"]) / 2; L = g["L"]
        names = []
        for n_ in g["names"]:
            if n_ not in names:
                names.append(n_)
        sub = " + ".join(names)
        size = 5.4 if not wall_mode else 4.4
        zt = None
        for dz in (0.30, 0.44, 0.58, 0.72):                      # πρώτη ελεύθερη θέση κάτω από τη γυψοσανίδα
            r1 = sv.text_rect(m, L - dz, g["s"], size, "Inter-Bold")
            r2 = sv.text_rect(m, L - dz - 0.105, sub, 3.9) if not wall_mode else r1
            if sv.free(r1, 0.02) and sv.free(r2, 0.02):
                zt = L - dz; break
        zt = zt if zt is not None else L - 0.30 - 0.14 * (j % 3)
        sv.line(m, L, m, zt + 0.05, color=GREY, lw=0.35)
        X, Y = sv.P(m, L); c.setFillColorRGB(*DARK); c.circle(X, Y, 1.0, stroke=0, fill=1)
        sv.text(m, zt, g["s"], size=size, font="Inter-Bold", color=DARK if not wall_mode else (0.40, 0.36, 0.30), bg=True)
        if not wall_mode:
            sv.text(m, zt - 0.105, sub, size=3.9, color=GREY, bg=True)
    # μετώπες: ύψος του κατακόρυφου σκαλοπατιού ανάμεσα σε δύο στάθμες
    if not wall_mode:
        for c0, c1 in zip(ceils, ceils[1:]):
            if abs(c0["u"][1] - c1["u"][0]) < 0.004 and abs(c0["level"] - c1["level"]) >= 0.045 and not cut.is_solid(c0["u"][1]):
                lo, hi = sorted((c0["level"], c1["level"]))
                uu = c0["u"][1] + (0.07 if c1["level"] > c0["level"] else -0.07)       # από την πλευρά της ψηλότερης οροφής
                txt = "μετώπη %s cm" % cm(hi - lo)
                _cc = next((q for q in cut.coves if abs(q["u"] - c0["u"][1]) < 0.006), None)
                if _cc:
                    txt = "κούτελο %s cm + σκοτία %s × %s cm" % (cm(hi - lo - _cc["cv"]["h"]), cm(_cc["cv"]["h"]), cm(_cc["cv"]["d"]))
                r = sv.text_rect(uu, lo - 0.02 - sv.tw(txt, 4.0) / 2, txt, 4.0, rot=90)
                if sv.free(r, 0.01):
                    sv.text(uu, lo - 0.02 - sv.tw(txt, 4.0) / 2, txt, size=4.0, color=_board_col(c0["z"]), rot=90, bg=True)
    # εμφανής πλάκα (σοφίτα): στάθμη κάτω παρειάς στα άκρα κάθε τμήματος
    for ex in cut.exposed():
        a, b = ex["u"]
        pts = [a + 0.30, b - 0.30] if (b - a) > 1.6 and abs(cut.slab_bot(a) - cut.slab_bot(b)) > 0.03 else [(a + b) / 2]
        for uu in pts:
            L = cut.slab_bot(uu)
            _level_tag(sv, uu, L, fmt(L), size=5.6)
        if (b - a) * k > 110 and not wall_mode:
            sv.text((a + b) / 2, cut.slab_bot((a + b) / 2) - 0.36, "εμφανής πλάκα – χωρίς γυψοσανίδα", size=4.4, color=GREY, bg=True)
    # ---- ονόματα χώρων (στο μέσο κάθε «φατνώματος» ανάμεσα σε τοίχους)
    for a, b in cut.bays():
        best = None
        for d in cut.zones:
            z = d["z"]
            if z.get("box") or z.get("beam_board"):
                continue
            ov = min(b, d["u"][1]) - max(a, d["u"][0])
            if ov > 0.3 and (best is None or ov > best[0]):
                best = (ov, z)
        names = []
        spans = {}
        for d in cut.zones:
            z = d["z"]
            if z.get("box") or z.get("beam_board"):
                continue
            p, q = max(a, d["u"][0]), min(b, d["u"][1])
            if q - p > 0.02:
                k_ = id(z)
                spans[k_] = (min(p, spans[k_][0]), max(q, spans[k_][1]), z) if k_ in spans else (p, q, z)
        taken = []
        for p, q, z in sorted(spans.values(), key=lambda t: t[1] - t[0]):
            if q - p <= 0.55:
                continue
            if any(min(q, t1) - max(p, t0) > 0.5 * (min(q - p, t1 - t0)) for t0, t1 in taken):
                free_ = tomes_sub((p, q), taken)
                free_ = [f for f in free_ if f[1] - f[0] > 0.55]
                if not free_:
                    continue
                p, q = max(free_, key=lambda f: f[1] - f[0])
            taken.append((p, q))
            names.append(((p + q) / 2, q - p, z))
        for m, wdt, z in names:
            nm = z.get("sec_name") or z["room"].split(" (")[0]
            size = 5.6
            while size > 4.0 and sv.tw(nm, size, "Inter-SemiBold") > wdt - 0.10:
                size -= 0.4
            if sv.tw(nm, size, "Inter-SemiBold") > wdt - 0.06:
                parts = nm.replace(" – ", " –\n").replace(" / ", " /\n").split("\n")
                for i_, pt in enumerate(parts):
                    sv.text(m, 1.52 - i_ * 0.11, pt, size=4.4, font="Inter-SemiBold", color=(0.30, 0.30, 0.34), bg=True)
            else:
                sv.text(m, 1.50, nm, size=size, font="Inter-SemiBold", color=(0.30, 0.30, 0.34), bg=True)
    # ---- ανοίγματα
    for o in cut.opens:
        a, b = o["u"]; m = (a + b) / 2
        head = o.get("head")
        st = cut.soffit(m)
        head = st if head is None else min(head, st)
        if o.get("label"):
            side = o.get("lab_side", 1)
            xx = (b + 0.05) if side > 0 else (a - 0.05)
            sv.text(xx, o.get("lab_z", 1.05), o["label"], size=4.8, font="Inter-Medium", color=WIN_C if o.get("win") else DARK, anchor="l" if side > 0 else "r", bg=True)
        if not o.get("auto"):
            sv.text(m, head - 0.07, fmt(head), size=4.2, font="Inter-SemiBold", color=WIN_C if o.get("win") else DARK, bg=True)
            if o.get("sill", 0) > 0.02:
                sv.text(m, o["sill"] + 0.07, fmt(o["sill"]), size=4.2, font="Inter-SemiBold", color=WIN_C if o.get("win") else DARK, bg=True)
    # ---- τοίχοι: κωδικός (+ ύψος στο φύλλο τοιχοποιιών) κάτω από το δάπεδο, κλιμακωτά
    zl = -F - SLAB_FLOOR_SHOW - 0.10
    last = [-9, -9, -9]
    for w in sorted(wl, key=lambda d: d["u"]):
        s = w["id"] if not wall_mode else "%s · %s" % (w["id"], fmt(w["h"], False)) + (" (%s %s)" % (w["alt"][0], fmt(w["alt"][1], False)) if w.get("alt") else "")
        size = 4.4
        tw = sv.tw(s, size, "Inter-SemiBold") + 0.06
        row = 0
        while row < 2 and w["u"] - tw / 2 < last[row] + 0.03:
            row += 1
        last[row] = w["u"] + tw / 2
        zz = zl - row * 0.125
        sv.line(w["u"], -F - SLAB_FLOOR_SHOW, w["u"], zz + 0.05, color=GREY, lw=0.3)
        sv.text(w["u"], zz, s, size=size, font="Inter-SemiBold", color=DARK, bg=True)
    # ---- οριζόντια αλυσίδα: παρειές τοίχων / αλλαγές στάθμης
    zd = zl - 2 * 0.125 - 0.10
    pts = {u0, u1}
    if wall_mode:
        for a, b in cut.solids:
            pts.update((a, b))
    else:
        for cl in ceils:
            pts.update(cl["u"])
        for ex in cut.exposed():
            pts.update(ex["u"])
    pts = sorted(pts)
    keep = [pts[0]]
    for p in pts[1:]:
        if p - keep[-1] > 0.045:
            keep.append(p)
    sv.dim_h(zd, keep, size=4.4, side=1)
    # ---- κατακόρυφες στάθμες στα άκρα
    ul = u0 - 0.10
    c.setFont("Inter", 4.4)
    for zz, lab in ((0.0, "±0,00 τελικό δάπεδο"), (-F, "%s άνω στάθμη πλάκας" % fmt(-F)), (cut.slab_top(u0 + 0.01), "%s άνω στάθμη πλάκας" % fmt(cut.slab_top(u0 + 0.01)))):
        sv.line(u0 - 0.06, zz, u0, zz, color=DARK, lw=0.4)
        sv.text(ul, zz, lab, size=4.2, color=DARK, anchor="r")
    return


# ------------------------------------------------------------------ σήμανση τομών στην κάτοψη
SEC_C = (0.70, 0.08, 0.10)


def mark_sections(v, specs, size=7.0, tail=0.35, only_ends=False):
    """Ίχνη τομών πάνω σε κάτοψη (View): γραμμή αξονική + βέλη θέασης + γράμμα στα άκρα."""
    c = v.c
    for sp in specs:
        a, b = sp["span"]
        a, b = sp.get("mark", (a - tail, b + tail))          # mark = θέση των δύο άκρων του ίχνους (όταν το άκρο της τομής πέφτει πάνω σε κείμενο της κάτοψης)
        at = sp["at"]
        let = sp["id"].split("-")[0]
        if sp["axis"] == "y":
            p0, p1 = (a, at), (b, at); look = (0, -1)
        else:
            p0, p1 = (at, a), (at, b); look = (1, 0)
        if only_ends:
            for p, q in ((p0, 1), (p1, -1)):
                dx, dy = ((p1[0] - p0[0]), (p1[1] - p0[1]))
                L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
                v.line(p[0], p[1], p[0] + q * ux * 0.9, p[1] + q * uy * 0.9, color=SEC_C, lw=1.3)
        else:
            v.line(p0[0], p0[1], p1[0], p1[1], color=SEC_C, lw=0.7, dash=[9, 2.5, 1.5, 2.5])
        for p in (p0, p1):
            v.line(p[0], p[1], p[0] + look[0] * 0.30, p[1] + look[1] * 0.30, color=SEC_C, lw=1.3)
            hx, hy = p[0] + look[0] * 0.30, p[1] + look[1] * 0.30
            X, Y = v.p(hx, hy)
            c.setFillColorRGB(*SEC_C)
            pth = c.beginPath()
            ang = math.atan2(-look[1], look[0])
            for da, r in ((0, 5.0), (2.5, 3.2), (-2.5, 3.2)):
                px, py = X + r * math.cos(ang + da), Y + r * math.sin(ang + da)
                (pth.moveTo if da == 0 else pth.lineTo)(px, py)
            pth.close(); c.drawPath(pth, stroke=0, fill=1)
            ox, oy = -look[0] * 0.22, -look[1] * 0.22
            v.text(p[0] + ox, p[1] + oy, let, size=size, font="Inter-Bold", color=SEC_C, bg=True)


# ------------------------------------------------------------------ φύλλο τομών
def _legend(c, x, y, mode, A, w=150):
    c.setFont("Inter-SemiBold", 6.4); c.setFillColorRGB(*DARK); c.drawString(x, y, "ΥΠΟΜΝΗΜΑ")
    yy = y - 13
    W = A.W

    def row(draw, txt):
        nonlocal yy
        draw(x + 8, yy + 2)
        c.setFont("Inter", 5.2); c.setFillColorRGB(*DARK)
        lines = _wrap(txt, "Inter", 5.2, w - 22)
        for j, l in enumerate(lines):
            c.drawString(x + 22, yy - j * 6.7, l)
        yy -= 6.7 * len(lines) + 4

    def sw(fill, stroke=DARK, hatch=None):
        def f(X, Y):
            c.setFillColorRGB(*fill); c.setStrokeColorRGB(*stroke); c.setLineWidth(0.5); c.rect(X - 7, Y - 3.5, 14, 7, stroke=1, fill=1)
            if hatch:
                c.saveState(); p = c.beginPath(); p.rect(X - 7, Y - 3.5, 14, 7); c.clipPath(p, stroke=0, fill=0)
                c.setStrokeColorRGB(*hatch); c.setLineWidth(0.25)
                for i in range(-3, 6):
                    c.line(X - 7 + i * 3, Y - 3.5, X - 7 + i * 3 + 7, Y + 3.5)
                c.restoreState()
        return f

    def ln(col, lw=1.1, dash=None):
        def f(X, Y):
            c.setStrokeColorRGB(*col); c.setLineWidth(lw); c.setDash(dash or []); c.line(X - 7, Y, X + 7, Y); c.setDash([]); c.setLineWidth(0.5)
        return f
    row(sw(CONC, DARK, CONC_H), "σκυρόδεμα σε τομή: πλάκα · δοκός · κολόνα / τοιχείο")
    if getattr(A, "BEAMS", None):
        row(lambda X, Y: (c.setFont("Inter-SemiBold", 4.4), c.setFillColorRGB(*DARK), c.drawCentredString(X, Y - 1.5, "Δ 30/50")),
            "δοκός: όνομα · πλάτος / ΥΨΟΣ σε cm (το ύψος μαζί με την πλάκα) · κ.π. = κάτω παρειά της από το τελικό δάπεδο")
    row(sw(FILL_C, DARK, (0.80, 0.77, 0.70)), "γέμισμα δαπέδου %s cm – ±0,00 = τελικό δάπεδο" % cm(getattr(A, "FILL", 0.12)))
    if mode == "ceil" and all(z.get("exposed") for z in A.ZONES):
        row(lambda X, Y: (c.setFillColorRGB(*DARK), c.setFont("Inter-Bold", 5.6), c.drawCentredString(X, Y - 2, "▲")),
            "στάθμη κάτω παρειάς της πλάκας από το τελικό δάπεδο – εμφανής πλάκα, καμία ψευδοροφή")
        row(sw(_pale((0.72, 0.80, 0.90)), DARK), "τοίχοι σε τομή (αχνά) – κωδικοί όπως στο τεύχος τοιχοποιιών")
    elif mode == "ceil":
        row(ln(BOARD), "γυψοσανίδα ψευδοροφής – ▼ στάθμη κάτω επιφάνειας από το τελικό δάπεδο")
        if any("ΛΟΥΤΡΟ" in z.get("room", "") or "WC" in z.get("room", "") for z in A.ZONES if not z.get("exposed")):
            row(ln(BOARD_W), "ανθυγρή γυψοσανίδα (λουτρά / WC)")
        row(sw(VOID_F, (0.70, 0.62, 0.50)), "κενό ψευδοροφής («κενό» = από την πλάκα ως τη γυψοσανίδα)")
        if SHOW_UNITS:
            row(sw((0.86, 0.92, 0.98), UNIT_C), "εσωτερική μονάδα κλιματισμού μέσα στο κενό / στον τοίχο")
        row(sw(_pale((0.72, 0.80, 0.90)), DARK), "τοίχοι σε τομή (αχνά) – κωδικοί όπως στο τεύχος τοιχοποιιών")
    else:
        used = []
        for t in getattr(W, "TYPE_ORDER", []):
            if any(w_["type"] == t for w_ in W.WALLS):
                used.append(t)
        for t in used:
            T = W.TYPES[t]
            row(sw(T["fill"], DARK, (0.55, 0.30, 0.20) if t in BRICK_T else None), "%s %s – %s cm" % (t.replace("T", "Τ"), T["name"], ("%g" % (T["thick"] * 100)).replace(".", ",")))
        row(sw(W.ETICS_FILL, (0.60, 0.50, 0.25)), "θερμοπρόσοψη")
        if not all(z.get("exposed") for z in A.ZONES):
            row(ln((0.55, 0.50, 0.42), 0.7), "ψευδοροφή γυψοσανίδας (στάθμη από το τελικό δάπεδο – βλ. τεύχος ανόψεων)")
        row(lambda X, Y: (c.setFont("Inter-SemiBold", 4.6), c.setFillColorRGB(*DARK), c.drawCentredString(X, Y - 1.5, "Τ · 2,92")),
            "κωδικός τοίχου · ύψος τοίχου από την πλάκα του δαπέδου ως την κάτω παρειά πλάκας / δοκού")
    if getattr(A, "BEAMS", None) and (mode != "ceil" or not all(z.get("exposed") for z in A.ZONES)):
        row(sw(OVER_C, OVER_C), "φύλλο γυψοσανίδας του τοίχου που περνά ΜΠΡΟΣΤΑ από τη δοκό, ως την πλάκα (τοίχος / επένδυση περασιά με δοκό)")
    if mode == "ceil" and getattr(A, "BEAMS", None) and not all(z.get("exposed") for z in A.ZONES):
        row(sw(OVER_C, OVER_C), "φύλλο ΚΑΤΩ από τη δοκό στο πρέκι αλουμινίου + στην παρειά της")
    if getattr(A, "COVES", []):
        row(lambda X, Y: (c.setFillColorRGB(*LED_C), c.circle(X, Y, 2.2, stroke=0, fill=1)),
            "σκοτία στο κούτελο της χαμηλής οροφής: κρυφή ταινία LED στον πάτο της, στόμιο κλιματισμού στο βάθος της" + (" – βλ. λεπτομέρεια" if mode == "ceil" else " (βλ. τεύχος ανόψεων)"))
    row(sw((0.93, 0.96, 1.0), WIN_C), "κούφωμα αλουμινίου πάνω στη γραμμή της τομής")
    row(ln(GREY, 0.4, [6, 2, 1.5, 2]), "γραμμή θραύσης – η πλάκα του δαπέδου συνεχίζει")
    return yy


# ------------------------------------------------------------------ λεπτομέρεια: φύλλο γυψοσανίδας μπροστά από τη δοκό
def _inside(poly, x, y):
    n, ins = len(poly), False
    for i in range(n):
        (xa, ya), (xb, yb) = poly[i][:2], poly[(i + 1) % n][:2]
        if (ya > y) != (yb > y) and x < xa + (y - ya) * (xb - xa) / (yb - ya):
            ins = not ins
    return ins


def flush_faces(A):
    """Παρειές τοίχων / επενδύσεων γυψοσανίδας που είναι ΠΕΡΑΣΙΑ με πλαϊνή παρειά δοκού (σε κάτοψη) – για τη σήμανση στις κατόψεις τοιχοποιιών.
    Επιστρέφει [dict(wall, type, beam, seg=((x0, y0), (x1, y1)) πάνω στην παρειά του τοίχου, out=(dx, dy) προς τα έξω)]."""
    W = A.W
    out = []
    for w in W.WALLS:
        if w["type"] not in GYP_T:
            continue
        xs = [q[0] for q in w["pts"]]; ys = [q[1] for q in w["pts"]]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        if len(w["pts"]) != 4:
            continue
        for name, sec, bx0, by0, bx1, by1 in getattr(A, "BEAMS", []):
            ox = min(x1, bx1) - max(x0, bx0); oy = min(y1, by1) - max(y0, by0)
            if ox < 0.02 or oy < 0.02:
                continue
            if (bx1 - bx0) >= (by1 - by0):                       # δοκός Α–Δ: παρειές Β / Ν
                if ox < 0.10:
                    continue
                a, b = max(x0, bx0), min(x1, bx1)
                if abs(y0 - by0) <= FLUSH_TOL:
                    out.append(dict(wall=w["id"], type=w["type"], beam=name, seg=((a, y0), (b, y0)), out=(0, -1)))
                if abs(y1 - by1) <= FLUSH_TOL:
                    out.append(dict(wall=w["id"], type=w["type"], beam=name, seg=((a, y1), (b, y1)), out=(0, 1)))
            else:                                                # δοκός Β–Ν: παρειές Δ / Α
                if oy < 0.10:
                    continue
                a, b = max(y0, by0), min(y1, by1)
                if abs(x0 - bx0) <= FLUSH_TOL:
                    out.append(dict(wall=w["id"], type=w["type"], beam=name, seg=((x0, a), (x0, b)), out=(-1, 0)))
                if abs(x1 - bx1) <= FLUSH_TOL:
                    out.append(dict(wall=w["id"], type=w["type"], beam=name, seg=((x1, a), (x1, b)), out=(1, 0)))
    # παρειά προς το ΕΞΩΤΕΡΙΚΟ του κτηρίου (θερμοπρόσοψη) δεν μετρά
    keep = []
    for f in out:
        (xa, ya), (xb, yb) = f["seg"]
        mx, my = (xa + xb) / 2 + f["out"][0] * 0.03, (ya + yb) / 2 + f["out"][1] * 0.03
        inside_etics = any(_inside(poly, mx, my) for polys in (W.ETICS, getattr(W, "ETICS5", [])) for poly in polys)
        if not inside_etics:
            keep.append(f)
    return keep


def mark_flush(v, A, inset=0.016, lw=1.5, step=3.4):
    """Κουκκίδες κατά μήκος της παρειάς (μέσα στο σώμα του τοίχου) όπου το φύλλο γυψοσανίδας περνά μπροστά από τη δοκό."""
    c = v.c
    c.saveState(); c.setLineCap(1)
    for f in flush_faces(A):
        (xa, ya), (xb, yb) = f["seg"]
        dx, dy = -f["out"][0] * inset, -f["out"][1] * inset
        v.line(xa + dx, ya + dy, xb + dx, yb + dy, color=OVER_C, lw=lw, dash=[0.01, step])
    c.restoreState()


def flush_key(c, x, y):
    """Δείγμα υπομνήματος για τη σήμανση mark_flush (κέντρο στο x, y)."""
    c.saveState(); c.setLineCap(1); c.setStrokeColorRGB(*OVER_C); c.setLineWidth(1.5); c.setDash([0.01, 3.4]); c.line(x - 6, y, x + 7, y); c.restoreState()


DETAIL_H = 232                       # ύψος της λεπτομέρειας σε pt (τίτλος + σχέδιο 1:10 + 3 γραμμές)


def detail_over_beam(c, x, ytop, w=150):
    """Δύο μικρές λεπτομέρειες 1:10 (Α χώρισμα γυψοσανίδας · Β επένδυση πάνω σε τούβλο) – το εξωτερικό φύλλο περνά μπροστά από τη δοκό.
    Επιστρέφει το y του κάτω άκρου."""
    k = 72 / 25.4 * 1000 / 10.0
    c.setFont("Inter-SemiBold", 6.4); c.setFillColorRGB(*DARK); c.drawString(x, ytop - 6, "ΛΕΠΤΟΜΕΡΕΙΑ 1:10")
    c.setFont("Inter", 5.2); c.drawString(x, ytop - 14, "τοίχος περασιά με δοκό – το φύλλο περνά μπροστά")
    WALL_H, BEAM_D, SLAB = 0.16, 0.30, 0.10          # ύψος τοίχου που φαίνεται · δοκός κάτω από την πλάκα · πλάκα (όσο φαίνεται – γραμμή θραύσης επάνω)
    zt = BEAM_D + SLAB
    y0 = ytop - 24 - zt * k                           # σελίδα-y του z = 0 (κάτω παρειά δοκού)
    GYP = (0.80, 0.87, 0.95); STUD = (0.93, 0.93, 0.95); BRK = (0.86, 0.55, 0.40)

    def one(xf, kind):
        """xf = σελίδα-x της παρειάς της δοκού (u = 0)· ο χώρος είναι αριστερά (u < 0)."""
        P = lambda u, z: (xf + u * k, y0 + z * k)

        def box(u0, z0, u1, z1, fill, stroke=DARK, lw=0.4, hatch=None):
            X0, Y0 = P(u0, z0); X1, Y1 = P(u1, z1)
            c.setFillColorRGB(*fill); c.setStrokeColorRGB(*stroke); c.setLineWidth(lw); c.rect(X0, Y0, X1 - X0, Y1 - Y0, stroke=1 if lw else 0, fill=1)
            if hatch:
                c.saveState(); pth = c.beginPath(); pth.rect(X0, Y0, X1 - X0, Y1 - Y0); c.clipPath(pth, stroke=0, fill=0)
                c.setStrokeColorRGB(*hatch); c.setLineWidth(0.25)
                n = int((X1 - X0 + Y1 - Y0) / 3.2) + 2
                for i in range(-n, n):
                    c.line(X0 + i * 3.2, Y0, X0 + i * 3.2 + (Y1 - Y0), Y1)
                c.restoreState()
        ub = 0.135 if kind == "A" else 0.115            # πόσο από τη δοκό φαίνεται (γραμμή θραύσης δεξιά)
        us = -0.065                                    # πλάκα προς τον χώρο
        # σκυρόδεμα: πλάκα + δοκός (ένα σώμα)
        pts = [P(us, BEAM_D), P(0, BEAM_D), P(0, 0), P(ub, 0), P(ub, zt), P(us, zt)]
        c.setFillColorRGB(*CONC); pth = c.beginPath(); pth.moveTo(*pts[0])
        for q in pts[1:]:
            pth.lineTo(*q)
        pth.close(); c.drawPath(pth, stroke=0, fill=1)
        c.saveState(); c.clipPath(pth, stroke=0, fill=0); c.setStrokeColorRGB(*CONC_H); c.setLineWidth(0.25)
        X0, Y0 = P(us, 0); X1, Y1 = P(ub, zt)
        for i in range(-60, 60):
            c.line(X0 + i * 3.4, Y0, X0 + i * 3.4 + (Y1 - Y0), Y1)
        c.restoreState()
        c.setStrokeColorRGB(*DARK); c.setLineWidth(0.8)
        for (a_, b_) in ((pts[0], pts[1]), (pts[1], pts[2]), (pts[2], pts[3])):
            c.line(a_[0], a_[1], b_[0], b_[1])
        c.setLineWidth(0.35); c.setDash([5, 1.6, 1.2, 1.6]); c.setStrokeColorRGB(*GREY)
        c.line(*P(ub, -WALL_H - 0.02), *P(ub, zt + 0.02)); c.line(*P(us, BEAM_D - 0.02), *P(us, zt + 0.02)); c.line(*P(us - 0.01, zt), *P(ub + 0.01, zt)); c.setDash([])
        if kind == "A":                                 # χώρισμα 10 cm: 2 φύλλα · CW 50 · 2 φύλλα
            box(TB, -WALL_H, TB + 0.05, 0, STUD, GREY, 0.3)                       # σκελετός CW 50
            box(TB, -0.035, TB + 0.05, 0, (0.70, 0.70, 0.74), DARK, 0.3)          # οδηγός UW κάτω από τη δοκό
            box(0, -WALL_H, TB, 0, GYP)                                           # εσωτερικό φύλλο: σταματά κάτω από τη δοκό
            box(TB + 0.05, -WALL_H, 2 * TB + 0.05, 0, GYP); box(2 * TB + 0.05, -WALL_H, 3 * TB + 0.05, 0, GYP)
        else:                                           # επένδυση: τούβλο 25 κάτω από δοκό 30 · CW 30 · 2 φύλλα
            box(0.05, -WALL_H, ub, 0, BRK, DARK, 0.4, (0.60, 0.32, 0.22))
            box(TB, -WALL_H, TB + 0.03, 0, STUD, GREY, 0.3)
            box(TB, -0.035, TB + 0.03, 0, (0.70, 0.70, 0.74), DARK, 0.3)
            box(0, -WALL_H, TB, 0, GYP)
        box(-TB, -WALL_H, 0, BEAM_D, OVER_C, OVER_C, 0.3)                          # εξωτερικό φύλλο: ως την πλάκα
        # γραμμή θραύσης κάτω
        c.setStrokeColorRGB(*GREY); c.setLineWidth(0.35); c.setDash([5, 1.6, 1.2, 1.6]); c.line(*P(us, -WALL_H), *P(ub, -WALL_H)); c.setDash([])
        # ενδείξεις
        c.setFillColorRGB(*DARK); c.setFont("Inter-SemiBold", 4.6)
        X, Y = P(ub / 2 + 0.01, BEAM_D / 2); c.drawCentredString(X, Y - 1.5, "δοκός")
        X, Y = P((us + ub) / 2, BEAM_D + SLAB / 2); c.drawCentredString(X, Y - 1.5, "πλάκα")
        c.setFont("Inter-Bold", 5.6); c.setFillColorRGB(*SEC_C)
        X, Y = P(us, zt); c.drawString(X, Y + 3, "Α" if kind == "A" else "Β")
        c.setFont("Inter", 4.6); c.setFillColorRGB(*DARK)
        c.drawString(X + 7, Y + 3, "χώρισμα" if kind == "A" else "επένδυση τούβλου")
        # η παρειά της δοκού = διάσταση της κάτοψης
        c.setStrokeColorRGB(*SEC_C); c.setLineWidth(0.4); c.setDash([1.6, 1.4]); c.line(*P(0, -WALL_H - 0.035), *P(0, 0)); c.setDash([])
        X, Y = P(0, -WALL_H - 0.035)
        c.setFillColorRGB(*SEC_C); c.setFont("Inter-Medium", 4.2); c.drawCentredString(X, Y - 5.5, "παρειά δοκού")
        return P(us, 0)[0], P(ub, 0)[0]
    xa0, xa1 = one(x + 0.065 * k + 2, "A")
    xb0, xb1 = one(xa1 + 10 + 0.065 * k, "B")
    yb = y0 - (WALL_H + 0.035) * k - 14
    rows = [(OVER_C, "εξωτερικό φύλλο: ως την πλάκα"),
            ((0.80, 0.87, 0.95), "εσωτερικό φύλλο + σκελετός: ως τη δοκό"),
            (None, "κάτοψη = παρειά δοκού · πρόσωπο +1,25 cm")]
    for fill, txt in rows:
        if fill:
            c.setFillColorRGB(*fill); c.setStrokeColorRGB(*DARK); c.setLineWidth(0.35); c.rect(x + 1, yb - 2.5, 14, 6, stroke=1, fill=1)
        else:
            c.setStrokeColorRGB(*SEC_C); c.setLineWidth(0.4); c.setDash([1.6, 1.4]); c.line(x + 1, yb + 0.5, x + 15, yb + 0.5); c.setDash([])
        c.setFont("Inter", 5.2); c.setFillColorRGB(*DARK)
        lines = _wrap(txt, "Inter", 5.2, w - 22)
        for j, l in enumerate(lines):
            c.drawString(x + 22, yb - 1.5 - j * 6.7, l)
        yb -= 6.7 * len(lines) + 4
    return yb


# ------------------------------------------------------------------ λεπτομέρεια 1:5: σκοτία με κρυφό φωτισμό και το στόμιο του κλιματιστικού στο κούτελο
COVE_K = 72 / 25.4 * 1000 / 5.0
COVE_SHOW = (0.07, 0.19, 0.035, 0.04)     # πόσο φαίνεται: ψηλή οροφή πριν από το κούτελο · χαμηλή οροφή πίσω του · κάτω από τη χαμηλή στάθμη · πλάκα


def _cove_data(A):
    cv = A.COVES[0]
    zlo = next(z for z in A.ZONES if z["id"] == cv["lo"]); zhi = next(z for z in A.ZONES if z["id"] == cv["hi"])
    soff = A.SLABS[zlo["slab"]]
    slot = next((d_ for d_ in A.DIFFUSERS if d_.get("cove") == cv["id"]), None)
    return cv, zlo["level"], zhi["level"], soff, (tuple(slot["z"]) if slot else None)


def cove_detail_h(A):
    cv, L, hi, soff, slot = _cove_data(A)
    return 26 + (soff + COVE_SHOW[3] - L + COVE_SHOW[2]) * COVE_K + 14 + 5 * 11


def detail_cove(c, A, x, ytop, w=150):
    """Λεπτομέρεια 1:5 της σκοτίας (Γιάννης 12/12/2026: «κρυφό στο κούτελο του aircon και εκεί μέσα το slot»). u = 0 η όψη του κούτελου, u > 0 μέσα στη χαμηλή ζώνη.
    Επιστρέφει το y του κάτω άκρου."""
    cv, L, hi, soff, slot = _cove_data(A)
    k = COVE_K
    ul, ur, zb_, zs_ = COVE_SHOW
    d, h = cv["d"], cv["h"]
    zf = hi - h
    c.setFont("Inter-SemiBold", 6.4); c.setFillColorRGB(*DARK); c.drawString(x, ytop - 6, "ΛΕΠΤΟΜΕΡΕΙΑ 1:5 – ΣΚΟΤΙΑ ΣΤΟ ΚΟΥΤΕΛΟ")
    c.setFont("Inter", 5.2); c.drawString(x, ytop - 14, "κρυφός φωτισμός + στόμιο κλιματισμού μέσα της")
    xf = x + ul * k + 2
    y0 = ytop - 26 - (soff + zs_ - L) * k            # σελίδα-y της χαμηλής στάθμης L
    P = lambda u, z: (xf + u * k, y0 + (z - L) * k)
    GYP = (0.86, 0.80, 0.68); STUD = (0.70, 0.70, 0.74)

    def box(u0, z0, u1, z1, fill, stroke=DARK, lw=0.4):
        X0, Y0 = P(u0, z0); X1, Y1 = P(u1, z1)
        if fill:
            c.setFillColorRGB(*fill)
        c.setStrokeColorRGB(*stroke); c.setLineWidth(lw or 0.1); c.rect(X0, Y0, X1 - X0, Y1 - Y0, stroke=1 if lw else 0, fill=1 if fill else 0)
    # πλάκα
    X0, Y0 = P(-ul, soff); X1, Y1 = P(ur, soff + zs_)
    c.setFillColorRGB(*CONC); c.rect(X0, Y0, X1 - X0, Y1 - Y0, stroke=0, fill=1)
    c.saveState(); pth = c.beginPath(); pth.rect(X0, Y0, X1 - X0, Y1 - Y0); c.clipPath(pth, stroke=0, fill=0)
    c.setStrokeColorRGB(*CONC_H); c.setLineWidth(0.25)
    for i in range(-10, 70):
        c.line(X0 + i * 3.4, Y0, X0 + i * 3.4 + (Y1 - Y0), Y1)
    c.restoreState()
    c.setStrokeColorRGB(*DARK); c.setLineWidth(0.8); c.line(X0, Y0, X1, Y0)
    c.setFont("Inter-Medium", 4.4); c.setFillColorRGB(*DARK); c.drawCentredString((X0 + X1) / 2, (Y0 + Y1) / 2 - 1.5, "πλάκα · κάτω παρειά %s" % fmt(soff))
    # plenum πίσω από το στόμιο (μονωμένο) – ως τη γραμμή θραύσης
    if slot:
        pz0 = L + TB + 0.012
        box(d + TB + 0.006, pz0, ur, min(pz0 + 0.20, soff - 0.01), (0.90, 0.94, 0.99), SLOT_C, 0.4)
        X, Y = P((d + TB + 0.006 + ur) / 2, pz0 + 0.035); c.setFont("Inter", 4.4); c.setFillColorRGB(*SLOT_C); c.drawCentredString(X, Y + 2, "plenum"); c.drawCentredString(X, Y - 4, "ΚΜ1")
    # γυψοσανίδες
    box(-ul, hi, d + TB, hi + TB, GYP)                      # ψηλή οροφή – συνεχίζει πάνω από τη σκοτία
    box(0, L, ur, L + TB, GYP)                              # χαμηλή οροφή (πάτος της σκοτίας)
    box(0, L + TB, TB, zf, GYP)                             # κούτελο
    if slot:
        box(d, L + TB, d + TB, slot[0], GYP); box(d, slot[1], d + TB, hi, GYP)       # πλάτη με το άνοιγμα του στομίου
        box(d - 0.012, slot[0], d + TB + 0.018, slot[1], (0.80, 0.88, 0.97), SLOT_C, 0.5)      # πλαίσιο στομίου
        zm = (slot[0] + slot[1]) / 2
        c.setStrokeColorRGB(*SLOT_C); c.setLineWidth(0.4); c.line(*P(d - 0.012, zm), *P(d + TB + 0.018, zm))
        for zz in ((slot[0] + zm) / 2, (zm + slot[1]) / 2):        # ο αέρας φυσά οριζόντια μέσα από τη σχισμή
            Xa, Ya = P(d - 0.02, zz); Xb, Yb = P(-0.034, zz)
            c.setLineWidth(0.5); c.line(Xa, Ya, Xb, Yb); c.line(Xb, Yb, Xb + 3.5, Yb + 1.8); c.line(Xb, Yb, Xb + 3.5, Yb - 1.8)
    else:
        box(d, L + TB, d + TB, hi, GYP)
    # σκελετός (ενδεικτικά): γωνιά πίσω από το κούτελο και στην πλάτη
    box(TB, L + TB, TB + 0.006, zf - 0.004, STUD, GREY, 0.25)
    # ταινία LED σε προφίλ, στον πάτο πίσω από το κούτελο
    box(TB + 0.012, L + TB, TB + 0.030, L + TB + 0.010, LED_C, (0.60, 0.35, 0.0), 0.3)
    c.setStrokeColorRGB(*LED_C); c.setLineWidth(0.35); c.setDash([1.2, 1.2])
    Xl, Yl = P(TB + 0.021, L + TB + 0.012)
    for ang in (100, 125, 150):
        c.line(Xl, Yl, Xl + 24 * math.cos(math.radians(ang)), Yl + 24 * math.sin(math.radians(ang)))
    c.setDash([])
    # γραμμές θραύσης
    c.setStrokeColorRGB(*GREY); c.setLineWidth(0.35); c.setDash([5, 1.6, 1.2, 1.6])
    c.line(*P(-ul, L - zb_ + 0.01), *P(-ul, soff + zs_)); c.line(*P(ur, L - zb_ + 0.01), *P(ur, soff + zs_)); c.setDash([])
    # διαστάσεις: κούτελο · σχισμή (αριστερά του κούτελου) · βάθος (κάτω από τη χαμηλή οροφή)
    c.setStrokeColorRGB(*DIMC); c.setFillColorRGB(*DIMC); c.setLineWidth(0.35)
    xd = P(-0.052, 0)[0]
    for z0_, z1_, t_ in ((L, zf, "κούτελο %s" % cm(zf - L)), (zf, hi, "σχισμή %s" % cm(h))):
        Ya, Yb = P(0, z0_)[1], P(0, z1_)[1]
        c.line(xd, Ya, xd, Yb)
        for Yt in (Ya, Yb):
            c.line(xd - 2.2, Yt - 2.2, xd + 2.2, Yt + 2.2); c.line(xd, Yt, P(0, 0)[0] - 1, Yt)
        c.saveState(); c.translate(xd - 3, (Ya + Yb) / 2); c.rotate(90); c.setFont("Inter-Medium", 4.6); c.drawCentredString(0, 0, t_); c.restoreState()
    yd = P(0, L - 0.018)[1]
    Xa, Xb = P(0, 0)[0], P(d, 0)[0]
    c.line(Xa, yd, Xb, yd)
    for Xt in (Xa, Xb):
        c.line(Xt - 2.2, yd - 2.2, Xt + 2.2, yd + 2.2); c.line(Xt, yd, Xt, P(0, L)[1] - 1)
    c.setFont("Inter-Medium", 4.6); c.drawCentredString((Xa + Xb) / 2, yd - 6, "βάθος %s" % cm(d))
    # στάθμες
    c.setFillColorRGB(*DARK); c.setFont("Inter-Bold", 5.2)
    X, Y = P(-ul + 0.004, hi + TB); c.drawString(X, Y + 3.5, "▼ %s" % fmt(hi))
    X, Y = P(ur - 0.004, L); c.drawRightString(X, Y - 7, "▼ %s" % fmt(L))
    c.setFont("Inter-Medium", 4.4); c.setFillColorRGB(*GREY)
    X, Y = P(ur - 0.004, L); c.drawRightString(X, Y - 13, "χαμηλή οροφή")
    # αριθμημένα στοιχεία
    marks = [(1, P(TB / 2, (L + zf) / 2 + 0.012)), (2, P(d * 0.62, L + TB + 0.030)), (3, P(TB + 0.021, L + TB + 0.026))]
    if slot:
        marks.append((4, P(d + TB / 2 + 0.003, (slot[0] + slot[1]) / 2 + 0.024)))
    marks.append((5, P(d * 0.5, hi + TB + 0.022)))
    for num, (X, Y) in marks:
        c.setFillColorRGB(1, 1, 1); c.setStrokeColorRGB(*SEC_C); c.setLineWidth(0.5); c.circle(X, Y, 3.6, stroke=1, fill=1)
        c.setFillColorRGB(*SEC_C); c.setFont("Inter-Bold", 4.8); c.drawCentredString(X, Y - 1.7, str(num))
    yb = P(0, L - zb_)[1] - 14
    rows = [(1, "κούτελο %s cm: %s → %s" % (cm(zf - L), fmt(L), fmt(zf))),
            (2, "σκοτία: σχισμή %s cm × βάθος %s cm, ως την οροφή %s" % (cm(h), cm(d), fmt(hi))),
            (3, "ταινία LED 24 V σε προφίλ, στον πάτο πίσω από το κούτελο"),
            (4, "στόμιο κλιματισμού στο βάθος, %s…%s – φυσά οριζόντια" % (fmt(slot[0]), fmt(slot[1])) if slot else "πλάτη της σκοτίας"),
            (5, "η ψηλή οροφή συνεχίζει %s cm πάνω από τη σκοτία" % cm(d))]
    for num, txt in rows:
        c.setFillColorRGB(1, 1, 1); c.setStrokeColorRGB(*SEC_C); c.setLineWidth(0.5); c.circle(x + 5, yb + 1.6, 3.4, stroke=1, fill=1)
        c.setFillColorRGB(*SEC_C); c.setFont("Inter-Bold", 4.6); c.drawCentredString(x + 5, yb, str(num))
        c.setFont("Inter", 5.0); c.setFillColorRGB(*DARK)
        lines = _wrap(txt, "Inter", 5.0, w - 14)
        for j, l in enumerate(lines):
            c.drawString(x + 13, yb - j * 6.4, l)
        yb -= 6.4 * len(lines) + 3.2
    return yb


def _wrap(s, font, size, w):
    out, cur = [], ""
    for wd in s.split(" "):
        t = (cur + " " + wd).strip()
        if pdfmetrics.stringWidth(t, font, size) > w and cur:
            out.append(cur); cur = wd
        else:
            cur = t
    return out + [cur]


LOOK = {"y": "βλέπουμε προς ΒΟΡΡΑ", "x": "βλέπουμε προς ΑΝΑΤΟΛΗ"}
ENDS = {"y": ("Δ", "Α"), "x": ("Β", "Ν")}


def fit_scale(A, specs, width=930.0, height=712.0):
    """Η μεγαλύτερη κλίμακα που χωρά τις τομές του φύλλου (ίδια για όλες)."""
    for sc in SCALES:
        k = 72 / 25.4 * 1000 / sc
        if any((sp["span"][1] - sp["span"][0]) * k > width for sp in specs):
            continue
        tot = 0
        for sp in specs:
            zt = _ztop(A, sp)
            tot += (zt + getattr(A, "FILL", 0.12) + SLAB_FLOOR_SHOW) * k + 16 + BELOW
        if tot <= height:
            return sc
    return SCALES[-1]


def _ztop(A, sp):
    if hasattr(A, "SLAB_FN"):
        ax = sp["axis"]
        return max(A.SLAB_FN(*_pt(ax, sp["at"], u)) for u in sp["span"]) + getattr(A, "SLAB_H", 0.20) + ABOVE
    return A.TOP_SLAB + ABOVE


def sheet_sections(c, A, no, specs, mode="ceil", total=None, theme=None, sub=None, floor=None, base=None, rev=None, date=None, key_plan=None):
    """Ένα φύλλο A3 με τις τομές specs τη μία κάτω από την άλλη."""
    sc = fit_scale(A, specs)
    k = 72 / 25.4 * 1000 / sc
    F = getattr(A, "FILL", 0.12)
    ytop = 812.0
    for sp in specs:
        zt = _ztop(A, sp)
        hgt = (zt + F + SLAB_FLOOR_SHOW) * k
        L = (sp["span"][1] - sp["span"][0]) * k
        X0 = 96 + max(0.0, (900 - L) / 2) * 0 + 0
        # τίτλος τομής
        e0, e1 = ENDS[sp["axis"]]
        c.setFillColorRGB(*SEC_C); c.setFont("Inter-Bold", 10.5); c.drawString(40, ytop - 9, "ΤΟΜΗ %s" % sp["id"])
        tw = pdfmetrics.stringWidth("ΤΟΜΗ %s" % sp["id"], "Inter-Bold", 10.5)
        c.setFillColorRGB(*DARK); c.setFont("Inter", 6.2)
        c.drawString(40 + tw + 10, ytop - 8.5, "%s  ·  %s  ·  κλίμακα 1:%d" % (sp.get("title", ""), LOOK[sp["axis"]], sc))
        Y0 = ytop - 16 - zt * k                    # σελίδα-y του z = 0
        cut, sv, ceils, wl = draw_section(c, A, sp, X0, Y0, k, mode)
        annotate(c, A, cut, sv, ceils, wl, mode)
        # άκρα: προσανατολισμός
        c.setFont("Inter-Bold", 9); c.setFillColorRGB(*SEC_C)
        c.drawCentredString(X0 - 16, Y0 + 1.50 * k - 3, e0); c.drawCentredString(X0 + L + 16, Y0 + 1.50 * k - 3, e1)
        ytop = Y0 - (F + SLAB_FLOOR_SHOW) * k - BELOW
    # δεξιά στήλη: κάτοψη-κλειδί + υπόμνημα
    yk = 800
    if key_plan:
        yk = key_plan(c, 1016, 806, 150, specs)
    yl = _legend(c, 1016, yk - 14, mode, A)
    if mode == "wall" and getattr(A, "BEAMS", None):        # λεπτομέρεια «φύλλο μπροστά από τη δοκό» κάτω από το υπόμνημα
        if yl - 14 - DETAIL_H < 96:
            raise SystemExit("τομές %s: η λεπτομέρεια «φύλλο μπροστά από τη δοκό» δεν χωρά κάτω από το υπόμνημα (λείπουν %.0f pt)" % (no, 96 - (yl - 14 - DETAIL_H)))
        detail_over_beam(c, 1016, yl - 14)
    if mode == "ceil" and getattr(A, "COVES", []) and any(Cut(A, sp).coves for sp in specs):      # λεπτομέρεια της σκοτίας κάτω από το υπόμνημα
        _h = cove_detail_h(A)
        if yl - 16 - _h < 96:
            raise SystemExit("τομές %s: η λεπτομέρεια της σκοτίας δεν χωρά κάτω από το υπόμνημα (λείπουν %.0f pt)" % (no, 96 - (yl - 16 - _h)))
        detail_cove(c, A, 1016, yl - 16)
    frame_and_title(c, no, theme or "ΤΥΠΙΚΕΣ ΤΟΜΕΣ", sub or "", floor or A.SHEET_FLOOR, base or A.BASE_TXT, "1:%d · A3" % sc,
                    rev or A.REV, date or A.DATE, total=total)
    return sc


def key_plan_fn(A, sheet_t01, all_specs=None):
    """Μικρή κάτοψη-κλειδί (τοίχοι + ίχνη τομών) για τη δεξιά στήλη."""
    W = A.W

    def f(c, x, y, w, specs):
        xs = [q[0] for poly in W.COLS for q in poly] + [q[0] for w_ in W.WALLS for q in w_["pts"]]
        ys = [q[1] for poly in W.COLS for q in poly] + [q[1] for w_ in W.WALLS for q in w_["pts"]]
        x0, x1, y0, y1 = min(xs) - 0.9, max(xs) + 0.9, min(ys) - 0.9, max(ys) + 0.9
        s = w / (x1 - x0)
        h = (y1 - y0) * s
        v = View(c, x - x0 * s, PAGE_H - y - y0 * s, s)
        c.setFont("Inter-SemiBold", 6.4); c.setFillColorRGB(*DARK); c.drawString(x, y + 2, "ΘΕΣΗ ΤΟΜΩΝ")
        for poly in W.COLS:
            v.poly(poly, fill=(0.40, 0.40, 0.43))
        for w_ in W.WALLS:
            v.poly(w_["pts"], fill=(0.55, 0.55, 0.58), stroke=(0.55, 0.55, 0.58), lw=0.5)
        cur = {sp["id"] for sp in specs}
        for sp in (all_specs or specs):
            if sp["id"] not in cur:
                a, b = sp["span"]; at = sp["at"]
                p0, p1 = ((a, at), (b, at)) if sp["axis"] == "y" else ((at, a), (at, b))
                v.line(p0[0], p0[1], p1[0], p1[1], color=(0.75, 0.60, 0.60), lw=0.4, dash=[3, 1.5])
        mark_sections(v, specs, size=5.6, tail=0.45)
        return y - h - 6
    return f


def beam_under(A):
    """R39: κάτοψη – τα κομμάτια κάτω παρειάς δοκού πάνω από κούφωμα αλουμινίου (εκεί περνά φύλλο γυψοσανίδας κολλητά κάτω από τη δοκό).
    Επιστρέφει [dict(beam, sec, soffit, rect)]."""
    out = []
    for poly in A.W.WINS:
        xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
        wx0, wy0, wx1, wy1 = min(xs), min(ys), max(xs), max(ys)
        for (bn, sec, x0, y0, x1, y1) in A.BEAMS:
            ax0, ay0, ax1, ay1 = max(wx0, x0), max(wy0, y0), min(wx1, x1), min(wy1, y1)
            if ax1 - ax0 > 0.02 and ay1 - ay0 > 0.02:
                horiz = (wx1 - wx0) > (wy1 - wy0)
                r = (ax0, y0, ax1, y1) if horiz else (x0, ay0, x1, ay1)        # όλο το πλάτος της δοκού, στο μήκος του κουφώματος
                out.append(dict(beam=bn, sec=sec, soffit=A.beam_soffit(sec), rect=r))
    return out
