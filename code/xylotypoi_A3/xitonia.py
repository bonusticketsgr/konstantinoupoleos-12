"""ΑΚΥΡΟ ΑΠΟ 15/12/2026 – Γιάννης: «να ξεχάσουμε τις οπές»: ΚΑΝΕΝΑ χιτώνιο σε δοκό (ανόψεις Β1 R35 / ηλεκτρολογικά Β1 R26 – οι σωλήνες / τα καλώδια
περνούν ΚΑΤΩ από τις Δ3.1 / Δ9.1, γιατί το καθιστικό – κουζίνα – χωλ κατέβηκε στο +2,43). Το R01 στο ΞΥΛΟΤΥΠΟΙ/παλαιότερες_εκδόσεις/ … _ΑΚΥΡΟ.pdf.
Ο κώδικας μένει ως ιστορικό· δεν τρέχει (σταματά αν δεν υπάρχουν χιτώνια).

ΧΙΤΩΝΙΑ ΣΤΙΣ ΔΟΚΟΥΣ – ένα φύλλο Α3 για το συνεργείο των καλουπιών (Γιάννης 11/12/2026: «τα χιτώνια εντάξει από Κόγια, πες μου τι
διαστάσεις θέλουμε»).

Τίποτα δεν γράφεται με το χέρι: οι θέσεις / διάμετροι από το `ilektrologika/b1_el.HOLES` (ΟΠ1 … ΟΠ5 – η ΟΠ2 του κλιματιστικού Ø90 από το
`anopseis/b1_anopsi.BEAM_HOLES`), οι δοκοί από το `b1_anopsi.BEAMS` (ξυλότυπος Σ5· ίδιες στους Σ4 / Σ6 και – έλεγχος εδώ – στον Σ7 του Δ΄),
οι κολόνες από το `toixopoiies/b1_model.COLS`. Το χιτώνιο μπαίνει στη ΜΕΣΗ ΤΟΥ ΥΨΟΥΣ της δοκού (ηλεκτρολογικά R06 – Κόγιας), μήκος = πλάτος δοκού.

R01 (Γιάννης 12/12/2026: «κάνε μου τομές για τις οπές στα δοκάρια»): + ΧΙΤ-02 (Δ3.1) · ΧΙΤ-03 (Δ9.1) – ΟΨΗ της δοκού κατά μήκος με τα χιτώνια και
ΤΟΜΗ 1:10 σε κάθε χιτώνιο. Οι τομές κόβονται από τα μοντέλα με τη μηχανή `anopseis/tomes.py` (πλάκες, δοκός, τοίχοι, ψευδοροφή κάθε πλευράς) –
εδώ προστίθεται μόνο το χιτώνιο και οι διαστάσεις του.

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
import tomes as T

REV, DATE = "R01", "12/12/2026"
TOTAL = 3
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
                    "1:50 · 1:10 · A3", REV, DATE, total=TOTAL)
    c.showPage()
    sheet_beam(c, "ΧΙΤ-02", "Δ3.1", hs, k_el=K(25), sc_el=25, x_el=62.0, xs=(94.0, 470.0, 846.0))
    sheet_beam(c, "ΧΙΤ-03", "Δ9.1", hs, k_el=K(20), sc_el=20, x_el=200.0, xs=(250.0, 640.0))
    c.save()
    print("OK", os.path.abspath(out))
    for r in rows:
        print("  ", " · ".join(r))
    for r in rows2:
        print("  ", " · ".join(r))


# ================================================================ R01 – ΟΨΕΙΣ ΔΟΚΩΝ ΚΑΤΑ ΜΗΚΟΣ ΚΑΙ ΤΟΜΕΣ ΣΤΑ ΧΙΤΩΝΙΑ
K = lambda n: 72 / 25.4 * 1000 / float(n)
ZB = 2.08                                   # κάτω όριο των σχεδίων (γραμμή θραύσης) – από το τελικό δάπεδο του ορόφου
SIDE = 0.40                                 # πόσο φαίνεται εκατέρωθεν της δοκού στις τομές
VIEW = {"Δ3.1": ("από το καθιστικό – βλέπουμε προς ΒΟΡΡΑ", "Δ", "Α"), "Δ9.1": ("από το καθιστικό / τη λωρίδα εισόδου – βλέπουμε προς ΑΝΑΤΟΛΗ", "Β", "Ν")}
SEC_LOOK = {"Δ3.1": ("βλέπουμε προς ΑΝΑΤΟΛΗ", "Β", "Ν"), "Δ9.1": ("βλέπουμε προς ΒΟΡΡΑ", "Δ", "Α")}
COL_E = (0.87, 0.87, 0.89)
BOARD = T.BOARD
ROOM_TXT = {"ΚΑΘΙΣΤΙΚΟ": "καθιστικού", "ΧΩΛ": "χωλ", "ΥΠΝΟΔΩΜΑΤΙΟ 2": "Υπν.2", "ΥΠΝΟΔΩΜΑΤΙΟ 1": "Υπν.1", "ΛΟΥΤΡΟ ΓΟΝΕΩΝ": "λουτρού γονέων", "ΛΟΥΤΡΟ": "λουτρού",
            "ΚΟΥΖΙΝΑ": "κουζίνας", "ΛΩΡΙΔΑ ΕΙΣΟΔΟΥ": "λωρίδας εισόδου", "ΚΛΙΜΑΚΟΣΤΑΣΙΟ": "κλιμακοστασίου", "ΨΕΥΔΟΔΟΚΟΣ": "ψευδοδοκού καλωδίων"}


def _room(z):
    r = z.get("sec_name") or z.get("room", "")
    for k_, v_ in ROOM_TXT.items():
        if r.startswith(k_):
            return v_
    return r.split(" – ")[0].capitalize() if r.isupper() else r


def _col_at(px, py):
    for poly in W.COLS:
        xs = [q[0] for q in poly]; ys = [q[1] for q in poly]
        if min(xs) - 1e-3 <= px <= max(xs) + 1e-3 and min(ys) - 1e-3 <= py <= max(ys) + 1e-3:
            return min(xs), min(ys), max(xs), max(ys)
    raise AssertionError("δεν βρέθηκε κολόνα στο (%.2f, %.2f)" % (px, py))


def _break(sv, u0, u1, z):
    sv.line(u0, z, u1, z, color=GREY, lw=0.4, dash=[6, 2, 1.5, 2])


def _dimh(c, sv, z, us, size=7.0, color=DARK):
    """Αλυσίδα διαστάσεων κατά μήκος: γραμμή στο z, λοξές παύλες, τιμές (m) ακριβώς πάνω από τη γραμμή."""
    us = sorted(us); Y = sv.P(us[0], z)[1]
    c.setStrokeColorRGB(*color); c.setLineWidth(0.45); c.line(sv.P(us[0], z)[0] - 4, Y, sv.P(us[-1], z)[0] + 4, Y)
    for u in us:
        X = sv.P(u, z)[0]; c.line(X - 3, Y - 3, X + 3, Y + 3)
        c.setStrokeColorRGB(*GREY); c.setLineWidth(0.3); c.line(X, Y + 4, X, Y + 9); c.setStrokeColorRGB(*color); c.setLineWidth(0.45)
    for a, b in zip(us, us[1:]):
        _txt(c, (sv.P(a, z)[0] + sv.P(b, z)[0]) / 2, Y + 3.2, fmt(b - a), size, "Inter-SemiBold", color, "c")


def _dimv(c, X, sv, u, zs, size=6.6, color=DARK, wit=None):
    """Αλυσίδα καθ' ύψος στη θέση X (pt): τιμές (m) γυρισμένες, αριστερά της γραμμής· wit = ως πού φτάνουν οι βοηθητικές (pt)."""
    zs = sorted(zs)
    c.setStrokeColorRGB(*color); c.setLineWidth(0.45); c.line(X, sv.P(u, zs[0])[1] - 4, X, sv.P(u, zs[-1])[1] + 4)
    for z in zs:
        Y = sv.P(u, z)[1]; c.line(X - 3, Y - 3, X + 3, Y + 3)
        if wit is not None:
            c.setStrokeColorRGB(*GREY); c.setLineWidth(0.3); c.line(X + 3, Y, wit, Y); c.setStrokeColorRGB(*color); c.setLineWidth(0.45)
    for a, b in zip(zs, zs[1:]):
        c.saveState(); c.translate(X - 3.0, (sv.P(u, a)[1] + sv.P(u, b)[1]) / 2); c.rotate(90); _txt(c, 0, 0, fmt(b - a), size, "Inter-SemiBold", color, "c"); c.restoreState()


def _txt(c, x, y, s, size=6.0, font="Inter", color=DARK, anchor="l"):
    c.setFont(font, size); c.setFillColorRGB(*color)
    (c.drawString if anchor == "l" else (c.drawCentredString if anchor == "c" else c.drawRightString))(x, y, s)


def elevation(c, name, X, Ytop, hs, k, scale):
    """ΟΨΗ της δοκού κατά μήκος, από την πλευρά του καθιστικού: κολόνες στα άκρα, πλάκα, δοκός, χιτώνια στη μέση του ύψους, οροφές μπροστά / πίσω."""
    n, sec, x0, y0, x1, y1 = beam(name)
    horiz = (x1 - x0) > (y1 - y0)
    t0, t1 = (x0, x1) if horiz else (y0, y1)
    bw, bh = [int(q) / 100.0 for q in sec.split("/")]
    top, sof = A.TOP_SLAB, A.beam_soffit(sec); zc = sof + bh / 2
    mid = (y0 + y1) / 2 if horiz else (x0 + x1) / 2
    ca = _col_at(t0 - 0.05, mid) if horiz else _col_at(mid, t0 - 0.05)
    cb = _col_at(t1 + 0.05, mid) if horiz else _col_at(mid, t1 + 0.05)
    ua = max(ca[0] if horiz else ca[1], t0 - 0.60); ub = min(cb[2] if horiz else cb[3], t1 + 0.60)
    ax = "y" if horiz else "x"
    front = T.Cut(A, dict(id="μπροστά", axis=ax, at=(y1 + 0.12) if horiz else (x0 - 0.12), span=(t0, t1)))      # πλευρά του καθιστικού
    back = T.Cut(A, dict(id="πίσω", axis=ax, at=(y0 - 0.12) if horiz else (x1 + 0.12), span=(t0, t1)))
    sb = front.slab_bot((t0 + t1) / 2)
    sv = T.SV(c, X, Ytop - (top + 0.02) * k, k, ua)
    look, e0, e1 = VIEW[name]
    _txt(c, X, Ytop + 46, "ΟΨΗ ΔΟΚΟΥ %s %s ΚΑΤΑ ΜΗΚΟΣ" % (name, sec), 9.0, "Inter-Bold")
    _txt(c, X + pdfmetrics.stringWidth("ΟΨΗ ΔΟΚΟΥ %s %s ΚΑΤΑ ΜΗΚΟΣ" % (name, sec), "Inter-Bold", 9.0) + 10, Ytop + 46,
         "%s · κλίμακα 1:%d" % (look, scale), 6.6, "Inter", GREY)
    # πλάκα (κομμένη) · κολόνες (όψη) · δοκός (όψη)
    slab = [(ua, sb), (ub, sb), (ub, top), (ua, top)]
    sv.poly(slab, fill=CONC); sv.hatch(slab, 0.09, 45, CONC_H, 0.25); sv.poly(slab, stroke=DARK, lw=0.9)
    for a, b, nm in ((ua, t0, ENDS[name][0]), (t1, ub, ENDS[name][1])):
        sv.rect(a, ZB, b, sb, fill=COL_E)
        sv.line(a, ZB, a, sb, color=DARK, lw=0.9); sv.line(b, ZB, b, sb, color=DARK, lw=0.9)
        sv.text((a + b) / 2, ZB + 0.16, nm, size=8.0, font="Inter-Bold", color=DARK)
        sv.text((a + b) / 2, ZB + 0.07, "κολόνα", size=4.8, color=GREY)
    sv.rect(t0, sof, t1, sb, fill=BEAM_F, stroke=DARK, lw=0.9)
    _break(sv, ua, ub, ZB)
    sv.text(t0 + 0.42, sof + 0.07, "%s %s" % (name, sec), size=6.4, font="Inter-Bold", color=DARK)
    # οροφές: μπροστά (συνεχής) · πίσω (διακεκομμένη)
    for cut_, dash, tag, dz in ((back, [3, 2], "πίσω", -0.045), (front, None, "μπροστά", -0.045)):
        for cl in cut_.ceilings():
            a, b = cl["u"]
            if b - a < 0.25:
                continue
            sv.line(a, cl["level"], b, cl["level"], color=BOARD, lw=1.3 if dash is None else 0.8, dash=dash)
            lz = cl["level"] + dz if cl["level"] > sof + 0.03 else sof - 0.05 - (0.07 if dash is None else 0.0)
            um = (a + b) / 2 if b - a < 2.2 else a + (2.0 if dash is None else 0.95)
            while any(abs(um - h_["t"]) < 0.75 for h_ in hs if h_["beam"] == name) and um < b - 0.6:
                um += 0.25                                  # όχι πάνω σε χιτώνιο
            sv.text(um, lz, "οροφή %s %s (%s)" % (_room(cl["z"]), T.fmt(cl["level"]), tag), size=4.8, color=BOARD, font="Inter-Medium", bg=True)
    # χιτώνια
    hh = [h for h in hs if h["beam"] == name]
    for i, h in enumerate(hh):
        X_, Y_ = sv.P(h["t"], zc); r = h["d"] / 2 * k
        c.setFillColorRGB(1, 1, 1); c.setStrokeColorRGB(*HOLE_C); c.setLineWidth(1.2); c.circle(X_, Y_, r, stroke=1, fill=1)
        c.setLineWidth(0.4); c.setDash([4, 1.5, 1, 1.5]); c.line(X_ - r - 5, Y_, X_ + r + 5, Y_); c.line(X_, Y_ - r - 5, X_, Y_ + r + 5); c.setDash([])
        ly = sv.P(h["t"], top)[1] + (10 if i % 2 == 0 else 26)
        c.setLineWidth(0.4); c.line(X_, Y_ + r + 5, X_, ly - 2)
        s1 = "%s  Ø%d" % (h["id"], round(h["d"] * 1000))
        w1 = pdfmetrics.stringWidth(s1, "Inter-Bold", 7.4)
        left = i % 2 == 0 and len(hh) > 1 and i + 1 < len(hh) and (hh[i + 1]["t"] - h["t"]) * k < 120
        xa = X_ - w1 - 3 if left else X_ + 3
        _txt(c, xa, ly, s1, 7.4, "Inter-Bold", HOLE_C)
        _txt(c, xa + (0 if not left else w1), ly - 0.0 + 0, "", 5)
        s2 = USE[h["id"]]
        (_txt(c, xa - 4, ly + 0.8, s2, 5.2, "Inter", HOLE_C, "r") if left else _txt(c, xa + w1 + 5, ly + 0.8, s2, 5.2, "Inter", HOLE_C))
    # διαστάσεις: κατά μήκος (παρειά κολόνας → άξονες → παρειά κολόνας) · καθ' ύψος (πάτος – άξονας – άνω στάθμη)
    _dimh(c, sv, ZB - 0.16, [t0] + [h["t"] for h in hh] + [t1], size=8.0)
    xr = sv.P(ub, 0)[0] + 8
    _dimv(c, sv.P(ua, 0)[0] - 12, sv, ua, [sof, zc, top], size=6.0, wit=sv.P(ua, 0)[0] - 1)
    for z, s_ in ((top, "άνω στάθμη πλάκας"), (zc, "ΑΞΟΝΑΣ χιτωνίων"), (sof, "πάτος δοκού")):
        Yz = sv.P(ub, z)[1]
        c.setStrokeColorRGB(*GREY); c.setLineWidth(0.3); c.line(xr - 6, Yz, xr - 1, Yz)
        _txt(c, xr, Yz - 2.2, T.fmt(z), 6.6, "Inter-Bold", HOLE_C if z == zc else DARK)
        _txt(c, xr + 26, Yz - 2.2, s_, 5.4, "Inter", DARK)
    _txt(c, xr, sv.P(ub, sof)[1] - 13, "στάθμες από το τελικό δάπεδο του ορόφου", 4.8, "Inter", GREY)
    _txt(c, sv.P(ua, 0)[0] - 6, sv.P(ua, ZB)[1] + 3, e0, 9.0, "Inter-Bold", T.SEC_C, "r")
    _txt(c, sv.P(ub, 0)[0] + 6, sv.P(ub, ZB)[1] + 3, e1, 9.0, "Inter-Bold", T.SEC_C)
    return sv.P(ua, ZB - 0.16)[1] - 14


DOOR_HEAD = 2.25                            # κάσα πόρτας (πόρτες 2,20 παντού – ιδιοκτήτης 09/11)
WALL_F = (0.90, 0.92, 0.97)


def _door_under(h, b0, b1):
    """Αν το χιτώνιο πέφτει πάνω από πόρτα του μοντέλου (κενό ανάμεσα σε δύο τοίχους): (u0, u1) = το πάχος του τοίχου της – από τα DOORS / WALLS."""
    for hinge, _open, far in W.DOORS:
        i, j = (0, 1) if h["horiz"] else (1, 0)             # i: κατά μήκος της δοκού · j: κάθετα
        if abs(hinge[j] - far[j]) > 1e-6 or not (min(hinge[i], far[i]) < h["t"] < max(hinge[i], far[i])) or not (b0 - 0.05 <= hinge[j] <= b1 + 0.05):
            continue
        for w in W.WALLS:
            lo, hi = min(p[j] for p in w["pts"]), max(p[j] for p in w["pts"])
            a, b = min(p[i] for p in w["pts"]), max(p[i] for p in w["pts"])
            near = min(abs(a - max(hinge[i], far[i])), abs(b - min(hinge[i], far[i])))
            if lo - 1e-3 <= hinge[j] <= hi + 1e-3 and hi - lo < 0.35 and near < 0.05:
                return lo, hi
    return None


def xsec(c, h, X, Ytop, k=K(10)):
    """ΤΟΜΗ 1:10 κάθετα στη δοκό, στον άξονα του χιτωνίου – η τομή κόβεται από τα μοντέλα (tomes.draw_section), εδώ μπαίνει το χιτώνιο."""
    n, sec, x0, y0, x1, y1 = beam(h["beam"])
    bw, bh = [int(q) / 100.0 for q in sec.split("/")]
    top, sof = A.TOP_SLAB, A.beam_soffit(sec); zc = sof + bh / 2
    b0, b1 = (y0, y1) if h["horiz"] else (x0, x1)
    spec = dict(id=h["id"], axis="x" if h["horiz"] else "y", at=h["t"], span=(b0 - SIDE, b1 + SIDE))
    u0, u1 = spec["span"]
    Y0 = Ytop - (top + 0.02) * k
    Wd = (u1 - u0) * k
    look, e0, e1 = SEC_LOOK[h["beam"]]
    e_from = ENDS[h["beam"]]
    s0 = "ΤΟΜΗ ΣΤΟ %s" % h["id"]
    _txt(c, X, Ytop + 22, s0, 9.0, "Inter-Bold", HOLE_C)
    _txt(c, X + pdfmetrics.stringWidth(s0, "Inter-Bold", 9.0) + 8, Ytop + 22, "Ø%d · %s" % (round(h["d"] * 1000), USE[h["id"]]), 6.6, "Inter-SemiBold", DARK)
    _txt(c, X, Ytop + 11, "%s m από %s · %s m από %s · %s · 1:10" % (fmt(h["a"]), e_from[0], fmt(h["b"]), e_from[1], look), 5.6, "Inter", GREY)
    c.saveState()
    p = c.beginPath(); p.rect(X - 0.5, Y0 + ZB * k, Wd + 1.0, (top + 0.02 - ZB) * k + 1.0); c.clipPath(p, stroke=0, fill=0)
    cut, sv, ceils, wl = T.draw_section(c, A, spec, X, Y0, k, mode="ceil")
    c.restoreState()
    dr = _door_under(h, b0, b1)
    if dr and not cut.is_solid((dr[0] + dr[1]) / 2):       # πόρτα κάτω από τη δοκό: ο τοίχος πάνω από την κάσα της
        sv.rect(dr[0], DOOR_HEAD, dr[1], sof, fill=WALL_F, stroke=DARK, lw=0.6)
        sv.line(dr[0] - 0.05, DOOR_HEAD, dr[1] + 0.05, DOOR_HEAD, color=DARK, lw=0.9)
        sv.text((dr[0] + dr[1]) / 2, DOOR_HEAD - 0.05, "πόρτα – κάσα %s" % T.fmt(DOOR_HEAD), size=5.2, color=DARK, bg=True)
    _break(sv, u0, u1, ZB)
    # χιτώνιο: σωλήνας κάθετα στη δοκό, στη μέση του ύψους της
    d = h["d"]
    sv.rect(b0 - 0.02, zc - d / 2, b1 + 0.02, zc + d / 2, fill=(1, 1, 1))          # το φύλλο γυψοσανίδας που περνά μπροστά από τη δοκό ανοίγεται στο στόμιο
    sv.rect(b0, zc - d / 2, b1, zc + d / 2, fill=(1, 1, 1), stroke=HOLE_C, lw=1.3)
    sv.line(b0 - 0.07, zc, b1 + 0.07, zc, color=HOLE_C, lw=0.5, dash=[4, 1.5, 1, 1.5])
    sv.text((b0 + b1) / 2, zc, "%s Ø%d" % (h["id"], round(d * 1000)), size=6.0, font="Inter-Bold", color=HOLE_C, bg=True)
    # οροφές εκατέρωθεν: στάθμη + χώρος
    for cl in ceils:
        a, b = cl["u"]
        a, b = max(a, u0), min(b, u1)
        if b - a < 0.12 or (a >= b0 - 1e-3 and b <= b1 + 1e-3):
            continue
        um = (a + b) / 2 if b <= b0 + 1e-3 or a >= b1 - 1e-3 else ((a + b0) / 2 if a < b0 - 0.1 else (b1 + b) / 2)
        T._level_tag(sv, um, cl["level"], T.fmt(cl["level"]), size=6.4, color=BOARD)
        sv.text(um, cl["level"] - 0.105, "οροφή " + _room(cl["z"]), size=5.4, color=BOARD, font="Inter-Medium", bg=True)
    for ex in cut.exposed():
        a, b = max(ex["u"][0], u0), min(ex["u"][1], u1)
        if b - a > 0.12:
            sv.text((a + b) / 2, cut.slab_bot((a + b) / 2) - 0.07, "χωρίς γυψοσανίδα", size=5.0, color=GREY, bg=True)
    # διαστάσεις αριστερά: πάτος – άξονας – άνω στάθμη · στάθμες
    xl = X - 12
    _dimv(c, xl, sv, u0, [sof, zc, top], size=6.6, wit=X - 1)
    for z in (top, zc, sof):
        _txt(c, xl - 12, sv.P(u0, z)[1] - 2.2, T.fmt(z), 6.4, "Inter-Bold", HOLE_C if z == zc else DARK, "r")
    # κάτω: πλάτος δοκού = μήκος χιτωνίου · από – ως του χιτωνίου
    _dimh(c, sv, ZB - 0.065, [b0, b1], size=7.0)
    Yb = sv.P(u0, ZB)[1]
    _txt(c, X + Wd / 2, Yb - 32, "μήκος χιτωνίου %d cm (= πλάτος δοκού)" % round(bw * 100), 5.8, "Inter", DARK, "c")
    _txt(c, X + Wd / 2, Yb - 41, "το χιτώνιο από %s ως %s από το τελικό δάπεδο" % (T.fmt(zc - d / 2), T.fmt(zc + d / 2)), 5.8, "Inter", HOLE_C, "c")
    _txt(c, X - 2, Yb + 6, e0, 8.0, "Inter-Bold", T.SEC_C, "r"); _txt(c, X + Wd + 3, Yb + 6, e1, 8.0, "Inter-Bold", T.SEC_C)
    return Yb - 50


def sheet_beam(c, no, name, hs, k_el, sc_el, x_el, xs):
    hh = [h for h in hs if h["beam"] == name]
    assert len(hh) == len(xs)
    y = elevation(c, name, x_el, 742.0, hs, k_el, sc_el)
    for h, X in zip(hh, xs):
        xsec(c, h, X, min(y - 40, 520.0))
    sec = beam(name)[1]
    frame_and_title(c, no, "ΧΙΤΩΝΙΑ ΣΤΗ ΔΟΚΟ %s – ΟΨΗ ΚΑΙ ΤΟΜΕΣ" % name,
                    "Όψη της δοκού κατά μήκος με τα χιτώνια %s · τομή 1:10 σε κάθε χιτώνιο" % " · ".join(h["id"] for h in hh),
                    "ΟΡΟΦΕΣ Α΄ · Β΄ · Γ΄ · Δ΄ ΟΡΟΦΟΥ (στάθμες από το τελικό δάπεδο κάθε ορόφου)",
                    "Ξυλότυποι Σ4_ΕΦ – Σ7_ΕΦ (Γ. Κόγιας, 19/10/2026) · τοιχοποιίες Β1 %s · ανόψεις Β1 %s · ηλεκτρολογικά Β1 %s" % (W.REV, A.REV, M.REV),
                    "1:%d · 1:10 · A3" % sc_el, REV, DATE, total=TOTAL)
    c.showPage()


if __name__ == "__main__":
    raise SystemExit("ΧΙΤΩΝΙΑ ΔΟΚΩΝ: ΑΚΥΡΟ από 15/12/2026 (Γιάννης: «να ξεχάσουμε τις οπές») – δεν παράγεται φύλλο.")
