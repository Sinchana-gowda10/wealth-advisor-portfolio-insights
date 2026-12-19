# Project report v1.1.0: cross-team handoffs and product artifacts

Every number below was measured on 2026-12-19 from this repository, the test runs or the GitHub API. All data is synthetic, and Meridian Wealth Platform is fictional.

## Delivery

| Item | Result |
|---|---|
| Release | https://github.com/Sinchana-gowda10/wealth-advisor-portfolio-insights/releases/tag/v1.1.0 (tag v1.1.0). Assets attached: `backlog.xlsx` and `sprint_review.pptx` |
| Commits for v1.1.0 | 3: (1) owner routing + Content/Data handoff, (2) Excel backlog + sprint review deck + tests, (3) README, CHANGELOG and this report |
| CI | Run 50471460585 on commit 13d1528: **success** (test-and-build and deploy). Linux: 78 passed |
| Tests | **78 passed, 0 failed** locally (53 pytest including 10 new artifact tests, 25 Playwright). Traceability remains 14 of 14 in-scope stories |
| Contributors API | `[{"login":"Sinchana-gowda10","contributions":14}]`. The only contributor is Sinchana-gowda10. The count lags the 17 commits on main at that time, because GitHub caches contributor statistics |
| Attribution check | All commits are authored and committed by `Sinchana H M <sinchanagowda2016@gmail.com>`. Commit messages contain no AI-tool attribution lines. The xlsx and pptx internal XML has no matches for AI-tool names |
| Secret scan | 0 real secrets in tracked files, staged changes or history. The only pattern hits are the v1.0.0 REPORT.md sentence that names the scan patterns |
| Workbook/deck metadata | backlog.xlsx: creator and lastModifiedBy "Sinchana H M". sprint_review.pptx: author and last_modified_by "Sinchana H M" |

## 1. Issues routed per team (`docs/product/known_issues.md`)

| Owner team | Issues |
|---|---|
| Product | 1: KI-05 tax-aware proposals (US-15) |
| Content/Data | 2: KI-02 unmapped securities, KI-04 missing as-of prices |
| Engineering | 3: KI-01 banner noise, KI-03 many small trades, KI-06 "-0.0%" (fixed) |

Every issue also records the next action for its owner team.

## 2. Content/Data handoff (`docs/product/content_data_handoff.md`)

The handoff contains 21 items (all data-quality exceptions) in 5 groups, all owned by Content/Data. Each group has an impact statement, a handoff note and an expected fix SLA.

| Group | Items | Households affected* | Of which alerting* | Value at risk | Fix SLA |
|---|---:|---:|---:|---:|---|
| Reconciliation breaks | 6 | 6 | 3 | $91,171.47 (break amounts) | 1 business day |
| Missing prices at as-of date | 2 | 150 | 92 | $4,283,063.04 | 1 business day |
| Unmapped securities | 4 | 4 | 3 | $46,810.34 | 2 business days |
| Stale prices | 3 | 220 | 139 | $6,972,101.13 | 2 business days |
| Missing historical prices | 6 | 443 | 268 | $13,252,329.66 | 5 business days |

\*Summed per exception, so a household affected by two exceptions counts twice. The handoff notes are written as text for the Content/Data team; nothing was sent to a real team.

## 3. Excel backlog (`docs/product/backlog.xlsx`, openpyxl 3.1.5)

**Backlog sheet.** The Excel Table `UserStories` (A1:N16, TableStyleMedium2, header filters) holds 15 rows, one per user story. Its 14 columns are ID, title, story, acceptance criteria, Reach, Impact, Confidence, Effort, RICE, Priority, Points, Sprint, Status and Reach source.

**Formulas (52 in total).**
- 15 RICE formulas, one per row: `=E{r}*F{r}*G{r}/H{r}`.
- 15 priority formulas: `=RANK(I{r},$I$2:$I$16,0)`.
- 22 on the Summary sheet:
  - 10 COUNTIFS (Done / Not started / total by Sprint 1, Sprint 2 and Backlog, plus RICE >= 10).
  - 3 SUMIFS (story points by sprint).
  - 3 IFERROR(AVERAGEIFS) (average RICE by sprint).
  - 4 SUM, 1 AVERAGE, and 1 INDEX/MATCH (top story by RICE).

**Conditional formatting.** RICE (I2:I16) has a 3-color scale and a data bar.

**Expected results, computed from the same data in Python:**

| Group | Done | Not started | Story points |
|---|---:|---:|---:|
| Sprint 1 | 6 | 0 | 29 |
| Sprint 2 | 8 | 0 | 33 |
| Backlog | 0 | 1 | 13 |

9 stories have RICE >= 10.

The workbook is set to recalculate fully on open. I could not open it in Excel because Excel is not installed on this machine. The tests check the formula text and inputs with openpyxl, and confirm that the inputs reproduce every RICE score.

## 4. Sprint review deck (`docs/product/sprint_review.pptx`, python-pptx 1.0.2)

The deck has **7 slides**:

1. Goal
2. Feedback and usage insights (2 charts)
3. RICE top 5 (table)
4. Demo screenshots of the drift alert list and the proposal
5. Test results (table)
6. Known issues with owner teams (table)
7. Next steps

Tests check the slide count, titles, pictures, tables, metadata, and that every shape sits inside the slide. I could not check the rendering visually because PowerPoint and LibreOffice are not installed here.

## 5. Documentation

- README has a new "Product artifacts" section linking backlog.xlsx, sprint_review.pptx, content_data_handoff.md and known_issues.md.
- CHANGELOG has a [1.1.0] entry.

## Facts for resume

1. Routed 6 known issues to owner teams (Product 1, Content/Data 2, Engineering 3), each with severity, workaround and next action.
2. Wrote a Content/Data handoff for 21 data-quality exceptions in 5 groups, with quantified impact (up to $13.3M of positions per group), handoff notes and fix SLAs of 1 to 5 business days.
3. Built an Excel RICE backlog of 15 user stories with 52 live formulas (RICE, RANK, COUNTIFS/SUMIFS summary) and conditional formatting, generated from analysed product data with openpyxl.
4. Produced a 7-slide sprint review deck (python-pptx) covering insights, RICE priorities, a demo, 78 passing automated tests and known issues.
