"""ΕΝΙΑΙΟ τεύχος τοιχοποιιών ΙΣΟΓΕΙΟΥ (νησίδα) + Β΄ ΟΡΟΦΟΥ (Β1) – Γιάννης 07/11/2026: «δώσ' μου σε ένα pdf τοιχοποιίες ισογείου και
Β ορόφου (ισόγειο με νησίδα μόνο) … το τελευταίο φύλλο περιεκτικό, τόσα τετραγωνικά τοίχοι σε κάθε όροφο χωριστά».
Φύλλα (07/11 βράδυ): Τ-01 κάτοψη ισογείου · Τ-02 κάτοψη Α΄/Β΄/Γ΄ (Β1) · Τ-03 κάτοψη Δ΄ · Τ-04 κάτοψη σοφίτας · Τ-05 είδη τοιχοποιιών (όλοι οι όροφοι, μία σελίδα) · Τ-06 προμέτρηση ανά όροφο.
R35 (27/11): + Τ-08 τετραγωνικά ΑΝΑ ΤΟΙΧΟ (sheet_walls.py) στο τέλος – ο αριθμός φύλλων (TOTAL) υπολογίζεται από τη σελιδοποίησή του.
(Το φύλλο περιβάλλοντος χώρου 1:100 του ισογείου δεν τυπώνεται πια.)
Χρήση: python3 build_all.py [out.pdf]"""
import sys, os
import b1_model as B
import gf_model as G
import s_model as S
import f4_model as F
import b_model as Y
from draw import new_canvas
import sheet_t01, sheet_t02, quantities
from sheet_t05 import sheet_t05
from sheet_walls import sheet_walls, n_pages


def use(model):
    """Τα φύλλα γράφτηκαν με `import b1_model as M` – εδώ αλλάζει το μοντέλο ανά φύλλο."""
    for mod in (sheet_t01, sheet_t02, quantities):
        mod.M = model
    sheet_t01.OX, sheet_t01.OY = getattr(model, "OX", 309.5), getattr(model, "OY", 99.8)


HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    HERE, "..", "..", "ΚΩΝΣΤΑΝΤΙΝΟΥΠΟΛΕΩΣ_12_ΑΡΓΥΡΟΥΠΟΛΗ", "ΤΟΙΧΟΠΟΙΙΕΣ",
    "ΤΟΙΧΟΠΟΙΙΕΣ_ΥΠΟΓΕΙΟ_%s_ΙΣΟΓΕΙΟ_%s_Β1_%s_Δ_%s_ΣΟΦΙΤΑ_%s.pdf" % (Y.REV, G.REV, B.REV, F.REV, S.REV))
c = new_canvas(OUT, "Τοιχοποιίες υπογείου %s + ισογείου %s + Β1 %s + Δ΄ %s + σοφίτας %s" % (Y.REV, G.REV, B.REV, F.REV, S.REV))
c.setPageCompression(1)
# R25 / Δ R02 (Γιάννης 07/11): «κατόψεις στις πρώτες σελίδες, μετά είδη τοιχοποιιών μία σελίδα και μετά η προμέτρηση»
# 07/11 βράδυ: + ΥΠΟΓΕΙΟ (b_model) ως πρώτο φύλλο
# R36 (27/11 βράδυ): ανά όροφο κάτοψη + φύλλα ΧΑΡΑΞΗΣ (τούβλα / γυψοσανίδες – ή ένα κοινό όταν η μία φάση έχει < 3 τοίχους),
# μετά είδη, προμέτρηση, m² ανά τοίχο. Η αρίθμηση των φύλλων και οι παραπομπές υπολογίζονται εδώ.
from sheet_xaraxi import sheet_xaraxi, phases_for
# R38 (10/12/2026 – Γιάννης: «στις τοιχοποιίες να είναι όλα σε μια κάτοψη, όλοι οι τύποι, και να μπουν και εκεί κάποιες τομές»):
# ανά όροφο ΜΙΑ κάτοψη με όλα τα είδη (τα φύλλα «χάραξη τούβλων» / «χάραξη γυψοσανίδων» δεν τυπώνονται – SHOW_XARAXI) + φύλλα ΤΥΠΙΚΩΝ ΤΟΜΩΝ,
# κομμένων από τα ίδια μοντέλα (code/anopseis/tomes.py: τοίχοι από εδώ, πλάκες / δοκοί / ψευδοροφές από τα μοντέλα των ανόψεων).
# Το υπόγειο δεν έχει μοντέλο φέροντα οργανισμού (ούτε ψευδοροφή) → χωρίς φύλλο τομών.
SHOW_XARAXI = False
sys.path.insert(0, os.path.join(HERE, "..", "anopseis"))
import importlib
import tomes
ANOPSI = {id(G): "gf_anopsi", id(B): "b1_anopsi", id(F): "f4_anopsi", id(S): "s_anopsi"}
MODELS = [Y, G, B, F, S]


def wall_sections(M_):
    """[(A, [specs])] – ένα στοιχείο ανά φύλλο τομών του ορόφου."""
    if id(M_) not in ANOPSI:
        return []
    A = importlib.import_module(ANOPSI[id(M_)])
    ids = {sp["id"]: sp for sp in A.SECTIONS}
    return [(A, [ids[i] for i in grp]) for grp in getattr(A, "SECTION_SHEETS_WALL", getattr(A, "SECTION_SHEETS", []))]


seq = []                                   # [("plan", M) | ("xar", M, phase) | ("sec", M, A, specs)]
for M_ in MODELS:
    seq.append(("plan", M_))
    if SHOW_XARAXI:
        for ph in phases_for(M_):
            seq.append(("xar", M_, ph))
    for A_, specs in wall_sections(M_):
        seq.append(("sec", M_, A_, specs))
    if M_ is B:
        seq.append(("lou", M_))          # R48: όψεις / τομές των τοίχων των λουτρών καθ' ύψος (τυπικός όροφος + Δ΄)
n_plan = len(seq)
TOTAL = n_plan + 3 - 1 + n_pages(MODELS)   # + είδη + προμέτρηση + φύλλα ανά τοίχο
NO = lambda k: "Τ-%02d" % k
plan_no, sec_no = {}, {}
for k, item in enumerate(seq, 1):
    if item[0] == "plan":
        plan_no[id(item[1])] = NO(k)
    elif item[0] == "sec":
        sec_no.setdefault(id(item[1]), []).append(NO(k))
    elif item[0] == "lou":
        LOU_NO = NO(k)
for k, item in enumerate(seq, 1):
    if item[0] == "plan":
        M_ = item[1]
        use(M_)
        secs = [sp for _, specs in wall_sections(M_) for sp in specs]
        sheet_t01.SECTION_MARKS = (lambda v, secs=secs: tomes.mark_sections(v, secs, size=7.5, only_ends=True)) if secs else None
        # 11/12/2026 (Γιάννης: «όταν είναι περασιά με δοκάρι, η μία γυψοσανίδα του τοίχου θα περνά μπροστά από το δοκάρι»): κουκκίδες στην παρειά
        A_ = importlib.import_module(ANOPSI[id(M_)]) if id(M_) in ANOPSI else None
        has_flush = bool(A_ and tomes.flush_faces(A_))
        sheet_t01.PRE_LABELS = (lambda v, A_=A_: tomes.mark_flush(v, A_)) if has_flush else None
        sheet_t01.KEY_EXTRA = [(tomes.flush_key, "Παρειά περασιά με δοκό: το εξωτερικό φύλλο περνά μπροστά από τη δοκό")] if has_flush else []
        sheet_t01.REFS = {"types": NO(n_plan + 1), "qty": NO(n_plan + 2), "walls": NO(n_plan + 3), "sections": " · ".join(sec_no.get(id(M_), []) + ([LOU_NO + " (τοίχοι λουτρών)"] if M_ in (B, F) else []))}
        sheet_t01.sheet_t01(c, NO(k), total=TOTAL); c.showPage()
    elif item[0] == "lou":
        import sheet_loutra
        sheet_loutra.sheet_loutra(c, NO(k), "Β1 %s · Δ΄ %s" % (B.REV, F.REV), B.DATE, total=TOTAL, plans="%s · %s" % (plan_no[id(B)], plan_no[id(F)]),
                                  base="Μοντέλο λουτρών %s (code/loutra) · τοιχοποιίες Β1 %s / Δ΄ %s" % (sheet_loutra.LT.REV, B.REV, F.REV))
        c.showPage()
    elif item[0] == "xar":
        use(item[1]); sheet_xaraxi(c, item[1], item[2], NO(k), total=TOTAL, plan_ref=plan_no[id(item[1])]); c.showPage()
    else:
        _, M_, A_, specs = item
        use(M_)
        tomes.sheet_sections(c, A_, NO(k), specs, mode="wall", total=TOTAL,
                             theme="ΤΟΙΧΟΠΟΙΙΕΣ – ΤΥΠΙΚΕΣ ΤΟΜΕΣ " + " · ".join(sp["id"] for sp in specs),
                             sub="Από πού ως πού χτίζεται κάθε τοίχος · ύψος · πρέκια / ποδιές · κάτοψη: %s" % plan_no[id(M_)],
                             floor=M_.SHEET["floor"], base=M_.SHEET["base"], rev=M_.REV, date=M_.DATE,
                             key_plan=tomes.key_plan_fn(A_, sheet_t01, specs))
        c.showPage()
sheet_t01.SECTION_MARKS = None; sheet_t01.PRE_LABELS = None; sheet_t01.KEY_EXTRA = []
DATE_ALL = max((m.DATE for m in MODELS), key=lambda d: d.split("/")[::-1])   # ημερομηνία της νεότερης αναθεώρησης
REVS = "ΥΠ %s · ΙΣ %s · Β1 %s · Δ %s · ΣΟΦ %s" % (Y.REV, G.REV, B.REV, F.REV, S.REV)
PLANS = "%s…%s" % (NO(1), NO(n_plan))
use(B); sheet_t02.sheet_t02_all(c, MODELS, NO(n_plan + 1), REVS, DATE_ALL, total=TOTAL, plans=PLANS); c.showPage()
sheet_t05(c, MODELS, NO(n_plan + 2), REVS, DATE_ALL, total=TOTAL, plans=PLANS, types_no=NO(n_plan + 1)); c.showPage()
sheet_walls(c, MODELS, n_plan + 3, REVS, DATE_ALL, total=TOTAL, plans=PLANS, types_no=NO(n_plan + 1), qty_no=NO(n_plan + 2))
c.save()
print("OK", os.path.abspath(OUT), "φύλλα:", TOTAL)
