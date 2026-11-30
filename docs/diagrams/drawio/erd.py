"""Writes CryptoPilot_SDD_ERD.drawio: the six ERD figures of SDD section 2.2, from erd_schema.json.

Usage: python erd.py [figure numbers, e.g. 3 5]   (no argument: every figure)
Refresh the schema first when the migrations change: python erd_schema.py <cryptopilot_project> erd_schema.json
"""
import os
import re
import sys
import time

from erd_engine import H, Page, Schema, V

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "CryptoPilot_SDD_ERD.drawio")

# key = page number in the file (page 1 = Figure 2.1 conceptual of concept.py), value = (page name, its tables).
# Each figure is kept small enough that, scaled to the 6.27 x 8.6 in text area of an A4 page, its column names stay
# at 6 pt or more (k >= 0.8 below); a table with a long note gets a NOTE:<table> box beside it.
AREAS = {
    3: ("Figure 2.2 Accounts", ["user_account", "user_profile", "user_token", "user_device", "user_relation",
                                "audit_log", "system_setting"]),
    4: ("Figure 2.3 Coins and pairs", ["coin", "crypto_pair", "spot_market_data", "futures_market_data",
                                       "funding_rate_history", "leverage_bracket"]),
    5: ("Figure 2.4 Candles and charts", ["ohlcv", "technical_indicator", "chart_layout", "chart_drawing"]),
    6: ("Figure 2.5 Watchlist and alerts", ["watchlist", "alert", "notification"]),
    7: ("Figure 2.6 Trading plans", ["trading_plan", "trading_plan_warning"]),
    8: ("Figure 2.7 Trading journal", ["trading_journal", "trading_journal_level_change", "trading_strategy"]),
    9: ("Figure 2.8 Demo orders", ["order_list", "trade_order", "order_fill"]),
    10: ("Figure 2.9 Futures positions", ["futures_position", "futures_margin_adjustment", "futures_symbol_config",
                                         "futures_account_config"]),
    11: ("Figure 2.10 Wallets", ["wallet_balance", "wallet_ledger_entry", "equity_snapshot", "wallet_reset",
                                "legacy_paper_account", "legacy_paper_transfer"]),
    12: ("Figure 2.11 Forum", ["forum_post", "forum_comment", "post_media", "post_coin", "post_report", "engagement"]),
    13: ("Figure 2.12 News", ["news_source", "news_article", "news_article_coin", "news_article_tag", "news_tag",
                             "news_crawl_log"]),
    14: ("Figure 2.13 Academy", ["academy_topic", "academy_article", "academy_term", "academy_progress"]),
    15: ("Figure 2.14 Billing", ["subscription_package", "subscription_order", "user_subscription"]),
    16: ("Figure 2.15 AI Assistant", ["ai_configuration", "ai_conversation", "ai_message"]),
    17: ("Figure 2.16 Tables without foreign keys", ["system_event", "event_publication",
                                                    "verification_resend_attempt", "binance_ban",
                                                    "dropped_backfill_gap", "market_incident", "matching_watermark",
                                                    "order_matching_watermark"]),
}

SPECS = {
    3: dict(spec=H(V("user_profile", "user_token", "user_device", "LEGEND"),
                   V("user_account", "user_relation", "audit_log", "system_setting"))),
    4: dict(spec=H(V("coin", "crypto_pair", "funding_rate_history"),
                   V("spot_market_data", "futures_market_data", "leverage_bracket", "@user_account",
                     "NOTE:crypto_pair", "LEGEND"))),
    5: dict(spec=H(V("ohlcv", "technical_indicator"),
                   V("@crypto_pair", "chart_layout", "@user_account", "chart_drawing", "LEGEND"))),
    6: dict(spec=H(V("watchlist", "alert"),
                   V(H("@crypto_pair", "@user_account#a", gap=14), "@user_account#b", "notification", "LEGEND"))),
    7: dict(spec=H(V("trading_plan"),
                   V(H("@user_account", "@crypto_pair", gap=14), "trading_plan_warning", "NOTE:trading_plan",
                     "LEGEND"))),
    8: dict(spec=H(V("trading_journal"),
                   V(H("@user_account", "@crypto_pair", gap=14), H("@trading_plan", "@trade_order", gap=14),
                     "@futures_position", "trading_strategy", "trading_journal_level_change",
                     "NOTE:trading_journal", "LEGEND"))),
    9: dict(seed=23, spec=H(V("trade_order"),
                   V("order_list", H("@user_account", "@crypto_pair", gap=14), H("@trading_plan", "@coin", gap=14),
                     "order_fill", "@futures_position", "LEGEND"))),
    10: dict(spec=H(V("futures_position", "futures_margin_adjustment"),
                    V(H("@user_account", "@crypto_pair", gap=14), "futures_symbol_config", "futures_account_config",
                      "LEGEND"))),
    11: dict(spec=H(V("wallet_balance", H("@coin", "@crypto_pair", gap=14), "wallet_ledger_entry", "LEGEND"),
                    V("equity_snapshot", "@user_account", "wallet_reset", "legacy_paper_account",
                      "legacy_paper_transfer"))),
    12: dict(spec=H(V("post_media", "forum_post", "post_coin", "@coin", "LEGEND"),
                    V("engagement", "forum_comment", "@user_account", "post_report"))),
    13: dict(spec=H(V("news_source", "news_crawl_log", "@user_account", "LEGEND"),
                    V("news_article", H("news_article_tag", "news_tag", gap=28), "news_article_coin", "@coin"))),
    14: dict(spec=H(V("academy_topic", "academy_article"),
                    V("@user_account", "academy_term", "academy_progress", "LEGEND"))),
    15: dict(spec=H(V("subscription_package", "subscription_order"),
                    V("@user_account", "user_subscription", "LEGEND"))),
    16: dict(spec=H(V("ai_conversation", "ai_message"),
                    V(H("@user_account", "@crypto_pair", gap=14), "ai_configuration", "LEGEND"))),
    17: dict(spec=H(V("system_event", "event_publication", "verification_resend_attempt", "LEGEND"),
                    V("market_incident", "dropped_backfill_gap", "binance_ban", "matching_watermark",
                      "order_matching_watermark"))),
}


def main():
    S = Schema(os.path.join(HERE, "erd_schema.json"))
    if sys.argv[1:] == ["--size"]:             # layout only, no routing: size and print scale of every figure
        for n, (name, home) in AREAS.items():
            p = Page(S, name, home, SPECS[n]["spec"])
            w, h = p.size()
            k = min(6.27 / (w / 96), 8.6 / (h / 96))
            print(f"{n} {name}: {w}x{h} k={k:.2f} names {10 * k * .75:.1f}pt small {9 * k * .75:.1f}pt")
        return
    want = [int(a) for a in sys.argv[1:]] or list(SPECS)
    old = {}
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as f:
            for m in re.finditer(r'<diagram name="Figure 2\.(\d+)[^>]*>.*?</diagram>', f.read(), re.S):
                old[int(m.group(1)) + 1] = m.group(0)   # Figure 2.1 (key 2) is the conceptual page of concept.py
    for n in want:
        name, home = AREAS[n]
        cfg = dict(SPECS[n])
        spec = cfg.pop("spec")
        kw = {k: cfg.pop(k) for k in ("tries", "rounds", "seed") if k in cfg}
        t0 = time.time()
        p = Page(S, name, home, spec, **cfg)
        stats = p.route(**kw)
        w, h = p.size()
        k = min(6.27 / (w / 96), 8.6 / (h / 96))
        print(f"fig {n}: {w}x{h} edges {len(p.edges)} {stats} font {10 * k * .75:.1f}pt "
              f"size {w / 96 * k:.2f}x{h / 96 * k:.2f}in ({time.time() - t0:.0f}s)")
        old[n] = p.xml(f"erd{n}")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write('<mxfile host="drawio">' + "".join(old[k] for k in sorted(old)) + "</mxfile>")


if __name__ == "__main__":
    main()
