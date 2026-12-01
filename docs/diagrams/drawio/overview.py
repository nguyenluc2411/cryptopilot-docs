"""Generates the logical ERD overview (tables, columns, PK/FK/UK, crow's foot) as a page of a draw.io file.

Input:  the schema JSON written by logical_schema.sql on a database migrated to the latest version.
Layout: tables in module order, cut into columns of nearly equal height (linear partition), so the page is
        compact enough to read as a whole.
Lines:  orthogonal, found by A* on a 6 px lattice like the conceptual page: cost = length + bends + crossings
        + running next to another line; lines that share a table may run on one trunk, a line of unrelated
        tables on top of another is heavily penalised. The FK end leaves from the row of its column; the
        referenced ends are spread 12 px apart, ordered by where their lines head, the rest on top/bottom.
Notation: crow's foot from the constraints themselves: FK NOT NULL -> exactly one (||), nullable -> zero or
        one (O|); a unique FK -> one-to-one; otherwise zero or many. Two rules the database cannot state are
        taken from the conceptual model: an order list has 1..* orders, a futures position has 1..* fills.
Other pages of the output file are kept; the page "Logical ERD" is replaced.

Usage: python overview.py   (ERD_COLS, ERD_CHAN tune columns/channel). Reads erd_schema.json, writes the page
"Figure 2.17 Logical overview" of CryptoPilot_SDD_ERD.drawio (all 68 tables on one page, for the whole picture;
Figures 2.2-2.16 stay the readable, printable detail).
"""
import heapq
import json
import os
import re
import sys
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA = os.path.join(HERE, "erd_schema.json")
OUT = os.path.join(HERE, "CryptoPilot_SDD_ERD.drawio")
PAGE = "Figure 2.17 Logical overview"

HEAD, ROW, KEYW = 26, 18, 38     # header height, row height, width of the key column
CHAR = 6.4                       # average width of an 11 px character

EXCLUDED = set()                 # the overview shows every table of the database
SKIP_COLS = {"version"}          # optimistic-locking counter, a technical column

from erd_engine import MANY as CHILD_MANY   # same two rules as Figures 2.2-2.16 (from the conceptual model)
ARROW = {"1": "ERmandOne", "01": "ERzeroToOne", "1N": "ERoneToMany", "0N": "ERzeroToMany"}

# ---------------------------------------------------------------- schema (erd_schema.json, as Figures 2.2-2.16)
with open(SCHEMA, encoding="utf-8") as f:
    J = json.load(f)
TABLES = sorted(set(J["tables"]) - EXCLUDED)
S = {"cols": [{"t": t, "c": c["n"], "type": c["t"], "nn": c["nn"]} for t in TABLES for c in J["tables"][t]["cols"]]}
COLS = {t: [c for c in S["cols"] if c["t"] == t and c["c"] not in SKIP_COLS] for t in TABLES}
PK = {t: list(J["tables"][t]["pk"]) for t in TABLES}
UK = {t: set(J["tables"][t]["uk"]) for t in TABLES}
FKS = sorted((f["t"], f["c"][0], f["rt"], f["rc"][0]) for f in J["fks"] if f["t"] in PK and f["rt"] in PK)
FK_COLS = {(t, c) for t, c, _, _ in FKS}
NN = {(c["t"], c["c"]): c["nn"] for c in S["cols"]}


def short_type(t):
    t = t.replace("character varying", "varchar").replace("timestamp with time zone", "timestamp")
    t = t.replace("numeric", "decimal").replace("integer", "int").replace("jsonb", "json")
    return t


def key_of(t, c):
    k = []
    if c in PK[t]:
        k.append("PK")
    if (t, c) in FK_COLS:
        k.append("FK")
    if c in UK[t] and c not in PK[t]:
        k.append("UK")
    return ",".join(k)


ROWS = {}
for t in TABLES:
    cols = sorted(COLS[t], key=lambda c: (c["c"] not in PK[t], (t, c["c"]) not in FK_COLS))  # stable: script order
    ROWS[t] = [(key_of(t, c["c"]), c["c"],
                short_type(c["type"]) + ("  NN" if c["nn"] and c["c"] not in PK[t] else "")) for c in cols]
NAMEW = max(len(c) for t in TABLES for _, c, _ in ROWS[t])
TYPEW = max(len(ty) for t in TABLES for _, _, ty in ROWS[t])
W = int(max(KEYW + 10 + (NAMEW + TYPEW + 3) * CHAR, max(len(t) for t in TABLES) * 7.2 + 30) // 10 * 10 + 10)
HGT = {t: HEAD + ROW * len(ROWS[t]) for t in TABLES}
ROW_OF = {(t, c): i for t in TABLES for i, (_, c, _) in enumerate(ROWS[t])}


# ---------------------------------------------------------------- layout: balanced columns (masonry)
# Tables follow one another in module order and are cut into COLS columns of nearly equal height
# (linear partition by dynamic programming), so the page has almost no empty area.
ORDER = [
    "academy_topic", "academy_article", "academy_term", "academy_progress",
    "subscription_package", "subscription_order", "user_subscription",
    "post_media", "forum_post", "post_coin", "forum_comment", "engagement", "post_report", "user_relation",
    "user_profile", "user_token", "user_device", "audit_log", "system_setting", "ai_configuration",
    "user_account",
    "notification", "alert", "watchlist", "ai_conversation", "ai_message", "equity_snapshot",
    "futures_account_config",
    "trading_strategy", "trading_journal", "trading_journal_level_change", "trading_plan", "trading_plan_warning",
    "order_list", "trade_order", "order_fill", "futures_position", "futures_margin_adjustment",
    "futures_symbol_config",
    "wallet_balance", "wallet_ledger_entry", "wallet_reset", "legacy_paper_account", "legacy_paper_transfer", "coin", "crypto_pair",
    "ohlcv", "technical_indicator", "spot_market_data", "futures_market_data", "funding_rate_history",
    "leverage_bracket", "chart_layout", "chart_drawing",
    "news_article_coin", "news_article", "news_article_tag", "news_tag", "news_source", "news_crawl_log",
    "market_incident", "dropped_backfill_gap", "binance_ban", "matching_watermark", "order_matching_watermark",
    "system_event", "event_publication", "verification_resend_attempt",
]
assert sorted(ORDER) == TABLES, set(ORDER) ^ set(TABLES)
COLS_N = int(os.environ.get("ERD_COLS", "9"))
GAP_Y = 48                      # between two tables of one column (room for top/bottom line ends)
CHAN = int(os.environ.get("ERD_CHAN", "144"))   # channel between two columns, where the lines run
G = 6                           # routing lattice
STUB = 18                       # straight run at each end for the crow's foot symbol
heights = [HGT[t] + GAP_Y for t in ORDER]


def partition(hs, k):
    """Cut hs into k consecutive groups minimising the tallest group."""
    n = len(hs)
    pre = [0]
    for h in hs:
        pre.append(pre[-1] + h)
    best = [[float("inf")] * (k + 1) for _ in range(n + 1)]
    cut = [[0] * (k + 1) for _ in range(n + 1)]
    best[0][0] = 0
    for i in range(1, n + 1):
        for j in range(1, k + 1):
            for m in range(j - 1, i):
                v = max(best[m][j - 1], pre[i] - pre[m])
                if v < best[i][j]:
                    best[i][j], cut[i][j] = v, m
    groups, i = [], n
    for j in range(k, 0, -1):
        m = cut[i][j]
        groups.append(list(range(m, i)))
        i = m
    return groups[::-1]


COLUMN = {}
BOX = {}
for ci, grp in enumerate(partition(heights, COLS_N)):
    y = CHAN // 2
    for idx in grp:
        t = ORDER[idx]
        x = CHAN // 2 + ci * (W + CHAN)
        BOX[t] = (round(x / G) * G, round(y / G) * G, W, HGT[t])
        COLUMN[t] = ci
        y += HGT[t] + GAP_Y
COL_BOTTOM = {ci: max(BOX[t][1] + BOX[t][3] for t in BOX if COLUMN[t] == ci) for ci in range(COLS_N)}

# ---------------------------------------------------------------- line ends
# FK end: on the row of its column, on the side that faces the referenced table (same column: right side).
# Referenced end: on the facing side, on free 12 px slots; when a side is full the rest go to the top/bottom.
PORT = {}
FK_SIDE = {}
for i, (ct, cc, pt, pc) in enumerate(FKS):
    side = "right" if COLUMN[pt] >= COLUMN[ct] else "left"
    if ct == pt:
        side = "right"
    FK_SIDE[i] = side
    x, y, w, h = BOX[ct]
    py = y + HEAD + ROW * ROW_OF[(ct, cc)] + ROW / 2
    PORT[(i, 0)] = (x + w, py, 1, 0) if side == "right" else (x, py, -1, 0)


def pk_side(i):
    ct, _, pt, _ = FKS[i]
    if ct == pt:
        return "right"
    return "left" if COLUMN[ct] < COLUMN[pt] else "right" if COLUMN[ct] > COLUMN[pt] else "right"


REFS = {}
for i, (ct, cc, pt, pc) in enumerate(FKS):
    REFS.setdefault(pt, []).append(i)


def slots_on(t, side):
    x, y, w, h = BOX[t]
    taken = [PORT[(j, 0)][1] for j, (ct, _, _, _) in enumerate(FKS) if ct == t and FK_SIDE[j] == side]
    slots = [y + HEAD + 6 + k * 12 for k in range(int((h - HEAD - 6) // 12) + 1)]
    return [s_ for s_ in slots if all(abs(s_ - z) >= 10 for z in taken)]


def place_referenced(key):
    for t, ends in REFS.items():
        x, y, w, h = BOX[t]
        free = {s_: slots_on(t, s_) for s_ in ("left", "right")}
        by = {"left": [], "right": []}
        for i in sorted(ends, key=lambda i: key(i, t)):
            by[pk_side(i)].append(i)
        # a full side hands its farthest ends to the other side while that one has room
        for full, other in (("left", "right"), ("right", "left")):
            while len(by[full]) > len(free[full]) and len(by[other]) < len(free[other]):
                move = max(by[full], key=lambda i: abs(COLUMN[FKS[i][0]] - COLUMN[t]) * -1)
                by[full].remove(move)
                by[other].append(move)
            by[other].sort(key=lambda i: key(i, t))
        for side, lst in by.items():
            slots = free[side]
            north, south = [], []
            if len(slots) < len(lst):
                extra = len(lst) - len(slots)
                north = lst[:(extra + 1) // 2]
                south = lst[len(lst) - extra // 2:] if extra // 2 else []
                lst = lst[len(north):len(lst) - len(south)]
            for group, top in ((north, True), (south, False)):
                for k, i in enumerate(group):
                    frac = (k + 1) / (len(group) + 1) / 2
                    px = x + w * (frac if side == "left" else 1 - frac)
                    PORT[(i, 1)] = (round(px / G) * G, y, 0, -1) if top else (round(px / G) * G, y + h, 0, 1)
            if len(lst) > 1:
                pick = [slots[round(k * (len(slots) - 1) / (len(lst) - 1))] for k in range(len(lst))]
            else:
                pick = [slots[len(slots) // 2]] if lst else []
            for i, py in zip(lst, pick):
                PORT[(i, 1)] = (x + w, py, 1, 0) if side == "right" else (x, py, -1, 0)


place_referenced(lambda i, t: PORT[(i, 0)][1])

# ---------------------------------------------------------------- A* routing (as for the conceptual page)
GW = int((max(b[0] + b[2] for b in BOX.values()) + CHAN) // G) + 2
GH = int((max(b[1] + b[3] for b in BOX.values()) + CHAN) // G) + 2
blocked = [[False] * GH for _ in range(GW)]
for (x, y, w, h) in BOX.values():
    for gx in range(int(x // G) - 1, int((x + w) // G) + 2):
        for gy in range(int(y // G) - 1, int((y + h) // G) + 2):
            if 0 <= gx < GW and 0 <= gy < GH:
                blocked[gx][gy] = True
H_USE, V_USE = {}, {}
STUB_CELLS = set()
ENDS_OF = [{i} for i in range(len(FKS))]   # no trunks: every line is its own (lines never run on each other)
BEND, CROSS, OVERLAP, NEAR, SHARE = 8, 4, 400, 3, 0.35


def cell(p, s):
    x, y, dx, dy = p
    return int(round(x / G)) + dx * s, int(round(y / G)) + dy * s


def reserve_stubs():
    STUB_CELLS.clear()
    for p in PORT.values():
        for s in range(0, STUB // G + 1):
            STUB_CELLS.add(cell(p, s))


def astar(a, b, adir, bdir, cur):
    mine = ENDS_OF[cur]
    tx, ty = b
    start = (a[0], a[1], adir)
    openq = [(0, 0, start)]
    g = {start: 0}
    prev = {}
    while openq:
        _, cost, st = heapq.heappop(openq)
        x, y, d = st
        if (x, y) == (tx, ty) and d == bdir:
            path = [(x, y)]
            while st in prev:
                st = prev[st]
                path.append((st[0], st[1]))
            return path[::-1]
        if cost > g.get(st, 1e18):
            continue
        for nd in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if nd == (-d[0], -d[1]):
                continue
            nx, ny = x + nd[0], y + nd[1]
            if not (0 <= nx < GW and 0 <= ny < GH) or ((blocked[nx][ny] or (nx, ny) in STUB_CELLS)
                                                      and (nx, ny) != (tx, ty)):
                continue
            horiz = nd[1] == 0
            same, other = (H_USE, V_USE) if horiz else (V_USE, H_USE)
            here = same.get((nx, ny), ())
            foreign = sum(1 for e in here if not (ENDS_OF[e] & mine))
            c = (SHARE if here and not foreign else 1) + (BEND if nd != d else 0)
            c += OVERLAP * foreign + CROSS * bool(other.get((nx, ny)))
            for off in (-1, 1):
                nb = (nx, ny + off) if horiz else (nx + off, ny)
                c += NEAR * sum(1 for e in same.get(nb, ()) if not (ENDS_OF[e] & mine))
            ns = (nx, ny, nd)
            if cost + c < g.get(ns, 1e18):
                g[ns] = cost + c
                prev[ns] = st
                heapq.heappush(openq, (cost + c + SHARE * (abs(nx - tx) + abs(ny - ty)), cost + c, ns))
    return None


def mark(path, i, sign):
    hs, vs = set(), set()
    for (x0, y0), (x1, y1) in zip(path, path[1:]):
        (hs if y0 == y1 else vs).update(((x0, y0), (x1, y1)))
    for use, cs in ((H_USE, hs), (V_USE, vs)):
        for c_ in cs:
            lst = use.setdefault(c_, [])
            if sign > 0:
                lst.append(i)
            else:
                lst.remove(i)


def route(i):
    p0, p1 = PORT[(i, 0)], PORT[(i, 1)]
    path = astar(cell(p0, STUB // G), cell(p1, STUB // G), (p0[2], p0[3]), (-p1[2], -p1[3]), i)
    if path is None:
        raise SystemExit(f"no route for {FKS[i]}")
    return path


def route_all():
    H_USE.clear()
    V_USE.clear()
    reserve_stubs()
    order = sorted(range(len(FKS)), key=lambda i: abs(PORT[(i, 0)][0] - PORT[(i, 1)][0])
                   + abs(PORT[(i, 0)][1] - PORT[(i, 1)][1]))
    paths = {}
    for i in order:
        paths[i] = route(i)
        mark(paths[i], i, 1)
    for _ in range(int(os.environ.get("ERD_PASSES", "3"))):   # rip-up passes with every other line in place
        for i in order:
            mark(paths[i], i, -1)
            paths[i] = route(i)
            mark(paths[i], i, 1)
    return paths


def corners(path):
    pts = [path[0]]
    for a, b, c in zip(path, path[1:], path[2:]):
        if (b[0] - a[0], b[1] - a[1]) != (c[0] - b[0], c[1] - b[1]):
            pts.append(b)
    pts.append(path[-1])
    return [(x * G, y * G) for x, y in pts]


PATHS = route_all()


def heads_to(i, t):
    """Where the line of referenced end i heads once it leaves its side (for ordering the ends)."""
    pts = corners(PATHS[i])[::-1]
    for p in pts[1:]:
        if p[1] != pts[0][1]:
            return p[1]
    return PORT[(i, 0)][1]


place_referenced(heads_to)
PATHS = route_all()
crossings = sum(1 for c_ in H_USE if H_USE[c_] and V_USE.get(c_))
foreign = sum(1 for use in (H_USE, V_USE) for lst in use.values()
              if any(not (ENDS_OF[a] & ENDS_OF[b]) for a in lst for b in lst if a < b))
WIDTH = GW * G
HEIGHT = max(COL_BOTTOM.values()) + CHAN // 2
print(f"tables {len(TABLES)} fks {len(FKS)} size {WIDTH}x{HEIGHT} crossings {crossings} "
      f"overlaps {foreign}")


# ---------------------------------------------------------------- draw.io cells
cells = []
CELL = ("shape=partialRectangle;html=1;whiteSpace=wrap;connectable=0;fillColor=none;top=0;left=0;"
        "strokeColor=#000000;fontColor=#000000;fontSize=11;overflow=hidden;")
for t in TABLES:
    x, y, w, h = BOX[t]
    cells.append(f'<mxCell id="tb_{t}" value="{t}" style="swimlane;startSize={HEAD};html=1;collapsible=0;'
                 'fillColor=#ffffff;swimlaneFillColor=#ffffff;strokeColor=#000000;fontColor=#000000;fontSize=12;'
                 f'fontStyle=1;rounded=0;" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" '
                 f'height="{h}" as="geometry"/></mxCell>')
    last_pk = max((i for i, (k, _, _) in enumerate(ROWS[t]) if "PK" in k), default=-1)
    for i, (k, c, ty) in enumerate(ROWS[t]):
        ry = HEAD + ROW * i
        b = 1 if i == last_pk else 0
        name = f"<u>{escape(c)}</u>" if "PK" in k else escape(c)
        cells.append(f'<mxCell id="k_{t}_{i}" value="{k}" style="{CELL}bottom={b};right=1;align=center;'
                     f'fontStyle=1;" vertex="1" parent="tb_{t}"><mxGeometry y="{ry}" width="{KEYW}" '
                     f'height="{ROW}" as="geometry"/></mxCell>')
        cells.append(f'<mxCell id="c_{t}_{i}" value="{escape(name)}" style="{CELL}bottom={b};right=0;align=left;'
                     f'spacingLeft=6;" vertex="1" parent="tb_{t}"><mxGeometry x="{KEYW}" y="{ry}" '
                     f'width="{W - KEYW}" height="{ROW}" as="geometry"/></mxCell>')
        cells.append(f'<mxCell id="y_{t}_{i}" value="{escape(ty)}" style="{CELL}bottom=0;right=0;align=right;'
                     f'spacingRight=6;fontStyle=2;" vertex="1" parent="tb_{t}"><mxGeometry x="{W - 120}" '
                     f'y="{ry}" width="120" height="{ROW}" as="geometry"/></mxCell>')

clamp = lambda v: min(1.0, max(0.0, v))
for i, (ct, cc, pt, pc) in enumerate(FKS):
    s0, s1 = PORT[(i, 0)], PORT[(i, 1)]
    child_m = CHILD_MANY.get((ct, cc)) or ("01" if PK[ct] == [cc] or cc in UK[ct] else "0N")
    parent_m = "1" if NN[(ct, cc)] else "01"
    cx, cy, cw, ch = BOX[ct]
    px, py, pw, ph = BOX[pt]
    way_pts = corners(PATHS[i])
    # end exactly in line with the first/last lattice point, so the short end piece is straight (not 1 px off)
    s0 = (way_pts[0][0], s0[1]) if s0[2] == 0 else (s0[0], way_pts[0][1])
    s1 = (way_pts[-1][0], s1[1]) if s1[2] == 0 else (s1[0], way_pts[-1][1])
    style = ("edgeStyle=none;html=1;rounded=0;endFill=0;startFill=0;strokeColor=#000000;jumpStyle=arc;jumpSize=6;"
             f"startArrow={ARROW[child_m]};endArrow={ARROW[parent_m]};startSize=7;endSize=7;"
             f"exitX={clamp((s0[0] - cx) / cw):.6f};exitY={clamp((s0[1] - cy) / ch):.6f};exitDx=0;exitDy=0;"
             f"exitPerimeter=0;entryX={clamp((s1[0] - px) / pw):.6f};entryY={clamp((s1[1] - py) / ph):.6f};"
             "entryDx=0;entryDy=0;entryPerimeter=0;")
    way = "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in way_pts)
    cells.append(f'<mxCell id="fk{i}" value="" style="{style}" edge="1" parent="1" source="tb_{ct}" '
                 f'target="tb_{pt}"><mxGeometry relative="1" as="geometry"><Array as="points">{way}</Array>'
                 '</mxGeometry></mxCell>')

# ---------------------------------------------------------------- legend, in the space under the shortest column
rows = [
    ("1", "exactly one (FK NOT NULL)"),
    ("01", "zero or one (nullable FK, unique FK)"),
    ("0N", "zero or many"),
    ("1N", "one or many (from the conceptual model)"),
]
foot = ("<b>PK</b> primary key (underlined) · <b>FK</b> foreign key · <b>UK</b> UNIQUE on one column · <b>NN</b> NOT "
        "NULL. A FK line leaves from the row of its column. All 68 tables; the column <i>version</i> (optimistic "
        "locking) is left out. CHECK, other UNIQUE and INDEX: notes in Figures 2.2-2.16.")
low = min(COL_BOTTOM, key=COL_BOTTOM.get)
LX, LY, LW = CHAN // 2 + low * (W + CHAN), COL_BOTTOM[low] + 30, W
LH = 30 + 22 * len(rows) + 96
cells.append(f'<mxCell id="lg" value="Legend (crow\'s foot)" style="swimlane;startSize=24;html=1;'
             'fillColor=#ffffff;strokeColor=#000000;fontColor=#000000;fontStyle=1;fontSize=12;align=left;'
             f'spacingLeft=8;collapsible=0;" vertex="1" parent="1"><mxGeometry x="{LX}" y="{LY}" width="{LW}" '
             f'height="{LH}" as="geometry"/></mxCell>')
for i, (m, txt) in enumerate(rows):
    y = LY + 36 + i * 22
    cells.append(f'<mxCell id="lgl{i}" value="" style="edgeStyle=none;html=1;endFill=0;startFill=0;'
                 f'strokeColor=#000000;startSize=8;endSize=8;startArrow=none;endArrow={ARROW[m]};" edge="1" '
                 f'parent="1"><mxGeometry relative="1" as="geometry"><mxPoint x="{LX + 10}" y="{y}" '
                 f'as="sourcePoint"/><mxPoint x="{LX + 60}" y="{y}" as="targetPoint"/></mxGeometry></mxCell>')
    cells.append(f'<mxCell id="lgt{i}" value="{escape(txt)}" style="text;html=1;align=left;verticalAlign=middle;'
                 f'whiteSpace=wrap;fontSize=10;fontColor=#000000;" vertex="1" parent="1"><mxGeometry '
                 f'x="{LX + 68}" y="{y - 10}" width="{LW - 74}" height="20" as="geometry"/></mxCell>')
cells.append(f'<mxCell id="lgf" value="{escape(foot)}" style="text;html=1;align=left;verticalAlign=top;'
             f'whiteSpace=wrap;fontSize=10;fontColor=#000000;" vertex="1" parent="1"><mxGeometry x="{LX + 6}" '
             f'y="{LY + 30 + 22 * len(rows)}" width="{LW - 12}" height="90" as="geometry"/></mxCell>')

page = (f'<diagram name="{PAGE}" id="logical"><mxGraphModel grid="0" page="0" background="#ffffff">'
        '<root><mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(cells) + '</root></mxGraphModel></diagram>')
pages = []
if os.path.exists(OUT):
    with open(OUT, encoding="utf-8") as f:
        old = f.read()
    pages = [m.group(0) for m in re.finditer(r"<diagram[^>]*>.*?</diagram>", old, re.S)
             if f'name="{PAGE}"' not in m.group(0)[:200]]
with open(OUT, "w", encoding="utf-8") as f:
    f.write('<mxfile host="drawio">' + "".join(pages) + page + "</mxfile>")
print("ok; pages:", len(pages) + 1)
