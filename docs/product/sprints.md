# Sprint plans and reviews

Two-week sprints, team of 1 product analyst, 2 engineers, 1 QA. Story points are Fibonacci estimates; capacity is the planned points, committed points equal completed points when all acceptance tests pass (see `../test_results.md`).

## Sprint 1

Goal: household analytics foundation and drift alerts on the overview.

| ID | Story | Points | RICE | Status |
|---|---|---:|---:|---|
| US-01 | Drift alerts on the book overview | 8 | 30.0 | Done |
| US-04 | Adjustable drift threshold | 3 | 12.0 | Done |
| US-05 | Household allocation vs model | 5 | 15.0 | Done |
| US-06 | Performance vs benchmark | 5 | 8.0 | Done |
| US-07 | Risk metrics | 3 | 6.0 | Done |
| US-10 | Advisor book overview KPIs | 5 | 15.0 | Done |
| | **Total** | **29** | | |

### Sprint review notes

- Review: demoed the overview KPIs, household view (allocation vs model, performance vs benchmark, risk) and the alerts list with an adjustable threshold.
- Found in testing: the rebalancing engine emitted $0.00 'Sell' rows for asset classes already on target; fixed with a minimum trade floor and a regression test (test_rebalance_trades_hand_computed).
- Found in analysis review: the feedback trend compared 5 months (Jan-May) with 6 (Jun-Nov); corrected to items per month.
- Carry-over: none. Velocity used to size Sprint 2.

## Sprint 2

Goal: one-click proposal, client-ready output and in-app help.

| ID | Story | Points | RICE | Status |
|---|---|---:|---:|---|
| US-02 | One-click rebalance proposal with suggested trades | 13 | 18.0 | Done |
| US-03 | Client-ready proposal download and print | 5 | 24.0 | Done |
| US-08 | Concentration and top holdings | 2 | 12.0 | Done |
| US-09 | Estimated income yield | 2 | 3.8 | Done |
| US-11 | Data quality flags | 3 | 12.0 | Done |
| US-12 | Metric tooltips and glossary | 3 | 11.2 | Done |
| US-13 | First-visit onboarding tour | 2 | 7.5 | Done |
| US-14 | Help Center with how-to articles | 3 | 7.7 | Done |
| | **Total** | **33** | | |

### Sprint review notes

- Review: demoed alert -> proposal -> download in two clicks, print layout, tooltips, glossary search, help articles and the first-visit tour.
- Found in testing: proposals spread trades pro-rata over every position, a median of 30 trades per drifted household (logged as KI-03); tax-aware sells stay in the backlog (US-15).
- Found in UI testing: values that round to zero rendered as '-0.0%'; fixed with a regression test (KI-06).
- Six known issues logged with severity, impact and workarounds in `known_issues.md`.
- Carry-over: US-15 stays in the backlog pending cost-basis data.

## Backlog after Sprint 2

- US-15 Tax-aware rebalancing (deferred) (13 pts, RICE 3.6)
