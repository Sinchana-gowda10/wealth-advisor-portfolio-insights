# Changelog

All notable changes to Portfolio Insights (Meridian Wealth Platform, fictional). Format based on Keep a Changelog; versions follow Semantic Versioning.

## [1.0.0] - 2026-12-19

### Release notes

Portfolio Insights v1.0.0 brings drift monitoring onto the screen advisors already use and turns a drift alert into a client-ready rebalance proposal in two clicks. Before this release, only 15.3% of sessions reached the separate drift report, 36% of proposals were abandoned, and completed proposals took a median 44 minutes of manual work.

### Added

- **Drift alerts** on the book overview and a dedicated alert list, sorted by largest drift, filtered by advisor (US-01).
- **Adjustable drift threshold** in percentage points, remembered per browser (US-04).
- **One-click rebalance proposal**: suggested buy/sell trades by account and security that return every asset class to its model target. Buys equal sells, and trades under $250 are skipped (US-02).
- **Client-ready output**: download as a standalone HTML file, or print / Save as PDF with a clean print layout (US-03).
- **Household view**: allocation vs model, drift by asset class, growth of $100 vs the 60/40 benchmark, TWR for 1M / YTD / 1Y / since inception, volatility, max drawdown, Sharpe ratio, top-10 holdings and concentration, estimated income yield, accounts (US-05 to US-09).
- **Book overview**: AUM, households, accounts, alerts, AUM by model, drift distribution, household search (US-10).
- **Data-quality warnings** for missing or stale prices, unmapped securities and reconciliation breaks (US-11).
- **In-app help**: "?" tooltips on every metric (21 terms), a 26-term searchable glossary, a Help Center with 7 how-to articles, and a 5-step first-visit tour (US-12 to US-14).
- Analytics engine, data-quality checks, feedback NLP and usage analytics in Python, with 43 pytest tests and 25 Playwright UI tests.
- GitHub Actions workflow that tests, builds and deploys the site to GitHub Pages.

### Fixed (found in testing)

- Rebalancing engine no longer emits $0.00 trades for asset classes already on target.
- Values that round to zero no longer display as "-0.0%" (KI-06).

### Known issues

See `docs/product/known_issues.md`: historical price gaps in the data-quality banner (KI-01), unclassified positions excluded from rebalancing (KI-02), many small pro-rata trades (KI-03), missing as-of prices valued at the prior price (KI-04), and proposals that are not tax-aware (KI-05). Each has a workaround.
