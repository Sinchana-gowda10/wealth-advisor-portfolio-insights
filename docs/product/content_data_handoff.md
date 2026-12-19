# Content/Data handoff: data-quality exceptions

Source: `data/quality/exceptions.csv` (as of 2026-11-30). **21 exceptions** in 5 groups, all owned by the **Content/Data** team (security master, pricing and custodian data). Product tracks them; Engineering owns the app-side mitigations in `known_issues.md`.

SLA is the expected time to fix after handoff, in business days, set by severity and by whether current proposals are affected.

## Summary

| Group | Exceptions | Severity | Households affected | Of which alerting | Value at risk | Owner team | Fix SLA |
|---|---:|---|---:|---:|---:|---|---|
| Reconciliation breaks | 6 | High | 6 | 3 | $91,171.47 | Content/Data | 1 business day |
| Missing prices at the as-of date | 2 | High | 150 | 92 | $4,283,063.04 | Content/Data | 1 business day |
| Unmapped securities | 4 | High | 4 | 3 | $46,810.34 | Content/Data | 2 business days |
| Stale prices | 3 | Medium | 220 | 139 | $6,972,101.13 | Content/Data | 2 business days |
| Missing historical prices | 6 | Medium | 443 | 268 | $13,252,329.66 | Content/Data | 5 business days |
| **Total** | **21** | | | | | | |

Household counts are summed per exception; a household holding two affected securities is counted twice.

## Reconciliation breaks (6)

**Impact:** Positions do not add up to the custodian total, so drift and trades for the household may be wrong.

**Owner team:** Content/Data | **Expected fix SLA:** 1 business day

| ID | Entity | Detail | Households | Alerting | Value |
|---|---|---|---:|---:|---:|
| DQ001 | AC00406 | positions 30,343.89 vs reported 19,184.53 (diff -11,159.36) | 1 | 1 | $11,159.36 (break amount) |
| DQ002 | AC00878 | positions 154,098.55 vs reported 150,458.01 (diff -3,640.54) | 1 | 0 | $3,640.54 (break amount) |
| DQ003 | AC00978 | positions 208,167.32 vs reported 223,045.07 (diff +14,877.75) | 1 | 0 | $14,877.75 (break amount) |
| DQ004 | AC01030 | positions 265,716.89 vs reported 286,154.84 (diff +20,437.95) | 1 | 1 | $20,437.95 (break amount) |
| DQ005 | AC01062 | positions 1,494,849.25 vs reported 1,512,035.16 (diff +17,185.91) | 1 | 0 | $17,185.91 (break amount) |
| DQ006 | AC01455 | positions 122,384.82 vs reported 98,514.86 (diff -23,869.96) | 1 | 1 | $23,869.96 (break amount) |

**Handoff note (text for the Content/Data team):**

> Please reconcile AC00406 (DQ001), AC00878 (DQ002), AC00978 (DQ003), AC01030 (DQ004), AC01062 (DQ005), AC01455 (DQ006) against the custodian statement for 2026-11-30 and either correct the positions or confirm the custodian total. Until fixed, advisors are told to confirm with operations before trading.

## Missing prices at the as-of date (2)

**Impact:** The 2026-11-30 valuation uses the prior month-end price, so household values, drift and suggested trades may be off (KI-04).

**Owner team:** Content/Data | **Expected fix SLA:** 1 business day

| ID | Entity | Detail | Households | Alerting | Value |
|---|---|---|---:|---:|---:|
| DQ009 | SEC0093 | no price for 2026-11-30 | 73 | 42 | $1,875,978.66 (position value) |
| DQ012 | SEC0222 | no price for 2026-11-30 | 77 | 50 | $2,407,084.38 (position value) |

**Handoff note (text for the Content/Data team):**

> Please load the 2026-11-30 closing prices for SEC0093 (DQ009), SEC0222 (DQ012) from the pricing vendor and re-run the month-end valuation. Proposals for affected households should not be sent until the price is confirmed.

## Unmapped securities (4)

**Impact:** The position is shown as Unclassified and left out of drift and trades (KI-02).

**Owner team:** Content/Data | **Expected fix SLA:** 2 business days

| ID | Entity | Detail | Households | Alerting | Value |
|---|---|---|---:|---:|---:|
| DQ018 | SEC9001 | held in AC01391, value 21,084.86; no asset class mapping | 1 | 1 | $21,084.86 (position value) |
| DQ019 | SEC9002 | held in AC00998, value 9,149.54; no asset class mapping | 1 | 0 | $9,149.54 (position value) |
| DQ020 | SEC9003 | held in AC00324, value 11,946.24; no asset class mapping | 1 | 1 | $11,946.24 (position value) |
| DQ021 | SEC9004 | held in AC01490, value 4,629.70; no asset class mapping | 1 | 1 | $4,629.70 (position value) |

**Handoff note (text for the Content/Data team):**

> Please add SEC9001 (DQ018), SEC9002 (DQ019), SEC9003 (DQ020), SEC9004 (DQ021) to the security master with asset class, sector, region and income yield. They arrived as in-kind transfers in the 2026-11-30 custodian file.

## Stale prices (3)

**Impact:** The price has not moved for 4 month-ends, so the security's weight and the household drift may be misstated.

**Owner team:** Content/Data | **Expected fix SLA:** 2 business days

| ID | Entity | Detail | Households | Alerting | Value |
|---|---|---|---:|---:|---:|
| DQ015 | SEC0117 | price 256.0247 unchanged for 4 month-ends | 63 | 40 | $1,881,218.22 (position value) |
| DQ016 | SEC0184 | price 42.3898 unchanged for 4 month-ends | 82 | 52 | $3,031,773.67 (position value) |
| DQ017 | SEC0231 | price 76.8350 unchanged for 4 month-ends | 75 | 47 | $2,059,109.24 (position value) |

**Handoff note (text for the Content/Data team):**

> Please confirm whether SEC0117 (DQ015), SEC0184 (DQ016), SEC0231 (DQ017) are still priced by the vendor (suspended, delisted or feed mapping error) and supply current prices or a fair-value price.

## Missing historical prices (6)

**Impact:** Only history is affected (returns for that month); current values and trades are not (KI-01).

**Owner team:** Content/Data | **Expected fix SLA:** 5 business days

| ID | Entity | Detail | Households | Alerting | Value |
|---|---|---|---:|---:|---:|
| DQ007 | SEC0035 | no price for 2025-04-30 | 91 | 53 | $1,534,175.04 (position value) |
| DQ008 | SEC0066 | no price for 2025-03-31 | 65 | 41 | $1,985,011.59 (position value) |
| DQ010 | SEC0124 | no price for 2025-06-30 | 65 | 34 | $2,556,465.62 (position value) |
| DQ011 | SEC0132 | no price for 2024-10-31 | 62 | 40 | $1,477,719.62 (position value) |
| DQ013 | SEC0239 | no price for 2026-04-30 | 83 | 53 | $3,719,070.01 (position value) |
| DQ014 | SEC0249 | no price for 2025-04-30 | 77 | 47 | $1,979,887.78 (position value) |

**Handoff note (text for the Content/Data team):**

> Please backfill the missing month-end prices for SEC0035 (DQ007), SEC0066 (DQ008), SEC0124 (DQ010), SEC0132 (DQ011), SEC0239 (DQ013), SEC0249 (DQ014) so that historical returns are complete. No impact on current proposals.
