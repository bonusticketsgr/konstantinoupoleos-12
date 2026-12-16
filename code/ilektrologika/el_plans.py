"""Στρώσεις σχεδίασης και υπόμνημα για τις κατόψεις της ηλεκτρολογικής μελέτης (A3, 1:50). Τα φύλλα είναι στο el_sheets.py.
Υπόβαθρο: μονόχρωμη κάτοψη από το μοντέλο τοιχοποιιών (apox_pro.base). Καμία σημείωση πάνω στην κάτοψη – υπόμνημα και πίνακες στη δεξιά στήλη."""
import math
import el_draw as D
from el_draw import P, PWR, LGT, SWC, DAT, FIR, HVC, AUT, FEED, BEAMC, INK, MUTE, FAINT, PAGE_W, PAGE_H, SW, ptext
import el_checks as CK
import el_geom as G

M = W = A = None
S = D.S50
OX, OY = 96.9, 67.7
PANEL_X = 900.0
ZPANEL_X = 930.0                  # R22: στις μεγεθύνσεις περασμάτων η δεξιά στήλη στενότερη → η κάτοψη γεμίζει το φύλλο
FLOORC = (0.50, 0.33, 0.12)       # οδεύσεις στο γέμισμα δαπέδου
WALLC = (0.10, 0.36, 0.72)        # οριζόντιες οδεύσεις μέσα σε τοίχο
SLABC = (0.80, 0.50, 0.10)


def bind(model):
    global M, W, A
    M, W, A = model, model.W, model.A
    CK.bind(model)
    P.PANEL_X = PANEL_X; P.PX = PANEL_X + 12; P.PW = PAGE_W - 20 - PANEL_X - 24
    P.REV, P.DATE = M.REV, M.DATE
    P.SUB1 = "%s · %s" % (M.REV, M.STATUS)


def C():
    return P.C


def set_panel(x=None):
    """Όριο της δεξιάς στήλης (pt). Χωρίς όρισμα: το κανονικό των φύλλων 1:50."""
    x = PANEL_X if x is None else x
    P.PANEL_X = x; P.PX = x + 12; P.PW = PAGE_W - 20 - x - 24


def base_quiet(v):
    """R22 – ΗΣΥΧΟ υπόβαθρο για τα φύλλα περασμάτων: τοίχοι ανοιχτό γκρι, σκυρόδεμα μεσαίο γκρι, κουφώματα, πόρτες, είδη υγιεινής, ντουλάπες έως οροφή και κουζίνα πολύ αχνά.
    ΧΩΡΙΣ έπιπλα (καναπές, κρεβάτια, τραπέζια) – δεν παίζουν ρόλο στα περάσματα. Η ίδια γεωμετρία με το P.base (μοντέλο τοιχοποιιών)."""
    t01 = P.sheet_t01; t01.M = W; c = v.c; t = getattr(v, "t", 1.0)
    for poly in W.FLOORS:
        v.poly(poly, fill=(0.972, 0.972, 0.968))
    t01.draw_core(v)
    for item in getattr(W, "EQUIP", []):
        if item[0] in ("tall", "hob", "sink", "appl") or (item[0] == "rect" and item[1] >= 9.6 and item[2] >= 7.6):
            t01.equip(v, item, False)
    for wd in W.WARDROBES:
        t01.wardrobe(v, wd["r"], washing=wd.get("washing", False), depth=wd["depth"], joinery=wd.get("joinery", False), poly=wd.get("poly"))
    c.saveState(); c.setFillColorRGB(1, 1, 1); c.setFillAlpha(0.58); c.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1); c.restoreState()
    for poly in list(W.ETICS) + list(W.ETICS5):
        v.poly(poly, fill=(0.955, 0.955, 0.96), stroke=(0.74, 0.74, 0.78), lw=0.25)
    for poly in W.COLS2:
        x0, y0, x1, y1 = W.bbox(poly)
        if (x1 - x0) >= (y1 - y0):
            yo = y0 if (y0 + y1) / 2 < 5.2 else y1
            v.rect(x0, yo if yo == y0 else yo - 0.05, x1, yo + 0.05 if yo == y0 else yo, fill=(0.62, 0.63, 0.67))
        else:
            xo = x0 if (x0 + x1) / 2 < 6.5 else x1
            v.rect(xo if xo == x0 else xo - 0.05, y0, xo + 0.05 if xo == x0 else xo, y1, fill=(0.62, 0.63, 0.67))
    for w in W.WALLS:
        v.poly(w["pts"], fill=(0.885, 0.885, 0.90), stroke=(0.52, 0.53, 0.57), lw=0.4)
    for poly in W.COLS:
        v.poly(poly, fill=(0.60, 0.61, 0.65), stroke=(0.34, 0.35, 0.40), lw=0.45)
    kinds = getattr(W, "WIN_KINDS", {})
    for i, poly in enumerate(W.WINS, 1):
        t01.draw_window(v, poly, kinds.get(i))
    for h, l, j in W.DOORS:
        v.door(h, l, j, arc=(h != j))
    for b in W.BATHS:
        v.rect(*b["counter"], stroke=(0.62, 0.63, 0.67), lw=0.45, fill=(1, 1, 1))
        x0, y0, x1, y1 = b["counter"]
        v.circle((x0 + x1) / 2, (y0 + y1) / 2, 0.14, stroke=(0.62, 0.63, 0.67), lw=0.4)
        P._toilet(v, *b["toilet"], col=(0.62, 0.63, 0.67), lw=0.45)
        if b.get("shower"):
            (gx0, gy0), (gx1, gy1) = b["screen"]
            v.line(gx0, gy0, gx1, gy1, color=(0.50, 0.62, 0.78), lw=0.9)
    for name, area, (x, y) in W.ROOMS:
        x, y = ROOM_AT.get((x, y), (x, y))
        if not D.vis(v, x, y):
            continue
        v.text(x, y, name.split(" ≈")[0], size=5.4 * (1.0 if t == 1.0 else 1.25), font="Inter-SemiBold", color=(0.70, 0.71, 0.75))


BEAM_AT = {"Δ9.5": [(9.93, 1.20, 90)], "Δ3.1": [(5.80, 5.00, 0), (7.45, 4.95, 0)], "Δ9.1": [(9.55, 8.60, 90)], "Δ12.2": [(10.55, 7.72, 0)], "Δ10.1": [(13.22, 8.86, 90)]}   # ονόματα δοκών μακριά από σημεία / γραμμές
ROOM_AT = {(0.35, 1.25): (0.35, 0.28), (5.55, 7.06): (3.30, 7.60), (5.9, 3.78): (5.92, 4.02), (11.47, 8.36): (10.85, 9.06), (10.37, 3.98): (10.62, 4.22)}   # ονόματα χώρων έξω από τους κορμούς


def beams_quiet(v, names=True):
    """R22: δοκάρια ως λεπτό διακεκομμένο περίγραμμα με το όνομά τους – χωρίς γέμισμα."""
    c = v.c; col = (0.66, 0.40, 0.04)
    for (bn, sec, x0, y0, x1, y1) in A.BEAMS:
        c.saveState(); c.setDash([3.2, 1.8]); v.rect(x0, y0, x1, y1, stroke=col, lw=0.5); c.restoreState()
        for lp in (BEAM_AT.get(bn) or ([A.BEAM_LABELS[bn]] if bn in A.BEAM_LABELS else [])) if names else []:
            if D.vis(v, lp[0], lp[1]):
                v.text(lp[0], lp[1], "%s %s" % (bn, sec), size=4.6 * getattr(v, "t", 1.0) ** 0.75, font="Inter-SemiBold", color=col, rot=lp[2], bg=True)


# R23: ονόματα χώρων της κανονικής κάτοψης (P.base) έξω από τα νέα φωτιστικά / τις αλυσίδες τους: «ΧΩΛ» έπεφτε πάνω στο νέο spot Χ4, «ΥΠΝΟΔΩΜΑΤΙΟ 1» πάνω στην αλυσίδα
# της σειράς Υ1 / Υ4, «ΚΑΘΙΣΤΙΚΟ – ΤΡΑΠΕΖΑΡΙΑ» πάνω στη νέα θέση του ΚΙΝ1. Το μοντέλο τοιχοποιιών ΔΕΝ αλλάζει – η θέση αλλάζει μόνο όσο σχεδιάζεται το υπόβαθρο.
ROOM_AT_BASE = {(5.9, 3.78): (5.58, 4.46), (3.0, 1.63): (2.65, 2.45), (5.55, 7.06): (4.85, 7.66)}      # R25: «ΚΑΘΙΣΤΙΚΟ – ΤΡΑΠΕΖΑΡΙΑ» ανάμεσα στις δύο σειρές των spots


def _base(v):
    rooms = W.ROOMS
    W.ROOMS = [(n, a, ROOM_AT_BASE.get(tuple(p), p)) for n, a, p in rooms]
    try:
        P.base(v, W, site=False, rooms=True, furniture=True)
    finally:
        W.ROOMS = rooms


def _plan(fn, title, quiet=False):
    P.begin_plan(); v = P.view(OX, OY, S); v.sym = 1.0
    if quiet:
        base_quiet(v)
    else:
        _base(v)
    kitchen_tags(v)
    fn(v)
    P.end_plan()
    P.view_title(title, "Κλίμακα 1:50"); P.scale_bar(50)
    return v


def _plan_zoom(fn, title, box, den):
    """R21: μεγέθυνση μιας ζώνης του διαμερίσματος – box = (x0, y0, x1, y1) σε m, κλίμακα 1:den, κεντραρισμένη στον χώρο του σχεδίου.
    Ό,τι είναι έξω από τον χώρο του σχεδίου κόβεται (begin_plan)."""
    s = P.mm_scale(den)
    x0, y0, x1, y1 = box
    aw, ah = (PANEL_X - 20) - 20, P.TOP - P.BOT
    w, h = (x1 - x0) * s, (y1 - y0) * s
    assert w <= aw + 1 and h <= ah + 1, "μεγέθυνση %s: %.0f × %.0f pt δεν χωρά στα %.0f × %.0f" % (title, w, h, aw, ah)
    ox = 20 + (aw - w) / 2 - x0 * s
    py = (PAGE_H - P.TOP) + (ah - h) / 2                       # πάνω αριστερή γωνία του κουτιού από την κορυφή της σελίδας
    oy = py - y0 * s
    P.begin_plan(); v = P.view(ox, oy, s); v.sym = 1.0; v.zoom = den
    c = C(); c.saveState(); cp = c.beginPath()
    (X0, Y1), (X1, Y0) = v.p(x0, y1), v.p(x1, y0)
    cp.rect(X0, Y1, X1 - X0, Y0 - Y1); c.clipPath(cp, stroke=0, fill=0)        # μόνο το κουτί της μεγέθυνσης – τίποτα έξω από αυτό
    _base(v)
    kitchen_tags(v)
    fn(v)
    c.restoreState()
    c.setStrokeColorRGB(*INK); c.setLineWidth(0.7); c.rect(X0, Y1, X1 - X0, Y0 - Y1, stroke=1, fill=0)
    P.end_plan()
    P.view_title(title, "Κλίμακα 1:%d" % den); P.scale_bar(den, marks=(0, 1, 2, 3))
    return v


def plan_extent(x0, y0, den):
    """Το ορθογώνιο (m) που δείχνει μια μεγέθυνση που γεμίζει το φύλλο, με αρχή (x0, y0) και κλίμακα 1:den."""
    s = P.mm_scale(den)
    return (x0, y0, x0 + (ZPANEL_X - 40) / s, y0 + (P.TOP - P.BOT) / s)


def _plan_fill(fn, title, x0, y0, den, bar="l"):
    """R22: μεγέθυνση που ΓΕΜΙΖΕΙ όλο τον χώρο σχεδίου του φύλλου – πάνω αριστερή γωνία = (x0, y0) m, κλίμακα 1:den. Καλείται με set_panel(ZPANEL_X).
    Σύμβολα × 0,62, κείμενα × 1,45, αποστάσεις ετικετών × 0,58 → στο 1:25 όλα ≈ 1,2–1,45 φορές μεγαλύτερα από το 1:50 και η γεωμετρία 2 φορές."""
    s = P.mm_scale(den)
    P.begin_plan(); v = P.view(20 - x0 * s, (PAGE_H - P.TOP) - y0 * s, s); v.sym = 0.62; v.t = 1.45; v.labk = 0.58; v.zoom = den
    ex = plan_extent(x0, y0, den); v.box = (ex[0] + 0.03, ex[1] + 0.03, ex[2] - 0.14, ex[3] - 0.07)        # κείμενα μόνο μέσα στο σχέδιο (el_draw.vis)
    base_quiet(v)
    kitchen_tags(v)
    fn(v)
    P.end_plan()
    P.view_title(title, "Κλίμακα 1:%d" % den)
    P.scale_bar(den, x=34 if bar == "l" else P.PANEL_X - 48 - 2 * s, y=(P.TOP - 36) if bar == "tr" else (P.BOT + 16), marks=(0, 1, 2))
    return v


def kitchen_tags(v):
    """R17: ψυγείο στη ΝΔ γωνία της κουζίνας · πλυντήριο πιάτων δεξιά του νεροχύτη (τα έπιπλα του σχεδίου τοιχοποιιών δεν τα γράφουν)."""
    f, d = M.FRIDGE, M.DISHW
    D.halo_text(v, (f[0] + f[2]) / 2, (f[1] + f[3]) / 2 + 0.16, "ΨΥΓΕΙΟ", size=3.8 * getattr(v, "t", 1.0), color=MUTE)
    D.halo_text(v, (d[0] + d[2]) / 2, d[1] + 0.07, "ΠΛ. ΠΙΑΤΩΝ", size=3.4 * getattr(v, "t", 1.0), color=MUTE)


def _finish(no, theme, sub2, scale="Κλίμακα 1:50 · A3"):
    P.finish(no, theme, sub2, M.BASE_TXT, scale)


def _opt(t, i):
    return t[i] if len(t) > i else {}


# ================================================================ στρώσεις σχεδίασης
def panel(v, lab=True, lab_off=(0.42, -0.02), anchor="l"):
    D.zone(v, M.TN, FEED, alpha=0.06, dash=(2.2, 1.4), lw=0.6)
    p = M.PANEL
    D.panel(v, (p["x"] - 0.10, p["y0"], p["x"], p["y1"]), lab="ΓΠ" if lab else None, lab_off=lab_off, anchor=anchor)
    if lab:
        D.halo_text(v, (M.TN[0] + M.TN[2]) / 2 - 0.03, M.TN[1] + 0.13, "ΤΝ", size=4.6, color=FEED)


def lights(v, labels=False, groups=False, faint=False):
    col = (0.93, 0.74, 0.42) if faint else LGT
    # R23: κλιμακοστάσιο χωρίς ψευδοροφή – ΚΛ1–ΚΛ3 χωνευτά στον ψευδοδοκό καλωδίων + απλίκα ΚΛ4 στον Τ2-10 (κοινόχρηστος πίνακας: γκρι, με το όνομά τους)
    for q in M.STAIR_SPOTS:
        D.spot(v, q[2], q[3], q[1], col=STAIRC, lab=q[0] if labels else None, lab_off=SPOT_LAB.get(q[0], (0.0, -0.13)))
    for l in getattr(M, "STAIR_WALL", []):
        D.wall_light(v, l[2], l[3], "N", col=STAIRC, kind="ap", lab=l[0] if labels else None, lab_off=WL_LAB.get(l[0]))
    for q in M.SPOTS:
        D.spot(v, q[2], q[3], q[1], col=col, lab=q[0] if labels else None, lab_off=SPOT_LAB.get(q[0], (0.0, -0.13)))
    for (n, x, y, g, t) in M.PENDANTS:
        D.pendant(v, x, y, col=col, lab=n if labels else None, lab_off=PEND_LAB.get(n, (0.0, -0.19)))
    for (n, a, b, g, t) in M.LED:
        D.led_line(v, a, b, col=col, lab=(n if (labels and t) else None))
        if labels and n in LED_LAB:                       # R24: ετικέτα κατά μήκος της ταινίας (κρυφό LED της σκοτίας)
            lx, ly, lr, ls = LED_LAB[n]
            D.halo_text(v, lx, ly, ls, size=4.0 * getattr(v, "t", 1.0), color=col, font="Inter-Medium", rot=lr)
    if labels and getattr(M, "LED_PSU", None):             # R27: το τροφοδοτικό του LED6 ξανά (R26: χωρίς)
        led_psu(v)
    for (n, x, y, g, t) in M.EXT_SPOTS:
        D.spot(v, x, y, "s65", col=col, lab=n if labels else None, lab_off=(0.0, -0.13))
    for l in M.WALL_LIGHTS:
        D.wall_light(v, l[1], l[2], l[3], col=col, kind=l[4], lab=l[0] if labels else None, lab_off=WL_LAB.get(l[0]))
    for e in M.EMERGENCY:
        D.wall_dev(v, e[1], e[2], e[3], "Α", col=(0.15, 0.55, 0.25) if not faint else (0.6, 0.8, 0.65), lab=e[0] if labels else None, lab_off=EM_LAB.get(e[0]))
    if groups:
        for g, x, y in GROUP_TAGS:
            X, Y = v.p(x, y)
            P.pill(X, Y, g, None, STAIRC if g == "ΚΧ" else LGT, "c", 5.6)


def led_psu(v, at=None, lab=True):
    """R24: το τροφοδοτικό 24 V του κρυφού LED6 (M.LED_PSU) – μικρό γεμάτο ορθογώνιο «ΤΡ» μέσα στο κενό της λωρίδας, κάτω από τη θυρίδα ΘΕ1."""
    x, y = at or M.LED_PSU["at"]
    if not D.vis(v, x, y):
        return
    k = getattr(v, "sym", 1.0); w, h = 0.085 * k, 0.05 * k
    v.rect(x - w, y - h, x + w, y + h, fill=LGT, stroke=(1, 1, 1), lw=0.5)
    X, Y = v.p(x, y)
    ptext(X, Y, "ΤΡ", 3.7 * getattr(v, "t", 1.0), "Inter-Bold", (1, 1, 1), "c", 0, False)
    if lab:
        D.halo_text(v, x + PSU_LAB[0], y + PSU_LAB[1], "24 V", size=3.9 * getattr(v, "t", 1.0), color=LGT, font="Inter-Medium")


EM_LAB = {"ΦΑ1": (-0.16, 0.17)}             # R24: κάτω από το σύμβολο – δυτικά του περνά η αλυσίδα διαστάσεων της βόρειας σειράς (y 5,50)
PSU_LAB = (0.0, -0.105)                     # ετικέτα «24 V» πάνω από το σύμβολο του τροφοδοτικού
STAIRC = (0.62, 0.62, 0.67)                 # φωτιστικά κλιμακοστασίου – κοινόχρηστος πίνακας
LED_LAB = {"LED6": (8.225, 7.52, 90, "LED6 κρυφό στη σκοτία του κούτελου")}      # R27: ξανά (ανόψεις R36) · R26: χωρίς LED6 · R24 (x, y, γωνία, κείμενο)
SPOT_LAB = {}
WL_LAB = {"ΚΛ4": (0.0, -0.26)}
PEND_LAB = {"ΚΡ1": (0.27, 0.03), "ΚΡ2": (-0.27, 0.03)}  # ετικέτα δίπλα στο σύμβολο, προς το κρεβάτι (πάνω του περνά το LED κεφαλαριού, κάτω η αλυσίδα διαστάσεων)
# R25: ετικέτες ομάδων (ανόψεις Β1 R34) – σ1 οι δύο σειρές των μονών, σ2 τα διπλά του τραπεζακίου · R24: πλήρης κάναβος (ανόψεις Β1 R33) – σ1 οι δύο μέσα σειρές, σ2 οι δύο σειρές των τοίχων, λ το κρυφό LED6 της σκοτίας (πάνω στη γραμμή κάθε σειράς, ανάμεσα στις στήλες)
# R23: ετικέτες ομάδων για τον νέο κάναβο (ανόψεις Β1 R32) – σ1 βόρεια + μεσαία σειρά του καθιστικού, σ2 νότια, τ κρεμαστό τραπεζιού, θ LED + κρεμαστά κομοδίνων
GROUP_TAGS = [("σ1", 4.575, 6.30), ("σ1", 4.575, 8.20), ("β", 8.60, 5.72), ("τ", 7.50, 7.25), ("σ2", 3.86, 6.85), ("λ", 8.52, 7.20), ("ε", 12.405, 8.88), ("ζ", 2.65, 1.20), ("η", 4.45, 3.58), ("θ", 4.38, 0.36),
              ("κ", 7.50, 2.45), ("μ", 6.05, 1.25), ("ν", 2.05, 4.42), ("μ2", 5.40, 3.06), ("ν2", 2.86, 4.78), ("ε2", 12.75, 8.22), ("ξ1", 3.40, 10.62), ("ξ2", -0.42, 0.70), ("ξ3", 11.15, 2.42),
              ("ΚΧ", 10.42, 6.45)]


# R22: ετικέτες ΜΟΝΟ για τις μεγεθύνσεις 1:25 (θέση σε m από το σημείο, χωρίς την κλιμάκωση labk) – εκεί όπου πρίζα και διακόπτης είναι στο ίδιο σημείο
# του τοίχου (η πρίζα κάτω από τον διακόπτη) ή πολλά σημεία μαζί, και η ετικέτα έπεφτε πάνω στο σύμβολο του διπλανού.
ZOOM_LAB = {"Π03": (-0.20, 0.07),      # κάτω από τον Δ2: ο αριθμός δυτικά των «σημαιών» του διακόπτη
            "Π07": (-0.15, 0.14),      # κάτω από τον Δ3: νότια των σημαιών, δυτικά του κορμού της κουζίνας (x 9,35)
            "Δ10": (0.40, -0.04),      # ΝΔ γωνία Υπν.1: μακριά από το μοτέρ του ρολού και τον Δ14
            "Π10": (-0.20, 0.07),      # κάτω από τον Δ6 (χωλ)
            "Π20": (-0.20, 0.07), "Π21": (0.20, 0.07),   # κομοδίνα Υπν.1, κάτω από τους Δ8 / Δ9: προς τα έξω από το κρεβάτι
            "Π23": (-0.17, -0.06),     # κάτω από τον Δ7 (πόρτα Υπν.1)
            "Π41": (0.12, -0.13)}      # κάτω από τον Δ11 (πόρτα Υπν.2)


def _zlab(v, name, off):
    k = getattr(v, "labk", 1.0)
    z = ZOOM_LAB.get(name) if k != 1.0 else None
    return (z[0] / k, z[1] / k) if z else off


def switches(v, labels=False, func=False, faint=False):
    col = (0.55, 0.68, 0.86) if faint else SWC
    for s in M.SWITCHES:
        kinds = tuple(k for k, g in s[4])
        lab = None
        if labels:
            lab = s[0] + ((" " + "·".join(g for k, g in s[4] if not g.startswith("W"))) if func else "")
        D.switch(v, s[1], s[2], s[3], kinds, col=col, lab=lab, lab_off=_zlab(v, s[0], SW_LAB.get(s[0])))


SW_LAB = {"Δ1": (-0.62, -0.02), "Δ3": (-0.72, 0.04), "Δ2": (0.10, 0.50), "Δ4": (-0.42, 0.30), "Δ5": (0.48, 0.02), "Δ6": (0.0, 0.46), "Δ7": (0.22, -0.42),
          "Δ8": (0.06, 0.52), "Δ9": (-0.06, 0.52), "Δ10": (-0.02, -0.44), "Δ11": (0.56, 0.06), "Δ12": (0.60, 0.10), "Δ13": (-0.62, 0.10),
          "Δ14": (0.60, 0.12), "Δ15": (-0.42, -0.34), "Δ16": (0.62, 0.16), "Δ17": (0.56, -0.10), "Δ18": (-0.08, -0.46), "Δ19": (-0.60, 0.10)}


def sockets(v, labels=False, faint=False, circ=False):
    col = (0.90, 0.60, 0.60) if faint else PWR
    for s in M.SOCKETS:
        if not M.drawn(s[0]):
            continue
        opt = _opt(s, 10)
        lab = None
        if labels:
            lab = s[0][1:] if not circ else "%s·%s" % (s[0][1:], s[7])
        if s[5] == "fix":
            D.fixed_out(v, s[1], s[2], s[3], col=col, lab=lab, lab_off=_zlab(v, s[0], SOCK_LAB.get(s[0], opt.get("lab_off"))))
        else:
            D.socket(v, s[1], s[2], s[3], n=s[4], col=col, kind=s[5], lab=lab, lab_off=_zlab(v, s[0], SOCK_LAB.get(s[0], opt.get("lab_off"))))
    if not M.SHOW_HVAC:                                         # R20: παροχές μηχανημάτων στο φύλλο κλιματισμού
        return
    for f in M.FIXED:
        D.fixed_out(v, f[1], f[2], f[3], col=HVC if not faint else (0.78, 0.68, 0.88), lab=f[0] if labels else None, lab_off=FIX_LAB.get(f[0]))
    for f in M.FIXED_FREE:
        x, y = f[1], f[2]
        v.rect(x - 0.06, y - 0.06, x + 0.06, y + 0.06, fill=HVC if not faint else (0.78, 0.68, 0.88), stroke=(1, 1, 1), lw=0.8)


SOCK_LAB = {"Π55": (0.0, -0.30), "Π54": (0.0, 0.42), "Π51": (-0.02, 0.36), "Π52": (0.16, 0.36), "Π50": (0.0, 0.36), "Π12": (0.42, 0.06), "Π11": (0.42, -0.02),
            "Π13": (0.0, -0.36), "Π14": (-0.02, -0.34), "Π08": (-0.36, -0.20), "Π60": (0.02, 0.38), "Π44": (-0.44, 0.10), "Π63": (0.44, -0.10),
            "Π31": (-0.40, 0.0), "Π33": (-0.40, 0.0), "Π24": (0.42, 0.12), "Π62": (-0.42, -0.06), "Π04": (0.40, -0.10), "Π61": (-0.42, 0.10)}
FIX_LAB = {"ΑΘ": (0.42, -0.06), "ΚΛ": (0.42, 0.06), "ΚΜ3": (0.46, 0.0)}


def shutters(v, labels=False, faint=False):
    col = (0.72, 0.78, 0.90) if faint else SWC
    for sh in M.SHUTTERS:
        x, y, d = sh["motor"]
        nx, ny = D.VEC[d]
        mx, my = x + nx * 0.02, y + ny * 0.02
        D.wall_dev(v, x, y, d, "Μ", col=col, r=0.06, lab=None)


def data(v, labels=False, faint=False):
    col = (0.55, 0.80, 0.74) if faint else DAT
    c_ = M.DATA_CAB
    D.cabinet(v, c_, col=col, lab="ΚΑ" if labels else None, lab_off=(0.0, -0.36))
    for d in M.DATA:
        D.data_out(v, d[1], d[2], d[3], n=d[4], col=col, lab=d[0] if labels else None, lab_off=DATA_LAB.get(d[0]))
    for t in M.TV:
        D.data_out(v, t[1], t[2], t[3], col=col, kind="tv", lab=t[0] if labels else None, lab_off=DATA_LAB.get(t[0]))
    for d in M.WALL_DEV:
        cc = {"data": col, "alarm": (0.45, 0.30, 0.10) if not faint else (0.80, 0.72, 0.60), "fire": FIR if not faint else (0.92, 0.65, 0.72)}[d[6]]
        D.wall_dev(v, d[1], d[2], d[3], d[4], col=cc, lab=d[0] if labels else None, lab_off=DEV_LAB.get(d[0]))
    for m in M.MOTION:
        D.ceil_dev(v, m[1], m[2], "Κ", col=(0.45, 0.30, 0.10) if not faint else (0.80, 0.72, 0.60), r=0.085, lab=m[0] if labels else None)


DATA_LAB = {"D1": (-0.10, -0.42), "TV1": (0.16, -0.42), "D3": (-0.06, -0.40), "TV2": (0.20, -0.40), "D5": (-0.06, -0.40), "TV3": (0.22, -0.40),
            "D2": (0.06, 0.42), "D4": (0.10, 0.42), "D6": (0.46, -0.04)}
DEV_LAB = {"ΘΤ": (-0.50, -0.26), "ΠΛ": (-0.50, 0.06), "ΚΟ": (0.46, 0.06), "ΦΕ": (0.46, -0.06)}


def detectors(v, labels=False, ring=False, faint=False):
    col = (0.93, 0.62, 0.72) if faint else FIR
    for (n, k, x, y, t) in list(M.DETECTORS) + [q for q in A.DETECTORS if q[0] == "ΑΚ6"]:      # οι θέσεις του ηλεκτρολογικού μοντέλου (ΑΚ1 στο κέντρο φατνώματος του κανάβου) + ο κοινόχρηστος
        common = (n == "ΑΚ6")
        D.detector(v, x, y, kind=k, col=(0.70, 0.70, 0.74) if common else col, lab=(n if labels else None), ring=(A.CRIT["det_wall"] if (ring and not common) else None))


def thermostats(v, labels=False, faint=False):
    if not M.SHOW_HVAC:                                         # R20: θερμοστάτες, χειριστήριο, συλλέκτης στο φύλλο ενδοδαπέδιας / κλιματισμού
        return
    col = (0.50, 0.74, 0.82) if faint else AUT
    for t in M.THERMOSTATS:
        D.wall_dev(v, t[1], t[2], t[3], "Θ", col=col, lab=t[0] if labels else None, lab_off=TH_LAB.get(t[0]), off=_opt(t, 7).get("off", 0.0))
    a = M.AC_CTRL
    D.wall_dev(v, a[1], a[2], a[3], "Χ", col=HVC if not faint else (0.78, 0.68, 0.88), lab=a[0] if labels else None, lab_off=(0.12, 0.44))
    D.cabinet(v, M.MANIFOLD, col=col, lab="ΣΛ+ΚΖ" if labels else None, lab_off=(-0.10, -0.38))


TH_LAB = {"Θ1": (-0.10, 0.44), "Θ2": (0.02, -0.44), "Θ3": (0.0, -0.44), "Θ4": (-0.06, 0.44), "Θ5": (0.30, -0.36)}


def ac_units(v, labels=False, faint=False):
    if not M.SHOW_HVAC:
        return
    col = (0.78, 0.68, 0.88) if faint else HVC
    for u in A.UNITS:
        D.unit_rect(v, u["rect"], col=col, lab=u["id"] if labels else None, dashed=True)
    for u in A.SPLITS:
        D.unit_rect(v, u["rect"], col=col, lab=u["id"] if labels else None, alpha=0.35, lab_off=(0.0, -0.32) if u["id"] == "ΚΜ2" else (0.62, 0.0))
    D.unit_rect(v, M.AC_OUT, col=col, lab="ΕΜ multi-split 12 kW" if labels else None, dashed=True, alpha=0.08, size=5.0)
    D.unit_rect(v, M.HP_RECT, col=col, lab="ΑΘ 9 kW" if labels else None, dashed=True, alpha=0.08, size=5.0, lab_off=(0.40, 0.12))


def beams(v, names=False):
    for (bn, sec, x0, y0, x1, y1) in A.BEAMS:
        lp = A.BEAM_LABELS.get(bn) if names else None
        P.beam(v, (x0, y0, x1, y1), ("%s %s" % (bn, sec)) if lp else None, (lp[0], lp[1]) if lp else None, lp[2] if lp else 0)


# ================================================================ υπόμνημα (προσθήκες στο P.LEG)
def _leg():
    L = P.LEG
    L["e_panel"] = ("ΓΠ ηλεκτρικός πίνακας – χωνευτός, στο δυτικό άκρο του χωλ (τοίχος λουτρού γονέων)", lambda v: D.panel(v, (0.08, -0.07, 0.34, 0.07)))
    L["e_tn"] = ("ΤΝ τεχνική ντουλάπα = ΚΕΝΤΡΟ ΑΣΘΕΝΩΝ (modem, δίκτυο, συναγερμός)", lambda v: D.zone(v, (0.04, -0.08, 0.38, 0.08), FEED, alpha=0.08))
    L["e_sock"] = ("Ρευματοδότης σούκο 16 A, ύψος 0,30 (ή όπως ο πίνακας)", lambda v: D.socket(v, 0.21, 0.06, "N"))
    L["e_sock2"] = ("Διπλός / πολλαπλός ρευματοδότης (ένα στέλεχος ανά θέση)", lambda v: D.socket(v, 0.21, 0.06, "N", n=2))
    L["e_usb"] = ("Διπλός ρευματοδότης με φόρτιση USB-C", lambda v: D.socket(v, 0.21, 0.06, "N", n=2, kind="usb"))
    L["e_sockip"] = ("Ρευματοδότης στεγανός IP44 (λουτρό) / IP55 (εξώστης)", lambda v: D.socket(v, 0.21, 0.06, "N", kind="ip"))
    L["e_ded"] = ("Ρευματοδότης αποκλειστικής γραμμής (συσκευή)", lambda v: D.socket(v, 0.21, 0.06, "N", kind="ded"))
    L["e_fix"] = ("Μόνιμη παροχή – έξοδος καλωδίου (εστίες, πετσετοκρεμάστρα)", lambda v: D.fixed_out(v, 0.21, 0.07, "N"))
    L["e_fixm"] = ("Παροχή μηχανήματος κλιματισμού / διακόπτης απομόνωσης", lambda v: D.fixed_out(v, 0.21, 0.07, "N", col=HVC))
    L["e_sw"] = ("Διακόπτης απλός – ένα στέλεχος ανά πλήκτρο, ύψος 1,10", lambda v: D.switch(v, 0.16, 0.09, "N", ("1",)))
    L["e_sw2"] = ("Αλέ-ρετούρ (σημαία και στα δύο άκρα)", lambda v: D.switch(v, 0.16, 0.09, "N", ("2",)))
    L["e_swx"] = ("Ενδιάμεσος αλέ-ρετούρ (τρίτη θέση)", lambda v: D.switch(v, 0.16, 0.09, "N", ("X",)))
    L["e_dimmer"] = ("Dimmer – ροοστάτης LED (τελεία)", lambda v: D.switch(v, 0.16, 0.09, "N", ("D",)))
    L["e_roll"] = ("Πλήκτρο ρολού ▲▼", lambda v: D.switch(v, 0.16, 0.09, "N", ("R",)))
    L["e_motor"] = ("Μ παροχή μοτέρ ρολού, ψηλά στην παραστάδα (+2,35)", lambda v: D.wall_dev(v, 0.21, 0.07, "N", "Μ", col=SWC, r=0.06))
    L["e_grp"] = ("Ομάδα αφής (γράμμα) – τα φωτιστικά που ανάβουν μαζί", lambda v: P.pill(v.p(0.21, 0)[0], v.p(0.21, 0)[1], "σ1", None, LGT, "c", 5.6))
    L["e_spot"] = ("Χωνευτό spot LED 9 W, βαθιά χωνευτό (χωρίς θάμβωση)", lambda v: D.spot(v, 0.21, 0))
    L["e_spot44"] = ("Χωνευτό spot IP44 (λουτρά)", lambda v: D.spot(v, 0.21, 0, "s44"))
    L["e_extc"] = ("ΕΚ κυλινδρικό φωτιστικό ΟΡΟΦΗΣ εξώστη, επίτοιχο IP65, σε ζεύγη ανά 0,45 στη μέση του βάθους – όπως τα προοπτικά", lambda v: D.spot(v, 0.21, 0, "s65"))
    L["e_spot65"] = ("Χωνευτό spot IP65 (πάνω από το ντους)", lambda v: D.spot(v, 0.21, 0, "s65"))
    L["e_pend"] = ("ΚΡ παροχή ΚΡΕΜΑΣΤΟΥ (κουτί οροφής + ενίσχυση): ΚΡ-Τ γραμμικό πάνω από το τραπέζι · ΚΡ1 / ΚΡ2 στα κομοδίνα του Υπν.1", lambda v: D.pendant(v, 0.21, 0, r=0.085))
    L["e_spot2"] = ("ΔΣ ΔΙΠΛΟ χωνευτό spot: ένα σώμα, 2 κεφαλές 36° ρυθμιζόμενες (2 × 9 W)", lambda v: D.spot(v, 0.21, 0, "t"))
    L["e_stairl"] = ("ΚΛ φωτιστικά κλιμακοστασίου (κοινόχρηστος πίνακας): ΚΛ1–ΚΛ3 χωνευτά στον ψευδοδοκό καλωδίων · ΚΛ4 απλίκα +2,10", lambda v: D.spot(v, 0.21, 0, col=STAIRC))
    L["e_track"] = ("Ράγα φωτισμού Ρ1 μαγνητική 48 V, χωνευτή, 2,40 m – πάνω από τον καναπέ", lambda v: D.track(v, (0.03, 0), (0.40, 0), heads=3))
    L["e_led"] = ("Γραμμικό LED: κεφαλάρι Υπν.1 · κάτω από τα ντουλάπια κουζίνας · σκοτία λουτρού · LED6 κρυφό στη σκοτία του κούτελου του κλιματιστικού", lambda v: D.led_line(v, (0.03, 0), (0.40, 0)))
    L["e_psu"] = ("ΤΡ τροφοδοτικό 24 V του κρυφού LED6 – στο κενό της λωρίδας, κάτω από τη θυρίδα του κλιματιστικού", lambda v: led_psu(v, at=(0.21, 0), lab=False))
    L["e_ap"] = ("Απλίκα ανάγνωσης κομοδίνου, +1,15", lambda v: D.wall_light(v, 0.21, 0.06, "N"))
    L["e_mir"] = ("Παροχή καθρέπτη με φως, +1,90", lambda v: D.wall_light(v, 0.21, 0.06, "N", kind="mir"))
    L["e_ext"] = ("ΕΤ χαμηλό φωτιστικό τοίχου IP65, +0,55, έξω από τον τοίχο της TV (όπως το προοπτικό)", lambda v: D.wall_light(v, 0.21, 0.06, "N", kind="ext"))
    L["e_emerg"] = ("Α φωτιστικό ασφαλείας αυτόνομο 1 h (πάνω από την πόρτα εισόδου)", lambda v: D.wall_dev(v, 0.21, 0.07, "N", "Α", col=(0.15, 0.55, 0.25)))
    L["e_strip"] = ("Λωρίδα εισόδου με την καναλάτη ΚΜ1 (οροφή +2,48) – ανόψεις R23", lambda v: D.zone(v, (0.04, -0.08, 0.38, 0.08), LGT, alpha=0.08))
    L["e_data"] = ("Λήψη δικτύου RJ45 Cat 6A", lambda v: D.data_out(v, 0.21, 0.07, "N"))
    L["e_data2"] = ("Διπλή λήψη RJ45 (γραμμή)", lambda v: D.data_out(v, 0.21, 0.07, "N", n=2))
    L["e_tv"] = ("Λήψη TV / δορυφορική (ομοαξονικό)", lambda v: D.data_out(v, 0.21, 0.07, "N", kind="tv"))
    L["e_cab"] = ("ΚΑ κέντρο ασθενών μέσα στην ΤΝ: modem – router, switch, διανομή TV", lambda v: D.cabinet(v, (0.06, -0.07, 0.36, 0.07)))
    L["e_wdev"] = ("ΘΤ θυροτηλεόραση · Κ μπουτόν κουδουνιού", lambda v: D.wall_dev(v, 0.21, 0.07, "N", "ΘΤ", col=DAT))
    L["e_alarm"] = ("Συναγερμός (προεγκατάσταση): Π πληκτρολόγιο · Κ ανιχνευτής κίνησης · ΠΣ πίνακας", lambda v: D.wall_dev(v, 0.21, 0.07, "N", "Π", col=(0.45, 0.30, 0.10)))
    L["e_contact"] = ("Μαγνητική επαφή κουφώματος / πόρτας εισόδου – καλώδιο 4×0,22", lambda v: v.circle(0.21, 0, 0.05, fill=(0.45, 0.30, 0.10)))
    L["e_weak"] = ("Καλώδια ασθενών σε αστέρα από το κέντρο ασθενών – χωριστοί σωλήνες από τα ισχυρά", lambda v: D.route(v, [(0.03, 0), (0.40, 0)], col=DAT, lw=1.2, halo=False))
    L["e_det"] = ("Ανιχνευτής καπνού φωτοηλεκτρικός (ΕΛΟΤ EN 54-7)", lambda v: D.detector(v, 0.21, 0, r=0.07))
    L["e_heat"] = ("Ανιχνευτής θερμοδιαφορικός – κουζίνα (EN 54-5)", lambda v: D.detector(v, 0.21, 0, kind="heat", r=0.07))
    L["e_detc"] = ("Ανιχνευτής / φωτιστικά κλιμακοστασίου – κοινόχρηστος πίνακας (γκρι)", lambda v: D.detector(v, 0.21, 0, col=(0.70, 0.70, 0.74), r=0.07))
    L["e_ring"] = ("Ακτίνα 0,50 m γύρω από ανιχνευτή – χωρίς τοίχο / φωτιστικό", lambda v: (C().saveState(), C().setDash([1.5, 1.5]), v.circle(0.21, 0, 0.09, stroke=FIR, lw=0.4), C().restoreState()))
    L["e_fpanel"] = ("ΠΣ πίνακας συναγερμού – πυρανίχνευσης του διαμερίσματος (στην ΤΝ)", lambda v: D.cabinet(v, (0.06, -0.07, 0.36, 0.07), col=FIR))
    L["e_floop"] = ("Βρόχος ανιχνευτών 2×1,5 πυράντοχο, στο κενό της ψευδοροφής", lambda v: D.route(v, [(0.03, 0), (0.40, 0)], col=FIR, lw=1.3, halo=False))
    L["e_siren"] = ("Σ σειρήνα συναγερμού μέσα στο διαμέρισμα", lambda v: D.ceil_dev(v, 0.21, 0, "Σ", col=FIR, r=0.075, fill=True))
    L["e_rep"] = ("Φ φωτεινός επαναλήπτης στο πλατύσκαλο", lambda v: D.wall_dev(v, 0.21, 0.07, "N", "Φ", col=FIR))
    L["e_th"] = ("Θ θερμοστάτης χώρου, +1,50", lambda v: D.wall_dev(v, 0.21, 0.07, "N", "Θ", col=AUT))
    L["e_man"] = ("ΣΛ συλλέκτης ενδοδαπέδιας 7 κυκλωμάτων + ΚΖ κέντρο ζωνών (ντουλάπα χωλ, κατά Θ03)", lambda v: D.cabinet(v, (0.06, -0.07, 0.36, 0.07), col=AUT))
    L["e_loop"] = ("Κύκλωμα ενδοδαπέδιας Κ1–Κ7 και ο θερμοστάτης που το ελέγχει (χρώμα = ζώνη)", lambda v: P.pill(v.p(0.21, 0)[0], v.p(0.21, 0)[1], "Κ6", "Θ2", (0.20, 0.55, 0.85), "c", 5.4))
    L["e_bus"] = ("Δίαυλος θερμοστάτη 2×2×0,8 σε αστέρα προς το ΚΖ", lambda v: D.route(v, [(0.03, 0), (0.40, 0)], col=AUT, lw=0.9, dash=[2.2, 1.4], halo=False))
    L["e_fsens"] = ("Αισθητήριο θερμοκρασίας δαπέδου (λουτρά)", lambda v: v.circle(0.21, 0, 0.045, fill=AUT))
    L["e_ctrl"] = ("Χ ενσύρματο χειριστήριο καναλάτης ΚΜ1 / καλώδια εντολών μηχανημάτων", lambda v: D.wall_dev(v, 0.21, 0.07, "N", "Χ", col=HVC))
    L["e_unit"] = ("Μονάδα κλιματισμού / αντλία θερμότητας (θέσεις: ανόψεις R23, εξωτερικές ενδεικτικά)", lambda v: D.unit_rect(v, (0.04, -0.07, 0.38, 0.07), dashed=True))
    L["e_feed"] = ("Κεντρική παροχή 5×16 mm² από το shaft (από τον πίνακα της αποθήκης)", lambda v: D.route(v, [(0.03, 0), (0.40, 0)], col=FEED, lw=2.6, halo=False))
    L["e_trunk"] = ("Κορμός κυκλωμάτων στο κενό της ψευδοροφής", lambda v: D.route(v, [(0.03, 0), (0.40, 0)], col=PWR, lw=2.2, halo=False))
    L["e_hvacr"] = ("Παροχές μηχανημάτων κλιματισμού στο κενό της ψευδοροφής", lambda v: D.route(v, [(0.03, 0), (0.40, 0)], col=HVC, lw=2.0, halo=False))
    L["e_wallrun"] = ("Μέσα σε τοίχο / έπιπλο, χαμηλά (κάτω από δοκό)", lambda v: D.route(v, [(0.03, 0), (0.40, 0)], col=WALLC, lw=1.5, dash=[2.6, 1.6], halo=False))
    L["e_floor"] = ("Σπιράλ ΠΑΝΩ στην πλάκα, πριν από το γέμισμα δαπέδου (δεν σκάβεται τίποτα)", lambda v: D.route(v, [(0.03, 0), (0.40, 0)], col=FLOORC, lw=1.9, dash=[0.9, 1.7], halo=False))
    L["e_refr"] = ("Ψυκτικά ΚΜ1 / split στο κενό της ψευδοροφής (ανόψεις R23)", lambda v: D.route(v, [(0.03, 0), (0.40, 0)], col=(0.80, 0.10, 0.50), lw=0.9, halo=False))
    L["e_refrf"] = ("Ψυκτικά ΚΜ1 στο γέμισμα δαπέδου (ανόψεις R23)", lambda v: D.route(v, [(0.03, 0), (0.40, 0)], col=(0.80, 0.10, 0.50), lw=1.3, dash=[1.3, 1.5], halo=False))
    L["e_cond"] = ("Συμπυκνώματα ΚΜ1 (αποχετεύσεις R28)", lambda v: D.route(v, [(0.03, 0), (0.40, 0)], col=(0.86, 0.50, 0.02), lw=1.3, dash=[1.3, 1.5], halo=False))

    L["e_spotadj"] = ("Χωνευτό spot LED 8 W ΡΥΘΜΙΖΟΜΕΝΟ ±30° – σκοπεύει κουρτίνα / ντουλάπα", lambda v: D.spot(v, 0.21, 0, "adj"))
    L["e_pass"] = ("Π πέρασμα καλωδίων: ζώνη οπών ή διέλευση κάτω από δοκό μέσα σε τοίχο", lambda v: D.pass_zone(v, (0.06, -0.08, 0.36, 0.08)))
    L["e_chan"] = ("Κανάλι 3 cm στον βόρειο τοίχο του καθιστικού (ο τοίχος +5,5 cm)", lambda v: D.channel(v, (0.04, -0.035, 0.38, 0.035)))
    L["e_weakr"] = ("Ασθενή στο κενό της ψευδοροφής, χωριστά από τα ισχυρά", lambda v: D.route(v, [(0.03, 0), (0.40, 0)], col=DAT, lw=1.5, dash=[4, 1.6], halo=False))
    L["e_hole"] = ("ΚΔ διέλευση κάτω από δοκάρι (χωρίς χιτώνιο – οροφή ίσα με το δοκάρι, καθαρό 3,75 cm)", lambda v: v.line(0.21, -0.07, 0.21, 0.07, color=(0.62, 0.10, 0.62), lw=2.6))
    L["e_out"] = ("Προς το shaft: boiler ηλιακού (δώμα)", lambda v: D.route(v, [(0.03, 0), (0.40, 0)], col=FEED, lw=1.3, dash=[3, 1.5], halo=False))
    L["e_dim"] = ("Απόσταση (m) από τη γωνία του χώρου ή την κάσα της πόρτας – στον άξονα του κουτιού", lambda v: D.dim_chain(v, (0.05, 0), (0.37, 0), "0,45"))
    L["e_dimspot"] = ("Αλυσίδα διαστάσεων (m) της σειράς / στήλης φωτιστικών: από παρειά τοίχου ως τον άξονα κάθε φωτιστικού", lambda v: D.dim_chain(v, (0.05, 0), (0.37, 0), "1,20"))
    L["e_devpath"] = ("Διαδρομή ως κάθε κουτί: από τη γραμμή διανομής του τοίχου, κατέβασμα (τελεία) και κοντό τμήμα ως το σημείο", lambda v: (D.route(v, [(0.03, 0), (0.30, 0)], col=WALLC, lw=0.9, dash=[1.6, 1.2], halo=False), D.drop(v, 0.30, 0, col=WALLC, r=0.045)))


_leg()
