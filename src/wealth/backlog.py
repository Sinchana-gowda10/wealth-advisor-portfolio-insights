"""User stories, RICE prioritisation, PRD and sprint plans, filled with measured numbers.

Reads data/processed/{portfolio_summary,usage_metrics,feedback_themes}.json and the
exceptions file, then writes:
  docs/product/user_stories.md, docs/product/PRD_drift_alerts.md, docs/product/sprints.md,
  data/processed/backlog.json
RICE = Reach x Impact x Confidence / Effort. Reach = advisors (of 30) affected (Jun-Nov 2026 data),
each with its data source. Impact 0.25/0.5/1/2/3; Confidence 0.5/0.8/1.0; Effort person-weeks.
"""
from __future__ import annotations

import json

import pandas as pd

from .config import PROCESSED, PRODUCT_DOCS, QUALITY, RAW


def _load():
    ps = json.loads((PROCESSED / "portfolio_summary.json").read_text(encoding="utf-8"))
    um = json.loads((PROCESSED / "usage_metrics.json").read_text(encoding="utf-8"))
    fb = json.loads((PROCESSED / "feedback_themes.json").read_text(encoding="utf-8"))
    adv = pd.read_csv(PROCESSED / "advisor_metrics.csv")
    ev = pd.read_csv(PROCESSED.parent / "usage" / "usage_events.csv")
    return ps, um, fb, adv, ev


def reach_numbers() -> dict:
    ps, um, fb, adv, ev = _load()
    users = lambda name: int(ev.loc[ev.event_name == name, "advisor_id"].nunique())
    theme = {t["theme"]: t for t in fb["themes"]}
    exc = pd.read_csv(QUALITY / "exceptions.csv")
    hold = pd.read_csv(RAW / "holdings.csv").merge(pd.read_csv(RAW / "accounts.csv"), on="account_id")
    hh = pd.read_csv(RAW / "households.csv")
    bad_sec = set(exc.loc[exc.check != "RECON_BREAK", "entity_id"])
    bad_acc = set(exc.loc[exc.check == "RECON_BREAK", "entity_id"])
    hit = hold.loc[hold.security_id.isin(bad_sec) | hold.account_id.isin(bad_acc), "household_id"].unique()
    acc = pd.read_csv(RAW / "accounts.csv")
    hm = pd.read_csv(PROCESSED / "household_metrics.csv")
    taxable_alert = acc.loc[(acc.account_type == "Taxable") & acc.household_id.isin(hm.loc[hm.alert_count > 0, "household_id"])]
    return {
        "advisors_with_alerts": int((adv.alerts > 0).sum()),
        "proposal_users": users("proposal_started"),
        "export_users": users("proposal_exported"),
        "household_users": users("view_household"),
        "performance_users": users("view_performance"),
        "overview_users": users("view_book_overview"),
        "help_users": users("view_help"),
        "help_theme_advisors": theme.get("Help, definitions and onboarding", {}).get("advisors", 0),
        "dq_advisors": int(hh.loc[hh.household_id.isin(hit), "advisor_id"].nunique()),
        "dq_households": int(len(hit)),
        "taxable_alert_advisors": int(hh.loc[hh.household_id.isin(taxable_alert.household_id), "advisor_id"].nunique()),
    }


def stories(r: dict, ps: dict, um: dict, fb: dict) -> list[dict]:
    th = {t["theme"]: t for t in fb["themes"]}
    drift_t = th["Drift and rebalancing visibility"]
    prop_t = th["Slow, manual proposal creation"]
    ttp = um["time_to_proposal_min"]["median"]
    S = [
        dict(id="US-01", title="Drift alerts on the book overview",
             story="As an advisor, I want households outside their model band flagged on my book overview, so that I find drift without opening a separate report.",
             ac=["Given a household whose largest asset-class drift exceeds the threshold, when I open the book overview, then it appears in the Drift alerts list with its largest drift in percentage points.",
                 "Given a household within the band, when I open the book overview, then it is not listed.",
                 "Given alerts exist, when I view the KPI tiles, then 'Households with drift alerts' equals the number of listed households."],
             reach=r["advisors_with_alerts"], reach_src="advisors with >= 1 alerting household (portfolio data)",
             impact=3, conf=1.0, effort=3, points=8, sprint=1,
             evidence=f"Top feedback theme ({drift_t['items']} items, {drift_t['negative_pct']:.0%} negative); only {um['funnel'][3]['pct_of_sessions']:.1%} of sessions reach the drift report"),
        dict(id="US-02", title="One-click rebalance proposal with suggested trades",
             story="As an advisor, I want the platform to suggest the trades that bring a drifted household back to its model, so that I do not calculate trades in a spreadsheet.",
             ac=["Given an alerting household, when I click 'Create rebalance proposal', then a proposal opens listing buy and sell trades by account and security.",
                 "Given the proposal, when the trades are applied, then every asset class is within the drift threshold of its target.",
                 "Given an asset class with no current position, when a buy is needed, then the model's default security is bought in the largest account.",
                 "Given a trade smaller than the minimum trade size, when the proposal is built, then it is left out."],
             reach=r["proposal_users"], reach_src="advisors who started a proposal Jun-Nov (usage events)",
             impact=3, conf=0.8, effort=4, points=13, sprint=2,
             evidence=f"Proposal theme ({prop_t['items']} items); {um['proposal_abandon_rate']:.0%} of proposals abandoned; median {ttp:.0f} min to complete"),
        dict(id="US-03", title="Client-ready proposal download and print",
             story="As an advisor, I want to download or print the proposal in a client-ready format, so that I can share it in the review meeting.",
             ac=["Given an open proposal, when I click 'Download proposal (HTML)', then a file named proposal_<household>_<date>.html downloads containing current vs target allocation and the trade list.",
                 "Given an open proposal, when I click 'Print / Save as PDF', then the browser print dialog opens with a print layout without navigation chrome."],
             reach=r["export_users"], reach_src="advisors who exported a proposal Jun-Nov (usage events)",
             impact=2, conf=0.8, effort=2, points=5, sprint=2,
             evidence=f"{um['funnel'][6]['sessions']} sessions exported a proposal; compliance asks for a standard format (feedback)"),
        dict(id="US-04", title="Adjustable drift threshold",
             story="As an advisor, I want to change the drift threshold, so that I can match the band in my client's investment policy statement.",
             ac=["Given the alerts view, when I change the threshold from 5 to 10 percentage points, then only households with a drift above 10 pp remain listed and the count updates.",
                 "Given a drift exactly equal to the threshold, when alerts are evaluated, then it is not an alert."],
             reach=r["advisors_with_alerts"], reach_src="advisors with alerts (portfolio data)",
             impact=0.5, conf=0.8, effort=1, points=3, sprint=1, evidence="Interview requests to align with IPS bands"),
        dict(id="US-05", title="Household allocation vs model",
             story="As an advisor, I want to see a household's current allocation next to its model target with drift per asset class, so that I can explain where the portfolio is off.",
             ac=["Given a household, when I open it, then a chart shows current vs target weight for Equity, Fixed Income, Alternatives and Cash.",
                 "Given a household with unmapped positions, when I open it, then an 'Unclassified' amount is shown and excluded from drift."],
             reach=r["household_users"], reach_src="advisors who viewed a household (usage events)",
             impact=1, conf=1.0, effort=2, points=5, sprint=1, evidence="Partially exists today as a static table"),
        dict(id="US-06", title="Performance vs benchmark",
             story="As an advisor, I want time-weighted returns for 1M, YTD, 1Y and since inception next to the 60/40 benchmark, so that I can explain performance to clients.",
             ac=["Given a household, when I open it, then 1M, YTD, 1Y and since-inception TWR are shown with the benchmark for the same periods.",
                 "Given deposits or withdrawals, when returns are computed, then flows do not count as performance."],
             reach=r["performance_users"], reach_src="advisors who viewed performance (usage events)",
             impact=1, conf=0.8, effort=3, points=5, sprint=1, evidence=f"Performance theme ({th['Performance vs benchmark clarity']['items']} items)"),
        dict(id="US-07", title="Risk metrics",
             story="As an advisor, I want volatility, maximum drawdown and Sharpe ratio for each household, so that I can discuss risk as well as return.",
             ac=["Given a household, when I open it, then annualised volatility, max drawdown and Sharpe ratio are shown with a '?' definition each."],
             reach=r["performance_users"], reach_src="advisors who viewed performance (usage events)",
             impact=0.5, conf=0.8, effort=2, points=3, sprint=1, evidence="Feedback: risk numbers missing from performance view"),
        dict(id="US-08", title="Concentration and top holdings",
             story="As an advisor, I want the top 10 holdings and their combined share, so that I can spot concentration risk.",
             ac=["Given a household, when I open it, then the 10 largest securities are listed by value and the top-10 share is shown."],
             reach=r["household_users"], reach_src="advisors who viewed a household (usage events)",
             impact=0.5, conf=0.8, effort=1, points=2, sprint=2, evidence="Compliance concentration reviews"),
        dict(id="US-09", title="Estimated income yield",
             story="As an advisor, I want an estimated annual income yield for each household, so that I can answer retirees' income questions.",
             ac=["Given a household, when I open it, then the value-weighted income yield is shown; unmapped positions count as zero yield."],
             reach=r["household_users"], reach_src="advisors who viewed a household (usage events)",
             impact=0.25, conf=0.5, effort=1, points=2, sprint=2, evidence="Occasional interview mention"),
        dict(id="US-10", title="Advisor book overview KPIs",
             story="As an advisor, I want my AUM, households, accounts and alerts at a glance, so that I start the day knowing where to focus.",
             ac=["Given I select an advisor, when the overview loads, then AUM, households, accounts and alert counts match that advisor's book.",
                 "Given 'All advisors', when the overview loads, then totals equal the sum across advisors."],
             reach=r["overview_users"], reach_src="advisors who opened the book overview (usage events)",
             impact=1, conf=1.0, effort=2, points=5, sprint=1, evidence=f"{um['funnel'][1]['pct_of_sessions']:.0%} of sessions open the overview"),
        dict(id="US-11", title="Data quality flags",
             story="As an advisor, I want to see when a household is affected by a pricing or reconciliation exception, so that I do not act on wrong numbers.",
             ac=["Given a household holding a security with a missing or stale price, an unmapped security, or an account with a reconciliation break, when I open it, then a data-quality banner lists the exception."],
             reach=r["dq_advisors"], reach_src=f"advisors with a household touched by a data exception ({r['dq_households']} households)",
             impact=1, conf=0.8, effort=2, points=3, sprint=2, evidence=f"Data accuracy theme ({th['Data accuracy (prices, reconciliation)']['items']} items, {th['Data accuracy (prices, reconciliation)']['negative_pct']:.0%} negative)"),
        dict(id="US-12", title="Metric tooltips and glossary",
             story="As an advisor, I want a plain-English definition behind a '?' on every metric and a searchable glossary, so that I and my clients understand the numbers.",
             ac=["Given any metric label, when I hover or focus its '?', then a definition appears.",
                 "Given the glossary, when I search 'drift', then only matching terms are shown."],
             reach=r["help_theme_advisors"], reach_src="advisors who raised help/definitions feedback",
             impact=1, conf=0.8, effort=1.5, points=3, sprint=2, evidence=f"Help theme ({th['Help, definitions and onboarding']['items']} items)"),
        dict(id="US-13", title="First-visit onboarding tour",
             story="As a new advisor, I want a short guided tour the first time I open the app, so that I learn where alerts and proposals live.",
             ac=["Given a first visit, when the app loads, then a 5-step tour starts; given I finish or skip it, when I reload, then it does not start again.",
                 "Given the Help Center, when I click 'Restart tour', then the tour starts again."],
             reach=30, reach_src="every advisor sees it once after launch",
             impact=0.5, conf=0.5, effort=1, points=2, sprint=2, evidence="Feedback: 2-hour training video is too long"),
        dict(id="US-14", title="Help Center with how-to articles",
             story="As an advisor, I want task-based help articles inside the app, so that I can self-serve instead of filing tickets.",
             ac=["Given the Help Center, when I open it, then I see how-to articles; when I open one, then its steps are shown with a link back."],
             reach=r["help_users"], reach_src="advisors who opened help Jun-Nov (usage events)",
             impact=0.5, conf=0.8, effort=1.5, points=3, sprint=2, evidence="Help theme; support ticket deflection"),
        dict(id="US-15", title="Tax-aware rebalancing (deferred)",
             story="As an advisor, I want sells to prefer retirement accounts and avoid short-term gains in taxable accounts, so that rebalancing does not create avoidable tax.",
             ac=["Given a household with taxable and retirement accounts, when a sell is required, then retirement accounts are used first and lots with gains are flagged."],
             reach=r["taxable_alert_advisors"], reach_src="advisors with alerting households holding taxable accounts",
             impact=2, conf=0.5, effort=8, points=13, sprint=None, evidence="Needs cost-basis data the platform does not hold yet"),
    ]
    for s in S:
        s["rice"] = round(s["reach"] * s["impact"] * s["conf"] / s["effort"], 1)
    return S


def write_user_stories(S: list[dict]) -> str:
    ranked = sorted(S, key=lambda s: -s["rice"])
    L = ["# User stories and prioritised backlog", "",
         "Stories come from the feedback themes (`feedback_insights.md`) and usage drop-offs (`usage_insights.md`). "
         "RICE = Reach x Impact x Confidence / Effort. Reach = advisors (of 30) affected, measured over Jun-Nov 2026 from the "
         "named source; Impact 0.25 / 0.5 / 1 / 2 / 3; Confidence 0.5 / 0.8 / 1.0; Effort in person-weeks. "
         "Generated by `src/wealth/backlog.py` from the processed data, so the numbers stay in sync.", "",
         "## Prioritised backlog (RICE)", "",
         "| Rank | ID | Story | Reach | Impact | Confidence | Effort | RICE | Points | Sprint |",
         "|---:|---|---|---:|---:|---:|---:|---:|---:|---|"]
    for i, s in enumerate(ranked, 1):
        L.append(f"| {i} | {s['id']} | {s['title']} | {s['reach']} | {s['impact']} | {s['conf']:.0%} | {s['effort']} | "
                 f"**{s['rice']}** | {s['points']} | {('Sprint ' + str(s['sprint'])) if s['sprint'] else 'Backlog'} |")
    L += ["", "Reach sources:", ""]
    for s in S:
        L.append(f"- {s['id']}: {s['reach_src']}.")
    L += ["", "Notes: US-05, US-06 and US-10 rank below US-01..US-03 on RICE but are scheduled in Sprint 1 because the "
          "alert and proposal screens depend on them (household view, returns engine, overview shell).", "",
          "## Stories and acceptance criteria", ""]
    for s in S:
        L += [f"### {s['id']} {s['title']}", "", s["story"], "", f"Evidence: {s['evidence']}.", "", "Acceptance criteria:", ""]
        for i, a in enumerate(s["ac"], 1):
            g = a.replace("Given ", "**Given** ", 1).replace(", when ", ", **when** ", 1).replace(", then ", ", **then** ", 1)
            L.append(f"{i}. {g}")
        L.append("")
    return "\n".join(L)


def write_prd(S, ps, um, fb, r) -> str:
    th = {t["theme"]: t for t in fb["themes"]}
    d, p = th["Drift and rebalancing visibility"], th["Slow, manual proposal creation"]
    f = {x["step"]: x for x in um["funnel"]}
    ttp = um["time_to_proposal_min"]
    top3 = sorted(S, key=lambda s: -s["rice"])[:3]
    return "\n".join([
        "# PRD: Drift alerts and one-click rebalance proposal", "",
        "Owner: Product Analyst, Meridian Wealth Platform (fictional) | Status: Shipped in v1.0.0 | Data as of " + ps["as_of"], "",
        "## Problem", "",
        "Advisors promise clients that portfolios stay close to an agreed model. Today drift is only visible in a separate "
        "drift report, and turning drift into a client proposal means exporting holdings and calculating trades in a spreadsheet. "
        "Drift is found late and acted on slowly.", "",
        "## Evidence", "",
        f"- **Portfolio data:** {ps['households_with_alerts']} of {ps['households']} households ({ps['alert_rate']:.0%}) are more than "
        f"{ps['drift_threshold'] * 100:.0f} pp away from their model in at least one asset class, holding ${ps['aum_in_alert_households'] / 1e6:,.1f}M of "
        f"${ps['total_aum'] / 1e6:,.1f}M AUM. Alerts by asset class: " + ", ".join(f"{k} {v}" for k, v in ps["alerts_by_asset_class"].items()) +
        " (cash builds up from client deposits).",
        f"- **Feedback:** drift visibility is the largest theme ({d['items']} of {fb['items']} items, {d['negative_pct']:.0%} negative, raised by "
        f"{d['advisors']} of 30 advisors, rising from {d['per_month_jan_jun']:.1f} to {d['per_month_jul_nov']:.1f} items per month). "
        f"Manual proposals are the second largest ({p['items']} items, {p['negative_pct']:.0%} negative).",
        f"- **Usage:** only {f['view_drift_report']['pct_of_sessions']:.1%} of {um['sessions']:,} sessions reach the drift report; "
        f"{um['proposal_abandon_rate']:.0%} of {um['proposals_started']} proposals are abandoned; completed proposals take a median "
        f"{ttp['median']:.0f} minutes (p90 {ttp['p90']:.0f}). Only {um['alert_households_with_proposal_90d']} of {um['alert_households']} "
        f"drifted households ({um['alert_households_proposal_coverage_90d']:.1%}) got a completed proposal in the last 90 days.",
        f"- **RICE:** the three highest-scoring stories are " + ", ".join(f"{s['id']} {s['title']} ({s['rice']})" for s in top3) + ".", "",
        "## Goals", "",
        "1. Surface every drifted household on the screen advisors already open (book overview).",
        "2. Cut the path from 'drift spotted' to 'client-ready proposal' to two clicks and under five minutes.",
        "3. Make the numbers self-explanatory (tooltips, glossary, help center) so adoption does not depend on training.", "",
        "Non-goals: order routing to a trading system, tax-lot optimisation (US-15, deferred), editing individual trades.", "",
        "## Success metrics", "",
        "| Metric | Baseline (measured) | Target (2 quarters after launch) | Source |",
        "|---|---:|---:|---|",
        f"| Drifted households with a completed proposal in 90 days | {um['alert_households_proposal_coverage_90d']:.1%} | 60% | usage events + drift data |",
        f"| Median time from proposal start to client-ready proposal | {ttp['median']:.0f} min | < 5 min | usage events |",
        f"| Proposal abandonment | {um['proposal_abandon_rate']:.0%} | < 15% | usage events |",
        f"| Sessions that see drift information | {f['view_drift_report']['pct_of_sessions']:.1%} | > 90% (alerts on overview) | usage events |",
        f"| Households outside the {ps['drift_threshold'] * 100:.0f} pp band | {ps['alert_rate']:.0%} | < 25% | portfolio data |",
        f"| Share of feedback about drift that is negative | {d['negative_pct']:.0%} | < 40% | feedback tagging |", "",
        f"Modeled ceiling: executing every generated proposal leaves **{ps['alerts_remaining_after_proposals']}** households outside the band "
        f"(largest residual drift {ps['max_abs_drift_after_proposals'] * 100:.1f} pp, from trades skipped under the ${250} minimum).", "",
        "Guardrails: zero incorrect trades in QA (cash-neutral, restores target), page load under 2 s on the household view, no rise in support tickets.", "",
        "## Scope (v1.0.0)", "",
        "- Alerts list on the overview, sortable by largest drift, filterable by advisor, with an adjustable threshold (US-01, US-04).",
        "- Proposal page per household: current vs target allocation, drift, suggested trades by account, totals (US-02).",
        "- Download as a standalone HTML file and a print layout for Save as PDF (US-03).",
        "- Tooltips on every metric, glossary, help center articles, first-visit tour (US-12, US-13, US-14).", "",
        "## User stories", "",
        *[f"- {s['id']} {s['title']} (RICE {s['rice']}, {s['points']} pts)" for s in S if s["id"] in {"US-01", "US-02", "US-03", "US-04", "US-12", "US-13", "US-14"}],
        "", "Full acceptance criteria: `user_stories.md`.", "",
        "## Rebalancing rules", "",
        "- Drift = current weight - target weight per asset class; alert when |drift| > threshold (default 5 pp).",
        "- Target value per class = mapped household value x model weight. Unclassified positions are untouched.",
        "- Sells are pro-rata across positions in an overweight class; buys go pro-rata into existing positions, or into the model's default security in the largest account.",
        "- Trades under $250 are dropped. Buys equal sells, so the proposal is cash-neutral.", "",
        "## Risks and mitigations", "",
        "| Risk | Mitigation |", "|---|---|",
        "| Stale or missing prices produce wrong trades | Data-quality banner on affected households (US-11); exceptions file reviewed before publish |",
        "| Unmapped securities are excluded from drift | Shown as 'Unclassified'; logged as known issue KI-02 with workaround |",
        f"| Proposals contain many small trades (median {ps['median_trades_per_alert_household']:.0f} per drifted household) | Minimum trade size; consolidation logged as KI-03 |",
        "| Tax consequences in taxable accounts | Out of scope for v1 (US-15); proposal states it is pre-tax and needs advisor review |",
        "| Alert fatigue (61% of households alert at 5 pp) | Adjustable threshold, sorted by severity |", "",
    ])


SPRINT_NOTES = {
    1: ["Goal: household analytics foundation and drift alerts on the overview.",
        "Review: demoed the overview KPIs, household view (allocation vs model, performance vs benchmark, risk) and the alerts list with an adjustable threshold.",
        "Found in testing: the rebalancing engine emitted $0.00 'Sell' rows for asset classes already on target; fixed with a minimum trade floor and a regression test (test_rebalance_trades_hand_computed).",
        "Found in analysis review: the feedback trend compared 5 months (Jan-May) with 6 (Jun-Nov); corrected to items per month.",
        "Carry-over: none. Velocity used to size Sprint 2."],
    2: ["Goal: one-click proposal, client-ready output and in-app help.",
        "Review: demoed alert -> proposal -> download in two clicks, print layout, tooltips, glossary search, help articles and the first-visit tour.",
        "Found in testing: proposals spread trades pro-rata over every position, a median of {trades} trades per drifted household (logged as KI-03); tax-aware sells stay in the backlog (US-15).",
        "Found in UI testing: values that round to zero rendered as '-0.0%'; fixed with a regression test (KI-06).",
        "Six known issues logged with severity, impact and workarounds in `known_issues.md`.",
        "Carry-over: US-15 stays in the backlog pending cost-basis data."],
}


def write_sprints(S, ps) -> str:
    L = ["# Sprint plans and reviews", "",
         "Two-week sprints, team of 1 product analyst, 2 engineers, 1 QA. Story points are Fibonacci estimates; "
         "capacity is the planned points, committed points equal completed points when all acceptance tests pass "
         "(see `../test_results.md`).", ""]
    for n in (1, 2):
        ss = [s for s in S if s["sprint"] == n]
        L += [f"## Sprint {n}", "", SPRINT_NOTES[n][0], "",
              "| ID | Story | Points | RICE | Status |", "|---|---|---:|---:|---|"]
        for s in ss:
            L.append(f"| {s['id']} | {s['title']} | {s['points']} | {s['rice']} | Done |")
        L += [f"| | **Total** | **{sum(s['points'] for s in ss)}** | | |", "", "### Sprint review notes", ""]
        L += [f"- {x}".replace("{trades}", f"{ps['median_trades_per_alert_household']:.0f}") for x in SPRINT_NOTES[n][1:]]
        L.append("")
    back = [s for s in S if s["sprint"] is None]
    L += ["## Backlog after Sprint 2", ""] + [f"- {s['id']} {s['title']} ({s['points']} pts, RICE {s['rice']})" for s in back] + [""]
    return "\n".join(L)


def main() -> list[dict]:
    ps, um, fb, _, _ = _load()
    r = reach_numbers()
    S = stories(r, ps, um, fb)
    PRODUCT_DOCS.mkdir(parents=True, exist_ok=True)
    (PRODUCT_DOCS / "user_stories.md").write_text(write_user_stories(S), encoding="utf-8", newline="\n")
    (PRODUCT_DOCS / "PRD_drift_alerts.md").write_text(write_prd(S, ps, um, fb, r), encoding="utf-8", newline="\n")
    (PRODUCT_DOCS / "sprints.md").write_text(write_sprints(S, ps), encoding="utf-8", newline="\n")
    (PROCESSED / "backlog.json").write_text(json.dumps({"reach_inputs": r, "stories": S}, indent=2) + "\n", encoding="utf-8", newline="\n")
    for s in sorted(S, key=lambda s: -s["rice"]):
        print(s["id"], s["rice"], s["title"])
    return S


if __name__ == "__main__":
    main()
