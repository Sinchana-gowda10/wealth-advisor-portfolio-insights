"""End-to-end pipeline: data -> quality -> analytics -> feedback -> usage -> docs -> site.

Usage:  python -m wealth.pipeline            (everything, regenerates synthetic data)
        python -m wealth.pipeline --no-data  (reuse committed data/raw)
"""
from __future__ import annotations

import json
import sys

import pandas as pd

from . import analytics, data_quality, feedback, generate_data, usage
from .config import AS_OF, DRIFT_THRESHOLD, PROCESSED, RAW


def write_analytics() -> dict:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    t = analytics.load(RAW)
    res = analytics.compute_all(t)
    hh = res["households"]
    flat = pd.DataFrame({
        "household_id": hh.household_id, "advisor_id": hh.advisor_id, "model": hh.model,
        "aum": hh.aum.round(2), "accounts": hh.accounts,
        **{f"weight_{k.lower().replace(' ', '_')}": hh.allocation.map(lambda a, k=k: round(a.get(k, 0.0), 6)) for k in ["Equity", "Fixed Income", "Alternatives", "Cash", "Unclassified"]},
        **{f"drift_{k.lower().replace(' ', '_')}": hh.drift.map(lambda d, k=k: round(d[k], 6)) for k in ["Equity", "Fixed Income", "Alternatives", "Cash"]},
        "max_abs_drift": hh.max_abs_drift.round(6), "alert_count": hh.alerts.str.len(),
        "alert_classes": hh.alerts.map(";".join),
        **{f"return_{k.lower()}": hh.returns.map(lambda r, k=k: round(r[k], 6)) for k in ["1M", "YTD", "1Y", "SI_cumulative", "SI_annualized"]},
        "volatility": hh.volatility.round(6), "max_drawdown": hh.max_drawdown.round(6), "sharpe": hh.sharpe.round(4),
        "top10_concentration": hh.top10_concentration.round(6), "income_yield": hh.income_yield.round(6),
        "unclassified_value": hh.unclassified_value.round(2),
    })
    flat.to_csv(PROCESSED / "household_metrics.csv", index=False, lineterminator="\n")
    res["advisors"].round(2).to_csv(PROCESSED / "advisor_metrics.csv", index=False, lineterminator="\n")
    res["trades"].to_csv(PROCESSED / "rebalance_trades.csv", index=False, lineterminator="\n")
    alerts = hh.alerts.str.len() > 0
    b = res["benchmark"]
    # modeled impact: re-run drift after executing each alerting household's proposal
    from .config import MODELS
    pos, tr = res["positions"], res["trades"]
    still = []
    for h in hh.loc[alerts].itertuples():
        after = analytics.apply_trades(pos.loc[pos.household_id == h.household_id], tr.loc[tr.household_id == h.household_id])
        mapped = after.loc[after.asset_class != "Unclassified"]
        d = analytics.drift(analytics.allocation(mapped), MODELS[h.model])
        still.append(float(d.abs().max()))
    summary = {
        "as_of": AS_OF, "drift_threshold": DRIFT_THRESHOLD,
        "advisors": int(len(res["advisors"])), "households": int(len(hh)), "accounts": int(hh.accounts.sum()),
        "total_aum": round(float(hh.aum.sum()), 2),
        "households_with_alerts": int(alerts.sum()), "alert_rate": round(float(alerts.mean()), 4),
        "alerts_by_asset_class": pd.Series([c for a in hh.alerts for c in a]).value_counts().to_dict(),
        "aum_in_alert_households": round(float(hh.loc[alerts, "aum"].sum()), 2),
        "median_max_abs_drift": round(float(hh.max_abs_drift.median()), 4),
        "mean_max_abs_drift_alerting": round(float(hh.loc[alerts, "max_abs_drift"].mean()), 4),
        "suggested_trades": int(len(res["trades"])),
        "suggested_trade_value": round(float(res["trades"].amount.sum()), 2),
        "median_trades_per_alert_household": float(res["trades"].loc[res["trades"].household_id.isin(hh.loc[alerts, "household_id"])].groupby("household_id").size().median()),
        "benchmark_returns": analytics.period_returns(b),
        "benchmark_volatility": round(analytics.volatility(b), 6),
        "median_household_1y": round(float(hh.returns.map(lambda r: r["1Y"]).median()), 6),
        "households_by_model": hh.model.value_counts().to_dict(),
        "alerts_remaining_after_proposals": int(sum(x > DRIFT_THRESHOLD for x in still)),
        "max_abs_drift_after_proposals": round(max(still), 6),
    }
    (PROCESSED / "portfolio_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: summary[k] for k in ["total_aum", "households_with_alerts", "suggested_trades"]}))
    return res


def main(argv: list[str]) -> None:
    if "--no-data" not in argv:
        generate_data.main()
    data_quality.main()
    res = write_analytics()
    feedback.main()
    hh = res["households"]
    usage.main(set(hh.loc[hh.alerts.str.len() > 0, "household_id"]))
    from . import backlog, build_site
    backlog.main()
    build_site.main(res)


if __name__ == "__main__":
    main(sys.argv[1:])
