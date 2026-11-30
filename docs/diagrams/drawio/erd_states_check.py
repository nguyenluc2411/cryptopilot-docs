"""Checks the status columns of the logical ERD against the state machines (guide: "cột status khớp state machine").

For every state machine in ../state/STM-*.mmd (or the folder given) it compares the states drawn there
with the values the database allows for that column (the CHECK value list in erd_schema.json, from the database).

Usage: python erd_states_check.py [state dir]
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TABLE = {"TRADING_PLAN": "trading_plan", "ALERT": "alert", "PAPER_ORDER": "trade_order",
         "USER_ACCOUNT": "user_account", "TRADING_JOURNAL": "trading_journal",
         "SUBSCRIPTION_ORDER": "subscription_order", "USER_SUBSCRIPTION": "user_subscription",
         "FORUM_POST": "forum_post", "POST_REPORT": "post_report", "AI_MESSAGE": "ai_message"}


def states(text):
    out = set()
    for line in text.splitlines():
        line = line.split("%%")[0]
        m = re.match(r"\s*(\[\*\]|\w+)\s*-->\s*(\[\*\]|\w+)", line)
        if m:
            out |= {s for s in m.groups() if s != "[*]"}
        m = re.match(r"\s*state\s+(?:\"[^\"]*\"\s+as\s+)?(\w+)", line)
        if m:
            out.add(m.group(1))
    return out


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "state")
    with open(os.path.join(HERE, "erd_schema.json"), encoding="utf-8") as f:
        T = json.load(f)["tables"]
    bad = 0
    for path in sorted(glob.glob(os.path.join(root, "STM-*.mmd"))):
        text = open(path, encoding="utf-8").read()
        title = re.search(r"title:\s*(STM-\d+)\s+(\w+)\s+(?:\w+\.)?(\w+)", text)
        stm, entity, col = title.groups()
        table = TABLE[entity]
        drawn = states(text)
        allowed = set(T[table]["enums"].get(col, []))
        if not allowed:
            print(f"{stm} {table}.{col}: no value list in the database"); bad += 1
            continue
        only_db, only_stm = sorted(allowed - drawn), sorted(drawn - allowed)
        ok = not only_db and not only_stm
        bad += not ok
        print(f"{stm} {table}.{col}: {'matches' if ok else 'DIFFERS'} ({len(allowed)} values)"
              + (f"; only in the database {only_db}" if only_db else "")
              + (f"; only in the state machine {only_stm}" if only_stm else ""))
    print("state machines that differ:", bad)


if __name__ == "__main__":
    main()
