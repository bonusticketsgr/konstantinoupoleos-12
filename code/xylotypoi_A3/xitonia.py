"""ΧΙΤΩΝΙΑ ΣΤΙΣ ΔΟΚΟΥΣ – ένα φύλλο Α3 για το συνεργείο των καλουπιών (Γιάννης 11/12/2026: «τα χιτώνια εντάξει από Κόγια, πες μου τι
διαστάσεις θέλουμε»).

Τίποτα δεν γράφεται με το χέρι: οι θέσεις / διάμετροι από το `ilektrologika/b1_el.HOLES` (ΟΠ1 … ΟΠ5 – η ΟΠ2 του κλιματιστικού Ø90 από το
`anopseis/b1_anopsi.BEAM_HOLES`), οι δοκοί από το `b1_anopsi.BEAMS` (ξυλότυπος Σ5· ίδιες στους Σ4 / Σ6 και – έλεγχος εδώ – στον Σ7 του Δ΄),
οι κολόνες από το `toixopoiies/b1_model.COLS`. Το χιτώνιο μπαίνει στη ΜΕΣΗ ΤΟΥ ΥΨΟΥΣ της δοκού (ηλεκτρολογικά R06 – Κόγιας), μήκος = πλάτος δοκού.

Χρήση: python3 xitonia.py [out.pdf]  →  ΞΥΛΟΤΥΠΟΙ/ΧΙΤΩΝΙΑ_ΔΟΚΩΝ_Σ4-Σ7_A3_<REV>.pdf"""
import math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("toixopoiies", "anopseis", "ilektrologika"):
    sys.path.insert(0, os.path.join(HERE, "..", d))
from draw import View, PAGE_W, PAGE_H, DARK, GREY, LIGHT, DIMC, frame_and_title, new_canvas, north_arrow
from reportlab.pdfbase import pdfmetrics
import b1_model as W
import b1_anopsi as A
import f4_anopsi as A4
import b1_el as M

REV, DATE = "R00", "11/12/2026"
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "ΚΩΝΣΤΑΝΤΙΝΟΥΠΟΛΕΩΣ_12_ΑΡΓΥΡΟΥΠΟΛΗ", "ΞΥΛΟΤΥΠΟΙ",
                                                           "ΧΙΤΩΝΙΑ_ΔΟΚΩΝ_Σ4-Σ7_A3_%s.pdf" % REV)
SLABS = [("Σ4", "οροφή Α΄", 6.75), ("Σ5", "οροφή Β΄", 9.85), ("Σ6", "οροφή Γ΄", 12.95), ("Σ7", "οροφή Δ΄", 16.05)]     # άνω στάθμη πλάκας (ξυλότυποι Σ4_ΕΦ … Σ7_ΕΦ)
ENDS = {"Δ3.1": ("Κ10", "Κ3"), "Δ9.1": ("Κ3", "Κ8")}       # κολόνα στην αρχή / στο τέλος κάθε δοκού (δύση → ανατολή · βορράς → νότος)
COL_LAB = {"Κ10": (1.25, 5.00), "Κ3": (9.55, 4.10), "Κ8": (9.35, 9.30)}
USE = {"ΟΠ5": "παροχή + ασθενή", "ΟΠ1": "ισχυρά σαλόνι – κουζίνα", "ΟΠ2": "κλιματιστικό σαλονιού",
       "ΟΠ3": "shaft: παροχή + ασθενή", "ΟΠ4": "κουζίνα + τοίχος εισόδου"}
HOLE_C = (0.78, 0.05, 0.50)
BEAM_F = (1.0, 0.93, 0.70)
CONC = (0.78, 0.78, 0.80); CONC_H = (0.58, 0.58, 0.62)
fmt = lambda v, n=2: ("%.*f" % (n, v + 1e-9)).replace(".", ",")
lvl = lambda v: ("%+.2f" % v).replace(".", ",")


def beam(name, model=A):
    return [b for b in model.BEAMS if b[0] == name][0]


def holes():
    """[dict(id, beam, d, t = θέση του άξονα κατά μήκος της δοκού, a = από την αρχή, b = από το τέλος)] – με τη σειρά κατά μήκος κάθε δοκού."""
    out = []
    for h in M.HOLES:
        n, sec, x0, y0, x1, y1 = beam(h["beam"])
        horiz = (x1 - x0) > (y1 - y0)
        t, t0, t1 = (h["x"], x0, x1) if horiz else (h["y"], y0, y1)
        out.append(dict(id=h["id"], beam=n, sec=sec, d=M.hole_d(h), horiz=horiz, t=t, a=t - t0, b=t1 - t, x=h["x"], y=h["y"], rect=(x0, y0, x1, y1)))
    out.sort(key=lambda q: (q["beam"], q["t"]))
    return out


def check(hs):
    """Τα ίδια δοκάρια στον Δ΄ (Σ7) · οι κολόνες των άκρων υπάρχουν στο μοντέλο · άξονας στη μέση του ύψους · χιτώνιο ≤ ύψος / 5."""
    for n in ENDS:
        assert beam(n)[1:] == beam(n, A4)[1:], "η %s διαφέρει στον Σ7" % n
        n_, sec, x0, y0, x1, y1 = beam(n)
        horiz = (x1 - x0) > (y1 - y0)
        ends = [((x0 - 0.05, (y0 + y1) / 2), (x1 + 0.05, (y0 + y1) / 2))] if horiz else [(((x0 + x1) / 2, y0 - 0.05), ((x0 + x1) / 2, y1 + 0.05))]
        for p in ends[0]:
            assert any(min(q[0] for q in c) - 1e-3 <= p[0] <= max(q[0] for q in c) + 1e-3 and min(q[1] for q in c) - 1e-3 <= p[1] <= max(q[1] for q in c) + 1e-3
                       for c in W.COLS), "στο άκρο της %s δεν υπάρχει κολόνα (%s)" % (n, p)
    for h in hs:
        hh = int(h["sec"].split("/")[1]) / 100.0
        assert h["d"] <= hh / 5 + 1e-9 and h["a"] >= 1.5 * hh - 1e-6 and h["b"] >= 1.5 * hh - 1e-6, h["id"]
    assert {h["id"] for h in hs} == set(USE), "άλλαξαν οι οπές του μοντέλου – ενημέρωσε το USE"


def plan(c, hs):
    k = 72 / 25.4 * 1000 / 50.0
    X0, YT, mx0, my0 = 40.0, 792.0, -1.45, -0.25
    v = View(c, X0 - mx0 * k, (PAGE_H - YT) - my0 * k, k)
    # κολόνες
    for poly in W.COLS:
        v.poly(poly, fill=CONC); v.hatch(poly, 0.10, 45, CONC_H, 0.25); v.poly(poly, stroke=DARK, lw=0.9)
    # δοκοί: όλες αχνά, οι δύο με τα χιτώνια τονισμένες
    for n, sec, x0, y0, x1, y1 in A.BEAMS:
        hot = n in ENDS
        if hot:
            v.rect(x0, y0, x1, y1, fill=BEAM_F, stroke=DARK, lw=0.9)
        else:
            c.setDash([3, 2]); v.rect(x0, y0, x1, y1, stroke=(0.55, 0.55, 0.60), lw=0.4); c.setDash([])
        horiz = (x1 - x0) > (y1 - y0)
        s = "%s  %s" % (n, sec)
        if hot:
            if horiz:
                v.text(x0 + 1.35, (y0 + y1) / 2, s, size=7.0, font="Inter-Bold", color=DARK)
            else:
                v.text((x0 + x1) / 2, y1 - 0.62, s, size=7.0, font="Inter-Bold", color=DARK, rot=90)
        elif (x1 - x0 if horiz else y1 - y0) > 1.2:
            v.text((x0 + x1) / 2, (y0 + y1) / 2, s, size=4.6, color=(0.45, 0.45, 0.50), rot=0 if horiz else 90)
    for nm, (x, y) in COL_LAB.items():
        v.text(x, y, nm, size=7.4, font="Inter-Bold", color=DARK, bg=True)
    for s, x, y in (("ΚΑΘΙΣΤΙΚΟ", 5.4, 7.6), ("ΧΩΛ", 4.6, 4.0), ("ΥΠΝ. 2", 7.9, 2.6), ("ΥΠΝ. 1", 2.9, 2.2), ("ΚΟΥΖΙΝΑ", 11.6, 8.8), ("ΚΛΙΜΑΚΟΣΤΑΣΙΟ", 11.6, 6.3)):
        v.text(x, y, s, size=6.4, font="Inter-Medium", color=(0.66, 0.66, 0.70))
    # χιτώνια
    for h in hs:
        x0, y0, x1, y1 = h["rect"]; r = h["d"] / 2
        if h["horiz"]:
            v.rect(h["t"] - r, y0 - 0.07, h["t"] + r, y1 + 0.07, fill=HOLE_C)
            v.line(h["t"], y0 - 0.20, h["t"], y1 + 0.20, color=HOLE_C, lw=0.5, dash=[4, 1.5, 1, 1.5])
            lx, ly, anc = h["t"], y0 - 0.34, "c"
            v.text(lx, ly, h["id"], size=7.6, font="Inter-Bold", color=HOLE_C, bg=True)
            v.text(lx, ly - 0.17, "Ø%d" % round(h["d"] * 1000), size=5.6, font="Inter-SemiBold", color=HOLE_C, bg=True)
        else:
            v.rect(x0 - 0.07, h["t"] - r, x1 + 0.07, h["t"] + r, fill=HOLE_C)
            v.line(x0 - 0.20, h["t"], x1 + 0.20, h["t"], color=HOLE_C, lw=0.5, dash=[4, 1.5, 1, 1.5])
            v.line(x0 - 0.20, h["t"], x0 - 0.62, h["t"] + 0.26, color=HOLE_C, lw=0.4)           # οδηγός: η ετικέτα λίγο νοτιότερα, έξω από την αλυσίδα της Δ3.1
            v.text(x0 - 0.62, h["t"] + 0.36, h["id"], size=7.6, font="Inter-Bold", color=HOLE_C, bg=True)
            v.text(x0 - 0.62, h["t"] + 0.53, "Ø%d" % round(h["d"] * 1000), size=5.6, font="Inter-SemiBold", color=HOLE_C, bg=True)
    # αλυσίδες: από παρειά κολόνας σε άξονα χιτωνίου
    for n in ENDS:
        n_, sec, x0, y0, x1, y1 = beam(n)
        hh = [h for h in hs if h["beam"] == n]
        if hh[0]["horiz"]:
            v.dim_chain("H", y1 + 0.62, [x0] + [h["t"] for h in hh] + [x1], size=7.2, color=DARK, side=+1, ext=-0.50)
        else:
            v.dim_chain("V", x1 + 0.62, [y0] + [h["t"] for h in hh] + [y1], size=7.2, color=DARK, side=+1, ext=-0.50)
    c.setFont("Inter-SemiBold", 7.2); c.setFillColorRGB(*DARK)
    c.drawString(X0, YT + 8, "ΚΑΤΟΨΗ 1:50 – κολόνες και δοκοί του τυπικού ορόφου · οι αποστάσεις από ΠΑΡΕΙΑ ΚΟΛΟΝΑΣ ως τον ΑΞΟΝΑ του χιτωνίου (m)")
    north_arrow(c, X0 + 14, YT - 22)


def section(c, x, ytop, hs):
    """Τομή δοκού 1:10 με το χιτώνιο στη μέση του ύψους."""
    k = 72 / 25.4 * 1000 / 10.0
    sec = beam("Δ3.1")[1]; bw, bh = [int(q) / 100.0 for q in sec.split("/")]
    sl = 0.20
    c.setFont("Inter-SemiBold", 7.2); c.setFillColorRGB(*DARK); c.drawString(x, ytop, "ΤΟΜΗ ΔΟΚΟΥ %s – 1:10" % sec)
    xb = x + 62; yb = ytop - 22 - bh * k                         # κάτω αριστερή γωνία της δοκού
    P = lambda u, z: (xb + u * k, yb + z * k)
    pts = [P(-0.16, bh - sl), P(0, bh - sl), P(0, 0), P(bw, 0), P(bw, bh - sl), P(bw + 0.16, bh - sl), P(bw + 0.16, bh), P(-0.16, bh)]
    pth = c.beginPath(); pth.moveTo(*pts[0])
    for q in pts[1:]:
        pth.lineTo(*q)
    pth.close(); c.setFillColorRGB(*CONC); c.drawPath(pth, stroke=0, fill=1)
    c.saveState(); c.clipPath(pth, stroke=0, fill=0); c.setStrokeColorRGB(*CONC_H); c.setLineWidth(0.25)
    for i in range(-80, 80):
        c.line(xb - 0.16 * k + i * 4, yb, xb - 0.16 * k + i * 4 + bh * k, yb + bh * k)
    c.restoreState()
    c.setStrokeColorRGB(*DARK); c.setLineWidth(0.9)
    for a, b in zip(pts[:6], pts[1:6]):
        c.line(a[0], a[1], b[0], b[1])
    c.line(*pts[6], *pts[7])
    c.setLineWidth(0.35); c.setDash([5, 1.6, 1.2, 1.6]); c.setStrokeColorRGB(*GREY)
    c.line(*P(-0.16, bh - sl - 0.02), *P(-0.16, bh + 0.02)); c.line(*P(bw + 0.16, bh - sl - 0.02), *P(bw + 0.16, bh + 0.02)); c.setDash([])
    # χιτώνιο: οριζόντιος σωλήνας κάθετα στη δοκό (εδώ κατά μήκος του)
    d = 0.075; zc = bh / 2
    X0_, Y0_ = P(-0.03, zc - d / 2); X1_, Y1_ = P(bw + 0.03, zc + d / 2)
    c.setFillColorRGB(1, 1, 1); c.setStrokeColorRGB(*HOLE_C); c.setLineWidth(1.1); c.rect(*P(0, zc - d / 2), bw * k, d * k, stroke=1, fill=1)
    c.setLineWidth(0.5); c.setDash([4, 1.5, 1, 1.5]); c.line(X0_ - 8, yb + zc * k, X1_ + 8, yb + zc * k); c.setDash([])
    c.setFillColorRGB(*HOLE_C); c.setFont("Inter-Bold", 6.0); c.drawCentredString(xb + bw * k / 2, yb + (zc - d / 2) * k - 9, "χιτώνιο PVC Ø75")
    c.setFont("Inter-SemiBold", 5.4); c.drawCentredString(xb + bw * k / 2, yb + (zc - d / 2) * k - 16.5, "(ΟΠ2: Ø90)")
    c.setFillColorRGB(*DARK); c.setFont("Inter-SemiBold", 5.6)
    c.drawCentredString(xb + bw * k / 2, yb + 0.045 * k, "δοκός %s" % sec)
    c.setFont("Inter", 5.2); c.drawString(xb + (bw + 0.02) * k, yb + (bh - sl / 2) * k - 2, "πλάκα")

    def dimv(u, z0, z1, txt, left=True):
        X, Y0 = P(u, z0); _, Y1 = P(u, z1)
        c.setStrokeColorRGB(*DARK); c.setLineWidth(0.45); c.line(X, Y0, X, Y1)
        for Y in (Y0, Y1):
            c.line(X - 3, Y - 3, X + 3, Y + 3)
        c.saveState(); c.translate(X - 3.5 if left else X + 8.5, (Y0 + Y1) / 2); c.rotate(90)
        c.setFont("Inter-SemiBold", 7.0); c.setFillColorRGB(*DARK); c.drawCentredString(0, 0, txt); c.restoreState()
    ul = -0.19
    for z in (0, zc, bh):
        c.setStrokeColorRGB(*GREY); c.setLineWidth(0.3); c.line(*P(ul - 0.015, z), *P(-0.165 if z > 0.1 and z < bh else (0 if z == 0 else -0.16), z))
    dimv(ul, 0, zc, fmt(zc)); dimv(ul, zc, bh, fmt(bh - zc))
    # οριζόντια: μήκος χιτωνίου = πλάτος δοκού
    Xa, Ya = P(0, -0.06); Xb_, _ = P(bw, -0.06)
    c.setStrokeColorRGB(*DARK); c.setLineWidth(0.45); c.line(Xa, Ya, Xb_, Ya)
    for X in (Xa, Xb_):
        c.line(X - 3, Ya - 3, X + 3, Ya + 3); c.line(X, Ya - 3, X, yb)
    c.setFont("Inter-SemiBold", 7.0); c.setFillColorRGB(*DARK); c.drawCentredString((Xa + Xb_) / 2, Ya - 9, "%s = μήκος χιτωνίου" % fmt(bw))
    # ενδείξεις σταθμών
    c.setFont("Inter", 5.4); c.setFillColorRGB(*DARK)
    xr = xb + (bw + 0.17) * k + 4
    c.drawString(xr, yb + bh * k - 2, "άνω στάθμη πλάκας"); c.drawString(xr, yb + zc * k - 2, "ΑΞΟΝΑΣ χιτωνίου"); c.drawString(xb + bw * k + 6, yb - 2, "πάτος δοκού (καλούπι)")
    return Ya - 16


def table(c, x, y, w, head, cols, rows, title, fs=6.0, rh=12.5):
    """Απλός πίνακας δεδομένων· cols = [(τίτλος, πλάτος σε pt, στοίχιση)]. Επιστρέφει το y κάτω."""
    c.setFont("Inter-SemiBold", 7.2); c.setFillColorRGB(*DARK); c.drawString(x, y, title)
    y -= 6
    c.setFillColorRGB(0.20, 0.21, 0.24); c.rect(x, y - rh, w, rh, stroke=0, fill=1)
    xx = x
    c.setFillColorRGB(1, 1, 1); c.setFont("Inter-SemiBold", fs - 0.6)
    for t, cw, al in cols:
        (c.drawString(xx + 3, y - rh + 3.6, t) if al == "l" else c.drawCentredString(xx + cw / 2, y - rh + 3.6, t)); xx += cw
    y -= rh
    for i, r in enumerate(rows):
        if i % 2 == 0:
            c.setFillColorRGB(0.955, 0.955, 0.965); c.rect(x, y - rh, w, rh, stroke=0, fill=1)
        xx = x
        for j, ((t, cw, al), val) in enumerate(zip(cols, r)):
            bold = j in head
            c.setFont("Inter-Bold" if bold else "Inter", fs + (0.4 if bold else 0)); c.setFillColorRGB(*(HOLE_C if j == 0 and "ΟΠ" in str(val) else DARK))
            (c.drawString(xx + 3, y - rh + 3.8, val) if al == "l" else c.drawCentredString(xx + cw / 2, y - rh + 3.8, val)); xx += cw
        y -= rh
    c.setStrokeColorRGB(*DARK); c.setLineWidth(0.5); c.line(x, y, x + w, y)
    return y


def build(out=OUT):
    hs = holes(); check(hs)
    c = new_canvas(out, "Χιτώνια στις δοκούς – θέσεις για το καλούπι – Κωνσταντινουπόλεως 12")
    c.setPageCompression(1)
    plan(c, hs)
    x, w = 898.0, 270.0
    y = section(c, x, 792.0, hs)
    sec = beam("Δ3.1")[1]; bw, bh = [int(q) / 100.0 for q in sec.split("/")]
    rows = []
    for h in hs:
        e0, e1 = ENDS[h["beam"]]
        rows.append((h["id"], h["beam"], "Ø%d" % round(h["d"] * 1000),
                     "%s από %s · %s από %s" % (fmt(h["a"]), e0, fmt(h["b"]), e1), USE[h["id"]]))
    cols = [("", 24, "l"), ("ΔΟΚΟΣ", 28, "l"), ("ΣΩΛΗΝΑΣ", 34, "c"), ("ΑΞΟΝΑΣ (m από παρειά κολόνας)", 102, "l"), ("ΓΙΑ", 82, "l")]
    for r in rows:                                     # κανένα κελί να μη βγαίνει από τη στήλη του
        for (t, cw, al), val in zip(cols, r):
            assert pdfmetrics.stringWidth(val, "Inter-Bold", 6.0) <= cw - 4, (val, cw)
    y = table(c, x, y - 8, w, (0, 2, 3), cols, rows, "ΤΑ 5 ΧΙΤΩΝΙΑ ΚΑΘΕ ΠΛΑΚΑΣ – μήκος %d cm (= πλάτος δοκού)" % round(bw * 100), fs=5.6)
    rows2 = [(name, what, lvl(top), lvl(top - bh), lvl(top - bh / 2)) for name, what, top in SLABS]
    y = table(c, x, y - 22, w, (0, 4), [("ΠΛΑΚΑ", 34, "l"), ("", 52, "l"), ("ΑΝΩ ΣΤΑΘΜΗ ΠΛΑΚΑΣ", 66, "c"), ("ΠΑΤΟΣ ΔΟΚΟΥ", 54, "c"), ("ΑΞΟΝΑΣ ΧΙΤΩΝΙΟΥ", 64, "c")],
              rows2, "ΣΤΑΘΜΗ ΤΟΥ ΑΞΟΝΑ ΑΝΑ ΠΛΑΚΑ (απόλυτες στάθμες του έργου)")
    c.setFont("Inter", 5.6); c.setFillColorRGB(*DARK)
    for i, s in enumerate(("Σωλήνας PVC, οριζόντιος, κάθετα στη δοκό, στη ΜΕΣΗ του ύψους της (25 cm από τον πάτο).",
                           "Δένεται στον οπλισμό πριν από τη σκυροδέτηση · τα δύο άκρα ταπωμένα.")):
        c.drawString(x, y - 14 - i * 8, s)
    frame_and_title(c, "ΧΙΤ-01", "ΧΙΤΩΝΙΑ ΣΤΙΣ ΔΟΚΟΥΣ Δ3.1 · Δ9.1 – ΘΕΣΕΙΣ ΓΙΑ ΤΟ ΚΑΛΟΥΠΙ",
                    "5 χιτώνια PVC ανά πλάκα (4 × Ø75 καλώδια · 1 × Ø90 κλιματιστικό) · πλάκες Σ4 · Σ5 · Σ6 · Σ7",
                    "ΟΡΟΦΕΣ Α΄ · Β΄ · Γ΄ · Δ΄ ΟΡΟΦΟΥ",
                    "Ξυλότυποι Σ4_ΕΦ – Σ7_ΕΦ (Γ. Κόγιας, 19/10/2026) · ηλεκτρολογικά Β1 %s · ανόψεις Β1 %s · χιτώνια εγκεκριμένα από τον στατικό (ενημέρωση ιδιοκτήτη 11/12/2026)" % (M.REV, A.REV),
                    "1:50 · 1:10 · A3", REV, DATE)
    c.showPage(); c.save()
    print("OK", os.path.abspath(out))
    for r in rows:
        print("  ", " · ".join(r))
    for r in rows2:
        print("  ", " · ".join(r))


if __name__ == "__main__":
    build()
