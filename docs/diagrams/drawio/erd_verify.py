"""Checks CryptoPilot_SDD_ERD.drawio against erd_schema.json: tables, columns, CHECK values, every FK drawn with the
right ends and symbols, orthogonal lines, no line through a table or note; every value list, UNIQUE, CHECK and
INDEX of the notes (erd_notes.py) is written under its table or in its NOTE box.
Measured on the drawn geometry: lines running on each other, lines sharing an end, lines touching, crossings."""
import json
import re
import xml.etree.ElementTree as ET
from html import unescape

from erd_engine import TECH

D = json.load(open("erd_schema.json", encoding="utf-8"))
root = ET.parse("CryptoPilot_SDD_ERD.drawio").getroot()
seen_tables, drawn, problems = {}, set(), []
strip = lambda s: unescape(re.sub(r"<[^>]+>", "", s or ""))
for page in root.findall("diagram"):
    cells = list(page.iter("mxCell"))
    by = {c.get("id"): c for c in cells}
    rects, lines = {}, []
    for c in cells:
        g = c.find("mxGeometry")
        if c.get("vertex") and c.get("parent") == "1" and g is not None and c.get("id", "").split("_")[0] in ("table", "ref", "note"):
            rects[c.get("id")] = tuple(float(g.get(k)) for k in ("x", "y", "width", "height"))
        if (c.get("id") or "").startswith("table_") and not page.get("name").startswith("Figure 2.1 ") and c.get("parent") == "1":
            t = c.get("value")
            assert t not in seen_tables, t
            seen_tables[t] = page.get("name")
            names = [strip(k.get("value")) for k in cells if k.get("parent") == c.get("id") and re.search(r"_n\d+$", k.get("id"))]
            want = [x["n"] for x in D["tables"][t]["cols"] if x["n"] not in TECH]
            if sorted(names) != sorted(want):
                problems.append(("columns", t, set(names) ^ set(want)))
            chk = next((k for k in cells if k.get("id") == c.get("id") + "_chk"), None)
            if chk is None:
                chk = next((k for k in cells if k.get("id") == f"note_{t}_0"), None)
            text = strip((chk.get("value") or "").replace("<br>", " ")) if chk is not None else ""
            flat = re.sub(r"\s+", "", text.replace("\xa0", ""))
            for kind, items in D.get("notes", {}).get(t, {}).items():
                for x in items:
                    if re.sub(r"\s+", "", x) not in flat:
                        problems.append(("note", t, kind, x))
            if D.get("notes", {}).get(t, {}).get("unique") and "UNIQUE" not in text:
                problems.append(("note", t, "UNIQUE label"))
            for col, vals in D["tables"][t]["enums"].items():
                for v in vals:
                    if not re.search(rf"(?<![A-Z_0-9a-z]){re.escape(v)}(?![A-Z_0-9a-z])", text) or col + ":" not in text:
                        problems.append(("check", t, col, v))
    for c in cells:
        if not (c.get("id") or "").startswith("fk") or page.get("name").startswith("Figure 2.1 "):
            continue
        s, t = c.get("source"), c.get("target")
        child, parent = s.split("_", 1)[1].rsplit("_", 1)[0], t.split("_", 1)[1].rsplit("_", 1)[0]
        pts = [(float(p.get("x")), float(p.get("y"))) for p in c.iter("mxPoint")]
        # which column: exitY gives the row
        st = dict(x.split("=", 1) for x in c.get("style").strip(";").split(";") if "=" in x)
        ex, ey = float(st["exitX"]), float(st["exitY"])
        sr = rects[s]
        for a, b in zip(pts, pts[1:]):
            if a[0] != b[0] and a[1] != b[1]:
                problems.append(("diagonal", c.get("id")))
            for rid, (x, y, w, h) in rects.items():
                x0, x1 = sorted((a[0], b[0]))
                y0, y1 = sorted((a[1], b[1]))
                if x0 < x + w and x1 > x and y0 < y + h and y1 > y:
                    problems.append(("through table", page.get("name"), c.get("id"), rid))
        i = round((ey * sr[3] - 21 - 7) / 14)
        drawn.add((child, strip(by[f"{s}_n{i}"].get("value")), parent))
        tr = rects[t]
        ends = ((sr[0] + ex * sr[2], sr[1] + ey * sr[3]),
                (tr[0] + float(st["entryX"]) * tr[2], tr[1] + float(st["entryY"]) * tr[3]))
        lines.append((c.get("id"), [ends[0]] + pts + [ends[1]], ends))
    # pairwise, on the drawn geometry
    cross = 0
    for n, (ia, pa, ea) in enumerate(lines):
        for ib, pb, eb in lines[n + 1:]:
            if {(round(x), round(y)) for x, y in ea} & {(round(x), round(y)) for x, y in eb}:
                problems.append(("same end", page.get("name"), ia, ib))
            for a0, a1 in zip(pa, pa[1:]):
                for b0, b1 in zip(pb, pb[1:]):
                    ah, bh = a0[1] == a1[1], b0[1] == b1[1]
                    ax0, ax1 = sorted((a0[0], a1[0]))
                    ay0, ay1 = sorted((a0[1], a1[1]))
                    bx0, bx1 = sorted((b0[0], b1[0]))
                    by0, by1 = sorted((b0[1], b1[1]))
                    if ax1 < bx0 or bx1 < ax0 or ay1 < by0 or by1 < ay0:
                        continue
                    if ah == bh:
                        problems.append(("overlap", page.get("name"), ia, ib))
                    elif (ax0 < bx0 < ax1 and by0 < ay0 < by1) or (bx0 < ax0 < bx1 and ay0 < by0 < ay1):
                        cross += 1
                    else:
                        problems.append(("touch", page.get("name"), ia, ib))
    print(page.get("name"), "lines", len(lines), "crossings", cross)
want = {(f["t"], f["c"][0], f["rt"]) for f in D["fks"]}
print("pages", len(root.findall("diagram")), "tables", len(seen_tables), "/", len(D["tables"]))
print("missing tables", set(D["tables"]) - set(seen_tables))
print("FK drawn", len(drawn & want), "/", len(want), "missing", want - drawn, "wrong", drawn - want)
print("problems", len(problems), problems[:12])
