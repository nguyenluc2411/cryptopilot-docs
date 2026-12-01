"""Writes page "Figure 2.1 Conceptual" of CryptoPilot_SDD_ERD.drawio: the conceptual ERD of SDD section 2.1.

Crow's foot, entities and named relationships only (no types, keys or junction tables). The entities are those of
Table 2.1; every relationship comes from a foreign key of erd_schema.json (checked below), a many-to-many is one line.
Placement: simulated annealing on a grid (short lines, few straight-line crossings). Lines: the A* router of
erd_engine (orthogonal, every line its own ports, lines never run on each other, crossings kept rare).

Usage: python concept.py        (run erd.py for Figures 2.2-2.7; both keep the other pages of the file)
"""
import json
import math
import os
import random
import re

import erd_engine
from erd_engine import G, Page, q, tw

erd_engine.STUB = 3        # longer straight end: room for the crow's foot before a bend

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "CryptoPilot_SDD_ERD.drawio")

# entity -> table of the logical model
ENT = {
    "User Account": "user_account", "Device": "user_device", "Notification": "notification", "Coin": "coin",
    "Trading Pair": "crypto_pair", "Candle": "ohlcv", "Indicator Snapshot": "technical_indicator",
    "Leverage Bracket": "leverage_bracket", "Watchlist Item": "watchlist", "Alert": "alert",
    "Trading Plan": "trading_plan", "Plan Warning": "trading_plan_warning", "Demo Order": "trade_order",
    "Fill": "order_fill", "Wallet Balance": "wallet_balance", "Ledger Entry": "wallet_ledger_entry",
    "Futures Position": "futures_position", "Trade Record": "trading_journal", "Strategy": "trading_strategy",
    "Subscription Package": "subscription_package", "Subscription Order": "subscription_order",
    "Subscription": "user_subscription", "AI Conversation": "ai_conversation", "AI Message": "ai_message",
    "Forum Post": "forum_post", "Comment": "forum_comment", "Post Media": "post_media",
    "Violation Report": "post_report", "Engagement": "engagement", "News Source": "news_source",
    "News Article": "news_article", "Academy Topic": "academy_topic", "Academy Article": "academy_article",
    "Academy Term": "academy_term",
}

# (A, mark at A, label, mark at B, B, evidence: (child table, FK column) or junction table)
# read: A <label> B; the mark at each end says how many of that entity take part.
REL = [
    ("User Account", "1", "registers", "0N", "Device", ("user_device", "user_id")),
    ("User Account", "1", "receives", "0N", "Notification", ("notification", "user_id")),
    ("Alert", "01", "raises", "0N", "Notification", ("notification", "alert_id")),
    ("Coin", "1", "is base or quote of", "0N", "Trading Pair", ("crypto_pair", "base_coin_id")),
    ("Trading Pair", "1", "has", "0N", "Candle", ("ohlcv", "pair_id")),
    ("Candle", "1", "yields", "01", "Indicator Snapshot", "technical_indicator"),   # same pair, market, timeframe, open_time
    ("Trading Pair", "1", "has", "0N", "Leverage Bracket", ("leverage_bracket", "pair_id")),
    ("User Account", "1", "watches", "0N", "Watchlist Item", ("watchlist", "user_id")),
    ("Watchlist Item", "0N", "is on", "1", "Trading Pair", ("watchlist", "pair_id")),
    ("Watchlist Item", "1", "has", "0N", "Alert", ("alert", "watchlist_id")),
    ("User Account", "1", "creates", "0N", "Trading Plan", ("trading_plan", "user_id")),
    ("Trading Plan", "0N", "is on", "1", "Trading Pair", ("trading_plan", "pair_id")),
    ("Trading Plan", "1", "raises", "0N", "Plan Warning", ("trading_plan_warning", "plan_id")),
    ("User Account", "1", "places", "0N", "Demo Order", ("trade_order", "user_id")),
    ("Trading Plan", "01", "is carried out by", "0N", "Demo Order", ("trade_order", "plan_id")),
    ("Demo Order", "1", "executes in", "0N", "Fill", ("order_fill", "order_id")),
    ("Fill", "1N", "changes", "01", "Futures Position", ("order_fill", "position_id")),
    ("User Account", "1", "opens", "0N", "Futures Position", ("futures_position", "user_id")),
    ("User Account", "1", "holds", "0N", "Wallet Balance", ("wallet_balance", "user_id")),
    ("Wallet Balance", "1", "is changed by", "0N", "Ledger Entry", "wallet_ledger_entry"),   # same user and coin
    ("User Account", "1", "keeps", "0N", "Trade Record", ("trading_journal", "user_id")),
    ("Trading Plan", "01", "is recorded in", "01", "Trade Record", ("trading_journal", "plan_id")),
    ("Demo Order", "01", "is recorded in", "01", "Trade Record", ("trading_journal", "paper_order_id")),
    ("Futures Position", "01", "is recorded in", "01", "Trade Record", ("trading_journal", "paper_position_id")),
    ("Trade Record", "0N", "is classified by", "01", "Strategy", ("trading_journal", "strategy_id")),
    ("User Account", "1", "places", "0N", "Subscription Order", ("subscription_order", "user_id")),
    ("Subscription Order", "0N", "buys", "1", "Subscription Package", ("subscription_order", "package_id")),
    ("Subscription Order", "1", "starts", "01", "Subscription", ("user_subscription", "order_id")),
    ("User Account", "1", "holds", "0N", "Subscription", ("user_subscription", "user_id")),
    ("User Account", "1", "starts", "0N", "AI Conversation", ("ai_conversation", "user_id")),
    ("AI Conversation", "1", "contains", "0N", "AI Message", ("ai_message", "conversation_id")),
    ("User Account", "1", "writes", "0N", "Forum Post", ("forum_post", "author_id")),
    ("Forum Post", "1", "has", "0N", "Comment", ("forum_comment", "post_id")),
    ("User Account", "1", "writes", "0N", "Comment", ("forum_comment", "author_id")),
    ("Forum Post", "1", "attaches", "0N", "Post Media", ("post_media", "post_id")),
    ("Forum Post", "1", "receives", "0N", "Violation Report", ("post_report", "post_id")),
    ("Comment", "01", "receives", "0N", "Violation Report", ("post_report", "comment_id")),
    ("User Account", "1", "files", "0N", "Violation Report", ("post_report", "reporter_id")),
    ("User Account", "1", "gives", "0N", "Engagement", ("engagement", "user_id")),
    ("Forum Post", "01", "receives", "0N", "Engagement", ("engagement", "post_id")),
    ("Comment", "01", "receives", "0N", "Engagement", ("engagement", "comment_id")),
    ("Forum Post", "0N", "is tagged with", "0N", "Coin", "post_coin"),
    ("News Source", "1", "publishes", "0N", "News Article", ("news_article", "source_id")),
    ("News Article", "0N", "mentions", "0N", "Coin", "news_article_coin"),
    ("Academy Topic", "1", "groups", "0N", "Academy Article", ("academy_article", "topic_id")),
    ("Academy Article", "01", "explains", "0N", "Academy Term", ("academy_term", "article_id")),
    ("User Account", "01", "writes", "0N", "Academy Article", ("academy_article", "created_by")),
    ("User Account", "0N", "has read", "0N", "Academy Article", "academy_progress"),
]

ARROW = {"1": "ERmandOne", "01": "ERzeroToOne", "1N": "ERoneToMany", "0N": "ERzeroToMany"}
BW, BH = 154, 42           # entity box (multiples of the lattice)
CROSS = 40          # cost of one crossing in lattice steps (one step = 7 px of detour)
HUB = ("User Account", 238, 70)
CX, CY = 280, 119          # grid pitch
COLS, ROWS = 6, 7
HUBSLOT = (2, 3)


# hand placement by business cluster (column, row); market top left, trading bottom left, community right,
# billing and AI bottom right, Academy in the right column. anneal() below is kept to compare: python concept.py --anneal
POS = {
    "Indicator Snapshot": (0, 0), "Leverage Bracket": (1, 0), "News Source": (4, 1),
    "Candle": (0, 1), "Trading Pair": (1, 1), "Coin": (2, 1), "News Article": (3, 1),
    "Alert": (0, 2), "Watchlist Item": (1, 2), "Engagement": (2, 2), "Forum Post": (3, 2), "Post Media": (4, 2),
    "Notification": (0, 3), "Trading Plan": (1, 3), "User Account": (2, 3), "Comment": (3, 3),
    "Violation Report": (4, 3), "Academy Topic": (5, 3),
    "Plan Warning": (0, 4), "Demo Order": (1, 4), "Device": (2, 4), "Subscription": (3, 4), "AI Conversation": (4, 4),
    "Academy Article": (5, 4),
    "Strategy": (0, 5), "Trade Record": (1, 5), "Wallet Balance": (2, 5), "Subscription Order": (3, 5),
    "AI Message": (4, 5), "Academy Term": (5, 5),
    "Fill": (0, 6), "Futures Position": (1, 6), "Ledger Entry": (2, 6), "Subscription Package": (3, 6),
}


def check(schema):
    """Every relationship rests on a real FK (or junction table) of the schema, with matching optionality."""
    fks = {(f["t"], f["c"][0]): f["rt"] for f in schema["fks"]}
    for a, ma, lab, mb, b, ev in REL:
        if isinstance(ev, str):
            assert ev in schema["tables"], ev
            continue
        assert ev in fks, ("no FK", ev)
        parent = fks[ev]
        assert parent in (ENT[a], ENT[b]), (a, b, ev, parent)
        T = schema["tables"][ev[0]]
        nn = next(c["nn"] for c in T["cols"] if c["n"] == ev[1])
        pmark = ma if parent == ENT[a] else mb
        assert pmark == ("1" if nn else "01"), (a, b, ev, pmark, nn)
    assert set(ENT.values()) <= set(schema["tables"])


# ------------------------------------------------------------------ placement
def seg_cross(p1, p2, p3, p4):
    def o(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return o(p1, p2, p3) * o(p1, p2, p4) < 0 and o(p3, p4, p1) * o(p3, p4, p2) < 0


def cost(pos):
    c = 0
    segs = []
    for a, _, _, _, b, _ in REL:
        (x1, y1), (x2, y2) = pos[a], pos[b]
        dx, dy = abs(x1 - x2), abs(y1 - y2)
        c += dx * 1.0 + dy * 1.3 + (8 if dx and dy else 0)    # straight neighbours are cheapest
        if dx > 1 or dy > 1:
            c += 4 * (max(dx, dy) - 1)
        segs.append((pos[a], pos[b], a, b))
    for i in range(len(segs)):
        for j in range(i + 1, len(segs)):
            s, t = segs[i], segs[j]
            if len({s[2], s[3], t[2], t[3]}) < 4:
                continue
            if seg_cross(s[0], s[1], t[0], t[1]):
                c += 14
    # a line passing straight through a third box
    occ = {v: k for k, v in pos.items()}
    for a, _, _, _, b, _ in REL:
        (x1, y1), (x2, y2) = pos[a], pos[b]
        if x1 == x2:
            for y in range(min(y1, y2) + 1, max(y1, y2)):
                c += 9 if (x1, y) in occ else 0
        elif y1 == y2:
            for x in range(min(x1, x2) + 1, max(x1, x2)):
                c += 9 if (x, y1) in occ else 0
    return c


def polish(pos, slots):
    """Greedy: move any entity to any slot (swapping with its owner) while that lowers the cost."""
    cur = cost(pos)
    better = True
    while better:
        better = False
        for a in list(pos):
            if a == "User Account":
                continue
            for s in slots:
                if s == HUBSLOT or s == pos[a]:
                    continue
                who = next((n for n in pos if pos[n] == s), None)
                old = pos[a]
                pos[a] = s
                if who:
                    pos[who] = old
                nc = cost(pos)
                if nc < cur - 1e-9:
                    cur, better = nc, True
                else:
                    pos[a] = old
                    if who:
                        pos[who] = s
    return cur


def anneal(seed=3, steps=40000):
    rnd = random.Random(seed)
    names = list(ENT)
    slots = [(x, y) for x in range(COLS) for y in range(ROWS)]
    best_pos, best_c = None, 1e18
    for restart in range(4):
        rnd.shuffle(slots)
        pos = {n: slots[i] for i, n in enumerate(names)}
        pos["User Account"], other = HUBSLOT, pos["User Account"]
        for n in names:
            if n != "User Account" and pos[n] == HUBSLOT:
                pos[n] = other
        cur = cost(pos)
        T = 30.0
        for k in range(steps):
            T = 30.0 * (1 - k / steps) + 0.05
            a = rnd.choice(names)
            if a == "User Account":
                continue
            s = rnd.choice(slots)
            if s == HUBSLOT:
                continue
            who = next((n for n in names if pos[n] == s), None)
            old_a = pos[a]
            pos[a] = s
            if who:
                pos[who] = old_a
            nc = cost(pos)
            if nc <= cur or rnd.random() < math.exp((cur - nc) / T):
                cur = nc
            else:
                pos[a] = old_a
                if who:
                    pos[who] = s
        cur = polish(pos, slots)
        if cur < best_c:
            best_c, best_pos = cur, dict(pos)
        print("restart", restart, "cost", round(cur))
    return best_pos


# ------------------------------------------------------------------ routing on erd_engine
class Ent:
    kind = "entity"


class ConceptPage(Page):
    def __init__(self, pos):
        self.items, self.gapx, self.gapy, self.prefer = [], 0, 0, {}
        self.name = "Figure 2.1 Conceptual"
        xs = sorted({p[0] for p in pos.values()})
        ys = sorted({p[1] for p in pos.values()})
        self.box = {}
        for n, (gx, gy) in pos.items():
            it = Ent()
            it.base, it.id = n, "ent_" + re.sub(r"\W", "_", n.lower())
            w, h = (HUB[1], HUB[2]) if n == HUB[0] else (BW, BH)
            cx, cy = 28 + xs.index(gx) * CX + BW // 2 + 35, 28 + ys.index(gy) * CY + HUB[2] // 2
            it.w, it.h = w, h
            it.x, it.y = (cx - w // 2) // G * G, (cy - h // 2) // G * G
            self.items.append(it)
            self.box[n] = it
        self.edges = []
        for a, ma, lab, mb, b, _ in REL:
            self.edges.append(dict(ct=a, cc=lab, pt=b, child=self.box[a], pool=[self.box[b]], ma=ma, mb=mb, label=lab))

    @staticmethod
    def spots(it):
        xs = range(it.x + 14, it.x + it.w - 13, 14)
        ys = range(it.y + 14, it.y + it.h - 13, 14)
        return ([(x, it.y, 0, -1) for x in xs] + [(x, it.y + it.h, 0, 1) for x in xs] +
                [(it.x, y, -1, 0) for y in ys] + [(it.x + it.w, y, 1, 0) for y in ys])

    def child_ports(self, e):
        return self.spots(e["child"])

    def parent_ports(self, e):
        it = e["pool"][0]
        return [s + (it, 0) for s in self.spots(it)]

    def xml(self, pid):
        A = "fontFamily=Arial;fontColor=#000000;"
        out = ['<mxCell id="0"/><mxCell id="1" parent="0"/>']
        for it in self.items:
            out.append(f'<mxCell id="{it.id}" value="{q(it.base)}" style="rounded=0;whiteSpace=wrap;html=1;'
                       f'fillColor=#FFFFFF;strokeColor=#000000;fontSize=13;fontStyle=1;{A}" vertex="1" parent="1">'
                       f'<mxGeometry x="{it.x}" y="{it.y}" width="{it.w}" height="{it.h}" as="geometry"/></mxCell>')
        labels, self.done_labels = [], []
        for ei, e in enumerate(self.edges):
            rec = self.paths[ei]
            p, port, c, r = rec["p"], rec["port"], e["child"], rec["r"]
            pts = self.corners(rec["cells"])
            st = ("edgeStyle=none;html=1;rounded=0;endFill=0;startFill=0;strokeColor=#000000;jumpStyle=arc;jumpSize=6;"
                  f"startArrow={ARROW[e['ma']]};endArrow={ARROW[e['mb']]};startSize=7;endSize=7;"
                  f"exitX={(p[0] - c.x) / c.w:.5f};exitY={(p[1] - c.y) / c.h:.5f};exitDx=0;exitDy=0;exitPerimeter=0;"
                  f"entryX={(port[0] - r.x) / r.w:.5f};entryY={(port[1] - r.y) / r.h:.5f};entryDx=0;entryDy=0;"
                  "entryPerimeter=0;")
            inner = "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in pts)
            out.append(f'<mxCell id="rel{ei}" value="" style="{st}" edge="1" parent="1" source="{c.id}" '
                       f'target="{r.id}"><mxGeometry relative="1" as="geometry"><Array as="points">{inner}</Array>'
                       '</mxGeometry></mxCell>')
            labels.append(self.label_at(ei, e, pts))
        placed = []
        for ei, (lx, ly, w, h, txt) in enumerate(labels):
            out.append(f'<mxCell id="lab{ei}" value="{q(txt)}" style="text;html=1;align=center;verticalAlign=middle;'
                       f'fontSize=12;spacing=0;labelBackgroundColor=#FFFFFF;{A}" vertex="1" parent="1">'
                       f'<mxGeometry x="{lx:.1f}" y="{ly:.1f}" width="{w:.1f}" height="{h}" as="geometry"/></mxCell>')
            placed.append((lx, ly, w, h))
        self.labels = placed
        return (f'<diagram name="{q(self.name)}" id="{pid}"><mxGraphModel grid="0" page="0" background="#FFFFFF">'
                '<root>' + "".join(out) + '</root></mxGraphModel></diagram>')

    def label_at(self, ei, e, pts):
        """On a straight piece of the line, clear of both crow's feet (22 px), where the label box hits the fewest
        boxes, other lines and labels already placed; if no piece is long enough, beside the longest piece."""
        txt = e["label"]
        w, h = tw(txt, 12) + 4, 14
        cands = []
        for k, (a, b) in enumerate(zip(pts, pts[1:])):
            horiz = a[1] == b[1]
            ln = abs(a[0] - b[0]) + abs(a[1] - b[1])
            need = (w if horiz else h) + 44
            for t in (.5, .4, .6, .3, .7, .2, .8):
                mx, my = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                off = min(abs(t * ln), abs((1 - t) * ln))
                if off - (w if horiz else h) / 2 < 22:
                    continue
                cands.append(((mx - w / 2, my - h / 2, w, h), abs(t - .5)))
        if not cands:
            a, b = max(zip(pts, pts[1:]), key=lambda s: abs(s[0][0] - s[1][0]) + abs(s[0][1] - s[1][1]))
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            if a[1] == b[1]:
                cands = [((mx - w / 2, my - h - 2, w, h), 1), ((mx - w / 2, my + 2, w, h), 1)]
            else:
                cands = [((mx + 3, my - h / 2, w, h), 1), ((mx - w - 3, my - h / 2, w, h), 1)]
        box = min(cands, key=lambda c: (self.hits(c[0], ei), c[1]))[0]
        self.done_labels.append(box)
        return box + (txt,)

    def hits(self, box, me):
        x, y, w, h = box
        n = 0
        for lx, ly, lw, lh in self.done_labels:
            if x < lx + lw and x + w > lx and y < ly + lh and y + h > ly:
                n += 10
        for it in self.items:
            if x < it.x + it.w and x + w > it.x and y < it.y + it.h and y + h > it.y:
                n += 10
        for ei, rec in self.paths.items():
            if ei == me:
                continue
            for a, b in zip(self.corners(rec["cells"]), self.corners(rec["cells"])[1:]):
                x0, x1 = sorted((a[0], b[0]))
                y0, y1 = sorted((a[1], b[1]))
                if x0 <= x + w + 6 and x1 >= x - 6 and y0 <= y + h + 6 and y1 >= y - 6:   # 6 px of air
                    n += 1
        return n


def main():
    schema = json.load(open(os.path.join(HERE, "erd_schema.json"), encoding="utf-8"))
    check(schema)
    import sys
    assert set(POS) == set(ENT) and len(set(POS.values())) == len(POS)
    pos = anneal() if "--anneal" in sys.argv else POS
    print("layout cost", round(cost(pos)))
    for y in range(ROWS):
        print(" | ".join(f"{next((n for n, p in pos.items() if p == (x, y)), ''):20}" for x in range(COLS)))
    p = ConceptPage(pos)
    stats = p.route(tries=40, rounds=1500, cross_cost=CROSS)
    w, h = p.size()
    print(f"conceptual: {len(ENT)} entities, {len(REL)} relationships, {w}x{h}, {stats}")
    page = p.xml("erd2")
    old = ""
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as f:
            old = "".join(m.group(0) for m in re.finditer(r'<diagram name="Figure 2\.(?:[2-9]|1\d)[^>]*>.*?</diagram>',
                                                           f.read(), re.S))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write('<mxfile host="drawio">' + page + old + "</mxfile>")


if __name__ == "__main__":
    main()
