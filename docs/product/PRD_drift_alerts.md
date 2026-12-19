# PRD: Drift alerts and one-click rebalance proposal

Owner: Product Analyst, Meridian Wealth Platform (fictional) | Status: Shipped in v1.0.0 | Data as of 2026-11-30

## Problem

Advisors promise clients that portfolios stay close to an agreed model. Today drift is only visible in a separate drift report, and turning drift into a client proposal means exporting holdings and calculating trades in a spreadsheet. Drift is found late and acted on slowly.

## Evidence

- **Portfolio data:** 368 of 600 households (61%) are more than 5 pp away from their model in at least one asset class, holding $478.8M of $783.8M AUM. Alerts by asset class: Cash 313, Fixed Income 255, Equity 85 (cash builds up from client deposits).
- **Feedback:** drift visibility is the largest theme (70 of 250 items, 74% negative, raised by 27 of 30 advisors, rising from 5.3 to 7.6 items per month). Manual proposals are the second largest (43 items, 60% negative).
- **Usage:** only 15.3% of 3,516 sessions reach the drift report; 36% of 524 proposals are abandoned; completed proposals take a median 44 minutes (p90 77). Only 70 of 368 drifted households (19.0%) got a completed proposal in the last 90 days.
- **RICE:** the three highest-scoring stories are US-01 Drift alerts on the book overview (30.0), US-03 Client-ready proposal download and print (24.0), US-02 One-click rebalance proposal with suggested trades (18.0).

## Goals

1. Surface every drifted household on the screen advisors already open (book overview).
2. Cut the path from 'drift spotted' to 'client-ready proposal' to two clicks and under five minutes.
3. Make the numbers self-explanatory (tooltips, glossary, help center) so adoption does not depend on training.

Non-goals: order routing to a trading system, tax-lot optimisation (US-15, deferred), editing individual trades.

## Success metrics

| Metric | Baseline (measured) | Target (2 quarters after launch) | Source |
|---|---:|---:|---|
| Drifted households with a completed proposal in 90 days | 19.0% | 60% | usage events + drift data |
| Median time from proposal start to client-ready proposal | 44 min | < 5 min | usage events |
| Proposal abandonment | 36% | < 15% | usage events |
| Sessions that see drift information | 15.3% | > 90% (alerts on overview) | usage events |
| Households outside the 5 pp band | 61% | < 25% | portfolio data |
| Share of feedback about drift that is negative | 74% | < 40% | feedback tagging |

Modeled ceiling: executing every generated proposal leaves **0** households outside the band (largest residual drift 1.6 pp, from trades skipped under the $250 minimum).

Guardrails: zero incorrect trades in QA (cash-neutral, restores target), page load under 2 s on the household view, no rise in support tickets.

## Scope (v1.0.0)

- Alerts list on the overview, sortable by largest drift, filterable by advisor, with an adjustable threshold (US-01, US-04).
- Proposal page per household: current vs target allocation, drift, suggested trades by account, totals (US-02).
- Download as a standalone HTML file and a print layout for Save as PDF (US-03).
- Tooltips on every metric, glossary, help center articles, first-visit tour (US-12, US-13, US-14).

## User stories

- US-01 Drift alerts on the book overview (RICE 30.0, 8 pts)
- US-02 One-click rebalance proposal with suggested trades (RICE 18.0, 13 pts)
- US-03 Client-ready proposal download and print (RICE 24.0, 5 pts)
- US-04 Adjustable drift threshold (RICE 12.0, 3 pts)
- US-12 Metric tooltips and glossary (RICE 11.2, 3 pts)
- US-13 First-visit onboarding tour (RICE 7.5, 2 pts)
- US-14 Help Center with how-to articles (RICE 7.7, 3 pts)

Full acceptance criteria: `user_stories.md`.

## Rebalancing rules

- Drift = current weight - target weight per asset class; alert when |drift| > threshold (default 5 pp).
- Target value per class = mapped household value x model weight. Unclassified positions are untouched.
- Sells are pro-rata across positions in an overweight class; buys go pro-rata into existing positions, or into the model's default security in the largest account.
- Trades under $250 are dropped. Buys equal sells, so the proposal is cash-neutral.

## Risks and mitigations

| Risk | Mitigation |
|---|---|
| Stale or missing prices produce wrong trades | Data-quality banner on affected households (US-11); exceptions file reviewed before publish |
| Unmapped securities are excluded from drift | Shown as 'Unclassified'; logged as known issue KI-02 with workaround |
| Proposals contain many small trades (median 30 per drifted household) | Minimum trade size; consolidation logged as KI-03 |
| Tax consequences in taxable accounts | Out of scope for v1 (US-15); proposal states it is pre-tax and needs advisor review |
| Alert fatigue (61% of households alert at 5 pp) | Adjustable threshold, sorted by severity |
