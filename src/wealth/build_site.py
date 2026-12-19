"""Build the static site: copy web/ to site/, vendor Plotly, and write site/data/app_data.js.

The data file sets window.APP_DATA so the app also works from file:// (no fetch needed).
"""
from __future__ import annotations

import json
import os
import shutil

import pandas as pd
import plotly

from . import analytics
from .config import (AS_OF, BENCHMARK_NAME, DRIFT_THRESHOLD, MIN_TRADE, MODELS, PROCESSED, QUALITY, RAW,
                     RISK_FREE_ANNUAL, SITE, WEB)


def _r(x, n=6):
    return None if x is None or pd.isna(x) else round(float(x), n)


def household_dq(t: dict, exc: pd.DataFrame) -> dict[str, list[str]]:
    pos = t["holdings"].merge(t["accounts"], on="account_id")
    out: dict[str, list[str]] = {}
    for e in exc.itertuples():
        if e.check == "RECON_BREAK":
            hh = pos.loc[pos.account_id == e.entity_id, "household_id"].unique()
            msg = f"Account {e.entity_id}: {e.detail}"
        else:
            hh = pos.loc[pos.security_id == e.entity_id, "household_id"].unique()
            msg = f"{e.check.replace('_', ' ').title()} - {e.entity_id}: {e.detail}"
        for h in hh:
            out.setdefault(h, []).append(msg)
    return out


def payload(res: dict, t: dict) -> dict:
    hh = res["households"]
    pos = res["positions"]
    exc = pd.read_csv(QUALITY / "exceptions.csv")
    dq = household_dq(t, exc)
    dates = sorted(res["household_returns"].date.unique())
    acc_val = pos.groupby(["household_id", "account_id", "account_type", "registration"], as_index=False).market_value.sum()
    trades = res["trades"].merge(t["securities"][["security_id", "name"]], on="security_id", how="left")
    tr_by = {h: g for h, g in trades.groupby("household_id")}
    houses = []
    for h in hh.itertuples():
        p = pos.loc[pos.household_id == h.household_id]
        top = (p.groupby(["security_id", "name", "asset_class"], as_index=False).market_value.sum()
               .sort_values("market_value", ascending=False).head(10))
        g = tr_by.get(h.household_id)
        houses.append({
            "id": h.household_id, "name": h.household_name, "advisor_id": h.advisor_id, "model": h.model,
            "aum": round(h.aum, 2),
            "accounts": [{"id": a.account_id, "type": a.account_type, "registration": a.registration, "value": round(a.market_value, 2)}
                         for a in acc_val.loc[acc_val.household_id == h.household_id].itertuples()],
            "allocation": {k: _r(v) for k, v in h.allocation.items()},
            "target": h.target, "drift": {k: _r(v) for k, v in h.drift.items()},
            "max_drift": _r(h.max_abs_drift), "returns": {k: _r(v) for k, v in h.returns.items()},
            "monthly": [_r(x, 5) for x in h.monthly_returns],
            "volatility": _r(h.volatility), "max_drawdown": _r(h.max_drawdown), "sharpe": _r(h.sharpe, 3),
            "top10": [{"id": r.security_id, "name": r.name, "asset_class": r.asset_class, "value": round(r.market_value, 2),
                       "weight": _r(r.market_value / h.aum)} for r in top.itertuples()],
            "top10_share": _r(h.top10_concentration), "income_yield": _r(h.income_yield),
            "unclassified": round(h.unclassified_value, 2), "dq": dq.get(h.household_id, []),
            "trades": [] if g is None else [[r.account_id, r.security_id, r.name, r.asset_class, r.action, r.amount, r.quantity, r.price]
                                            for r in g.itertuples()],
        })
    b = res["benchmark"]
    summary = json.loads((PROCESSED / "portfolio_summary.json").read_text(encoding="utf-8"))
    return {
        "meta": {"as_of": AS_OF, "default_threshold": DRIFT_THRESHOLD, "min_trade": MIN_TRADE,
                 "risk_free": RISK_FREE_ANNUAL, "benchmark_name": BENCHMARK_NAME, "models": MODELS,
                 "dates": [pd.Timestamp(d).strftime("%Y-%m-%d") for d in dates], "summary": summary},
        "advisors": [{"id": a.advisor_id, "name": a.advisor_name, "channel": a.channel, "office": a.office}
                     for a in res["advisors"].itertuples()],
        "benchmark": {"monthly": [_r(x, 5) for x in b.values], "returns": {k: _r(v) for k, v in analytics.period_returns(b).items()},
                      "volatility": _r(analytics.volatility(b)), "max_drawdown": _r(analytics.max_drawdown(b)),
                      "sharpe": _r(analytics.sharpe_ratio(b), 3)},
        "households": houses,
    }


def main(res: dict | None = None) -> None:
    t = analytics.load(RAW)
    if res is None:
        res = analytics.compute_all(t)
    if SITE.exists():
        shutil.rmtree(SITE)
    shutil.copytree(WEB, SITE)
    (SITE / "vendor").mkdir(exist_ok=True)
    shutil.copy(os.path.join(os.path.dirname(plotly.__file__), "package_data", "plotly.min.js"), SITE / "vendor" / "plotly.min.js")
    (SITE / "data").mkdir(exist_ok=True)
    data = payload(res, t)
    js = "window.APP_DATA = " + json.dumps(data, separators=(",", ":")) + ";\n"
    (SITE / "data" / "app_data.js").write_text(js, encoding="utf-8", newline="\n")
    (SITE / ".nojekyll").write_text("", encoding="utf-8")
    print(f"site built: {len(data['households'])} households, app_data.js {len(js) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
