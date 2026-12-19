# Known issues (v1.0.0)

All issues below were observed while building and testing v1.0.0 against the synthetic dataset (as of 2026-11-30). Counts come from `data/processed/` and `data/quality/exceptions.csv`.

Severity: Critical (wrong money movement, no workaround) / High (wrong numbers shown) / Medium (workflow impaired, workaround exists) / Low (cosmetic).

Owner team: **Product** (requirements and prioritisation), **Content/Data** (security master, pricing and custodian data; see `content_data_handoff.md`), **Engineering** (app and analytics engine).

| ID | Title | Severity | Owner team | Status |
|---|---|---|---|---|
| KI-01 | Data-quality banner also lists historical price gaps | Low | Engineering | Open |
| KI-02 | Unclassified positions are left out of drift and trades | Medium | Content/Data | Open (by design for v1) |
| KI-03 | Proposals contain many small pro-rata trades | Medium | Engineering | Open |
| KI-04 | Missing as-of price is valued at the prior month-end price | Medium | Content/Data | Open |
| KI-05 | Proposals are not tax-aware | Medium | Product | Open (US-15 backlog) |
| KI-06 | Values that round to zero shown as "-0.0%" | Low | Engineering | Fixed in v1.0.0 |

Routing summary: Product 1 (KI-05), Content/Data 2 (KI-02, KI-04), Engineering 3 (KI-01, KI-03, KI-06).

## KI-01 Data-quality banner also lists historical price gaps

- **Owner team:** Engineering - filter the banner to as-of exceptions; Product signs off the banner copy.
- **User impact:** 429 of 600 households show a data-quality banner. For 144 of them the only reason is a price gap in an earlier month (for example HH0001: gaps on 2024-10-31 and 2025-06-30) that does not affect today's valuation or the proposal. Too many banners teach advisors to ignore them.
- **Steps to reproduce:** open `#/household/HH0001`; the banner lists two "Missing Price" items dated 2025-06-30 and 2024-10-31.
- **Workaround:** read the date in each line. A missing price dated before the as-of date (2026-11-30) only affects history; current allocation, drift and trades are unaffected.
- **Fix proposal:** show only as-of exceptions in the banner; move history to a "Data notes" link.

## KI-02 Unclassified positions are left out of drift and trades

- **Owner team:** Content/Data - map SEC9001-SEC9004 in the security master (handoff items DQ018-DQ021).
- **User impact:** 4 households (HH0118, HH0398, HH0556, HH0596) hold securities SEC9001-SEC9004, which are missing from the security master. Their $46,810.34 is shown as "Unclassified", excluded from drift and never traded, so the proposal rebalances only the mapped part of the household.
- **Steps to reproduce:** open `#/household/HH0556`; the banner says "Unclassified holdings worth ... are excluded"; open its proposal and note no trade for the unmapped security.
- **Workaround:** ask operations to map the security (exceptions DQ018-DQ021), then regenerate. Until then, adjust the proposal by hand if the unmapped value is material.
- **Status:** by design for v1 (safer than guessing an asset class).

## KI-03 Proposals contain many small pro-rata trades

- **Owner team:** Engineering - change the trade allocation algorithm; Product to define the target trade count.
- **User impact:** sells and buys are spread across every position in an asset class and every account, giving a median of 30 trades per drifted household (max 95); 34% of suggested trades are under $1,000. Clients find long trade lists hard to read and trading costs rise.
- **Steps to reproduce:** open `#/alerts`, click **Create proposal** on any household with several accounts; count the trade rows.
- **Workaround:** use the asset-class totals in the "Current vs target" table and consolidate trades in the order-management system; trades under $250 are already removed.
- **Fix proposal:** trade the largest positions first and stop once the class is inside the band (fewer, larger trades).

## KI-04 Missing as-of price is valued at the prior month-end price

- **Owner team:** Content/Data - deliver the 2026-11-30 prices for SEC0093 and SEC0222 (handoff items DQ009, DQ012); Engineering to add the download block.
- **User impact:** SEC0093 and SEC0222 have no price on 2026-11-30. 142 households hold them ($4.28M). Their value uses the October price. The stale-price check does not also flag them because it needs a current price to compare.
- **Steps to reproduce:** `data/quality/exceptions.csv` rows DQ009 and DQ012 (severity High); open any household holding SEC0093 and see "Missing Price ... 2026-11-30" in the banner.
- **Workaround:** confirm the price with the custodian before sending a proposal for these households.
- **Fix proposal:** block proposal download when an as-of price is missing, or require an override.

## KI-05 Proposals are not tax-aware

- **Owner team:** Product - write requirements for US-15 and secure cost-basis data before Engineering estimates.
- **User impact:** in drifted households, 1,172 of 2,536 suggested sells ($26.5M) fall in taxable accounts, across 274 households, even where a retirement account in the same household could absorb the sell without tax.
- **Steps to reproduce:** open a proposal for a household with both account types; sells appear in the taxable account.
- **Workaround:** the proposal says it is pre-tax and needs advisor review; move sells to the retirement account by hand before trading.
- **Status:** US-15 in backlog (needs cost-basis data).

## KI-06 Values that round to zero shown as "-0.0%" (fixed)

- **Owner team:** Engineering - fixed; regression test in place.
- **User impact:** cosmetic; the household performance table showed "-0.0%" differences (for example since-inception difference on HH0001), which looks like a loss.
- **Steps to reproduce (v1.0.0-rc):** open `#/household/HH0001`, Performance table, Difference column.
- **Fix:** formatting now treats values that round to zero as zero; regression test `test_no_negative_zero_percentages`.
- **Workaround:** not needed.
