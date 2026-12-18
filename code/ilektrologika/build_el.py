"""Τεύχος ηλεκτρολογικής μελέτης εφαρμογής – Β1 (τυπικός όροφος Α΄ · Β΄ · Γ΄).

    python3 build_el.py [out.pdf]

Τρέχει πρώτα τους ελέγχους (el_checks.py) ΚΑΙ τον ανεξάρτητο γεωμετρικό έλεγχο των περασμάτων (el_audit.py) – σταματά αν υπάρχει ΛΑΘΟΣ / εύρημα – και μετά τυπώνει τα φύλλα ΗΛ-01 … ΗΛ-15 (el_sheets.py, el_det.py, el_docs.py).
R27: ο έλεγχος el_audit τρέχει ΚΑΙ με τις πλάκες του Α΄ (el_audit.py --a1 – ανόψεις a1_anopsi).
R25: τα ΑΣΘΕΝΗ μόνο στο φύλλο ΗΛ-11 (M.SHOW_WEAK = False – el_sheets.weak_paths(): η διαδρομή κάθε λήψης από το κέντρο ασθενών)· τα φύλλα ΗΛ-01 … ΗΛ-10, ΗΛ-15 μόνο ισχυρά.
R22: ΗΛ-06 γενική κάτοψη περασμάτων 1:50 + ΗΛ-07 … ΗΛ-10 τέσσερις μεγεθύνσεις 1:25 που γεμίζουν το φύλλο (ΒΔ · ΒΑ · ΝΔ · ΝΑ) – όλες από το el_sheets.plan_paths().
R21: ΜΟΝΟ ΚΑΤΟΨΕΙΣ – με SHOW_SECTIONS = False δεν τυπώνονται οι τομές περασμάτων, το κατακόρυφο διάγραμμα, τα κατεβάσματα (el_drops.py) και οι όψεις τοίχων (el_elev.py)·
(το φύλλο του κούτελου el_kout.py είναι ΑΚΥΡΟ από το R23 – το κούτελο του Υπν.2 καταργήθηκε). ΗΛ-06 γενική κάτοψη περασμάτων 1:50 + ΗΛ-07 / 08 / 09 μεγεθύνσεις (βόρεια ζώνη · σαλόνι – εξώστες · κουζίνα – είσοδος).
    --NN = μόνο το φύλλο NN (π.χ. --02 --03)."""
import os, sys
import b1_el as M
import el_checks as CK
import el_draw as D
from el_draw import P

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else os.path.join(
    HERE, "..", "..", "ΚΩΝΣΤΑΝΤΙΝΟΥΠΟΛΕΩΣ_12_ΑΡΓΥΡΟΥΠΟΛΗ", "ΗΛΕΚΤΡΟΛΟΓΙΚΑ", "ΗΛΕΚΤΡΟΛΟΓΙΚΑ_Β1_ΤΥΠΙΚΟΣ_ΟΡΟΦΟΣ_%s.pdf" % M.REV)


def main():
    CK.bind(M)
    R, bad = CK.report()
    for g, c, st, t in R:
        if st != "OK":
            print("%-12s %-10s %-6s %s" % (g, c, st, t))
    print("%d έλεγχοι · %d ΛΑΘΟΣ" % (len(R), len(bad)))
    if bad:
        sys.exit(1)
    import el_audit as AU
    AU.bind(M)
    RA, badA = AU.report()
    for g, c, st, t in RA:
        if st != "OK":
            print("%-10s %-18s %-6s %s" % (g, c, st, t))
    print("γεωμετρικός έλεγχος περασμάτων (el_audit): %d έλεγχοι · %d ευρήματα" % (len(RA), len(badA)))
    if badA:
        sys.exit(1)
    # R27: ο ίδιος γεωμετρικός έλεγχος με τις πλάκες του Α΄ (a1_anopsi: Π8 h24 – καθιστικό +2,64) – ξεχωριστή διεργασία, για να φορτωθούν οι ανόψεις του Α΄
    import subprocess
    r1 = subprocess.run([sys.executable, os.path.join(HERE, "el_audit.py"), "--a1"], cwd=HERE, capture_output=True, text=True)
    last = [l for l in r1.stdout.splitlines() if l.strip()]
    print("γεωμετρικός έλεγχος Α΄ (el_audit --a1): " + (last[-1] if last else r1.stderr.strip()[-300:]))
    if r1.returncode != 0 or not last or not last[-1].endswith(" 0 ευρήματα"):
        print(r1.stdout[-3000:], r1.stderr[-3000:])
        sys.exit(1)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    P.C = P.new_canvas(OUT, "Ηλεκτρολογική μελέτη εφαρμογής Β1 %s – Κωνσταντινουπόλεως 12, Αργυρούπολη" % M.REV)
    P.C.setPageCompression(1)
    import el_sheets as SH
    import el_docs as DC
    import el_det as DT
    import el_drops as DR
    import el_elev as EV
    import el_tomes as ET
    SH.bind(M); DR.bind(M); EV.bind(M); ET.bind(M)                 # R23: το φύλλο του κούτελου (el_kout.py) ΑΚΥΡΟ – το κούτελο του Υπν.2 καταργήθηκε
    only = [a[2:] for a in sys.argv if a.startswith("--")]
    # R21: μόνο κατόψεις – οι τομές (ΗΛ-07 παλιό), το κατακόρυφο (ΗΛ-13), τα κατεβάσματα (ΗΛ-14), οι όψεις (ΗΛ-15) και το κούτελο (ΗΛ-16) τυπώνονται μόνο με SHOW_SECTIONS / SHOW_HVAC
    sec = M.SHOW_SECTIONS
    sheets = [(k, f) for k, f in (("01", SH.sheet_01), ("02", SH.sheet_02), ("03", SH.sheet_03), ("04", SH.sheet_04), ("05", SH.sheet_05),
                                  ("06", SH.sheet_06), ("07", SH.sheet_zoom_nw), ("08", SH.sheet_zoom_ne), ("09", SH.sheet_zoom_sw), ("10", SH.sheet_zoom_se),
                                  ("11", SH.sheet_08), ("12", DT.sheet_10), ("13", DC.sheet_11), ("14", SH.sheet_11), ("15", SH.sheet_12), ("16", ET.sheet_a), ("17", ET.sheet_b),      # R29: τομές περασμάτων (τοίχος / δοκός → χωλ)
                                 
                                  ("18", SH.sheet_07 if sec else None), ("19", SH.sheet_13 if sec else None), ("20", DR.sheet if sec else None), ("21", EV.sheet if sec else None)) if f]
    for no, fn in sheets:
        if only and no not in only:
            continue
        fn("ΗΛ-" + no)
    P.C.save()
    print("→", os.path.normpath(OUT))


if __name__ == "__main__":
    main()
