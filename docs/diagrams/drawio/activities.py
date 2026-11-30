"""SDD section 5: activity diagrams of the main workflows, one lane per actor, drawn in draw.io in the PlantUML look."""
from lib import Activity

T, A, S = "Trader", "Admin", "CryptoPilot"
BIN, LLM, PAY = "Binance Market Data API", "LLM Provider", "Payment Gateway"
NEWS, MAIL, PUSH, MEDIA = "News Source", "Email Service", "Push Notification Service", "Media Storage"
W = 440


def wf01():
    a = Activity("5.1 WF-01 Spot trade", [(T, W), (S, W), (BIN, 260)])
    a.start(T)
    a.act(T, "Open the Spot analysis of a pair (UC-10)")
    a.act(BIN, "Provide live prices and closed candles")
    a.act(S, "Show the chart, indicators, support and resistance and the setup score")
    a.act(T, "Enter entry type, entry, stop loss, take profit and risk (UC-16)")
    a.act(S, "Calculate quantity, risk/reward and warnings")
    a.choose(T, "Activate the plan now?", "yes", [(T, "Activate the plan (UC-18)")],
             "no", "Save it as a draft, edit and activate it later (UC-17, UC-18)")
    a.check(S, "BLOCKING warning or ACTIVE plan limit reached?", "yes", "Refuse the activation (MSG18, MSG27)",
            "no", "Plan ACTIVE, waiting for the entry")
    a.act(BIN, "Stream the last price")
    a.check(S, "Entry reached before the expiry or the invalidation?", "no", "Plan EXPIRED or INVALIDATED, Trader notified",
            "yes", "Fill the entry: plan EXECUTED, journal record OPEN, Trader notified")
    a.choose(T, "Close the position now?", "yes", [(T, "Close the position (UC-21)")], "no, wait")
    a.act(S, "Close at take profit, stop loss or the Trader's request; journal CLOSED with net P/L")
    a.act(T, "Review the trade in the journal (UC-22, UC-23)")
    a.stop(T)
    return a.finish()


def wf02():
    a = Activity("5.2 WF-02 Futures trade", [(T, W), (S, W), (BIN, 260)])
    a.start(T)
    a.act(T, "Open the Futures analysis of a pair (UC-11)")
    a.check(S, "Plan includes Futures analysis?", "no", "Show the upgrade prompt (MSG29)", "yes")
    a.act(BIN, "Provide mark price, funding rate, open interest and long/short ratio")
    a.act(S, "Show the Futures analysis and the setup score")
    a.act(T, "Create a Futures plan with direction, leverage, stop loss, take profit and risk (UC-16)")
    a.act(S, "Calculate margin, liquidation price and warnings")
    a.act(T, "Activate the plan (UC-18)")
    a.check(S, "Stop loss beyond the liquidation price, or another BLOCKING warning?", "yes",
            "Refuse the activation (MSG18)", "no", "Plan ACTIVE; fill the entry when reached, journal record OPEN")
    a.act(BIN, "Stream last price, mark price and funding")
    a.act(S, "Settle funding at each funding time (NSF-08)")
    a.act(T, "Follow the position; change stop loss or take profit, or close it (UC-21)")
    a.act(S, "Close at take profit, stop loss, liquidation or the Trader's request; journal CLOSED with fees, funding and net P/L; Trader notified")
    a.act(T, "Read the journal and the performance dashboard (UC-22, UC-25)")
    a.stop(T)
    return a.finish()


def wf03():
    a = Activity("5.3 WF-03 Liquidation and AI", [(T, W), (S, W), (BIN, 260), (PUSH, 260), (LLM, 260)])
    a.start(T)
    a.act(T, "Hold an open Futures position")
    a.act(BIN, "Stream the mark price")
    a.check(S, "Mark price reaches the liquidation price?", "no", "Position stays open", "yes",
            "Liquidate the position: margin lost, clearance fee, journal CLOSED")
    a.act(S, "Send the liquidation notification")
    a.act(PUSH, "Deliver the notification to the mobile app")
    a.act(T, "Open the journal record with the close reason LIQUIDATION (UC-15, UC-22)")
    a.act(T, "Ask the AI Assistant to explain the loss (UC-35)")
    a.check(S, "Plan includes the AI Assistant and quota is left today?", "no",
            "Show the upgrade prompt or the limit (MSG29, MSG27)", "yes", "Send the trade context, without personal data")
    a.act(LLM, "Generate the explanation")
    a.act(S, "Show the answer with the disclaimer")
    a.act(T, "Write the trade review (UC-23)")
    a.stop(T)
    return a.finish()


def wf04():
    a = Activity("5.4 WF-04 Purchase package", [(A, 260), (T, W), (S, W), (PAY, 260), (MAIL, 260)])
    a.start(A)
    a.act(A, "Maintain the packages: tier, price, duration and limits (UC-47)")
    a.act(T, "View the subscription plans (UC-37)")
    a.act(T, "Choose a package and a payment gateway (UC-38)")
    a.check(S, "UPGRADE credit not less than the list price?", "yes", "Refuse the purchase (MSG47)", "no",
            "Create the order PENDING with its type, price, credit and amount")
    a.act(T, "Pay on the gateway page")
    a.act(PAY, "Process the payment and send the result (IPN)")
    a.choose(S, "Result received in time?", "yes", [], "no", "Query the gateway for the order (NSF-13)")
    a.choose(S, "Payment successful and valid?", "yes",
             [(S, "Order PAID; new ACTIVE subscription, or days added"), (MAIL, "Send the payment receipt")],
             "no", "Order FAILED or EXPIRED")
    a.act(T, "See the payment result and history (UC-39)")
    a.act(A, "Review the payments and handle flagged orders (UC-48)")
    a.stop(A)
    return a.finish()


def wf05():
    a = Activity("5.5 WF-05 AI Assistant", [(A, 260), (T, W), (S, W), (LLM, 260)])
    a.start(A)
    a.act(A, "Configure the AI Assistant (UC-50) and the daily quotas of the plans (UC-47)")
    a.act(T, "Ask a question about a pair, a plan or own performance (UC-35)")
    a.check(S, "Effective plan includes the AI Assistant?", "no", "Show the upgrade prompt (MSG29)", "yes")
    a.check(S, "Daily quota left?", "no", "Show the limit (MSG27)", "yes",
            "Store the question with the context snapshot")
    a.act(LLM, "Generate the answer")
    a.choose(S, "Answer received within 60 s?", "yes", [(S, "Show the answer with the disclaimer, one quota unit used")],
             "no", "Show the failure (MSG31), no quota used")
    a.act(T, "Continue or manage the conversations (UC-36)")
    a.stop(T)
    return a.finish()


def wf06():
    a = Activity("5.6 WF-06 Market to alert", [(A, 260), (T, W), (S, W), (BIN, 260), (PUSH, 260), (MAIL, 260)])
    a.start(A)
    a.act(A, "Enable a pair and its markets (UC-45)")
    a.act(BIN, "Provide symbols, candles and live prices")
    a.act(S, "Show the market overview and the analysis")
    a.act(T, "Browse the market overview (UC-09) and analyse a pair (UC-10)")
    a.act(T, "Add the pair to the watchlist (UC-12)")
    a.act(T, "Create a price or indicator alert (UC-13)")
    a.check(S, "Within ACTIVE_ALERT_MAX and the alert type allowed by the plan?", "no", "Refuse (MSG27, MSG29)",
            "yes", "Alert ACTIVE")
    a.loop_start()
    a.act(BIN, "Stream prices and closed candles")
    a.act(S, "Evaluate the alert (NSF-06)")
    a.loop_end(S, "Condition met?", "no", "yes")
    a.act(S, "Create the in-app notification")
    a.act(PUSH, "Deliver the push notification")
    a.act(MAIL, "Deliver the alert email")
    a.act(T, "Open the notification and the pair (UC-15)")
    a.act(T, "Pause, edit or delete the alert (UC-14)")
    a.stop(T)
    return a.finish()


def wf07():
    a = Activity("5.7 WF-07 News aggregation", [(A, 260), (S, W), (NEWS, 260), (LLM, 260), (T, 260)])
    a.start(A)
    a.act(A, "Add or edit a news source with its crawl interval (UC-49)")
    a.act(S, "Crawl the source at its interval (NSF-10)")
    a.act(NEWS, "Return the RSS feed")
    a.check(S, "Article already stored?", "yes", "Skip the duplicate (BR-48)", "no",
            "Store title, link, excerpt and coin tags")
    a.act(S, "Request the summary and the sentiment (NSF-11)")
    a.act(LLM, "Generate the summary and the sentiment")
    a.choose(S, "Summary received?", "yes", [(S, "Store the summary and the sentiment")],
             "no", "Retry at the next run, after 3 failures wait for Admin")
    a.act(T, "Read the news feed by coin and sentiment (UC-34)")
    a.act(A, "Hide an article or ask for a new summary")
    a.stop(A)
    return a.finish()


def wf08():
    a = Activity("5.8 WF-08 Community moderation", [(T, W), (S, 1060), (MEDIA, 260), (A, 260)])
    a.start(T)
    a.act(T, "Write a post with text, images or a video (UC-27, UC-28)")
    a.check(S, "Video posted on a plan without video posting?", "yes", "Refuse (MSG29)", "no")
    a.act(MEDIA, "Store the images or the video")
    a.act(S, "Publish the post")
    a.act(T, "Other Traders read, react, comment and save the post (UC-26, UC-30, UC-31, UC-32)")
    a.act(T, "A Trader reports the post (UC-33)")
    a.check(S, "Own post, or already reported by this Trader?", "yes", "Refuse the report (BR-46)", "no",
            "Put the post in the moderation queue")
    a.act(A, "Review the reported post and decide (UC-43)")
    x0 = a.lanes[S][0]
    a.switch(S, "Decision?", [
        ("DISMISS", "Keep the post"),
        ("WARN_USER", "Warn the author"),
        ("HIDE_POST", "Hide the post"),
        ("REMOVE_POST", "Delete the post, keep its media as evidence"),
        ("BAN_USER", "Ban the author and hide the post")], [x0 + 110 + i * 210 for i in range(5)])
    a.act(S, "Audit the decision (BR-57); notify the author and the reporters")
    a.act(T, "Read the moderation result (UC-15)")
    a.stop(T)
    return a.finish()


def diagrams():
    return [wf01(), wf02(), wf03(), wf04(), wf05(), wf06(), wf07(), wf08()]
