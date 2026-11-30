"""SDD section 4: state machine diagrams, drawn natively in draw.io in the PlantUML look; ids follow SRS v1.0."""
from lib import Diagram


def diagrams():
    D = []

    # 4.1 USER
    d = Diagram("4.1 USER")
    d.init("i", 164, 20)
    d.boxed("act", "ACTIVE", 40, 120, 700, 340)
    d.state("unv", "Email unverified", 90, 200, 170, 46)
    d.state("ver", "Email verified", 440, 200, 170, 46)
    d.state("lo", "Log-in locked out", 440, 350, 170, 46)
    d.history("h", 680, 400)
    d.state("locked", "LOCKED", 1000, 250, 150, 50)
    d.state("banned", "BANNED", 1000, 560, 150, 50)
    d.final("f", 1062, 680)
    d.edge("i", "unv", "register (UC-01) / role TRADER,\nverification email sent (BR-01)", pos=-0.55)
    d.edge("unv", "unv", "resend the link (UC-02, BR-65)", ex=0.3, ey=1, nx=0.7, ny=1, pts=[(141, 290), (209, 290)])
    d.edge("unv", "ver", "open a valid link\n(UC-02, BR-01)", ex=1, ey=0.5, nx=0, ny=0.5)
    d.edge("ver", "lo", "5 failed log-ins\nin a row (BR-03)", ex=0.3, ey=1, nx=0.3, ny=0, off=(-70, 0))
    d.edge("lo", "ver", "15 minutes\npassed (BR-03)", ex=0.7, ey=0, nx=0.7, ny=1, off=(55, 0))
    d.edge("act", "locked", "Admin locks [not own account, not\nthe last Admin] (UC-42, BR-58) / sessions\nrevoked (BR-06), audited (BR-57)",
           ex=1, ey=0.25, nx=0.5, ny=0, pts=[(1075, 205)], pos=-0.3)
    d.edge("locked", "h", "Admin unlocks (UC-42) / audited (BR-57)", ex=0.5, ey=1, nx=1, ny=0.5, pts=[(1075, 415)], pos=0.2)
    d.edge("locked", "banned", "Admin bans\n(UC-42, BR-58)", ex=1, ey=0.5, nx=1, ny=0.5, pts=[(1210, 275), (1210, 585)])
    d.edge("act", "banned", "Admin bans (UC-42, BR-58), or moderation BAN_USER (UC-43)\n/ sessions revoked (BR-06), audited (BR-57)",
           ex=0.75, ey=1, nx=0, ny=0.5, pts=[(565, 585)], pos=0.35)
    d.edge("banned", "f")
    D.append(d)

    # 4.2 TRADING_PLAN
    d = Diagram("4.2 TRADING_PLAN")
    d.init("i", 339, 20)
    d.state("draft", "DRAFT", 275, 130)
    d.state("active", "ACTIVE", 275, 380)
    d.state("exe", "EXECUTED", 35, 640)
    d.state("exp", "EXPIRED", 275, 640)
    d.state("inv", "INVALIDATED", 515, 640)
    d.state("can", "CANCELLED", 755, 640)
    d.final("f", 457, 780)
    d.edge("i", "draft", "create and save (UC-16)\n/ snapshot stored (BR-31)")
    d.edge("draft", "draft", "edit (UC-17)", ex=0, ey=0.25, nx=0, ny=0.75, pts=[(240, 141), (240, 165)], off=(-35, 0))
    d.edge("i", "active", "create and activate\nat once (UC-16, UC-18)", ex=0, ey=0.5, nx=0, ny=0.2, pts=[(150, 31), (150, 389)])
    d.edge("draft", "active", "activate [no BLOCKING warning, within the ACTIVE\nplan limit, entry deviation accepted]\n(UC-18, BR-29, BR-62, BR-69)")
    d.edge("draft", "can", "cancel (UC-19)", ex=1, ey=0.5, nx=0.75, ny=0, pts=[(868, 153)], pos=-0.3)
    d.edge("active", "exe", "entry filled, or MARKET\nat activation (NSF-07, BR-33)\n/ journal record OPEN (BR-34)",
           ex=0, ey=0.8, nx=0.5, ny=0, pts=[(110, 417)], pos=0.45)
    d.edge("active", "exp", "expiry passed before\nthe fill (NSF-09)")
    d.edge("active", "inv", "invalidation condition\nmet before the entry\n(NSF-09, BR-68)", ex=1, ey=0.5, nx=0.5, ny=0, pts=[(590, 403)], pos=0.4)
    d.edge("active", "can", "cancel (UC-19), or the\npair disabled by Admin\n(UC-45, BR-59)", ex=1, ey=0.85, nx=0.25, ny=0, pts=[(793, 419)], pos=0.45)
    for s in ("exe", "exp", "inv", "can"):
        d.edge(s, "f", ex=0.5, ey=1, nx=0.5, ny=0)
    D.append(d)

    # 4.3 TRADING_JOURNAL
    d = Diagram("4.3 TRADING_JOURNAL")
    d.init("i", 389, 20)
    d.state("open", "OPEN", 325, 190)
    d.state("closed", "CLOSED", 325, 530)
    d.final("f", 387, 690)
    d.edge("i", "open", "plan EXECUTED / record opened with source SIMULATED (BR-34),\nor a manual trade recorded without its exit (UC-24, BR-41)")
    d.edge("i", "closed", "manual trade recorded\nwith its exit (UC-24, BR-41)", ex=1, ey=0.5, nx=1, ny=0.5, pts=[(820, 31), (820, 553)], pos=0.1)
    d.edge("open", "open", "change stop loss or take\nprofit (UC-21, BR-22)", ex=0, ey=0.25, nx=0, ny=0.75, pts=[(290, 201), (290, 225)], off=(-80, 0))
    d.edge("open", "open", "funding time, Futures / funding\nsettled (NSF-08, BR-37)", ex=1, ey=0.25, nx=1, ny=0.75, pts=[(510, 201), (510, 225)], off=(95, 0))
    d.edge("open", "closed", "take profit or stop loss\nreached on the last price\n(NSF-07, BR-35)", ex=0.1, ey=1, nx=0.1, ny=0,
           pts=[(340, 300), (170, 300), (170, 480), (340, 480)])
    d.edge("open", "closed", "liquidation price reached\non the mark price, Futures\n(NSF-07, BR-27, BR-35)")
    d.edge("open", "closed", "close the position at\nthe last price\n(UC-21, BR-39)", ex=0.9, ey=1, nx=0.9, ny=0,
           pts=[(460, 300), (630, 300), (630, 480), (460, 480)])
    d.edge("closed", "closed", "write or edit the trade\nreview (UC-23, BR-40)", ex=0, ey=0.25, nx=0, ny=0.75, pts=[(290, 541), (290, 565)], off=(-80, 0))
    d.edge("closed", "f", "delete a manual trade (BR-41)")
    D.append(d)

    # 4.4 ALERT
    d = Diagram("4.4 ALERT")
    d.init("i", 489, 20)
    d.boxed("ex", "Alert exists", 40, 120, 920, 540)
    d.state("active", "ACTIVE", 425, 340, 150, 50)
    d.state("paused", "PAUSED", 90, 340, 150, 50)
    d.state("trig", "TRIGGERED", 760, 340, 150, 50)
    d.state("exp", "EXPIRED", 425, 560, 150, 50)
    d.final("f", 487, 740)
    d.edge("i", "active", "create alert [within ACTIVE_ALERT_MAX]\n(UC-13, BR-16, BR-17)", pos=-0.75)
    d.edge("active", "active", "fires in ONCE_PER_BAR or EVERY_TIME\nmode [cooldown kept] / notified (NSF-06, BR-19)",
           ex=0.15, ey=0, nx=0, ny=0.1, pts=[(447, 300), (395, 300), (395, 345)], off=(-95, -22))
    d.edge("active", "paused", "pause (UC-14)", ex=0, ey=0.45, nx=1, ny=0.45, off=(0, -12))
    d.edge("paused", "active", "resume [within\nACTIVE_ALERT_MAX] (UC-14, BR-17)", ex=1, ey=0.85, nx=0, ny=0.85, off=(0, 20))
    d.edge("active", "trig", "fires in ONCE mode /\nnotified (NSF-06, BR-19)", ex=1, ey=0.3, nx=0, ny=0.3, off=(0, -20))
    d.edge("trig", "active", "edit the rule (UC-14)", ex=0, ey=0.8, nx=1, ny=0.8, off=(0, 14))
    d.edge("active", "exp", "expiry passed\n(BR-19)", ex=0.3, ey=1, nx=0.3, ny=0, off=(-50, 0))
    d.edge("exp", "active", "edit the rule\n(UC-14)", ex=0.7, ey=0, nx=0.7, ny=1, off=(45, 0))
    d.edge("paused", "exp", "expiry passed (BR-19)", ex=0.5, ey=1, nx=0, ny=0.5, pts=[(165, 585)], pos=0.3)
    d.edge("ex", "f", "delete the alert (UC-14), or its pair removed\nfrom the watchlist (UC-12, BR-16)", ex=0.5, ey=1, nx=0.5, ny=0)
    D.append(d)

    # 4.5 TRADE_ORDER
    d = Diagram("4.5 TRADE_ORDER")
    d.init("i", 449, 20)
    d.boxed("open", "Open order", 230, 250, 440, 330)
    d.state("new", "NEW", 385, 300)
    d.state("pf", "PARTIALLY_FILLED", 365, 450, 190, 46)
    d.state("pn", "PENDING_NEW", 960, 150, 160, 46)
    d.state("exp", "EXPIRED", 95, 720)
    d.state("filled", "FILLED", 385, 720)
    d.state("can", "CANCELED", 700, 720)
    d.state("rej", "REJECTED", 1005, 720)
    d.final("f", 547, 850)
    d.edge("i", "new", "place a Spot or Futures order,\naccepted (TR-02, TR-15, TR-20)", pos=-0.5)
    d.edge("i", "pn", "pending leg of an OTO or OTOCO group (TR-10)", ex=1, ey=0.5, nx=0.5, ny=0, pts=[(1040, 31)], pos=-0.1)
    d.edge("pn", "new", "working order of the group filled (TR-10, D-77)", ex=0, ey=0.5, nx=0.8, ny=0, pts=[(505, 173)], pos=-0.2)
    d.edge("pn", "rej", "free balance or\nmargin too low\nwhen placed\n(INSUFFICIENT_\nBALANCE)", ex=0.75, ey=1, nx=0.5, ny=0, pos=0.2)
    d.edge("pn", "can", "group cancelled,\nor a leg rejected", ex=0.25, ey=1, nx=0.75, ny=0, pts=[(1000, 660), (812, 660)], pos=-0.45)
    d.edge("new", "new", "amend LIMIT price or\nquantity (Futures, TR-25)", ex=0, ey=0.25, nx=0, ny=0.75, pts=[(350, 311), (350, 335)], off=(-60, 0))
    d.edge("new", "pf", "part executed")
    d.edge("pf", "pf", "another part\nexecuted", ex=0, ey=0.25, nx=0, ny=0.75, pts=[(330, 461), (330, 485)], off=(-40, 0))
    d.edge("new", "filled", "executed in full, or a\nconditional order\ntriggered and placed\nits order (TR-20)", ex=1, ey=0.5, nx=0.8, ny=0,
           pts=[(610, 323), (610, 680), (505, 680)], pos=-0.45)
    d.edge("pf", "filled", "rest executed, or quote\namount spent")
    d.edge("new", "rej", "conditional order\nrefused at the trigger\n(MARGIN_INSUFFICIENT,\nMAX_POSITION_AT_\nLEVERAGE, MARK_STALE)",
           ex=1, ey=0.2, nx=0, ny=0.5, pts=[(880, 309), (880, 743)], pos=0.1)
    d.edge("open", "exp", "not fillable under its time in\nforce (IOC, FOK, GTX, LIMIT_\nMAKER, GTD), OCO partner\nexecuted, isolated margin short\nat the fill, or nothing to close",
           ex=0, ey=0.5, nx=0.5, ny=0, pts=[(170, 415)], pos=0.45)
    d.edge("open", "can", "cancelled by the Trader,\npair disabled (UC-45),\nliquidation, reduce-only\nwith nothing to reduce", ex=1, ey=0.5, nx=0.4, ny=0, pts=[(760, 415)], pos=0.5)
    for s in ("filled", "exp", "can", "rej"):
        d.edge(s, "f", ex=0.5, ey=1, nx=0.5, ny=0)
    D.append(d)

    # 4.6 FUTURES_POSITION
    d = Diagram("4.6 FUTURES_POSITION")
    d.init("i", 549, 20)
    d.boxed("open", "OPEN", 60, 140, 1000, 120, [
        "fill in the same direction / size up, entry price averaged",
        "partial reducing fill / realized P/L booked",
        "add or remove isolated margin (TR-17) / adjustment recorded",
        "funding time / funding fee settled (NSF-08, BR-37)",
        "margin ratio ≥ 80 % / margin call notice (TR-43)"])
    d.state("closed", "CLOSED", 60, 560, 1000, 46)
    d.final("f", 547, 680)
    d.edge("i", "open", "first fill on a side with no open position (TR-15, TR-16)\n/ margin type and leverage fixed, isolated wallet funded")
    labels = [
        "TP or SL order\nexecutes the rest\n/ close_reason =\nTAKE_PROFIT or\nSTOP_LOSS",
        "close position, market\nor limit (TR-17)\n/ close_reason = MANUAL",
        "reduce-only or reversing\nfill brings the size to 0\n/ close_reason = REDUCE",
        "mark reaches the liquidation\nprice, or margin ≤ maintenance\n(TR-22, TR-23) / orders\ncancelled, liquidation fee,\nclose_reason = LIQUIDATION",
        "Admin disables Futures\nof the pair (UC-45, TR-46)\n/ closed at the last mark,\nclose_reason = SYSTEM"]
    for x, text in zip([0.1, 0.3, 0.5, 0.7, 0.9], labels):
        d.edge("open", "closed", text, ex=x, ey=1, nx=x, ny=0)
    d.edge("closed", "f")
    D.append(d)

    # 4.7 SUBSCRIPTION_ORDER
    d = Diagram("4.7 SUBSCRIPTION_ORDER")
    d.init("i", 764, 20)
    d.state("pend", "PENDING", 700, 170, 150, 50)
    d.boxed("paid", "PAID", 170, 500, 380, 100, [
        "entry / apply the order type to the subscriptions",
        "(BR-55, BR-63)",
        "entry / [subscriptions changed since the order]",
        "flag for manual handling (BR-63)"])
    d.state("fail", "FAILED", 700, 525, 150, 50)
    d.state("exp", "EXPIRED", 1000, 525, 150, 50)
    d.final("f", 762, 700)
    d.edge("i", "pend", "purchase a package [credit < list price, else MSG47]\n(UC-38) / order type, list price, credit and\namount fixed (BR-56)")
    d.edge("pend", "paid", "IPN or reconciliation success\n[signature valid, amount equal,\norder PENDING] (NSF-12,\nNSF-13, BR-53)", ex=0, ey=0.5, nx=0.5, ny=0, pts=[(360, 195)], pos=0.35)
    d.edge("pend", "fail", "gateway failure\nresult (NSF-12)")
    d.edge("pend", "exp", "unpaid after the expiry,\nconfirmed with the gateway\n(NSF-13, BR-54)", ex=1, ey=0.5, nx=0.5, ny=0, pts=[(1075, 195)], pos=0.35)
    d.edge("paid", "paid", "Admin marks a flagged\norder handled (UC-48)\n/ audited (BR-57)", ex=0, ey=0.4, nx=0, ny=0.8, pts=[(135, 540), (135, 580)], off=(-80, 0))
    for s in ("paid", "fail", "exp"):
        d.edge(s, "f", ex=0.5, ey=1, nx=0.5, ny=0)
    D.append(d)

    # 4.8 USER_SUBSCRIPTION (code: a paid order always opens an ACTIVE row; no SCHEDULED)
    d = Diagram("4.8 USER_SUBSCRIPTION")
    d.init("i", 489, 20)
    d.state("act", "ACTIVE", 415, 170, 170, 50)
    d.state("rep", "REPLACED", 120, 440, 170, 50)
    d.state("exp", "EXPIRED", 415, 440, 170, 50)
    d.state("can", "CANCELLED", 710, 440, 170, 50)
    d.final("f", 487, 620)
    d.edge("i", "act", "NEW, RENEW or UPGRADE order paid\n/ unused value carried over (NSF-12, BR-55, BR-63)", pos=-0.2)
    d.edge("act", "act", "3 days before the end /\nreminder sent (NSF-14)", ex=0, ey=0.25, nx=0, ny=0.75, pts=[(375, 182), (375, 207)], off=(-80, 0))
    d.edge("act", "act", "lower-tier payment / turned into\ndays of the plan held (D-147)", ex=1, ey=0.25, nx=1, ny=0.75, pts=[(625, 182), (625, 207)], off=(95, 0))
    d.edge("act", "rep", "RENEW or UPGRADE order paid\n/ a new ACTIVE subscription\nopens (BR-55, BR-63)", ex=0.15, ey=1, nx=0.5, ny=0, pts=[(440, 300), (205, 300)], pos=0.3)
    d.edge("act", "exp", "end time passed / limits\nof the new effective plan\napplied (NSF-14, BR-64)", pos=0.35)
    d.edge("act", "can", "ended by an administrator\n(allowed by the CHECK,\nno code path yet)", ex=0.85, ey=1, nx=0.5, ny=0, pts=[(560, 300), (795, 300)], pos=0.3)
    d.edge("rep", "f", ex=0.5, ey=1, nx=0, ny=0.5, pts=[(205, 633)])
    d.edge("exp", "f", ex=0.5, ey=1, nx=0.5, ny=0)
    d.edge("can", "f", ex=0.5, ey=1, nx=1, ny=0.5, pts=[(795, 633)])
    D.append(d)

    # 4.9 AI_MESSAGE
    d = Diagram("4.9 AI_MESSAGE")
    d.init("i", 339, 20)
    d.state("pend", "PENDING", 275, 180, 150, 50)
    d.state("ok", "COMPLETED", 100, 420, 150, 50)
    d.state("fail", "FAILED", 450, 420, 150, 50)
    d.final("f", 337, 570)
    d.edge("i", "pend", "question asked [plan quota > 0 and quota left today]\n(UC-35, BR-50) / context snapshot stored (BR-51)")
    d.edge("pend", "ok", "answer received with the\ndisclaimer (NSF-16) / one\nquota unit used (BR-50, BR-51)", ex=0, ey=0.5, nx=0.5, ny=0, pts=[(175, 205)], pos=0.4)
    d.edge("pend", "fail", "AI Service error or 60 s\ntimeout / no quota used\n(BR-50, MSG31)", ex=1, ey=0.5, nx=0.5, ny=0, pts=[(525, 205)], pos=0.4)
    for s in ("ok", "fail"):
        d.edge(s, "f", ex=0.5, ey=1, nx=0.5, ny=0)
    D.append(d)

    # 4.10 FORUM_POST
    d = Diagram("4.10 FORUM_POST")
    d.init("i", 374, 20)
    d.state("pub", "PUBLISHED", 300, 300, 170, 50)
    d.state("hid", "HIDDEN", 760, 300, 170, 50)
    d.state("del", "DELETED", 300, 580, 170, 50)
    d.final("f", 372, 720)
    d.edge("i", "pub", "publish a post, with images or a video\n[video allowed by the plan] (UC-27, UC-28, BR-43)", pos=-0.3)
    d.edge("pub", "pub", "edit (UC-29), report (UC-33),\nmoderation WARN_USER or\nDISMISS (UC-43)", ex=0, ey=0.25, nx=0, ny=0.75, pts=[(260, 312), (260, 337)], off=(-90, 0))
    d.edge("pub", "hid", "moderation HIDE_POST or\nBAN_USER (UC-43, BR-47)", ex=1, ey=0.3, nx=0, ny=0.3, off=(0, -20))
    d.edge("hid", "pub", "Admin restores (UC-43)", ex=0, ey=0.75, nx=1, ny=0.75, off=(0, 14))
    d.edge("pub", "del", "author deletes (UC-29, BR-47), or\nmoderation REMOVE_POST (UC-43)")
    d.edge("hid", "del", "author deletes (UC-29), or\nREMOVE_POST (UC-43)", ex=0.5, ey=1, nx=1, ny=0.5, pts=[(845, 605)], pos=-0.3)
    d.edge("del", "f")
    D.append(d)

    # 4.11 POST_REPORT
    d = Diagram("4.11 POST_REPORT")
    d.init("i", 279, 20)
    d.state("open", "OPEN", 215, 150, 150, 50)
    d.state("rev", "REVIEWING", 215, 370, 150, 50)
    d.state("res", "RESOLVED", 215, 590, 150, 50)
    d.final("f", 277, 720)
    d.edge("i", "open", "report a post [once per user, not own post]\n(UC-33, BR-46)")
    d.edge("open", "rev", "Admin opens the\nreported post (UC-43)")
    d.edge("rev", "res", "decision on the post (UC-43)\n/ recorded and audited (BR-57)")
    d.edge("open", "res", "decision on the post (UC-43)\n/ recorded and audited (BR-57)", ex=1, ey=0.5, nx=1, ny=0.5, pts=[(580, 175), (580, 615)])
    d.edge("res", "f")
    D.append(d)

    # 4.12 NEWS_ARTICLE
    d = Diagram("4.12 NEWS_ARTICLE")
    d.init("i", 539, 20)
    d.choice("c", 535, 100)
    d.final("fd", 137, 260)
    d.boxed("vis", "Not hidden", 300, 210, 700, 450)
    d.state("pend", "PENDING", 475, 310, 150, 50)
    d.state("sum", "SUMMARIZED", 475, 540, 150, 50)
    d.state("fail", "FAILED", 810, 310, 150, 50)
    d.history("h", 330, 600)
    d.state("hid", "HIDDEN", 1140, 410, 150, 50)
    d.edge("i", "c", "feed item fetched (NSF-10)")
    d.edge("c", "fd", "[same URL hash, or same title hash\nwithin 48 h] / discarded (BR-48)", ex=0, ey=0.5, nx=0.5, ny=0, pts=[(150, 115)], pos=-0.2)
    d.edge("c", "pend", "[new] / stored with its\ncoin tags (NSF-10)", pos=-0.3)
    d.edge("pend", "pend", "AI call failed [attempts < 3]\n/ retried at the next run (NSF-11)", ex=0, ey=0.25, nx=0, ny=0.75, pts=[(440, 322), (440, 347)], off=(-30, -40))
    d.edge("pend", "sum", "AI summary and sentiment\nstored (NSF-11)")
    d.edge("pend", "fail", "3rd attempt failed\n(D-128)", ex=1, ey=0.3, nx=0, ny=0.3, off=(0, -20))
    d.edge("fail", "pend", "Admin asks for a\nnew summary", ex=0, ey=0.75, nx=1, ny=0.75, off=(0, 20))
    d.edge("vis", "hid", "Admin hides the article\n/ audited (BR-57)", ex=1, ey=0.47, nx=0, ny=0.5)
    d.edge("hid", "h", "Admin restores / summary kept", ex=0.5, ey=1, nx=0.5, ny=1, pts=[(1215, 710), (345, 710)])
    D.append(d)

    return D
