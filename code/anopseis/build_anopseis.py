"""Ανόψεις οροφής – ΤΡΙΑ τεύχη από τα ίδια μοντέλα (ισόγειο · Α΄/Β΄/Γ΄ · Δ΄ · σοφίτα) – Γιάννης 11/12/2026: «από τις ανόψεις βγάλε, είπαμε,
φωτισμό και κλιματισμό»:
  ΑΝΟΨΕΙΣ/ΑΝΟΨΕΙΣ_<όροφοι + αναθεωρήσεις>.pdf                      ΑΝ-xx  ανά όροφο: ΣΤΑΘΜΕΣ ΓΥΨΟΣΑΝΙΔΑΣ + ΤΥΠΙΚΕΣ ΤΟΜΕΣ (τίποτα άλλο)
  ΚΛΙΜΑΤΙΣΜΟΣ/ΚΛΙΜΑΤΙΣΜΟΣ_<…>.pdf                                  ΚΛ-xx  ανά όροφο: μονάδες · στόμια · θυρίδες · σωλήνες
  ΦΩΤΙΣΜΟΣ/ΦΩΤΙΣΜΟΣ_ΠΥΡΑΝΙΧΝΕΥΣΗ_<…>.pdf                           ΦΩ-xx  ανά όροφο: φωτιστικά · ανιχνευτές (+ σοφίτα: αναμονές καλωδίων στην πλάκα)
Το υπόγειο δεν έχει ψευδοροφή.
Χρήση: python3 build_anopseis.py            → και τα τρία τεύχη
       python3 build_anopseis.py f4 out.pdf → μόνο το τεύχος ανόψεων ενός ορόφου (gf | a1 | b1 | f4 | s)
Πριν από κάθε παραδοτέο: python3 checks.py <όροφος> → 0 ΑΠΟΚΛΙΣΕΙΣ (το build σταματά αν υπάρχει απόκλιση)."""
import importlib, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "toixopoiies"))
import checks
import sheets
from draw import new_canvas

# R36 (Γιάννης 16/12/2026: «στον Α΄ όροφο είδες την πλάκα αλλά δεν έκανες τίποτα»): ο Α΄ (a1 – Π8 h24, καθιστικό +2,64) έχει ΔΙΚΑ ΤΟΥ φύλλα στάθμεων /
# τομών / κλιματισμού· τα φύλλα του b1 είναι Β΄ · Γ΄. Ο φωτισμός είναι ίδιος και στους τρεις → ένα φύλλο «Α΄ · Β΄ · Γ΄» (SHEET_FLOOR_ALL).
# Στο όνομα του αρχείου ο Α΄ δεν γράφεται χωριστά (έχει την αναθεώρηση του Β1).
ORDER = [("gf", "ΙΣΟΓΕΙΟ"), ("a1", "Α"), ("b1", "Β1"), ("f4", "Δ"), ("s", "ΣΟΦΙΤΑ")]
SKIP = {"light_sheets": {"a1"}}
ROOT = os.path.join(HERE, "..", "..", "ΚΩΝΣΤΑΝΤΙΝΟΥΠΟΛΕΩΣ_12_ΑΡΓΥΡΟΥΠΟΛΗ")
OUTDIR = os.path.join(ROOT, "ΑΝΟΨΕΙΣ")
# (φάκελος, πρόθεμα αρχείου, πρόθεμα φύλλου, τίτλος PDF, ποια φύλλα)
BOOKS = [("ΑΝΟΨΕΙΣ", "ΑΝΟΨΕΙΣ", "ΑΝ", "Ανόψεις οροφής – στάθμες γυψοσανίδας και τυπικές τομές – Κωνσταντινουπόλεως 12", "sheets_for"),
         ("ΚΛΙΜΑΤΙΣΜΟΣ", "ΚΛΙΜΑΤΙΣΜΟΣ", "ΚΛ", "Κλιματισμός – κατόψεις οροφής – Κωνσταντινουπόλεως 12", "ac_sheets"),
         ("ΦΩΤΙΣΜΟΣ", "ΦΩΤΙΣΜΟΣ_ΠΥΡΑΝΙΧΝΕΥΣΗ", "ΦΩ", "Φωτισμός – πυρανίχνευση – κατόψεις οροφής – Κωνσταντινουπόλεως 12", "light_sheets")]


def models(keys):
    out = []
    for k in keys:
        m = importlib.import_module(checks.MODELS[k])
        sheets.bind(m)
        rows = checks.run()
        bad = [r for r in rows if r[5] == "ΑΠΟΚΛΙΣΗ"]
        if bad:
            for r in bad:
                print("ΑΠΟΚΛΙΣΗ", k, r)
            sys.exit("Υπάρχουν αποκλίσεις στο %s – διόρθωσε το μοντέλο πριν το παραδοτέο." % k)
        out.append((k, m, len(rows)))
    return out


def book(ms, out, title, prefix, which, verbose=False):
    c = new_canvas(out, title)
    c.setPageCompression(1)
    n = 0
    for k, m, nrows in ms:
        if k in SKIP.get(which, ()):
            continue
        swap = which == "light_sheets" and hasattr(m, "SHEET_FLOOR_ALL")
        if swap:
            saved = (m.SHEET_FLOOR, m.FLOOR_SHORT)
            m.SHEET_FLOOR, m.FLOOR_SHORT = m.SHEET_FLOOR_ALL, m.FLOOR_SHORT_ALL
        sheets.bind(m)
        if which == "sheets_for":
            ns = sheets.n_section_sheets()
            sheets.SEC_REF = " · ".join("%s-%02d" % (prefix, n + 2 + i) for i in range(ns))      # τα φύλλα τομών ακολουθούν το φύλλο σταθμών
        for fn in getattr(sheets, which)():
            n += 1
            fn(c, "%s-%02d" % (prefix, n)); c.showPage()
        if swap:
            m.SHEET_FLOOR, m.FLOOR_SHORT = saved
        if verbose:
            print("  %-3s %-45s %d έλεγχοι" % (k, m.SHEET_FLOOR, nrows))
    c.save()
    print("OK", os.path.abspath(out), "· φύλλα", n)


if __name__ == "__main__":
    keys = [sys.argv[1]] if len(sys.argv) > 1 else [k for k, _ in ORDER]
    ms = models(keys)
    name = "_".join("%s_%s" % (lab, importlib.import_module(checks.MODELS[k]).REV) for k, lab in ORDER if k in keys and k != "a1")
    if len(sys.argv) > 2:
        book(ms, sys.argv[2], BOOKS[0][3], BOOKS[0][2], BOOKS[0][4], verbose=True)
    else:
        for i, (folder, fname, prefix, title, which) in enumerate(BOOKS):
            os.makedirs(os.path.join(ROOT, folder), exist_ok=True)
            book(ms, os.path.join(ROOT, folder, "%s_%s.pdf" % (fname, name)), title, prefix, which, verbose=(i == 0))
