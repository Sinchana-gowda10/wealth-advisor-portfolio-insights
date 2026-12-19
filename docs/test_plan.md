# Test plan: Portfolio Insights v1.0.0

Product: Meridian Wealth Platform (fictional), Portfolio Insights web app and analytics engine.
Release under test: v1.0.0 (drift alerts and one-click rebalance proposal, plus in-app help).

## 1. Scope

In scope

- Synthetic data generation and data-quality checks (`src/wealth/generate_data.py`, `data_quality.py`).
- Analytics engine: AUM, allocation, drift, alerts, rebalancing trades, TWR, period returns, volatility, max drawdown, Sharpe, concentration, income yield (`analytics.py`).
- Feedback NLP pipeline and usage analytics (`feedback.py`, `usage.py`).
- Web app: book overview, household view, drift alerts, proposal (download and print), tooltips, glossary, Help Center, onboarding tour.
- Every in-scope user story in `product/user_stories.md` (US-01 to US-14).

Out of scope

- US-15 tax-aware rebalancing (deferred), order routing, authentication, real custodian feeds.
- Browsers other than Chromium; mobile layouts (smoke-checked by hand only).
- Performance and load testing beyond the 5-second budget asserted in the two-click test.

## 2. Approach

| Level | Tool | What it proves |
|---|---|---|
| Unit | pytest | Each calculation against a hand-computed example (worked numbers in test comments). |
| Data | pytest | Volumes, model targets sum to 100%, positions tie to account values, exceptions file equals the checks. |
| Pipeline | pytest | NLP recovers the generator's latent themes (purity >= 85%), saved JSON equals recomputation. |
| UI / end-to-end | pytest + Playwright (Chromium, headless) | Numbers on screen equal the processed data; workflows (alert -> proposal -> download/print), help features, tour. |
| Regression | pytest | Every bug found in testing gets a test before it is closed (zero-value trades, "-0.0%"). |

Test design techniques: equivalence classes and boundaries (drift exactly at the threshold, trades at the minimum size, empty book), state transitions (tour first visit / finished / restarted), and oracle comparison (UI values vs `data/processed/*.csv`).

Each test is tagged `@pytest.mark.story("US-xx")`; `scripts/qa_report.py` builds the traceability matrix below from those tags and the JUnit results.

## 3. Environments

| Environment | Details |
|---|---|
| Local | Windows 11, Python 3.12, venv, packages pinned in `requirements.txt`, Playwright Chromium headless. |
| CI | GitHub Actions `ubuntu-latest`, Python 3.12, same pins; runs the full suite before building and deploying to GitHub Pages. |
| Test data | Seeded synthetic data (seed 42), as of 2026-11-30. Deterministic: re-running the generator gives identical files. |

## 4. Entry and exit criteria

Entry

- Data pipeline runs end to end without error; `site/` builds.
- Stories have Given/When/Then acceptance criteria.

Exit

- 100% of automated tests pass locally and in CI.
- Every in-scope story has at least one passing automated test (traceability below).
- No open Critical or High defects; Medium/Low defects logged in `product/known_issues.md` with a workaround.
- The deployed Pages URL loads.

## 5. Risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Wrong trades sent to clients | Low | High | Hand-computed engine tests; cash-neutral and back-to-target assertions; UI test re-checks totals. |
| Bad prices give wrong drift | Medium | High | Data-quality checks and household banner (US-11); KI-01, KI-04. |
| UI numbers drift from engine numbers | Medium | Medium | UI tests compare screen values to processed CSVs. |
| Flaky browser tests | Medium | Low | Web-first assertions (`expect`), local HTTP server, no fixed sleeps in tests. |
| Corporate machine blocks native libraries | Observed | Medium | scikit-learn 1.10 DLLs were blocked by Application Control; pinned 1.6.1 (loads) and NMF `solver="mu"`. |

## 6. Defect management

Severity: Critical (wrong money movement, no workaround), High (wrong numbers shown), Medium (workflow impaired, workaround exists), Low (cosmetic). Each defect records steps to reproduce, user impact, workaround and status in `product/known_issues.md`.

## 7. Traceability matrix

<!-- TRACEABILITY:START -->
Coverage: **14 of 14** in-scope stories have at least one automated test; US-15 is deferred.

| Story | Title | Sprint | Tests | Result |
|---|---|---|---|---|
| US-01 | Drift alerts on the book overview | 1 | `test_analytics.py::test_drift_and_alert_threshold`<br>`test_feedback.py::test_committed_csv_is_reproducible`<br>`test_feedback.py::test_feedback_dataset_shape`<br>`test_feedback.py::test_largest_theme_is_drift_and_growing`<br>`test_feedback.py::test_nlp_recovers_latent_themes`<br>`test_app.py::test_alert_list_count_and_order`<br>`test_app.py::test_in_band_household_not_listed` | PASS (7) |
| US-02 | One-click rebalance proposal with suggested trades | 2 | `test_analytics.py::test_rebalance_empty_book`<br>`test_analytics.py::test_rebalance_is_cash_neutral_and_restores_target`<br>`test_analytics.py::test_rebalance_skips_small_trades_and_ignores_unclassified`<br>`test_analytics.py::test_rebalance_trades_hand_computed`<br>`test_feedback.py::test_proposal_theme_found`<br>`test_usage.py::test_funnel_on_tiny_log`<br>`test_usage.py::test_saved_metrics_match_recomputation`<br>`test_app.py::test_alert_to_client_ready_proposal_in_two_clicks`<br>`test_app.py::test_create_proposal_from_alert`<br>`test_app.py::test_proposal_from_household_page` | PASS (10) |
| US-03 | Client-ready proposal download and print | 2 | `test_app.py::test_alert_to_client_ready_proposal_in_two_clicks`<br>`test_app.py::test_print_button_and_print_layout`<br>`test_app.py::test_proposal_download` | PASS (3) |
| US-04 | Adjustable drift threshold | 1 | `test_analytics.py::test_alert_count_changes_with_threshold`<br>`test_app.py::test_threshold_change_updates_alerts` | PASS (3) |
| US-05 | Household allocation vs model | 1 | `test_analytics.py::test_allocation_keeps_unclassified_bucket`<br>`test_analytics.py::test_allocation_weights`<br>`test_data_quality.py::test_model_targets_sum_to_one`<br>`test_app.py::test_household_view_metrics_and_charts`<br>`test_app.py::test_unclassified_and_reconciliation_banners` | PASS (5) |
| US-06 | Performance vs benchmark | 1 | `test_analytics.py::test_cumulative_and_annualized`<br>`test_analytics.py::test_household_returns_aggregate_accounts`<br>`test_analytics.py::test_period_returns_ytd_1y_si`<br>`test_analytics.py::test_twr_neutralises_start_of_month_flow`<br>`test_analytics.py::test_twr_no_flows`<br>`test_analytics.py::test_twr_withdrawal_and_length_check`<br>`test_app.py::test_household_view_metrics_and_charts` | PASS (7) |
| US-07 | Risk metrics | 1 | `test_analytics.py::test_max_drawdown_hand_computed`<br>`test_analytics.py::test_sharpe_hand_computed`<br>`test_analytics.py::test_volatility_hand_computed`<br>`test_app.py::test_every_metric_has_a_tooltip`<br>`test_app.py::test_household_view_metrics_and_charts` | PASS (7) |
| US-08 | Concentration and top holdings | 2 | `test_analytics.py::test_concentration_aggregates_same_security_across_accounts`<br>`test_analytics.py::test_concentration_top10`<br>`test_app.py::test_top_holdings_concentration_and_yield` | PASS (3) |
| US-09 | Estimated income yield | 2 | `test_analytics.py::test_income_yield_weighted`<br>`test_app.py::test_top_holdings_concentration_and_yield` | PASS (2) |
| US-10 | Advisor book overview KPIs | 1 | `test_data_quality.py::test_dataset_volumes`<br>`test_usage.py::test_event_log_volume_and_schema`<br>`test_app.py::test_advisor_filter_scopes_the_book`<br>`test_app.py::test_household_search`<br>`test_app.py::test_overview_kpis_match_processed_data` | PASS (5) |
| US-11 | Data quality flags | 2 | `test_data_quality.py::test_exceptions_file_matches_injected_defects`<br>`test_data_quality.py::test_missing_price_severity`<br>`test_data_quality.py::test_positions_tie_to_latest_account_values`<br>`test_data_quality.py::test_reconciliation_break_detected_with_tolerance`<br>`test_data_quality.py::test_stale_price_requires_three_unchanged_month_ends`<br>`test_data_quality.py::test_unmapped_securities`<br>`test_app.py::test_unclassified_and_reconciliation_banners` | PASS (7) |
| US-12 | Metric tooltips and glossary | 2 | `test_feedback.py::test_help_theme_found`<br>`test_app.py::test_every_metric_has_a_tooltip`<br>`test_app.py::test_glossary_has_required_terms_and_search`<br>`test_app.py::test_tooltip_on_hover_and_keyboard` | PASS (6) |
| US-13 | First-visit onboarding tour | 2 | `test_app.py::test_onboarding_tour_runs_once`<br>`test_app.py::test_tour_skip_and_restart` | PASS (2) |
| US-14 | Help Center with how-to articles | 2 | `test_app.py::test_help_center_articles` | PASS (1) |
| US-15 | Tax-aware rebalancing (deferred) | Backlog | not in v1.0.0 scope | n/a |
<!-- TRACEABILITY:END -->
