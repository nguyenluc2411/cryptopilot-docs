"""Lays out and routes one ERD page, then writes it as draw.io cells.

Layout : a nested spec of V (stack) and H (row) groups, placed by hand so related tables touch.
Lines  : orthogonal, A* on a 7 px lattice. Every foreign key is its own line: it has its own port at both ends and
         never runs along another line, even one to the same parent. Lines may only cross at a right angle, a crossing
         is expensive, and rip-up and reroute removes as many crossings as it can. A line leaves from its FK row.
"""
import heapq
import json
import random
from html import escape

from PIL import ImageFont

G = 7                  # lattice
HEAD, ROW = 21, 14     # header and row height (multiples of the lattice; a row centre stays on the lattice)
STUB = 2               # straight cells at each end, room for the crow's foot
TECH = {"version", "created_at", "updated_at"}
FONT = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 20)
BOLD = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 20)
ARROW = {"1": "ERmandOne", "01": "ERzeroToOne", "1N": "ERoneToMany", "0N": "ERzeroToMany"}
MANY = {("trade_order", "list_id"): "1N", ("order_fill", "position_id"): "1N"}   # from the conceptual model


def tw(s, size=10, bold=False):
    return (BOLD if bold else FONT).getlength(s) * size / 20 * 1.04


def up(v):
    return int(-(-v // G) * G)


def q(s):
    return escape(s, quote=True)


class V:
    def __init__(self, *items, gap=None):
        self.items, self.gap = items, gap


class H:
    def __init__(self, *items, gap=None):
        self.items, self.gap = items, gap


class Schema:
    def __init__(self, path):
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        self.tables, self.fks, self.version = d["tables"], d["fks"], d["version"]
        self.notes = d.get("notes", {})
        self.fk_cols = {(f["t"], f["c"][0]) for f in self.fks}

    def rows(self, t):
        """(key, name, type, nn) with PK first, then FK, then the script order."""
        T = self.tables[t]
        out = []
        for c in T["cols"]:
            if c["n"] in TECH:
                continue
            k = []
            if c["n"] in T["pk"]:
                k.append("PK")
            if (t, c["n"]) in self.fk_cols:
                k.append("FK")
            if c["n"] in T["uk"] and c["n"] not in T["pk"]:
                k.append("UK")
            nn = c["nn"] and c["n"] not in T["pk"]
            out.append((",".join(k), c["n"], c["t"].replace(", ", ","), "NN" if nn else ""))
        out.sort(key=lambda r: 0 if "PK" in r[0] else 1 if "FK" in r[0] else 2)
        return out


class Item:
    pass


def wrap(prefix, values, width, size=9):
    """Word-wraps 'col: A, B, C' at the commas to the width; returns html lines."""
    lines, cur, curw = [], f"<b>{escape(prefix)}:</b>", tw(prefix + ":", size, True)
    for i, v in enumerate(values):
        piece = v + ("," if i < len(values) - 1 else "")
        w = tw(" " + piece, size)
        if curw + w > width:
            lines.append(cur)
            cur, curw = escape(piece), tw(piece, size)
        else:
            cur, curw = cur + " " + escape(piece), curw + w
    lines.append(cur)
    return lines


def wrap_words(prefix, text, width, size=9):
    """Word-wraps 'PREFIX text' at the spaces to the width; returns html lines (later lines indented)."""
    lines, cur, curw = [], f"<b>{escape(prefix)}</b>", tw(prefix, size, True)
    for word in text.split(" "):
        w = tw(" " + word, size)
        if curw + w > width and curw > tw("  ", size):
            lines.append(cur)
            cur, curw = "&nbsp;&nbsp;" + escape(word), tw("  " + word, size)
        else:
            cur, curw = cur + " " + escape(word), curw + w
    lines.append(cur)
    return lines


class Page:
    def __init__(self, schema, name, home, spec, gapx=49, gapy=21, prefer=None):
        self.S, self.name, self.home, self.spec = schema, name, set(home), spec
        self.gapx, self.gapy, self.prefer = gapx, gapy, prefer or {}
        self.items, self.count = [], {}
        self.ext = set()            # tables whose notes stand in a NOTE:<table> box of the spec

        def walk(n):
            if isinstance(n, str):
                if n.startswith("NOTE:"):
                    self.ext.add(n[5:])
            else:
                for k in n.items:
                    walk(k)
        walk(spec)
        self.root = self.measure(spec)
        self.place(self.root, 28, 28, None)
        self.edges = self.collect()

    # ---------------------------------------------- sizes
    def item(self, tok):
        it = Item()
        it.tok, it.base = tok, tok.lstrip("@~").split("#")[0]
        it.kind = "ref" if tok[0] == "@" else "table"
        if tok == "LEGEND":
            it.kind = "legend"
        if tok.startswith("NOTE:"):
            it.kind, it.base = "note", tok[5:]
        n = self.count.get(tok, 0)
        self.count[tok] = n + 1
        it.id = f"{it.kind}_{it.base}_{tok.split('#')[1] if '#' in tok else n}"
        S = self.S
        if it.kind == "note":
            it.w = 245
            it.h = self.note_h(it)
        elif it.kind == "legend":
            it.w, it.h = 238, 119
        elif it.kind == "table":
            it.rows = S.rows(it.base)
            it.kw = up(max([tw(r[0], 9, True) for r in it.rows] + [14]) + 6)
            it.nw = max(tw(r[1], 10) for r in it.rows) + 8
            it.tyw = max(tw(r[2], 9) for r in it.rows) + 6
            it.nnw = 20
            it.w = up(max(it.kw + it.nw + it.tyw + it.nnw, tw(it.base, 11, True) + 16))
            it.enums = S.tables[it.base]["enums"]
            it.h = self.table_h(it)
        elif it.kind == "ref":
            it.text = f"{it.base}.{S.tables[it.base]['pk'][0]}"
            it.w, it.h = up(tw(it.text, 10) + 16), ROW
        self.items.append(it)
        return it

    def note_lines(self, base, width):
        lines = []
        for col, vals in self.S.tables[base]["enums"].items():
            lines += wrap(col, vals, width)
        nt = self.S.notes.get(base, {})
        for u in nt.get("unique", []):
            lines += wrap_words("UNIQUE", u, width)
        for c in nt.get("check", []):
            lines += wrap_words("CHECK", c, width)
        if nt.get("index"):
            lines += wrap_words("INDEX", ", ".join(nt["index"]), width)
        return lines

    def note_h(self, it):
        it.lines = self.note_lines(it.base, it.w - 14)
        return up(HEAD + len(it.lines) * 11 + 8)

    def table_h(self, it):
        it.lines = [] if it.base in self.ext else self.note_lines(it.base, it.w - 8)
        return up(HEAD + ROW * len(it.rows) + (len(it.lines) * 11 + 6 if it.lines else 0))

    def measure(self, n):
        if isinstance(n, str):
            return self.item(n)
        n.kids = [self.measure(k) for k in n.items]
        if isinstance(n, V):
            g = self.gapy if n.gap is None else n.gap
            n.w = max(k.w for k in n.kids)
            n.h = sum(k.h for k in n.kids) + g * (len(n.kids) - 1)
        else:
            g = self.gapx if n.gap is None else n.gap
            n.w = sum(k.w for k in n.kids) + g * (len(n.kids) - 1)
            n.h = max(k.h for k in n.kids)
        return n

    def place(self, n, x, y, width):
        if isinstance(n, V):
            g = self.gapy if n.gap is None else n.gap
            w = width or n.w
            for k in n.kids:
                self.put(k, x, y, w)
                y += k.h + g
        else:
            g = self.gapx if n.gap is None else n.gap
            extra = (width - n.w) if width else 0
            tables = all(isinstance(k, Item) and k.kind in ("table", "note") for k in n.kids)
            for i, k in enumerate(n.kids):
                add = (extra // len(n.kids) // G * G) if tables else extra if i == len(n.kids) - 1 else 0
                w = k.w + add
                self.put(k, x, y, w)
                x += w + g

    def put(self, k, x, y, width):
        if isinstance(k, Item):
            k.x, k.y = x, y
            if k.kind in ("table", "note") and width > k.w:   # a table fills the width of its column
                k.w = width
                k.h = self.table_h(k) if k.kind == "table" else self.note_h(k)
        else:
            self.place(k, x, y, width)

    # ---------------------------------------------- edges of this page
    def collect(self):
        """Each FK is drawn once, in the figure of its child table; a parent elsewhere is a dashed stub."""
        S = self.S
        tables = {i.base: i for i in self.items if i.kind == "table"}
        missing, extra = self.home - set(tables), set(tables) - self.home
        assert not missing and not extra, (self.name, missing, extra)
        refs = {}
        for i in self.items:
            if i.kind == "ref":
                refs.setdefault(i.base, []).append(i)
        edges = []
        for f in S.fks:
            ct, cc, pt = f["t"], f["c"][0], f["rt"]
            if ct not in self.home:
                continue
            if pt in tables:
                pool = [tables[pt]]
            else:
                assert pt in refs, f"{self.name}: no stub for {pt} ({ct}.{cc})"
                want = self.prefer.get((ct, cc))
                pool = [r for r in refs[pt] if want and r.tok.endswith("#" + want)] or refs[pt]
            T = S.tables[ct]
            nullable = not next(c["nn"] for c in T["cols"] if c["n"] == cc)
            unique = (cc in T["uk"]) or T["pk"] == [cc]
            edges.append(dict(ct=ct, cc=cc, pt=pt, child=tables[ct], pool=pool, nullable=nullable, unique=unique))
        return edges

    # ---------------------------------------------- ports
    def row_y(self, it, c):
        return it.y + HEAD + ROW * [r[1] for r in it.rows].index(c) + ROW // 2

    def child_ports(self, e):
        it = e["child"]
        y = self.row_y(it, e["cc"])
        out = [(it.x, y, -1, 0), (it.x + it.w, y, 1, 0)]
        return [out[1]] if e["ct"] == e["pt"] else out

    def parent_ports(self, e):
        """Every free spot of the border, 14 px apart: (x, y, dx, dy, item, penalty). The PK row is mildly preferred."""
        out = []
        loop = e["ct"] == e["pt"]
        for it in e["pool"]:
            xs = range(up(it.x + 14), it.x + it.w - 13, 14)
            out += [(x, it.y, 0, -1, it, 2) for x in xs] + [(x, it.y + it.h, 0, 1, it, 2) for x in xs]
            if it.kind == "ref":
                y = it.y + ROW // 2
                out += [(it.x, y, -1, 0, it, 0), (it.x + it.w, y, 1, 0, it, 0)]
                continue
            sides = []
            for i, r in enumerate(it.rows):
                if (it.base, r[1]) not in self.S.fk_cols:   # an FK row keeps both sides for its own line
                    sides.append((it.y + HEAD + ROW * i + ROW // 2, 0 if "PK" in r[0] else 2))
            y = it.y + HEAD + ROW * len(it.rows) + ROW // 2
            while y < it.y + it.h - 6:
                sides.append((y, 2))
                y += ROW
            for y, pen in sides:
                if not loop:
                    out.append((it.x, y, -1, 0, it, pen))
                out.append((it.x + it.w, y, 1, 0, it, pen))
        return out

    # ---------------------------------------------- routing
    def state(self):
        boxes = self.items
        self.GW = max(b.x + b.w for b in boxes) // G + 6
        self.GH = max(b.y + b.h for b in boxes) // G + 6
        self.blocked, self.near = set(), set()
        for b in boxes:
            for gx in range(b.x // G - 2, up(b.x + b.w) // G + 3):
                for gy in range(b.y // G - 2, up(b.y + b.h) // G + 3):
                    self.near.add((gx, gy))
                    if b.x // G <= gx <= up(b.x + b.w) // G and b.y // G <= gy <= up(b.y + b.h) // G:
                        self.blocked.add((gx, gy))

    @staticmethod
    def lay(ei, rec, st):
        occ_h, occ_v, stubs, used = st
        cells = rec["cells"]
        for a, b in zip(cells, cells[1:]):
            o = occ_h if a[1] == b[1] else occ_v
            o.setdefault(a, set()).add(ei)
            o.setdefault(b, set()).add(ei)
        for c in rec["feet"]:
            stubs[c] = ei
        used.update(rec["ends"])

    @staticmethod
    def unlay(ei, rec, st):
        occ_h, occ_v, stubs, used = st
        for o in (occ_h, occ_v):
            for c in rec["cells"]:
                if c in o:
                    o[c].discard(ei)
                    if not o[c]:
                        del o[c]
        for c in rec["feet"]:
            del stubs[c]
        used.difference_update(rec["ends"])

    def path(self, ei, st):
        """Cheapest line of one FK given what is already drawn; None if it has no way through."""
        occ_h, occ_v, stubs, used = st
        e = self.edges[ei]
        blocked, near, GW, GH = self.blocked, self.near, self.GW, self.GH

        def free(c):
            return not (c in blocked or c in occ_h or c in occ_v or c in stubs)

        starts = []
        for p in self.child_ports(e):
            if (p[0], p[1]) in used:
                continue
            pc = (p[0] // G, p[1] // G)
            run = [(pc[0] + p[2] * k, pc[1] + p[3] * k) for k in range(1, STUB + 1)]
            tip = run[-1]                                   # the far end of the foot may sit on a crossing
            along = occ_h if p[2] else occ_v
            if all(free(c) for c in run[:-1]) and tip not in blocked and tip not in along and tip not in stubs:
                starts.append((p, run))
        goals = {}
        for p in self.parent_ports(e):
            if (p[0], p[1]) in used:
                continue
            pc = (p[0] // G, p[1] // G)
            run = [(pc[0] + p[2] * k, pc[1] + p[3] * k) for k in range(1, STUB + 1)]
            if all(free(c) for c in run) and (run[-1] not in goals or goals[run[-1]][0] > p[5]):
                goals[run[-1]] = (p[5], p, run)
        if not goals or not starts:
            self.fail = (e["ct"], e["cc"], e["pt"], len(goals), len(starts))
            return None
        gx0, gx1 = min(c[0] for c in goals), max(c[0] for c in goals)
        gy0, gy1 = min(c[1] for c in goals), max(c[1] for c in goals)

        def h(x, y):
            return max(gx0 - x, 0, x - gx1) + max(gy0 - y, 0, y - gy1)

        dist, prev, heap = {}, {}, []
        for si, (p, run) in enumerate(starts):
            s = (run[-1][0], run[-1][1], (p[2], p[3]))
            dist[s] = 0
            prev[s] = (None, si)
            heapq.heappush(heap, (h(*run[-1]), 0, s))
        end, end_cost = None, 1e18
        while heap:
            f_, cost, s = heapq.heappop(heap)
            if f_ >= end_cost:
                break
            if cost > dist.get(s, 1e18):
                continue
            x, y, d = s
            if (x, y) in goals:
                pen, p, _ = goals[(x, y)]
                if (p[2], p[3]) != d and cost + pen < end_cost:   # never back over its own port run
                    end, end_cost = s, cost + pen
                continue
            crossing = (x, y) in occ_h or (x, y) in occ_v
            for nd in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if nd == (-d[0], -d[1]) or (crossing and nd != d):   # no bend on a crossing
                    continue
                nx, ny = x + nd[0], y + nd[1]
                n = (nx, ny)
                if not (0 <= nx < GW and 0 <= ny < GH) or n in blocked:
                    continue
                horiz = nd[1] == 0
                same, other = (occ_h, occ_v) if horiz else (occ_v, occ_h)
                if n in same:                       # the rule: lines never run on each other
                    continue
                c = 1 + (self.bend_cost if nd != d else 0)
                if n in other:
                    c += self.cross_cost
                if n in stubs:
                    c += self.cross_cost * 2         # right on a crow's foot
                if n in near:
                    c += 1
                for off in (-1, 1):                  # keep some air between parallel lines
                    if ((nx, ny + off) if horiz else (nx + off, ny)) in same:
                        c += 2
                ns = (nx, ny, nd)
                nc = cost + c
                if nc < dist.get(ns, 1e18):
                    dist[ns] = nc
                    prev[ns] = s
                    heapq.heappush(heap, (nc + h(nx, ny), nc, ns))
        if end is None:
            self.fail = (e["ct"], e["cc"], e["pt"], "no path")
            return None
        cells, s = [], end
        while True:
            cells.append((s[0], s[1]))
            pv = prev[s]
            if pv[0] is None:
                si = pv[1]
                break
            s = pv
        cells.reverse()
        p, run = starts[si]
        _, port, prun = goals[cells[-1]]
        return dict(p=p, port=port, cells=run[:-1] + cells + prun[-2::-1], feet=run[:-1] + prun[:-1],
                    ends={(p[0], p[1]), (port[0], port[1])}, r=port[4])

    @staticmethod
    def measure_paths(recs, st):
        occ_h, occ_v = st[0], st[1]
        cross = sum(1 for c, a in occ_h.items() if c in occ_v and len(a | occ_v[c]) > 1)
        length = sum(len(r["cells"]) for r in recs.values())
        bends = sum(len(Page.corners(r["cells"])) - 2 for r in recs.values())
        return cross, length, bends

    def route(self, tries=30, seed=7, cross_cost=60, bend_cost=5, rounds=400):
        self.cross_cost, self.bend_cost = cross_cost, bend_cost
        if not self.edges:                      # a figure of tables without foreign keys
            self.paths = []
            return {"crossings": 0, "length": 0, "bends": 0}
        self.state()
        rnd = random.Random(seed)
        idx = list(range(len(self.edges)))

        def span(i):
            e = self.edges[i]
            a, b = e["child"], e["pool"][0]
            return abs(a.x - b.x) + abs(a.y - b.y)

        def value(recs, st):
            c, l, b = self.measure_paths(recs, st)
            return c * 400 + l + b * 5

        best, best_v, best_st = None, 1e18, None
        for t in range(tries):
            order = rnd.sample(idx, len(idx))
            if t % 3 == 1:
                order.sort(key=span)
            elif t % 3 == 2:
                order.sort(key=span, reverse=True)
            st, recs = ({}, {}, {}, set()), {}
            for ei in order:
                r = self.path(ei, st)
                if r is None:
                    recs = None
                    break
                recs[ei] = r
                self.lay(ei, r, st)
            if recs is None:
                continue
            v = value(recs, st)
            if v < best_v:
                best, best_v, best_st = recs, v, st
        assert best, f"{self.name}: no routing, {self.fail}"
        recs, st, cur = best, best_st, best_v

        # rip up and reroute: take out the lines of a crossing (or any few), put them back another way
        for t in range(rounds):
            occ_h, occ_v = st[0], st[1]
            hot = [c for c in occ_h if c in occ_v and len(occ_h[c] | occ_v[c]) > 1]
            if hot and t % 4:
                c = rnd.choice(hot)
                pick = set(occ_h[c] | occ_v[c])
                pick.update(rnd.sample(idx, min(2, len(idx))))
            else:
                pick = set(rnd.sample(idx, min(4, len(idx))))
            pick = list(pick)
            rnd.shuffle(pick)
            saved = {i: recs[i] for i in pick}
            for i in pick:
                self.unlay(i, recs[i], st)
            done, ok = [], True
            for i in pick:
                r = self.path(i, st)
                if r is None:
                    ok = False
                    break
                recs[i] = r
                self.lay(i, r, st)
                done.append(i)
            v = value(recs, st) if ok else 1e18
            if v <= cur:
                cur = v
                continue
            for i in done:
                self.unlay(i, recs[i], st)
            for i in pick:
                recs[i] = saved[i]
                self.lay(i, saved[i], st)
        self.paths = recs
        c, l, b = self.measure_paths(recs, st)
        self.stats = dict(crossings=c, length=l, bends=b)
        return self.stats

    # ---------------------------------------------- draw.io
    @staticmethod
    def corners(cells):
        pts = [cells[0]]
        for a, b, c in zip(cells, cells[1:], cells[2:]):
            if (b[0] - a[0], b[1] - a[1]) != (c[0] - b[0], c[1] - b[1]):
                pts.append(b)
        pts.append(cells[-1])
        return [(x * G, y * G) for x, y in pts]

    def xml(self, pid):
        out = ['<mxCell id="0"/><mxCell id="1" parent="0"/>']
        A = "fontFamily=Arial;fontColor=#000000;"
        CELL = "shape=partialRectangle;html=1;connectable=0;fillColor=none;top=0;left=0;right=0;overflow=hidden;" + A
        for it in self.items:
            if it.kind == "ref":
                out.append(f'<mxCell id="{it.id}" value="{q(it.text)}" style="rounded=0;html=1;dashed=1;dashPattern=3 2;'
                           f'fillColor=#FFFFFF;strokeColor=#000000;fontSize=10;align=center;verticalAlign=middle;'
                           f'spacing=0;{A}" vertex="1" parent="1"><mxGeometry x="{it.x}" y="{it.y}" width="{it.w}" '
                           f'height="{it.h}" as="geometry"/></mxCell>')
            elif it.kind == "table":
                out += self.table_xml(it, A, CELL)
            elif it.kind == "note":
                body = f"<b>{escape(it.base)}</b> (constraints)<br>" + "<br>".join(it.lines)
                out.append(f'<mxCell id="{it.id}" value="{q(body)}" style="shape=note;size=12;html=1;whiteSpace=nowrap;'
                           f'fillColor=#FFFFFF;strokeColor=#000000;fontSize=9;align=left;verticalAlign=top;spacing=0;'
                           f'spacingLeft=6;spacingTop=4;{A}" vertex="1" parent="1"><mxGeometry x="{it.x}" y="{it.y}" '
                           f'width="{it.w}" height="{it.h}" as="geometry"/></mxCell>')
        for ei, e in enumerate(self.edges):
            rec = self.paths[ei]
            p, cells, port, c, r = rec["p"], rec["cells"], rec["port"], e["child"], rec["r"]
            child_m = MANY.get((e["ct"], e["cc"])) or ("01" if e["unique"] else "0N")
            parent_m = "01" if e["nullable"] else "1"
            pts = "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in self.corners(cells))
            st = ("edgeStyle=none;html=1;rounded=0;endFill=0;startFill=0;strokeColor=#000000;jumpStyle=arc;jumpSize=6;"
                  f"startArrow={ARROW[child_m]};endArrow={ARROW[parent_m]};startSize=6;endSize=6;"
                  f"exitX={(p[0] - c.x) / c.w:.5f};exitY={(p[1] - c.y) / c.h:.5f};exitDx=0;exitDy=0;exitPerimeter=0;"
                  f"entryX={(port[0] - r.x) / r.w:.5f};entryY={(port[1] - r.y) / r.h:.5f};entryDx=0;entryDy=0;"
                  "entryPerimeter=0;")
            out.append(f'<mxCell id="fk{ei}" value="" style="{st}" edge="1" parent="1" source="{c.id}" target="{r.id}">'
                       f'<mxGeometry relative="1" as="geometry"><Array as="points">{pts}</Array></mxGeometry></mxCell>')
        for it in self.items:
            if it.kind == "legend":
                out += self.legend(it, A)
        return (f'<diagram name="{q(self.name)}" id="{pid}"><mxGraphModel grid="0" page="0" background="#FFFFFF">'
                '<root>' + "".join(out) + '</root></mxGraphModel></diagram>')

    def table_xml(self, it, A, CELL):
        out = [f'<mxCell id="{it.id}" value="{it.base}" style="swimlane;startSize={HEAD};html=1;collapsible=0;'
               f'fillColor=#FFFFFF;swimlaneFillColor=#FFFFFF;strokeColor=#000000;fontSize=11;fontStyle=1;'
               f'rounded=0;{A}" vertex="1" parent="1"><mxGeometry x="{it.x}" y="{it.y}" width="{it.w}" '
               f'height="{it.h}" as="geometry"/></mxCell>']
        last_pk = max((i for i, r in enumerate(it.rows) if "PK" in r[0]), default=-1)
        tx = it.w - it.tyw - it.nnw
        for i, (k, n, ty, nn) in enumerate(it.rows):
            ry = HEAD + ROW * i
            bs = ("bottom=1;strokeColor=#000000;" if i == last_pk else
                  "bottom=0;strokeColor=#000000;" if i == len(it.rows) - 1 else "bottom=1;strokeColor=#D9D9D9;")
            nm = f"<u>{escape(n)}</u>" if "PK" in k else escape(n)
            for suf, val, x, w, st in (
                    ("k", k, 0, it.kw, "align=center;fontSize=9;fontStyle=1;spacing=0;"),
                    ("n", nm, it.kw, tx - it.kw, "align=left;fontSize=10;spacing=0;spacingLeft=3;"),
                    ("t", ty, tx, it.tyw, "align=left;fontSize=9;spacing=0;"),
                    ("q", nn, tx + it.tyw, it.nnw, "align=center;fontSize=9;spacing=0;")):
                out.append(f'<mxCell id="{it.id}_{suf}{i}" value="{q(val)}" style="{CELL}{bs}{st}" vertex="1" '
                           f'parent="{it.id}"><mxGeometry x="{x:.1f}" y="{ry}" width="{w:.1f}" height="{ROW}" '
                           'as="geometry"/></mxCell>')
        if it.lines:
            y0 = HEAD + ROW * len(it.rows)
            out.append(f'<mxCell id="{it.id}_chk" value="{q("<br>".join(it.lines))}" style="shape=partialRectangle;'
                       f'html=1;connectable=0;fillColor=none;bottom=0;left=0;right=0;top=1;strokeColor=#000000;'
                       f'fontSize=9;align=left;verticalAlign=top;spacing=0;spacingLeft=3;spacingTop=1;{A}" vertex="1" '
                       f'parent="{it.id}"><mxGeometry y="{y0}" width="{it.w}" height="{it.h - y0}" '
                       'as="geometry"/></mxCell>')
        return out

    def legend(self, it, A):
        rows = [("1", "exactly one (FK NOT NULL)"), ("01", "zero or one (nullable FK, unique FK)"),
                ("0N", "zero or many"), ("1N", "one or many")]
        o = [f'<mxCell id="lg" value="" style="rounded=0;html=1;fillColor=#FFFFFF;strokeColor=#000000;" vertex="1" '
             f'parent="1"><mxGeometry x="{it.x}" y="{it.y}" width="{it.w}" height="{it.h}" as="geometry"/></mxCell>']
        for i, (m, txt) in enumerate(rows):
            y = it.y + 9 + i * 14
            o.append(f'<mxCell id="lgl{i}" value="" style="edgeStyle=none;html=1;endFill=0;startFill=0;'
                     f'strokeColor=#000000;startSize=6;endSize=6;startArrow=none;endArrow={ARROW[m]};" edge="1" '
                     f'parent="1"><mxGeometry relative="1" as="geometry"><mxPoint x="{it.x + 6}" y="{y}" '
                     f'as="sourcePoint"/><mxPoint x="{it.x + 34}" y="{y}" as="targetPoint"/></mxGeometry></mxCell>')
            o.append(f'<mxCell id="lgt{i}" value="{q(txt)}" style="text;html=1;align=left;verticalAlign=middle;'
                     f'fontSize=9;spacing=0;{A}" vertex="1" parent="1"><mxGeometry x="{it.x + 40}" y="{y - 7}" '
                     f'width="{it.w - 42}" height="14" as="geometry"/></mxCell>')
        note = ("Dashed box: table of another figure.<br>NN: NOT NULL. UK: UNIQUE on one column.<br>"
                "Under a table's line, or in its note box: value<br>lists, other UNIQUE, CHECK (long: by name), INDEX.")
        o.append(f'<mxCell id="lgn" value="{q(note)}" style="text;html=1;align=left;verticalAlign=top;fontSize=9;'
                 f'spacing=0;spacingLeft=6;{A}" vertex="1" parent="1"><mxGeometry x="{it.x}" y="{it.y + 63}" '
                 f'width="{it.w}" height="54" as="geometry"/></mxCell>')
        return o

    def size(self):
        return max(i.x + i.w for i in self.items) + 56, max(i.y + i.h for i in self.items) + 56
