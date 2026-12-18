"""ΤΕΛΙΚΟΣ ΕΛΕΓΧΟΣ ΟΛΩΝ ΤΩΝ ΤΕΥΧΩΝ (Γιάννης 17/11/2026: «να τα τσεκάρεις όλα, τελικό τσεκ διαστάσεων»).

    python3 run_all.py [<φάκελος με S2_EF.pdf … S7_EF.pdf, S8.pdf>]

Τρέχει με τη σειρά – και σταματά να μετρά «καθαρό» αν κάτι βγάλει εύρημα:
  1 τοιχοποιίες: check_dims · check_overlap · check_corners (b gf b1 f4 s) + qa_toixoi.py (πόρτες, έπιπλα ↔ τοίχοι, σκάλες, εμβαδά)
  2 ανόψεις: checks.py (gf b1 f4 s → 0 ΑΠΟΚΛΙΣΕΙΣ) + qa_anopseis.py (σημεία αλυσίδων ↔ στοιχεία, ντουλάπες, «Βάση»)
  3 σκάλες: stair_all.check() (ρίχτια, πατήματα, 1,20, ελεύθερο ύψος) + export_stairs.py --check (stairs.json = μοντέλα σκαλών)
  4 ξυλότυποι Σ2–Σ8: check.py (μόνο αν δοθεί ο φάκελος με τα PDF του μελετητή) + qa_holes.py (οπές / shaft = τρέχον τεύχος αποχετεύσεων)
  5 PDF: qa_pdf.py σε ΚΑΘΕ τρέχον παραδοτέο (κείμενα το ένα πάνω στο άλλο · κείμενα εκτός περιθωρίου · γραμματοσειρές)
  6 ηλεκτρολογικά Β1: el_checks.py (R23, 11/12: 290 έλεγχοι → 0 ΛΑΘΟΣ – κουτιά σε παρειές τοίχων, διαδρομές ανά 1 cm, φωτισμός / κρεμαστά / εξώστες = ανόψεις)
     + el_audit.py (R23: 197 έλεγχοι → 0 ευρήματα – ανεξάρτητος γεωμετρικός έλεγχος κάθε περάσματος καλωδίου, + κρεμαστά · ψυκτικά ΚΜ1)
  7 κουζίνες: kz_check.py (το build με τους ελέγχους του · κουφώματα = πίνακας τοιχοποιιών · αλυσίδες · διάταξη ↔ τοίχοι)
Οι αποχετεύσεις ελέγχονται μέσα στο build τους (apox_r34.py → apox_check.py: 0 ΛΑΘΟΣ) – εδώ ελέγχεται μόνο το PDF τους.
Ό,τι βγάζει το qa_pdf στα φύλλα ΛΕΠΤΟΜΕΡΕΙΩΝ των αποχετεύσεων (παράθυρα με κομμένα κείμενα) θέλει ματιά – δεν είναι αυτόματα λάθος."""
import glob, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.join(HERE, "..")
DEL = os.path.join(CODE, "..", "ΚΩΝΣΤΑΝΤΙΝΟΥΠΟΛΕΩΣ_12_ΑΡΓΥΡΟΥΠΟΛΗ")
res = []


def run(title, cmd, cwd, ok_if=None, bad_if=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip()
    last = out.splitlines()[-1] if out else ""
    ok = (r.returncode == 0) if ok_if is None else ok_if(out)
    if bad_if and bad_if(out):
        ok = False
    res.append((title, ok, last[:110]))
    print("%-4s %-44s %s" % ("OK" if ok else "ΛΑΘΟΣ", title, last[:110]))
    return out


def main():
    py = sys.executable
    tx = os.path.join(CODE, "toixopoiies")
    for k in ("b", "gf", "b1", "f4", "s"):
        run("τοιχοποιίες %s – διαστάσεις" % k, [py, "check_dims.py", k], tx, ok_if=lambda o: "χωρίς αντιστοιχία: 0" in o)
        run("τοιχοποιίες %s – επικαλύψεις" % k, [py, "check_overlap.py", k], tx, ok_if=lambda o: ": 0 επικαλύψεις" in o)
        run("τοιχοποιίες %s – γωνίες" % k, [py, "check_corners.py", k], tx, ok_if=lambda o: "κλειστές τρύπες: 0" in o and "εγκοπές (ομάδες ~10 cm): 0" in o)
    run("τοιχοποιίες – πόρτες / έπιπλα / σκάλες / εμβαδά", [py, "qa_toixoi.py"], HERE)
    an = os.path.join(CODE, "anopseis")
    for k in ("gf", "b1", "a1", "f4", "s"):        # R35: a1 = ο Α΄ με τις πλάκες του Σ4 (Π8 h24)
        run("ανόψεις %s – checks.py" % k, [py, "checks.py", k], an, ok_if=lambda o: "ΑΠΟΚΛΙΣΗ" not in o.splitlines()[-1])
    run("ανόψεις – διαστάσεις / ντουλάπες / βάση", [py, "qa_anopseis.py"], HERE)
    xa = os.path.join(CODE, "xylotypoi_A3")
    run("σκάλες – stair_all.check()", [py, "-c", "import stair_all; stair_all.check()"], xa, ok_if=lambda o: "ΕΛΕΓΧΟΣ ΟΚ" in o)
    run("σκάλες – stairs.json ενήμερο", [py, "export_stairs.py", "--check"], xa)
    if len(sys.argv) > 1:
        run("ξυλότυποι Σ2–Σ8 – check.py", [py, "check.py", sys.argv[1]], xa, ok_if=lambda o: "ΣΥΝΟΛΟ ΑΠΟΚΛΙΣΕΩΝ: 0" in o)
    run("ξυλότυποι – οπές / shaft = τεύχος αποχετεύσεων", [py, "qa_holes.py"], HERE)
    el = os.path.join(CODE, "ilektrologika")                  # 28/11: ηλεκτρολογικά Β1 πάνω στα νέα σχέδια (264 έλεγχοι – κουτιά σε παρειές, διαδρομές, φωτισμός = ανόψεις)
    run("ηλεκτρολογικά Β1 – el_checks.py", [py, "-c", "import b1_el as M, el_checks as CK; CK.bind(M); R, bad = CK.report(); print('%d έλεγχοι · %d ΛΑΘΟΣ' % (len(R), len(bad)))"], el,
        ok_if=lambda o: "· 0 ΛΑΘΟΣ" in o)
    # 10/12 (R22): ανεξάρτητος γεωμετρικός έλεγχος των περασμάτων καλωδίων – κάθε διαδρομή ανά 5 mm πάνω στα μοντέλα τοιχοποιιών / ανόψεων
    run("ηλεκτρολογικά Β1 – el_audit.py (περάσματα)", [py, "-c", "import b1_el as M, el_audit as AU; AU.bind(M); R, bad = AU.report(); print('%d έλεγχοι · %d ευρήματα' % (len(R), len(bad)))"], el,
        ok_if=lambda o: "· 0 ευρήματα" in o)
    # 16/12 (R27): ο ίδιος έλεγχος με τις πλάκες του Α΄ (Σ4 – Π8 h24, καθιστικό +2,64): τα ύψη των κορμών διαβάζονται από την πλάκα του ορόφου
    run("ηλεκτρολογικά Β1 – el_audit.py --a1 (περάσματα στον Α΄)", [py, "el_audit.py", "--a1"], el,
        ok_if=lambda o: "· 0 ευρήματα" in o)
    pv = os.path.join(CODE, "perivallon")                     # 18/11: περιβάλλων χώρος (σκάλες ανόδου, ζώνες, τοιχία)
    run("περιβάλλων χώρος – px_check.py", [py, "px_check.py"], pv, ok_if=lambda o: "0 ευρήματα" in o)
    kz = os.path.join(CODE, "kouzines")                       # 02/12: κουζίνες – ο χώρος (κάτοψη + όψεις ανά όροφο)
    run("κουζίνες – kz_check.py", [py, "kz_check.py"], kz, ok_if=lambda o: "· 0 ευρήματα" in o)
    pdfs = []
    for pat in ("ΤΟΙΧΟΠΟΙΙΕΣ/ΤΟΙΧΟΠΟΙΙΕΣ_*.pdf", "ΑΝΟΨΕΙΣ/ΑΝΟΨΕΙΣ_*.pdf", "ΚΛΙΜΑΤΙΣΜΟΣ/ΚΛΙΜΑΤΙΣΜΟΣ_*.pdf", "ΦΩΤΙΣΜΟΣ/ΦΩΤΙΣΜΟΣ_ΠΥΡΑΝΙΧΝΕΥΣΗ_*.pdf", "ΞΥΛΟΤΥΠΟΙ/ΧΙΤΩΝΙΑ_*.pdf", "ΑΝΟΨΕΙΣ/ΚΛΙΜΑΤΙΣΤΙΚΟ_*.pdf", "ΞΥΛΟΤΥΠΟΙ/ΣΚΑΛΕΣ_ΤΕΥΧΟΣ_A3.pdf", "ΞΥΛΟΤΥΠΟΙ/ΞΥΛΟΤΥΠΟΙ_ΕΡΓΟΤΑΞΙΟΥ_*.pdf",
                "ΑΠΟΧΕΤΕΥΣΕΙΣ_ΥΔΡΟΡΡΟΕΣ/ΑΠΟΧΕΤΕΥΣΕΙΣ_ΥΔΡΟΡΡΟΕΣ_ΤΕΥΧΟΣ_*.pdf", "ΠΕΡΙΒΑΛΛΩΝ_ΧΩΡΟΣ/ΠΕΡΙΒΑΛΛΩΝ_ΧΩΡΟΣ_*.pdf",
                "ΗΛΕΚΤΡΟΛΟΓΙΚΑ/ΗΛΕΚΤΡΟΛΟΓΙΚΑ_Β1_*.pdf", "ΗΛΕΚΤΡΟΛΟΓΙΚΑ/ΠΡΙΖΕΣ_ΔΙΑΚΟΠΤΕΣ_*.pdf", "ΚΟΥΖΙΝΕΣ/ΚΟΥΖΙΝΕΣ_*.pdf"):
        pdfs += sorted(glob.glob(os.path.join(DEL, pat)))
    for p in pdfs:
        run("PDF %s" % os.path.basename(p)[:38], [py, "qa_pdf.py", p], HERE,
            ok_if=lambda o: "εκτός περιθωρίου: 0" in o and ("επικαλύψεις κειμένων: 0" in o or "ΑΠΟΧΕΤΕΥΣΕΙΣ" in o))
    bad = [r for r in res if not r[1]]
    print("\n%d έλεγχοι · %d με εύρημα" % (len(res), len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
