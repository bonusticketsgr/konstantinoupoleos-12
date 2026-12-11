"""Οι κουζίνες του κτηρίου ως ΧΩΡΟΙ (για τον σχεδιασμό της κουζίνας με τον κατασκευαστή): ρυθμίσεις ανά όροφο.

Όλη η γεωμετρία διαβάζεται από τα μοντέλα των τευχών (τοιχοποιίες, ανόψεις, ηλεκτρολογικά)· εδώ ορίζονται μόνο:
ποιο κομμάτι της κάτοψης φαίνεται, από πού κοιτά κάθε όψη, ποδιές / πρέκια κουφωμάτων, η αποχέτευση (όπως το τεύχος
αποχετεύσεων R32) και η θέση κάθε σχεδίου στο φύλλο. Συντεταγμένες σε m μοντέλου (x → ανατολή, y → νότος).
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("toixopoiies", "anopseis", "ilektrologika", "loutra"):
    sys.path.insert(0, os.path.join(HERE, "..", d))

import b1_model as B1, f4_model as F4, gf_model as GF, s_model as SM      # noqa: E402
import b1_anopsi as AB1, f4_anopsi as AF4, gf_anopsi as AGF, s_anopsi as AS   # noqa: E402
import b1_el as EL                                                            # noqa: E402

REV, DATE = "R02", "11/12/2026"       # R02 (11/12/2026): ισόγειο – ο τοίχος της εισόδου ως το 6,55 (τοιχοποιίες ΙΣ R21), W0.03 2,15 = 1,25 σταθερό + 0,90 θύρα· η ακμή της χαμηλής οροφής στο 6,55 · R01: κάθε όψη με το χρώμα της πάνω στην κάτοψη (γραμμή + ετικέτα «ΟΨΗ Χ»)
BASE_H, UPPER_Z0 = 0.90, 1.45          # ενδεικτική διάταξη: πάγκος +0,90 · επάνω ντουλάπια από +1,45 ως την οροφή
PLASTER = "≈ 2 cm ανά παρειά τούβλου / σκυροδέματος – δεν περιλαμβάνονται"


def _in(r, x, y, e=1e-6):
    return r[0] - e <= x <= r[2] + e and r[1] - e <= y <= r[3] + e


def flat_ceil(A):
    """(στάθμη ψευδοροφής, κάτω παρειά πλάκας, άνω στάθμη πλάκας) στο σημείο – από τις ζώνες του τεύχους ανόψεων."""
    def f(x, y):
        best = None
        for z in A.ZONES:
            for r in z["rects"]:
                if _in(r, x, y):
                    ar = (r[2] - r[0]) * (r[3] - r[1])
                    if best is None or ar < best[0]:
                        best = (ar, z)
        if not best:
            return None
        z = best[1]; slab = z.get("slab")
        for rr, nm in z.get("slab_parts", []):
            if _in(rr, x, y):
                slab = nm
        return (z["level"], A.SLABS[slab], A.TOP_SLAB)
    return f


def attic_ceil(x, y):
    h = AS.ceil_at(y)                   # εμφανής κεκλιμένη πλάκα Σ8 (2,20 βόρεια → 2,60 νότια) – καμία ψευδοροφή
    return (h, h, h + 0.26)


def layout(W, A, box, wins=None):
    """Ενδεικτική διάταξη (διακεκομμένη): πάγκοι / στήλες / συσκευές από το EQUIP των τοιχοποιιών + επάνω ντουλάπια των ανόψεων."""
    out = []
    eq = [q for q in W.EQUIP if q[0] in ("rect", "tall", "hob", "sink", "appl") and _in(box, (q[1] + q[3]) / 2, (q[2] + q[4]) / 2)]
    counters = [q for q in eq if q[0] == "rect"]
    for q in eq:
        kind, x0, y0, x1, y1 = q[:5]
        lab = q[5] if len(q) > 5 else ""
        axis = "x" if (x1 - x0) >= (y1 - y0) else "y"
        if kind in ("hob", "sink", "appl"):
            for cq in counters:
                if _in(cq[1:5], (x0 + x1) / 2, (y0 + y1) / 2):
                    axis = "x" if (cq[3] - cq[1]) >= (cq[4] - cq[2]) else "y"
        txt = {"hob": "εστίες", "sink": "νεροχύτης", "appl": "πλ. πιάτων", "tall": (lab or "στήλη").lower().replace("ψυγειο", "ψυγείο")}.get(kind, "")
        txt = txt.replace("φουρνος", "φούρνος").replace("ψυγειο", "ψυγείο").replace("ψυγείο 0,80", "ψυγείο")
        out.append(dict(kind=kind, r=(x0, y0, x1, y1), z0=0.0, z1=None if kind == "tall" else BASE_H, lab=txt, axis=axis))
    for name, r in getattr(A, "TALL", []):
        if "επάνω" in name and _in(box, (r[0] + r[2]) / 2, (r[1] + r[3]) / 2):
            z0 = UPPER_Z0
            for i, info in (wins or {}).items():      # επάνω ντουλάπια μπροστά σε παράθυρο: από το πρέκι του και πάνω
                xs = [q[0] for q in W.WINS[i]]; ys = [q[1] for q in W.WINS[i]]
                if r[0] < max(xs) + 0.45 and r[2] > min(xs) - 0.45 and r[1] < max(ys) + 0.45 and r[3] > min(ys) - 0.45 \
                        and min(r[2], max(xs)) - max(r[0], min(xs)) > -0.01 and min(r[3], max(ys)) - max(r[1], min(ys)) > -0.36:
                    z0 = max(z0, info["head"])
            out.append(dict(kind="upper", r=tuple(r), z0=z0, z1=None, lab="", axis="x" if (r[2] - r[0]) >= (r[3] - r[1]) else "y"))
    return out


_SINK = B1.KITCHEN_SINK
_SINKC = ((_SINK[0] + _SINK[2]) / 2, (_SINK[1] + _SINK[3]) / 2)
_TYP_WINS = lambda p: {8: dict(name="W%s.03" % p, sill=1.03, head=1.53), 4: dict(name="W%s.04" % p, sill=1.03, head=1.53)}
_TYP_COLS = [((13.0, 9.3), "Κ7"), ((9.3, 9.3), "Κ8")]
_TYP_DRAIN = dict(stacks=[("ΑΠ4", "Φ75", (12.87, 9.51), (0.16, 0.36), "l")],
                  pipes=[([_SINKC, (12.60, _SINKC[1]), (12.83, 9.53)], "Φ50 στο δάπεδο", (11.95, 9.66))],
                  marks={"Β": [(_SINKC[1], "Φ50 νεροχύτη → ΑΠ4")]})
_TYP_BOX = (9.40, 7.50, 14.00, 10.30)
_TYP_ELEVS = [
    dict(L="Α", view="N", at=8.40, u=(9.40, 13.869), dim=7.40, mark=(11.55, 8.58), wall="ΒΟΡΕΙΟΣ ΤΟΙΧΟΣ"),
    dict(L="Β", view="E", at=11.20, u=(7.60, 10.17), dim=14.06, mark=(11.90, 8.92), wall="ΑΝΑΤΟΛΙΚΗ ΠΛΕΥΡΑ"),
    dict(L="Γ", view="S", at=8.40, u=(9.40, 13.869), dim=10.42, mark=(11.55, 9.26), wall="ΝΟΤΙΑ ΠΛΕΥΡΑ"),
    dict(L="Δ", view="W", at=11.20, u=(7.60, 10.17), dim=9.20, mark=(11.20, 8.92), wall="ΔΥΤΙΚΗ ΠΛΕΥΡΑ", open="προς καθιστικό"),
]

KITCHENS = [
    # ------------------------------------------------------------------ ΙΣΟΓΕΙΟ (ΙΣ1): κουζίνα Π με νησίδα, ενιαία με το καθιστικό
    dict(key="gf", no="ΚΖ-01", floor="ΙΣΟΓΕΙΟΥ (ΙΣ1)", W=GF, A=AGF, den=30,
         clip=(6.03, 4.80, 9.96, 9.70), room=[(6.60, 5.95, 9.54, 9.125)], pad=0.36,
         wins={6: dict(name="W0.03", sill=0.0, head=2.43, parts=[("F", 1.25), ("D", 0.90)], size="1,25 σταθερό + 0,90 θύρα × 2,43")},
         cols=[((9.3, 9.3), "Κ8"), ((9.5, 4.0), "Κ3")], ceil=flat_ceil(AGF), box=(6.40, 5.90, 9.60, 9.20),
         elevs=[dict(L="Α", view="N", at=7.90, u=(6.45, 9.70), dim=5.66, mark=(8.22, 7.55), wall="ΒΟΡΕΙΑ ΠΛΕΥΡΑ (τοίχος WC)"),
                dict(L="Β", view="E", at=8.00, u=(5.85, 9.10), dim=9.84, mark=(8.62, 7.86), wall="ΑΝΑΤΟΛΙΚΟΣ ΤΟΙΧΟΣ (προς χωλ κτηρίου)", ignore=("T3-10",)),
                dict(L="Γ", view="S", at=7.90, u=(6.10, 9.70), dim=9.60, mark=(7.85, 8.02), wall="ΝΟΤΙΑ ΟΨΗ")],
         pos={"plan": (26, 806), "key": (26, 322), "Α": (437, 496), "Γ": (798, 496), "Β": (437, 132), "facts": (812, 440)},
         key_cols=2, key_colw=186, facts_w=300,
         name_at=(8.22, 6.78), area="≈ 9,3 m² · ενιαία με το καθιστικό", level="+0,42",
         drain=dict(stacks=[("πτώση", "Φ100", (9.29, 5.74), (-0.14, -0.30), "r")],
                    pipes=[([(9.29, 8.10), (9.29, 5.80)], "Φ50 στο δάπεδο", (9.18, 7.05))],
                    marks={"Α": [(9.29, "Φ50 νεροχύτη → πτώση WC")]}),
         drain_txt="νεροχύτης Φ50 στο δάπεδο (κάτω από τα ερμάρια) → κοινή πτώση Φ100 με το WC",
         floors="ισόγειο ΙΣ1", fill="12 cm με ενδοδαπέδια", sockets=[],
         base="Τοιχοποιίες ισογείου %s · ανόψεις ισογείου %s · αποχετεύσεις R32" % (GF.REV, AGF.REV)),
    # ------------------------------------------------------------------ Α΄ · Β΄ · Γ΄ (τυπικός όροφος)
    dict(key="b1", no="ΚΖ-02", floor="Α΄ · Β΄ · Γ΄ ΟΡΟΦΟΥ", W=B1, A=AB1, den=30,
         clip=(9.02, 7.22, 14.22, 10.60), room=[(9.40, 7.70, 13.759, 9.15), (9.699, 9.15, 12.699, 10.06)], pad=0.30,
         wins=_TYP_WINS("2"), cols=_TYP_COLS, ceil=flat_ceil(AB1), box=_TYP_BOX, elevs=_TYP_ELEVS,
         pos={"plan": (28, 806), "Α": (566, 486), "legend": (1030, 806), "Β": (64, 128), "Γ": (402, 128), "Δ": (880, 128)},
         name_at=(11.20, 8.20), area=dict(B1.ROOMS and [(r[0], r[1]) for r in B1.ROOMS if r[0] == "ΚΟΥΖΙΝΑ"]).get("ΚΟΥΖΙΝΑ", ""), level="+3,77 · +6,87 · +9,97",
         drain=_TYP_DRAIN, drain_txt="στήλη ΑΠ4 Φ75 στη νότια παρειά της Κ7 · νεροχύτης Φ50 στο δάπεδο μέσα από τον Τ4-09",
         floors="Α΄ · Β΄ · Γ΄ (ίδια κουζίνα)", fill="12 cm με ενδοδαπέδια",
         sockets=[s for s in EL.SOCKETS if 9.5 <= s[1] <= 13.9 and 7.6 <= s[2] <= 10.2],
         base="Τοιχοποιίες Β1 %s · ανόψεις Β1 %s · ηλεκτρολογικά %s · αποχετεύσεις R32" % (B1.REV, AB1.REV, EL.REV)),
    # ------------------------------------------------------------------ Δ΄ (κάτω επίπεδο μεζονέτας Δ1)
    dict(key="f4", no="ΚΖ-03", floor="Δ΄ ΟΡΟΦΟΥ (Δ1)", W=F4, A=AF4, den=30,
         clip=(9.02, 7.00, 14.22, 10.60), room=[(9.40, 7.70, 13.759, 9.15), (9.699, 9.15, 12.699, 10.06)], pad=0.30,
         wins=_TYP_WINS("4"), cols=_TYP_COLS, ceil=flat_ceil(AF4), box=_TYP_BOX, elevs=_TYP_ELEVS,
         pos={"plan": (28, 806), "Α": (566, 486), "legend": (1030, 806), "Β": (64, 128), "Γ": (402, 128), "Δ": (880, 128)},
         name_at=(11.20, 8.20), area="≈ 8,7 m² με τα έρκερ", level="+13,07",
         drain=_TYP_DRAIN, drain_txt="στήλη ΑΠ4 Φ75 στη νότια παρειά της Κ7 · νεροχύτης Φ50 στο δάπεδο μέσα από τον Τ4-09",
         floors="Δ΄ (μεζονέτα Δ1)", fill="12 cm με ενδοδαπέδια", sockets=[],
         far_txt={"T6A-02": "ξεκίνημα σκάλας προς σοφίτα"},
         base="Τοιχοποιίες Δ΄ %s · ανόψεις Δ΄ %s · αποχετεύσεις R32" % (F4.REV, AF4.REV)),
    # ------------------------------------------------------------------ ΣΟΦΙΤΑ: kitchenette 1,65 στο καθιστικό
    dict(key="s", no="ΚΖ-04", floor="ΣΟΦΙΤΑΣ – KITCHENETTE (Δ1)", W=SM, A=AS, den=20,
         clip=(6.18, 2.72, 8.72, 4.52), room=[(6.60, 3.18, 8.25, 3.78)], pad=0.22,
         wins={}, cols=[], ceil=attic_ceil, ceil_mode="face", box=(6.55, 3.10, 8.30, 3.85), exposed=True,
         elevs=[dict(L="Α", view="N", at=3.50, u=(6.50, 8.35), dim=2.93, mark=(7.42, 3.98), wall="ΤΟΙΧΟΣ ΠΛΑΤΗΣ (προς λουτρό)"),
                dict(L="Β", view="E", at=7.40, u=(3.08, 3.78), dim=8.52, mark=(7.86, 4.10), wall="ΑΝΑΤΟΛΙΚΟ ΠΛΑΪΝΟ (προς WC)"),
                dict(L="Δ", view="W", at=7.40, u=(3.08, 3.85), dim=6.36, mark=(6.98, 4.10), wall="ΔΥΤΙΚΟ ΠΛΑΪΝΟ (προς Υπν.)")],
         pos={"plan": (30, 806), "Α": (500, 290), "Β": (850, 290), "Δ": (1025, 290), "key": (30, 520), "facts": (30, 410)},
         key_cols=2, key_colw=186, facts_w=340, height_txt="εμφανής κεκλιμένη πλάκα (χωρίς ψευδοροφή): 2,38 στον τοίχο πλάτης → 2,42 στο μέτωπο",
         name_at=(7.42, 4.30), area="εσοχή 1,65 × 0,60", level="+16,25",
         drain=dict(stacks=[], pipes=[([(6.85, 3.40), (6.85, 2.74)], "Φ50 στο γέμισμα → ΠΣ-Σ1 (λουτρό)", (6.74, 3.00))],
                    marks={"Α": [(6.85, "Φ50 → πατοσίφωνο ΠΣ-Σ1")]}),
         drain_txt="Φ50 μέσα στο γέμισμα 20 cm, μέσα από τον Τ2-07 → πατοσίφωνο ΠΣ-Σ1 του λουτρού (2,8 m, 2 %)",
         floors="σοφίτα (μεζονέτα Δ1)", fill="20 cm · δάπεδο ξύλο", sockets=[],
         base="Τοιχοποιίες σοφίτας %s · ανόψη σοφίτας %s · αποχετεύσεις R32" % (SM.REV, AS.REV)),
]
for K in KITCHENS:
    K["layout"] = layout(K["W"], K["A"], K["box"], K["wins"])
