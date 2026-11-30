"""Replays the Flyway migrations (V1..latest) with specs/diagrams/tools/erd_from_migrations.py and dumps the final
schema as JSON, adding what that tool skips: the value lists of the CHECK constraints.

Usage: python erd_schema.py <cryptopilot_project dir> <out.json>
"""
import importlib.util
import json
import re
import sys

ROOT, OUT = sys.argv[1:3]
spec = importlib.util.spec_from_file_location("efm", ROOT + "/specs/diagrams/tools/erd_from_migrations.py")
efm = importlib.util.module_from_spec(spec)
sys.modules["efm"] = efm
spec.loader.exec_module(efm)

CHECKS = {}   # id(Table) -> {constraint name: expression}


def checks(table):
    return CHECKS.setdefault(id(table), {})


def balanced(text, start):
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "(":
            depth += 1
        elif text[i] == ")":
            depth -= 1
            if depth == 0:
                return text[start + 1:i]
    return text[start + 1:]


_pc, _pcol, _dc, _rc, _dcol = (efm.parse_constraint, efm.parse_column, efm.Schema.drop_constraint,
                               efm.Schema.rename_constraint, efm.Schema.drop_column)


def parse_constraint(schema, table, definition, where):
    d = efm.normalize(definition)
    m = re.match(r"^(?:CONSTRAINT\s+(\S+)\s+)?CHECK\b\s*", d, re.I)
    if m:
        expr = balanced(d, d.index("(", m.end() - 1))
        name = efm.ident(m.group(1)) if m.group(1) else None
        if not name:
            cols = [c for c in table.columns if re.search(rf"\b{c}\b", expr)]
            name = f"{table.name}_{cols[0]}_check" if len(cols) == 1 else f"{table.name}_check"
        checks(table)[name] = expr
    return _pc(schema, table, definition, where)


def parse_column(schema, table, definition, where):
    r = _pcol(schema, table, definition, where)
    d = efm.normalize(definition)
    col = efm.ident(d.split()[0])
    for m in re.finditer(r"\bCHECK\s*\(", d, re.I):
        checks(table)[f"{table.name}_{col}_check"] = balanced(d, m.end() - 1)
    return r


def drop_constraint(self, table, name):
    if name not in checks(table) and name.endswith("check"):
        print("note: dropped CHECK not tracked:", table.name, name)
    checks(table).pop(name, None)
    return _dc(self, table, name)


def rename_constraint(self, table, old, new):
    c = checks(table)
    if old in c:
        c[new] = c.pop(old)
    return _rc(self, table, old, new)


def drop_column(self, table, column):
    c = checks(table)
    for k in [k for k, e in c.items() if re.search(rf"\b{column}\b", e)]:
        del c[k]
    return _dcol(self, table, column)


efm.parse_constraint, efm.parse_column = parse_constraint, parse_column
efm.Schema.drop_constraint, efm.Schema.rename_constraint, efm.Schema.drop_column = (drop_constraint,
                                                                                     rename_constraint, drop_column)


def build_schema():
    """efm.build_schema without the no-gap check: develop skips V63 on purpose."""
    files = sorted(efm.MIGRATIONS.glob("V*__*.sql"), key=efm.version_of)
    sch = efm.Schema()
    for path in files:
        sql = efm.strip_comments(path.read_text(encoding="utf-8"))
        for index, statement in enumerate(efm.split_statements(sql), start=1):
            efm.apply(sch, statement, f"{path.name} statement {index}")
    return sch, efm.version_of(files[-1])


schema, version = build_schema()


def enum_of(expr):
    """Single-column value list -> (column, [values]); other CHECKs (ranges, cross-column rules) -> None."""
    e = re.sub(r"::\w+(\s*\[\])?", "", expr).strip()
    while e.startswith("(") and e.endswith(")") and balanced(e, 0) == e[1:-1]:
        e = e[1:-1].strip()
    n = re.match(r"(\w+)\s+IS\s+NULL\s+OR\s+", e, re.I)
    if n and re.match(r"\(?\s*" + n.group(1) + r"\s", e[n.end():]):
        e = e[n.end():].strip()
    m = re.fullmatch(r"\(?\s*(\w+)\s*\)?\s+IN\s*\((.*)\)", e, re.I | re.S) or \
        re.fullmatch(r"\(?\s*(\w+)\s*\)?\s*=\s*ANY\s*\(+\s*ARRAY\s*\[(.*?)\]\s*\)+", e, re.I | re.S)
    if m and re.fullmatch(r"(\s*'[^']*'\s*,?)+", m.group(2)):
        return m.group(1), re.findall(r"'([^']*)'", m.group(2))
    return None


out = {"version": version, "tables": {}, "fks": [], "other_checks": {}}
for name, t in schema.tables.items():
    enums, other = {}, []
    for expr in checks(t).values():
        r = enum_of(expr)
        if r:
            enums[r[0]] = r[1]
        else:
            other.append(expr)
    uniq = sorted({cs[0] for cs in t.uniques.values() if len(cs) == 1})
    out["tables"][name] = {
        "cols": [{"n": c.name, "t": c.type, "nn": c.not_null} for c in t.columns.values()],
        "pk": t.primary_key, "uk": uniq, "enums": enums}
    if other:
        out["other_checks"][name] = other
for fk in schema.foreign_keys.values():
    out["fks"].append({"t": fk.table, "c": fk.columns, "rt": fk.ref_table, "rc": fk.ref_columns})
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1)
print("V", version, "tables", len(out["tables"]), "fks", len(out["fks"]),
      "enums", sum(len(t["enums"]) for t in out["tables"].values()))
