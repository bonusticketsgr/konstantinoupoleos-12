"""Έλεγχος των φύλλων κουζίνας:  python3 kz_check.py  →  «N έλεγχοι · 0 ευρήματα».

(α) το build τρέχει (μέσα του: κάθε όψη καλύπτει όλο το εύρος της, έχει παρειές, άνοιγμα μόνο όπου δηλώνεται, κάθε πρίζα της
    κουζίνας μπαίνει σε ακριβώς μία όψη) · (β) τα κουφώματα έχουν το πλάτος του πίνακα WIN_SIZES των τοιχοποιιών ·
(γ) ποδιά < πρέκι ≤ οροφή · (δ) το μήκος κάθε όψης = άθροισμα των διαστάσεων της αλυσίδας της · (ε) η αποχέτευση
    (στήλες / σωλήνες) είναι μέσα στο απόσπασμα της κάτοψης · (στ) η ενδεικτική διάταξη δεν πέφτει πάνω σε τοίχο / κολόνα.
"""
import os, sys, tempfile
import kz_model as KM
import kz_sheets as S
import build_kouzines as BK
from kz_engine import bbox
from shapely.geometry import box

n = 0; bad = []


def ok(cond, msg):
    global n
    n += 1
    if not cond:
        bad.append(msg)


tmp = os.path.join(tempfile.mkdtemp(), "kz.pdf")
try:
    BK.main(out=tmp); ok(os.path.getsize(tmp) > 20000, "το PDF δεν γράφτηκε")
except AssertionError as e:
    ok(False, "build: %s" % e)
for K in KM.KITCHENS:
    W = K["W"]; sizes = {q[0]: q[1] for q in getattr(W, "WIN_SIZES", [])}
    for i, info in K["wins"].items():
        b = bbox(W.WINS[i]); L = max(b[2] - b[0], b[3] - b[1])
        ok(info["name"] in sizes and abs(sizes[info["name"]] - L) < 0.011, "%s %s: πλάτος %.3f ≠ πίνακα %s" % (K["key"], info["name"], L, sizes.get(info["name"])))
        cl = K["ceil"]((K["room"][0][0] + K["room"][0][2]) / 2, (K["room"][0][1] + K["room"][0][3]) / 2)[0]
        ok(0 <= info["sill"] < info["head"] <= cl + 1e-6, "%s %s: ποδιά / πρέκι / οροφή" % (K["key"], info["name"]))
    for E in K["elevs"]:
        pts = S.breaks(K, E)
        ok(abs((pts[-1] - pts[0]) - (E["u"][1] - E["u"][0])) < 1e-6 and pts == sorted(pts), "%s όψη %s: αλυσίδα" % (K["key"], E["L"]))
    cx0, cy0, cx1, cy1 = K["clip"]
    for st in K["drain"].get("stacks", []):
        ok(cx0 < st[2][0] < cx1 and cy0 < st[2][1] < cy1, "%s: στήλη %s εκτός κάτοψης" % (K["key"], st[0]))
    for pts, lab, at in K["drain"].get("pipes", []):
        ok(all(cx0 <= p[0] <= cx1 and cy0 <= p[1] <= cy1 for p in pts), "%s: σωλήνας εκτός κάτοψης" % K["key"])
    solids = [s for s in S.scene(K).solids if s.kind in ("wall", "col")]
    for it in K["layout"]:
        r = box(*it["r"]).buffer(-0.02)
        hit = [s.id for s in solids if s.poly.intersection(r).area > 4e-4]
        ok(not hit, "%s: διάταξη %s %s πάνω σε %s" % (K["key"], it["kind"], it["r"], hit))
for b in bad:
    print("ΕΥΡΗΜΑ:", b)
print("%d έλεγχοι · %d ευρήματα" % (n, len(bad)))
sys.exit(1 if bad else 0)
