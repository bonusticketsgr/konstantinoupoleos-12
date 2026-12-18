"""ΤΟΜΕΣ ΠΕΡΑΣΜΑΤΩΝ ΚΑΛΩΔΙΩΝ – R29 (Γιάννης 18/12/2026: «κάνε μου μια τομή τα περάσματα ηλεκτρολογικών στον τοίχο και μετά χωλ»).

Δύο φύλλα 1:10. Οι τομές ΚΟΒΟΝΤΑΙ από τα μοντέλα με τη μηχανή `anopseis/tomes.py` (πλάκες, δοκοί, τοίχοι, ψευδοροφές – ποτέ με το χέρι)·
εδώ μπαίνουν από πάνω ΜΟΝΟ τα καλώδια, όπως τα έχει το ηλεκτρολογικό μοντέλο (M.TRUNKS3): κάθε κορμός που ΤΕΜΝΕΙ το επίπεδο της τομής = κύκλος
(σπιράλ Ø32), κάθε κομμάτι του που τρέχει ΔΙΠΛΑ στο επίπεδο (ως 26 cm) = γραμμή. Κουτιά διακλάδωσης / θυρίδες από τις ανόψεις (M.JBOXES).

  1-1  x 7,50   Υπν.2 | Δ3.1 | καθιστικό: οι κορμοί ΜΕΣΑ στο «φουσκωμένο» ντύσιμο της δοκού (διέλευση ΚΔ2)
  2-2  x 8,76   Υπν.2 | Δ3.1 – Τ2-06 | λωρίδα εισόδου: έξοδος κάτω από τη δοκό μέσα από την κορυφή του τοίχου, άνοδος στο κενό της λωρίδας
  3-3  x 5,70   χωλ | Δ3.1 (άνοιγμα) | καθιστικό: κάτω από τη δοκό στο άνοιγμα και άνοδος στο κενό του χωλ
  4-4  y 3,85   κατά μήκος του χωλ: πίνακας · κουτί διακλάδωσης ΚΔΛ1 · θυρίδα ΘΚ1 · κορμός Β
"""
import os, sys, math
import el_draw as D
from el_draw import P, PWR, DAT, FEED, INK, MUTE, PAGE_W, PAGE_H, SW
import el_docs as DC
import el_checks as CK

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "anopseis"))
import tomes as T

JBC = (0.70, 0.10, 0.45)
K10 = 72 / 25.4 * 1000 / 10.0
ZB = 2.16                 # η τομή φαίνεται από εδώ και πάνω (γραμμή θραύσης)
TOL = 0.26
COL = {"ΠΑΡΟΧΗ": FEED, "ΑΣΘΕΝΗ": DAT}
NAME = {"ΠΑΡΟΧΗ": "παροχή 5×16", "ΑΣΘΕΝΗ": "ασθενή", "ΚΝ": "κορμός σαλονιού – κουζίνας", "ΚΒ": "κορμός Β", "ΚΝ2": "φώτα σαλονιού", "ΚΚ": "κουζίνα", "ΚΥ1": "Υπν.1", "ΛΓ": "λουτρό γονέων"}
NTUBE = {"ΚΝ": 2}
R32 = 0.016


def bind(model):
    global M, A
    M, A = model, model.A


def C():
    return P.C


def _txt(x, y, s, size=6.0, font="Inter", col=INK, anchor="l"):
    c = C(); c.setFont(font, size); c.setFillColorRGB(*col)
    (c.drawString if anchor == "l" else c.drawRightString if anchor == "r" else c.drawCentredString)(x, y, s)


def _trunks():
    return [t for t in M.TRUNKS3 if t["id"] in NAME]


def _cables(sv, spec):
    """Προβολή των κορμών στην τομή. Επιστρέφει [(όνομα, u, z)] για τους κύκλους (τομές σπιράλ)."""
    i, j = (0, 1) if spec["axis"] == "x" else (1, 0)
    at, (u0, u1) = spec["at"], spec["span"]
    dots = []
    for t in _trunks():
        col = COL.get(t["id"], PWR)
        for a, b in zip(t["pts"], t["pts"][1:]):
            if a[2] < ZB and b[2] < ZB:
                continue
            da, db = a[i] - at, b[i] - at
            if abs(da) <= TOL and abs(db) <= TOL:                     # τρέχει δίπλα στο επίπεδο της τομής → γραμμή
                ua, ub = a[j], b[j]
                if max(ua, ub) < u0 or min(ua, ub) > u1:
                    continue
                za, zb = max(a[2], ZB), max(b[2], ZB)
                ca, cb = min(max(ua, u0), u1), min(max(ub, u0), u1)
                if abs(ub - ua) > 1e-9:                               # αποκοπή στο εύρος της τομής με παρεμβολή στο z
                    za = a[2] + (b[2] - a[2]) * (ca - ua) / (ub - ua); zb = a[2] + (b[2] - a[2]) * (cb - ua) / (ub - ua)
                    za, zb = max(za, ZB), max(zb, ZB)
                sv.line(ca, za, cb, zb, color=(1, 1, 1), lw=3.4)
                sv.line(ca, za, cb, zb, color=col, lw=1.9 if t["id"] != "ΑΣΘΕΝΗ" else 1.5, dash=[4, 1.6] if t["id"] == "ΑΣΘΕΝΗ" else None)
            elif da * db < 0:                                         # τέμνει το επίπεδο → κύκλος
                f = -da / (db - da)
                u = a[j] + (b[j] - a[j]) * f; z = a[2] + (b[2] - a[2]) * f
                if u0 <= u <= u1 and z >= ZB:
                    dots.append((t["id"], u, z))
    for tid, u, z in dots:
        n = NTUBE.get(tid, 1)
        for q in range(n):
            uu = u + (q - (n - 1) / 2) * 0.036
            X, Y = sv.P(uu, z)
            c = C(); c.setFillColorRGB(1, 1, 1); c.setStrokeColorRGB(*COL.get(tid, PWR)); c.setLineWidth(1.3); c.circle(X, Y, R32 * sv.k, stroke=1, fill=1)
            c.setFillColorRGB(*COL.get(tid, PWR)); c.circle(X, Y, 0.006 * sv.k, stroke=0, fill=1)
    return dots


def _break(sv, u0, u1, z):
    X0, Y = sv.P(u0, z); X1, _ = sv.P(u1, z)
    c = C(); c.setFillColorRGB(1, 1, 1); c.rect(X0 - 2, Y - 14, X1 - X0 + 4, 14, stroke=0, fill=1)
    c.setStrokeColorRGB(*MUTE); c.setLineWidth(0.5); c.setDash([6, 2, 1, 2]); c.line(X0 - 6, Y, X1 + 6, Y); c.setDash([])


def _dim_v(sv, u, z0, z1, s, side=1, col=INK):
    X, Y0 = sv.P(u, z0); _, Y1 = sv.P(u, z1)
    c = C(); c.setStrokeColorRGB(*col); c.setLineWidth(0.5); c.line(X, Y0, X, Y1)
    for Y in (Y0, Y1):
        c.line(X - 2.5, Y, X + 2.5, Y)
    _txt(X + 4 * side, (Y0 + Y1) / 2 - 2, s, 5.6, "Inter-SemiBold", col, "l" if side > 0 else "r")


def section(spec, X, Ytop, title, sub, ends, k=K10, labels=()):
    """Μία τομή 1:10 με το πάνω μέρος της στο Ytop. labels: [(u, z, κείμενο, χρώμα, anchor)] – ετικέτες πάνω στο σχέδιο."""
    c = C()
    u0, u1 = spec["span"]
    top = A.TOP_SLAB
    Y0 = Ytop - (top + 0.02) * k
    Wd = (u1 - u0) * k
    _txt(X, Ytop + 21, title, 9.0, "Inter-Bold", INK)
    _txt(X, Ytop + 11, sub + " · 1:10", 5.8, "Inter", MUTE)
    c.saveState()
    p = c.beginPath(); p.rect(X - 0.5, Y0 + ZB * k, Wd + 1.0, (top + 0.02 - ZB) * k + 1.0); c.clipPath(p, stroke=0, fill=0)
    cut, sv, ceils, wl = T.draw_section(c, A, spec, X, Y0, k, mode="ceil")
    c.restoreState()
    _break(sv, u0, u1, ZB)
    # στάθμες οροφής ανά τμήμα
    for cl in ceils:
        a, b = max(cl["u"][0], u0), min(cl["u"][1], u1)
        if b - a < 0.22:
            continue
        T._level_tag(sv, (a + b) / 2, cl["level"], T.fmt(cl["level"]), size=6.2, color=T.BOARD)
        nm = T._short(cl["z"])
        if sv.tw(nm, 5.2, "Inter-Medium") < b - a - 0.04:
            sv.text((a + b) / 2, cl["level"] - 0.115, nm, size=5.2, color=T.BOARD, font="Inter-Medium", bg=True)
    dots = _cables(sv, spec)
    # κουτιά διακλάδωσης και θυρίδες κοντά στο επίπεδο της τομής
    i, j = (0, 1) if spec["axis"] == "x" else (1, 0)
    for h in A.HATCHES:
        r = h["rect"]; lo, hi = (r[0], r[2]) if i == 0 else (r[1], r[3]); a, b = (r[1], r[3]) if i == 0 else (r[0], r[2])
        if lo - 0.02 <= spec["at"] <= hi + 0.02 and a >= u0 and b <= u1:
            lv = [cl["level"] for cl in ceils if cl["u"][0] - 1e-6 <= (a + b) / 2 <= cl["u"][1] + 1e-6]
            if lv:
                sv.line(a, lv[0] + 0.006, b, lv[0] + 0.006, color=(1, 1, 1), lw=4.0)
                sv.line(a, lv[0] + 0.006, b, lv[0] + 0.006, color=JBC, lw=2.4, dash=[3, 1.5])
                sv.text((a + b) / 2, lv[0] - 0.05, "θυρίδα %s %s" % (h["id"], h["size"]), size=5.6, font="Inter-SemiBold", color=JBC, bg=True)
    for b_ in M.JBOXES:
        if abs(b_["at"][i] - spec["at"]) <= 0.30 and u0 <= b_["at"][j] <= u1:
            u = b_["at"][j]; z = M.ZC
            sv.rect(u - M.JB_SIZE[0] / 2, z - M.JB_SIZE[2] / 2, u + M.JB_SIZE[0] / 2, z + M.JB_SIZE[2] / 2, fill=JBC, stroke=(1, 1, 1), lw=0.8)
            sv.text(u, z + 0.075, "%s κουτί διακλάδωσης" % b_["id"], size=5.6, font="Inter-SemiBold", color=JBC, bg=True)
    for (u, z, s, col, an) in labels:
        sv.text(u, z, s, size=5.4, font="Inter-SemiBold", color=col, bg=True, anchor=an)
    Yb = sv.P(u0, ZB)[1]
    _txt(X - 3, Yb + 5, ends[0], 8.0, "Inter-Bold", T.SEC_C, "r"); _txt(X + Wd + 3, Yb + 5, ends[1], 8.0, "Inter-Bold", T.SEC_C)
    return cut, sv, dots, Yb


def specs():
    """Τα ίχνη των τεσσάρων τομών (για τη γενική κάτοψη ΗΛ-06)."""
    return [dict(id="1", axis="x", at=7.50, span=(4.25, 5.80)), dict(id="2", axis="x", at=M.X_EF, span=(4.25, 6.05)),
            dict(id="3", axis="y", at=M.Y_SL, span=(5.55, 7.35)), dict(id="4", axis="y", at=3.85, span=(3.05, 6.55))]


def _lg(x, y):
    """Υπόμνημα (σύμβολα – όχι σημειώσεις)."""
    c = C(); _txt(x, y, "ΥΠΟΜΝΗΜΑ", 7.0, "Inter-Bold"); y -= 13
    rows = [(FEED, None, "κεντρική παροχή 5×16 mm² σε σπιράλ Ø32"), (PWR, None, "κορμός ισχυρών – σπιράλ Ø32"), (DAT, [4, 1.6], "ασθενή – δικό τους σπιράλ Ø32")]
    for col, dash, s in rows:
        c.setStrokeColorRGB(*col); c.setLineWidth(1.9); c.setDash(dash or []); c.line(x, y + 2, x + 20, y + 2); c.setDash([])
        c.setFillColorRGB(1, 1, 1); c.setLineWidth(1.3); c.circle(x + 31, y + 2, 4.2, stroke=1, fill=1)
        _txt(x + 42, y, s, 5.8); y -= 11
    _txt(x + 42, y, "γραμμή = τρέχει δίπλα στην τομή · κύκλος = τέμνει την τομή", 5.4, "Inter", MUTE); y -= 12
    c.setFillColorRGB(*JBC); c.rect(x + 4, y - 1, 12, 6, stroke=0, fill=1); _txt(x + 42, y, "ΚΔΛ κουτί διακλάδωσης στο κενό της ψευδοροφής", 5.8); y -= 11
    c.setStrokeColorRGB(*JBC); c.setLineWidth(2.4); c.setDash([3, 1.5]); c.line(x, y + 2, x + 20, y + 2); c.setDash([])
    _txt(x + 42, y, "ΘΚ θυρίδα επίσκεψης στη γυψοσανίδα", 5.8); y -= 11
    c.setStrokeColorRGB(*T.BOARD); c.setLineWidth(1.6); c.line(x, y + 2, x + 20, y + 2); _txt(x + 42, y, "γυψοσανίδα οροφής / ντύσιμο δοκού", 5.8); y -= 11
    return y


def _clear_txt():
    sof = A.beam_soffit("30/50"); lv = A.LV_PUFF
    return sof, lv, (sof - (lv + T.TB)) * 1000


def sheet_a(no="ΗΛ-16"):
    """1-1 · 2-2: η διέλευση ΚΔ2 μέσα στο ντύσιμο της Δ3.1 και η έξοδος στη λωρίδα."""
    sof, lv, clr = _clear_txt()
    y = DC.title("ΤΟΜΕΣ ΠΕΡΑΣΜΑΤΩΝ ΚΑΛΩΔΙΩΝ – ΣΤΗ ΔΟΚΟ Δ3.1 ΚΑΙ ΣΤΟΝ ΤΟΙΧΟ ΣΑΛΟΝΙ | ΥΠΝ.2")
    Ytop = y - 60
    X1 = DC.X0 + 60
    s1 = dict(id="1", axis="x", at=7.50, span=(4.25, 5.80))
    cut, sv, dots, Yb = section(s1, X1, Ytop, "ΤΟΜΗ 1-1 · οι κορμοί ΜΕΣΑ στο ντύσιμο της δοκού", "x 7,50 · Υπν.2 – Δ3.1 – καθιστικό · βλέπουμε προς ανατολή", ("Β", "Ν"),
                                labels=[(4.71, 2.325, "από βορρά: ασθενή · παροχή 5×16 · ΚΝ 2 × Ø32", INK, "r"), (4.71, 2.53, "πλαϊνό κανάλι 8,75 cm ως την πλάκα", JBC, "r")])
    _dim_v(sv, 4.75 - 0.10, lv + T.TB, sof, "καθαρό %s cm" % ("%.2f" % (clr / 10)).replace(".", ","), side=-1, col=JBC)
    sv.dim_h(ZB - 0.11, [4.75, M.Y_CW, 4.85, M.Y_CF, M.Y_CK, 5.05], size=5.4)
    X2 = X1 + (s1["span"][1] - s1["span"][0]) * K10 + 110
    s2 = dict(id="2", axis="x", at=M.X_EF, span=(4.25, 6.05))
    section(s2, X2, Ytop, "ΤΟΜΗ 2-2 · έξοδος στη λωρίδα εισόδου", "x %s · Υπν.2 – Δ3.1 / Τ2-06 – λωρίδα · βλέπουμε προς ανατολή" % ("%.2f" % M.X_EF).replace(".", ","), ("Β", "Ν"),
            labels=[(5.10, 2.255, "μέσα από την κορυφή του Τ2-06", JBC, "c"), (5.62, M.ZH - 0.07, "παροχή → λωρίδα", FEED, "c")])
    _lg(X2 + (s2["span"][1] - s2["span"][0]) * K10 + 60, Ytop + 10)
    DC.finish(no, "ΤΟΜΕΣ ΠΕΡΑΣΜΑΤΩΝ – ΔΟΚΟΣ Δ3.1 · ΤΟΙΧΟΣ", "1-1 μέσα στο ντύσιμο της Δ3.1 · 2-2 έξοδος στη λωρίδα (ΚΔ2)", "Κλίμακα 1:10 · A3")


def sheet_b(no="ΗΛ-17"):
    """3-3 · 4-4: από τη δοκό στο χωλ – κουτί διακλάδωσης, θυρίδα, πίνακας."""
    y = DC.title("ΤΟΜΕΣ ΠΕΡΑΣΜΑΤΩΝ ΚΑΛΩΔΙΩΝ – ΧΩΛ: ΚΟΥΤΙ ΔΙΑΚΛΑΔΩΣΗΣ · ΘΥΡΙΔΑ · ΠΙΝΑΚΑΣ")
    X = DC.X0 + 60
    s3 = dict(id="3", axis="y", at=M.Y_SL, span=(5.55, 7.35))
    Ytop = y - 60
    cut, sv, dots, Yb = section(s3, X, Ytop, "ΤΟΜΗ 3-3 · από το ντύσιμο της δοκού, πάνω από την οροφή, στο κενό του χωλ", "y 4,81 · κατά μήκος του πλαϊνού καναλιού του ντυσίματος · χωλ – Τ2-02 – Υπν.2 · βλέπουμε προς βορρά",
                                ("Δ", "Α"), labels=[(6.45, 2.36, "μέσα από την κορυφή του Τ2-02", JBC, "c"), (5.95, 2.36, "οροφή χωλ +2,48 περασιά με τη Δ3.1", INK, "c")])
    _lg(X + (s3["span"][1] - s3["span"][0]) * K10 + 60, Ytop + 10)
    s4 = dict(id="4", axis="y", at=3.85, span=(3.05, 6.55))
    Ytop2 = Yb - 95
    section(s4, X, Ytop2, "ΤΟΜΗ 4-4 · κατά μήκος του χωλ: πίνακας – κουτί διακλάδωσης – θυρίδα", "y 3,85 · βλέπουμε προς βορρά", ("Δ", "Α"),
            labels=[(M.XP, 2.25, "πίνακας ΓΠ ↓", FEED, "c"), (5.35, M.ZC + 0.03, "κορμός Β → Υπν.2 · λουτρό", PWR, "c")])
    DC.finish(no, "ΤΟΜΕΣ ΠΕΡΑΣΜΑΤΩΝ – ΧΩΛ", "3-3 από το ντύσιμο της Δ3.1 στο χωλ · 4-4 κουτί διακλάδωσης – θυρίδα", "Κλίμακα 1:10 · A3")
