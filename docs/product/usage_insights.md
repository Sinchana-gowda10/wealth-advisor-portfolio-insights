# Product usage insights

Source: `data/usage/usage_events.csv`, 21,094 events, 3,516 sessions, 30 advisors, 2026-06-01 to 2026-11-30. This is the legacy workflow before drift alerts: advisors find drift via a separate drift report page and build proposals manually. Synthetic data, fictional platform.

## Engagement

- Weekly active advisors average **28.4** of 30 (full weeks only); 4.51 sessions per advisor per week.
- 30 advisors were active in the last 30 days.

![Weekly active advisors](../img/usage_wau.png)

## Feature adoption (last 30 days, % of active advisors)

| Feature | Advisors using | Share of all sessions (Jun-Nov) |
|---|---:|---:|
| view_book_overview | 100% | 93.7% |
| search_household | 100% | 33.4% |
| view_household | 100% | 74.2% |
| view_performance | 100% | 49.5% |
| view_drift_report | 83% | 15.3% |
| proposal_started | 83% | 13.7% |
| proposal_completed | 70% | 8.8% |
| proposal_exported | 70% | 7.1% |
| view_help | 57% | 4.1% |

![Adoption](../img/usage_adoption.png)

## Funnel: session to exported proposal

A session counts at a step if it contains that event; a few proposals start from the household page without the drift report.

| Step | Sessions | % of sessions | Conversion from previous step |
|---|---:|---:|---:|
| session_start | 3,516 | 100.0% | - |
| view_book_overview | 3,294 | 93.7% | 93.7% |
| view_household | 2,610 | 74.2% | 79.2% |
| view_drift_report | 539 | 15.3% | 20.6% |
| proposal_started | 482 | 13.7% | 89.4% |
| proposal_completed | 310 | 8.8% | 64.3% |
| proposal_exported | 251 | 7.1% | 81.0% |

![Funnel](../img/usage_funnel.png)

## Time to proposal

- 524 proposals started, 335 completed: **36% abandoned**.
- Completed proposals took a median **44 minutes** (p75 59, p90 77).

![Time to proposal](../img/usage_time_to_proposal.png)

## Key drop-offs

1. **Household view to drift report: 20.6%.** Only 15.3% of sessions ever reach drift; 2 advisors never opened the drift report in six months.
2. **Proposal started to completed: 64.3%.** 36% of proposals are abandoned, and the ones that finish take a median 44 minutes.
3. **Coverage gap.** 368 households are outside their model band today (5 pp threshold), but only 70 of them (19.0%) received a completed proposal in the last 90 days.

## So what

Drift is found too rarely (it lives on a page few advisors open) and acted on too slowly (manual proposals). Moving drift onto the book overview as alerts and generating the proposal in one click attacks both drop-offs. These numbers are the baselines for the success metrics in `PRD_drift_alerts.md`.
