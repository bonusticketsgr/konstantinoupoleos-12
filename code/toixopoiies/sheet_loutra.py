"""Φύλλο «ΤΟΙΧΟΙ ΛΟΥΤΡΩΝ – ΠΩΣ ΧΤΙΖΟΝΤΑΙ ΚΑΘ' ΥΨΟΣ» (R48 – Γιάννης 18/12/2026: «τις τοιχοποιίες στο λουτρό πρέπει να δείχνουμε πώς γίνεται,
μέχρι ένα ύψος είναι έτσι όπως λες»). Τυπικός όροφος (Α΄ · Β΄ · Γ΄) και Δ΄ – ίδια λουτρά.

Όλα διαβάζονται από το μοντέλο λουτρών (code/loutra/lt_typ.py: όψεις «Δ» του Λ1 και «Α» του Λ2 – εσοχές / ντουλάπια / καθρέπτες με u, z) και από τα
μοντέλα τοιχοποιιών (πάχη / στρώσεις των τύπων Τ7 · Τ2N, VAN_X / VAN_Y0). Στάθμες από το ΤΕΛΙΚΟ δάπεδο (γέμισμα 12).
ΚΑΝΟΝΑΣ ΥΨΟΥΣ (ορίζεται εδώ, NICHE_TOP): η εσοχή του νιπτήρα (τοίχος 10 cm) χτίζεται ως το +2,40 = άνω άκρο πλακιδίου· από εκεί και πάνω ο τοίχος
είναι πάλι ο κανονικός Τ7 25 cm ως την πλάκα (υπέρθυρο UA 50 στο +2,40)."""
import os, sys
from draw import PAGE_W, PAGE_H, DARK, GREY, frame_and_title

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "loutra"))
import lt_typ as LT

MM = 72 / 25.4
NICHE_TOP = LT.HT                 # +2,40: ως εδώ ο τοίχος 10 cm πίσω από τον νιπτήρα – από πάνω Τ7 25
SLAB = 2.80                       # κάτω παρειά πλάκας Π3 h18 από το τελικό δάπεδο (Α΄ · Γ΄: h15 → +2,83)
FILL = 0.12
T7 = 0.25
# στρώσεις Τ7 από την πίσω πλευρά (t = 0) ως την παρειά του λουτρού (t = 0,25)
L_T7 = [("gyp", 0.0, 0.025), ("cw30", 0.025, 0.055), ("gap", 0.055, 0.175), ("cw50", 0.175, 0.225), ("gypw", 0.225, 0.25)]
COL = dict(gyp=(0.90, 0.90, 0.86), gypw=(0.80, 0.90, 0.80), cw30=(0.86, 0.87, 0.90), cw50=(0.86, 0.87, 0.90), gap=(1, 1, 1))
PURP = (0.62, 0.45, 0.75); PALE = (0.90, 0.85, 0.94); THIN = (0.80, 0.86, 0.93); CONC = (0.70, 0.70, 0.74); TILE = (0.78, 0.62, 0.42)
MAG = (0.70, 0.10, 0.45); BLUE = (0.16, 0.36, 0.70)


def f(v, d=2):
    return ("%+.*f" % (d, v)).replace(".", ",") if d == 2 else ("%.*f" % (d, v)).replace(".", ",")


def cmt(v):
    return ("%g" % round(v * 100, 2)).replace(".", ",")


class V:
    def __init__(self, c, x0, y0, k):
        self.c, self.x0, self.y0, self.k = c, x0, y0, k

    def P(self, u, z):
        return self.x0 + u * self.k, self.y0 + z * self.k

    def rect(self, u0, z0, u1, z1, fill=None, stroke=DARK, lw=0.5, dash=None):
        c = self.c; c.saveState()
        if fill: c.setFillColorRGB(*fill)
        if stroke: c.setStrokeColorRGB(*stroke); c.setLineWidth(lw)
        if dash: c.setDash(dash)
        X0, Y0 = self.P(u0, z0); X1, Y1 = self.P(u1, z1)
        c.rect(X0, Y0, X1 - X0, Y1 - Y0, stroke=1 if stroke else 0, fill=1 if fill else 0); c.restoreState()

    def line(self, u0, z0, u1, z1, col=DARK, lw=0.5, dash=None):
        c = self.c; c.saveState(); c.setStrokeColorRGB(*col); c.setLineWidth(lw)
        if dash: c.setDash(dash)
        c.line(*self.P(u0, z0), *self.P(u1, z1)); c.restoreState()

    def text(self, u, z, s, size=5.6, font="Inter", col=DARK, anchor="c", rot=0, dx=0, dy=0, bg=False):
        c = self.c; X, Y = self.P(u, z); X += dx; Y += dy
        c.saveState(); c.translate(X, Y); c.rotate(rot); c.setFont(font, size)
        w = c.stringWidth(s, font, size)
        ox = -w / 2 if anchor == "c" else (0 if anchor == "l" else -w)
        if bg:
            c.setFillColorRGB(1, 1, 1); c.rect(ox - 1.2, -1.6, w + 2.4, size + 1.4, stroke=0, fill=1)
        c.setFillColorRGB(*col); c.drawString(ox, 0, s); c.restoreState()

    def level(self, u, z, side=-1, txt=None, col=DARK):
        """Σύμβολο στάθμης στο άκρο u, με γραμμή προς τα έξω."""
        c = self.c; X, Y = self.P(u, z)
        c.saveState(); c.setStrokeColorRGB(*col); c.setLineWidth(0.4); c.line(X, Y, X + side * 26, Y); c.restoreState()
        self.text(u, z, txt or f(z), size=5.8, font="Inter-SemiBold", col=col, anchor="r" if side < 0 else "l", dx=side * 4, dy=1.5)

    def dim_h(self, z, us, dy=-12):
        c = self.c; c.saveState(); c.setStrokeColorRGB(*DARK); c.setLineWidth(0.4)
        Y = self.P(0, z)[1] + dy
        c.line(self.P(us[0], 0)[0], Y, self.P(us[-1], 0)[0], Y)
        for u in us:
            X = self.P(u, 0)[0]; c.line(X - 2, Y - 2, X + 2, Y + 2)
        c.restoreState()
        for a, b in zip(us, us[1:]):
            self.c.setFont("Inter-SemiBold", 5.4); self.c.setFillColorRGB(*DARK)
            self.c.drawCentredString((self.P(a, 0)[0] + self.P(b, 0)[0]) / 2, Y + 2.2, ("%.2f" % (b - a)).replace(".", ","))


def _ground(v, u0, u1):
    v.rect(u0, -FILL, u1, 0, fill=(0.93, 0.91, 0.86), lw=0.3); v.rect(u0, -FILL - 0.06, u1, -FILL, fill=CONC, lw=0.4)
    v.rect(u0, SLAB, u1, SLAB + 0.07, fill=CONC, lw=0.4)


def elevation(c, x, y, k, E, room, title, t7=(0.0, None), thin=None, zc=2.48, marks=(), counter=None):
    """Όψη τοίχου από μέσα από το λουτρό: τι είναι Τ7 25, τι τοίχος 10 cm, πού και ως ποιο ύψος οι εσοχές."""
    v = V(c, x, y, k); w = E["w"]
    _ground(v, 0, w)
    a, b = t7[0], (t7[1] if t7[1] is not None else w)
    v.rect(0, 0, w, SLAB, fill=(0.95, 0.95, 0.96), lw=0.3)
    v.rect(a, 0, b, SLAB, fill=PALE, lw=0.6)
    if thin:
        v.rect(thin[0], 0, thin[1], NICHE_TOP, fill=THIN, lw=0.7)
        v.text((thin[0] + thin[1]) / 2, 1.75, "ΕΣΟΧΗ ΝΙΠΤΗΡΑ", size=5.6, font="Inter-Bold", col=BLUE)
        v.text((thin[0] + thin[1]) / 2, 1.63, "τοίχος 10 cm (Τ2N-03)", size=4.8, col=BLUE)
        v.text((thin[0] + thin[1]) / 2, 1.53, "βάθος 15 · ως %s" % f(NICHE_TOP), size=4.8, col=BLUE)
        v.text((thin[0] + thin[1]) / 2, NICHE_TOP + 0.13, "από εδώ και πάνω Τ7 25", size=4.6, col=PURP)
    for vd in E.get("voids", []):
        u0, u1, z0, z1 = vd["u0"], vd["u1"], vd["z0"], vd["z1"]
        if vd["kind"] == "cabinet":
            v.rect(u0, z0, u1, z1, fill=(1, 1, 1), stroke=MAG, lw=0.9)
            v.line(u0, z0, u1, z1, col=MAG, lw=0.3); v.line(u0, z1, u1, z0, col=MAG, lw=0.3)
            v.text((u0 + u1) / 2, (z0 + z1) / 2 + 0.03, "ΝΤΟΥΛΑΠΙ", size=5.4, font="Inter-Bold", col=MAG, bg=True)
            v.text((u0 + u1) / 2, (z0 + z1) / 2 - 0.09, "βάθος 15 · στο κενό του Τ7", size=4.4, col=MAG, bg=True)
        elif vd["kind"] == "niche":
            v.rect(u0, z0, u1, z1, fill=(1, 1, 1), stroke=MAG, lw=0.9)
            v.text((u0 + u1) / 2, z1 + 0.05, "ΕΣΟΧΗ ΝΤΟΥΣ", size=4.8, font="Inter-Bold", col=MAG, bg=True)
            v.text((u0 + u1) / 2, z0 - 0.10, "30 × 60 · βάθος 12", size=4.4, col=MAG, bg=True)
        elif vd["kind"] == "mirror":
            v.rect(u0 + 0.02, z0, u1 - 0.02, z1, stroke=GREY, lw=0.4, dash=[2, 1.5])
            v.text((u0 + u1) / 2, z1 - 0.16, "καθρέπτης", size=4.4, col=GREY)
        elif vd["kind"] == "door":
            v.rect(u0, 0, u1, z1, fill=(1, 1, 1), lw=0.5); v.text((u0 + u1) / 2, 1.0, "ΠΟΡΤΑ", size=5.0, col=GREY)
        elif vd["kind"] == "window":
            v.rect(u0, z0, u1, z1, fill=(0.93, 0.96, 1.0), stroke=BLUE, lw=0.5); v.text((u0 + u1) / 2, (z0 + z1) / 2, vd["label"], size=4.4, col=BLUE, rot=90)
    for it in E.get("items", []):
        if it[0] == "wc_front":                       # πλαίσιο καζανακιού μέσα στον σκελετό CW 50
            u = it[1]
            v.rect(u - 0.25, 0, u + 0.25, 1.15, stroke=GREY, lw=0.5, dash=[2.5, 1.5])
            v.text(u, 0.55, "καζανάκι", size=4.6, col=GREY); v.text(u, 0.45, "στον σκελετό", size=4.2, col=GREY)
            v.rect(u - 0.12, 1.00, u + 0.12, 1.10, stroke=GREY, lw=0.4); v.text(u, 0.90, "πλακέτο +1,05", size=4.0, col=GREY)
        elif it[0] == "hidden":
            v.rect(it[1], 0, it[2], SLAB, fill=(0.98, 0.88, 0.86), stroke=(0.75, 0.15, 0.15), lw=0.4, dash=[2, 1.5])
            v.text((it[1] + it[2]) / 2, 2.62, it[3], size=4.6, font="Inter-Bold", col=(0.75, 0.15, 0.15), bg=True)
    if counter:
        v.rect(counter[0], 0.63, counter[1], 0.75, fill=TILE, lw=0.5)
        v.text((counter[0] + counter[1]) / 2, 0.52, "κτιστός πάγκος +0,75", size=4.6, col=(0.45, 0.30, 0.12))
    v.line(0, zc, w, zc, col=(0.55, 0.40, 0.15), lw=1.0)
    v.text(w, zc, "ψευδοροφή " + f(zc), size=4.8, col=(0.55, 0.40, 0.15), anchor="r", dy=2)
    v.line(0, LT.HT, w, LT.HT, col=TILE, lw=0.5, dash=[4, 2])
    for z in sorted(set([0.0, 0.75, 1.20, 1.80, LT.HT] + [SLAB])):
        v.level(0, z, -1, txt=(f(z) if z < SLAB else f(z) + " πλάκα"))
    us = sorted(set([0.0, w] + [q for vd in E.get("voids", []) if vd["kind"] in ("cabinet", "niche") for q in (vd["u0"], vd["u1"])] + (list(thin) if thin else [])))
    v.dim_h(-FILL - 0.06, us)
    for (u, n) in marks:
        X, Y = v.P(u, SLAB + 0.07)
        c.saveState(); c.setStrokeColorRGB(0.75, 0.10, 0.10); c.setLineWidth(0.8); c.line(X, Y, X, Y + 12); c.line(X, v.P(u, -FILL - 0.06)[1], X, v.P(u, -FILL - 0.06)[1] - 4)
        c.setFillColorRGB(0.75, 0.10, 0.10); c.setFont("Inter-Bold", 7.5); c.drawCentredString(X, Y + 14, n); c.restoreState()
    c.setFont("Inter-Bold", 8.5); c.setFillColorRGB(*DARK); c.drawString(x - 30, v.P(0, SLAB)[1] + 34, title)
    c.setFont("Inter", 5.8); c.setFillColorRGB(*GREY); c.drawString(x - 30, v.P(0, SLAB)[1] + 25, room)
    return v


def section(c, x, y, k, n, title, kind, zc=2.48):
    """Κατακόρυφη τομή κάθετα στον τοίχο (αριστερά η πίσω πλευρά, δεξιά το λουτρό). kind: vanity · cabinet · niche · counter."""
    v = V(c, x, y, k)
    R = 0.62                                         # πόσο λουτρό φαίνεται μπροστά από τον τοίχο
    _ground(v, -0.05, T7 + R)

    def layers(z0, z1, t_from=0.0):
        for nm, a, b in L_T7:
            if b <= t_from + 1e-9:
                continue
            v.rect(max(a, t_from), z0, b, z1, fill=COL[nm], lw=0.3)
            if nm.startswith("cw"):
                for i in range(int((z1 - z0) / 0.06)):
                    v.line(max(a, t_from), z0 + i * 0.06, b, z0 + i * 0.06 + 0.04, col=(0.60, 0.62, 0.68), lw=0.2)

    def back(z0, z1, t):                             # πλάτη εσοχής: 1 ανθυγρή στο βάθος + γύρισμα
        v.rect(t - 0.0125, z0, t, z1, fill=COL["gypw"], lw=0.4)
        v.rect(t, z0 - 0.0125, T7, z0, fill=COL["gypw"], lw=0.3); v.rect(t, z1, T7, z1 + 0.0125, fill=COL["gypw"], lw=0.3)

    if kind == "vanity":
        th = 0.10
        v.rect(0, 0, th, NICHE_TOP, fill=THIN, lw=0.6)                         # Τ2N-03 10 cm ως +2,40
        v.rect(th - 0.025, 0, th, NICHE_TOP, fill=COL["gypw"], lw=0.3); v.rect(0, 0, 0.0125, NICHE_TOP, fill=COL["gyp"], lw=0.3)
        layers(NICHE_TOP, SLAB)                                                 # από +2,40 και πάνω Τ7 25
        v.rect(th, NICHE_TOP - 0.05, T7, NICHE_TOP, fill=(0.55, 0.58, 0.66), lw=0.4)     # υπέρθυρο UA 50
        v.rect(th, 0.63, th + 0.50, 0.75, fill=TILE, lw=0.5)                    # κτιστός πάγκος βάθους 50 (35 έξω από τον τοίχο)
        v.rect(th + 0.44, 0.0, th + 0.50, 0.63, stroke=GREY, lw=0.3, dash=[2, 1.5])
        v.rect(th, 1.20, th + 0.02, 2.40, fill=(0.85, 0.92, 0.98), stroke=BLUE, lw=0.3)   # καθρέπτης
        v.text(T7 + 0.05, 1.80, "καθρέπτης +1,20 … +2,40", size=4.6, col=BLUE, anchor="l")
        v.text(T7 + 0.05, 2.60, "Τ7 25 ως την πλάκα", size=4.8, col=PURP, anchor="l", font="Inter-SemiBold")
        v.text(T7 + 0.05, 2.33, "υπέρθυρο UA 50 στο " + f(NICHE_TOP), size=4.6, anchor="l")
        v.text(T7 + 0.30, 0.80, "κτιστός πάγκος", size=4.6, col=(0.45, 0.30, 0.12)); v.text(T7 + 0.30, 0.50, "βάθος 50", size=4.4, col=(0.45, 0.30, 0.12))
        v.text(-0.03, 1.20, "Τ2N-03 · 10 cm · ντουλάπα Υπν.1 από πίσω", size=4.6, col=BLUE, rot=90)
        v.dim_h(-FILL - 0.06, [0, th, T7, th + 0.50])
    else:
        layers(0, SLAB)
        if kind in ("cabinet", "niche"):
            d, z0, z1 = (0.15, 1.20, 2.40) if kind == "cabinet" else (0.12, 1.20, 1.80)
            v.rect(T7 - d, z0, T7, z1, fill=(1, 1, 1), stroke=None)
            back(z0, z1, T7 - d)
            v.rect(T7 - d, z0, T7, z1, stroke=MAG, lw=0.8)
            v.text(T7 + 0.05, (z0 + z1) / 2 + 0.04, "ΝΤΟΥΛΑΠΙ" if kind == "cabinet" else "ΕΣΟΧΗ ΝΤΟΥΣ", size=5.2, font="Inter-Bold", col=MAG, anchor="l")
            v.text(T7 + 0.05, (z0 + z1) / 2 - 0.07, "βάθος %s cm · %s … %s" % (cmt(d), f(z0), f(z1)), size=4.6, col=MAG, anchor="l")
            v.text(T7 + 0.05, (z0 + z1) / 2 - 0.17, "πίσω μένουν %s cm κενό + CW 30 + 2 φύλλα" % cmt(T7 - d - 0.055), size=4.4, col=GREY, anchor="l")
            if kind == "cabinet":
                v.rect(0.18, 0.0, 0.225, 1.15, stroke=GREY, lw=0.5, dash=[2.5, 1.5])
                v.text(T7 + 0.05, 0.60, "καζανάκι μέσα στον CW 50", size=4.6, col=GREY, anchor="l")
                v.text(T7 + 0.05, 0.50, "Ø90 πίσω του → στήλη Ø110 στο κενό 12", size=4.4, col=GREY, anchor="l")
                v.rect(T7, 0.30, T7 + LT.WC_L, 0.42, stroke=GREY, lw=0.4, dash=[2, 1.5])
            else:
                v.line(T7 - d, 1.50, T7, 1.50, col=MAG, lw=0.6); v.text(T7 + 0.05, 1.27, "ράφι +1,50", size=4.4, col=MAG, anchor="l")
            v.dim_h(-FILL - 0.06, [0, T7 - d, T7])
        elif kind == "counter":
            v.rect(T7, 0.63, T7 + 0.50, 0.75, fill=TILE, lw=0.5)
            v.rect(T7 + 0.44, 0.0, T7 + 0.50, 0.63, stroke=GREY, lw=0.3, dash=[2, 1.5])
            v.text(T7 + 0.25, 0.82, "+0,75", size=5.0, font="Inter-SemiBold")
            v.text(T7 + 0.25, 0.50, "πάχος 12 · βάθος 50", size=4.4, col=(0.45, 0.30, 0.12))
            v.text(T7 + 0.25, 0.40, "(30 μπροστά από την Κ10)", size=4.2, col=(0.45, 0.30, 0.12))
            v.dim_h(-FILL - 0.06, [0, T7, T7 + 0.50])
    v.line(T7 if kind != "vanity" else 0.10, zc, T7 + R, zc, col=(0.55, 0.40, 0.15), lw=1.0)
    v.line(T7 + 0.005, 0, T7 + 0.005, LT.HT, col=TILE, lw=0.8) if kind != "vanity" else v.line(0.105, 0, 0.105, LT.HT, col=TILE, lw=0.8)
    for z in (0.0, 0.75, 1.20, 1.80, LT.HT, zc, SLAB):
        if kind == "counter" and z in (1.20, 1.80):
            continue
        v.level(T7 + R, z, 1, txt=f(z))
    X, Y = v.P(0, SLAB)
    c.setFillColorRGB(0.75, 0.10, 0.10); c.setFont("Inter-Bold", 8.5); c.drawString(x - 4, Y + 34, "ΤΟΜΗ " + n)
    c.setFont("Inter", 5.6); c.setFillColorRGB(*GREY); c.drawString(x - 4, Y + 25, title)
    return v


def legend(c, x, y):
    rows = [(PALE, DARK, "Τ7 · τοίχος λεκάνης 25 cm – ως την πλάκα"), (THIN, DARK, "Τ2N-03 · τοίχος 10 cm πίσω από τον νιπτήρα – ως %s" % f(NICHE_TOP)),
            (COL["gypw"], DARK, "2 × ανθυγρή γυψοσανίδα 12,5 (πλευρά λουτρού) · πλάτη / γύρισμα εσοχής 1 φύλλο"), (COL["gyp"], DARK, "2 × γυψοσανίδα 12,5 (πίσω πλευρά)"),
            (COL["cw50"], DARK, "σκελετός CW 50 (προς το λουτρό – εκεί το καζανάκι) · CW 30 (πίσω)"), ((1, 1, 1), DARK, "κενό 12 cm: στήλη Ø110 · οριζόντιος Ø90 της λεκάνης"),
            ((1, 1, 1), MAG, "εσοχή / ντουλάπι μέσα στο πάχος του τοίχου"), (TILE, DARK, "κτιστός πάγκος · πλακάκι ως %s (διακεκομμένη)" % f(LT.HT))]
    c.setFont("Inter-Bold", 7.0); c.setFillColorRGB(*DARK); c.drawString(x, y, "ΥΠΟΜΝΗΜΑ"); y -= 12
    for fill, st, s in rows:
        c.setFillColorRGB(*fill); c.setStrokeColorRGB(*st); c.setLineWidth(0.7 if st == MAG else 0.4); c.rect(x, y - 1, 14, 7, stroke=1, fill=1)
        c.setFillColorRGB(*DARK); c.setFont("Inter", 5.6); c.drawString(x + 19, y, s); y -= 9.5
    return y


def sheet_loutra(c, no, rev, date, total=None, plans="", base=""):
    k25 = MM * 1000 / 30; k125 = MM * 1000 / 17.5
    E1 = [e for e in LT.L1["elevs"] if e["id"] == "Δ"][0]; E2 = [e for e in LT.L2["elevs"] if e["id"] == "Α"][0]
    cab2 = [q for q in E2["voids"] if q["kind"] == "cabinet"][0]; dr2 = [q for q in E2["voids"] if q["kind"] == "door"][0]
    van = [q for q in E1["voids"] if q["kind"] == "mirror"][0]
    yb1 = 470; yb2 = 128
    elevation(c, 84, yb1, k25, E1, "ΛΟΥΤΡΟ · δυτικός τοίχος (Τ7-01 + Τ2N-03) · από μέσα από το λουτρό · 1:30", "ΟΨΗ Λ1 – ΝΙΠΤΗΡΑΣ · ΛΕΚΑΝΗ · ΝΤΟΥΣ",
              t7=(0.0, None), thin=(van["u0"], van["u1"]), zc=LT.L1["zc"], marks=[(0.40, "1"), (1.20, "2"), (1.95, "3")], counter=(van["u0"], van["u1"]))
    elevation(c, 84, yb2, k25, E2, "ΛΟΥΤΡΟ ΓΟΝΕΩΝ · βόρειος τοίχος (Τ7-02) · από μέσα από το λουτρό · 1:30", "ΟΨΗ Λ2 – ΚΟΓΧΗ · ΠΟΡΤΑ · ΛΕΚΑΝΗ",
              t7=(dr2["u1"], None), zc=LT.L2["zc"], marks=[((cab2["u0"] + cab2["u1"]) / 2, "4")])
    x = 452; ys = 152
    section(c, x, ys, k125, "1-1", "εσοχή νιπτήρα · 1:17,5", "vanity", zc=LT.L1["zc"]); x += 232
    section(c, x, ys, k125, "2-2 · 4-4", "λεκάνη + ντουλάπι (Λ1 · Λ2) · 1:17,5", "cabinet", zc=LT.L1["zc"]); x += 232
    section(c, x, ys, k125, "3-3", "εσοχή ντους · 1:17,5", "niche", zc=LT.L1["zc"])
    legend(c, 452, PAGE_H - 40)
    frame_and_title(c, no, "ΤΟΙΧΟΙ ΛΟΥΤΡΩΝ – ΟΨΕΙΣ ΚΑΙ ΤΟΜΕΣ ΚΑΘ' ΥΨΟΣ", "Πού είναι Τ7 25, πού τοίχος 10 cm, ως ποιο ύψος οι εσοχές · κατόψεις: %s" % plans,
                    "Α΄ · Β΄ · Γ΄ · Δ΄ ΟΡΟΦΟΣ – λουτρό και λουτρό γονέων", base, "1:30 · 1:17,5 · A3", rev, date, total=total)
