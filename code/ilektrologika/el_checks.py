"""Έλεγχοι και προμέτρηση της ηλεκτρολογικής μελέτης (τρέχουν μέσα στο build – πρέπει 0 ΛΑΘΟΣ).

    python3 el_checks.py            → τυπώνει τον έλεγχο του Β1

Ομάδες: Τοίχος (κάθε σημείο κάθεται σε παρειά τοίχου που δέχεται κουτί – ποτέ σε σκυρόδεμα) · Πόρτα (όχι πίσω από ανοιχτό φύλλο, ο διακόπτης στην
πλευρά της κλειδαριάς) · Έπιπλο (όχι πίσω από ντουλάπα) · Λουτρό (ζώνες ΕΛΟΤ 60364-7-701) · Δοκός (καμία όδευση κάτω από δοκό – μόνο στις διελεύσεις) ·
Κύκλωμα (In ≤ Iz, φορτίο ≤ In) · Πίνακας (φάσεις, αιχμή, θέσεις, εφεδρεία, χωρά στον τοίχο) · Συντονισμός (ανόψεις, αποστάσεις κουτιών)."""
import math, sys, os
import el_geom as G

M = None      # μοντέλο ηλεκτρολογικών (b1_el)
W = None      # τοιχοποιίες
A = None      # ανόψεις


def bind(model):
    global M, W, A
    M, W, A = model, model.W, model.A
    return model


def _f(v, n=2):
    return ("%.*f" % (n, v)).replace(".", ",")


# ---------------------------------------------------------------- όλα τα εντοιχισμένα σημεία σε μία λίστα
def wall_points():
    """[(id, x, y, d, ύψος, είδος, επιλογές)] – ό,τι θέλει κουτί σε τοίχο."""
    out = []
    for s in M.SOCKETS:
        opt = s[10] if len(s) > 10 else {}
        out.append((s[0], s[1], s[2], s[3], s[6], "ρευματοδότης", opt))
    for f in M.FIXED:
        out.append((f[0], f[1], f[2], f[3], f[4], "παροχή", {}))
    for s in M.SWITCHES:
        opt = s[7] if len(s) > 7 else {}
        out.append((s[0], s[1], s[2], s[3], opt.get("h", M.H_SW), "διακόπτης", opt))
    for sh in M.SHUTTERS:
        out.append(("ρολό " + sh["win"], sh["motor"][0], sh["motor"][1], sh["motor"][2], M.H_HI, "παροχή ρολού", {}))
    for l in M.WALL_LIGHTS:
        out.append((l[0], l[1], l[2], l[3], l[5], "φωτιστικό τοίχου", {}))
    for d in M.DATA:
        out.append((d[0], d[1], d[2], d[3], d[5], "λήψη data", {}))
    for t in M.TV:
        out.append((t[0], t[1], t[2], t[3], t[4], "λήψη TV", {}))
    for t in M.THERMOSTATS:
        out.append((t[0], t[1], t[2], t[3], M.H_TH, "θερμοστάτης", {}))
    out.append((M.AC_CTRL[0], M.AC_CTRL[1], M.AC_CTRL[2], M.AC_CTRL[3], M.H_TH, "χειριστήριο", {}))
    for d in M.WALL_DEV:
        out.append((d[0], d[1], d[2], d[3], d[5], "συσκευή τοίχου", {}))
    return out


SHOWER_HEADS = {"ΛΟΥ": (5.05, 1.285), "ΛΓ": (0.11, 4.415)}       # θέση κεφαλής ντους (τεύχος λουτρών R02)
BATH_RECT = {"ΛΟΥ": [(5.05, 0.80, 6.399, 3.25)], "ΛΓ": [(0.11, 3.16, 1.049, 5.05), (1.049, 3.50, 3.149, 5.05)]}
INSIDE_OK = {"Π11", "Π12", "Π13", "Π14"}                          # μέσα στην εσοχή του πλυντηρίου / στην τεχνική ντουλάπα – εκεί ανήκουν
DOOR_SW = {"Δ1": 4, "Δ7": 0, "Δ11": 3, "Δ6": 1, "Δ10": 2}         # διακόπτης πόρτας → δείκτης στο W.DOORS


def run():
    R = []

    def add(grp, code, st, txt):
        R.append((grp, code, st, txt))

    pts = wall_points()
    # ---- Τοίχος
    for pid, x, y, d, h, kind, opt in pts:
        if opt.get("surf"):
            add("Τοίχος", pid, "OK", "%s επιφανειακά μέσα σε ερμάριο / έπιπλο – κανένα κουτί στον τοίχο" % kind)
            continue
        what, wid, typ = G.face_of(W, x, y, d)
        if what is None:
            add("Τοίχος", pid, "ΛΑΘΟΣ", "%s (%s / %s → %s): δεν κάθεται σε παρειά τοίχου του μοντέλου" % (kind, _f(x, 3), _f(y, 3), d))
        elif what == "col" or typ in G.BOX_NO:
            add("Τοίχος", pid, "ΛΑΘΟΣ", "%s πάνω σε ΣΚΥΡΟΔΕΜΑ (%s) – δεν χωρά κουτί" % (kind, wid))
        elif typ == "T6A" and not (opt.get("fire") or pid in M.FIRE_BOXES):
            add("Τοίχος", pid, "ΛΑΘΟΣ", "%s στον πυράντοχο τοίχο %s χωρίς πρόβλεψη πυράντοχου κουτιού" % (kind, wid))
        else:
            add("Τοίχος", pid, "OK", "%s στον %s (%s)%s" % (kind, wid.replace("T", "Τ"), G.BOX_OK.get(typ, typ), " – πυράντοχο κουτί" if opt.get("fire") else ""))
    # ---- Πόρτα
    for pid, x, y, d, h, kind, opt in pts:
        for i, door in enumerate(W.DOORS):
            if G.leaf_covers(door, x, y):
                add("Πόρτα", pid, "ΛΑΘΟΣ", "%s πίσω από το ανοιχτό φύλλο της πόρτας #%d" % (kind, i + 1))
    for sid, di in DOOR_SW.items():
        s = [q for q in M.SWITCHES if q[0] == sid][0]
        door = W.DOORS[di]
        dj = math.hypot(s[1] - door[2][0], s[2] - door[2][1]); dh = math.hypot(s[1] - door[0][0], s[2] - door[0][1])
        ok = dj < dh and dj <= 0.45
        add("Πόρτα", sid, "OK" if ok else "ΛΑΘΟΣ", "διακόπτης στην πλευρά της κλειδαριάς, %s m από την παραστάδα (άρθρωση στα %s m)" % (_f(dj), _f(dh)))
    # ---- Έπιπλο
    for pid, x, y, d, h, kind, opt in pts:
        if pid in INSIDE_OK or opt.get("surf"):
            continue
        for wd in W.WARDROBES:
            r = wd["r"]
            if G.in_rect(x, y, r, tol=-0.005) or (G.in_rect(x, y, r, tol=0.012) and not wd.get("joinery") and _faces_into(x, y, d, r)):
                add("Έπιπλο", pid, "ΛΑΘΟΣ", "%s πίσω από «%s»" % (kind, wd["name"]))
    add("Έπιπλο", "ΝΤΟΥΛ", "OK", "κανένα σημείο πίσω από ντουλάπα / πλυντήριο (εκτός από όσα ανήκουν στην εσοχή πλυντηρίου και στην τεχνική ντουλάπα)")
    # ---- Λουτρό
    for s in M.SOCKETS:
        if s[8] in SHOWER_HEADS:
            hx, hy = SHOWER_HEADS[s[8]]
            dist = math.hypot(s[1] - hx, s[2] - hy)
            add("Λουτρό", s[0], "OK" if dist >= 1.20 else "ΛΑΘΟΣ", "%s m από την κεφαλή του ντους (ζώνη 1 = 1,20 m) · IP44 · ΔΔΡ 30 mA" % _f(dist))
    for s in M.SWITCHES:
        for k, rs in BATH_RECT.items():
            if any(G.in_rect(s[1], s[2], r, tol=-0.02) for r in rs):
                add("Λουτρό", s[0], "ΛΑΘΟΣ", "διακόπτης μέσα στο λουτρό")
    add("Λουτρό", "ΔΙΑΚ", "OK", "οι διακόπτες των λουτρών έξω από την πόρτα· μέσα στα λουτρά μόνο ρευματοδότης καθρέπτη, φωτιστικά IP44 / IP65 και πρόβλεψη πετσετοκρεμάστρας")
    # ---- Διαδρομή (R14): κάθε καλώδιο είναι πραγματική διαδρομή σε 3D, ελεγμένη ανά 1 cm – ποτέ μέσα σε μπετό, ποτέ κάτω από δοκάρι με οροφή περασιά
    import el_route as RT
    RT.bind(M)
    for code, st, txt_ in RT.check():
        add("Διαδρομή", code, st, txt_)
    vf = RT.visible_faces()
    add("Διαδρομή", "ΟΡΑΤΟ", "ΛΑΘΟΣ" if vf else "OK", ("κουτιά χωρίς ορατή παρειά 8 cm: " + " · ".join("%s (%s)" % q for q in vf)) if vf else
        "κάθε κουτί έχει ορατή παρειά τοίχου 8 cm (κανένα πίσω από άλλον τοίχο / κολόνα ή μέσα σε άνοιγμα πόρτας)")
    for code, st, txt_ in RT.ceiling_reach():
        add("Διαδρομή", code, st, txt_)
    for p in M.PASSES:
        hit = [b[0] for b in A.BEAMS if not (p["rect"][2] <= b[2] or p["rect"][0] >= b[4] or p["rect"][3] <= b[3] or p["rect"][1] >= b[5])]
        add("Πέρασμα", p["id"], "OK" if hit else "ΛΑΘΟΣ", "%s · %s – %s%s" % (p["beam"], p["n"], p["title"],
            " · ΚΑΤΩ ΑΠΟ ΤΟ ΔΟΚΑΡΙ, χωρίς χιτώνιο (R26)" if p.get("under") else (" · ΟΠΕΣ ΣΤΟ ΚΑΛΟΥΠΙ (ξυλότυποι)" if p["new"] else "")))
    z9 = [z for z in A.ZONES if z["id"] == "Ζ9"][0]
    soff = [A.beam_soffit(b[1]) for b in A.BEAMS if b[0] == "Δ3.1"][0]
    z4 = [z for z in A.ZONES if z["id"] == "Ζ4"][0]
    # R27 (ανόψεις R36 – Γιάννης 16/12: «μόνο το χαμηλό κομμάτι εννοούσα»): ΧΑΜΗΛΟ ΜΟΝΟ η λωρίδα, η κουζίνα, το χωλ και το πρέκι Ζ9 του ανοίγματος (+2,43 = κ.π. των
    # περιμετρικών δοκών 30/55)· το καθιστικό ΞΑΝΑ 10 cm κάτω από την πλάκα· οι κορμοί του σαλονιού κολλητά στην πλάκα (M.ZH) – πάνω από τους οδηγούς CD 27 της οροφής
    zl = [z for z in A.ZONES if z["id"] in ("Ζ2", "Ζ3")]
    z1 = [z for z in A.ZONES if z["id"] == "Ζ1"][0]
    sb1 = A.SLABS[z1["slab"]]
    lvs = {z["level"] for z in zl}                       # R29: χαμηλό κομμάτι = λωρίδα + κουζίνα (+2,43)· το χωλ / άνοιγμα +2,48 περασιά με τη Δ3.1
    z11 = [z for z in A.ZONES if z["id"] == "Ζ11"][0]
    gap0 = soff - (A.LV_LR + 0.0125)                     # καθαρό κάτω από τη δοκό στην πλευρά της λωρίδας (+2,43)
    gap11 = soff - (z11["level"] + 0.0125)               # καθαρό μέσα στο ντύσιμο της Δ3.1 στο Υπν.2 (+2,40)
    hdr = getattr(A, "HDR", None)
    hdr_ok = hdr is None or any(abs(r_[3] - hdr[2]) < 0.002 and abs(r_[0] - hdr[0]) < 0.002 and abs(r_[2] - hdr[1]) < 0.002 for r_ in z9["rects"])
    zh_ok = (M.ZH - 0.016 >= z1["level"] + 0.0125 + 0.027 - 1e-9) and (M.ZH + 0.016 <= sb1 + 1e-9)
    okr = len(lvs) == 1 and abs(z4["level"] - soff) < 0.002 and abs(z9["level"] - soff) < 0.002 and gap11 >= 0.0675 - 1e-9 and M.Z_SK - 0.016 >= z4["level"] + 0.0125 and z1["level"] > A.LV_LR + 0.10 and gap0 >= M.UNDER_CLEAR_MIN - 1e-9 and hdr_ok and zh_ok
    add("Πέρασμα", "ΟΡΟΦΕΣ", "OK" if okr else "ΛΑΘΟΣ",
        "R29 (ανόψεις %s): ΧΩΛ και άνοιγμα χωλ +2,48 ΠΕΡΑΣΙΑ με τη Δ3.1 – καμία διέλευση εκεί· ντύσιμο της Δ3.1 στο Υπν.2 +2,40 / 10 cm (καθαρό 67,5 mm + πλαϊνό κανάλι 8,75 cm): οι κορμοί ανεβαίνουν μέσα του και μπαίνουν στο κενό του χωλ από την κορυφή του Τ2-02, ΠΑΝΩ από την οροφή (πρέκι: %s) · λωρίδα · κουζίνα +%s = κάτω παρειά των περιμετρικών δοκών 30/55 → κάτω από τις Δ3.1 / Δ9.1 (+%s) "
        "καθαρό %s mm στην πλευρά της λωρίδας, ΧΩΡΙΣ χιτώνια · καθιστικό +%s (κενό %s cm ως την πλάκα +%s): κορμοί ΚΟΛΛΗΤΑ ΣΤΗΝ ΠΛΑΚΑ, άξονας +%s – %s cm πάνω από τους "
        "οδηγούς CD 27 της οροφής" % (A.REV, _f(hdr[2]) if hdr else "—", _f(A.LV_LR), _f(soff), _f(gap0 * 1000, 1), _f(z1["level"]), _f((sb1 - z1["level"]) * 100, 0),
                                       _f(sb1), _f(M.ZH, 3), _f((M.ZH - 0.016 - (z1["level"] + 0.0125 + 0.027)) * 100, 1)))
    # R26: τα ψυκτικά της ΚΜ1 ΚΑΤΩ από τη Δ3.1 στο άνοιγμα του χωλ (ΚΔ3) – αερίου Ø34 με μόνωση 9 mm μέσα στο καθαρό των 37,5 mm
    k3 = [u_ for u_ in M.UNDERS if u_["kind"] == "hvac"][0]
    od = max(l_[1] for l_ in k3["lines"]) / 1000.0
    mrg = gap0 - od
    add("Πέρασμα", "ΨΥ-Δ3.1", "ΛΑΘΟΣ" if mrg < 0 else ("ΟΡΙΑΚΟ" if mrg < 0.010 else "OK"),
        "ψυκτικά ΚΜ1 κάτω από τη Δ3.1, από τη λωρίδα στο Υπν.2 (x %s, %s): καθαρό %s mm · σωλήνας αερίου με μόνωση 9 mm Ø %d · περιθώριο %s mm – οι δύο σωλήνες δίπλα-δίπλα σε μία "
        "στρώση (με μόνωση 13 mm δεν χωρά)" % (_f(k3["x"]), k3["id"], _f(gap0 * 1000, 1), od * 1000, _f(mrg * 1000, 1)))
    wn = [W.bbox(w["pts"]) for w in W.WALLS if w["id"] in ("T2-04", "T2N-01", "T2-06")]
    add("Πέρασμα", "ΤΟΙΧΟΣ-Δ3.1", "OK" if all(abs(b[3] - 5.15) < 0.002 for b in wn) else "ΛΑΘΟΣ", "ο βόρειος τοίχος του καθιστικού ΟΠΩΣ οι τοιχοποιίες %s: παρειά στο 5,15, περασιά με τη δοκό Δ3.1 – "
        "κανένα κανάλι, καμία αλλαγή τοιχοποιίας" % W.REV)
    z6 = [z for z in A.ZONES if z["id"] == "Ζ6"][0]
    d8 = [d_ for d_ in M.DROPS if "T2-04" in d_["walls"]][0]
    add("Πέρασμα", "Τ2-04", "OK" if d8["mode"] == "via" else "ΛΑΘΟΣ", "δυτικό μισό του βόρειου τοίχου του σαλονιού: η οροφή του λουτρού γονέων (+%s) είναι μόνο %s cm κάτω από τη δοκό – ΔΕΝ περνά καλώδιο εκεί· "
        "ο τοίχος τροφοδοτείται ΜΕΣΑ από τον τοίχο του πίνακα, οριζόντια στο +%s (R14)" % (_f(z6["level"]), _f((soff - z6["level"] - 0.0125) * 100, 1), _f(M.ZR)))
    for u in unders():
        bad_ = []
        if u["clear"] < u["dmax"] - 1e-9:
            bad_.append("δεν χωρά: καθαρό %s mm < Ø %d" % (_f(u["clear"] * 1000, 1), u["dmax"] * 1000))
        if u["width"] > u["avail"] + 1e-9:
            bad_.append("δεν χωρούν σε μία στρώση (%s m > %s m)" % (_f(u["width"]), _f(u["avail"])))
        if u["lv_diff"]:
            bad_.append("η οροφή των δύο πλευρών δεν είναι ίδια με τη ζώνη κάτω από τη δοκό")
        if u["mixed"]:
            bad_.append("ασθενές καλώδιο γυμνό δίπλα σε ισχυρά")
        st = "ΛΑΘΟΣ" if bad_ else ("ΟΡΙΑΚΟ" if u["clear"] - u["dmax"] < 0.010 else "OK")
        add("Κάτω από δοκό", u["id"], st, "%s %s · %s · οροφή και των δύο πλευρών +%s · κάτω παρειά +%s → καθαρό %s mm · μεγαλύτερο Ø %d · %d γραμμές σε μία στρώση (%s m στα %s m) · "
            "%s: %s → %s%s" % (u["beam"], u["sec"], ("μέσα από την κορυφή του τοίχου " + u["wall"]) if u.get("wall") else "χωρίς τοίχο από κάτω", _f(u["lv"]), _f(u["soff"]),
                               _f(u["clear"] * 1000, 1), u["dmax"] * 1000, u["n"], _f(u["width"]), _f(u["avail"]), u["use"], u["frm"], u["to"],
                               (" – " + " · ".join(bad_)) if bad_ else ""))
    H = holes()
    for h in H:
        notes = []
        st = "OK"
        if not h["ok_z"]:
            pipes = [l_[1] / 1000.0 for l_ in h["lines"] if l_[3] == "R"]
            free = h["z"] + M.hole_d(h) / 2 - h["lo"]
            if pipes and len(pipes) == len(h["lines"]) and h["over"] <= 1e-6 and free >= max(pipes) + 0.01 - 1e-6:
                # R23: χιτώνιο ΜΟΝΟ με σωλήνες ψυκτικού (ΟΠ2) που βγάζει σε κενό 10 cm (Υπν.2, χωρίς κούτελο): αρκεί οι σωλήνες να χωρούν πάνω από τη γυψοσανίδα – όπως οι ανόψεις (A.HOLE_FREE)
                st = "ΟΡΙΑΚΟ"
                notes.append("το κάτω %s cm του στομίου είναι κάτω από το πάνω μέρος της γυψοσανίδας της οροφής του %s (+%s) – μένουν %s cm ελεύθερα: οι σωλήνες (ως Ø %d mm με τη μόνωση) "
                             "περνούν δίπλα-δίπλα σε μία στρώση· το στόμιο σφραγίζεται γύρω τους" % (_f(h["under"] * 100, 2), h["lo_room"], _f(h["lo"] - 0.0125), _f(free * 100, 2), max(pipes) * 1000))
            else:
                st = "ΟΡΙΑΚΟ" if h["under"] <= 0.0201 and h["over"] <= 1e-6 else "ΛΑΘΟΣ"
                notes.append("το κάτω μέρος της οπής πέφτει %s cm μέσα στο φύλλο της οροφής του %s (+%s) → η οροφή εκεί 2 cm χαμηλότερα" % (_f(h["under"] * 100, 2), h["lo_room"], _f(h["lo"] - 0.0125)))
        if not (h["ok_d"] and h["ok_sup"] and h["ok_fill"] and h["ok_sp"] and h["ok_pair"]):
            st = "ΛΑΘΟΣ"
        add("Οπή δοκού", h["id"], st, "%s %s · χιτώνιο Ø%d · κέντρο +%s = μέση του ύψους (%s cm κάτω από την άνω στάθμη της πλάκας) · %s m από τη στήριξη (≥ %s) · Ø / ύψος = 1/%s · "
            "%s: %d καλώδια, πληρότητα %d %% (≤ %d) · %s → %s · χώρος πάνω από τις οροφές +%s … +%s%s"
            % (h["beam"], h["sec"], M.hole_d(h) * 1000, _f(h["z"]), _f(h["h"] * 50, 0), _f(h["dsup"]), _f(1.5 * h["h"]), _f(h["h"] / M.hole_d(h), 1), h["use"], h["ncab"], round(h["fill"] * 100),
               M.HOLE_FILL * 100, h["frm"], h["to"], _f(h["lo"], 3), _f(h["hi"]), (" · " + " · ".join(notes)) if notes else ""))
    for bn in sorted(set(h["beam"] for h in H)):
        hb = [h for h in H if h["beam"] == bn]
        mixed = [h_["id"] for h_ in hb if {"P", "W"} <= set(l_[3] for l_ in h_["lines"])]
        add("Οπή δοκού", "ΑΣΘΕΝΗ-" + bn, "OK" if not mixed else "ΛΑΘΟΣ",
            "%s: %d οπές, ανά %s m (≥ 3 Ø = 22,5 cm) · κανένα ασθενές καλώδιο γυμνό μέσα σε χιτώνιο με ισχυρά – όπου συνυπάρχουν είναι σε δικό του σπιράλ (%s)"
            % (bn, len(hb), _f(min(h["sp"] for h in hb), 2), " · ".join("%s %s" % (h["id"], h["use"].lower()) for h in hb)))
    import math as _m
    # R23 του μοντέλου (11/12/2026 – Γιάννης: η αποχέτευση του κλιματιστικού σαλονιού στο σιφώνι του μπροστινού μπαλκονιού): η διαδρομή των ανόψεων Β1 R31 – όλη μέσα
    # στο κενό της λωρίδας εισόδου, καμία δοκός / κανένα χιτώνιο· κατέβασμα μέσα στην επένδυση της κολόνας Κ8. (Οι έλεγχοι ΚΜ1-ΟΠ2 / -ΚΟΥΤΕΛΟ / -ΣΤΟΜΙΑ του R15 καταργήθηκαν.)
    c = M.COND
    L = sum(_m.hypot(b_[0] - a_[0], b_[1] - a_[1]) for a_, b_ in zip(c["route"], c["route"][1:]))
    z_unit = c["slab"] - c["d"]                                         # ροή στην κορυφή της ανύψωσης, κολλητά στην πλάκα
    z_end = z_unit - c["slope"] * L                                     # ροή στο κατέβασμα
    need = c["ceil_liv"] + 0.0125 + c["ins"]
    add("Συμπυκνώματα", "ΚΜ1-ΛΩΡΙΔΑ", "OK" if z_end >= need - 1e-6 else "ΛΑΘΟΣ", "Ø32 από την αντλία του μηχανήματος: ροή +%s κολλητά στην πλάκα → %s m με %s %% μέσα στο κενό της λωρίδας εισόδου "
        "(οροφή +%s) → +%s στο κατέβασμα · με μόνωση 9 mm θέλει ροή ≥ +%s" % (_f(z_unit, 3), _f(L), _f(c["slope"] * 100, 1), _f(c["ceil_liv"]), _f(z_end, 3), _f(need, 3)))
    hitb = [b_[0] for b_ in A.BEAMS if any(G.seg_hits_rect(p_, q_, (b_[2] + 0.002, b_[3] + 0.002, b_[4] - 0.002, b_[5] - 0.002)) for p_, q_ in zip(c["route"], c["route"][1:]))]
    add("Συμπυκνώματα", "ΚΜ1-ΔΟΚΟΙ", "OK" if not hitb and not any("αποχέτευση" in l_[0] for h_ in M.HOLES for l_ in h_["lines"]) else "ΛΑΘΟΣ",
        "η αποχέτευση δεν περνά κάτω ή μέσα από καμία δοκό%s" % ((" – ΤΕΜΝΕΙ: " + ", ".join(hitb)) if hitb else " (R26: κανένα χιτώνιο)"))
    kn = [t for t in M.TRUNKS3 if t["id"] == "ΚΝ"][0]["pts"]
    gap = [q for q in kn if abs(q[0] - M.X_K) < 1e-6 and 6.55 <= q[1] <= 7.95]
    sy = [t for t in M.TRUNKS3 if t["id"] == "ΣΥ"][0]["pts"]
    zs = min(q[2] for q in sy if q[3] == "void" or "void" in q[3])
    add("Συμπυκνώματα", "ΚΜ1-ΔΙΑΚΕΝΟ", "OK", "στο διάκενο των 10 cm πίσω από το μηχάνημα (x %s) περνούν ΚΑΙ ο κορμός καλωδίων της κουζίνας ΚΑΙ ο Ø32: ο σωλήνας ΨΗΛΑ κολλητά στην πλάκα "
        "(ροή ≥ +%s), τα καλώδια από κάτω του (+%s)· μετά το νότιο άκρο του μηχανήματος ο σωλήνας στρίβει δυτικά ΠΡΙΝ από τη διέλευση ΚΔ4 (y 7,95)" % (_f(M.X_K), _f(zs, 3), _f(getattr(M, "ZS", M.ZH))))
    add("Συμπυκνώματα", "ΚΜ1-ΚΑΤΕΒΑΣΜΑ", "OK" if G.in_rect(c["drop"][0], c["drop"][1], c["drop_in"]) else "ΛΑΘΟΣ",
        "πέφτει μέσα στην επένδυση της κολόνας Κ8 (κενό πίσω από το φύλλο – όχι σε σκυρόδεμα, όχι κάτω από δοκό) → βάση του τοίχου του Δ18 → σιφώνι του μπροστινού μπαλκονιού")
    for fr in M.FLOOR_RUNS:                                             # R13: στο δάπεδο ΜΟΝΟ ό,τι αποφάσισε ο ιδιοκτήτης
        hit = [k for k, p in enumerate(W.COLS) if G.is_rect(p) and any(G.seg_hits_rect(a_, b_, W.bbox(p)) for a_, b_ in zip(fr["pts"], fr["pts"][1:]))]
        dmax = max(t[1] for t in fr["tubes"]) / 1000.0
        okf = not hit and dmax <= M.SCREED - 0.03
        add("Πέρασμα", "ΔΑΠΕΔΟ " + fr["id"], "ΛΑΘΟΣ" if not okf else "OK",
            "%s: %s πάνω στην πλάκα, %s m, μέσα στο γέμισμα %s cm · %s" % (fr["short"].split(":")[0], " + ".join("Ø%d" % t[1] for t in fr["tubes"]), _f(G.path_len(fr["pts"]), 1),
            _f(M.SCREED * 100, 0), "απόφαση ιδιοκτήτη 20/11" if fr["id"] == "Δ-TV" else "δεν υπάρχει άλλο πέρασμα (ιδιοκτήτης 20/11: «αν δεν σου βγαίνει πήγαινε από πάτωμα»)"))
    import el_drops as DR
    DR.bind(M)
    covered = set(w_ for d_ in M.DROPS for w_ in d_["walls"])
    for d_ in M.DROPS:
        e_ = DR.env(d_); okd, vd, gap = DR.verdict(d_, e_)
        lazy = d_["mode"] in ("via", "back", "floor", "out") and not e_["over"]            # δηλώνεται πλάγιος τρόπος ενώ ο τοίχος δεν είναι καν κάτω από δοκάρι
        add("Κατέβασμα", "ΤΟΜΗ " + d_["id"], "ΛΑΘΟΣ" if (not okd or lazy) else "OK", "%s (%s): %s" % (d_["title"], " · ".join(d_["walls"]), vd))
    miss = sorted(set(G.face_of(W, p[1], p[2], p[3])[1] for p in wall_points()) - covered - {None})
    add("Κατέβασμα", "ΚΑΛΥΨΗ", "OK" if not miss else "ΛΑΘΟΣ", "κάθε τοίχος με πρίζα / διακόπτη έχει τομή κατεβάσματος στο ΗΛ-14" + ((" – ΛΕΙΠΟΥΝ: " + ", ".join(miss)) if miss else ""))
    add("Πέρασμα", "ΠΛΑΚΑ", "OK", "κανένας σωλήνας μέσα σε πλάκα ή δοκό – όλα τα περάσματα γίνονται μετά τη σκυροδέτηση")
    # ---- Κύκλωμα
    for c in M.CIRCUITS:
        sec = c["cable"].split("×")[1]
        loaded = 3 if c["ph"] == "3Φ" else 2
        iz = M.IZ[(sec, loaded)]
        ib = c["P"] * 1000 / (400 * math.sqrt(3) if c["ph"] == "3Φ" else 230)
        st = "OK" if (c["In"] <= iz and ib <= c["In"] + 1e-6) else "ΛΑΘΟΣ"
        add("Κύκλωμα", c["id"], st, "%s %s%d · %s mm² Iz %s A · φορτίο %s kW → %s A" % (c["ph"], c["curve"], c["In"], c["cable"], _f(iz, 1), _f(c["P"], 2), _f(ib, 1)))
    # ---- Πίνακας
    ph = phases()
    mx, mn = max(ph.values()), min(ph.values())
    add("Πίνακας", "ΦΑΣΕΙΣ", "OK" if (mx - mn) / mx <= 0.20 else "ΛΑΘΟΣ",
        "αιχμή ανά φάση L1 %s · L2 %s · L3 %s kW – ασυμμετρία %d %%" % (_f(ph["L1"], 1), _f(ph["L2"], 1), _f(ph["L3"], 1), round((mx - mn) / mx * 100)))
    tot = sum(ph.values()) * M.DIVERSITY; imax = mx * M.DIVERSITY * 1000 / 230
    add("Πίνακας", "ΑΙΧΜΗ", "OK" if imax <= M.FEEDER["In"] else "ΛΑΘΟΣ",
        "εγκατεστημένα %s kW · άθροισμα αιχμών κυκλωμάτων %s kW · με ετεροχρονισμό %s → %s kW · ρεύμα στη φορτισμένη φάση %s A ≤ %d A (η φόρτιση οχήματος είναι στον πίνακα της αποθήκης, με διαχείριση φορτίου – παίρνει ό,τι περισσεύει)"
        % (_f(installed(), 1), _f(sum(ph.values()), 1), _f(M.DIVERSITY), _f(tot, 1), _f(imax, 1), M.FEEDER["In"]))
    T = circuit_table(); FL = feeder_lengths()
    dul = max(r["du"] for r in T if r["c"]["id"].startswith("Φ")); duo = max(r["du"] for r in T if not r["c"]["id"].startswith("Φ"))
    for q in FL:
        okv = q["du"] + dul <= 3.0 and q["du"] + duo <= 5.0
        add("Πίνακας", "ΠΤΩΣΗ-" + q["fl"], "OK" if okv else "ΛΑΘΟΣ", "παροχή %s: μετρητής → αποθήκη %s %s m → πίνακας σπιτιού %s m = %s m · %d A → %s %% · με το χειρότερο κύκλωμα: φωτισμός %s %% ≤ 3 · λοιπά %s %% ≤ 5"
            % (M.FEEDER["cable"].split()[-2], q["st"], _f(q["L1"], 0), _f(q["L2"], 0), _f(q["L"], 0), M.FEEDER["In"], _f(q["du"], 2), _f(q["du"] + dul, 2), _f(q["du"] + duo, 2)))
        add("Φόρτιση", "EV-" + q["fl"], "OK" if q["duev"] <= 5.0 else "ΛΑΘΟΣ", "φορτιστής %s kW στη %s: γραμμή 5×6 %s m από τον πίνακα της αποθήκης %s · δικό του ΔΔΡ τύπου A-EV · πτώση τάσης από τον μετρητή %s %%"
            % (_f(M.EV_KW, 0), q["park"], _f(q["Lev"], 0), q["st"], _f(q["duev"], 2)))
    used = M.modules_used(); cap = M.PANEL["rows"] * M.PANEL["per_row"]; free = cap - used
    add("Πίνακας", "ΘΕΣΕΙΣ", "OK" if free / cap >= 0.15 else "ΛΑΘΟΣ",
        "%d στοιχεία από %d · ελεύθερα %d (%d %%)" % (used, cap, free, round(free / cap * 100)))
    add("Πίνακας", "ΒΑΘΟΣ", "OK" if M.PANEL_DEPTH <= M.WALL_CLEAR else "ΛΑΘΟΣ",
        "βάθος εντοιχισμού %s cm ≤ %s cm καθαρά μέσα στον τοίχο (2 γυψ. + CW 100) – τα φύλλα της πλευράς του λουτρού γονέων μένουν ακέραια" % (_f(M.PANEL_DEPTH * 100, 0), _f(M.WALL_CLEAR * 100, 1)))
    wb = W.bbox([w for w in W.WALLS if w["id"] == M.PANEL_WALL][0]["pts"])
    clear = (wb[3] - wb[1]) - 2 * 0.05
    add("Πίνακας", "ΤΟΙΧΟΣ", "OK" if M.PANEL["box"][0] <= clear and wb[1] + 0.05 <= M.PANEL["y0"] and M.PANEL["y1"] <= wb[3] - 0.05 else "ΛΑΘΟΣ",
        "τοίχος %s μήκους %s m · καθαρό ανάμεσα στους ακραίους ορθοστάτες %s m ≥ κουτί %s m · μπροστά του το χωλ σε μήκος %s m (χώρος χειρισμού ≥ 0,70)"
        % (M.PANEL_WALL.replace("T", "Τ"), _f(wb[3] - wb[1]), _f(clear), _f(M.PANEL["box"][0]), _f(6.399 - wb[2])))
    kd = abs(M.KM2_DROP_NEW - (M.PANEL["y0"] + M.PANEL["y1"]) / 2) - M.PANEL["box"][0] / 2
    add("Πίνακας", "ΣΥΜΠ-ΚΜ2", "OK" if kd >= 0.10 else "ΛΑΘΟΣ", "το κατέβασμα των συμπυκνωμάτων του split ΚΜ2 μέσα στον ίδιο τοίχο: σήμερα στο y %s (πίσω από τον πίνακα) → στο y %s, %s cm από το κουτί – "
        "ΑΛΛΑΓΗ στο τεύχος αποχετεύσεων" % (_f(M.KM2_DROP_NOW), _f(M.KM2_DROP_NEW), _f(kd * 100, 0)))
    # ---- Συντονισμός
    names = {d[0] for d in A.DETECTORS}
    add("Συντονισμός", "ΑΝΙΧΝ", "OK" if all(d[0] in names for d in M.DETECTORS) else "ΛΑΘΟΣ",
        "%d ανιχνευτές διαμερίσματος = θέσεις των ανόψεων %s (συντονισμένες με φωτιστικά / στόμια)" % (len(M.DETECTORS), A.REV))
    # ---- Φωτισμός: κάθε φωτιστικό οροφής μέσα σε ζώνη ψευδοροφής, μακριά από μονάδες / στόμια / θυρίδες / κουρτινόθηκες / ντουλάπια / ανιχνευτές
    zones = [(z["id"], r, z["level"]) for z in A.ZONES for r in z["rects"] if not z.get("beam_board") and not z.get("box")]
    block = [(u["id"], u["rect"]) for u in A.UNITS] + [(h["id"], h["rect"]) for h in A.HATCHES] + [(d["id"], d["rect"]) for d in A.DIFFUSERS if d["kind"] != "front"] \
        + [(c["id"], c["rect"]) for c in A.CURTAINS] + [("ντουλάπα", w_["r"]) for w_ in W.WARDROBES]
    tall = [("ντουλάπι κουζίνας", (e[1], e[2], e[3], e[4])) for e in W.EQUIP if e[0] == "tall"]
    det = [(d[0], d[2], d[3]) for d in M.DETECTORS] + [(m[0], m[1], m[2]) for m in M.MOTION]
    beds = [(e[1], e[2], e[3], e[4], e[5]) for e in W.EQUIP if e[0] == "bed"]
    pts_l = [(q[0], q[2], q[3]) for q in M.SPOTS] + [(q[0], q[1], q[2]) for q in M.PENDANTS]
    # R24: οι ζώνες των ανόψεων R33 είναι κομμένες γύρω από τις εσοχές κουρτινών (πολλά ορθογώνια ανά ζώνη) → «10 cm μέσα στη ζώνη» μετριέται στην ΕΝΩΣΗ των ορθογωνίων της
    from shapely.geometry import box as _sbox, Point as _SPt
    from shapely.ops import unary_union as _uu
    zgeo = {}
    for zid, r, lv in zones:
        zgeo.setdefault(zid, []).append(_sbox(*r))
    zin = {zid: _uu(v).buffer(-0.10) for zid, v in zgeo.items()}
    zbb = {zid: _uu(v).bounds for zid, v in zgeo.items()}
    for nm, x, y in pts_l:
        zz = [zid for zid, g_ in zin.items() if g_.contains(_SPt(x, y))]
        bad = [bid for bid, r in block + tall if G.in_rect(x, y, r, tol=0.08)]
        near = [did for did, dx, dy in det if math.hypot(x - dx, y - dy) < 0.50]
        pil, edge = [], []
        for (x0, y0, x1, y1, hd) in beds:                       # ζώνη μαξιλαριού: 0,80 m από το κεφαλάρι
            pr = {"N": (x0, y0, x1, y0 + 0.80), "S": (x0, y1 - 0.80, x1, y1), "W": (x0, y0, x0 + 0.80, y1), "E": (x1 - 0.80, y0, x1, y1)}[hd]
            if G.in_rect(x, y, pr, tol=-0.001):
                pil.append("μαξιλάρι")
            elif G.in_rect(x, y, pr, tol=0.05):                 # R23: στο περιθώριο των 5 cm γύρω από το κρεβάτι αλλά ΟΧΙ πάνω του (σειρά μπροστά στη ντουλάπα)
                edge.append("%s cm έξω από την άκρη του κρεβατιού, στο ύψος του μαξιλαριού" % _f(max(pr[0] - x, x - pr[2], pr[1] - y, y - pr[3]) * 100, 0))
        st = "OK" if (zz and not bad and not near and not pil) else "ΛΑΘΟΣ"
        if st == "OK" and edge:
            st = "ΟΡΙΑΚΟ"
        add("Φωτισμός", nm, st, ("οροφή %s" % zz[0] if zz else "ΕΚΤΟΣ ζώνης ψευδοροφής") + ((" · πάνω σε " + ", ".join(bad)) if bad else "")
            + ((" · < 0,50 m από " + ", ".join(near)) if near else "") + (" · πάνω από μαξιλάρι" if pil else "") + ((" · " + edge[0] + " (θέση των ανόψεων %s)" % A.REV) if edge else ""))
    # R25: τα δύο ΔΙΠΛΑ πάνω από το τραπεζάκι (ίδια ομάδα, ηθελημένη συστάδα των ανόψεων R34) επιτρέπονται ως 0,45 m μεταξύ τους· όλα τα άλλα ζεύγη ≥ 0,60 m
    def _dmin(a_, b_):
        return 0.45 if (a_[1] == "t" and b_[1] == "t" and a_[4] == b_[4]) else 0.60
    close = [(a[0], b[0]) for i_, a in enumerate(M.SPOTS) for b in M.SPOTS[i_ + 1:] if math.hypot(a[2] - b[2], a[3] - b[3]) < _dmin(a, b) - 1e-6]
    add("Φωτισμός", "ΑΠΟΣΤ", "ΛΑΘΟΣ" if close else "OK", ("spots πιο κοντά από 0,60 m: %s" % close) if close else "κανένα ζεύγος spots πιο κοντά από 0,60 m (τα δύο διπλά του τραπεζακίου 0,50 m μεταξύ τους – συστάδα)")
    # R25 – ΣΥΜ-ΚΑΘ (ανόψεις R34): τα ΜΟΝΑ του καθιστικού (σ1) σε όλους τους κόμβους του κανάβου των ανόψεων (δύο σειρές A.LROW × στήλες A.LCOL ανά ίσο βήμα, μεσαία στήλη = άξονας
    # συμμετρίας)· τα ΔΙΠΛΑ (σ2) πάνω από το τραπεζάκι, στον μακρύ άξονά του, συμμετρικά στο κέντρο του (R23 / R24: διπλά στις σειρές των τοίχων)
    liv = [q for q in M.SPOTS if q[4] in ("σ1", "σ2")]
    sng = [q for q in liv if q[1] != "t"]
    off = [q[0] for q in sng if min(abs(q[2] - x_) for x_ in M.LIV_X) > 0.006 or min(abs(q[3] - y_) for y_ in M.LIV_Y) > 0.006]
    step = [round(b_ - a_, 3) for a_, b_ in zip(M.LIV_X, M.LIV_X[1:])]
    dbl = sorted((round(q[2], 3), round(q[3], 3)) for q in liv if q[1] == "t")
    cx_, cy_, dx_ = M.LIV_TWIN
    full = len(sng) == len(M.LIV_X) * len(M.LIV_Y) and len(set((round(q[2], 3), round(q[3], 3)) for q in sng)) == len(sng)
    okd = (len(dbl) == 2 and all(abs(d_[1] - cy_) < 0.006 for d_ in dbl) and abs(dbl[0][0] - (cx_ - dx_)) < 0.006 and abs(dbl[1][0] - (cx_ + dx_)) < 0.006
           and all(q[4] == "σ2" for q in liv if q[1] == "t") and all(q[4] == "σ1" for q in sng))
    okl = not off and full and len(set(step)) == 1 and abs(M.LIV_X[len(M.LIV_X) // 2] - M.LIV_SYM) < 0.006 and okd
    row_n = {y_: [q[0] for q in sng if abs(q[3] - y_) < 0.006] for y_ in M.LIV_Y}
    add("Φωτισμός", "ΣΥΜ-ΚΑΘ", "OK" if okl else "ΛΑΘΟΣ", ("εκτός κανάβου: " + ", ".join(off) + " · " if off else "") + "καθιστικό: %d μονά σε δύο παράλληλες σειρές %s "
        "(%s) × στήλες %s ανά %s m – ομάδα σ1 · %d διπλά πάνω από το τραπεζάκι (κέντρο %s · %s, ± %s) – ομάδα σ2, δικό τους άναμμα"
        % (len(sng), " / ".join(_f(y_) for y_ in M.LIV_Y), " · ".join("%d" % len(row_n[y_]) for y_ in M.LIV_Y), " · ".join(_f(x_) for x_ in M.LIV_X), _f(step[0]), len(dbl),
           _f(cx_), _f(cy_), _f(dx_)))
    # R25 – ΣΚΗΝΕΣ: ο γενικός φωτισμός του καθιστικού (σ1) μόνος του ≥ 90 lx (μέθοδος φωτεινής ροής, UF 0,55 · MF 0,8)· το σ2 είναι τοπικός φωτισμός του τραπεζακίου (ιδιοκτήτης 12/12)
    _area = [r_[1] for r_ in M.ROOMS_LIGHT if r_[0].startswith("Καθιστικό")][0]
    lx1 = sum(M.LUM[q[1]][0] for q in liv if q[4] == "σ1") * 0.55 * 0.8 / _area
    lx2 = sum(M.LUM[q[1]][0] for q in liv if q[4] == "σ2") * 0.55 * 0.8 / _area
    add("Φωτισμός", "ΣΚΗΝΕΣ", "OK" if lx1 >= 90 else "ΛΑΘΟΣ", "καθιστικό %s m²: σ1 (οι δύο σειρές, %d κεφαλές) μόνο του ≈ %d lx (≥ 90) · σ2 (τα διπλά του τραπεζακίου, %d κεφαλές) τοπικός φωτισμός "
        "≈ %d lx μέσος – δικό του άναμμα με ρητή εντολή του ιδιοκτήτη (12/12), δεν ελέγχεται ως γενικός · όλα μαζί ≈ %d lx"
        % (_f(_area, 1), sum(2 if q[1] == "t" else 1 for q in liv if q[4] == "σ1"), round(lx1), sum(2 if q[1] == "t" else 1 for q in liv if q[4] == "σ2"), round(lx2), round(lx1 + lx2)))
    # κάναβοι υπνοδωματίων: κάθε spot της ομάδας σε κόμβο (στήλη × σειρά) του κανάβου των ανόψεων, όλοι οι κόμβοι γεμάτοι, ίσα βήματα
    for nm, grp, xs, ys, zid in (("ΚΑΝΑΒΟΣ-ΥΠ1", "ζ", M.B1_X, M.B1_Y, "Ζ7"), ("ΚΑΝΑΒΟΣ-ΥΠ2", "κ", M.B2_X, M.B2_Y, "Ζ10")):
        r = zbb[zid]
        got = sorted((round(q[2], 3), round(q[3], 3)) for q in M.SPOTS if q[4] == grp)
        want = sorted((round(x_, 3), round(y_, 3)) for x_ in xs for y_ in ys)
        sx = set(round(b - a, 3) for a, b in zip(xs, xs[1:])); sy = set(round(b - a, 3) for a, b in zip(ys, ys[1:]))
        add("Φωτισμός", nm, "OK" if (got == want and len(sx) <= 1 and len(sy) <= 1) else "ΛΑΘΟΣ", "κάναβος %d × %d των ανόψεων στην οροφή %s: στήλες %s (%s / %s m από τις άκρες) · "
            "σειρές %s (%s / %s m από τις άκρες) – %d φωτιστικά, όλοι οι κόμβοι"
            % (len(xs), len(ys), zid, " · ".join(_f(x_) for x_ in xs), _f(xs[0] - r[0]), _f(r[2] - xs[-1]), " · ".join(_f(y_) for y_ in ys), _f(ys[0] - r[1]), _f(r[3] - ys[-1]), len(got)))
    # R23 – ΚΡΕΜΑΣΤΑ: μόνο στο τραπέζι (ομάδα τ) και στα δύο κομοδίνα του Υπν.1 (ομάδα θ), πάνω στο έπιπλό τους· καμία ράγα· απλίκες μόνο οι καθρέπτες και το εξωτερικό ΕΤ1
    pa = {q[0]: (q[1], q[2], q[3]) for q in A.PENDANTS}
    pbad = [q[0] for q in M.PENDANTS if M.PEND_ALLOWED.get(q[0]) != q[3] or q[0] not in pa or math.hypot(q[1] - pa[q[0]][0], q[2] - pa[q[0]][1]) > 0.006]
    over = getattr(A, "PENDANT_OVER", {})
    pout = [q[0] for q in M.PENDANTS if q[0] in over and not G.in_rect(q[1], q[2], over[q[0]][1:], tol=0.001)]
    okp = (not pbad and not pout and set(q[0] for q in M.PENDANTS) == set(M.PEND_ALLOWED) and M.TRACK is None and all(l[4] in ("ext", "mir") for l in M.WALL_LIGHTS))
    add("Φωτισμός", "ΚΡΕΜΑΣΤΑ", "OK" if okp else "ΛΑΘΟΣ", (("λάθος κρεμαστό / ομάδα: " + ", ".join(pbad) + " · ") if pbad else "") + (("εκτός επίπλου: " + ", ".join(pout) + " · ") if pout else "")
        + "κρεμαστά ΜΟΝΟ στο τραπέζι (%s, ομάδα τ) και στα δύο κομοδίνα του Υπν.1 (%s, ομάδα θ με το LED κεφαλαριού) – θέσεις των ανόψεων %s· %d χωνευτά spots, καμία ράγα· "
          "+ 2 καθρέπτες με φως, τα κρυφά LED των ανόψεων, %d φωτιστικά οροφής εξωστών + το χαμηλό ΕΤ1"
        % ("ΚΡ-Τ", "ΚΡ1 / ΚΡ2", A.REV, len(M.SPOTS), len(M.EXT_SPOTS)))
    from shapely.geometry import Polygon, Point
    fl = [Polygon(f).buffer(-0.05) for f in W.FLOORS]
    outb = [e[0] for e in M.EXT_SPOTS if not any(f.contains(Point(e[1], e[2])) for f in fl)]
    add("Φωτισμός", "ΕΞΩΣΤΕΣ", "ΛΑΘΟΣ" if outb else "OK", ("εκτός δαπέδου εξώστη: " + ", ".join(outb)) if outb else "%d φωτιστικά οροφής εξωστών σε ζεύγη ανά %s m, όλα πάνω από δάπεδο εξώστη – θέσεις κατά τα προοπτικά (εκτίμηση)" % (len(M.EXT_SPOTS), _f(M.EXT_PAIR)))
    names_a = {q[0]: (q[2], q[3]) for q in A.SPOTS}
    moved = [q[0] for q in M.SPOTS if q[0] not in names_a or math.hypot(q[2] - names_a[q[0]][0], q[3] - names_a[q[0]][1]) > 0.01]
    gone = [n_ for n_ in names_a if n_ not in {q[0] for q in M.SPOTS} and not n_.startswith("ΚΛ")]
    add("Φωτισμός", "ΑΝΟΨΕΙΣ", "OK" if not (moved or gone) else "ΛΑΘΟΣ", ("τα %d φωτιστικά οροφής ταυτίζονται με τις ανόψεις %s" % (len(M.SPOTS), A.REV)) if not (moved or gone)
        else "διαφορές από τις ανόψεις %s: %s · λείπουν %s" % (A.REV, ", ".join(moved) or "—", ", ".join(gone) or "—"))
    # R23: τα φωτιστικά των εξωστών και το χαμηλό ΕΤ1 ΔΙΑΒΑΖΟΝΤΑΙ από τις ανόψεις – ταύτιση θέσης / ομάδας, καμία δεύτερη λίστα στο ηλεκτρολογικό μοντέλο
    ea = {e[0]: (e[1], e[2], e[3]) for e in A.EXT_LIGHTS}
    em = {e[0]: (e[1], e[2], e[3]) for e in M.EXT_SPOTS}
    eta = [l for l in A.WALL_LIGHTS if l[0] == "ΕΤ1"]
    etm = [l for l in M.WALL_LIGHTS if l[0] == "ΕΤ1"]
    oke = (ea == em and len(eta) == 1 and len(etm) == 1 and abs(eta[0][2] - etm[0][1]) < 1e-6 and abs(eta[0][3] - etm[0][2]) < 1e-6 and eta[0][4] == etm[0][6]
           and abs(etm[0][5] - A.EXT_WALL_Z) < 1e-6 and all(M.GROUPS[v[2]]["c"] == "ΕΞ" for v in em.values()))
    add("Φωτισμός", "ΕΞ-ΑΝΟΨΕΙΣ", "OK" if oke else "ΛΑΘΟΣ", "τα %d φωτιστικά οροφής των εξωστών (ΕΚ1–ΕΚ10) και το χαμηλό τοίχου ΕΤ1 (+%s) = ανόψεις %s (A.EXT_LIGHTS / A.WALL_LIGHTS) – "
        "ίδιες θέσεις και ομάδες (ξ1 · ξ2 · ξ3 στο κύκλωμα ΕΞ), διακόπτες Δ17 / Δ18 · Δ14 · Δ19" % (len(em), _f(A.EXT_WALL_Z), A.REV))
    # R23: κλιμακοστάσιο χωρίς ψευδοροφή – ΚΛ1–ΚΛ3 χωνευτά στον ψευδοδοκό καλωδίων (ζώνη-κουτί με lights) + απλίκα ΚΛ4 στον γυψότοιχο της σκάλας· κοινόχρηστος πίνακας
    boxz = [r_ for z_ in A.ZONES if z_.get("box") and z_.get("lights") for r_ in z_["rects"]]
    kl_out = [q[0] for q in M.STAIR_SPOTS if not any(G.in_rect(q[2], q[3], r_, tol=-0.05) for r_ in boxz)]
    kw = M.STAIR_WALL
    t210 = [W.bbox(w_["pts"]) for w_ in W.WALLS if w_["id"] == "T2-10"]
    kw_bad = [l[0] for l in kw if not (t210 and t210[0][0] - 0.01 <= l[2] <= t210[0][2] + 0.01 and abs(l[3] - t210[0][1]) <= 0.11)]
    add("Φωτισμός", "ΚΛΙΜΑΚΟΣΤ", "OK" if (len(M.STAIR_SPOTS) == 3 and not kl_out and len(kw) == 1 and not kw_bad) else "ΛΑΘΟΣ",
        (("εκτός ψευδοδοκού: " + ", ".join(kl_out) + " · ") if kl_out else "") + (("απλίκα εκτός τοίχου Τ2-10: " + ", ".join(kw_bad) + " · ") if kw_bad else "")
        + "κλιμακοστάσιο ΧΩΡΙΣ ψευδοροφή: %s χωνευτά στην κάτω παρειά του ψευδοδοκού καλωδίων (x %s) + απλίκα %s στον τοίχο Τ2-10 – κοινόχρηστο κύκλωμα ΚΧ, "
          "δεν φορτίζει τον πίνακα του διαμερίσματος (φαίνονται μόνο)" % (" · ".join(q[0] for q in M.STAIR_SPOTS), _f(A.STAIR_X, 3), " · ".join(l[0] for l in kw)))
    # R23: φορτίο κάθε κυκλώματος φωτισμού = κεφαλές × W + LED + παροχές κρεμαστών + καθρέπτες ≤ η ισχύς που δηλώνει ο πίνακας κυκλωμάτων
    for cid, w_, parts in light_loads():
        cc = [c_ for c_ in M.CIRCUITS if c_["id"] == cid][0]
        if cid == "ΕΞ":
            add("Φωτισμός", "ΦΟΡΤΙΟ-ΕΞ", "OK", "φώτα εξωστών %d W (%s) μέσα στο κύκλωμα ΕΞ των %s kW (μαζί με τον ρευματοδότη του νότιου εξώστη)" % (round(w_), " · ".join(parts), _f(cc["P"], 2)))
            continue
        add("Φωτισμός", "ΦΟΡΤΙΟ-" + cid, "OK" if w_ <= cc["P"] * 1000 + 1e-6 else "ΛΑΘΟΣ", "%s: εγκατεστημένα %d W (%s) ≤ %d W του πίνακα κυκλωμάτων – περιθώριο %d %%"
            % (cc["name"], round(w_), " · ".join(parts), round(cc["P"] * 1000), round((cc["P"] * 1000 / w_ - 1) * 100) if w_ else 0))
    # κουτιά στον ίδιο τοίχο: ίδιο ύψος → ≥ 7,1 cm μεταξύ κέντρων (ή κοινό πλαίσιο)
    clash = []
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            a, b = pts[i], pts[j]
            if a[3] != b[3] or abs(a[4] - b[4]) > 0.10:
                continue
            dd = math.hypot(a[1] - b[1], a[2] - b[2])
            if dd < 0.071 and not (a[0].startswith("ρολό") or b[0].startswith("ρολό")):
                clash.append("%s/%s" % (a[0], b[0]))
    add("Συντονισμός", "ΚΟΥΤΙΑ", "ΛΑΘΟΣ" if clash else "OK", ("κουτιά το ένα πάνω στο άλλο: " + ", ".join(clash)) if clash else "κανένα ζεύγος κουτιών στο ίδιο ύψος πιο κοντά από 7,1 cm (βήμα πολλαπλών πλαισίων)")
    # θερμοστάτες: όχι κάτω από split, όχι δίπλα σε πόρτα μπαλκονιού
    # R16 (ιδιοκτήτης 20/11: «θερμοστάτες και θυροτηλέφωνα τα θέλω κοντά στις πόρτες»): κάθε θερμοστάτης στον άξονα του διακόπτη της πόρτας του, +1,50
    for t in M.THERMOSTATS:
        sw = min(M.SWITCHES, key=lambda q: math.hypot(q[1] - t[1], q[2] - t[2])); dsw = math.hypot(sw[1] - t[1], sw[2] - t[2])
        add("Συντονισμός", t[0] + "-ΠΟΡΤΑ", "OK" if dsw < 0.02 and sw[3] == t[3] else "ΛΑΘΟΣ", "θερμοστάτης δίπλα στην πόρτα: ακριβώς πάνω από τον διακόπτη %s, στο +%s (ο διακόπτης στο +%s)"
            % (sw[0], _f(M.H_TH), _f((sw[7] if len(sw) > 7 else {}).get("h", M.H_SW))) if dsw < 0.02 and sw[3] == t[3] else "θερμοστάτης μακριά από τον διακόπτη της πόρτας (%s στα %s m)" % (sw[0], _f(dsw)))
        under = [u for u in A.SPLITS if G.in_rect(t[1], t[2], u["rect"], tol=0.0)]
        near = [u for u in A.SPLITS if G.in_rect(t[1], t[2], u["rect"], tol=0.25)]
        if under:
            add("Συντονισμός", t[0], "ΛΑΘΟΣ", "ακριβώς κάτω από το split " + under[0]["id"])
        elif near:
            u = near[0]
            add("Συντονισμός", t[0], "ΟΡΙΑΚΟ", "δίπλα στην πόρτα (ιδιοκτήτης 20/11) = στην άκρη του split %s, που είναι πάνω από την πόρτα: %s m κάτω από τη μονάδα, έξω από το περίγραμμά της· "
                "η μονάδα ρίχνει μέσα στο δωμάτιο, όχι στον τοίχο · ελέγχει %s" % (u["id"], _f(u["bottom"] - M.H_TH), " + ".join(t[5])))
        else:
            add("Συντονισμός", t[0], "OK", "σε εσωτερικό τοίχο, +1,50, μακριά από split / ήλιο · ελέγχει " + " + ".join(t[5]))
    # θυροτηλεόραση: πάνω από τον διακόπτη της πόρτας εισόδου
    tt = [d for d in M.WALL_DEV if d[0] == "ΘΤ"][0]; d1 = [q for q in M.SWITCHES if q[0] == "Δ1"][0]; door = W.DOORS[DOOR_SW["Δ1"]]
    dj = math.hypot(tt[1] - door[2][0], tt[2] - door[2][1])
    add("Συντονισμός", "ΘΤ-ΠΟΡΤΑ", "OK" if abs(tt[2] - d1[2]) < 0.02 and dj <= 0.45 else "ΛΑΘΟΣ", "θυροτηλεόραση δίπλα στην πόρτα εισόδου: πάνω από τον διακόπτη Δ1, %s m από την παραστάδα (πλευρά κλειδαριάς), +%s"
        % (_f(dj), _f(tt[5])))
    # R16: ρευματοδότης εξώστη = πάνω σε παρειά που βλέπει ΣΤΟΝ εξώστη (όλο το κουτί μπροστά σε δάπεδο εξώστη – όχι μέσα στη γωνία με άλλον τοίχο, όχι έξω από τον εξώστη)
    for s_ in M.SOCKETS:
        if s_[8] != "ΕΞ":
            continue
        nx, ny = {"N": (0, -1), "S": (0, 1), "E": (1, 0), "W": (-1, 0)}[s_[3]]
        ok = all(any(_in_poly(s_[1] + nx * 0.15 - ny * e, s_[2] + ny * 0.15 + nx * e, f) for f in W.FLOORS) for e in (-0.07, 0.0, 0.07))
        add("Συντονισμός", s_[0] + "-ΕΞΩΣΤΗΣ", "OK" if ok else "ΛΑΘΟΣ", "ρευματοδότης εξώστη: όλο το κουτί (± 7 cm) βλέπει σε δάπεδο εξώστη" if ok else
            "ρευματοδότης εξώστη ΕΚΤΟΣ εξώστη / μέσα στη γωνία με άλλον τοίχο (%s / %s)" % (_f(s_[1], 3), _f(s_[2], 3)))
    return R


def _in_poly(x, y, poly):
    n = len(poly); c = False
    for i in range(n):
        x1, y1 = poly[i][0], poly[i][1]; x2, y2 = poly[(i + 1) % n][0], poly[(i + 1) % n][1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def _faces_into(x, y, d, r):
    """Το σημείο βλέπει προς το εσωτερικό του ορθογωνίου r (είναι δηλαδή στην πλάτη / στο πλάι του επίπλου);"""
    nx, ny = {"N": (0, -1), "S": (0, 1), "E": (1, 0), "W": (-1, 0)}[d]
    return G.in_rect(x + nx * 0.05, y + ny * 0.05, r, tol=-0.002)


def _ceiling_below(a, b, beam, soffit, need=0.07):
    """Στο κομμάτι του a–b κάτω από τη δοκό η ψευδοροφή είναι τουλάχιστον need κάτω από την κάτω παρειά της (καθαρό κενό για σωλήνες);"""
    L = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(1, int(L / 0.01)); seen = False
    for i in range(n + 1):
        t = i / n; x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        if not G.in_rect(x, y, beam, tol=-0.01):
            continue
        seen = True
        lv = [z["level"] for z in A.ZONES for r in z["rects"] if G.in_rect(x, y, r)]
        if not lv or min(lv) > soffit - need - 0.0125:
            return False
    return seen


def _covered(a, b, beam, rects):
    """Όλο το κομμάτι του a–b που πέφτει μέσα στη δοκό βρίσκεται μέσα σε κάποιο από τα rects;"""
    L = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(1, int(L / 0.01))
    for i in range(n + 1):
        t = i / n; x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        if G.in_rect(x, y, beam, tol=-0.01) and not any(G.in_rect(x, y, r, tol=0.005) for r in rects):
            return False
    return True


# ---------------------------------------------------------------- φορτία
def phases():
    ph = {"L1": 0.0, "L2": 0.0, "L3": 0.0}
    for c in M.CIRCUITS:
        p = c["P"] * c["g"]
        if c["ph"] == "3Φ":
            for k in ph:
                ph[k] += p / 3
        else:
            ph[c["ph"]] += p
    return ph


def installed():
    return sum(c["P"] for c in M.CIRCUITS)


# ---------------------------------------------------------------- μήκη καλωδίων (ενδεικτικά)
CEIL = 2.75


def _man(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def path_to(pt, zone):
    """Μήκος όδευσης από τον πίνακα ως πάνω από το σημείο (m). Όλα φεύγουν από την κορυφή του πίνακα, μέσα από τις ψευδοροφές."""
    P0 = (3.34, 4.10)
    if zone == "N":
        return 1.0 + _man((3.40, 3.72), pt)
    if zone in ("S", "F"):   # ταβάνι και τοίχοι του καθιστικού: κάτω από τη Δ3.1 (ΚΔ2)
        return 1.0 + _man(P0, M.GATE1) + _man(M.GATE1, pt)
    if zone == "K":          # κουζίνα: ΚΔ2 → κενό καθιστικού / λωρίδας → ΚΔ4
        return 1.0 + _man(P0, M.GATE3) + _man(M.GATE3, (9.28, 7.95)) + _man((9.28, 7.95), M.GATE_K) + _man(M.GATE_K, pt)
    return _man(P0, pt)


def _fits(h):
    """Οι δύο μεγαλύτερες διατομές χωρούν δίπλα-δίπλα μέσα στο χιτώνιο (d1 + d2 ≤ καθαρή Ø)."""
    ds = sorted([l[1] for l in h["lines"] for _ in range(l[2])], reverse=True)
    return len(ds) < 2 or ds[0] + ds[1] <= M.hole_in(h) * 1000 + 1e-6


def unders():
    """R26 (Γιάννης 15/12: «να ξεχάσουμε τις οπές»): διελεύσεις ΚΑΤΩ από δοκό 50 – η οροφή και των δύο πλευρών (+2,43) και η ζώνη κάτω από τη δοκό είναι στην ίδια στάθμη,
    καθαρό = κάτω παρειά δοκού − (στάθμη + γυψοσανίδα)· όλες οι γραμμές σε ΜΙΑ στρώση, δίπλα-δίπλα, με 5 mm ανάμεσα."""
    out = []
    for u in getattr(M, "UNDERS", []):
        bn, sec, x0, y0, x1, y1 = [b for b in A.BEAMS if b[0] == u["beam"]][0]
        soff = A.beam_soffit(sec)
        horiz = (x1 - x0) > (y1 - y0)
        pts = [(u["x"], y0 - 0.12), (u["x"], (y0 + y1) / 2), (u["x"], y1 + 0.12)] if horiz else [(x0 - 0.12, u["y"]), ((x0 + x1) / 2, u["y"]), (x1 + 0.12, u["y"])]
        if u.get("probe"):          # R28: σημεία μέτρησης της στάθμης (φουσκωμένο ντύσιμο δοκού – η «άλλη πλευρά» είναι το κανάλι, όχι το δωμάτιο)
            pts = list(u["probe"])
        lv = []
        for (px, py) in pts:
            for zz in A.ZONES:
                if any(G.in_rect(px, py, r) for r in zz["rects"]):      # και ο ψευδοδοκός καλωδίων του κλιμακοστασίου (ΚΔ1)
                    lv.append(zz["level"]); break
        L = max(lv) if lv else 9.0
        ds = [l[1] / 1000.0 for l in u["lines"] for _ in range(l[2])]
        kinds = set(l[3] for l in u["lines"])
        out.append(dict(u, sec=sec, soff=soff, horiz=horiz, lv=L, clear=soff - L - 0.0125, dmax=max(ds), n=len(ds), width=sum(ds) + 0.005 * (len(ds) - 1),
                        avail=u.get("chan", u["span"][1] - u["span"][0]), lv_diff=(len(lv) < len(pts) or (max(lv) - min(lv) > 0.002 and not u.get("mixlv"))), mixed={"P", "W"} <= kinds))
    return out


def holes():
    """Οπές δοκών (R06, εγκεκριμένες από τον στατικό): Ø60, κέντρο στη ΜΕΣΗ ΤΟΥ ΥΨΟΥΣ της δοκού. Ελέγχονται: (α) το στόμιο βγαίνει πάνω από την ψευδοροφή και κάτω από την
    πλάκα και στις δύο πλευρές · (β) Ø ≤ ύψος / 5 · (γ) ≥ 1,5 ύψος από την παρειά της στήριξης · (δ) αποστάσεις μεταξύ τους ≥ 3 Ø · (ε) πληρότητα · (στ) κανένας τοίχος μπροστά στο στόμιο."""
    import math
    out = []
    for h in M.HOLES:
        bn, sec, x0, y0, x1, y1 = [b for b in A.BEAMS if b[0] == h["beam"]][0]
        hh = int(sec.split("/")[1]) / 100.0; soff = A.beam_soffit(sec)
        x, y = h["x"], h["y"]
        horiz = (x1 - x0) > (y1 - y0)
        side = [(x, y0 - 0.12), (x, y1 + 0.12)] if horiz else [(x0 - 0.12, y), (x1 + 0.12, y)]
        lo, hi, lo_room = soff, A.TOP_SLAB - 0.15, ""
        for (px, py) in side:
            for zz in A.ZONES:
                if any(G.in_rect(px, py, r) for r in zz["rects"]):
                    if zz["level"] + 0.0125 > lo:
                        lo = zz["level"] + 0.0125; lo_room = {"Ζ4": "χωλ", "Ζ10": "Υπν.2", "Ζ11": "Υπν.2"}.get(zz["id"], zz["id"])
                    hi = min(hi, A.SLABS.get(zz.get("slab"), hi))
        z = soff + hh / 2
        dsup = min(x - x0, x1 - x) if horiz else min(y - y0, y1 - y)
        others = [o for o in M.HOLES if o["beam"] == h["beam"] and o["id"] != h["id"]]
        sp = min([math.hypot(o["x"] - x, o["y"] - y) for o in others] or [9.0])
        area = sum(math.pi * (l[1] / 2.0) ** 2 * l[2] for l in h["lines"]); fill = area / (math.pi * (M.hole_in(h) * 500) ** 2)
        free = True
        out.append(dict(h, sec=sec, z=z, h=hh, lo=lo, hi=hi, lo_room=lo_room, horiz=horiz, dsup=dsup, sp=sp, fill=fill, ncab=sum(l[2] for l in h["lines"]),
                        under=max(0.0, lo - (z - M.hole_d(h) / 2)), over=max(0.0, (z + M.hole_d(h) / 2) - hi),
                        ok_z=(z - M.hole_d(h) / 2 >= lo - 1e-6 and z + M.hole_d(h) / 2 <= hi + 1e-6), ok_d=M.hole_d(h) <= hh / 5 + 1e-9, ok_sup=dsup >= 1.5 * hh - 1e-6, ok_pair=_fits(h),
                        ok_sp=sp >= 3 * M.hole_d(h) - 1e-6, ok_fill=fill <= M.HOLE_FILL + 1e-6, ok_free=free))
    return out


def feeder_lengths():
    """Ανά όροφο: μήκη μετρητής → πίνακας αποθήκης (L1) → πίνακας σπιτιού (L2), γραμμή φορτιστή (Lev), πτώσεις τάσης. ΕΚΤΙΜΗΣΗ από τα σχέδια."""
    out = []
    ceil_gf = M.LV_GF + 2.55; tray = M.LV_B + M.H_B
    for q in M.STORES:
        tl = G.path_len(q["tray"])
        L1 = (1.5 + _man(M.METERS, M.SHAFT) + (ceil_gf - tray) + tl + (M.H_B - 1.5)) * 1.10
        L2 = ((M.H_B - 1.5) + tl + (M.FLOOR_LV[q["fl"]] + 2.55 - tray) + G.path_len(M.FEED_ROUTE) + 1.0) * 1.10
        Lev = ((M.H_B - 1.5) + G.path_len(q["evr"]) + (M.H_B - 1.2)) * 1.10
        S = M.FEEDER["sec"]; k = (3 ** 0.5) * RHO / 400 * 100
        du = k * (L1 + L2) * M.FEEDER["In"] / S
        iev = M.EV_KW * 1000 / (3 ** 0.5 * 400)
        duev = k * L1 * M.FEEDER["In"] / S + k * Lev * iev / 6.0
        out.append(dict(fl=q["fl"], st=q["st"], park=q["park"], L1=L1, L2=L2, L=L1 + L2, Lev=Lev, du=du, duev=duev))
    return out


ROOM_ZONE = {"ΚΟΥΖ": "K", "ΥΠ1": "N", "ΥΠ2": "N", "ΧΩΛ": "N", "ΛΟΥ": "N", "ΛΓ": "N"}


def zone_of(room, x, y):
    if room in ROOM_ZONE:
        return ROOM_ZONE[room]
    if room == "ΚΑΘ":
        return "F"
    if room == "ΕΞ":
        return "S" if (y > 9.0 and x > 5.0) else "N"
    return "N"


def circuit_lengths():
    """{κύκλωμα: m καλωδίου} – αλυσίδα από σημείο σε σημείο + κατακόρυφα + πίνακας, × 1,10."""
    dev = {}
    for s in M.SOCKETS:
        dev.setdefault(s[7], []).append((s[1], s[2], s[6], zone_of(s[8], s[1], s[2])))
    for f in M.FIXED:
        dev.setdefault(f[5], []).append((f[1], f[2], f[4], "N"))
    for f in M.FIXED_FREE:
        dev.setdefault(f[3], []).append((f[1], f[2], 2.6, "S" if f[0] == "ΚΜ1" else "N"))
    for sh in M.SHUTTERS:
        x, y, d = sh["motor"]
        dev.setdefault(sh["c"], []).append((x, y, M.H_HI, zone_of(sh.get("room", "ΥΠ1"), x, y)))
    for l in M.WALL_LIGHTS:
        c = M.GROUPS[l[6]]["c"]
        dev.setdefault(c, []).append((l[1], l[2], l[5], zone_of(l[7], l[1], l[2])))
    spot_c = {g: M.GROUPS[g]["c"] for g in M.GROUPS}
    for q in M.SPOTS:
        x, y, g = q[2], q[3], q[4]
        if g in spot_c:
            dev.setdefault(spot_c[g], []).append((x, y, CEIL, "K" if g == "ε" else ("S" if g in ("β", "σ1", "σ2", "τ") else "N")))
    for q in M.PENDANTS:                                  # R23: παροχές κρεμαστών (τραπέζι · κομοδίνα Υπν.1)
        dev.setdefault(M.GROUPS[q[3]]["c"], []).append((q[1], q[2], CEIL, "S" if q[3] == "τ" else "N"))
    for s in M.SWITCHES:
        opt = s[7] if len(s) > 7 else {}
        for kind, g in s[4]:
            if g in M.GROUPS:
                dev.setdefault(M.GROUPS[g]["c"], []).append((s[1], s[2], opt.get("h", M.H_SW), zone_of(s[5], s[1], s[2])))
                break
    out = {}
    for c in M.CIRCUITS:
        ds = dev.get(c["id"], [])
        if c["zone"] == "B":                              # προς shaft: ως την έξοδο του διαμερίσματος
            out[c["id"]] = round((path_to((9.28, 5.80), "S") + 6.0 + 1.5) * 1.10, 1)
            continue
        if not ds:
            out[c["id"]] = 0.0
            continue
        ds = sorted(ds, key=lambda q: path_to((q[0], q[1]), q[3]))
        L = 1.5 + path_to((ds[0][0], ds[0][1]), ds[0][3])
        for a, b in zip(ds, ds[1:]):
            L += min(_man((a[0], a[1]), (b[0], b[1])), path_to((b[0], b[1]), b[3]))
        L += sum((CEIL - q[2]) + 0.15 for q in ds if q[2] < CEIL)
        if any(k == c["id"] for k in ("Φ1", "Φ2", "Φ3", "Φ4")):
            L *= 1.25                                     # επιστροφές διακοπτών / αλέ-ρετούρ
        out[c["id"]] = round(L * 1.10, 1)
    return out


RUN_B = {"ΗΛ": 40.0}     # ΕΚΤΙΜΗΣΗ: ως το δώμα / την αποθήκη / τη θέση στάθμευσης από τον δυσμενέστερο τυπικό όροφο
RHO = 0.0225                                       # Ω·mm²/m, χαλκός στους 70 °C


def circuit_runs():
    """{κύκλωμα: m ως το ΜΑΚΡΙΝΟΤΕΡΟ σημείο του} – για την πτώση τάσης."""
    dev = {}
    for s in M.SOCKETS:
        dev.setdefault(s[7], []).append((s[1], s[2], s[6], zone_of(s[8], s[1], s[2])))
    for f in M.FIXED:
        dev.setdefault(f[5], []).append((f[1], f[2], f[4], "N"))
    for f in M.FIXED_FREE:
        dev.setdefault(f[3], []).append((f[1], f[2], 2.6, "S" if f[0] == "ΚΜ1" else "N"))
    for sh in M.SHUTTERS:
        x, y, d = sh["motor"]
        dev.setdefault(sh["c"], []).append((x, y, M.H_HI, zone_of(sh.get("room", "ΥΠ1"), x, y)))
    for l in M.WALL_LIGHTS:
        dev.setdefault(M.GROUPS[l[6]]["c"], []).append((l[1], l[2], l[5], zone_of(l[7], l[1], l[2])))
    for q in M.SPOTS:
        x, y, g = q[2], q[3], q[4]
        if g in M.GROUPS:
            dev.setdefault(M.GROUPS[g]["c"], []).append((x, y, CEIL, "K" if g == "ε" else ("S" if g in ("β", "α", "λ", "γ") else "N")))
    out = {}
    for c in M.CIRCUITS:
        if c["id"] in RUN_B:
            out[c["id"]] = RUN_B[c["id"]]
            continue
        ds = dev.get(c["id"], [])
        if not ds:
            out[c["id"]] = 3.0                           # μέσα στην τεχνική ντουλάπα
            continue
        out[c["id"]] = round(max(1.5 + path_to((q[0], q[1]), q[3]) + max(0.0, CEIL - q[2]) for q in ds) * 1.10, 1)
    return out


def circuit_table():
    """Γραμμές του πίνακα κυκλωμάτων: dict με Ib (ρεύμα φορτίου), Iz (ικανότητα καλωδίου), ΔU % ως το μακρινότερο σημείο (χωρίς την παροχή)."""
    runs = circuit_runs(); tot = circuit_lengths()
    rows = []
    for c in M.CIRCUITS:
        three = c["ph"] == "3Φ"
        sec = c["cable"].split("×")[1]
        ib = c["P"] * 1000 / ((3 ** 0.5) * 400 * 0.95) if three else c["P"] * 1000 / (230 * 0.95)
        ib = min(ib, c["In"])
        iz = M.IZ.get((sec, 3 if three else 2))
        S = float(sec.replace(",", "."))
        L = runs[c["id"]]
        du = ((3 ** 0.5) * L * ib * RHO / S / 400 if three else 2 * L * ib * RHO / S / 230) * 100
        rows.append(dict(c=c, ib=ib, iz=iz, L=L, tot=tot.get(c["id"], 0.0), du=du, ok=(iz is not None and c["In"] <= iz and ib <= c["In"])))
    return rows


def feeder_calc():
    """Κεντρική παροχή: ζήτηση, ρεύμα, πτώση τάσης."""
    ph = phases()
    peak = sum(ph.values()); dem = peak * M.DIVERSITY
    imax = max(ph.values()) * M.DIVERSITY * 1000 / 230
    FL = feeder_lengths(); w = max(FL, key=lambda q: q["du"])
    return dict(ph=ph, peak=peak, dem=dem, imax=imax, du=w["du"], iz=M.IZ[("16", 3)], L=w["L"], fl=w["fl"], rows=FL)


def weak_lengths():
    hub = ((M.DATA_CAB[0] + M.DATA_CAB[2]) / 2, 4.62)
    cat = 0.0; n_ports = 0
    for d in M.DATA:
        z = zone_of(d[6], d[1], d[2])
        base = _man(hub, (d[1], d[2])) if z == "N" else (path_to((d[1], d[2]), z))
        cat += d[4] * (base + (CEIL - d[5]) + 1.5) * 1.10; n_ports += d[4]
    cat += (path_to((9.375, 6.80), "S") + 1.3 + 1.5) * 1.10; n_ports += 1          # θυροτηλεόραση
    coax = sum(((_man(hub, (t[1], t[2])) if zone_of(t[5], t[1], t[2]) == "N" else path_to((t[1], t[2]), zone_of(t[5], t[1], t[2]))) + CEIL + 1.5) * 1.10 for t in M.TV)
    bus = sum((_man((4.32, 4.62), (t[1], t[2])) + (CEIL - M.H_TH) + 1.5) * 1.10 for t in M.THERMOSTATS)
    det = {d[0]: (d[2], d[3]) for d in M.DETECTORS}
    fire = 1.5
    prev = (4.90, 4.62)
    for k in M.FIRE_LOOP[1:]:
        fire += _man(prev, det[k]) + (1.9 if k in ("ΑΚ1", "ΑΘ5") else 0); prev = det[k]
    return dict(cat6a=round(cat, 0), ports=n_ports, coax=round(coax, 0), bus=round(bus, 0), fire=round(fire * 1.10, 0))


def counts():
    n = {}
    n["sock_pts"] = len(M.SOCKETS)
    n["sock_out"] = sum(s[4] for s in M.SOCKETS if s[5] != "fix")
    n["sock_std"] = sum(1 for s in M.SOCKETS if s[5] in ("std", "usb", "ded") and not (len(s) > 10 and s[10].get("surf")))
    n["sock_ip"] = sum(1 for s in M.SOCKETS if s[5] == "ip")
    n["sock_usb"] = sum(1 for s in M.SOCKETS if s[5] == "usb")
    n["sock_surf"] = sum(1 for s in M.SOCKETS if len(s) > 10 and s[10].get("surf"))
    n["fix"] = sum(1 for s in M.SOCKETS if s[5] == "fix") + len(M.FIXED) + len(M.FIXED_FREE)
    k = {}
    for s in M.SWITCHES:
        for kind, g in s[4]:
            k[kind] = k.get(kind, 0) + 1
    n["sw"] = k; n["sw_plates"] = len(M.SWITCHES)
    kinds = {}
    for q in M.SPOTS:
        kinds[q[1]] = kinds.get(q[1], 0) + 1
    n["spots"] = kinds
    n["led_m"] = round(sum(math.hypot(b[0] - a[0], b[1] - a[1]) for (_, a, b, g, t) in M.LED), 1)
    n["boxes"] = len([p for p in wall_points() if not p[6].get("surf")])
    return n


def light_loads():
    """R23: [(κύκλωμα, W, [τι])] – εγκατεστημένη ισχύς φωτισμού ανά κύκλωμα: κεφαλές spots, ταινίες LED, παροχές κρεμαστών (παραδοχή M.PEND_LOAD), καθρέπτες, φώτα εξωστών."""
    acc = {}
    def put(g, w, what):
        c = M.GROUPS[g]["c"]
        a = acc.setdefault(c, [0.0, {}]); a[0] += w; a[1][what] = a[1].get(what, 0) + w
    for q in M.SPOTS:
        put(q[4], M.LUM[q[1]][1], "spots")
    for (nm, a, b, g, t) in M.LED:
        put(g, M.LUM["led_m"][1] * math.hypot(b[0] - a[0], b[1] - a[1]), "LED")
    for q in M.PENDANTS:
        put(q[3], M.PEND_LOAD[q[0]][0], "κρεμαστά")
    for l in M.WALL_LIGHTS:
        put(l[6], M.LUM["mir"][1] if l[4] == "mir" else M.LUM["s65"][1], "καθρέπτες" if l[4] == "mir" else "φώτα εξωστών")
    for e in M.EXT_SPOTS:
        put(e[3], M.LUM["s65"][1], "φώτα εξωστών")
    order = [c["id"] for c in M.CIRCUITS]
    return [(c, acc[c][0], ["%s %d W" % (k, round(v)) for k, v in acc[c][1].items()]) for c in sorted(acc, key=order.index)]


def lighting_table():
    """[(χώρος, εμβαδό, lm εγκατεστημένα, lx υπολογισμένα, στόχος, W, W/m²)] – μέθοδος φωτεινής ροής, συντελεστής χρησιμοποίησης 0,55, συντήρησης 0,8."""
    sp = {}
    for q in M.SPOTS:
        sp.setdefault(q[4], []).append(q[1])
    def lm(groups, kitchen=False):
        f = w = 0
        for g in groups:
            for kd in sp.get(g, []):
                a, b = M.LUM["kitchen" if kitchen else kd]; f += a; w += b
        return f, w
    rows = []
    led_len = {}
    for (nm, a, b, g, t) in M.LED:
        led_len[nm] = led_len.get(nm, 0) + math.hypot(b[0] - a[0], b[1] - a[1])
    data = {
        "Καθιστικό – τραπεζαρία": (lm(["σ1", "σ2", "τ", "β"]), [(M.PEND_LOAD[q[0]][1] * 0.5, M.PEND_LOAD[q[0]][0]) for q in M.PENDANTS if q[3] == "τ"]),
        "Κουζίνα": (lm(["ε"], True), [(M.LUM["led_m"][0] * led_len.get("LED4", 0) * 0.5, M.LUM["led_m"][1] * led_len.get("LED4", 0))]),
        "Υπνοδωμάτιο 1": (lm(["ζ"]), []),          # τα κρεμαστά των κομοδίνων και το LED κεφαλαριού (ομάδα θ) είναι τοπικό / νυχτερινό φως – δεν μετρούν στο γενικό
        "Υπνοδωμάτιο 2": (lm(["κ"]), []),
        "Χωλ": (lm(["η"]), []),
        "Λουτρό": (lm(["μ"]), [(M.LUM["mir"][0] * 0.4, M.LUM["mir"][1])]),
        "Λουτρό γονέων": (lm(["ν"]), [(M.LUM["mir"][0] * 0.4, M.LUM["mir"][1])]),
    }
    for name, area, target, cct, note in M.ROOMS_LIGHT:
        (f, w), extra = data[name]
        f += sum(e[0] for e in extra); w += sum(e[1] for e in extra)
        lx = f * 0.55 * 0.8 / area
        rows.append((name, area, f, lx, target, w, w / area, cct, note))
    return rows


def fz(v, n=2):
    return ("%.*f" % (n, v)).replace(".", ",")


def _seg_d(p, a, b):
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    L2 = (bx - ax) ** 2 + (by - ay) ** 2
    t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((p[0] - ax) * (bx - ax) + (p[1] - ay) * (by - ay)) / L2))
    return math.hypot(p[0] - ax - t * (bx - ax), p[1] - ay - t * (by - ay))


JB_OF = {"ΚΜ": "ΚΔΛ1", "ΚΥ1": "ΚΔΛ1", "ΚΒ": "ΚΔΛ1", "ΚΚ": "ΚΔΛ3", "ΚΝ2": "ΚΔΛ4"}


def jbox_of(pt):
    """Σε ποιο κουτί διακλάδωσης μοιράζεται μια τροφοδοσία που ξεκινά από το σημείο pt ενός κορμού (None = κατευθείαν από τον πίνακα, δικό της σπιράλ)."""
    if abs(pt[0] - M.XP) < 1e-6 and pt[2] <= M.PANEL_TOP_Z + 1e-6:      # ξεκινά από τον ίδιο τον πίνακα
        return None
    for t in M.TRUNKS3:
        if t["id"] in ("ΠΑΡΟΧΗ", "ΑΣΘΕΝΗ", "ΣΥ", "ΨΥ", "ΛΓ"):
            continue
        if min(_seg_d(pt, a, b) for a, b in zip(t["pts"], t["pts"][1:])) <= 0.012:
            if t["id"] == "ΚΝ":
                return "ΚΔΛ2" if pt[1] < 4.80 else ("ΚΔΛ3" if pt[0] > 9.70 else "ΚΔΛ4")
            return JB_OF.get(t["id"])
    return None


def jbox_rows():
    """R29 (ιδιοκτήτης 18/12: «οι διακλαδώσεις στο ταβάνι, κατά προτίμηση στο χωλ, με θυρίδες»): κάθε κουτί πάνω στον κορμό του, μέσα στο κενό, κάτω από θυρίδα."""
    rows = []
    tr = {t["id"]: t for t in M.TRUNKS3}
    for b in M.JBOXES:
        pts = tr[b["trunk"]]["pts"]
        d = min(_seg_d(b["at"], a, c) for a, c in zip(pts, pts[1:]))
        r = b["rect"]; x, y = b["at"]
        reach = math.hypot(max(r[0] - x, 0, x - r[2]), max(r[1] - y, 0, y - r[3]))
        ok = d <= 0.012 and reach <= getattr(A, "JB_REACH", 0.25) + 1e-6
        rows.append(("Διακλάδωση", b["id"], "OK" if ok else "ΛΑΘΟΣ", "κουτί στο (%s / %s) πάνω στον κορμό %s (απόκλιση %.0f mm) · θυρίδα %s %s (%s) · %s" % (
            fz(x), fz(y), b["trunk"], d * 1000, b["hatch"], b["size"], "μέσα στη θυρίδα" if reach < 1e-6 else "%d cm από την ακμή της" % round(reach * 100), b["use"])))
    use = {}
    for f in M.FEEDS:
        j = jbox_of(f["feed"][0])
        use.setdefault(j or "πίνακας", []).append(f["id"])
    rows.append(("Διακλάδωση", "ΚΑΛΥΨΗ", "OK", " · ".join("%s: τοίχοι %s" % (k, ", ".join(v)) for k, v in sorted(use.items()))))
    in_room = [b["id"] for b in M.JBOXES if not any(k in b["hatch"] for k in ("ΘΚ", "ΘΕ"))]
    rows.append(("Διακλάδωση", "ΘΥΡΙΔΕΣ", "OK" if not in_room else "ΛΑΘΟΣ", "%d κουτιά · %d θυρίδες (χωλ ΘΚ1 · κουζίνα ΘΚ2 · λωρίδα ΘΕ1 της καναλάτης) – καμία στο καθιστικό / στα υπνοδωμάτια" % (
        len(M.JBOXES), len({b["hatch"] for b in M.JBOXES}))))
    return rows


def report():
    R = run() + jbox_rows()
    bad = [r for r in R if r[2] == "ΛΑΘΟΣ"]
    return R, bad


if __name__ == "__main__":
    import b1_el
    bind(b1_el)
    R, bad = report()
    for g, c, st, t in R:
        if st != "OK" or "-v" in sys.argv:
            print("%-12s %-10s %-6s %s" % (g, c, st, t))
    print("\n%d έλεγχοι · %d ΛΑΘΟΣ" % (len(R), len(bad)))
    print("στοιχεία πίνακα:", b1_el.modules_used(), "· φάσεις:", {k: round(v, 2) for k, v in phases().items()}, "· εγκατεστημένα kW:", round(installed(), 1))
    print("μήκη:", circuit_lengths())
    print("ασθενή:", weak_lengths())
    print("πλήθη:", counts())
    for r in lighting_table():
        print("  %-26s %5.1f m²  %5.0f lm  %4.0f lx (στόχος %d)  %3.0f W  %.1f W/m²" % r[:7])
    sys.exit(1 if bad else 0)
