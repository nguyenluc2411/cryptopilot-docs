"""Adds the constraint notes of the logical ERD to erd_schema.json, from erd_catalog.json (the real database).

The guide asks for CHECK and index in a note under each table; UNIQUE on one column is marked UK in the row, every
other UNIQUE (several columns, part of the rows, an expression) goes in the note as well. A CHECK that only lists the
values of one column is already drawn as "column: A, B" and is not repeated. A short CHECK is written as its rule; a
long one by its constraint name, which names the rule and is the name to look up in the migrations.

It also checks that erd_schema.json (replayed from the migration files) equals the database: tables, columns,
NOT NULL and foreign keys (a difference stops the script). The value lists are taken from the database.

Refresh:
  1. apply V1..latest to an empty database (see README_ERD.md), 2. psql -At -f erd_catalog.sql > erd_catalog.json,
  3. python erd_notes.py
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
MAXLEN = 70          # longer rules are written by constraint name


def strip_outer(e):
    e = e.strip()
    while e.startswith("(") and e.endswith(")") and depth_ok(e[1:-1]):
        e = e[1:-1].strip()
    return e


def depth_ok(s):
    d = 0
    for ch in s:
        d += ch == "("
        d -= ch == ")"
        if d < 0:
            return False
    return d == 0


def simplify(expr):
    e = re.sub(r"::(character varying|text|numeric|interval|integer|bigint)(\[\])?", "", expr)
    atom = r"(?<![\w(])\((\w+|'[^']*'|-?\d+(\.\d+)?)\)"                  # (col) -> col, (0) -> 0; not f(x)
    e = re.sub(atom, r"\1", e)
    e = re.sub(r"(?<=\()\((\w+)\)", r"\1", e)                              # lower((email)) -> lower(email)
    e = re.sub(r"= ANY \((\()?ARRAY\[([^\]]*)\](?(1)\))\)", lambda m: "IN (" + m.group(2) + ")", e)
    e = re.sub(r"<> ALL \((\()?ARRAY\[([^\]]*)\](?(1)\))\)", lambda m: "NOT IN (" + m.group(2) + ")", e)
    e = re.sub(r"'([^']+)'|''", lambda m: m.group(1) or "''", e)
    e = re.sub(r"\s+", " ", e)
    prev = None
    while prev != e:                                                        # ((x)) -> (x)
        prev = e
        e = re.sub(r"\(\(([^()]*)\)\)", r"(\1)", e)
    e = strip_outer(e[len("CHECK"):] if e.startswith("CHECK") else e)
    # drop the parens of a comparison that stands alone between AND/OR
    parts = split_top(e)
    if parts:
        e = f" {parts[0]} ".join(simple(p) for p in parts[1])
    return e


def split_top(e):
    """'a AND b AND c' at depth 0 -> ('AND', [a, b, c]); None when the top level mixes or has no AND/OR."""
    d, cut, ops = 0, [0], set()
    toks = list(re.finditer(r"\(|\)| AND | OR ", e))
    for m in toks:
        t = m.group(0)
        if t == "(":
            d += 1
        elif t == ")":
            d -= 1
        elif d == 0:
            ops.add(t.strip())
            cut += [m.start(), m.end()]
    if len(ops) != 1:
        return None
    cut.append(len(e))
    return ops.pop(), [e[cut[i]:cut[i + 1]].strip() for i in range(0, len(cut), 2)]


def simple(p):
    inner = strip_outer(p)
    return inner if not re.search(r" (AND|OR) ", inner) else p


ENUM = re.compile(r"^CHECK \(+(?:\(?(\w+) IS NULL\)? OR \(+)?\(?(\w+)\)?(?:::text)? = ANY \(+ARRAY\[(.*?)\]\)"
                  r"(?:::text\[\])?\)+$", re.S)


ONE = re.compile(r"^CHECK \(+(\w+)\)?::text = '([^']*)'::text\)+$")


def enum_of(defn):
    m = ONE.match(defn)
    if m:
        return m.group(1), [m.group(2)]
    m = ENUM.match(defn)
    if not m or (m.group(1) and m.group(1) != m.group(2)):
        return None
    return m.group(2), re.findall(r"'([^']*)'", m.group(3))


def index_text(defn):
    m = re.match(r"CREATE (UNIQUE )?INDEX \S+ ON \S+ USING (\w+) \((.*?)\)( WHERE (.*))?$", defn)
    assert m, defn
    cols = re.sub(r"(?<=\()\((\w+)\)", r"\1", re.sub(r"::(character varying|text)", "", m.group(3)))
    s = f"({cols})" + ("" if m.group(2) == "btree" else f" {m.group(2)}")
    if m.group(5):
        s += " WHERE " + simplify(m.group(5))
    return s


def main():
    with open(os.path.join(HERE, "erd_schema.json"), encoding="utf-8") as f:
        S = json.load(f)
    with open(os.path.join(HERE, "erd_catalog.json"), encoding="utf-8") as f:
        C = json.load(f)
    T = S["tables"]

    # ---- the replayed schema must equal the database
    cols = {}
    for c in C["columns"]:
        cols.setdefault(c["t"], []).append((c["n"], c["nn"]))
    assert set(cols) == set(T), set(cols) ^ set(T)
    for t in T:
        mine = [(c["n"], c["nn"]) for c in T[t]["cols"]]
        assert sorted(mine) == sorted(cols[t]), (t, set(mine) ^ set(cols[t]))
    fk_db = sorted((f["t"], tuple(f["c"]), f["rt"]) for f in C["fks"])
    fk_me = sorted((f["t"], tuple(f["c"]), f["rt"]) for f in S["fks"])
    assert fk_db == fk_me, set(fk_db) ^ set(fk_me)

    notes = {t: {"unique": [], "check": [], "index": []} for t in T}
    enum_db = {}
    for c in C["checks"]:
        t = c["t"]
        en = enum_of(c["def"])
        if en:
            enum_db.setdefault(t, {})[en[0]] = en[1]
            continue
        rule = simplify(c["def"])
        notes[t]["check"].append(rule if len(rule) <= MAXLEN else c["name"])
    for t in T:                                        # the database wins; say where the replay differed
        if enum_db.get(t, {}) != T[t]["enums"]:
            print("value lists from the database:", t, sorted(set(enum_db.get(t, {})) ^ set(T[t]["enums"])))
        T[t]["enums"] = enum_db.get(t, {})

    for i in C["indexes"]:
        t = i["t"]
        if i["pk"]:
            continue
        txt = index_text(i["def"])
        one = re.fullmatch(r"\((\w+)\)", txt)
        if i["uniq"] and one and one.group(1) in T[t]["uk"]:
            continue                                   # marked UK in its row
        if i["uniq"]:
            notes[t]["unique"].append(txt)
        else:
            notes[t]["index"].append(txt)
    # a single-column UNIQUE the replay missed would be lost: every UK of the rows must exist in the database
    for t in T:
        for u in T[t]["uk"]:
            assert any(i["t"] == t and i["uniq"] and index_text(i["def"]) == f"({u})" for i in C["indexes"]), (t, u)
    for t in notes:
        for k in notes[t]:
            notes[t][k].sort(key=lambda s: (len(s) > MAXLEN, s))
    S["notes"] = notes
    with open(os.path.join(HERE, "erd_schema.json"), "w", encoding="utf-8") as f:
        json.dump(S, f, indent=1)
    n = {k: sum(len(v[k]) for v in notes.values()) for k in ("unique", "check", "index")}
    print("schema equals the database:", len(T), "tables,", len(fk_me), "FK;", "notes", n)


if __name__ == "__main__":
    main()
