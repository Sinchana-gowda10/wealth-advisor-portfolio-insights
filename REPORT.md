# Project report: Wealth Advisor Portfolio Insights

Every number below was measured from this repository's data, test runs, or the GitHub API on 2026-12-19. All data is synthetic, and Meridian Wealth Platform is fictional.

## Delivery

| Item | Result |
|---|---|
| Repository | https://github.com/Sinchana-gowda10/wealth-advisor-portfolio-insights (public, 15 topics) |
| Live app | https://sinchana-gowda10.github.io/wealth-advisor-portfolio-insights/. A Chromium check of the live URL loaded 600 households and 368 alerts, rendered the charts, showed the tour on first visit and downloaded `proposal_HH0060_2026-11-30.html`, with 0 JavaScript errors |
| Release | https://github.com/Sinchana-gowda10/wealth-advisor-portfolio-insights/releases/tag/v1.0.0 (annotated tag v1.0.0) |
| Workflow | "Test, build and deploy", run 50469470220: **success** (test-and-build: success, deploy: success). Linux CI ran 68 tests, 68 passed. Pages source is GitHub Actions, deployed with upload-pages-artifact + deploy-pages, and the workflow never commits |
| Commits | 15 on `main`, including this report. 14 existed when the tag and release were created |
| Contributors API | `[{"login":"Sinchana-gowda10","contributions":14}]`, measured before this report commit. Only one contributor |
| Attribution check | Every commit author is `Sinchana H M <sinchanagowda2016@gmail.com>`. No Co-Authored-By or AI/Claude/Anthropic text in commit messages, tags, release notes, workflow or files. The only match is the required `.claude/` line in `.gitignore` |
| Secret scan | Searched tracked files and full git history for `AKIA...`, `aws_secret_access_key`, `PRIVATE KEY` and `password=`: 0 matches |

## Data

| Table | Rows |
|---|---:|
| Advisors | 30 (RIA and broker-dealer channels) |
| Households | 600 (Balanced 279, Growth 173, Conservative 148) |
| Accounts | 1,500 (taxable and retirement) |
| Securities | 300 (180 equity, 80 fixed income, 30 alternatives, 10 cash) |
| Monthly prices | 11,100 (300 securities x 37 month-ends, Nov 2023 to Nov 2026) |
| Benchmark (fictional 60/40) | 36 monthly returns. 1Y return 3.9%, since inception 12.7% |
| Model portfolios | 3 (12 target weights) |
| Holdings | 23,999 rows |
| Account monthly values | 55,500 |
| Cash flows | 7,643 |
| Total AUM | $783.8M |

**Data-quality exceptions (21).** Every defect injected into the feed was detected: 6 reconciliation breaks, 8 missing prices (2 at the as-of date), 3 stale prices and 4 unmapped securities worth $46,810.34. They are listed in `data/quality/exceptions.csv`.

**Portfolio findings.**
- 368 of 600 households (61.3%) are outside the 5 pp drift band, holding $478.8M.
- Alerts by asset class: Cash 313, Fixed Income 255, Equity 85.
- The engine suggested 17,641 trades worth $116.2M.
- Executing every proposal leaves 0 households outside the band (largest residual drift 1.6 pp).

## Feedback analysis

The dataset has 250 items: 114 in-app survey comments, 102 support tickets and 34 interview notes. Tagged sentiment is 138 negative, 78 neutral and 34 positive.

Method: TF-IDF plus NMF with 12 topics, merged into 7 themes. On 93.6% of items the theme matches the generator's hidden label. A word-list sentiment check agrees with the tags on 66% of non-neutral items.

| Theme | Items | Negative | Positive |
|---|---:|---:|---:|
| Drift and rebalancing visibility | 70 | 74% | 4% |
| Slow, manual proposal creation | 43 | 60% | 2% |
| Help, definitions and onboarding | 33 | 30% | 9% |
| Navigation, search and speed | 30 | 50% | 20% |
| Data accuracy (prices, reconciliation) | 28 | 79% | 0% |
| Performance vs benchmark clarity | 24 | 50% | 17% |
| Positive: dashboard and overview | 22 | 5% | 77% |

Drift feedback rose from 5.3 items per month (Jan-Jun) to 7.6 (Jul-Nov), and 27 of 30 advisors raised it.

## Usage analysis

The usage log has 21,094 events in 3,516 sessions from 30 advisors (Jun-Nov 2026). On average 28.4 of 30 advisors are active each week.

| Funnel step | Sessions | Share of sessions |
|---|---:|---:|
| Book overview | 3,294 | 93.7% |
| Household view | 2,610 | 74.2% |
| Drift report | 539 | 15.3% |
| Proposal started | 482 | 13.7% |
| Proposal completed | 310 | 8.8% |
| Proposal exported | 251 | 7.1% |

Drop-off from household view to drift report is 20.6% conversion. Of 524 proposals started, 335 were completed, so 36% were abandoned. Completed proposals took a median of 44 minutes (p90 77 minutes). Only 70 of 368 drifted households (19.0%) received a completed proposal in the last 90 days.

## Requirements and prioritisation

- 15 user stories with Given/When/Then acceptance criteria, and a RICE backlog with reach measured from the data.
- RICE top 3: US-01 Drift alerts (30.0), US-03 Client-ready download and print (24.0), US-02 One-click rebalance proposal (18.0).
- The PRD feature is "Drift alerts and one-click rebalance proposal". Its success metrics, as baseline to target:
  - Drifted households with a proposal in 90 days: 19.0% to 60%.
  - Median time to proposal: 44 min to under 5 min.
  - Abandonment: 36% to under 15%.
  - Sessions that see drift: 15.3% to over 90%.
  - Households outside the band: 61% to under 25%.
  - Negative share of drift feedback: 74% to under 40%.
- Two sprints of 29 and 33 points, with review notes. US-15 (tax-aware rebalancing) is deferred.

## Feature built

The alert list on the overview is sorted by largest drift, filterable by advisor, and has an adjustable threshold that is remembered. **Create proposal** opens a client-ready proposal showing current, target, drift and after-trade allocation, plus buy/sell trades by account and security. Buys equal sells, and trades under $250 are skipped. The proposal can be downloaded as a standalone HTML file or printed / saved as PDF with a print stylesheet.

A Playwright test measured the path from the alert list to a downloaded proposal: **2 clicks**, 0.29 s of browser time locally.

In-app help:
- 31 "?" tooltips across overview, alerts, household and proposal, covering 21 distinct terms.
- A 26-term glossary that includes the 9 required terms (AUM, TWR, drift, model portfolio, rebalancing, Sharpe, drawdown, RIA, broker-dealer).
- A Help Center with 7 how-to articles.
- A 5-step first-visit tour that can be restarted.

## Testing

| Suite | Tests | Result |
|---|---:|---|
| pytest: analytics, hand-computed | 20 | pass |
| pytest: data quality and dataset | 8 | pass |
| pytest: feedback NLP pipeline | 12 | pass |
| pytest: usage analytics | 3 | pass |
| Playwright UI | 25 | pass |
| **Total** | **68** (43 pytest + 25 Playwright) | **68 passed** locally (Windows) and in CI (Linux) |

Per-file counts are from `docs/test_results.md`.

Traceability: 14 of 14 in-scope stories are covered by passing tests through `@pytest.mark.story` tags (matrix in `docs/test_plan.md`).

## Known issues

| ID | Issue | Severity | Workaround |
|---|---|---|---|
| KI-01 | 144 households show a data-quality banner only because of historical price gaps | Low | Check the date: earlier gaps do not affect current numbers |
| KI-02 | 4 households' unclassified positions ($46,810) are excluded from drift and trades | Medium | Map the security, or adjust the proposal by hand |
| KI-03 | Median of 30 trades per drifted household (max 95); 34% are under $1,000 | Medium | Consolidate trades at asset-class level in the order system |
| KI-04 | 2 securities missing a price at the as-of date ($4.28M across 142 households) are valued at the prior month-end price | Medium | Confirm the price with the custodian before sending |
| KI-05 | Not tax-aware: 1,172 of 2,536 sells ($26.5M) fall in taxable accounts | Medium | Move sells to retirement accounts by hand (US-15) |
| KI-06 | "-0.0%" display | Low | Fixed, with a regression test |

Bugs found and fixed during the build: $0.00 trades in the rebalancing engine, the "-0.0%" display (KI-06), and a feedback trend that compared 5 months against 6.

## What could not be done, and why

- **scikit-learn 1.10.0 is blocked on this laptop.** Windows Application Control blocked several of its compiled DLLs. I pinned scikit-learn 1.6.1, which loads. Its Cython NMF solver fails with numpy 2.5 ("ndarray is not C-contiguous"), so NMF uses `solver="mu"`.
- **Outputs are not byte-identical across operating systems.** CI on Linux regenerated `data/processed/feedback_themes.json` with differences from the Windows-generated committed file. The workflow treats this as a warning; the pytest checks on the Linux-generated outputs pass. All other regenerated data and docs matched.
- **No real post-launch data.** The success metrics have measured baselines, but their targets cannot be checked without real users. Impact is shown only as modeled (0 households left outside the band after proposals) and automated (2-click path) evidence.
- **Some features were not built:** tax-aware rebalancing, order routing and authentication. These are out of scope by design.

## Facts for resume

1. Built and shipped a portfolio analytics web app (Python, pandas, Plotly) on GitHub Pages, covering 600 households, 1,500 accounts and $783.8M of synthetic AUM.
2. Clustered 250 advisor feedback items into 7 themes with TF-IDF + NMF, matching hidden labels on 93.6% of items. The top theme was drift visibility: 28% of items, 74% negative.
3. Analysed 21,094 usage events and found that only 15.3% of sessions reached drift information and 36% of proposals were abandoned, at a median of 44 minutes each.
4. Found that only 19.0% of drifted households (70 of 368) received a proposal within 90 days, which set the baseline metric for the PRD.
5. Wrote 15 user stories with Given/When/Then criteria and prioritised them with data-driven RICE scores. The top 3 (drift alerts, proposal export, one-click proposal) formed the PRD.
6. Shipped drift alerts with a one-click rebalance proposal that cut the path from alert to client-ready proposal to 2 clicks. Executing every generated proposal returns all 368 drifted households to within the 5 pp band.
7. Implemented and unit-tested TWR, volatility, max drawdown, Sharpe, drift and rebalancing calculations against hand-computed examples.
8. Wrote 68 automated tests (43 pytest + 25 Playwright), all passing locally and in CI, with 100% traceability across 14 in-scope user stories.
9. Built data-quality checks that caught all 21 injected feed defects (reconciliation breaks, missing or stale prices, unmapped securities).
10. Wrote in-app help: tooltips on 21 metric terms, a 26-term glossary, 7 help articles and a 5-step onboarding tour, plus a task-based user guide.
11. Logged 6 known issues with severity, user impact, steps to reproduce and workarounds, and fixed 2 bugs found in testing with regression tests.
12. Set up a GitHub Actions pipeline that tests, builds and deploys to GitHub Pages without committing; the first run passed and deployed successfully.
