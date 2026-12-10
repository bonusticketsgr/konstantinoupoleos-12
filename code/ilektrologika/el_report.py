"""Αρχείο ελέγχου του τεύχους: ηλεκτρολογικά/Έλεγχος_ηλεκτρολογικών_Β1_<REV>.txt

    python3 el_report.py [out.txt]

Δύο μέρη: (α) οι έλεγχοι του μοντέλου (el_checks.py) · (β) ο ΑΝΕΞΑΡΤΗΤΟΣ γεωμετρικός έλεγχος των περασμάτων καλωδίων (el_audit.py, R22) –
κάθε διαδρομή τμήμα προς τμήμα πάνω στα σημερινά μοντέλα τοιχοποιιών / ανόψεων, κάθε σημείο στον τοίχο του, και ό,τι τυπώνεται στα φύλλα περασμάτων."""
import io, os, sys
import b1_el as M
import el_checks as CK
import el_audit as AU

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "ηλεκτρολογικά", "Έλεγχος_ηλεκτρολογικών_Β1_%s.txt" % M.REV)


def main():
    CK.bind(M); R, bad = CK.report()
    AU.bind(M); RA, badA = AU.report()
    L = ["ΕΛΕΓΧΟΣ ΗΛΕΚΤΡΟΛΟΓΙΚΩΝ Β1 %s – %s · %d έλεγχοι · %d ΛΑΘΟΣ · γεωμετρικός έλεγχος περασμάτων: %d έλεγχοι · %d ευρήματα" % (M.REV, M.DATE, len(R), len(bad), len(RA), len(badA)),
         "Βάση: τοιχοποιίες Β1 %s · ανόψεις Β1 %s" % (M.W.REV, M.A.REV), "",
         "(α) ΕΛΕΓΧΟΙ ΜΟΝΤΕΛΟΥ – el_checks.py", ""]
    L += ["%-12s %-14s %-7s %s" % (g, c, st, t) for g, c, st, t in R]
    L += ["", "", "(β) ΑΝΕΞΑΡΤΗΤΟΣ ΓΕΩΜΕΤΡΙΚΟΣ ΕΛΕΓΧΟΣ ΠΕΡΑΣΜΑΤΩΝ – el_audit.py",
          "    κάθε διαδρομή από τον πίνακα ΓΠ / το shaft ως κάθε σημείο, ανά 5 mm, με τη δική του γεωμετρία (όχι του el_route): σκυρόδεμα · δοκάρια (μόνο ΟΠ1 / ΟΠ3 / ΟΠ4 / ΟΠ5) ·",
          "    κενό ψευδοροφής που χωρά · τοίχος που υπάρχει · σημείο στην παρειά του τοίχου του · πάτωμα μόνο στα δύο εγκεκριμένα κομμάτια · πλήρωση χιτωνίων · ό,τι τυπώνεται στα φύλλα ΗΛ-06 … ΗΛ-10", ""]
    L += ["%-9s %-18s %-7s %s" % (g, c, st, t) for g, c, st, t in RA]
    io.open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("→", os.path.normpath(OUT), "·", len(R), "+", len(RA), "έλεγχοι ·", len(bad), "ΛΑΘΟΣ ·", len(badA), "ευρήματα")
    return 1 if (bad or badA) else 0


if __name__ == "__main__":
    sys.exit(main())
