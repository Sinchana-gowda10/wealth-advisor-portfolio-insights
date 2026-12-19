"""Data-quality checks run before any analytics are published.

Checks
  RECON_BREAK     positions do not sum to the custodian-reported account total
  MISSING_PRICE   a security has no price for a month-end
  STALE_PRICE     a non-cash security price unchanged for >= 3 consecutive month-ends at as-of
  UNMAPPED_SEC    a holding references a security not in the security master
Writes data/quality/exceptions.csv and data/quality/summary.json.
"""
from __future__ import annotations

import json

import pandas as pd

from .config import AS_OF, QUALITY, RAW

RECON_TOLERANCE = 1.00  # USD
STALE_MONTHS = 3


def reconciliation_breaks(holdings: pd.DataFrame, totals: pd.DataFrame, tol: float = RECON_TOLERANCE) -> pd.DataFrame:
    pos = holdings.groupby("account_id", as_index=False).market_value.sum()
    m = pos.merge(totals, on="account_id", how="outer").fillna({"market_value": 0.0, "reported_market_value": 0.0})
    m["difference"] = (m.reported_market_value - m.market_value).round(2)
    bad = m.loc[m.difference.abs() > tol]
    return pd.DataFrame({
        "check": "RECON_BREAK", "severity": "High", "entity_id": bad.account_id,
        "detail": [f"positions {p:,.2f} vs reported {r:,.2f} (diff {d:+,.2f})"
                   for p, r, d in zip(bad.market_value, bad.reported_market_value, bad.difference)],
    })


def missing_prices(prices: pd.DataFrame) -> pd.DataFrame:
    miss = prices.loc[prices.price.isna()]
    sev = ["High" if d == AS_OF else "Medium" for d in miss.date]
    return pd.DataFrame({"check": "MISSING_PRICE", "severity": sev, "entity_id": miss.security_id,
                         "detail": [f"no price for {d}" for d in miss.date]})


def stale_prices(prices: pd.DataFrame, securities: pd.DataFrame, months: int = STALE_MONTHS) -> pd.DataFrame:
    non_cash = set(securities.loc[securities.asset_class != "Cash", "security_id"])
    wide = prices.pivot(index="date", columns="security_id", values="price").sort_index()
    rows = []
    for sid in wide.columns:
        if sid not in non_cash:
            continue
        s = wide[sid].dropna()
        if len(s) < months:
            continue
        run = 1
        for a, b in zip(s.values[::-1][:-1], s.values[::-1][1:]):
            if a == b:
                run += 1
            else:
                break
        if run >= months and s.index[-1] == wide.index[-1]:
            rows.append({"check": "STALE_PRICE", "severity": "Medium", "entity_id": sid,
                         "detail": f"price {s.iloc[-1]:.4f} unchanged for {run} month-ends"})
    return pd.DataFrame(rows, columns=["check", "severity", "entity_id", "detail"])


def unmapped_securities(holdings: pd.DataFrame, securities: pd.DataFrame) -> pd.DataFrame:
    bad = holdings.loc[~holdings.security_id.isin(securities.security_id)]
    return pd.DataFrame({"check": "UNMAPPED_SEC", "severity": "High", "entity_id": bad.security_id,
                         "detail": [f"held in {a}, value {v:,.2f}; no asset class mapping"
                                    for a, v in zip(bad.account_id, bad.market_value)]})


def run_checks(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    parts = [reconciliation_breaks(tables["holdings"], tables["account_totals"]),
             missing_prices(tables["prices"]),
             stale_prices(tables["prices"], tables["securities"]),
             unmapped_securities(tables["holdings"], tables["securities"])]
    out = pd.concat([p for p in parts if len(p)], ignore_index=True)
    out.insert(0, "exception_id", [f"DQ{i + 1:03d}" for i in range(len(out))])
    return out


def load_raw() -> dict[str, pd.DataFrame]:
    return {n: pd.read_csv(RAW / f"{n}.csv") for n in
            ["holdings", "account_totals", "prices", "securities"]}


def main() -> pd.DataFrame:
    QUALITY.mkdir(parents=True, exist_ok=True)
    exc = run_checks(load_raw())
    exc.to_csv(QUALITY / "exceptions.csv", index=False, lineterminator="\n")
    summary = {"total": int(len(exc)), "by_check": exc.groupby("check").size().to_dict()}
    (QUALITY / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(summary, indent=2))
    return exc


if __name__ == "__main__":
    main()
