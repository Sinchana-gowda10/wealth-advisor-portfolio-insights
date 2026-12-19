# Wealth Advisor Portfolio Insights: a product analyst case study

**Live app:** https://sinchana-gowda10.github.io/wealth-advisor-portfolio-insights/

This case study covers the full product analyst workflow on a wealth-management platform used by financial advisors. I analysed advisor feedback and product usage, turned the findings into requirements and a RICE-ranked backlog, and shipped the top feature (**drift alerts with a one-click rebalance proposal**). I then tested it with an automated, traceable test plan, wrote in-app help and a user guide, triaged the bugs I found, and defined how to measure impact.

> **Honest note:** all data is synthetic and generated with a fixed seed. "Meridian Wealth Platform" is a fictional company, and every advisor, client and security name is made up. Nothing here is investment advice.

![Book overview](docs/img/screenshots/01_book_overview.png)

## 1. Problem

Advisors promise clients that portfolios stay close to an agreed model (Conservative, Balanced or Growth). On the legacy platform, drift is only visible in a separate report. Turning drift into a client proposal means exporting holdings and calculating trades in a spreadsheet.

As of 2026-11-30, **368 of 600 households (61%) are more than 5 percentage points away from their model** in at least one asset class. These households hold **$478.8M of the $783.8M AUM**.

## 2. Insights

### Feedback (250 synthetic survey comments, support tickets and interview notes)

I clustered the text with TF-IDF and NMF (scikit-learn), running 12 topics and merging them into 7 named themes. The themes match the generator's hidden labels on 93.6% of items. Details: [feedback_insights.md](docs/product/feedback_insights.md).

| Theme | Items | Negative |
|---|---:|---:|
| Drift and rebalancing visibility | 70 (28%) | 74% |
| Slow, manual proposal creation | 43 (17%) | 60% |
| Help, definitions and onboarding | 33 (13%) | 30% |
| Navigation, search and speed | 30 (12%) | 50% |
| Data accuracy (prices, reconciliation) | 28 (11%) | 79% |
| Performance vs benchmark clarity | 24 (10%) | 50% |
| Positive: dashboard and overview | 22 (9%) | 5% |

Drift feedback is growing: it rose from 5.3 to 7.6 items per month between Jan-Jun and Jul-Nov, and 27 of 30 advisors raised it.

### Usage (21,094 synthetic events, 3,516 sessions, Jun-Nov 2026)

Details: [usage_insights.md](docs/product/usage_insights.md).

- Only **15.3% of sessions** reach the drift report, and just **20.6%** of sessions that open a household go on to it.
- **36% of proposals are abandoned** (524 started, 335 completed). Completed proposals take a **median of 44 minutes**.
- Only **70 of the 368 drifted households (19.0%)** received a completed proposal in the last 90 days.

![Funnel](docs/img/usage_funnel.png)

## 3. Prioritisation

- I wrote 15 user stories with Given/When/Then acceptance criteria and scored them with RICE. Reach was measured from the usage, feedback and portfolio data: [user_stories.md](docs/product/user_stories.md).
- The top 3 by RICE are **US-01 Drift alerts (30.0)**, **US-03 Client-ready download and print (24.0)** and **US-02 One-click rebalance proposal (18.0)**. These became the PRD feature: [PRD_drift_alerts.md](docs/product/PRD_drift_alerts.md).
- I planned two sprints of 29 and 33 story points, with review notes: [sprints.md](docs/product/sprints.md). Tax-aware rebalancing (US-15) is deferred to the backlog.

## 4. Build

The app is a static single-page app (HTML, JS and Plotly) built from precomputed analytics and deployed to GitHub Pages.

- **Book overview:** AUM, households, accounts and alerts, AUM by model, a drift histogram and household search.
- **Household view:** allocation vs model, drift by asset class, growth of $100 vs a fictional 60/40 benchmark, TWR (1M, YTD, 1Y, since inception), volatility, max drawdown, Sharpe ratio, top-10 concentration, income yield and data-quality warnings.
- **Top feature:** a drift alert list with an adjustable threshold. **Create proposal** opens a client-ready rebalance proposal showing current vs target allocation and suggested trades by account. Buys equal sells, and trades under $250 are skipped. The proposal can be **downloaded as HTML** or **printed / saved as PDF**.
- **In-app help:** 31 "?" tooltips across the main views (21 distinct terms), a 26-term searchable glossary, a Help Center with 7 how-to articles and a 5-step first-visit tour.

| Drift alerts | Household view |
|---|---|
| ![Alerts](docs/img/screenshots/02_drift_alerts.png) | ![Household](docs/img/screenshots/03_household_view.png) |
| **Rebalance proposal** | **Help Center** |
| ![Proposal](docs/img/screenshots/04_rebalance_proposal.png) | ![Help](docs/img/screenshots/05_help_center.png) |

The analytics engine is in [src/wealth/analytics.py](src/wealth/analytics.py). It calculates time-weighted returns with flows at the start of each month, annualised volatility, max drawdown, the Sharpe ratio (assuming a 4% risk-free rate), drift and alerts, and pro-rata rebalancing trades.

## 5. Test

- **78 automated tests, all passing:** 53 pytest tests (including 10 that check the v1.1.0 product artifacts) covering analytics checked against hand-computed examples, data quality, the feedback NLP pipeline and usage analytics, and 25 Playwright UI tests (overview, household view, drift alerts, proposal generation, download and print, tooltips, glossary, Help Center and the tour).
- **Traceability:** 14 of 14 in-scope stories are linked to passing tests through `@pytest.mark.story` tags. See [test_plan.md](docs/test_plan.md) and [test_results.md](docs/test_results.md).
- **Bugs found and fixed with regression tests:** the engine emitted $0.00 trades, and values that round to zero showed as "-0.0%".
- **Known issues** (6 logged, each with severity, user impact, steps to reproduce and a workaround): [known_issues.md](docs/product/known_issues.md).
- **Data quality:** I injected 21 defects into the synthetic feed (6 reconciliation breaks, 8 missing prices, 3 stale prices and 4 unmapped securities), and the checks found all of them: [exceptions.csv](data/quality/exceptions.csv).

## 6. Launch

- On every push, a GitHub Actions workflow re-runs the pipeline, runs the full test suite and deploys the site to GitHub Pages (`actions/upload-pages-artifact` + `actions/deploy-pages`). The workflow never commits.
- Launch materials: a task-based [user guide](docs/user_guide.md), [CHANGELOG / release notes](CHANGELOG.md) and the in-app help.

## 7. Success metrics

The baselines below are measured from the legacy-workflow data. Targets are for two quarters after launch.

| Metric | Baseline | Target |
|---|---:|---:|
| Drifted households with a completed proposal in 90 days | 19.0% | 60% |
| Median time from proposal start to client-ready proposal | 44 min | < 5 min |
| Proposal abandonment | 36% | < 15% |
| Sessions that see drift information | 15.3% | > 90% |
| Households outside the 5 pp band | 61% | < 25% |

Evidence already measured in the build:

- In the Playwright test, an advisor gets from the alert list to a downloaded proposal in **2 clicks**.
- Applying every generated proposal leaves **0 of 368** households outside the band (the largest residual drift is 1.6 pp).

These are modeled and automated measurements, not real post-launch data.

## Product artifacts

| Artifact | What it is |
|---|---|
| [backlog.xlsx](docs/product/backlog.xlsx) | All 15 user stories in an Excel Table with filters, a live RICE formula per row (`=Reach*Impact*Confidence/Effort`), a RANK priority, color-scale and data-bar formatting on RICE, and a Summary sheet built on COUNTIFS/SUMIFS by sprint and status |
| [sprint_review.pptx](docs/product/sprint_review.pptx) | 7-slide sprint review: goal, feedback and usage insights (charts), RICE top 5, demo screenshots of the drift alert and proposal, test results, known issues by owner team, next steps |
| [content_data_handoff.md](docs/product/content_data_handoff.md) | The 21 data-quality exceptions in 5 groups, each with impact, owner team, the handoff note for the Content/Data team and an expected fix SLA |
| [known_issues.md](docs/product/known_issues.md) | 6 known issues, each routed to an owner team: Product 1, Content/Data 2, Engineering 3 |

The three new files are generated from the processed data with `python -m wealth.artifacts`.

## Tech stack

Python 3.12, pandas, NumPy, scikit-learn (TF-IDF + NMF), matplotlib, openpyxl, python-pptx, Plotly.js, vanilla JavaScript, pytest, Playwright, GitHub Actions and GitHub Pages. No paid APIs, no LLM calls and no API keys.

## Run it locally (Windows PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m playwright install chromium
$env:PYTHONUTF8 = "1"; $env:PYTHONPATH = "src"
.venv\Scripts\python -m wealth.pipeline           # data -> quality -> analytics -> NLP -> usage -> docs -> site/
.venv\Scripts\python scripts\qa_report.py          # all tests + docs/test_results.md + traceability
.venv\Scripts\python -m http.server 8000 -d site   # open http://localhost:8000
```

Add `--no-data` to the pipeline command to reuse the committed data instead of regenerating it. On macOS or Linux, use `.venv/bin/python` and `export` the two environment variables.

## Repository map

```
src/wealth/      generate_data, data_quality, analytics, feedback (NLP), usage, backlog (stories/RICE/PRD), build_site, pipeline
web/             app source (index.html, css, js/app.js, js/content.js = glossary, help, tour)
data/            raw synthetic data, quality exceptions, feedback, usage events, processed metrics
docs/product/    feedback_insights, usage_insights, user_stories, PRD_drift_alerts, sprints, known_issues
docs/            test_plan, test_results, user_guide, img/
tests/           pytest suites; tests/ui = Playwright
```

## License

MIT, Copyright (c) 2026 Sinchana H M. See [LICENSE](LICENSE).
