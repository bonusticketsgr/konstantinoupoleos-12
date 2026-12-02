"""python3 build_kouzines.py  →  ΚΟΥΖΙΝΕΣ/ΚΟΥΖΙΝΕΣ_Ο_ΧΩΡΟΣ_ΚΑΤΟΨΕΙΣ_ΟΨΕΙΣ_<REV>.pdf (ένα φύλλο A3 ανά κουζίνα)."""
import os, sys
import kz_model as KM
import kz_sheets as S
from draw import new_canvas

OUT_DIR = os.path.join(KM.HERE, "..", "..", "ΚΩΝΣΤΑΝΤΙΝΟΥΠΟΛΕΩΣ_12_ΑΡΓΥΡΟΥΠΟΛΗ", "ΚΟΥΖΙΝΕΣ")


def main(only=None, out=None):
    os.makedirs(OUT_DIR, exist_ok=True)
    out = out or os.path.join(OUT_DIR, "ΚΟΥΖΙΝΕΣ_Ο_ΧΩΡΟΣ_ΚΑΤΟΨΕΙΣ_ΟΨΕΙΣ_%s.pdf" % KM.REV)
    ks = [K for K in KM.KITCHENS if not only or K["key"] in only]
    c = new_canvas(out, "Κουζίνες – ο χώρος: κατόψεις και όψεις %s" % KM.REV)
    for K in ks:
        S.sheet(c, K, len(KM.KITCHENS))
    c.save()
    print("OK", out)


if __name__ == "__main__":
    a = [q for q in sys.argv[1:] if not q.startswith("--out=")]
    o = [q[6:] for q in sys.argv[1:] if q.startswith("--out=")]
    main(a or None, o[0] if o else None)
