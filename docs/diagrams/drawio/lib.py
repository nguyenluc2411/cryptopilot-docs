"""Small draw.io writer that draws UML state machine and activity diagrams in the PlantUML look (monochrome)."""
import html
from math import ceil
from xml.sax.saxutils import escape

F = "fontFamily=Arial;fontColor=#000000;"
STATE = "rounded=1;arcSize=30;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;fontSize=12;" + F
BOXED = ("swimlane;rounded=1;arcSize=8;startSize=26;whiteSpace=wrap;html=1;fillColor=#FFFFFF;swimlaneFillColor=none;"
         "strokeColor=#000000;fontSize=12;fontStyle=0;" + F)
TEXT = "text;html=1;whiteSpace=wrap;align=left;verticalAlign=top;spacingLeft=8;spacingTop=2;fontSize=11;" + F
INIT = "ellipse;html=1;fillColor=#000000;strokeColor=#000000;"
FINAL = "ellipse;html=1;shape=endState;fillColor=#000000;strokeColor=#000000;"
CHOICE = "rhombus;html=1;fillColor=#FFFFFF;strokeColor=#000000;"
HIST = "ellipse;html=1;fillColor=#FFFFFF;strokeColor=#000000;fontSize=12;" + F
ACTION = "rounded=1;arcSize=40;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;fontSize=11;" + F
DECISION = ("shape=hexagon;perimeter=hexagonPerimeter2;fixedSize=1;size=14;whiteSpace=wrap;html=1;fillColor=#FFFFFF;"
            "strokeColor=#000000;fontSize=11;" + F)
LANE = ("swimlane;startSize=30;html=1;fillColor=#FFFFFF;swimlaneFillColor=none;strokeColor=#000000;fontSize=12;"
        "fontStyle=1;" + F)
EDGE = ("edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;html=1;endArrow=block;endFill=1;endSize=7;"
        "strokeColor=#000000;fontSize=11;labelBackgroundColor=#FFFFFF;" + F)


def lab(text):
    """Plain text with \\n line breaks to an XML-escaped html label."""
    return escape(html.escape(text, quote=False).replace("\n", "<br>"), {'"': "&quot;"})


class Diagram:
    def __init__(self, name):
        self.name, self.cells, self.boxes, self.pts, self.n = name, [], {}, [], 0

    def _id(self):
        self.n += 1
        return f"c{self.n}"

    def v(self, cid, text, style, x, y, w, h, first=False):
        cid = cid or self._id()
        self.boxes[cid] = (x, y, w, h)
        cell = (f'<mxCell id="{cid}" value="{lab(text)}" style="{style}" vertex="1" parent="1">'
                f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        if first:
            self.cells.insert(0, cell)
        else:
            self.cells.append(cell)
        return cid

    def state(self, cid, name, x, y, w=150, h=46):
        return self.v(cid, name, STATE, x, y, w, h)

    def boxed(self, cid, name, x, y, w, h, lines=()):
        """A composite state, or a state with internal activities: name compartment above a line."""
        self.v(cid, name, BOXED, x, y, w, h)
        if lines:
            self.v(None, "\n".join(lines), TEXT, x, y + 26, w, h - 26)
        return cid

    def init(self, cid, x, y):
        return self.v(cid, "", INIT, x, y, 22, 22)

    def final(self, cid, x, y):
        return self.v(cid, "", FINAL, x, y, 26, 26)

    def choice(self, cid, x, y):
        return self.v(cid, "", CHOICE, x, y, 30, 30)

    def history(self, cid, x, y):
        return self.v(cid, "H", HIST, x, y, 30, 30)

    def edge(self, s, t, text="", pts=(), ex=None, ey=None, nx=None, ny=None, pos=0.0, off=(0, 0)):
        st = EDGE
        if ex is not None:
            st += f"exitX={ex};exitY={ey};exitDx=0;exitDy=0;"
        if nx is not None:
            st += f"entryX={nx};entryY={ny};entryDx=0;entryDy=0;"
        self.pts.extend(pts)
        p = "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in pts)
        arr = f'<Array as="points">{p}</Array>' if pts else ""
        self.cells.append(
            f'<mxCell id="{self._id()}" value="{lab(text)}" style="{st}" edge="1" parent="1" source="{s}" target="{t}">'
            f'<mxGeometry x="{pos}" y="0" relative="1" as="geometry">{arr}'
            f'<mxPoint x="{off[0]}" y="{off[1]}" as="offset"/></mxGeometry></mxCell>')

    def xml(self, pid):
        return (f'<diagram id="{pid}" name="{escape(self.name)}"><mxGraphModel dx="1200" dy="900" grid="0" gridSize="10" '
                f'guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="0" pageScale="1" pageWidth="1169" '
                f'pageHeight="827" math="0" shadow="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
                f'{"".join(self.cells)}</root></mxGraphModel></diagram>')


def write(path, diagrams):
    with open(path, "w", encoding="utf-8") as f:
        f.write('<mxfile host="drawio" version="24.7.17">'
                + "".join(d.xml(f"p{i + 1}") for i, d in enumerate(diagrams)) + "</mxfile>")


class Activity(Diagram):
    """Lays out a PlantUML-style activity diagram: one lane per actor, one row per step, top to bottom."""

    RH, Y0, MAIN, SIDE = 100, 40, 140, 352

    def __init__(self, name, lanes):
        super().__init__(name)
        self.lanes, x = {}, 0
        for title, w in lanes:
            self.lanes[title] = (x, w)
            x += w
        self.row, self.tail, self.pending, self.mark = 0, None, None, None

    def cx(self, lane, side=False):
        return self.lanes[lane][0] + (self.SIDE if side else self.MAIN)

    def cy(self, row):
        return self.Y0 + row * self.RH + self.RH / 2

    def _node(self, text, style, cx, row, w, h):
        return self.v(None, text, style, cx - w / 2, self.cy(row) - h / 2, w, h)

    @staticmethod
    def _h(text, w):
        per = int(w / 6.2)
        lines = sum(max(1, ceil(len(part) / per)) for part in text.split("\n"))
        return max(40, 15 * lines + 16)

    def _chain(self, nid, **kw):
        if self.tail:
            self.edge(self.tail, nid, self.pending or "", ex=0.5, ey=1, nx=0.5, ny=0, pos=-0.4 if self.pending else 0, **kw)
        if self.mark == "next":
            self.mark = nid
        self.tail, self.pending = nid, None

    def start(self, lane):
        self._chain(self.v(None, "", INIT, self.cx(lane) - 11, self.cy(self.row) - 11, 22, 22))
        self.row += 1

    def act(self, lane, text, side=False, link=True):
        w = 170 if side else 200
        nid = self._node(text, ACTION, self.cx(lane, side), self.row, w, self._h(text, w))
        if link:
            self._chain(nid)
        self.row += 1
        return nid

    def stop(self, lane):
        self._chain(self.v(None, "", FINAL, self.cx(lane) - 13, self.cy(self.row) - 13, 26, 26))
        self.row += 1

    def _decision(self, lane, cond, row):
        return self._node(cond, DECISION, self.cx(lane), row, 250, self._h(cond, 230) + 4)

    def check(self, lane, cond, exit_label, exit_text, cont_label, cont_text=None):
        """A decision whose exit branch ends the flow on the side; the other branch carries on."""
        r = self.row
        d = self._decision(lane, cond, r)
        self._chain(d)
        side = self._node(exit_text, ACTION, self.cx(lane, True), r + 1, 170, self._h(exit_text, 170))
        self.edge(d, side, exit_label, ex=1, ey=0.5, nx=0.5, ny=0, pos=-0.6)
        end = self.v(None, "", FINAL, self.cx(lane, True) - 13, self.cy(r + 2) - 13, 26, 26)
        self.edge(side, end, ex=0.5, ey=1, nx=0.5, ny=0)
        self.row = r + 1
        self.pending = cont_label
        if cont_text:
            self.act(lane, cont_text)

    def choose(self, lane, cond, yes_label, yes_steps, no_label, no_text=None):
        """A decision with two branches that meet again: yes steps below, the no step on the side."""
        r = self.row
        d = self._decision(lane, cond, r)
        self._chain(d)
        self.row = r + 1
        self.pending = yes_label
        for step_lane, text in yes_steps:
            self.act(step_lane, text)
        m = self.v(None, "", CHOICE, self.cx(lane) - 12, self.cy(self.row) - 12, 24, 24)
        self._chain(m)
        if no_text:
            side = self._node(no_text, ACTION, self.cx(lane, True), r + 1, 170, self._h(no_text, 170))
            self.edge(d, side, no_label, ex=1, ey=0.5, nx=0.5, ny=0, pos=-0.6)
            self.edge(side, m, ex=0.5, ey=1, nx=1, ny=0.5)
        else:
            x = self.cx(lane, True)
            self.edge(d, m, no_label, ex=1, ey=0.5, nx=1, ny=0.5, pts=[(x, self.cy(r)), (x, self.cy(self.row))], pos=-0.3)
        self.row += 1

    def loop_start(self):
        self.mark = "next"

    def loop_end(self, lane, cond, back_label, out_label):
        target = self.mark
        d = self._decision(lane, cond, self.row)
        self._chain(d)
        tx, ty, tw, th = self.boxes[target]
        dx, dy, dw, dh = self.boxes[d]
        xk = max(tx + tw, dx + dw) + 30
        self.edge(d, target, back_label, ex=1, ey=0.5, nx=1, ny=0.5,
                  pts=[(xk, dy + dh / 2), (xk, ty + th / 2)], pos=-0.6)
        self.pending = out_label
        self.row += 1

    def switch(self, lane, cond, cases, xs):
        r = self.row
        d = self._decision(lane, cond, r)
        self._chain(d)
        m = self.v(None, "", CHOICE, self.cx(lane) - 12, self.cy(r + 2) - 12, 24, 24)
        for (label, text), x in zip(cases, xs):
            c = self._node(text, ACTION, x, r + 1, 170, self._h(text, 170))
            self.edge(d, c, label, ex=0.5, ey=1, nx=0.5, ny=0, pos=0.8)
            self.edge(c, m, ex=0.5, ey=1, nx=0.5, ny=0)
        self.tail = m
        self.row = r + 3

    def finish(self):
        h = self.Y0 + self.row * self.RH + 20
        for title, (x, w) in reversed(list(self.lanes.items())):
            self.v(None, title, LANE, x, 0, w, h, first=True)
        return self
