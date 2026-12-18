"""ΑΝΕΞΑΡΤΗΤΟΣ ΓΕΩΜΕΤΡΙΚΟΣ ΕΛΕΓΧΟΣ ΤΩΝ ΠΕΡΑΣΜΑΤΩΝ ΚΑΛΩΔΙΩΝ (R22 – Γιάννης 10/12/2026: «δες τα περάσματα άλλη μια φορά και έλεγξε ότι είναι ολόσωστα»).

Δεύτερος έλεγχος, γραμμένος από την αρχή: ΔΕΝ χρησιμοποιεί καμία συνάρτηση ελέγχου του el_route.py / el_checks.py. Παίρνει από το μοντέλο μόνο τα ΔΕΔΟΜΕΝΑ
(τις διαδρομές x, y, z, μέσο – TRUNKS3 / FEEDS / EXTRA3 και το μονοπάτι κάθε σημείου όπως το χτίζει το el_route.build) και χτίζει δική του γεωμετρία κατευθείαν από
τα ΣΗΜΕΡΙΝΑ μοντέλα τοιχοποιιών (τοίχοι ανά είδος, σκυρόδεμα, κουφώματα, πόρτες, ντουλάπες) και ανόψεων (ζώνες ψευδοροφής με στάθμη, πλάκα, δοκοί, οπές).

Τι ελέγχει:
  ΔΙΑΔΡΟΜΗ   κάθε διαδρομή ανά 5 mm: ποτέ μέσα σε σκυρόδεμα (κολόνα / δοκάρι / πλάκα) εκτός από τα χιτώνια των οπών καλωδίων, ποτέ μέσα από κούφωμα ή άνοιγμα πόρτας,
             και κάθε τμήμα μέσα στο μέσο που δηλώνει: κενό ψευδοροφής (υπάρχει ζώνη, πάνω από τη γυψοσανίδα, κάτω από πλάκα / δοκάρι, ≥ 6 cm κάτω από δοκάρι),
             τοίχος γυψοσανίδας / επένδυση, υπέρθυρο, τούβλο, ντουλάπα, πάτωμα, οπή, shaft, έξω
  ΣΗΜΕΙΟ     κάθε κουτί (πρίζα, διακόπτης, λήψη, παροχή) κάθεται σε παρειά πραγματικού τοίχου του μοντέλου – όχι σε σκυρόδεμα, κολλητή γυψοσανίδα, κούφωμα, πόρτα,
             πίσω από ντουλάπα έως οροφή, πάνω από την ψευδοροφή – και το κατέβασμά του είναι στον ίδιο τοίχο
  ΚΑΛΥΨΗ     κανένα σημείο χωρίς διαδρομή ή με δύο · κάθε φωτιστικό / ανιχνευτής οροφής σε κενό όπου φτάνει διαδρομή · κάθε φωτιστικό εξώστη πάνω στη γραμμή του
  ΑΦΕΤΗΡΙΑ   κάθε διαδρομή ξεκινά από τον πίνακα, το shaft ή πάνω σε άλλη διαδρομή
  ΠΑΤΩΜΑ     R30: ΤΙΠΟΤΑ στο πάτωμα – κάθε τμήμα δαπέδου = ΛΑΘΟΣ
  ΟΠΕΣ       (ως R25) κάθε οπή στη μέση του ύψους του δοκαριού της, κάποια διαδρομή περνά από αυτήν, πλήρωση ≤ 60 %
  ΚΑΤΩ ΑΠΟ ΔΟΚΟ  R26 (χωρίς χιτώνια): όπου κάτω από δοκάρι μένουν < 6 cm, διαδρομή περνά ΜΟΝΟ μέσα στις δηλωμένες ζώνες διέλευσης ΚΔ1–ΚΔ4 (M.UNDERS),
             μέσα στο καθαρό ανάμεσα στη γυψοσανίδα και την κάτω παρειά· κάθε ζώνη χρησιμοποιείται και χωρά τις γραμμές της σε μία στρώση
  ΑΣΘΕΝΗ     ο κορμός των ασθενών ≥ 10 cm από τους κορμούς των ισχυρών όπου τρέχουν παράλληλα (εκτός από τα στόμια των κοινών χιτωνίων)
  ΕΜΠΟΔΙΑ    καμία δέσμη πάνω από χωνευτό φωτιστικό σε ρηχό κενό, ούτε μέσα από το μηχάνημα της λωρίδας · R24: ούτε μέσα από το plenum της ΚΜ1 (μόνο πάνω του),
             ούτε μέσα σε ΕΣΟΧΗ ΚΟΥΡΤΙΝΑΣ (ανοιχτή ως την πλάκα – δεν είναι κενό ψευδοροφής), ούτε μέσα στη ΣΚΟΤΙΑ του κούτελου (μόνο πάνω από τη «στέγη» της – εκτός από το καλώδιο της ταινίας LED)
  ΣΧΕΔΙΟ     ό,τι σχεδιάζεται στα φύλλα περασμάτων (el_sheets.plan_paths) είναι υποσύνολο των ελεγμένων διαδρομών, ξεκινά από σχεδιασμένη διαδρομή και καταλήγει
             σε σχεδιασμένο σημείο (καμία «ορφανή» γραμμή)

    python3 el_audit.py            → τυπώνει τον έλεγχο (0 ευρήματα = όλα OK)"""
import math
import re

import el_route as RT            # ΜΟΝΟ RT.build(): οι ίδιες διαδρομές που σχεδιάζονται – καμία συνάρτηση ελέγχου του

M = W = A = None
G = {}
STEP = 0.005
RC = 0.010                # μισό πάχος σπιράλ / καλωδίου
BOARD = 0.0125
TIGHT = 0.06             # R26: κάτω από 6 cm καθαρό η διέλευση κάτω από δοκάρι επιτρέπεται μόνο στις δηλωμένες ζώνες M.UNDERS
MIN_UNDER = 0.034         # R26: 3,4 cm – σπιράλ Ø32 κάτω από δοκό 50 όπου η οροφή είναι +2,43 (καθαρό 3,75)· ήταν 6 · ελάχιστο καθαρό γυψοσανίδα οροφής – κάτω παρειά δοκαριού για να περάσει σπιράλ από κάτω του
STUD = ("T2", "T2N", "T2A", "T7", "T7A", "T6", "T6A", "T6B", "T8", "T3", "T3M")
BRICK = ("T1", "T4", "T4A", "T5", "T10")
NOBOX = {"T9": "κολλητή γυψοσανίδα πάνω σε σκυρόδεμα", "T3M": "επένδυση κολόνας CW 30 + 1 φύλλο πάνω σε σκυρόδεμα"}
DOOR_TOP = 2.25           # πάνω από την κάσα (πόρτες 2,20)
WIN_TOP = 2.40
SHAFT = (9.70, 2.85, 11.05, 3.15)
NRM = {"N": (0, -1), "S": (0, 1), "E": (1, 0), "W": (-1, 0)}
SPOT_BODY = 0.075
UNIT_H = 0.235
TV_WALLS = ("T3-08", "T1-09")
NW_WALLS = ("T3-10", "T1-12")
NW_BOX = (1.60, 5.05, 1.85, 5.30)
# ποδιά – πρέκι κάθε κουφώματος από το τελικό δάπεδο (A-50-02 + 3 cm από το γέμισμα 12)· δείκτης = θέση στο W.WINS. Κάτω από την ποδιά / πάνω από το πρέκι είναι τοίχος.
SILLS = {"W2.03": (1.03, 1.53), "W2.04": (1.03, 1.53), "W2.05": (0.18, 1.53), "W2.07": (1.53, 2.43), "W2.09": (1.13, 2.43)}
WIN_AT = {"W2.08": (0.92, 2.0), "W2.09": (0.45, 3.1), "W2.06": (9.57, 1.9), "W2.05": (13.22, 5.45), "W2.04": (13.81, 8.4), "W2.02": (6.2, 9.3), "W2.01": (1.52, 7.4), "W2.07": (5.8, 0.65), "W2.03": (11.7, 10.11)}


def f(v, n=2):
    return ("%.*f" % (n, v)).replace(".", ",")


def gr(s):
    return s.replace("T", "Τ").replace("A", "Α").replace("B", "Β").replace("M", "Μ").replace("N", "Ν")


def _in(r, x, y, tol=0.0):
    return r[0] - tol <= x <= r[2] + tol and r[1] - tol <= y <= r[3] + tol


def _bbox(pts):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def _dist_rect(r, x, y):
    dx = max(r[0] - x, 0.0, x - r[2]); dy = max(r[1] - y, 0.0, y - r[3])
    return math.hypot(dx, dy)


# ================================================================ γεωμετρία από τα μοντέλα
def bind(model):
    global M, W, A
    from shapely.geometry import Polygon
    M, W, A = model, model.W, model.A
    RT.bind(model)
    G.clear()
    G["cols"] = [(_bbox(p), None if len(p) == 4 else Polygon(p)) for p in W.COLS]
    G["walls"] = [(w["id"], w["type"], _bbox(w["pts"]), None if len(w["pts"]) == 4 else Polygon(w["pts"])) for w in W.WALLS]
    G["beams"] = [(b[0], (b[2], b[3], b[4], b[5]), A.beam_soffit(b[1]), int(b[1].split("/")[1]) / 100.0) for b in A.BEAMS]
    zones = []
    for z in A.ZONES:
        for r in z["rects"]:
            lab = z["slab"]
            for pr, pl in z.get("slab_parts") or []:
                if tuple(pr) == tuple(r):
                    lab = pl
            zones.append((z["id"], z["level"], A.SLABS[lab], tuple(r)))
    G["zones"] = zones
    wins = []
    for p in W.WINS:
        b = _bbox(p)
        nm = [k for k, (wx, wy) in WIN_AT.items() if _in(b, wx, wy, 0.02)]
        assert len(nm) == 1, "el_audit: δεν αναγνωρίστηκε το κούφωμα %s" % (b,)
        hgt = [q[2] for q in W.WIN_SIZES if q[0] == nm[0]][0]
        z0, z1 = SILLS.get(nm[0], (0.0, 2.43))
        assert nm[0] not in SILLS or abs((z1 - z0) - hgt) < 0.011, "el_audit: ποδιά / πρέκι του %s δεν συμφωνούν με το ύψος %s" % (nm[0], hgt)
        wins.append((b, z0, z1, nm[0]))
    G["wins"] = wins
    doors = []
    for (hx, hy), _, (jx, jy) in W.DOORS:
        horiz = abs(hy - jy) < 1e-6
        r = None
        for wid, typ, b, poly in G["walls"]:
            if horiz and (min(abs(b[0] - max(hx, jx)), abs(b[2] - min(hx, jx))) < 0.02) and b[1] - 0.02 <= hy <= b[3] + 0.02 and b[2] - b[0] >= 0.045:
                r = (min(hx, jx), b[1], max(hx, jx), b[3]); break
            if (not horiz) and (min(abs(b[1] - max(hy, jy)), abs(b[3] - min(hy, jy))) < 0.02) and b[0] - 0.02 <= hx <= b[2] + 0.02:
                r = (b[0], min(hy, jy), b[2], max(hy, jy)); break
        assert r, "el_audit: δεν βρέθηκε ο τοίχος της πόρτας %s" % ((hx, hy),)
        doors.append(r)
    G["doors"] = doors
    G["furn"] = [(wd["name"], tuple(wd["r"]), 0.0, None) for wd in W.WARDROBES] + [tuple(q) for q in M.KITCHEN_FURN]
    holes = []
    for h in M.HOLES:
        nm, br, soff, hh = [b for b in G["beams"] if b[0] == h["beam"]][0]
        holes.append(dict(id=h["id"], x=h["x"], y=h["y"], horiz=(br[2] - br[0]) > (br[3] - br[1]), br=br, z=soff + hh / 2.0, rin=M.hole_in(h) / 2.0, kind=h["kind"], beam=nm))
    G["holes"] = holes
    unders = []
    for u in getattr(M, "UNDERS", []):
        nm, br, soff, hh = [b for b in G["beams"] if b[0] == u["beam"]][0]
        horiz = (br[2] - br[0]) > (br[3] - br[1])
        band = (u["span"][0], br[1] - 0.06, u["span"][1], br[3] + 0.06) if horiz else (br[0] - 0.06, u["span"][0], br[2] + 0.06, u["span"][1])
        unders.append(dict(id=u["id"], beam=nm, br=br, soff=soff, horiz=horiz, band=band, kind=u["kind"],
probe=u.get("probe"), chan=u.get("chan"),
                           n=sum(l[2] for l in u["lines"]), dmax=max(l[1] for l in u["lines"]) / 1000.0, width=sum(l[1] / 1000.0 * l[2] for l in u["lines"])))
    G["unders"] = unders
    G["units"] = [(u["id"], tuple(u["rect"])) for u in A.UNITS]
    # R24: εσοχές κουρτινών (ανοιχτές ως την πλάκα) · σκοτίες (ίχνος, στάθμη πάτου = χαμηλή ζώνη, στάθμη στέγης = ψηλή ζώνη) · plenum / αεραγωγοί (ίχνος, ύψος από το όνομα «…×200»)
    G["rec"] = [(c["id"], tuple(c["rect"]), c.get("win", "")) for c in A.CURTAINS]
    lv = {z["id"]: z["level"] for z in A.ZONES}
    G["coves"] = []
    for c in getattr(A, "COVES", []):
        a0, a1 = sorted((c["at"], c["at"] + c["into"] * c["d"]))
        r = (a0, c["span"][0], a1, c["span"][1]) if c["axis"] == "x" else (c["span"][0], a0, c["span"][1], a1)
        G["coves"].append((c["id"], r, lv[c["lo"]], lv[c["hi"]]))
        G.setdefault("cove_floor", {})[c["id"]] = lv[c["hi"]] - c.get("h", lv[c["hi"]] - lv[c["lo"]])     # R27: πάτος της σκοτίας = στέγη − ύψος της (Β΄ +2,56 · Α΄ +2,52)
    G["ducts"] = []
    for nm, r in A.DUCTS:
        m = re.search(r"(\d+)×(\d+)", nm)
        G["ducts"].append((nm, tuple(r), (int(m.group(2)) / 1000.0) if m else 0.20))
    # R27 (ανόψεις R36): το plenum ΚΡΕΜΕΤΑΙ όσο το slot της σκοτίας – η πάνω του παρειά 2 cm πάνω από το slot (Β΄ +2,69 · Α΄ +2,65)· αν δεν υπάρχει slot σκοτίας, πάνω στη γυψοσανίδα
    sl = [d["z"][1] for d in A.DIFFUSERS if d.get("cove") and d.get("z")]
    G["duct_top"] = (max(sl) + 0.02) if sl else None


def conc_at(x, y, tol=-0.002):
    for b, poly in G["cols"]:
        if _in(b, x, y, tol):
            if poly is None:
                return True
            from shapely.geometry import Point
            if poly.buffer(tol).contains(Point(x, y)):
                return True
    return False


def walls_at(x, y, tol=0.0, types=None):
    out = []
    for wid, typ, b, poly in G["walls"]:
        if types is not None and typ not in types:
            continue
        if not _in(b, x, y, tol):
            continue
        if poly is not None:
            from shapely.geometry import Point
            if poly.distance(Point(x, y)) > max(tol, 0.0) or (tol < 0 and not poly.buffer(tol).contains(Point(x, y))):
                continue
        out.append((wid, typ))
    return out


def beams_over(x, y, tol=-0.003):
    return [b for b in G["beams"] if _in(b[1], x, y, tol)]


def zone_at(x, y, tol=0.0):
    hits = [z for z in G["zones"] if _in(z[3], x, y, tol)]
    if not hits:
        return None
    if len(hits) > 1:                                   # επικάλυψη ορθογωνίων ζωνών: ισχύει το μικρότερο (π.χ. το ορθογώνιο του λουτρού γονέων μπαίνει 9 cm στο Υπν.1)
        hits.sort(key=lambda z: (z[3][2] - z[3][0]) * (z[3][3] - z[3][1]))
    return hits[0]


def zones_near(x, y, d=0.20):
    return [z for z in G["zones"] if _dist_rect(z[3], x, y) <= d]


def slab_bottom(x, y):
    z = zone_at(x, y)
    if z:
        return z[2]
    nb = zones_near(x, y, 0.40)
    return min(q[2] for q in nb) if nb else 2.78


def door_at(x, y, tol=0.0):
    return any(_in(d, x, y, tol) for d in G["doors"])


def sleeve(x, y, z):
    for h in G["holes"]:
        if abs(z - h["z"]) > h["rin"] - RC + 0.002:
            continue
        br = h["br"]
        if h["horiz"]:
            if abs(x - h["x"]) <= h["rin"] - RC + 0.002 and br[1] - 0.04 <= y <= br[3] + 0.04:
                return h
        elif abs(y - h["y"]) <= h["rin"] - RC + 0.002 and br[0] - 0.04 <= x <= br[2] + 0.04:
            return h
    return None


def under_band(x, y, beam=None, tol=0.0):
    """R26: η δηλωμένη ζώνη διέλευσης κάτω από δοκάρι (M.UNDERS) που περιέχει το σημείο."""
    for u in G.get("unders", []):
        if (beam is None or u["beam"] == beam) and _in(u["band"], x, y, tol):
            return u
    return None


def top_at(x, y):
    bs = beams_over(x, y)
    if bs:
        b = min(bs, key=lambda q: q[2])
        return b[2], "κάτω παρειά του δοκαριού " + b[0]
    return slab_bottom(x, y), "κάτω παρειά της πλάκας"


# ---------------------------------------------------------------- ανά μέσο: None = γίνεται, αλλιώς ο λόγος
def _m_void(x, y, z):
    w = walls_at(x, y, -0.002, BRICK)
    if w:
        return "κενό ψευδοροφής μέσα από τούβλο (%s)" % gr(w[0][0])
    for cid, r, win in G["rec"]:                       # R24: εσοχή κουρτίνας = ανοιχτή ως την πλάκα – εκεί ΔΕΝ υπάρχει κενό ψευδοροφής, ό,τι περάσει φαίνεται
        if _in(r, x, y, -0.004):
            return "μέσα στην εσοχή κουρτίνας %s (%s) – ανοιχτή ως την πλάκα, δεν είναι κενό ψευδοροφής" % (cid, win)
    zn = zone_at(x, y)
    head = bool(walls_at(x, y, 0.006, STUD)) or door_at(x, y, 0.006)
    if zn is None or head:
        nb = zones_near(x, y, 0.20 if head else 0.06)
        if zn is None and not nb:
            return "εκτός ζώνης ψευδοροφής – εκεί δεν υπάρχει κενό"
        lv = min([q[1] for q in nb] + ([zn[1]] if zn else [])); sb = min([q[2] for q in nb] + ([zn[2]] if zn else []))
    else:
        lv, sb = zn[1], zn[2]
    cov = [c for c in G["coves"] if _in(c[1], x, y, -0.002)]
    if cov:                                             # R24: μέσα στο ίχνος σκοτίας το «ταβάνι» είναι η στέγη της (η ψηλή οροφή) – από κάτω της η σκοτία είναι ανοιχτή προς τον χώρο
        if z < cov[0][3] + BOARD + RC - 0.002:
            return "μέσα στη σκοτία %s (ανοιχτή προς τον χώρο) – καλώδια μόνο πάνω από τη στέγη της (+%s)" % (cov[0][0], f(cov[0][3]))
        lv = max(lv, cov[0][3])
    bs = beams_over(x, y)
    top, what = sb, "της πλάκας"
    if bs:
        b = min(bs, key=lambda q: q[2])
        gap = b[2] - (lv + BOARD)
        if gap < MIN_UNDER - 1e-6:
            return "κάτω από το δοκάρι %s η οροφή είναι περασιά (καθαρό %s cm < %s)" % (b[0], f(max(gap, 0) * 100, 1), f(MIN_UNDER * 100, 1))
        if gap < TIGHT - 1e-6 and not under_band(x, y, b[0]):
            return "κάτω από το δοκάρι %s (καθαρό %s cm) ΕΚΤΟΣ δηλωμένης διέλευσης ΚΔ" % (b[0], f(gap * 100, 1))
        top, what = b[2], "του δοκαριού " + b[0]
    if z < lv + BOARD + RC - 0.002:
        return "κάτω από τη γυψοσανίδα της οροφής (+%s)" % f(lv)
    if z > top - RC + 0.002:
        return "πάνω από την κάτω παρειά %s (+%s)" % (what, f(top))
    return None


def _m_inwall(x, y, z, types, name):
    w = walls_at(x, y, 0.006, types)
    if not w:
        return "εκτός %s" % name
    top, what = top_at(x, y)
    if z > top - RC + 0.002:
        return "ο τοίχος %s τελειώνει στην %s (+%s)" % (gr(w[0][0]), what, f(top))
    if z < -M.SCREED - 1e-6:
        return "κάτω από την πλάκα"
    return None


def _m_wall(x, y, z):
    return _m_inwall(x, y, z, STUD, "τοίχου γυψοσανίδας / επένδυσης")


def _m_brick(x, y, z):
    return _m_inwall(x, y, z, BRICK, "τούβλου")


def _m_header(x, y, z):
    if not door_at(x, y, 0.006):
        return "εκτός υπέρθυρου πόρτας"
    top, what = top_at(x, y)
    if z < DOOR_TOP - 1e-6:
        return "μέσα στο άνοιγμα της πόρτας"
    if z > top - RC + 0.002:
        return "πάνω από το υπέρθυρο (%s +%s)" % (what, f(top))
    return None


def _m_furn(x, y, z):
    hit = [q for q in G["furn"] if _in(q[1], x, y, 0.012)]
    if not hit:
        return "εκτός ντουλάπας / ερμαρίου"
    top, what = top_at(x, y)
    for nm, r, z0, z1 in hit:
        if z0 - 1e-6 <= z <= (z1 if z1 is not None else top - RC) + 0.002 and z <= top - RC + 0.002:
            return None
    return "έξω από το ύψος του επίπλου «%s» (%s +%s)" % (hit[0][0], what, f(top))


def _m_floor(x, y, z):
    if not (-M.SCREED - 1e-6 <= z <= 1e-6):
        return "εκτός γεμίσματος δαπέδου"
    w = walls_at(x, y, -0.002, BRICK)
    if w:
        return "πάτωμα μέσα από τούβλο (%s)" % gr(w[0][0])
    return None


def _m_hole(x, y, z):
    return None if sleeve(x, y, z) else "εκτός χιτωνίου οπής"


def _m_shaft(x, y, z):
    if not _in(SHAFT, x, y, 0.006):
        return "εκτός shaft"
    top, what = top_at(x, y)
    return None if z <= top - RC + 0.002 else "μέσα στο μπετό (%s)" % what


def _m_ext(x, y, z):
    if zone_at(x, y, -0.01):
        return "«έξω» αλλά βρίσκεται μέσα σε χώρο του διαμερίσματος"
    if walls_at(x, y, -0.004, STUD):
        return "«έξω» αλλά βρίσκεται μέσα σε τοίχο γυψοσανίδας"
    return None if z <= 2.76 else "πάνω από το ταβάνι του εξώστη"


def _m_cove(x, y, z):
    """R24: μέσα σε σκοτία (μόνο το καλώδιο της ταινίας LED της): από τον πάτο της ως λίγο πάνω από τη στέγη της (εκεί περνά τη γυψοσανίδα της στέγης)."""
    for cid, r, lo, hi in G["coves"]:
        if _in(r, x, y, 0.004):
            fl = G.get("cove_floor", {}).get(cid, lo)
            if z < fl + BOARD - 0.002:
                return "κάτω από τον πάτο της σκοτίας %s (+%s)" % (cid, f(fl))
            if z > hi + BOARD + RC + 0.03:
                return "πάνω από τη στέγη της σκοτίας %s (+%s) – εκεί είναι κενό ψευδοροφής" % (cid, f(hi))
            return None
    return "εκτός σκοτίας"


MED = {"void": _m_void, "wall": _m_wall, "header": _m_header, "brick": _m_brick, "furn": _m_furn, "floor": _m_floor, "hole": _m_hole, "shaft": _m_shaft, "ext": _m_ext, "cove": _m_cove}
MED_TXT = {"void": "κενό ψευδοροφής", "wall": "τοίχος γυψοσανίδας", "header": "υπέρθυρο", "brick": "τούβλο", "furn": "ντουλάπα", "floor": "πάτωμα", "hole": "οπή", "shaft": "shaft", "ext": "έξω", "cove": "σκοτία"}


def point_ok(p, med, hvac=False):
    x, y, z = p
    meds = med if isinstance(med, (tuple, list)) else (med,)
    if conc_at(x, y):
        return "ΜΕΣΑ ΣΕ ΣΚΥΡΟΔΕΜΑ (υποστύλωμα / τοιχείο)"
    bs = beams_over(x, y)
    if bs:
        b = min(bs, key=lambda q: q[2])
        if z > b[2] - RC + 0.002:
            h = sleeve(x, y, z)
            if h is None:
                return "ΜΕΣΑ ΣΤΟ ΔΟΚΑΡΙ %s (κάτω παρειά +%s) – όχι σε χιτώνιο οπής" % (b[0], f(b[2]))
            if h["kind"] == "hvac" and not hvac:
                return "περνά από την %s, που είναι του κλιματισμού" % h["id"]
            if "hole" not in meds:
                return "μέσα στο χιτώνιο της %s αλλά το τμήμα δηλώνεται «%s»" % (h["id"], MED_TXT[meds[0]])
            return None
    elif "ext" not in meds and z > slab_bottom(x, y) - RC + 0.002:
        return "ΜΕΣΑ ΣΤΗΝ ΠΛΑΚΑ (κάτω παρειά +%s)" % f(slab_bottom(x, y))
    if "ext" not in meds:
        for r, z0, z1, nm in G["wins"]:
            if _in(r, x, y, -0.005) and z0 - 0.02 < z < z1 + 0.02:
                return "μέσα από το κούφωμα %s" % nm
    if "floor" not in meds and "header" not in meds and z < DOOR_TOP - 1e-6 and door_at(x, y, -0.005):
        return "μέσα στο άνοιγμα πόρτας (κάτω από +%s)" % f(DOOR_TOP)
    first = None
    for m in meds:
        r = MED[m](x, y, z)
        if r is None:
            return None
        first = first or r
    return first


def check_path(pts, hvac=False):
    """Το πρώτο σημείο που ΔΕΝ γίνεται: (δείκτης τμήματος, (x, y, z), μέσο, λόγος) ή None."""
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        L = math.sqrt(sum((b[k] - a[k]) ** 2 for k in range(3)))
        n = max(1, int(math.ceil(L / STEP)))
        for k in range(n + 1):
            t = k / float(n)
            p = tuple(a[j] + (b[j] - a[j]) * t for j in range(3))
            r = point_ok(p, a[3], hvac)
            if r is not None:
                return (i, tuple(round(q, 3) for q in p), a[3], r)
    return None


def plen(pts, meds=None):
    t = 0.0
    for a, b in zip(pts, pts[1:]):
        m = a[3][0] if isinstance(a[3], (tuple, list)) else a[3]
        if meds is None or m in meds:
            t += math.sqrt(sum((b[k] - a[k]) ** 2 for k in range(3)))
    return t


def _d3(p, a, b):
    d = [b[k] - a[k] for k in range(3)]; L2 = sum(q * q for q in d)
    t = 0 if L2 == 0 else max(0.0, min(1.0, sum((p[k] - a[k]) * d[k] for k in range(3)) / L2))
    return math.sqrt(sum((p[k] - (a[k] + d[k] * t)) ** 2 for k in range(3)))


def _d2(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy
    t = 0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
    return math.hypot(p[0] - (a[0] + dx * t), p[1] - (a[1] + dy * t))


def on_path(p, pts, tol=0.03):
    return any(_d3(p, a, b) <= tol for a, b in zip(pts, pts[1:]))


def _why(bad):
    i, p, med, r = bad
    return "στο (%s / %s, +%s): %s" % (f(p[0]), f(p[1]), f(p[2]), r)


# ================================================================ σημεία
def host_of(x, y, d, h=None):
    """Ο τοίχος στου οποίου την παρειά κάθεται το κουτί: (id, τύπος) – ή ("ΣΚΥΡΟΔΕΜΑ", None) / (None, None)."""
    nx, ny = NRM[d]
    bx, by = x - nx * 0.02, y - ny * 0.02
    c = walls_at(bx, by, 0.0)
    if c:
        c.sort(key=lambda q: 0 if q[1] in STUD or q[1] in NOBOX else 1)
        return c[0]
    if conc_at(bx, by, 0.0):
        return ("ΣΚΥΡΟΔΕΜΑ", None)
    for r, z0, z1, nm in G["wins"]:
        if _in(r, bx, by, 0.0) and h is not None and (h + 0.05 <= z0 or h - 0.05 >= z1):
            return (("ποδιά " if h < z0 else "πρέκι ") + nm, "SILL")
    if h is not None and h >= DOOR_TOP and door_at(bx, by, 0.0):
        return ("υπέρθυρο πόρτας", "HEAD")
    return (None, None)


def depth_behind(x, y, d, maxd=0.12):
    """Πόσο βάθος έχει το κουτί πίσω από την παρειά πριν βρει σκυρόδεμα (m)."""
    nx, ny = NRM[d]
    s = 0.005
    while s <= maxd:
        if conc_at(x - nx * s, y - ny * s, 0.0):
            return s
        s += 0.005
    return maxd


def devices():
    out = list(RT.devices())
    return out


def check_devices(B):
    res = []
    inside_ok = set(getattr(M, "INSIDE_FURN", ()) or ()) | {"Π11", "Π12", "Π13", "Π14"}
    dpath = {d["id"]: d for d in B["devs"]}
    for pid, x, y, d, h, kind, opt in devices():
        wid, typ = host_of(x, y, d, h)
        nx, ny = NRM[d]
        bad = None
        if wid is None:
            bad = "δεν κάθεται σε παρειά τοίχου του μοντέλου (κούφωμα, άνοιγμα ή κενό)"
        elif wid == "ΣΚΥΡΟΔΕΜΑ":
            bad = "ΠΑΝΩ ΣΕ ΣΚΥΡΟΔΕΜΑ – δεν ανοίγεται κουτί"
        elif typ in NOBOX and not opt.get("surf"):
            bad = "πάνω σε %s (%s) – δεν χωρά χωνευτό κουτί" % (gr(wid), NOBOX[typ])
        else:
            fx, fy = x + nx * 0.02, y + ny * 0.02
            hid = walls_at(fx, fy, -0.003)
            if hid or conc_at(fx, fy):
                bad = "η παρειά του κρύβεται από %s" % (gr(hid[0][0]) if hid else "σκυρόδεμα")
            elif any(_in(r, x - nx * 0.02, y - ny * 0.02, -0.005) and z0 - 0.05 < h < z1 + 0.05 for r, z0, z1, nm in G["wins"]):
                bad = "πάνω σε κούφωμα"
            elif door_at(x - nx * 0.02, y - ny * 0.02, -0.005) and h < DOOR_TOP:
                bad = "μέσα σε άνοιγμα πόρτας"
            else:
                top, what = top_at(x - nx * 0.02, y - ny * 0.02)
                zf = zone_at(fx, fy)
                if h + 0.04 > top + 1e-6:
                    bad = "στο +%s, πάνω από την %s (+%s)" % (f(h), what, f(top))
                elif zf and h + 0.04 > zf[1] + 1e-6 and not opt.get("surf"):
                    bad = "στο +%s, πάνω από την ψευδοροφή του χώρου (+%s)" % (f(h), f(zf[1]))
                elif not opt.get("surf") and pid not in inside_ok:
                    for nm, r, z0, z1 in G["furn"]:
                        if _in(r, x + nx * 0.05, y + ny * 0.05, -0.005) and z0 - 1e-6 <= h <= (z1 if z1 is not None else 9.0) + 1e-6:
                            bad = "κρύβεται πίσω από «%s»" % nm
                            break
                if bad is None and typ in STUD and not opt.get("surf"):
                    dep = depth_behind(x, y, d)
                    if dep < 0.05:
                        bad = "πίσω από την παρειά σκυρόδεμα στα %s cm – δεν χωρά κουτί 47 mm" % f(dep * 100, 1)
        dp = dpath.get(pid)
        if bad is None and dp is not None:
            tail = dp["pts"][dp["nfeed"] - 1:]
            vs = [(a, b) for a, b in zip(tail, tail[1:]) if abs(a[0] - b[0]) < 1e-6 and abs(a[1] - b[1]) < 1e-6 and abs(a[2] - b[2]) > 0.05]
            if vs:
                a = vs[-1][0]
                near = walls_at(a[0], a[1], 0.07)
                hit = [q for q in G["furn"] if _in(q[1], a[0], a[1], 0.02)]
                if wid not in [q[0] for q in near] and not hit and typ not in ("SILL", "HEAD"):
                    bad = "το κατέβασμά του (%s / %s) δεν είναι στον τοίχο %s" % (f(a[0]), f(a[1]), gr(wid))
        res.append(("ΣΗΜΕΙΟ " + pid, "ΛΑΘΟΣ" if bad else "OK", "%s +%s στην παρειά %s του %s%s" % (
            kind, f(h), {"N": "Β", "S": "Ν", "E": "Α", "W": "Δ"}[d], gr(wid) if wid else "—", (" – " + bad) if bad else "")))
    return res


# ================================================================ κενά οροφής ως «διαμερίσματα» (πολύγωνα)
def void_comps():
    if "comps" in G:
        return G["comps"]
    from shapely.geometry import box as sbox
    from shapely.ops import unary_union
    beams = G["beams"]
    brick = unary_union([sbox(*b) if poly is None else poly for wid, typ, b, poly in G["walls"] if typ in BRICK])
    conc = unary_union([sbox(*b) if poly is None else poly for b, poly in G["cols"]])
    allbeams = unary_union([sbox(*b[1]) for b in beams])
    parts = []
    for zid, lv, sb, r in G["zones"]:
        blk = [sbox(*b[1]) for b in beams if b[2] - (lv + BOARD) < TIGHT - 1e-6]        # R26: κάτω από 6 cm μόνο από τις δηλωμένες διελεύσεις
        g = sbox(*r)
        if blk:
            g = g.difference(unary_union(blk))
        parts.append(g)
    heads = [sbox(*b) for wid, typ, b, poly in G["walls"] if typ in STUD and poly is None] + [sbox(*d) for d in G["doors"]]
    heads = unary_union(heads).difference(allbeams)          # κεφαλή τοίχου κάτω από δοκάρι: δεν περνά (μόνο από τις δηλωμένες διελεύσεις ΚΔ)
    conn = []
    for h in G["holes"]:
        br = h["br"]
        conn.append(sbox(h["x"] - 0.03, br[1] - 0.06, h["x"] + 0.03, br[3] + 0.06) if h["horiz"] else sbox(br[0] - 0.06, h["y"] - 0.03, br[2] + 0.06, h["y"] + 0.03))
    for u in G["unders"]:
        conn.append(sbox(*u["band"]))
    free = unary_union([p.buffer(0.004) for p in parts] + [heads.buffer(0.004)]).difference(brick.buffer(-0.002)).difference(conc)
    free = unary_union([free] + conn)
    comps = list(free.geoms) if hasattr(free, "geoms") else [free]
    G["comps"] = comps
    return comps


def comp_of(x, y, tol=0.04):
    from shapely.geometry import Point
    p = Point(x, y)
    for i, c in enumerate(void_comps()):
        if c.distance(p) <= tol:
            return i
    return None


# ================================================================ ο έλεγχος
def all_paths(B):
    """[(είδος, id, pts, hvac)] – κορμοί, μονοπάτι κάθε σημείου, πρόσθετες."""
    out = [("ΚΟΡΜΟΣ", t["id"], t["pts"], t.get("kind") == "hvac") for t in B["trunks"]]
    out += [("ΣΗΜΕΙΟ", d["id"], d["pts"], False) for d in B["devs"]]
    out += [("ΠΡΟΣΘΕΤΗ", e["id"], e["pts"], False) for e in B["extra"]]
    return out


def run():
    """[(ομάδα, κωδικός, κατάσταση, κείμενο)]"""
    B = RT.build()
    res = []
    paths = all_paths(B)
    wall_ids = {w["id"] for w in W.WALLS}
    # ---- ΜΟΝΤΕΛΟ: οι τοίχοι που αναφέρουν οι τροφοδοσίες υπάρχουν στο σημερινό μοντέλο τοιχοποιιών
    gone = sorted({w for fd in M.FEEDS for w in fd.get("walls", ()) if w not in wall_ids} | {d["src"] for d in M.DROPS if d.get("src") and d["src"] not in wall_ids})
    res.append(("ΜΟΝΤΕΛΟ", "ΤΟΙΧΟΙ", "ΛΑΘΟΣ" if gone else "OK", ("τροφοδοσίες που αναφέρουν τοίχους που ΔΕΝ υπάρχουν πια: " + ", ".join(gr(q) for q in gone)) if gone else
                "όλοι οι τοίχοι των τροφοδοσιών υπάρχουν στις τοιχοποιίες %s (τοίχος εισόδου Τ6Α-04 / 05 στο %s · Τ2-10 παρειά %s · νότια παρειά %s · τοίχος Δ18 από %s)" % (
                    W.REV, f(W.LIN_X), f(W.KITCHEN_WALL_Y1), f(W.SOUTH_FACE, 3), f(W.D18_WALL_X0))))
    # ---- ΔΙΑΔΡΟΜΗ
    for t in B["trunks"]:
        bad = check_path(t["pts"], t.get("kind") == "hvac")
        res.append(("ΔΙΑΔΡΟΜΗ", "ΚΟΡΜΟΣ " + t["id"], "ΛΑΘΟΣ" if bad else "OK", "%s m%s" % (f(plen(t["pts"]), 1), (" – ΔΕΝ ΓΙΝΕΤΑΙ " + _why(bad)) if bad else
                    " · κενό %s · τοίχος / έπιπλο %s · οπές %s" % (f(plen(t["pts"], ("void",)), 1), f(plen(t["pts"], ("wall", "brick", "furn", "header", "shaft")), 1), f(plen(t["pts"], ("hole",)), 1)))))
    for fd in M.FEEDS:
        ds = [d for d in B["devs"] if d["feed"] == fd["id"]]
        bads = [(d["id"], check_path(d["pts"])) for d in ds]
        bads = [(i, b) for i, b in bads if b]
        txt = "%d σημεία (%s)" % (len(ds), ", ".join(d["id"] for d in ds))
        if bads:
            txt += " – ΔΕΝ ΓΙΝΕΤΑΙ: " + " · ".join("%s %s" % (i, _why(b)) for i, b in bads[:3])
        if not ds:
            txt += " – ΚΑΝΕΝΑ ΣΗΜΕΙΟ"
        res.append(("ΔΙΑΔΡΟΜΗ", "ΤΟΙΧΟΣ " + fd["id"], "ΛΑΘΟΣ" if (bads or not ds) else "OK", txt))
    for e in B["extra"]:
        bad = check_path(e["pts"])
        res.append(("ΔΙΑΔΡΟΜΗ", "ΠΡΟΣΘΕΤΗ " + e["id"], "ΛΑΘΟΣ" if bad else "OK", "%s m%s" % (f(plen(e["pts"]), 1), (" – ΔΕΝ ΓΙΝΕΤΑΙ " + _why(bad)) if bad else "")))
    # ---- ΣΗΜΕΙΟ
    res += [("ΣΗΜΕΙΟ", c, s, t) for c, s, t in check_devices(B)]
    # ---- ΚΑΛΥΨΗ: κάθε σημείο τοίχου έχει ΜΙΑ διαδρομή που τελειώνει πάνω του
    ends = [(k, i, p[-1]) for k, i, p, hv in paths if k != "ΚΟΡΜΟΣ"]
    none, dbl = [], []
    for pid, x, y, d, h, kind, opt in devices():
        hit = [(k, i) for k, i, e in ends if math.hypot(e[0] - x, e[1] - y) <= 0.08 and abs(e[2] - h) <= 0.08 and (i == pid or k == "ΠΡΟΣΘΕΤΗ")]
        if not hit:
            none.append(pid)
        elif len(hit) > 1:
            dbl.append("%s (%s)" % (pid, " + ".join("%s %s" % (k.lower(), i) for k, i in hit)))
    res.append(("ΚΑΛΥΨΗ", "ΧΩΡΙΣ", "ΛΑΘΟΣ" if none else "OK", ("σημεία ΧΩΡΙΣ διαδρομή: " + ", ".join(none)) if none else "κάθε σημείο τοίχου (%d) έχει διαδρομή που τελειώνει στο κουτί του" % len(devices())))
    res.append(("ΚΑΛΥΨΗ", "ΔΙΠΛΗ", "ΛΑΘΟΣ" if dbl else "OK", ("σημεία με ΔΥΟ διαδρομές: " + ", ".join(dbl)) if dbl else "κανένα σημείο με δύο διαδρομές"))
    for c in M.CONTACTS:
        ok_ = any(i == c[0] and math.hypot(e[0] - c[2], e[1] - c[3]) <= 0.06 and abs(e[2] - c[4]) <= 0.06 for k, i, e in ends)
        res.append(("ΚΑΛΥΨΗ", c[0], "OK" if ok_ else "ΛΑΘΟΣ", "επαφή %s: %s" % (c[1], "η διαδρομή της τελειώνει στην παραστάδα" if ok_ else "ΧΩΡΙΣ διαδρομή ως την παραστάδα")))
    for q in M.FIXED_FREE:
        ok_ = any(i == q[0] and math.hypot(e[0] - q[1], e[1] - q[2]) <= 0.08 for k, i, e in ends)
        res.append(("ΚΑΛΥΨΗ", q[0], "OK" if ok_ else "ΛΑΘΟΣ", "παροχή %s: %s" % (q[0], "διαδρομή ως το σημείο" if ok_ else "ΧΩΡΙΣ διαδρομή")))
    # φωτιστικά / ανιχνευτές οροφής: σε κενό όπου φτάνει διαδρομή
    fed = set()
    for k, i, pts, hv in paths:
        for a, b in zip(pts, pts[1:]):
            meds = a[3] if isinstance(a[3], (tuple, list)) else (a[3],)
            if "void" not in meds and "hole" not in meds:
                continue
            L = math.sqrt(sum((b[j] - a[j]) ** 2 for j in range(3))); n = max(1, int(L / 0.03))
            for s in range(n + 1):
                t = s / float(n); c = comp_of(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, 0.01)
                if c is not None:
                    fed.add(c)
    items = [(q[0], q[2], q[3]) for q in M.SPOTS] + [(q[0], q[1], q[2]) for q in M.PENDANTS] + [(q[0], q[2], q[3]) for q in M.DETECTORS] + [(q[0], q[1], q[2]) for q in M.MOTION] \
        + [(q[0], (q[1][0] + q[2][0]) / 2, (q[1][1] + q[2][1]) / 2) for q in M.LED if q[0] == "LED3"]
    lost = [nm for nm, x, y in items if comp_of(x, y) is None or comp_of(x, y) not in fed]
    res.append(("ΚΑΛΥΨΗ", "ΤΑΒΑΝΙ", "ΛΑΘΟΣ" if lost else "OK", ("φωτιστικά / ανιχνευτές σε κενό όπου ΔΕΝ φτάνει διαδρομή: " + ", ".join(lost)) if lost else
                "%d σημεία οροφής (spots, κρεμαστά, ανιχνευτές, LED κεφαλαριού): όλα σε κενό ψευδοροφής όπου φτάνει διαδρομή (%d χωριστά κενά, ενωμένα μόνο από τις οπές)" % (len(items), len(fed))))
    # R23: κρεμαστά σε απομονωμένο κενό (κομοδίνα Υπν.1, πίσω από τη Δ1.1) – η πρόσθετη διαδρομή τους περνά από το κουτί του καθενός
    iso = [q for q in M.PENDANTS if q[3] == "θ"]
    kp = [pts for k, i, pts, hv in paths if k == "ΠΡΟΣΘΕΤΗ" and i == "ΚΡ1-2"]
    miss = [q[0] for q in iso if not kp or min(_d2((q[1], q[2]), a, b) for a, b in zip(kp[0], kp[0][1:])) > 0.02]
    res.append(("ΚΑΛΥΨΗ", "ΚΡΕΜΑΣΤΑ", "ΛΑΘΟΣ" if (miss or not iso) else "OK", ("κρεμαστά κομοδίνων χωρίς διαδρομή: " + ", ".join(miss)) if miss else
                "κρεμαστά κομοδίνων %s: η διαδρομή του LED κεφαλαριού συνεχίζει μέσα στο κενό της οροφής του κεφαλαριού και περνά από το κουτί του καθενός · "
                "το κρεμαστό του τραπεζιού ΚΡ-Τ στο ενιαίο κενό του σαλονιού (όπως τα spots)" % " · ".join(q[0] for q in iso)))
    exts = [(a, b) for k, i, pts, hv in paths for a, b in zip(pts, pts[1:]) if "ext" in (a[3] if isinstance(a[3], (tuple, list)) else (a[3],))]
    lost = [q[0] for q in M.EXT_SPOTS if min([_d2((q[1], q[2]), a, b) for a, b in exts] or [9]) > 0.30]
    res.append(("ΚΑΛΥΨΗ", "ΕΞΩΣΤΕΣ", "ΛΑΘΟΣ" if lost else "OK", ("φωτιστικά εξώστη μακριά από τη γραμμή τους: " + ", ".join(lost)) if lost else
                "%d φωτιστικά οροφής εξωστών: όλα πάνω στη γραμμή του ταβανιού του εξώστη τους (≤ 0,30 m)" % len(M.EXT_SPOTS)))
    # ---- ΑΦΕΤΗΡΙΑ
    lines = [("ΚΟΡΜΟΣ " + t["id"], t["pts"]) for t in B["trunks"]] + [("ΤΟΙΧΟΣ " + fd["id"], fd["feed"]) for fd in M.FEEDS] + [("ΠΡΟΣΘΕΤΗ " + e["id"], e["pts"]) for e in B["extra"]]
    for nm, pts in lines:
        p0 = pts[0]
        src = None
        if abs(p0[0] - M.XP) < 0.02 and M.PANEL["y0"] - 0.02 <= p0[1] <= M.PANEL["y1"] + 0.02 and abs(p0[2] - M.PANEL["z1"]) < 0.02:
            src = "πίνακας ΓΠ"
        elif _in(SHAFT, p0[0], p0[1], 0.006):
            src = "shaft"
        else:
            for n2, p2 in lines:
                if p2 is not pts and p2[0] != p0 and on_path(p0, p2):
                    src = n2.lower(); break
            if src is None:
                for n2, p2 in lines:
                    if p2 is not pts and on_path(p0, p2):
                        src = n2.lower(); break
        free_ = any(t["id"] == nm.split(" ", 1)[1] and t.get("free") for t in B["trunks"])
        res.append(("ΑΦΕΤΗΡΙΑ", nm, "OK" if (src or free_) else "ΛΑΘΟΣ", ("ξεκινά από: %s" % src) if src else ("δεν είναι καλώδιο (σωλήνας αποχέτευσης)" if free_ else "ΔΕΝ ξεκινά από πίνακα / shaft / άλλη διαδρομή")))
    # ---- ΠΑΤΩΜΑ
    host = {}
    for pid, x, y, d, h, kind, opt in devices():
        host[pid] = host_of(x, y, d, h)[0]
    tv = nw = 0.0
    seen = set(); badf = []
    for k, i, pts, hv in paths:
        for a, b in zip(pts, pts[1:]):
            meds = a[3] if isinstance(a[3], (tuple, list)) else (a[3],)
            if "floor" not in meds or abs(a[2] + 0.10) > 0.03 or abs(b[2] + 0.10) > 0.03:
                continue
            key = tuple(sorted([(round(a[0], 3), round(a[1], 3)), (round(b[0], 3), round(b[1], 3))]))
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if _in(NW_BOX, a[0], a[1]) and _in(NW_BOX, b[0], b[1]):
                if key not in seen:
                    nw += L
            elif (k == "ΣΗΜΕΙΟ" and host.get(i) in TV_WALLS) or i == "ΜΕ3":
                if key not in seen:
                    tv += L
            else:
                badf.append("%s %s (%s / %s → %s / %s)" % (k.lower(), i, f(a[0]), f(a[1]), f(b[0]), f(b[1])))
            seen.add(key)
    # R30 (Γιάννης 18/12: «ηλεκτρολογικά δε θέλω τίποτα από πάτωμα»): ΚΑΘΕ τμήμα στο δάπεδο = ΛΑΘΟΣ
    allf = badf + (["ΒΔ γωνία %s m" % f(nw, 2)] if nw > 1e-6 else []) + (["τοίχος TV %s m" % f(tv, 1)] if tv > 1e-6 else [])
    res.append(("ΠΑΤΩΜΑ", "ΤΙΠΟΤΑ", "ΛΑΘΟΣ" if allf else "OK", ("διαδρομή στο πάτωμα: " + " · ".join(allf[:4])) if allf else
                "καμία διαδρομή στο πάτωμα – όλα από το ταβάνι, μέσα σε τοίχους / επενδύσεις ή από το ταβάνι των εξωστών"))
    # ---- ΟΠΕΣ
    for h in G["holes"]:
        through = sorted({i for k, i, pts, hv in paths if k != "ΣΗΜΕΙΟ" for a, b in zip(pts, pts[1:]) if "hole" in (a[3] if isinstance(a[3], (tuple, list)) else (a[3],))
                          and sleeve((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2) is h})
        mh = [q for q in M.HOLES if q["id"] == h["id"]][0]
        area = sum(math.pi * (l[1] / 2.0) ** 2 * l[2] for l in mh["lines"]); fill = area / (math.pi * (h["rin"] * 1000) ** 2)
        br = h["br"]
        inside = (br[0] + 0.30 <= h["x"] <= br[2] - 0.30) if h["horiz"] else (br[1] + 0.30 <= h["y"] <= br[3] - 0.30)
        bad = []
        if not through:
            bad.append("καμία διαδρομή δεν περνά από αυτήν")
        if fill > M.HOLE_FILL + 1e-6:
            bad.append("πλήρωση %d %% > %d %%" % (round(fill * 100), round(M.HOLE_FILL * 100)))
        if not inside:
            bad.append("λιγότερο από 30 cm από το άκρο του δοκαριού")
        res.append(("ΟΠΕΣ", h["id"], "ΛΑΘΟΣ" if bad else "OK", "%s, άξονας +%s (μέση του ύψους), Ø%d · περνούν: %s · πλήρωση %d %%%s" % (
            h["beam"], f(h["z"]), round(M.hole_d(mh) * 1000), ", ".join(through) or "—", round(fill * 100), (" – " + " · ".join(bad)) if bad else "")))
    # ---- R26 ΚΑΤΩ ΑΠΟ ΔΟΚΟ: κάθε δηλωμένη διέλευση χρησιμοποιείται, χωρά τις γραμμές της, καμία διαδρομή κάτω από δοκάρι εκτός ζωνών
    for u in G["unders"]:
        thr = set(); zmin, zmax = 9.0, -9.0
        for k, i, pts, hv in paths:
            if k == "ΣΗΜΕΙΟ":
                continue
            for a, b in zip(pts, pts[1:]):
                L = math.sqrt(sum((b[j] - a[j]) ** 2 for j in range(3))); n_ = max(1, int(L / 0.01))
                for s_ in range(n_ + 1):
                    tt = s_ / float(n_); p = tuple(a[j] + (b[j] - a[j]) * tt for j in range(3))
                    if _in(u["br"], p[0], p[1], -0.002) and _in(u["band"], p[0], p[1]):
                        thr.add(i); zmin = min(zmin, p[2]); zmax = max(zmax, p[2]); break
        bb = u["band"]
        if u["horiz"]:      # οι δύο πλευρές του δοκαριού (πάνω / κάτω του ίχνους του)
            probes = [((bb[0] + bb[2]) / 2, bb[1] + 0.01), ((bb[0] + bb[2]) / 2, bb[3] - 0.01)]
        else:
            probes = [(bb[0] + 0.01, (bb[1] + bb[3]) / 2), (bb[2] - 0.01, (bb[1] + bb[3]) / 2)]
        if u.get("probe"):          # R28: φουσκωμένο ντύσιμο δοκού – η στάθμη μετριέται στο κανάλι
            probes = list(u["probe"])
        zs = [zz[1] for (cx, cy) in probes for zz in G["zones"] if _in(zz[3], cx, cy)]
        lvz = max(zs) if zs else 2.43
        clear = u["soff"] - (lvz + BOARD)
        span = (u["band"][2] - u["band"][0]) if u["horiz"] else (u["band"][3] - u["band"][1])
        if u.get("chan"):           # R28: διαδρομή ΚΑΤΑ ΜΗΚΟΣ της δοκού – πλάτος μίας στρώσης = το πλάτος του καναλιού
            span = u["chan"]
        bad = []
        if not thr:
            bad.append("καμία διαδρομή δεν περνά από εδώ")
        if clear < u["dmax"] - 1e-6:
            bad.append("Ø %d > καθαρό %s mm" % (u["dmax"] * 1000, f(clear * 1000, 1)))
        if u["width"] + 0.005 * (u["n"] - 1) > span + 1e-6:
            bad.append("οι %d γραμμές δεν χωρούν σε μία στρώση (%s > %s m)" % (u["n"], f(u["width"], 2), f(span, 2)))
        if thr and (zmin < lvz + BOARD + RC - 0.002 or zmax > u["soff"] - RC + 0.002):
            bad.append("διαδρομή εκτός καθαρού (+%s…+%s)" % (f(zmin, 3), f(zmax, 3)))
        res.append(("ΚΑΤΩ ΑΠΟ ΔΟΚΟ", u["id"], "ΛΑΘΟΣ" if bad else "OK", "%s, κάτω παρειά +%s, οροφή +%s → καθαρό %s mm · %d γραμμές έως Ø %d σε %s m · περνούν: %s%s" % (
            u["beam"], f(u["soff"]), f(lvz), f(clear * 1000, 1), u["n"], u["dmax"] * 1000, f(span, 2), ", ".join(sorted(thr)) or "—", (" – " + " · ".join(bad)) if bad else "")))
    # ---- ΑΣΘΕΝΗ: απόσταση από τους κορμούς ισχυρών όπου τρέχουν παράλληλα στο κενό (εκτός από 0,60 m γύρω από τα κοινά χιτώνια)
    weak = [t for t in B["trunks"] if t.get("kind") == "weak"]
    pwr = [t for t in B["trunks"] if t.get("kind") in ("feed", "pwr")]
    close = 0.0; dmin = 9.0
    for t in weak:
        for a, b in zip(t["pts"], t["pts"][1:]):
            m = a[3][0] if isinstance(a[3], (tuple, list)) else a[3]
            if m != "void":
                continue
            L = math.sqrt(sum((b[j] - a[j]) ** 2 for j in range(3))); n = max(1, int(L / 0.02))
            for s in range(n + 1):
                tt = s / float(n); p = tuple(a[j] + (b[j] - a[j]) * tt for j in range(3))
                if any(math.hypot(p[0] - (h["x"]), p[1] - (h["y"])) < 0.60 for h in G["holes"]) or under_band(p[0], p[1], None, 0.45):
                    continue
                d = min(_d3(p, c, e) for q in pwr for c, e in zip(q["pts"], q["pts"][1:]) if (c[3][0] if isinstance(c[3], (tuple, list)) else c[3]) == "void")
                # διασταύρωση κάθετα δεν μετρά: μετρά μόνο αν ο κοντινός κορμός τρέχει παράλληλα
                par = any(_d3(p, c, e) <= d + 1e-6 and abs((b[0] - a[0]) * (e[1] - c[1]) - (b[1] - a[1]) * (e[0] - c[0])) < 1e-3 * max(1e-9, L * math.hypot(e[0] - c[0], e[1] - c[1])) * 50
                          for q in pwr for c, e in zip(q["pts"], q["pts"][1:]))
                if par:
                    dmin = min(dmin, d)
                    if d < 0.10 - 1e-6:
                        close += L / n
    res.append(("ΑΣΘΕΝΗ", "ΑΠΟΣΤΑΣΗ", "ΛΑΘΟΣ" if close > 0.30 else "OK", ("ο κορμός ασθενών τρέχει παράλληλα με ισχυρά σε απόσταση < 10 cm επί %s m (ελάχιστη %s cm)" % (f(close, 1), f(dmin * 100, 1))) if close > 0.30 else
                "ο κορμός ασθενών σε δικό του σπιράλ, ≥ %s cm από τους κορμούς ισχυρών όπου τρέχουν παράλληλα (εκτός από 0,45 m γύρω από τις κοινές διελεύσεις κάτω από δοκάρι ΚΔ1 / ΚΔ2 / ΚΔ4, όπου περνούν δίπλα-δίπλα σε δικό τους σπιράλ)" % f(min(dmin, 9.0) * 100, 0)))
    # ---- ΕΜΠΟΔΙΑ: δέσμη πάνω από χωνευτό φωτιστικό σε ρηχό κενό · μέσα από το μηχάνημα
    clash = []
    for q in M.SPOTS:
        zn = zone_at(q[2], q[3])
        if not zn or zn[2] - zn[1] - BOARD >= SPOT_BODY + 0.045:
            continue
        rr = 0.10 if q[1] == "t" else 0.07
        for k, i, pts, hv in paths:
            if k == "ΣΗΜΕΙΟ":
                continue
            for a, b in zip(pts, pts[1:]):
                m = a[3][0] if isinstance(a[3], (tuple, list)) else a[3]
                if m == "void" and _d2((q[2], q[3]), a, b) < rr:
                    clash.append("%s %s πάνω από το %s (κενό %s cm, σώμα φωτιστικού ≤ %s cm)" % (k.lower(), i, q[0], f((zn[2] - zn[1] - BOARD) * 100, 1), f(SPOT_BODY * 100, 1)))
    clash = sorted(set(clash))
    res.append(("ΕΜΠΟΔΙΑ", "SPOT", "ΛΑΘΟΣ" if clash else "OK", ("δέσμη καλωδίων πάνω από χωνευτό φωτιστικό σε ρηχό κενό: " + " · ".join(clash[:5])) if clash else
                "καμία δέσμη δεν περνά πάνω από χωνευτό φωτιστικό όπου το κενό είναι ρηχό (υπνοδωμάτια / σαλόνι 8,75 cm): ≥ 7 cm από τον άξονά του (διπλό: 10 cm)"))
    # R23 – ΨΥΚΤΙΚΑ της ΚΜ1 (χωρίς κούτελο τρέχουν μέσα στο κενό της οροφής του Υπν.2, x 8,60): κανένας κορμός / τροφοδοσία καλωδίων παράλληλα πάνω τους
    # (< 10 cm επί > 30 cm μέσα σε κενό οροφής)· οι κάθετες διασταυρώσεις απλώς καταγράφονται
    ref = [t for t in B["trunks"] if t["id"] == "ΨΥ"]
    if ref:
        rp = ref[0]["pts"]; rseg = list(zip(rp, rp[1:]))
        along = {}; cross = set()
        for k, i, pts, hv in paths:
            if i in ("ΨΥ", "ΣΥ") or k == "ΣΗΜΕΙΟ":
                continue
            for a, b in zip(pts, pts[1:]):
                m = a[3][0] if isinstance(a[3], (tuple, list)) else a[3]
                if m not in ("void", "furn"):
                    continue
                L = math.hypot(b[0] - a[0], b[1] - a[1])
                if L < 1e-6:
                    continue
                n = max(1, int(L / 0.02))
                for s_ in range(n + 1):
                    tt = s_ / float(n); p = (a[0] + (b[0] - a[0]) * tt, a[1] + (b[1] - a[1]) * tt)
                    for c, e in rseg:
                        if _d2(p, c, e) < 0.10:
                            par = abs((b[0] - a[0]) * (e[1] - c[1]) - (b[1] - a[1]) * (e[0] - c[0])) < 0.05 * L * max(1e-9, math.hypot(e[0] - c[0], e[1] - c[1]))
                            if par:
                                along[(k, i)] = along.get((k, i), 0.0) + L / n
                            else:
                                cross.add("%s %s" % (k.lower(), i))
                            break
        badp = ["%s %s (%s m)" % (k.lower(), i, f(v, 2)) for (k, i), v in sorted(along.items()) if v > 0.30]
        res.append(("ΕΜΠΟΔΙΑ", "ΨΥΚΤΙΚΑ", "ΛΑΘΟΣ" if badp else "OK", ("δέσμη καλωδίων παράλληλα πάνω στα ψυκτικά της ΚΜ1 (< 10 cm): " + " · ".join(badp)) if badp else
                    "καμία δέσμη καλωδίων δεν τρέχει πάνω στα ψυκτικά του κλιματιστικού σαλονιού (λωρίδα → Υπν.2: κάτω από τη Δ3.1 στο x %s (ΚΔ3) → κενό οροφής Υπν.2 → ντουλάπα Υπν.2)· τα διασχίζουν κάθετα μόνο: %s"
                    % (f(A.KM1_X_CROSS), ", ".join(sorted(cross)) or "—")))
    clash = []
    for uid, r in G["units"]:
        sb = slab_bottom((r[0] + r[2]) / 2, (r[1] + r[3]) / 2)
        for k, i, pts, hv in paths:
            if hv:
                continue
            for a, b in zip(pts, pts[1:]):
                m = a[3][0] if isinstance(a[3], (tuple, list)) else a[3]
                if m != "void":
                    continue
                L = math.sqrt(sum((b[j] - a[j]) ** 2 for j in range(3))); n = max(1, int(L / 0.02))
                for s in range(n + 1):
                    tt = s / float(n); p = tuple(a[j] + (b[j] - a[j]) * tt for j in range(3))
                    if _in(r, p[0], p[1], 0.03) and p[2] > sb - UNIT_H - 0.03:
                        clash.append("%s %s σε απόσταση < 3 cm από το μηχάνημα %s (στο %s / %s)" % (k.lower(), i, uid, f(p[0]), f(p[1]))); break
    clash = sorted(set(clash))
    res.append(("ΕΜΠΟΔΙΑ", "ΜΗΧΑΝΗΜΑ", "ΛΑΘΟΣ" if clash else "OK", ("δέσμη μέσα / κολλητά στο μηχάνημα της λωρίδας: " + " · ".join(clash[:4])) if clash else
                "οι κορμοί περνούν δίπλα στην καναλάτη ΚΜ1 μέσα στο διάκενο των 10 cm προς τον τοίχο της εισόδου, ≥ 3 cm από το μηχάνημα"))
    # R24 – PLENUM: το κανάλι-plenum της ΚΜ1 γεμίζει το κενό της λωρίδας από τη γυψοσανίδα ως το ύψος του· οι δέσμες περνούν ΜΟΝΟ πάνω του
    clash = []; over_d = set()
    for nm, r, dh in G["ducts"]:
        zn = zone_at((r[0] + r[2]) / 2, (r[1] + r[3]) / 2)
        ztop = max((zn[1] if zn else 2.48) + BOARD + dh, G.get("duct_top") or 0.0)
        for k, i, pts, hv in paths:
            for a, b in zip(pts, pts[1:]):
                m = a[3][0] if isinstance(a[3], (tuple, list)) else a[3]
                if m != "void":
                    continue
                L = math.sqrt(sum((b[j] - a[j]) ** 2 for j in range(3))); n_ = max(1, int(L / 0.02))
                for s_ in range(n_ + 1):
                    tt = s_ / float(n_); p = tuple(a[j] + (b[j] - a[j]) * tt for j in range(3))
                    if _in(r, p[0], p[1], -0.002):
                        if p[2] < ztop + RC - 0.002:
                            clash.append("%s %s μέσα στο plenum (στο %s / %s, +%s < +%s)" % (k.lower(), i, f(p[0]), f(p[1]), f(p[2]), f(ztop + RC)))
                        else:
                            over_d.add("%s %s" % (k.lower(), i))
                        break
    clash = sorted(set(clash))
    if G["ducts"]:
        res.append(("ΕΜΠΟΔΙΑ", "PLENUM", "ΛΑΘΟΣ" if clash else "OK", ("δέσμη μέσα από το plenum της ΚΜ1: " + " · ".join(clash[:4])) if clash else
                    "καμία δέσμη μέσα από το κανάλι-plenum της ΚΜ1 (x %s–%s, ύψος %d cm, πάνω παρειά +%s)· περνούν ΠΑΝΩ του, στα %s cm ως την πλάκα: %s"
                    % (f(G["ducts"][0][1][0]), f(G["ducts"][0][1][2]), round(G["ducts"][0][2] * 100), f(ztop, 3),
                       f((slab_bottom((G["ducts"][0][1][0] + G["ducts"][0][1][2]) / 2, 6.0) - ztop) * 100, 2),
                       ", ".join(sorted(over_d)) or "—")))
    # R24 – ΕΣΟΧΕΣ ΚΟΥΡΤΙΝΩΝ (ανόψεις A.CURTAINS, ανοιχτές ως την πλάκα): καμία διαδρομή δεν μπαίνει στο ίχνος τους πάνω από το ύψος της κάσας (εκεί θα φαινόταν) –
    # ό,τι πάει στα κουφώματα (ρολά, διακόπτες εξωστών, επαφές, φώτα εξωστών) περνά ΜΕΣΑ στην επένδυση / τον τοίχο δίπλα στην εσοχή ή από έξω
    clash = []; by_win = {}
    for cid, r, win in G["rec"]:
        near = (r[0] - 0.12, r[1] - 0.12, r[2] + 0.12, r[3] + 0.12)
        for k, i, pts, hv in paths:
            for a, b in zip(pts, pts[1:]):
                m = a[3][0] if isinstance(a[3], (tuple, list)) else a[3]
                L = math.sqrt(sum((b[j] - a[j]) ** 2 for j in range(3))); n_ = max(1, int(L / 0.02))
                for s_ in range(n_ + 1):
                    tt = s_ / float(n_); p = tuple(a[j] + (b[j] - a[j]) * tt for j in range(3))
                    if _in(r, p[0], p[1], -0.004) and (m in ("void", "cove") or p[2] > 2.45):
                        clash.append("%s %s μέσα στην εσοχή %s (%s) στο %s / %s, +%s" % (k.lower(), i, cid, MED_TXT.get(m, m), f(p[0]), f(p[1]), f(p[2]))); break
                    if m in ("wall", "brick", "ext", "furn") and _in(near, p[0], p[1]) and not _in(r, p[0], p[1], -0.004):
                        by_win.setdefault(cid, set()).add("%s (%s)" % (i, {"wall": "μέσα στην επένδυση", "brick": "αυλάκι στο τούβλο", "ext": "από έξω", "furn": "μέσα στη ντουλάπα"}[m]))
    clash = sorted(set(clash))
    if G["rec"]:
        res.append(("ΕΜΠΟΔΙΑ", "ΕΣΟΧΕΣ", "ΛΑΘΟΣ" if clash else "OK", ("διαδρομή μέσα σε εσοχή κουρτίνας: " + " · ".join(clash[:5])) if clash else
                    "καμία διαδρομή μέσα στις %d εσοχές κουρτινών (ανοιχτές ως την πλάκα – δεν είναι κενό ψευδοροφής)· δίπλα / κάτω τους περνούν: %s"
                    % (len(G["rec"]), " · ".join("%s %s: %s" % (cid, win, ", ".join(sorted(by_win.get(cid, []))) or "τίποτα") for cid, r, win in G["rec"]))))
    # R24 – ΣΚΟΤΙΑ: μέσα της μόνο το καλώδιο της ταινίας LED της (μέσο «cove»)· το τροφοδοτικό κάτω από θυρίδα επίσκεψης
    for cid, r, lo, hi in G["coves"]:
        ins = sorted(set("%s %s" % (k.lower(), i) for k, i, pts, hv in paths for a, b in zip(pts, pts[1:])
                         if "cove" in (a[3] if isinstance(a[3], (tuple, list)) else (a[3],)) and _in(r, b[0], b[1], 0.004)))
        led = [l for l in M.LED if _in(r, l[1][0], l[1][1], 0.004) and _in(r, l[2][0], l[2][1], 0.004)]
        psu = getattr(M, "LED_PSU", None)
        hat = [h["id"] for h in A.HATCHES if psu and _in(tuple(h["rect"]), psu["at"][0], psu["at"][1], -0.04)]
        bad = []
        if not led:
            bad.append("καμία ταινία LED μέσα της")
        if len(ins) != 1:
            bad.append("%d διαδρομές καταλήγουν μέσα της (πρέπει μία – το καλώδιο της ταινίας)" % len(ins))
        if not hat:
            bad.append("το τροφοδοτικό δεν είναι κάτω από θυρίδα επίσκεψης")
        res.append(("ΕΜΠΟΔΙΑ", "ΣΚΟΤΙΑ", "ΛΑΘΟΣ" if bad else "OK", ("σκοτία %s: " % cid + " · ".join(bad)) if bad else
                    "σκοτία %s (x %s–%s · y %s–%s, πάτος +%s, στέγη +%s): μέσα της μόνο η ταινία %s και το καλώδιό της (%s)· οι κορμοί περνούν πάνω από τη στέγη της· τροφοδοτικό 24 V κάτω από τη θυρίδα %s"
                    % (cid, f(r[0]), f(r[2]), f(r[1]), f(r[3], 3), f(G.get("cove_floor", {}).get(cid, lo), 3), f(hi), led[0][0], ins[0], hat[0])))
    # ---- ΣΧΕΔΙΟ: τι τυπώνεται στα φύλλα περασμάτων
    try:
        import el_sheets as SH
        SH.bind(M)
        drawn = SH.plan_paths(zoom=True)
    except AttributeError:
        drawn = None
    if drawn is not None:
        known = [p for k, i, p, hv in paths] + [fd["feed"] for fd in M.FEEDS]
        orphan, loose, hidden = [], [], []
        dl = [d["pts"] for d in drawn]
        ceil_items = [(q[2], q[3]) for q in M.SPOTS] + [(q[1], q[2]) for q in M.EXT_SPOTS]
        for d in drawn:
            pts = d["pts"]
            if not any(all(on_path(q[:3], kp, 0.002) for q in pts) for kp in known):
                orphan.append(d["id"])
            p0 = pts[0]
            ok0 = (abs(p0[0] - M.XP) < 0.02 and abs(p0[2] - M.PANEL["z1"]) < 0.02) or _in(SHAFT, p0[0], p0[1], 0.006) or any(o is not pts and on_path(p0[:3], o) for o in dl)
            if not ok0:
                loose.append(d["id"])
            if d.get("dev") and not M.drawn(d["dev"]):
                hidden.append(d["id"])
        res.append(("ΣΧΕΔΙΟ", "ΕΛΕΓΜΕΝΕΣ", "ΛΑΘΟΣ" if orphan else "OK", ("γραμμές που σχεδιάζονται αλλά ΔΕΝ είναι ελεγμένη διαδρομή: " + ", ".join(sorted(set(orphan)))) if orphan else
                    "κάθε γραμμή των φύλλων περασμάτων (%d) είναι προβολή ελεγμένης διαδρομής 3D" % len(drawn)))
        res.append(("ΣΧΕΔΙΟ", "ΣΥΝΕΧΕΙΑ", "ΛΑΘΟΣ" if loose else "OK", ("γραμμές που στο φύλλο ξεκινούν από το πουθενά (η διαδρομή από την οποία φεύγουν δεν σχεδιάζεται): " + ", ".join(sorted(set(loose)))) if loose else
                    "κάθε σχεδιασμένη γραμμή ξεκινά από τον πίνακα, το shaft ή πάνω σε άλλη σχεδιασμένη γραμμή"))
        # R25 – ΑΣΘΕΝΗ ΣΕ ΔΙΚΟ ΤΟΥΣ ΦΥΛΛΟ: (α) στα φύλλα ισχυρών δεν σχεδιάζεται κανένα ασθενές (όσο M.SHOW_WEAK = False) · (β) στο φύλλο ασθενών κάθε λήψη / συσκευή / επαφή έχει
        # διαδρομή από το κέντρο ασθενών ως το κουτί της, που ελέγχεται ΟΛΟΚΛΗΡΗ εδώ (σκυρόδεμα · δοκάρι μόνο από χιτώνιο · κενό · τοίχος)
        mixed = sorted(set(d["id"] for d in drawn if d["sys"] == "weak" or (d.get("dev") and M.weak(d["dev"])) or M.weak(d["id"])))
        if not getattr(M, "SHOW_WEAK", True):
            res.append(("ΣΧΕΔΙΟ", "ΧΩΡΙΣ ΑΣΘΕΝΗ", "ΛΑΘΟΣ" if mixed else "OK", ("ασθενή που σχεδιάζονται στα φύλλα ισχυρών: " + ", ".join(mixed)) if mixed else
                        "στα φύλλα ισχυρών δεν σχεδιάζεται κανένα ασθενές (κορμός, λήψεις, συσκευές, επαφές) – είναι όλα στο φύλλο ΑΣΘΕΝΗ ΡΕΥΜΑΤΑ"))
        wp = SH.weak_paths(); badw = []; nw = 0; lw = 0.0
        want = {d[0]: (d[1], d[2], d[5]) for d in M.DATA}
        want.update({t[0]: (t[1], t[2], t[4]) for t in M.TV}); want.update({d[0]: (d[1], d[2], d[5]) for d in M.WALL_DEV}); want.update({c[0]: (c[2], c[3], c[4]) for c in M.CONTACTS})
        got = {}
        for d in wp:
            if d["role"] != "dev":
                continue
            pts = d["pts"]
            if not pts:
                badw.append("%s ΧΩΡΙΣ διαδρομή από το κέντρο ασθενών" % d["id"]); continue
            got[d["id"]] = pts; nw += 1; lw += plen(pts)
            b_ = check_path(pts)
            if b_:
                badw.append("%s ΔΕΝ ΓΙΝΕΤΑΙ %s" % (d["id"], _why(b_)))
            if max(abs(pts[0][k] - M.KA_ROOT[k]) for k in range(3)) > 0.002:
                badw.append("%s δεν ξεκινά από το κέντρο ασθενών" % d["id"])
            if d["id"] in want:
                x_, y_, h_ = want[d["id"]]; e_ = pts[-1]
                if math.hypot(e_[0] - x_, e_[1] - y_) > 0.08 or abs(e_[2] - h_) > 0.08:
                    badw.append("%s δεν τελειώνει στο κουτί του" % d["id"])
        badw += ["%s ΧΩΡΙΣ διαδρομή" % k for k in sorted(want) if k not in got]
        res.append(("ΑΣΘΕΝΗ", "ΑΣΤΕΡΑΣ", "ΛΑΘΟΣ" if badw else "OK", ("φύλλο ασθενών: " + " · ".join(badw[:6])) if badw else
                    "φύλλο ασθενών: %d λήψεις / συσκευές / επαφές, καθεμία με διαδρομή από το κέντρο ασθενών ως το κουτί της (σύνολο %s m), πάνω στις ελεγμένες οδεύσεις – "
                    "δοκάρι μόνο από τα χιτώνια ΟΠ5 / ΟΠ4, πάτωμα μόνο στα δύο εγκεκριμένα κομμάτια" % (nw, f(lw, 0))))
        res.append(("ΣΧΕΔΙΟ", "ΚΡΥΦΑ", "ΛΑΘΟΣ" if hidden else "OK", ("γραμμές προς σημεία που ΔΕΝ σχεδιάζονται σε αυτά τα φύλλα (κλιματισμός / ενδοδαπέδια): " + ", ".join(sorted(set(hidden)))) if hidden else
                    "καμία γραμμή προς σημείο που δεν σχεδιάζεται (θερμοστάτες, παροχές μηχανημάτων: στα δικά τους φύλλα)"))
    return res


def report():
    R = run()
    return R, [r for r in R if r[2] != "OK"]


if __name__ == "__main__":
    import sys as _sys, os as _os
    if "--a1" in _sys.argv:
        # R27: ΤΟ ΙΔΙΟ μοντέλο (ίδιοι τοίχοι, σημεία, διαδρομές) πάνω στις ανόψεις του Α΄ (a1_anopsi: Π8 h24 – κ.π. +2,74 · καθιστικό +2,64): τα ύψη του σαλονιού
        # (ZH / ZS / ZHR) διαβάζονται από την πλάκα του μοντέλου ανόψεων → εδώ ελέγχονται με τις πλάκες του Α΄.
        _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "anopseis"))
        import b1_anopsi as _b1a, a1_anopsi as _a1a          # noqa: F401
        _sys.modules["b1_anopsi"] = _a1a
    import b1_el
    if "--a1" in _sys.argv:
        assert b1_el.A.__name__ == "a1_anopsi", "ο έλεγχος του Α΄ δεν πήρε τις ανόψεις του Α΄"
        print("ΕΛΕΓΧΟΣ Α΄ (a1_anopsi): πλάκα Π8 +%s · καθιστικό +%s · ZH +%s · ZS +%s · ZHR +%s" % (
            f(b1_el.SLAB_LIV), f([z_ for z_ in b1_el.A.ZONES if z_["id"] == "Ζ1"][0]["level"]), f(b1_el.ZH, 3), f(b1_el.ZS, 3), f(b1_el.ZHR, 3)))
    bind(b1_el)
    R, bad = report()
    for g, c, st, t in R:
        if st != "OK" or "-v" in __import__("sys").argv:
            print("%-9s %-18s %-6s %s" % (g, c, st, t))
    print("\n%d έλεγχοι · %d ευρήματα" % (len(R), len(bad)))
