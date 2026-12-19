# Advisor feedback synthesis

Source: `data/feedback/advisor_feedback.csv`, 250 items dated 2026-01-02 to 2026-11-28 (In-app survey: 114, Support ticket: 102, Advisor interview: 34). Synthetic data, fictional platform.

## Method

- Text cleaned and vectorised with TF-IDF (unigrams + bigrams, English stop words, min_df=3).
- Non-negative matrix factorisation (NMF, 12 topics, fixed seed); each item is assigned to its highest-weight topic.
- Topics are named from their top terms with a keyword rule table (`THEME_LABELS` in `src/wealth/feedback.py`); topics that receive the same name are merged, giving 7 themes.
- Validation: against the latent theme used by the synthetic generator (not stored in the CSV), 93.6% of items land in the matching theme (purity).
- Sentiment comes from the support/survey tag on each item. A local word-list scorer agrees with the tag on 66% of polar (non-neutral) items, used as a sanity check only.

## Themes

| # | Theme | Items | Share | Negative | Positive | Advisors | Per month Jan-Jun | Per month Jul-Nov | Top terms |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | Drift and rebalancing visibility | 70 | 28% | 74% | 4% | 27 | 5.3 | 7.6 | households, model, review, drifted, drift |
| 2 | Slow, manual proposal creation | 43 | 17% | 60% | 2% | 23 | 4.3 | 3.4 | proposal, client, trades, spreadsheet, proposal requires |
| 3 | Help, definitions and onboarding | 33 | 13% | 30% | 9% | 21 | 3.2 | 2.8 | help, help explain, definitions, hover definitions, numbers clients |
| 4 | Navigation, search and speed | 30 | 12% | 50% | 20% | 19 | 3.5 | 1.8 | page, household, loads slowly, page loads, loads |
| 5 | Data accuracy (prices, reconciliation) | 28 | 11% | 79% | 0% | 17 | 2.7 | 2.4 | stale, look, prices, value, change months |
| 6 | Performance vs benchmark clarity | 24 | 10% | 50% | 17% | 18 | 2.3 | 2.0 | benchmark, return, performance, returns inception, versus |
| 7 | Positive: dashboard and overview | 22 | 9% | 5% | 77% | 16 | 2.0 | 2.0 | clean, dashboard, charts, clients, love |

![Themes](../img/feedback_themes.png)

![Trend](../img/feedback_trend.png)

## Example quotes

**Drift and rebalancing visibility** (70 items, 74% negative)

> I want to sort my households by how far they drifted from the target allocation.

> Allocation drift is invisible on the book view; I only catch it when a client calls.

> Please flag households that are outside their model band so I can rebalance before the review meeting.

**Slow, manual proposal creation** (43 items, 60% negative)

> Creating a client proposal requires too many steps; I abandon it and do it in a spreadsheet.

> It takes too long to go from spotting an issue to a client-ready proposal with suggested trades. The proposal workflow times out and I lose the trades I entered.

> Our compliance team wants proposals in a standard format but every advisor builds their own spreadsheet. Creating a client proposal requires too many steps; I abandon it and do it in a spreadsheet.

**Help, definitions and onboarding** (33 items, 30% negative)

> Hover definitions on each metric would help me explain numbers to clients. I could not find any documentation on how the drift threshold is defined.

> I could not find any documentation on how the drift threshold is defined. Hover definitions on each metric would help me explain numbers to clients.

> Hover definitions on each metric would help me explain numbers to clients. Please add help articles explaining how to read the allocation and model comparison.

**Navigation, search and speed** (30 items, 50% negative)

> The household page loads slowly and search does not find clients by last name. Too many clicks to get from the book overview to a single household.

> Too many clicks to get from the book overview to a single household. The household page loads slowly and search does not find clients by last name.

> The page loads slowly every morning when I open my book of business. The household page loads slowly and search does not find clients by last name.

**Data accuracy (prices, reconciliation)** (28 items, 79% negative)

> Prices for some funds look stale; the value did not change for 4 months. Stale pricing on a bond fund made the household look underweight fixed income.

> Prices for some funds look stale; the value did not change for 4 months.

> Prices for some funds look stale; the value did not change for 2 months.

**Performance vs benchmark clarity** (24 items, 50% negative)

> Performance page shows returns but not since inception versus the benchmark. Clients ask why their return differs from the benchmark and I cannot explain the time-weighted return.

> Clients ask why their return differs from the benchmark and I cannot explain the time-weighted return. Performance page shows returns but not since inception versus the benchmark.

> Is the performance number time-weighted or money-weighted? The screen does not say. Performance page shows returns but not since inception versus the benchmark.

**Positive: dashboard and overview** (22 items, 5% negative)

> The household dashboard is great and clients like the clean charts. Nice clean dashboard, my clients love seeing the charts during meetings.

> Nice clean dashboard, my clients love seeing the charts during meetings.

> The household dashboard is great and clients like the clean charts.

## So what

1. **Drift and rebalancing visibility** is the largest theme (70 items, 28% of all feedback, 74% negative) and it is growing: 5.3 items per month in Jan-Jun vs 7.6 in Jul-Nov. 27 of 30 advisors raised it.
2. **Slow, manual proposal creation** (43 items, 60% negative) is the second half of the same job: once drift is spotted, building the client proposal is manual. Together these two themes cover 45% of feedback and point to one feature: drift alerts with a one-click rebalance proposal (see `PRD_drift_alerts.md`).
3. **Help, definitions and onboarding** (33 items) is cheap to address and supports adoption: metric tooltips, a glossary, a first-visit tour and a help center ship with the feature.
