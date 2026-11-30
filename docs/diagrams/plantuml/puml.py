"""State machine diagrams of the SDD (section 4) in PlantUML; ids follow SRS v1.0."""
import os
import sys

HEAD = """hide empty description
skinparam monochrome true
skinparam shadowing false
skinparam defaultFontName Arial
skinparam defaultFontSize 12
"""

D = {}

D["4-01_USER"] = r"""
[*] --> ACTIVE : register (UC-01) / role TRADER,\nverification email sent (BR-01)

state ACTIVE {
  state "Email unverified" as Unverified
  state "Email verified" as Verified
  state "Log-in locked out" as LockedOut
  [*] --> Unverified
  Unverified --> Unverified : resend the link (UC-02, BR-65)
  Unverified -right-> Verified : open a valid link (UC-02, BR-01)
  Verified --> LockedOut : 5 failed log-ins in a row (BR-03)
  LockedOut --> Verified : 15 minutes passed (BR-03)
}

ACTIVE --> LOCKED : Admin locks [not own account, not the last Admin]\n(UC-42, BR-58) / sessions revoked (BR-06), audited (BR-57)
LOCKED --> ACTIVE[H] : Admin unlocks (UC-42) / audited (BR-57)
ACTIVE --> BANNED : Admin bans (UC-42, BR-58), or moderation BAN_USER (UC-43)\n/ sessions revoked (BR-06), audited (BR-57)
LOCKED --> BANNED : Admin bans (UC-42, BR-58)
BANNED --> [*]
"""

D["4-02_TRADING_PLAN"] = r"""
[*] --> DRAFT : create and save the plan (UC-16)\n/ calculation snapshot stored (BR-31)
[*] --> ACTIVE : create and activate at once (UC-16, UC-18)
DRAFT --> DRAFT : edit (UC-17)
DRAFT --> ACTIVE : activate [no BLOCKING warning, within the ACTIVE plan\nlimit, entry deviation accepted] (UC-18, BR-29, BR-62, BR-69)
DRAFT --> CANCELLED : cancel (UC-19)
ACTIVE --> EXECUTED : entry filled, or MARKET at activation\n(NSF-07, BR-33) / journal record OPEN (BR-34)
ACTIVE --> EXPIRED : expiry passed before the fill (NSF-09)
ACTIVE --> INVALIDATED : invalidation condition met\nbefore the entry (NSF-09, BR-68)
ACTIVE --> CANCELLED : cancel (UC-19), or the pair\ndisabled by Admin (UC-45, BR-59)
EXECUTED --> [*]
EXPIRED --> [*]
INVALIDATED --> [*]
CANCELLED --> [*]
"""

D["4-03_TRADING_JOURNAL"] = r"""
[*] --> OPEN : plan EXECUTED / record opened with source SIMULATED (BR-34),\nor a manual trade recorded without its exit (UC-24, BR-41)
[*] --> CLOSED : manual trade recorded with its exit (UC-24, BR-41)
OPEN --> OPEN : change stop loss or take profit (UC-21, BR-22)
OPEN --> OPEN : funding time, Futures / funding settled (NSF-08, BR-37)
OPEN --> CLOSED : take profit or stop loss reached on the last price\n(NSF-07, BR-35)
OPEN --> CLOSED : liquidation price reached on the mark price,\nFutures (NSF-07, BR-27, BR-35)
OPEN --> CLOSED : close the position at the last price (UC-21, BR-39)
CLOSED --> CLOSED : write or edit the trade review (UC-23, BR-40)
CLOSED --> [*] : delete a manual trade (BR-41)
"""

D["4-04_ALERT"] = r"""
[*] --> Exists : create alert [within ACTIVE_ALERT_MAX]\n(UC-13, BR-16, BR-17)

state "Alert exists" as Exists {
  [*] --> ACTIVE
  ACTIVE --> ACTIVE : fires in ONCE_PER_BAR or EVERY_TIME mode\n[cooldown kept] / notified (NSF-06, BR-19)
  ACTIVE --> PAUSED : pause (UC-14)
  PAUSED --> ACTIVE : resume [within ACTIVE_ALERT_MAX] (UC-14, BR-17)
  ACTIVE --> TRIGGERED : fires in ONCE mode / notified (NSF-06, BR-19)
  TRIGGERED --> ACTIVE : edit the rule (UC-14)
  ACTIVE --> EXPIRED : expiry passed (BR-19)
  PAUSED --> EXPIRED : expiry passed (BR-19)
  EXPIRED --> ACTIVE : edit the rule (UC-14)
}

Exists --> [*] : delete the alert (UC-14), or its pair\nremoved from the watchlist (UC-12, BR-16)
"""

D["4-05_TRADE_ORDER"] = r"""
state "Open order" as Open {
  NEW --> NEW : amend LIMIT price or quantity (Futures, TR-25)
  NEW --> PARTIALLY_FILLED : part executed
  PARTIALLY_FILLED --> PARTIALLY_FILLED : another part executed
}

[*] --> NEW : place a Spot or Futures order, accepted\n(TR-02, TR-15, TR-20)
[*] --> PENDING_NEW : pending leg of an OTO or OTOCO group (TR-10)
PENDING_NEW --> NEW : working order of the group filled (TR-10, D-77)
PENDING_NEW --> REJECTED : free balance or margin too low when placed\n(INSUFFICIENT_BALANCE)
PENDING_NEW --> CANCELED : group cancelled, or a leg rejected

NEW --> FILLED : executed in full, or a conditional order\ntriggered and placed its order (TR-20)
PARTIALLY_FILLED --> FILLED : rest executed, or quote amount spent
NEW --> REJECTED : conditional order refused at the trigger\n(MARGIN_INSUFFICIENT, MAX_POSITION_AT_LEVERAGE, MARK_STALE)
Open --> EXPIRED : not fillable under its time in force (IOC, FOK, GTX,\nLIMIT_MAKER, GTD), OCO partner executed, isolated\nmargin short at the fill, or nothing left to close
Open --> CANCELED : cancelled by the Trader, pair disabled (UC-45),\nliquidation, reduce-only with nothing to reduce

FILLED --> [*]
EXPIRED --> [*]
CANCELED --> [*]
REJECTED --> [*]
"""

D["4-06_FUTURES_POSITION"] = r"""
[*] --> OPEN : first fill on a side with no open position (TR-15, TR-16)\n/ margin type and leverage fixed, isolated wallet funded

OPEN : fill in the same direction / size up, entry price averaged
OPEN : partial reducing fill / realized P/L booked
OPEN : add or remove isolated margin (TR-17) / adjustment recorded
OPEN : funding time / funding fee settled (NSF-08, BR-37)
OPEN : margin ratio ≥ 80 % / margin call notice (TR-43)

OPEN --> CLOSED : TP or SL order executes the rest\n/ close_reason = TAKE_PROFIT or STOP_LOSS
OPEN --> CLOSED : close position, market or limit (TR-17)\n/ close_reason = MANUAL
OPEN --> CLOSED : reduce-only or reversing fill brings the size to 0\n/ close_reason = REDUCE
OPEN --> CLOSED : mark reaches the liquidation price, or margin ≤ maintenance\n(TR-22, TR-23) / orders cancelled, liquidation fee,\nclose_reason = LIQUIDATION
OPEN --> CLOSED : Admin disables Futures of the pair (UC-45, TR-46)\n/ closed at the last mark, close_reason = SYSTEM
CLOSED --> [*]
"""

D["4-07_SUBSCRIPTION_ORDER"] = r"""
[*] --> PENDING : purchase a package [credit < list price, else MSG47] (UC-38)\n/ order type, list price, credit and amount fixed (BR-56)
PENDING --> PAID : IPN or reconciliation success [signature valid,\namount equal, order PENDING] (NSF-12, NSF-13, BR-53)
PENDING --> FAILED : gateway failure result (NSF-12)
PENDING --> EXPIRED : unpaid after ORDER_EXPIRY_MINUTES,\nconfirmed with the gateway (NSF-13, BR-54)

PAID : entry / apply the order type to the subscriptions (BR-55, BR-63)
PAID : entry / [subscriptions changed since the order] flag for manual handling (BR-63)
PAID --> PAID : Admin marks the flagged order handled (UC-48)\n/ audited (BR-57)

PAID --> [*]
FAILED --> [*]
EXPIRED --> [*]
"""

D["4-08_USER_SUBSCRIPTION"] = r"""
[*] --> ACTIVE : NEW, RENEW or UPGRADE order paid\n/ unused value carried over (NSF-12, BR-55, BR-63)
ACTIVE --> ACTIVE : 3 days before the end / reminder sent (NSF-14)
ACTIVE --> ACTIVE : lower-tier payment\n/ turned into days of the plan held (D-147)
ACTIVE --> REPLACED : RENEW or UPGRADE order paid\n/ a new ACTIVE subscription opens (BR-55, BR-63)
ACTIVE --> EXPIRED : end time passed / limits of the new\neffective plan applied (NSF-14, BR-64)
ACTIVE --> CANCELLED : ended by an administrator\n(allowed by the CHECK, no code path yet)
REPLACED --> [*]
EXPIRED --> [*]
CANCELLED --> [*]
"""

D["4-09_AI_MESSAGE"] = r"""
[*] --> PENDING : question asked [plan quota > 0 and quota left today]\n(UC-35, BR-50) / context snapshot stored (BR-51)
PENDING --> COMPLETED : answer received with the disclaimer (NSF-16)\n/ one quota unit used (BR-50, BR-51)
PENDING --> FAILED : AI Service error or 60 s timeout\n/ no quota used (BR-50, MSG31)
COMPLETED --> [*]
FAILED --> [*]
"""

D["4-10_FORUM_POST"] = r"""
[*] --> PUBLISHED : publish a post, with images or a video\n[video allowed by the plan] (UC-27, UC-28, BR-43)
PUBLISHED --> PUBLISHED : edit (UC-29), report (UC-33),\nmoderation WARN_USER or DISMISS (UC-43)
PUBLISHED -right-> HIDDEN : moderation HIDE_POST or BAN_USER\n(UC-43, BR-47)
HIDDEN --> PUBLISHED : Admin restores (UC-43)
PUBLISHED --> DELETED : author deletes (UC-29, BR-47),\nor moderation REMOVE_POST (UC-43)
HIDDEN --> DELETED : author deletes (UC-29), or\nmoderation REMOVE_POST (UC-43)
DELETED --> [*]
"""

D["4-11_POST_REPORT"] = r"""
[*] --> OPEN : report a post [once per user, not own post]\n(UC-33, BR-46)
OPEN --> REVIEWING : Admin opens the reported post (UC-43)
OPEN --> RESOLVED : decision on the post (UC-43)\n/ recorded and audited (BR-57)
REVIEWING --> RESOLVED : decision on the post (UC-43)\n/ recorded and audited (BR-57)
RESOLVED --> [*]
"""

D["4-12_NEWS_ARTICLE"] = r"""
state dedup <<choice>>
[*] --> dedup : feed item fetched (NSF-10)
dedup --> [*] : [same URL hash, or same title hash\nwithin 48 h] / discarded (BR-48)
dedup --> Shown : [new] / stored with its coin tags (NSF-10)

state "Not hidden" as Shown {
  [*] --> PENDING
  PENDING --> PENDING : AI call failed [attempts < 3]\n/ retried at the next run (NSF-11)
  PENDING --> SUMMARIZED : AI summary and sentiment stored (NSF-11)
  PENDING -right-> FAILED : 3rd attempt failed (D-128)
  FAILED --> PENDING : Admin asks for a new summary
}

Shown --> HIDDEN : Admin hides the article / audited (BR-57)
HIDDEN --> Shown[H] : Admin restores / summary kept
"""

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
everything = []
for name, body in D.items():
    title = name.split("_", 1)[1]
    text = f"@startuml {title}\n{HEAD}{body}@enduml\n"
    with open(os.path.join(out, name + ".puml"), "w", encoding="utf-8") as f:
        f.write(text)
    everything.append(text)
with open(os.path.join(out, "ALL_state_machines.puml"), "w", encoding="utf-8") as f:
    f.write("\n".join(everything))
print(len(D), "state machine diagrams")
