"""Μηχανή όψεων χώρου: «τι βλέπω κοιτώντας προς έναν τοίχο» από τα μοντέλα τοιχοποιιών.

Για κάθε όψη δίνεται η γραμμή τομής (at) και το εύρος (u0–u1). Από κάθε σημείο της γραμμής φεύγει μια ακτίνα προς την
κατεύθυνση θέασης· το πρώτο στερεό που συναντά (τοίχος, κολόνα, κούφωμα, ντουλάπα) είναι η παρειά που φαίνεται εκεί.
Αν το σημείο είναι ΜΕΣΑ σε στερεό, το στερεό είναι κομμένο (τομή). Αν δεν συναντά τίποτα ως το far, είναι άνοιγμα.
Τα όρια των τμημάτων βγαίνουν ακριβώς από τις κορυφές των στερεών (όχι από δειγματοληψία).
"""
from shapely.geometry import Polygon, LineString, Point

# κατεύθυνση θέασης → άξονας u, πρόσημο βάθους, καθρέφτισμα (αριστερά στο χαρτί = αριστερά του παρατηρητή)
VIEWS = {
    "N": dict(u="x", ds=-1, flip=False, name="ΒΟΡΕΙΑ"),
    "S": dict(u="x", ds=+1, flip=True, name="ΝΟΤΙΑ"),
    "E": dict(u="y", ds=+1, flip=False, name="ΑΝΑΤΟΛΙΚΑ"),
    "W": dict(u="y", ds=-1, flip=True, name="ΔΥΤΙΚΑ"),
}


def bbox(p):
    xs = [q[0] for q in p]; ys = [q[1] for q in p]
    return (min(xs), min(ys), max(xs), max(ys))


class Solid:
    def __init__(self, kind, sid, pts, typ=None, info=None):
        self.kind, self.id, self.type, self.info = kind, sid, typ, info or {}
        self.pts = [tuple(q[:2]) for q in pts]
        self.poly = Polygon(self.pts).buffer(0)
        self.bb = self.poly.bounds


class Seg:
    """Τμήμα όψης: u0–u1, kind 'face' | 'cut' | 'open', solid (ή None), depth = απόσταση της παρειάς από τη γραμμή τομής."""
    def __init__(self, u0, u1, kind, solid, depth):
        self.u0, self.u1, self.kind, self.solid, self.depth = u0, u1, kind, solid, depth

    def __repr__(self):
        return "%s %.3f–%.3f %s d=%.3f" % (self.kind, self.u0, self.u1, self.solid.id if self.solid else "-", self.depth or 0)


class Scene:
    def __init__(self, W, wins=None, col_names=None, skip_cab=False):
        """W: μοντέλο τοιχοποιιών ορόφου · wins: {δείκτης WINS: dict(name, sill, head, parts)} · col_names: [((x, y), όνομα)]."""
        self.W = W
        S = self.solids = []
        for i, c in enumerate(W.COLS):
            nm = "σκυρόδεμα"
            b = bbox(c)
            for (px, py), n in (col_names or []):
                if b[0] - 1e-6 <= px <= b[2] + 1e-6 and b[1] - 1e-6 <= py <= b[3] + 1e-6:
                    nm = n
            S.append(Solid("col", nm, c))
        for w in W.WALLS:
            S.append(Solid("wall", w["id"], w["pts"], typ=w["type"]))
        for i, p in enumerate(W.WINS):
            info = dict((wins or {}).get(i, {}))
            S.append(Solid("win", info.get("name", "κούφωμα"), p, info=info))
        if not skip_cab:
            for wd in getattr(W, "WARDROBES", []):
                x0, y0, x1, y1 = wd["r"]
                S.append(Solid("cab", wd["name"], [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]))

    def _pt(self, V, at, u, d):
        return (u, at + V["ds"] * d) if V["u"] == "x" else (at + V["ds"] * d, u)

    def cast(self, view, at, u0, u1, far=6.0, ignore=()):
        V = VIEWS[view]
        ax = 0 if V["u"] == "x" else 1          # δείκτης του u στα (x, y)
        dx = 1 - ax                             # δείκτης του βάθους
        d0, d1 = sorted((at, at + V["ds"] * far))
        cands = []
        for s in self.solids:
            b = s.bb
            if s.id in ignore:
                continue
            if b[ax + 2] <= u0 or b[ax] >= u1 or b[dx + 2] < d0 or b[dx] > d1:
                continue
            cands.append(s)
        brk = {round(u0, 4), round(u1, 4)}
        for s in cands:
            for q in s.poly.exterior.coords:
                if u0 < q[ax] < u1:
                    brk.add(round(q[ax], 4))
        brk = sorted(brk)
        out = []
        for a, b in zip(brk[:-1], brk[1:]):
            if b - a < 2e-4:
                continue
            m = (a + b) / 2
            p0 = Point(self._pt(V, at, m, 0.0))
            inside = [s for s in cands if s.poly.contains(p0)]
            if inside:
                seg = Seg(a, b, "cut", inside[0], 0.0)
            else:
                ray = LineString([self._pt(V, at, m, 0.0), self._pt(V, at, m, far)])
                best = None
                for s in cands:
                    if not ray.intersects(s.poly):
                        continue
                    ib = ray.intersection(s.poly).bounds
                    d = min(abs(ib[dx] - at), abs(ib[dx + 2] - at))
                    if best is None or d < best[0] - 1e-6:
                        best = (d, s)
                seg = Seg(a, b, "face", best[1], round(best[0], 4)) if best else Seg(a, b, "open", None, None)
            if out and out[-1].kind == seg.kind and out[-1].solid is seg.solid and (seg.kind != "face" or abs(out[-1].depth - seg.depth) < 2e-3):
                out[-1].u1 = b
            else:
                out.append(seg)
        return out
