# Portfolio Insights user guide (for advisors)

Portfolio Insights shows your book of business, flags households that have drifted from their model portfolio, and builds a client-ready rebalance proposal in one click. Meridian Wealth Platform is fictional and all data is synthetic.

Open the app: https://sinchana-gowda10.github.io/wealth-advisor-portfolio-insights/

## Before you start

- **Data date.** All values use month-end prices. The date is in the yellow strip under the menu (2026-11-30).
- **First visit.** A 5-step tour starts automatically. Click **Next** to follow it or **Skip tour** to close it. Restart it any time from **Help Center > Restart tour**.
- **Definitions.** Hover over or tab to any **?** to see a plain-English definition. The **Glossary** lists every term.

## Task 1: See your book at a glance

1. Choose your name in the **Advisor** menu (top right). Pick **All advisors** for the whole firm.
2. The tiles show **AUM**, **Households**, **Accounts**, **Households with drift alerts** and the **median 1Y return** against the benchmark.
3. **AUM by model portfolio** shows how your assets split across Conservative, Balanced and Growth.
4. **Households by largest drift** shows how far households sit from their model; the dashed line is your threshold.
5. Use **Search household or ID** in the Households table to jump to a client.

## Task 2: Find households that need rebalancing

1. Click **Drift alerts** in the menu. The red badge shows how many households are alerting.
2. The list is sorted by **largest drift** first. Pills show each asset class outside the band: red = overweight, blue = underweight.
3. To use a different band, type a new value in **Threshold (pp)** (for example 10) and press Enter or Tab. The list and count update at once. A drift exactly equal to the threshold is not an alert. Your threshold is remembered in this browser.

## Task 3: Review a household

1. Click a household name (from the overview, the alert list or search).
2. Check the status at the top: **Drift alert** (with the classes outside the band) or **Within band**.
3. If a yellow **Data-quality warning** appears, read it before acting (see Task 6).
4. Read the page from top to bottom:
   - **Tiles:** AUM, 1Y return (time-weighted), volatility, max drawdown, Sharpe ratio, top-10 concentration and estimated income yield, each with the benchmark where it applies.
   - **Allocation vs model:** current weights (blue) next to model targets (orange).
   - **Drift by asset class:** colored bars are outside the band, gray bars are inside; dashed lines mark the threshold.
   - **Growth of $100 vs benchmark** and the **Performance** table (1M, YTD, 1Y, since inception).
   - **Top 10 holdings** and **Accounts**.

## Task 4: Create a rebalance proposal

1. Click **Create proposal** in the alert list, or **Create rebalance proposal** on the household page.
2. Check **Current vs target allocation**. The **After trades** column shows where the household lands.
3. Review **Suggested trades**, grouped by account. Buys equal sells, so no new cash is needed. Trades under $250 are left out.
4. Check the totals line (buys, sells, number of trades).

## Task 5: Share the proposal with your client

- **Download proposal (HTML):** saves `proposal_<household>_<date>.html`, which opens in any browser and can be emailed or archived.
- **Print / Save as PDF:** opens the print dialog with menus hidden. Choose **Save as PDF** as the printer to create a PDF.

The proposal is a recommendation for your review, not an order. It is pre-tax: check sells in taxable accounts before trading (known issue KI-05).

## Task 6: Handle data-quality warnings

| Warning | What it means | What to do |
|---|---|---|
| Missing price (as-of date) | No price on the latest month-end; the previous price is used | Confirm the price with the custodian before sending a proposal |
| Missing price (earlier date) | A gap in history only | No action for today's numbers (KI-01) |
| Stale price | Price unchanged for 3 or more month-ends | Check with operations; drift may be off for that security |
| Unmapped security / Unclassified | Security has no asset class; it is left out of drift and trades | Ask operations to map it; adjust the proposal by hand if material |
| Reconciliation break | Positions do not add up to the custodian's account total | Confirm with operations before trading |

## Troubleshooting

| Problem | Fix |
|---|---|
| A household I expect is missing from Drift alerts | Check the **Advisor** menu and the **Threshold**. |
| The tour keeps showing | Your browser may block local storage; click **Skip tour**. |
| The download does nothing | Allow downloads for the site in your browser settings. |
| Numbers look out of date | All values are month-end; see the date under the menu. |

More help: **Help Center** in the app (7 how-to articles) and the **Glossary** (26 terms).
