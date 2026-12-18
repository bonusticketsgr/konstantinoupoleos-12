"""Έλεγχοι συντονισμού ψευδοροφής – προδιαγραφές ιδιοκτήτη 07/11/2026 – για κάθε όροφο (μοντέλο *_anopsi.py).

Κάθε έλεγχος επιστρέφει γραμμή: (κωδ., ομάδα, στοιχείο, κριτήριο, μέτρηση, κατάσταση)
κατάσταση: OK · ΟΡΙΑΚΟ (≤ 1 cm περιθώριο) · ΑΠΟΚΛΙΣΗ · ΕΓΚΕΚΡ. (εγκεκριμένη απόκλιση από τον ιδιοκτήτη)
Χρήση: python3 checks.py [b1|f4|s|gf]  → τυπώνει όλους τους ελέγχους και το σύνολο αποκλίσεων (πρέπει 0).
Από κώδικα: checks.bind(μοντέλο); checks.run()
"""
import importlib, math, sys
from shapely.geometry import Point, Polygon, box, LineString
from shapely.ops import unary_union

A = W = C = None
WALLS = TALL = SHOWERS = WALLS_ONLY = None
ZONES = {}


def _box(r):
    return box(*r)


THROW_V = {"Ν": (0, 1), "Β": (0, -1), "Α": (1, 0), "Δ": (-1, 0)}


def wall_unit_supplies():
    """Στόμια προσαγωγής των καναλατών τοίχου ως γραμμή στην παρειά (κάτοψη)."""
    out = []
    for u in getattr(A, "WALL_UNITS", []):
        (fx0, fy), _ = u["face"]
        x0, x1 = u["supply"]["x"]
        out.append((u["id"], LineString([(x0, fy), (x1, fy)])))
    return out


def bind(model):
    """Δένει τους ελέγχους σε ένα μοντέλο ανόψης (b1_anopsi, f4_anopsi, s_anopsi, gf_anopsi)."""
    global A, W, C, WALLS, TALL, ZONES, SHOWERS, WALLS_ONLY
    A, W, C = model, model.W, model.CRIT
    WALLS = unary_union([Polygon(w["pts"]) for w in W.WALLS] + [Polygon(p) for p in W.COLS])
    WALLS_ONLY = unary_union([Polygon(w["pts"]) for w in W.WALLS])          # τοιχοποιίες (όχι σκυρόδεμα) – κάθοδοι σωλήνων
    TALL = unary_union([_box(r) for _, r in A.TALL]) if A.TALL else Polygon()
    ZONES = {z["id"]: dict(z, geom=unary_union([_box(r) for r in z["rects"]])) for z in A.ZONES}
    SHOWERS = [_box(b["shower"]) for b in W.BATHS if b.get("shower")]
    return model


def zone_at(x, y):
    p = Point(x, y)
    hits = [z for z in ZONES.values() if z["geom"].buffer(1e-6).contains(p)]
    # προτεραιότητα στις μικρές ζώνες (κουτί ντουλάπας, σανίδα δοκού, κεφαλάρι)
    return sorted(hits, key=lambda z: z["geom"].area)[0] if hits else None


def slab_at(z, x, y):
    if hasattr(A, "SLAB_FN"):                      # κεκλιμένη πλάκα (σοφίτα: στέγη με κλίση)
        return A.SLAB_FN(x, y)
    s = A.SLABS[z["slab"]]
    for r, sl in z.get("slab_parts", []):          # τμήματα ζώνης κάτω από άλλη πλάκα (π.χ. νότιος έρκερ κουζίνας Β1: Π14)
        if r[0] <= x <= r[2] and r[1] <= y <= r[3]:
            s = min(s, A.SLABS[sl])
    for name, sec, x0, y0, x1, y1 in A.BEAMS:
        if x0 <= x <= x1 and y0 <= y <= y1:
            s = min(s, A.beam_soffit(sec))
    return s


def ceil_at(x, y, z=None):
    """Τελική οροφή στο σημείο: η στάθμη της ζώνης ή (εμφανής πλάκα) η κάτω παρειά της πλάκας εκεί."""
    z = z or zone_at(x, y)
    if z is None:
        return None
    return slab_at(z, x, y) if z.get("exposed") else z["level"]


def edge_dist(z, x, y):
    """Απόσταση από την άκρη της ζώνης ή από τοίχο (όποια μικρότερη)."""
    p = Point(x, y)
    return min(z["geom"].boundary.distance(p), WALLS.distance(p))


def lower_edges(z):
    """Ακμές της ζώνης όπου συνορεύει με χαμηλότερη ζώνη (λειτουργούν σαν «δοκός» για τους ανιχνευτές)."""
    out = []
    for o in ZONES.values():
        if o is z:
            continue
        inter = z["geom"].boundary.intersection(o["geom"].buffer(0.005))
        if inter.is_empty or inter.length <= 0.05:
            continue
        q = inter.interpolate(0.5, normalized=True)
        if ceil_at(q.x, q.y, o) >= ceil_at(q.x, q.y, z) - 1e-6:
            continue
        out.append((o, inter))
    return out


def L(v):
    return ("%+.2f" % v).replace(".", ",")


def run():
    rows = []

    def add(code, grp, item, crit, val, st):
        rows.append((code, grp, item, crit, val, st))

    # ------------------------------------------------ 1. στάθμες ↔ δοκοί (προδ. 5)
    n = 0
    for z in ZONES.values():
        for name, sec, x0, y0, x1, y1 in A.BEAMS:
            inter = z["geom"].intersection(box(x0, y0, x1, y1))
            if inter.area < 1e-4:
                continue
            n += 1
            sof = A.beam_soffit(sec)
            if sof > z["level"] + 1e-6:
                st, v = "OK", "κρυμμένη %d cm" % round((sof - z["level"]) * 100)
            elif abs(sof - z["level"]) < 1e-6:
                st, v = "OK", "περασιά"
            else:
                st, v = "ΑΠΟΚΛΙΣΗ", "δοκός %d cm κάτω από την οροφή" % round((z["level"] - sof) * 100)
            add("ΣΤ%02d" % n, "Στάθμες–δοκοί", "%s %s ↔ %s %s (Κ.Π. %+.2f)" % (z["id"], z["room"], name, sec, sof),
                "οροφή ≤ κάτω παρειά δοκού", "οροφή %+.2f · %s" % (z["level"], v), st)
    for z in A.ZONES:
        if z.get("exposed"):
            add("ΣΤ-%s" % z["id"], "Στάθμες–δοκοί", "%s %s – εμφανής πλάκα %s" % (z["id"], z["room"], z.get("tag_txt", L(z["level"]))),
                "οροφή χωρίς δοκούς κάτω από την πλάκα", z.get("exposed_txt", "ανεστραμμένες δοκοί – επίπεδη κάτω παρειά"), "OK")

    # ------------------------------------------------ 2. κλιματισμός (προδ. 1)
    for u in A.UNITS:
        if u.get("concealed"):          # κρυφή μονάδα σε ντουλάπα / τοίχο (σοφίτα)
            cc = u["concealed"]
            avail = cc["slab"] - cc["top"]
            need = u["hmax"] + A.HANG + cc.get("board", 0.02)
            marg = avail - need
            st = "OK" if marg > 0.010 else ("ΟΡΙΑΚΟ" if marg >= -1e-6 else "ΑΠΟΚΛΙΣΗ")
            add("ΚΛ-%s" % u["id"], "Κλιματισμός", "%s %s – %s (κρυφή)" % (u["id"], u["btu"], u["room"]),
                "χώρος ≥ μονάδα ≤ %d + ανάρτηση %d + καπάκι %d mm" % (u["hmax"] * 1000, A.HANG * 1000, cc.get("board", 0.02) * 1000),
                "%s %d mm · περιθώριο %+d mm" % (cc["where"], round(avail * 1000), round(marg * 1000)), st)
            add("ΘΕ-%s" % u["id"], "Κλιματισμός", "%s – πρόσβαση συντήρησης" % u["id"], "πρόσβαση στη μονάδα / φίλτρο",
                cc["access"], "OK")
            continue
        x0, y0, x1, y1 = u["rect"]
        z = ZONES[u["zone"]]
        void = min(slab_at(z, x, y) for x in (x0, x1) for y in (y0, y1)) - z["level"]
        need = u["hmax"] + A.HANG + A.SYSTEM
        marg = void - need
        st = "OK" if marg > 0.010 else ("ΟΡΙΑΚΟ" if marg >= -1e-6 else "ΑΠΟΚΛΙΣΗ")
        add("ΚΛ-%s" % u["id"], "Κλιματισμός", "%s %s – %s" % (u["id"], u["btu"], u["room"]),
            "κενό ≥ μονάδα ≤ %d + ανάρτηση %d + σκελετός/γυψ. %d mm" % (u["hmax"] * 1000, A.HANG * 1000, A.SYSTEM * 1000),
            "κενό %d mm · περιθώριο %+d mm" % (round(void * 1000), round(marg * 1000)), st)
        # θυρίδα κάτω από τη μονάδα
        acc = [h for h in A.HATCHES if _box(h["rect"]).intersects(_box(u["rect"]))] + \
              [d for d in A.DIFFUSERS if d.get("access") and _box(d["rect"]).intersects(_box(u["rect"]))]
        add("ΘΕ-%s" % u["id"], "Κλιματισμός", "%s – πρόσβαση συντήρησης" % u["id"], "θυρίδα κάτω από τη μονάδα",
            ", ".join(a["id"] for a in acc) or "καμία", "OK" if acc else "ΑΠΟΚΛΙΣΗ")
    # split τοίχου (ιδιοκτήτης 07/11/2026: στα δωμάτια split αντί καναλάτου)
    for u in getattr(A, "SPLITS", []):
        x0, y0, x1, y1 = u["rect"]
        z = zone_at((x0 + x1) / 2, (y0 + y1) / 2)
        ceil = min(ceil_at(x, y, z) for x in (x0, x1) for y in (y0, y1))
        top, bot = u["bottom"] + u["h"], u["bottom"]
        gap = ceil - top
        st = "OK" if gap >= 0.06 - 1e-6 else ("ΟΡΙΑΚΟ" if gap >= 0.05 - 1e-6 else "ΑΠΟΚΛΙΣΗ")
        txt = "οροφή %s · μονάδα %s…%s · πάνω %d mm" % (L(ceil), L(bot), L(top), round(gap * 1000))
        crit = "απόσταση από την οροφή ≥ 50 mm"
        if u.get("door_head") is not None:
            gd = bot - u["door_head"]
            txt += " · πάνω από την πόρτα %d mm" % round(gd * 1000)
            crit += " · πάνω από την κάσα ≥ 30 mm"
            if gd < 0.03 - 1e-6:
                st = "ΑΠΟΚΛΙΣΗ"
        add("ΚΛ-%s" % u["id"], "Κλιματισμός", "%s split τοίχου %s – %s (%s)" % (u["id"], u["btu"], u["room"], u["where"]), crit, txt, st)
        sp = _box(u["rect"])
        hit = [n_ for n_, r in A.TALL if _box(r).intersects(sp.buffer(-0.001))]
        add("ΚΡ-%s" % u["id"], "Κλιματισμός", "%s – ρίψη %s" % (u["id"], u["throw_txt"]), "όχι πάνω στο προσκέφαλο · ελεύθερος τοίχος",
            "πάνω σε ντουλάπα: " + ", ".join(hit) if hit else u["throw_why"], "ΑΠΟΚΛΙΣΗ" if hit else "OK")
        add("ΨΣ-%s" % u["id"], "Κλιματισμός", "%s – ψυκτικά / συμπυκνώματα" % u["id"], "όδευση χωρίς οπή σε σκυρόδεμα · συμπυκνώματα με ροή",
            u["pipes"], "OK")
    # καναλάτη ΤΟΙΧΟΥ (σοφίτα – ιδιοκτήτης 09/11/2026: «καναλάτο όχι οροφής, τοίχου – τοίχος πλάτους 1 m με κενό 30 cm»)
    for u in getattr(A, "WALL_UNITS", []):
        vx0, vy0, vx1, vy1 = u["void"]
        (fx0, fy), (fx1, _) = u["face"]
        w_, d_ = round(vx1 - vx0, 3), round(vy1 - vy0, 3)
        ok = w_ >= u["need_w"] - 1e-6 and d_ >= u["need_d"] - 1e-6
        add("ΚΛ-%s" % u["id"], "Κλιματισμός", "%s καναλάτη τοίχου %s – %s (%s)" % (u["id"], u["btu"], u["room"], u["where"]),
            ("τοίχος ≥ %.2f · κενό ≥ %.2f (ιδιοκτήτης) · " % (u["need_w"], u["need_d"])).replace(".", ",") + u["unit"]["txt"],
            ("τοίχος %.2f · κενό %.2f" % (w_, d_)).replace(".", ","), "OK" if ok else "ΑΠΟΚΛΙΣΗ")
        sx0, sx1 = u["supply"]["x"]
        ceil = min(ceil_at(x, fy) for x in (sx0, sx1))
        gap = ceil - u["supply"]["z"][1]
        add("ΣΤ-%s" % u["id"], "Κλιματισμός", "%s προσαγωγή %s ψηλά στην παρειά" % (u["id"], u["supply"]["size"]),
            "πάνω ακμή ≥ 50 mm κάτω από την οροφή",
            "οροφή στον τοίχο %s · στόμιο %s…%s · %d mm" % (L(ceil), L(u["supply"]["z"][0]), L(u["supply"]["z"][1]), round(gap * 1000)),
            "OK" if gap >= 0.06 - 1e-6 else ("ΟΡΙΑΚΟ" if gap >= 0.05 - 1e-6 else "ΑΠΟΚΛΙΣΗ"))
        tx, ty = THROW_V[u["throw"]]
        band = box(min(sx0, sx1), fy, max(sx0, sx1), fy + 6.0) if ty > 0 else box(min(sx0, sx1), fy - 6.0, max(sx0, sx1), fy)
        hitp = u.get("pillow") and band.intersects(_box(u["pillow"]))
        add("ΚΡ-%s" % u["id"], "Κλιματισμός", "%s – ρίψη %s" % (u["id"], u["throw_txt"]), "όχι πάνω στο προσκέφαλο",
            "η ρίψη περνά πάνω από το προσκέφαλο" if hitp else u["throw_why"], "ΑΠΟΚΛΙΣΗ" if hitp else "OK")
        hx, hz = u["hatch"]["x"], u["hatch"]["z"]
        sq = abs((hx[1] - hx[0]) - (hz[1] - hz[0])) < 1e-6
        add("ΘΕ-%s" % u["id"], "Κλιματισμός", "%s – θυρίδα %s τετράγωνη στην παρειά" % (u["id"], u["hatch"]["size"]),
            "μία τετράγωνη θυρίδα στην πλευρά του ηλεκτρικού κουτιού (ιδιοκτήτης 09/11)",
            u["hatch"]["txt"] if sq else "όχι τετράγωνη", "OK" if sq else "ΑΠΟΚΛΙΣΗ")
        add("ΨΣ-%s" % u["id"], "Κλιματισμός", "%s – ψυκτικά / συμπυκνώματα" % u["id"], "όδευση χωρίς οπή σε σκυρόδεμα · συμπυκνώματα με ροή",
            u["pipes"], "OK")
    # οδεύσεις ψυκτικών στο κενό της οροφής: δέσμη ψυκτικών + συμπυκνωμάτων με μόνωση ≈ 50 mm πάνω από τον σκελετό
    beams = [box(*b[2:]) for b in A.BEAMS]
    for rt in getattr(A, "REFR_CHECK", []):
        route = LineString(rt["pts"])
        worst = 9.0
        for i in range(int(route.length / 0.05) + 1):
            pt = route.interpolate(i * 0.05)
            z = zone_at(pt.x, pt.y)
            if z is None or any(bb.buffer(0.01).contains(pt) for bb in beams):
                continue        # τοίχοι / διέλευση κάτω από δοκό: χωριστά
            worst = min(worst, slab_at(z, pt.x, pt.y) - z["level"] - A.SYSTEM)
        add(rt["id"], rt.get("grp", "Κλιματισμός"), rt["text"], "καθαρό κενό πάνω από τον σκελετό ≥ 50 mm",
            "ελάχιστο %d mm" % round(worst * 1000), "OK" if worst >= 0.06 - 1e-6 else ("ΟΡΙΑΚΟ" if worst >= 0.05 - 1e-6 else "ΑΠΟΚΛΙΣΗ"))   # ανοχή στρογγύλευσης (όπως πιο πάνω)
    for cr in getattr(A, "CROSSINGS", []):
        bsec = [b for b in A.BEAMS if b[0] == cr["beam"]][0][1]
        clear = A.beam_soffit(bsec) - ZONES[cr["zone"]]["level"] - C["board"]
        marg = clear - cr["pipe_od"]
        add(cr.get("code", "ΨΥ-ΔΟΚ"), cr.get("grp", "Κλιματισμός"),
            "Διέλευση %s %s κάτω από τη %s (%s%s)" % (cr.get("what", "ψυκτικών"), cr["unit"], cr["beam"],
                                                     cr.get("at_txt", "x ≈ %.2f" % cr.get("x", 0)), cr.get("via", "")),
            "καθαρό κάτω από τη δοκό ≥ σωλήνας %s" % cr["pipe_txt"], "καθαρό %.1f mm · περιθώριο %+.1f mm" % (clear * 1000, marg * 1000),
            "OK" if marg > 0.010 else ("ΟΡΙΑΚΟ" if marg >= 0 else "ΑΠΟΚΛΙΣΗ"))
    # συμπυκνώματα καναλάτης με ΦΥΣΙΚΗ ΡΟΗ (χωρίς αντλία): έξοδος μονάδας → διέλευση κάτω από δοκό → σημείο καθόδου (A.DRAINS)
    # σημείο ελέγχου = η ανάντη παρειά της δοκού (εκεί ο σωλήνας είναι ψηλότερα): άξονας ≤ κάτω παρειά δοκού − Ø/2·
    # στο σημείο καθόδου ο σωλήνας πατά στη γυψοσανίδα: άξονας ≥ οροφή + γυψοσανίδα + Ø/2
    for dr in getattr(A, "DRAINS", []):
        u = [u_ for u_ in A.UNITS if u_["id"] == dr["unit"]][0]
        zu = ZONES[u["zone"]]
        x0, y0, x1, y1 = u["rect"]
        z_unit = min(slab_at(zu, x, y) for x in (x0, x1) for y in (y0, y1)) - A.HANG - u["hmax"]      # κάτω πλευρά της μονάδας (κρεμασμένη ψηλά)
        route = LineString(dr["pts"])
        if dr.get("pump"):              # R26: ΜΕ ΑΝΤΛΙΑ – η αντλία ανεβάζει κολλητά στην πλάκα, από εκεί φυσική ροή ως το κατέβασμα: ο σωλήνας
            r = dr["od"] / 2            # πρέπει σε κάθε σημείο να μένει ΠΑΝΩ από τη γυψοσανίδα της ζώνης που διασχίζει (οι δοκοί: μέσα από χιτώνιο)
            z0 = slab_at(zu, x0, y0) - dr["pump"]["top_gap"] - r
            worst, where = 9.0, ""
            for i in range(int(route.length / 0.05) + 1):
                pt = route.interpolate(i * 0.05); z = zone_at(pt.x, pt.y)
                if z is None or any(bb.buffer(0.01).contains(pt) for bb in beams):
                    continue
                zp = z0 - dr["slope_min"] * (i * 0.05)
                m_ = zp - r - (z["level"] + C["board"])
                if m_ < worst: worst, where = m_, z["id"]
            add(dr["id"], "Κλιματισμός", dr["text"], "κλίση ≥ %g %% από την πλάκα ως το κατέβασμα · ο σωλήνας πάνω από τη γυψοσανίδα σε όλη τη διαδρομή" % (dr["slope_min"] * 100),
                "μήκος %s m · άξονας %s → %s · ελάχιστο κενό κάτω από τον σωλήνα %d mm (%s)" % (
                    ("%.2f" % route.length).replace(".", ","), L(z0), L(z0 - dr["slope_min"] * route.length), round(worst * 1000), where),
                "OK" if worst > 0.010 else ("ΟΡΙΑΚΟ" if worst >= -1e-9 else "ΑΠΟΚΛΙΣΗ"))
            continue
        if not dr.get("beam"):          # R21: όδευση ΧΩΡΙΣ δοκό στη διαδρομή – μονάδα → κατέβασμα μέσα στο ίδιο κενό
            r = dr["od"] / 2
            ze = zone_at(*dr["pts"][-1])
            z_drop = ze["level"] + C["board"] + r                       # στο σημείο καθόδου ο σωλήνας πατά στη γυψοσανίδα
            z_req = z_drop + dr["slope_min"] * route.length             # ελάχιστη στάθμη εξόδου της μονάδας (άξονας)
            marg = z_unit - z_req
            add(dr["id"], "Κλιματισμός", dr["text"],
                "κλίση ≥ %g %% ως την κάθοδο · έξοδος μονάδας πάνω από την απαιτούμενη στάθμη" % (dr["slope_min"] * 100),
                "μήκος %s m · έξοδος ≥ %s (κάτω πλευρά μονάδας %s) · περιθώριο %d mm"
                % (("%.2f" % route.length).replace(".", ","), L(math.ceil(z_req * 100 - 1e-6) / 100.0), L(math.floor(z_unit * 100 + 1e-6) / 100.0),
                   round(marg * 1000)), "OK" if marg > 0.010 else ("ΟΡΙΑΚΟ" if marg >= -1e-9 else "ΑΠΟΚΛΙΣΗ"))
            continue
        bname, bsec, bx0, by0, bx1, by1 = [b for b in A.BEAMS if b[0] == dr["beam"]][0]
        inter = route.intersection(box(bx0, by0, bx1, by1))
        segs = list(inter.geoms) if hasattr(inter, "geoms") else [inter]
        L1 = min(route.project(Point(q)) for g in segs for q in g.coords)
        L2 = route.length - L1
        r = dr["od"] / 2
        z_cross = A.beam_soffit(bsec) - r
        ze = zone_at(*dr["pts"][-1])
        z_drop = ze["level"] + C["board"] + r
        s2 = (z_cross - z_drop) / L2                               # διαθέσιμη κλίση από τη δοκό ως την κάθοδο
        z_req = z_drop + dr["slope_min"] * route.length            # ελάχιστη στάθμη εξόδου της μονάδας
        marg = z_unit - z_req
        ok = s2 >= dr["slope_min"] - 1e-9 and marg >= -1e-9
        st = "OK" if (s2 >= 1.5 * dr["slope_min"] and marg > 0.010) else ("ΟΡΙΑΚΟ" if ok else "ΑΠΟΚΛΙΣΗ")
        add(dr["id"], "Κλιματισμός", dr["text"],
            "κλίση ≥ %g %% ως την κάθοδο · έξοδος μονάδας πάνω από την απαιτούμενη στάθμη" % (dr["slope_min"] * 100),
            "έξοδος ≥ %s (κάτω πλευρά μονάδας %s) · κάτω από τη %s άξονας ≤ %s · ως την κάθοδο έως %s %%"
            % (L(math.ceil(z_req * 100 - 1e-6) / 100.0), L(math.floor(z_unit * 100 + 1e-6) / 100.0), bname,
               ("%+.3f" % z_cross).replace(".", ","), ("%.1f" % (s2 * 100)).replace(".", ",")), st)
    # R21 (ιδιοκτήτης 18/11/2026: «μην θεωρήσεις ότι θα περάσεις κάτω από δοκάρια»): οι οδεύσεις σωλήνων μέσα στην ψευδοροφή δεν τέμνουν δοκό
    for nb in getattr(A, "NO_BEAM", []):
        route = LineString(nb["pts"])
        hit = [b[0] for b in A.BEAMS if route.intersection(box(*b[2:]).buffer(-0.002)).length > 0.005]
        # R26: διέλευση ΜΕΣΑ από τη δοκό σε χιτώνιο (BEAM_HOLES, ηλεκτρολογικά R15) – επιτρέπεται, ΟΡΙΑΚΟ όσο εκκρεμεί η έγκριση του στατικού
        holes = [h for h in getattr(A, "BEAM_HOLES", []) if h["id"] in nb.get("holes", [])]
        thru = []
        for h in list(holes):
            bm = [b for b in A.BEAMS if b[0] == h["beam"]][0]
            seg = route.intersection(box(*bm[2:]).buffer(-0.002))
            if seg.length > 0.005 and all(abs(q[0] - h["x"]) <= h["d"] / 2 - 0.01 + 1e-9 for q in seg.coords):
                hit = [b_ for b_ in hit if b_ != h["beam"]]; thru.append("%s (%s Ø%d, x %.2f)" % (h["beam"], h["id"], round(h["d"] * 1000), h["x"]))
        # R35 (ιδιοκτήτης 15/12: οροφή ίσα με το περιμετρικό δοκάρι, χωρίς οπές): ΚΑΤΩ από τους δοκούς του nb["under"] επιτρέπεται όπου η γυψοσανίδα
        # που περνά κάτω από τη δοκό αφήνει καθαρό ≥ τη διάμετρο του σωλήνα (κ.π. δοκού − στάθμη οροφής − γυψοσανίδα)
        under = []
        for bname in [b_ for b_ in hit if b_ in nb.get("under", [])]:
            bm = [b for b in A.BEAMS if b[0] == bname][0]
            seg = route.intersection(box(*bm[2:]).buffer(-0.002))
            # R37: όπου κάτω από τη δοκό υπάρχει τοίχος γυψοσανίδας (καμία ζώνη), ο σωλήνας περνά από το επάνω μέρος του – μετρά η ζώνη-κουτί δίπλα του
            zs = [zone_at(seg.interpolate(t, normalized=True).x, seg.interpolate(t, normalized=True).y) for t in (0.0, 0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1.0)]
            lv = max([z_["level"] for z_ in zs if z_] or [9.0])
            clear = A.beam_soffit(bm[1]) - lv - C["board"]
            under.append((bname, clear, clear - nb.get("od", 0.0)))
            hit = [b_ for b_ in hit if b_ != bname]
        if under:
            bad_u = [u_ for u_ in under if u_[2] < 0]
            add(nb["id"], "Κλιματισμός", nb["text"], "κάτω από δοκό μόνο όπου χωρά ο σωλήνας (%s) – R35, χωρίς οπές" % nb.get("od_txt", ""),
                ("περνά κάτω από: " + ", ".join(hit) + " · ") * bool(hit) +
                " · ".join("κάτω από τη %s: καθαρό %.1f mm · περιθώριο %+.1f mm" % (b_, c_ * 1000, m_ * 1000) for b_, c_, m_ in under),
                "ΑΠΟΚΛΙΣΗ" if (hit or bad_u) else ("ΟΡΙΑΚΟ" if any(m_ < 0.010 for _, _, m_ in under) else "OK"))
            continue
        add(nb["id"], "Κλιματισμός", nb["text"], "καμία διέλευση ΚΑΤΩ από δοκό (ιδιοκτήτης 18/11) · μέσα από δοκό μόνο σε χιτώνιο (R26)",
            ("περνά κάτω από: " + ", ".join(hit)) if hit else ("μήκος %s m · " % ("%.2f" % route.length).replace(".", ",") +
            ("ΜΕΣΑ από τη %s – %s" % (", ".join(thru), "εγκεκριμένο από τον στατικό" if getattr(A, "HOLES_APPROVED", False) else "εκκρεμεί έγκριση στατικού")
             if thru else "καμία δοκός στη διαδρομή")),
            "ΑΠΟΚΛΙΣΗ" if hit else ("ΟΡΙΑΚΟ" if thru and not getattr(A, "HOLES_APPROVED", False) else "OK"))
    # οδεύσεις μέσα στο γέμισμα δαπέδου: όχι μέσα από σκυρόδεμα · χωρούν στο ωφέλιμο γέμισμα (γέμισμα − επικάλυψη) · συμπυκνώματα: Ø + κλίση × μήκος
    conc = unary_union([Polygon(p) for p in W.COLS] + [Polygon(p) for p in getattr(W, "COLS2", [])])
    for fr in getattr(A, "FLOOR_RUNS", []):
        route = LineString(fr["pts"])
        usable = fr["fill"] - fr["cover"]
        need = fr["od"] + (fr["slope"] * route.length if fr["kind"] == "cond" else 0)
        marg = usable - need
        probs = []
        if route.intersection(conc.buffer(-0.002)).length > 0.005:
            probs.append("περνά μέσα από σκυρόδεμα")
        if marg < -1e-9:
            probs.append("δεν χωρά στο γέμισμα")
        if fr["kind"] == "cond":
            val = "%s m × %g %% + %s = %s cm ≤ %d cm ωφέλιμα · ροή στο τέλος %s" % (
                ("%.2f" % route.length).replace(".", ","), fr["slope"] * 100, fr["pipe_txt"], ("%.1f" % (need * 100)).replace(".", ","),
                round(usable * 100), ("%+.3f" % -(fr["cover"] + need)).replace(".", ","))
        else:
            val = "%s m · %s ≤ %d cm ωφέλιμα · χωρίς ενώσεις, σε σπιράλ" % (("%.2f" % route.length).replace(".", ","), fr["pipe_txt"], round(usable * 100))
        add(fr["id"], "Κλιματισμός", fr["text"], "όχι μέσα από σκυρόδεμα · χωρά στο γέμισμα %d cm (επικάλυψη ≥ %d cm)" % (round(fr["fill"] * 100), round(fr["cover"] * 100)),
            "; ".join(probs) if probs else val, "ΑΠΟΚΛΙΣΗ" if probs else ("OK" if marg > 0.010 - 1e-9 else "ΟΡΙΑΚΟ"))
    # κατακόρυφα κατεβάσματα: μέσα σε κανάλι γυψοσανίδας μέσα στον χώρο (όχι κάτω από δοκό / σε σκυρόδεμα / πάνω σε τοίχο) ή μέσα σε ντουλάπα έως οροφή
    for dp in getattr(A, "DROPS", []):
        p = Point(*dp["at"])
        probs, info = [], []
        if dp.get("box"):
            g = _box(dp["box"])
            if not g.buffer(1e-6).contains(p): probs.append("ο σωλήνας εκτός καναλιού")
            if g.intersection(conc).area > 1e-5: probs.append("πάνω σε σκυρόδεμα")
            if g.intersection(WALLS_ONLY).area > 1e-5: probs.append("πάνω σε τοίχο")
            under = [b[0] for b in A.BEAMS if g.intersection(box(*b[2:])).area > 1e-5]
            if under: probs.append("κάτω από " + ", ".join(under))
            info.append("κανάλι %d × %s cm" % (round((dp["box"][2] - dp["box"][0]) * 100), ("%.1f" % ((dp["box"][3] - dp["box"][1]) * 100)).replace(".", ",")))
            if dp.get("door"):
                d = LineString(dp["door"]).distance(g)
                info.append("ανοιχτό φύλλο πόρτας %s cm" % ("%.1f" % (d * 100)).replace(".", ","))
                if d < 0.05 - 1e-9: probs.append("εμποδίζει το φύλλο της πόρτας")
        if dp.get("tall"):
            if not (A.TALL and TALL.buffer(1e-6).contains(p)): probs.append("εκτός ντουλάπας")
            info.append("μέσα σε ντουλάπα έως οροφή")
        if dp.get("chan"):          # R23: μέσα στο ΚΑΝΑΛΙ του ενιαίου τοίχου της πόρτας εισόδου (Τ6Β: ζώνη του σκελετού CW 50 αμέσως μετά τα δύο φύλλα
                                    # της παρειάς του διαμερίσματος – W.CHAN_X) – δίπλα στη δοκό, όχι κάτω της. (R22: επένδυση Τ3Α – καταργήθηκε)
            lin = [w_ for w_ in W.WALLS if w_["type"] == dp["chan"] and Polygon(w_["pts"]).buffer(1e-6).contains(p)]
            cav = W.TYPES[dp["chan"]]["chan"]
            if not lin:
                probs.append("εκτός τοίχου %s" % dp["chan"])
            else:
                cx0, cx1 = W.CHAN_X
                if not (cx0 - 1e-6 <= p.x <= cx1 + 1e-6):
                    probs.append("εκτός του καναλιού του τοίχου (x %.3f–%.3f)" % (cx0, cx1))
                info.append("μέσα στο κανάλι του τοίχου %s" % lin[0]["id"].replace("T", "Τ").replace("B", "Β"))
            if dp.get("od"):
                if dp["od"] > cav + 1e-9: probs.append("ο σωλήνας δεν χωρά στο κενό %d mm" % round(cav * 1000))
                info.append("κενό %d mm ≥ Ø %d" % (round(cav * 1000), round(dp["od"] * 1000)))
            if conc.buffer(-0.002).contains(p): probs.append("σε σκυρόδεμα")
            under = [b[0] for b in A.BEAMS if box(*b[2:]).buffer(-0.002).contains(p)]
            if under: probs.append("κάτω από " + ", ".join(under))
            else: info.append("δίπλα στη δοκό, όχι κάτω της")
        if dp.get("lining"):        # R31 (11/12/2026): μέσα στο ΚΕΝΟ επένδυσης γυψοσανίδας σε σκελετό (Τ3 / Τ3Μ) – πίσω από τα φύλλα, ΜΠΡΟΣΤΑ από το σκυρόδεμα / το τούβλο:
                                    # κενό = πάχος της επένδυσης όπως είναι σχεδιασμένη − φύλλα· όχι κάτω από δοκό (η επένδυση περνά μπροστά από την κολόνα ως την πλάκα)
            lin = [w_ for w_ in W.WALLS if w_["type"] == dp["lining"] and Polygon(w_["pts"]).buffer(1e-6).contains(p)]
            if not lin:
                probs.append("εκτός επένδυσης %s" % dp["lining"].replace("T", "Τ").replace("M", "Μ"))
            else:
                bx = Polygon(lin[0]["pts"]).bounds
                thick = min(bx[2] - bx[0], bx[3] - bx[1])
                cav = thick - 0.0125 * W.TYPES[dp["lining"]]["layers"].count("gyp")
                info.append("μέσα στο κενό της επένδυσης %s" % lin[0]["id"].replace("T", "Τ").replace("M", "Μ"))
                if dp.get("od"):
                    if dp["od"] > cav + 1e-9: probs.append("ο σωλήνας δεν χωρά στο κενό %d mm" % round(cav * 1000))
                    info.append("κενό %s mm ≥ Ø %d" % (("%.1f" % (cav * 1000)).replace(".", ","), round(dp["od"] * 1000)))
            if conc.buffer(-0.002).contains(p): probs.append("σε σκυρόδεμα")
            under = [b[0] for b in A.BEAMS if box(*b[2:]).buffer(-0.002).contains(p)]
            if under: probs.append("κάτω από " + ", ".join(under))
            else: info.append("μπροστά από την κολόνα, όχι κάτω από δοκό")
        if dp.get("wall"):
            if not WALLS_ONLY.buffer(1e-6).contains(p): probs.append("εκτός τοιχοποιίας")
            if conc.buffer(-0.002).contains(p): probs.append("σε σκυρόδεμα")
            under = [b[0] for b in A.BEAMS if box(*b[2:]).buffer(-0.002).contains(p)]
            if under: probs.append("κάτω από " + ", ".join(under))
            info.append("μέσα σε γυψότοιχο")
        add("ΚΑΤ-%s" % dp["id"], "Κλιματισμός", dp["text"], "κατέβασμα μέσα σε κανάλι τοίχου / ντουλάπα – όχι κάτω από δοκό, όχι σε σκυρόδεμα · ο σωλήνας χωρά",
            "; ".join(probs) if probs else " · ".join(info), "ΑΠΟΚΛΙΣΗ" if probs else "OK")
    # καναλάτο σε κάθε δωμάτιο
    for code, room, unit, st in A.ROOM_UNITS:
        add("ΚΔ-%s" % code, "Κλιματισμός", room, "μία καναλάτη ανά δωμάτιο", unit, st)
    # στόμια
    for d in A.DIFFUSERS:
        if d["kind"] == "slot":
            zid = d.get("zone") or [u["zone"] for u in A.UNITS if u["id"] == d["unit"]][0]
            z = ZONES[zid]
            inside = z["geom"].buffer(1e-6).contains(_box(d["rect"]))
            add("ΣΤ-%s" % d["id"], "Κλιματισμός", "%s %s" % (d["id"], d["size"]), d.get("crit", "γραμμικό slot μέσα στη χαμήλωση"),
                "μέσα" if inside else "ΕΚΤΟΣ", "OK" if inside else "ΑΠΟΚΛΙΣΗ")
        elif d["kind"] == "wall":
            add("ΣΤ-%s" % d["id"], "Κλιματισμός", "%s %s" % (d["id"], d["size"]), "προσαγωγή από γραμμικό slot",
                d.get("check_txt", "γραμμικό στόμιο μετώπης / τοίχου"), d.get("status", "ΕΓΚΕΚΡ."))
        elif d["kind"] == "front":
            # R23 (ιδιοκτήτης 18/11/2026: «τα slot να μην φυσάνε προς τα κάτω αλλά προς τα μπρος»): γραμμικό slot στη ΜΕΤΩΠΗ της χαμήλωσης (το κατακόρυφο
            # σκαλοπάτι της οροφής), ρίψη οριζόντια. Έλεγχος: είναι πάνω στην ακμή της ζώνης της μονάδας, μπροστά του η οροφή είναι ΨΗΛΟΤΕΡΗ σε όλο το
            # μήκος του, το ύψος του χωρά στη μετώπη με περιθώριο πάνω – κάτω, και πίσω του υπάρχει το plenum.
            zid = d.get("zone") or [u["zone"] for u in A.UNITS if u["id"] == d["unit"]][0]
            z = ZONES[zid]
            x0, y0, x1, y1 = d["rect"]
            tx, ty = THROW_V[d["throw"]]
            if tx:      # μετώπη Β–Ν (ρίψη Α / Δ)
                fx = x0 if tx < 0 else x1
                front = [(fx + tx * 0.05, y0 + k * (y1 - y0)) for k in (0.02, 0.5, 0.98)]
            else:       # μετώπη Α–Δ (ρίψη Β / Ν)
                fy = y0 if ty < 0 else y1
                front = [(x0 + k * (x1 - x0), fy + ty * 0.05) for k in (0.02, 0.5, 0.98)]
            cv = next((c_ for c_ in getattr(A, "COVES", []) if c_["id"] == d.get("cove")), None)
            if cv:      # R33: το slot στο ΒΑΘΟΣ σκοτίας – η «ακμή» είναι η όψη του κούτελου (cv["at"]), το slot cv["d"] πίσω της
                if cv["axis"] == "x":
                    front = [(cv["at"] - cv["into"] * 0.05, q[1]) for q in front]
                else:
                    front = [(q[0], cv["at"] - cv["into"] * 0.05) for q in front]
            zf = [zone_at(*q) for q in front]
            m = C.get("front_edge", 0.03)
            probs = []
            if not z["geom"].buffer(1e-6).contains(_box(d["rect"])):
                probs.append("εκτός της χαμήλωσης")
            if any(q is None or q["id"] == zid for q in zf):
                probs.append("όχι πάνω στην ακμή της χαμήλωσης")
                hi = z["level"]
            else:
                hi = min(q["level"] for q in zf)
            face = hi - z["level"]
            lo_m, hi_m = d["z"][0] - z["level"], hi - d["z"][1]
            if cv:      # μέσα στη σκοτία: κάτω άκρο ≥ κορυφή του κούτελου, πάνω άκρο ≤ ψηλή οροφή (περιθώριο 1 cm για το πλαίσιο)· πίσω από την όψη ακριβώς cv["d"]
                m = C.get("cove_edge", 0.01)
                lo_m, hi_m = d["z"][0] - (hi - cv["h"]), hi - d["z"][1]
                back = (x0 if cv["axis"] == "x" else y0) - cv["at"]
                if abs(back * cv["into"] - cv["d"]) > 0.005:
                    probs.append("όχι στο βάθος της σκοτίας (%.2f)" % back)
                a_, b_ = (y0, y1) if cv["axis"] == "x" else (x0, x1)
                if a_ < cv["span"][0] - 1e-6 or b_ > cv["span"][1] + 1e-6:
                    probs.append("έξω από το μήκος της σκοτίας")
            if not probs and (lo_m < m - 1e-6 or hi_m < m - 1e-6):
                probs.append("δεν χωρά στη μετώπη" if not cv else "δεν χωρά στη σχισμή της σκοτίας")
            if not any(_box(r).distance(_box(d["rect"])) < 0.03 for n_, r in A.DUCTS):
                probs.append("χωρίς plenum πίσω του")
            if cv:
                add("ΣΤ-%s" % d["id"], "Κλιματισμός", "%s %s" % (d["id"], d["size"]),
                    "γραμμικό slot στο ΒΑΘΟΣ της σκοτίας του κούτελου (ιδιοκτήτης 12/12) – φυσά μπροστά μέσα από τη σχισμή · περιθώριο ≥ %d mm" % round(m * 1000),
                    "; ".join(probs) if probs else "κούτελο %d cm (%s → %s) + σχισμή %d cm ως %s · slot %s…%s, %d cm πίσω από την όψη · plenum πίσω του"
                    % (round((face - cv["h"]) * 100), L(z["level"]), L(hi - cv["h"]), round(cv["h"] * 100), L(hi), L(d["z"][0]), L(d["z"][1]), round(cv["d"] * 100)),
                    "ΑΠΟΚΛΙΣΗ" if probs else "OK")
                continue
            add("ΣΤ-%s" % d["id"], "Κλιματισμός", "%s %s" % (d["id"], d["size"]),
                "γραμμικό slot στη ΜΕΤΩΠΗ της χαμήλωσης – φυσά μπροστά, όχι κάτω (ιδιοκτήτης 18/11) · περιθώριο ≥ %d mm πάνω – κάτω" % round(m * 1000),
                "; ".join(probs) if probs else "μετώπη %d cm (%s → %s) · slot %s…%s · %d mm κάτω, %d mm πάνω · plenum πίσω του"
                % (round(face * 100), L(z["level"]), L(hi), L(d["z"][0]), L(d["z"][1]), round(lo_m * 1000), round(hi_m * 1000)),
                "ΑΠΟΚΛΙΣΗ" if probs else "OK")

    # ------------------------------------------------ 2β. σκοτίες (R33 – ιδιοκτήτης 12/12/2026: «κρυφό στο κούτελο του aircon και εκεί μέσα το slot»)
    for cv in getattr(A, "COVES", []):
        zlo, zhi = ZONES[cv["lo"]], ZONES[cv["hi"]]
        probs = []
        step = zhi["level"] - zlo["level"]
        fascia = step - cv["h"]
        if fascia < 0.06 - 1e-6:
            probs.append("κούτελο %d cm < 6" % round(fascia * 100))
        for k in range(9):
            t = cv["span"][0] + (k + 0.5) * (cv["span"][1] - cv["span"][0]) / 9
            p_lo = (cv["at"] + cv["into"] * 0.05, t) if cv["axis"] == "x" else (t, cv["at"] + cv["into"] * 0.05)
            p_hi = (cv["at"] - cv["into"] * 0.05, t) if cv["axis"] == "x" else (t, cv["at"] - cv["into"] * 0.05)
            a_, b_ = zone_at(*p_lo), zone_at(*p_hi)
            if a_ is None or b_ is None or a_["id"] != cv["lo"] or b_["id"] != cv["hi"]:
                probs.append("όχι πάνω στην ακμή %s / %s σε όλο το μήκος" % (cv["lo"], cv["hi"]))
                break
        c0, c1 = sorted((cv["at"], cv["at"] + cv["into"] * cv["d"]))
        g = box(c0, cv["span"][0], c1, cv["span"][1]) if cv["axis"] == "x" else box(cv["span"][0], c0, cv["span"][1], c1)
        for n2, r2 in [(u["id"], u["rect"]) for u in A.UNITS] + [(n_, r_) for n_, r_ in A.DUCTS]:
            if g.intersection(_box(r2)).area > 1e-5:
                probs.append("μέσα στη σκοτία: " + n2)
        if cv.get("led") and not any(l_[0] == cv["led"] for l_ in A.LED):
            probs.append("χωρίς ταινία LED")
        if not any(d.get("cove") == cv["id"] for d in A.DIFFUSERS):
            probs.append("χωρίς slot μέσα της")
        add("ΣΚ-%s" % cv["id"], "Σκοτίες", "%s σκοτία στο κούτελο %s → %s, μήκος %s m" % (cv["id"], cv["lo"], cv["hi"],
                                                                                 ("%.2f" % (cv["span"][1] - cv["span"][0])).replace(".", ",")),
            "πάνω στην ακμή της χαμήλωσης · κούτελο ≥ 6 cm · ελεύθερη από μονάδα / plenum · ταινία LED + slot μέσα της",
            "; ".join(probs) if probs else "κούτελο %d cm (%s → %s) · σχισμή %d cm × βάθος %d cm · %s στον πάτο · slot στο βάθος"
            % (round(fascia * 100), L(zlo["level"]), L(zhi["level"] - cv["h"]), round(cv["h"] * 100), round(cv["d"] * 100), cv.get("led", "LED")),
            "ΑΠΟΚΛΙΣΗ" if probs else "OK")

    # ------------------------------------------------ 3. spots (προδ. 3, 5)
    obstacles = [(h["id"], _box(h["rect"]), C["spot_hatch"]) for h in A.HATCHES] + \
                [(c_["id"], _box(c_["rect"]), C["spot_edge"]) for c_ in A.CURTAINS] + \
                [(n_, _box(r), C["spot_tall"]) for n_, r in A.TALL] + \
                [(d["id"], _box(d["rect"]), C["spot_hatch"]) for d in A.DIFFUSERS if d["kind"] in ("slot", "ret")] + \
                [(u["id"], _box(u["rect"]), C["spot_hatch"]) for u in getattr(A, "SPLITS", [])]
    obstacles += [(rh["id"], _box(rh["rect"]), C["spot_hatch"]) for rh in getattr(A, "ROOF_HATCH", [])]
    void_occ = [(u["id"], _box(u["rect"])) for u in A.UNITS if not u.get("concealed")] + [(n_, _box(r)) for n_, r in A.DUCTS] + \
               [("επιστρ. " + n_, _box(r)) for n_, r in A.RETURN_BOX]
    for sid, kind, x, y, circ in A.SPOTS:
        p = Point(x, y)
        z = zone_at(x, y)
        probs = []
        if z is None:
            probs.append("εκτός ζώνης")
        else:
            if z.get("box") and not z.get("lights"):
                probs.append("πάνω σε κουτί ντουλάπας")
            if not z.get("exposed"):
                void = slab_at(z, x, y) - z["level"] - C["board"]
                if void < C["void_spot"] - 1e-6:
                    probs.append("κενό %d mm < %d" % (void * 1000, C["void_spot"] * 1000))
            e = edge_dist(z, x, y)
            if e < C["spot_edge"] - 1e-6:
                probs.append("%.2f από άκρη/τοίχο" % e)
            for name, sec, bx0, by0, bx1, by1 in A.BEAMS:
                bb = box(bx0, by0, bx1, by1)
                if A.beam_soffit(sec) > z["level"] and z["geom"].intersects(bb) and 0 < bb.distance(p) < C["spot_beam"]:
                    probs.append("%.2f από %s" % (bb.distance(p), name))
        if A.TALL and TALL.buffer(-1e-6).contains(p):
            probs.append("πάνω από ντουλάπα έως οροφή")
        _rh = {rh["id"] for rh in getattr(A, "ROOF_HATCH", [])}
        for oid, g, lim in obstacles:
            if z and z.get("lights") and oid in _rh:      # ψευδοδοκός με φωτιστικά που πλαισιώνει άνοιγμα πλάκας (Δ΄): η ακμή του είναι η ακμή του ανοίγματος
                continue
            if g.distance(p) < lim:
                probs.append("%.2f από %s" % (g.distance(p), oid))
        for oid, g in void_occ:
            if g.distance(p) < A.SPOT_R + 0.03:
                probs.append("κάτω από %s" % oid)
        if z and z.get("exposed"):
            void_txt = "κουτί σκυροδέματος στον ξυλότυπο · άκρη %.2f" % edge_dist(z, x, y)
        elif z:
            void_txt = "κενό %d mm · άκρη %.2f" % (round((slab_at(z, x, y) - z["level"] - C["board"]) * 1000), edge_dist(z, x, y))
        else:
            void_txt = "—"
        add("SP-%s" % sid, "Φωτισμός", "%s %s (%.3f · %.3f) – %s" % (sid, {"s": "spot", "s44": "spot IP44", "s65": "spot IP65", "t": "ΔΙΠΛΟ spot 2 × 36°"}[kind], x, y,
                                                                    z["room"] if z else "?"),
            "κενό ≥ 85 · άκρη ≥ 0,12 · θυρίδα/στόμιο ≥ 0,15 · όχι κάτω από μονάδα/αεραγωγό",
            "; ".join(probs) if probs else void_txt, "ΑΠΟΚΛΙΣΗ" if probs else "OK")
    for code, item, crit, val, st in getattr(A, "LIGHT_ROWS", []):
        add(code, "Φωτισμός", item, crit, val, st)
    # ράγες φωτισμού (εμφανής πλάκα χωρίς κουτιά – σοφίτα)
    for t in getattr(A, "TRACKS", []):
        ln = LineString([t["a"], t["b"]])
        probs = []
        stub = t.get("stub")
        if stub:                                    # R03 σοφίτα: τροφοδοσία από αναμονή στην πλάκα (ιδιοκτήτης 09/11)
            for end in (t["a"], t["b"]):
                if WALLS.distance(Point(*end)) < 0.10:
                    probs.append("άκρο %.2f από τοίχο" % WALLS.distance(Point(*end)))
        else:
            fa = WALLS.distance(Point(*t["a"]))
            if fa > (0.45 if t.get("lintel") else 0.03):
                probs.append("τροφοδοσία %.2f από τοίχο" % fa)
            far = Point(*t["b"])
            if WALLS.distance(far) < 0.10:
                probs.append("άκρο %.2f από τοίχο" % WALLS.distance(far))
        if A.TALL and TALL.distance(ln) < C["spot_tall"] - 1e-6:
            probs.append("%.2f από ντουλάπα" % TALL.distance(ln))
        for u in getattr(A, "SPLITS", []):
            if _box(u["rect"]).distance(ln) < 0.30:
                probs.append("%.2f από %s" % (_box(u["rect"]).distance(ln), u["id"]))
        for uid, g in wall_unit_supplies():
            if g.distance(ln) < 0.30:
                probs.append("%.2f από το στόμιο %s" % (g.distance(ln), uid))
        dsh = min((g.distance(ln) for g in SHOWERS), default=9)
        if dsh < 0.60 - 1e-6:
            probs.append("%.2f από το ντους (ζώνη 2 < 0,60)" % dsh)
        ha, hb = ceil_at(*t["a"]), ceil_at(*t["b"])
        if ha is None or hb is None:
            probs.append("εκτός ζώνης")
        elif abs(ha - hb) > 0.005:
            probs.append("όχι οριζόντια (%s → %s)" % (L(ha), L(hb)))
        txt = "μήκος %.2f · οροφή %s · κεφαλές ≈ %s · %d τεμ.%s%s" % (
            ln.length, L(ha) if ha else "?", L(ha - t.get("drop", 0.12)) if ha else "?", t["n"],
            (" · αναμονή %s στην πλάκα" % stub) if stub else (" · από υπέρθυρο" if t.get("lintel") else ""),
            (" · ντους %.2f" % dsh) if dsh < 3 else "") if not probs else "; ".join(probs)
        crit = ("τροφοδοσία από αναμονή στην πλάκα · άκρα ≥ 0,10 από τοίχο · οριζόντια · ≥ 0,20 από ντουλάπα · εκτός ζωνών ντους"
                if stub else "τροφοδοσία από τοίχο · οριζόντια (ισοϋψής) · ≥ 0,20 από ντουλάπα · ≥ 0,30 από split")
        add("ΡΓ-%s" % t["id"], "Φωτισμός", "%s ράγα – %s" % (t["id"], t["room"]), crit, txt, "ΑΠΟΚΛΙΣΗ" if probs else "OK")
    for wid, kind, x, y, circ, txt_ in getattr(A, "WALL_LIGHTS", []):
        p = Point(x, y)
        inshower = any(g.buffer(0.02).contains(p) for g in SHOWERS)
        ok = (not inshower) or kind == "w65"
        add("ΑΠ-%s" % wid, "Φωτισμός", "%s απλίκα %s – %s" % (wid, {"w": "τοίχου", "w44": "IP44", "w65": "IP65"}[kind], txt_),
            "στον τοίχο · IP65 μέσα στο ντους", "μέσα στο ντους" if inshower else "τοίχος %.2f" % WALLS.distance(p),
            "OK" if ok and WALLS.distance(p) < 0.05 else "ΑΠΟΚΛΙΣΗ")
    # εξωτερικά φωτιστικά οροφής (R32 Β1): μέσα στην κάτοψη εξώστη, ≥ 0,15 από τοίχο / στηθαίο
    if getattr(A, "EXT_LIGHTS", None):
        from shapely.geometry import Polygon as _Poly
        from shapely.ops import unary_union as _uu
        _fl = _uu([_Poly(f) for f in getattr(A, "EXT_FLOORS", None) or getattr(W, "FLOORS", [])])
        for eid, x, y, circ, txt_ in A.EXT_LIGHTS:
            p = Point(x, y)
            inside = _fl.buffer(0.01).contains(p)
            dw = min(WALLS.distance(p), _fl.exterior.distance(p) if hasattr(_fl, "exterior") else min(g.exterior.distance(p) for g in _fl.geoms))
            add("ΕΞ-%s" % eid, "Φωτισμός", "%s φωτιστικό οροφής εξώστη – %s" % (eid, txt_), "μέσα στον εξώστη · ≥ 0,15 από τοίχο / άκρη πλάκας",
                ("άκρη / τοίχος %.2f" % dw) if inside else "εκτός εξώστη", "OK" if inside and dw >= 0.15 - 1e-6 else "ΑΠΟΚΛΙΣΗ")
    TV = {"Ν": (0, 1), "Β": (0, -1), "Α": (1, 0), "Δ": (-1, 0)}
    slots = [(d["id"], _box(d["rect"]), d["throw"]) for d in A.DIFFUSERS if d["kind"] in ("slot", "wall", "front")] + \
            [(u["id"], _box(u["rect"]), u["throw"]) for u in getattr(A, "SPLITS", [])]
    for pid, x, y, circ, txt_ in A.PENDANTS:
        over = getattr(A, "PENDANT_OVER", {}).get(pid)
        if over is None:
            continue
        p = Point(x, y)
        # μόνο στόμια που ρίχνουν ΠΡΟΣ το κρεμαστό (όχι όταν το κρεμαστό είναι πίσω από το στόμιο)
        front = [(g.distance(p), n_) for n_, g, th in slots
                 if (x - g.centroid.x) * TV[th][0] + (y - g.centroid.y) * TV[th][1] > 0
                 and not LineString([g.centroid.coords[0], (x, y)]).intersects(WALLS.buffer(-0.01))]
        ds, ns = min(front) if front else (9, "—")
        cx, cy = (over[1] + over[3]) / 2, (over[2] + over[4]) / 2
        off = math.hypot(x - cx, y - cy)
        probs = []
        if off > 0.05:
            probs.append("%.2f από το κέντρο" % off)
        if ds < 0.50:
            probs.append("%.2f από %s" % (ds, ns))
        add("ΚΜΣ-%s" % pid, "Φωτισμός", "%s κρεμαστό – %s" % (pid, over[0]), "στο κέντρο του επίπλου · ≥ 0,50 από στόμιο προσαγωγής",
            "; ".join(probs) if probs else "κέντρο (%.2f · %.2f) · %s" % (cx, cy, ("%s %.2f" % (ns, ds)) if front else
                                                                             "κανένα στόμιο δεν ρίχνει προς αυτό"),
            "ΑΠΟΚΛΙΣΗ" if probs else "OK")
    # IP σε λουτρά
    for sid, kind, x, y, circ in A.SPOTS:
        for g in SHOWERS:
            if g.contains(Point(x, y)) and kind != "s65":
                add("IP-%s" % sid, "Φωτισμός", sid, "IP65 πάνω από ντους", kind, "ΑΠΟΚΛΙΣΗ")

    # ------------------------------------------------ 4. πυρανίχνευση (προδ. 4)
    lights = [(s[0], Point(s[2], s[3])) for s in A.SPOTS] + [(p_[0], Point(p_[1], p_[2])) for p_ in A.PENDANTS] + \
             [(t["id"], LineString([t["a"], t["b"]])) for t in getattr(A, "TRACKS", [])]
    supplies = [(d["id"], _box(d["rect"])) for d in A.DIFFUSERS if d["kind"] in ("slot", "wall", "front")] + \
               [(u["id"], _box(u["rect"])) for u in getattr(A, "SPLITS", [])] + wall_unit_supplies()
    for did, kind, x, y, room in A.DETECTORS:
        p = Point(x, y)
        z = zone_at(x, y)
        dw = min(WALLS.distance(p), TALL.distance(p)) if A.TALL else WALLS.distance(p)
        if z:
            for o, inter in lower_edges(z):
                dw = min(dw, inter.distance(p))
        lim_w = C["det_wall"]
        note = ""
        if z and z.get("corridor"):           # διάδρομος < 1,00: ανιχνευτής στον άξονα (κανόνας στενών διαδρόμων)
            lim_w = min(lim_w, z["corridor"] / 2 - 0.005)
            note = " (διάδρομος %s – άξονας)" % ("%.2f" % z["corridor"]).replace(".", ",")
        dl, nl = min((g.distance(p), n_) for n_, g in lights) if lights else (9, "—")
        ds, ns = min((g.distance(p), n_) for n_, g in supplies) if supplies else (9, "—")
        st = "OK"
        for v, lim in ((dw, lim_w), (dl, C["det_light"]), (ds, C["det_supply"])):
            if v < lim - 0.005:
                st = "ΑΠΟΚΛΙΣΗ"
            elif v < lim + 0.01 and st == "OK":
                st = "ΟΡΙΑΚΟ" if v < lim - 1e-6 else st
        # R38 (ιδιοκτήτης 18/12: «την πυρανίχνευση μην τη βάζεις στο κέντρο του σαλονιού – δωματίου, να μην πολυφαίνεται»): στους κύριους χώρους κοντά σε τοίχο
        _zr = (z or {}).get("room", "") if z else ""
        if kind == "smoke" and any(k_ in (_zr + " " + room).upper() for k_ in ("ΚΑΘΙΣΤΙΚΟ", "ΥΠΝΟΔΩΜΑΤΙΟ", "ΥΠΝΟΔΩΜΆΤΙΟ")) and "ΣΚΑΛΑ" not in room.upper():
            add("ΠΥ-%s-ΚΕΝ" % did, "Πυρανίχνευση", "%s όχι στο κέντρο του χώρου" % did, "κοντά σε τοίχο: ≤ 0,80 m από τοίχο / ντουλάπα / ακμή οροφής",
                "απόσταση %.2f" % dw, "OK" if dw <= 0.80 + 1e-6 else "ΑΠΟΚΛΙΣΗ")
        add("ΠΥ-%s" % did, "Πυρανίχνευση", "%s %s (%.2f · %.2f) – %s" % (did, "καπνού" if kind == "smoke" else "θερμοδιαφορικός", x, y, room),
            "τοίχος/δοκός ≥ 0,50 · φωτιστικό ≥ 0,50 · προσαγωγή ≥ 1,00",
            "τοίχος %.2f%s · %s %.2f · %s %.2f" % (dw, note, nl, dl, ns, ds), st)
    have = {zone_at(d[2], d[3])["room"] for d in A.DETECTORS if zone_at(d[2], d[3])}
    miss = set(A.DET_ROOMS) - have
    add("ΠΥ-ΧΩΡ", "Πυρανίχνευση", "Κάλυψη χώρων", "ανιχνευτής σε κάθε κύριο χώρο / διάδρομο (λουτρά: όχι καπνού – υδρατμοί)",
        "λείπει: " + ", ".join(sorted(miss)) if miss else A.DET_ROOMS_TXT, "ΑΠΟΚΛΙΣΗ" if miss else "OK")

    # ------------------------------------------------ 5. θυρίδες
    for h in A.HATCHES:
        g = _box(h["rect"])
        probs = []
        if g.intersects(WALLS.buffer(-0.001)):
            probs.append("πάνω σε τοίχο")
        if A.TALL and g.intersects(TALL.buffer(-0.001)):
            probs.append("πάνω από ντουλάπα")
        for s in SHOWERS:
            if g.intersects(s.buffer(-0.001)):
                probs.append("πάνω από ντους")
        z = zone_at(*g.centroid.coords[0])
        if z is None or not z["geom"].buffer(0.001).contains(g):
            probs.append("εκτός ζώνης")
        if h.get("square") and abs((h["rect"][2] - h["rect"][0]) - (h["rect"][3] - h["rect"][1])) > 1e-6:
            probs.append("όχι τετράγωνη")
        add("ΘΕ-%s" % h["id"], "Θυρίδες", "%s %s – %s" % (h["id"], h["size"], h["serves"]),
            "στην καναλάτη ή κάτω από κουτί διακλάδωσης · τετράγωνη · όχι πάνω από ντουλάπα / ντους", "; ".join(probs) if probs else "ελεύθερη",
            "ΑΠΟΚΛΙΣΗ" if probs else "OK")
        for (jn, jx, jy) in h.get("jb", []):          # R38: κάθε κουτί διακλάδωσης μέσα στη θυρίδα του ή ως JB_REACH από την ακμή της
            dj = g.distance(Point(jx, jy))
            add("ΘΕ-%s" % jn, "Θυρίδες", "κουτί διακλάδωσης %s (%.2f · %.2f) κάτω από τη %s" % (jn, jx, jy, h["id"]), "μέσα στη θυρίδα ή ≤ %.2f από την ακμή της" % getattr(A, "JB_REACH", 0.25),
                "απόσταση %.2f" % dj, "OK" if dj <= getattr(A, "JB_REACH", 0.25) + 1e-6 else "ΑΠΟΚΛΙΣΗ")
    for rh in getattr(A, "ROOF_HATCH", []):
        g = _box(rh["rect"])
        op = _box(rh["opening"])
        ok = op.buffer(1e-6).contains(g)
        add("ΘΕ-%s" % rh["id"], "Θυρίδες", "%s – %s" % (rh["id"], rh["txt"]), "μέσα στο άνοιγμα της πλάκας · στο επίπεδο της ψευδοροφής",
            "άνοιγμα %s × %s" % (("%.2f" % (rh["opening"][2] - rh["opening"][0])).replace(".", ","),
                                 ("%.2f" % (rh["opening"][3] - rh["opening"][1])).replace(".", ",")) if ok else "εκτός ανοίγματος",
            "OK" if ok else "ΑΠΟΚΛΙΣΗ")
    if hasattr(A, "HATCH_RULE"):
        add("ΘΕ-ΚΑΝ", "Θυρίδες", "Θυρίδες επίσκεψης – κανόνας ιδιοκτήτη 09/11 + 18/12", "στις καναλάτες (πλευρά ηλεκτρικού κουτιού) και κάτω από τα κουτιά διακλάδωσης",
            A.HATCH_RULE, "ΕΓΚΕΚΡ.")

    # ------------------------------------------------ 6. κουρτινόθηκες (προδ. 2)
    for c in A.CURTAINS:
        if c.get("rail"):                           # σοφίτα R03 (ιδιοκτήτης 09/11: «δεν χρειάζονται γυψοσανίδες για κουρτίνες»)
            x0, y0, x1, y1 = c["wrect"]
            r = c["rect"]
            vert = (y1 - y0) > (x1 - x0)
            cov = (min(r[3], y1) - max(r[1], y0)) if vert else (min(r[2], x1) - max(r[0], x0))
            Lw = (y1 - y0) if vert else (x1 - x0)
            ends = [(r[0], (r[1] + r[3]) / 2), (r[2], (r[1] + r[3]) / 2)] if not vert else [((r[0] + r[2]) / 2, r[1]), ((r[0] + r[2]) / 2, r[3])]
            h0, h1 = (ceil_at(*e) for e in ends)
            probs = []
            if cov < Lw - 0.04: probs.append("καλύπτει %.2f / %.2f" % (cov, Lw))
            if h0 is None or h1 is None: probs.append("εκτός ζώνης")
            elif abs(h0 - h1) > 0.005: probs.append("όχι οριζόντια (%s → %s)" % (L(h0), L(h1)))
            add("ΚΡ-%s" % c["id"], "Κουρτίνες", "%s %s – %s · ράγα διπλή στην πλάκα · οδηγοί %s" % (c["id"], c["win"], c["room"], c["rails"]),
                "όλο το άνοιγμα · οριζόντια · χωρίς γυψοσανίδα (ιδιοκτήτης 09/11)",
                "; ".join(probs) if probs else "πλήρης %.2f m · οροφή %s σταθερή" % (r[2] - r[0] if not vert else r[3] - r[1], L(h0)),
                "ΑΠΟΚΛΙΣΗ" if probs else "ΕΓΚΕΚΡ.")
            continue
        x0, y0, x1, y1 = c["wrect"]
        g = _box(c["rect"])
        vert = (y1 - y0) > (x1 - x0)
        cov = (min(c["rect"][3], y1) - max(c["rect"][1], y0)) if vert else (min(c["rect"][2], x1) - max(c["rect"][0], x0))
        Lw = (y1 - y0) if vert else (x1 - x0)
        _rule = getattr(A, "CURTAIN_RULE", None)
        full = cov >= Lw - (0.06 if _rule and _rule.get("stop", {}).get(c["id"]) else 0.04)      # εσοχή που σταματά σε δηλωμένο εμπόδιο (π.χ. κοινός ορθοστάτης): ως 5 cm πριν από το άκρο
        beam_hit = [b[0] for b in A.BEAMS if g.intersection(box(*b[2:])).area > 1e-5]
        zs = [zz for zz in ZONES.values() if zz["geom"].intersects(g) and not zz.get("exposed")]
        depth = min(slab_at(zz, (c["rect"][0] + c["rect"][2]) / 2, (c["rect"][1] + c["rect"][3]) / 2) - zz["level"] for zz in zs) if zs else 0
        probs = []
        if not full: probs.append("καλύπτει %.2f / %.2f" % (cov, Lw))
        if beam_hit: probs.append("δοκός μέσα στην εσοχή: " + ", ".join(beam_hit))
        if depth < c["depth"] - 1e-6: probs.append("βάθος %.2f" % depth)
        rule = getattr(A, "CURTAIN_RULE", None)
        if rule:      # R33 / R34 (ιδιοκτήτης 11–12/12): η εσοχή = το αλουμίνιο + CUR_X (30 cm από το R34· ήταν 10) δεξιά / αριστερά (ή ως το εμπόδιο που δηλώνεται), πλάτος 20 cm
            r_ = c["rect"]
            lo_e, hi_e = ((y0 - r_[1]), (r_[3] - y1)) if vert else ((x0 - r_[0]), (r_[2] - x1))
            stops = rule.get("stop", {}).get(c["id"], {})
            for e_, k_ in ((lo_e, "lo"), (hi_e, "hi")):
                if k_ in stops:
                    mx_ = stops.get(k_ + "_max", rule["ext"])      # R34: εμπόδιο λίγο πιο πέρα από τον κανόνα (π.χ. κούτελο 35 cm) – η εσοχή φτάνει ως αυτό, δεν μένει λωρίδα
                    if e_ > mx_ + 0.006: probs.append("προεξέχει %.2f αντί ≤ %.2f" % (e_, mx_))
                elif abs(e_ - rule["ext"]) > 0.006: probs.append("προεξέχει %.2f αντί %.2f" % (e_, rule["ext"]))
            wd = (r_[2] - r_[0]) if vert else (r_[3] - r_[1])
            if abs(wd - c["width"]) > 0.003 or c["width"] < rule["width"] - 1e-6: probs.append("πλάτος %.2f αντί %.2f" % (wd, c["width"]))
        add("ΚΡ-%s" % c["id"], "Κουρτίνες", "%s %s – %s · %d × %d cm · οδηγοί %s" % (c["id"], c["win"], c["room"], round(c["width"] * 100),
                                                                              round(c["depth"] * 100), c["rails"]),
            "όλο το άνοιγμα · ανοιχτή ως την πλάκα · καμία δοκός μέσα", "; ".join(probs) if probs else "πλήρης · βάθος %d cm" % round(depth * 100),
            "ΑΠΟΚΛΙΣΗ" if probs else "OK")
    for w_, why in A.NO_CURTAIN.items():
        add("ΚΡ-%s" % w_, "Κουρτίνες", w_, "κουρτινόθηκη όπου απαιτείται", "δεν απαιτείται – " + why, "OK")

    # ------------------------------------------------ 6β. πόρτες κάτω από κεκλιμένη πλάκα (σοφίτα – πόρτες 2,20 παντού, ιδιοκτήτης 09/11)
    for did, dname, a, b in getattr(A, "DOOR_HEADS", []):
        hs = [A.SLAB_FN(*a), A.SLAB_FN(*b)]
        hs8 = [A.SLAB8_FN(*a), A.SLAB8_FN(*b)] if hasattr(A, "SLAB8_FN") else hs
        top = A.DOOR_H + A.DOOR_FRAME
        marg, marg8 = min(hs) - top, min(hs8) - top
        st = "OK" if marg > 0.010 else ("ΟΡΙΑΚΟ" if marg >= -1e-6 else "ΑΠΟΚΛΙΣΗ")
        add("ΠΡ-%s" % did, "Πόρτες", "Πόρτα %s %s – κάσα %s" % (dname, ("%.2f" % A.DOOR_H).replace(".", ","), L(top)),
            "κάσα κάτω από την κεκλιμένη πλάκα",
            "πλάκα %s (Σ8 %s) · περιθώριο %d mm (Σ8 %d)" % (L(min(hs)), L(min(hs8)), round(marg * 1000), round(marg8 * 1000)), st)

    # ------------------------------------------------ 6γ. αναμονές καλωδίων στην πλάκα (σοφίτα – ιδιοκτήτης 09/11)
    for sb in getattr(A, "STUBS", []):
        x, y = sb["at"]
        p = Point(x, y)
        z = zone_at(x, y)
        probs = []
        if z is None:
            probs.append("εκτός ζώνης")
        if WALLS.distance(p) < 0.10 - 1e-6:
            probs.append("%.2f από τοίχο" % WALLS.distance(p))
        if A.TALL and TALL.distance(p) < 0.10 - 1e-6:
            probs.append("πάνω από ντουλάπα / τοίχο ΚΜ")
        if sb.get("drop") and not WALLS_ONLY.buffer(1e-6).contains(Point(*sb["drop"])):
            probs.append("κάθοδος εκτός τοιχοποιίας")
        add("ΑΝ-%s" % sb["id"], "Αναμονές", "%s %s (%.2f · %.2f)" % (sb["id"], sb["what"], x, y),
            "μέσα στη ζώνη · ≥ 0,10 από τοίχο / ντουλάπα · κάθοδος μέσα σε τοιχοποιία (όχι σε σκυρόδεμα)",
            "; ".join(probs) if probs else "πλάκα %s · %s" % (L(ceil_at(x, y, z)), sb["ref_txt"]), "ΑΠΟΚΛΙΣΗ" if probs else "OK")

    # ------------------------------------------------ 6δ. Κτιριοδομικός 2023 – ελάχιστα ελεύθερα ύψη (A.HEIGHT_ROOMS)
    # πραγματοποιούμενο ελεύθερο ύψος χώρου = καθαρός όγκος / εμβαδόν δαπέδου, ως την ψευδοροφή · κύριας χρήσης ≥ 2,50 · βοηθητικής ≥ 2,20
    for hr in getattr(A, "HEIGHT_ROOMS", []):
        zs = [ZONES[i] for i in hr["zones"]]
        area = sum(z["geom"].area for z in zs)
        mean = sum(z["geom"].area * z["level"] for z in zs) / area
        low = min(z["level"] for z in zs)
        txt = "μέσο ύψος %.2f m (%.1f m²) · χαμηλότερο %s" % (mean, area, L(low))
        if hr.get("alone"):
            txt += " · %s %s" % (hr["alone"][1], L(ZONES[hr["alone"][0]]["level"]))
        marg = mean - hr["hmin"]
        add(hr["code"], "Στάθμες", "Κτιριοδομικός – ελεύθερο ύψος: %s" % hr["name"],
            ("μέσο ύψος (όγκος / εμβαδόν) ≥ %.2f · τοπικά ≥ 2,00" % hr["hmin"]).replace(".", ","), txt.replace(".", ","),
            "OK" if (marg > 0.010 and low >= 2.0) else ("ΟΡΙΑΚΟ" if (marg >= 0 and low >= 2.0) else
                                                         ("ΕΓΚΕΚΡ." if hr.get("owner") and low >= 2.0 else "ΑΠΟΚΛΙΣΗ")))
        if marg < 0 and hr.get("owner"):            # R35: η απόκλιση γράφεται δίπλα στην εντολή του ιδιοκτήτη
            rows[-1] = rows[-1][:4] + (rows[-1][4] + " – " + hr["owner"],) + rows[-1][5:]

    # ------------------------------------------------ 7. αλλαγές στάθμης (προδ. 5, 6)
    levels = sorted({z["level"] for z in A.ZONES})
    for a, why in A.LEVEL_CHANGES:
        add("ΣΘ-" + a.split()[0], "Στάθμες", a, "αλλαγή στάθμης μόνο με λόγο", why, "OK")
    add("ΣΘ-ΣΥΝ", "Στάθμες", "Στάθμες στο διαμέρισμα", "όσο λιγότερες", " · ".join("%+.2f" % l for l in levels) + " (%s)" % A.LEVELS_NOTE, "OK")
    return rows


MODELS = {"gf": "gf_anopsi", "b1": "b1_anopsi", "a1": "a1_anopsi", "f4": "f4_anopsi", "s": "s_anopsi"}

if __name__ == "__main__":
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    key = sys.argv[1] if len(sys.argv) > 1 else "b1"
    bind(importlib.import_module(MODELS[key]))
    rows = run()
    from collections import Counter
    for r in rows:
        print("%-10s %-14s %-70s | %-45s | %s" % (r[0], r[5], r[2][:70], r[4][:45], r[1]))
    cnt = Counter(r[5] for r in rows)
    print("\nΣύνολο ελέγχων: %d · " % len(rows) + " · ".join("%s %d" % kv for kv in sorted(cnt.items())))
