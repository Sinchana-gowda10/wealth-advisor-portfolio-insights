"""Portfolio analytics engine.

Conventions (documented in the Help Center and tested in tests/test_analytics.py):
  * Monthly time-weighted return with flows at the START of the month:
        r_t = V_t / (V_{t-1} + CF_t) - 1
  * Volatility = sample std-dev (ddof=1) of monthly returns * sqrt(12)
  * Sharpe     = (mean monthly return - rf/12) * 12 / annualised volatility
  * Max drawdown = largest peak-to-trough fall of the growth-of-1 index (negative number)
  * Drift      = current weight - target weight, per asset class (fractions)
  * Positions without an asset-class mapping are reported as "Unclassified" and
    left out of rebalancing (see docs/product/known_issues.md, KI-02).
"""
from __future__ import annotations

import math
from typing import Iterable

import numpy as np
import pandas as pd

from .config import ASSET_CLASSES, DRIFT_THRESHOLD, MIN_TRADE, RISK_FREE_ANNUAL


# ---------------------------------------------------------------- returns
def monthly_twr(values: Iterable[float], flows: Iterable[float]) -> np.ndarray:
    """values[0] is the opening value; flows[t] is the flow at the start of month t (flows[0] ignored)."""
    v = np.asarray(list(values), dtype=float)
    f = np.asarray(list(flows), dtype=float)
    if len(v) != len(f):
        raise ValueError("values and flows must be the same length")
    base = v[:-1] + f[1:]
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.where(base > 0, v[1:] / base - 1.0, 0.0)
    return r


def cumulative_return(returns: Iterable[float]) -> float:
    r = np.asarray(list(returns), dtype=float)
    return float(np.prod(1.0 + r) - 1.0) if len(r) else 0.0


def annualized_return(returns: Iterable[float]) -> float:
    r = np.asarray(list(returns), dtype=float)
    if len(r) == 0:
        return 0.0
    return float((1.0 + cumulative_return(r)) ** (12.0 / len(r)) - 1.0)


def period_returns(returns: pd.Series) -> dict[str, float]:
    """returns: monthly returns indexed by month-end Timestamp (sorted)."""
    r = returns.sort_index()
    last = r.index[-1]
    ytd = r[r.index.year == last.year]
    return {
        "1M": float(r.iloc[-1]),
        "3M": cumulative_return(r.iloc[-3:]),
        "YTD": cumulative_return(ytd),
        "1Y": cumulative_return(r.iloc[-12:]),
        "SI_cumulative": cumulative_return(r),
        "SI_annualized": annualized_return(r),
    }


def volatility(returns: Iterable[float]) -> float:
    r = np.asarray(list(returns), dtype=float)
    if len(r) < 2:
        return 0.0
    return float(np.std(r, ddof=1) * math.sqrt(12))


def max_drawdown(returns: Iterable[float]) -> float:
    r = np.asarray(list(returns), dtype=float)
    if len(r) == 0:
        return 0.0
    wealth = np.concatenate([[1.0], np.cumprod(1.0 + r)])
    peak = np.maximum.accumulate(wealth)
    return float((wealth / peak - 1.0).min())


def sharpe_ratio(returns: Iterable[float], rf_annual: float = RISK_FREE_ANNUAL) -> float:
    r = np.asarray(list(returns), dtype=float)
    vol = volatility(r)
    if vol == 0:
        return 0.0
    return float((r.mean() - rf_annual / 12.0) * 12.0 / vol)


# ---------------------------------------------------------------- allocation
def allocation(positions: pd.DataFrame) -> pd.Series:
    """positions: columns asset_class, market_value. Returns weights incl. Unclassified if present."""
    tot = positions.market_value.sum()
    w = positions.groupby("asset_class").market_value.sum() / tot if tot else positions.groupby("asset_class").market_value.sum() * 0
    order = ASSET_CLASSES + [c for c in w.index if c not in ASSET_CLASSES]
    return w.reindex(order).fillna(0.0)


def drift(current: pd.Series, target: dict[str, float]) -> pd.Series:
    t = pd.Series(target, dtype=float).reindex(ASSET_CLASSES).fillna(0.0)
    c = current.reindex(ASSET_CLASSES).fillna(0.0)
    return c - t


def drift_alerts(d: pd.Series, threshold: float = DRIFT_THRESHOLD) -> list[str]:
    return [ac for ac, v in d.items() if abs(v) > threshold + 1e-12]


def concentration_top_n(positions: pd.DataFrame, n: int = 10) -> float:
    """Share of total value in the n largest securities (aggregated across accounts)."""
    by_sec = positions.groupby("security_id").market_value.sum().sort_values(ascending=False)
    tot = by_sec.sum()
    return float(by_sec.iloc[:n].sum() / tot) if tot else 0.0


def income_yield(positions: pd.DataFrame) -> float:
    """Value-weighted estimated annual income yield; unmapped positions count as zero yield."""
    tot = positions.market_value.sum()
    if not tot:
        return 0.0
    y = positions.income_yield.fillna(0.0)
    return float((positions.market_value * y).sum() / tot)


# ---------------------------------------------------------------- rebalancing
def rebalance_trades(positions: pd.DataFrame, target: dict[str, float], default_security: dict[str, str],
                     prices: dict[str, float], min_trade: float = MIN_TRADE) -> pd.DataFrame:
    """Suggest trades that move a household back to its model.

    positions: account_id, security_id, asset_class, market_value, price
    Mapped value only is rebalanced; Unclassified positions are untouched.
    Sells are taken pro-rata across existing positions in an overweight asset class.
    Buys go pro-rata into existing positions of an underweight class, or into the
    model's default security in the household's largest account if it holds none.
    """
    mapped = positions.loc[positions.asset_class.isin(ASSET_CLASSES)].copy()
    total = mapped.market_value.sum()
    cols = ["account_id", "security_id", "asset_class", "action", "amount", "quantity", "price"]
    if total <= 0:
        return pd.DataFrame(columns=cols)
    cur = mapped.groupby("asset_class").market_value.sum().reindex(ASSET_CLASSES).fillna(0.0)
    largest_acc = mapped.groupby("account_id").market_value.sum().idxmax()
    rows = []
    floor = max(min_trade, 0.01)  # never emit zero-value trades
    for ac in ASSET_CLASSES:
        delta = target.get(ac, 0.0) * total - cur[ac]
        if abs(delta) < floor:
            continue
        grp = mapped.loc[mapped.asset_class == ac]
        if len(grp) and grp.market_value.sum() > 0:
            share = grp.market_value / grp.market_value.sum()
            for (_, p), s in zip(grp.iterrows(), share):
                amt = delta * s
                if abs(amt) < floor:
                    continue
                rows.append((p.account_id, p.security_id, ac, "Buy" if amt > 0 else "Sell",
                             round(abs(amt), 2), round(abs(amt) / p.price, 4), p.price))
        elif delta > 0:
            sid = default_security[ac]
            px = prices[sid]
            rows.append((largest_acc, sid, ac, "Buy", round(delta, 2), round(delta / px, 4), px))
    return pd.DataFrame(rows, columns=cols)


def apply_trades(positions: pd.DataFrame, trades: pd.DataFrame) -> pd.DataFrame:
    """Return positions (asset_class, market_value) after executing trades at their prices."""
    signed = trades.assign(market_value=np.where(trades.action == "Buy", trades.amount, -trades.amount))
    return pd.concat([positions[["asset_class", "market_value"]], signed[["asset_class", "market_value"]]])


# ---------------------------------------------------------------- pipeline
def load(raw_dir) -> dict[str, pd.DataFrame]:
    names = ["advisors", "households", "accounts", "securities", "prices", "benchmark", "models",
             "holdings", "account_monthly_values", "cash_flows", "account_totals"]
    t = {n: pd.read_csv(raw_dir / f"{n}.csv") for n in names}
    for n in ["prices", "benchmark", "account_monthly_values"]:
        t[n]["date"] = pd.to_datetime(t[n]["date"])
    return t


def enrich_positions(t: dict[str, pd.DataFrame]) -> pd.DataFrame:
    pos = (t["holdings"].merge(t["accounts"], on="account_id")
           .merge(t["securities"], on="security_id", how="left"))
    pos["asset_class"] = pos.asset_class.fillna("Unclassified")
    pos["name"] = pos.name.fillna(pos.security_id + " (unmapped)")
    return pos


def default_securities(t: dict[str, pd.DataFrame]) -> dict[str, str]:
    """Most widely held security per asset class = the model's default buy."""
    pos = t["holdings"].merge(t["securities"], on="security_id")
    return pos.groupby("asset_class").security_id.agg(lambda s: s.value_counts().index[0]).to_dict()


def household_returns(t: dict[str, pd.DataFrame]) -> pd.DataFrame:
    v = t["account_monthly_values"].merge(t["accounts"][["account_id", "household_id"]], on="account_id")
    hv = v.groupby(["household_id", "date"], as_index=False)[["market_value", "net_flow"]].sum()
    out = []
    for hh, g in hv.groupby("household_id"):
        g = g.sort_values("date")
        r = monthly_twr(g.market_value, g.net_flow)
        out.append(pd.DataFrame({"household_id": hh, "date": g.date.iloc[1:].values, "return": r}))
    return pd.concat(out, ignore_index=True)


def compute_all(t: dict[str, pd.DataFrame], threshold: float = DRIFT_THRESHOLD) -> dict:
    from .config import MODELS
    pos = enrich_positions(t)
    defaults = default_securities(t)
    px = t["holdings"].groupby("security_id").price.first().to_dict()
    hh_ret = household_returns(t)
    bench = t["benchmark"].set_index("date").benchmark_return.sort_index()
    hh_meta = t["households"].merge(t["advisors"], on="advisor_id")
    households, trades_all = [], []
    for h in hh_meta.itertuples():
        p = pos.loc[pos.household_id == h.household_id]
        target = MODELS[h.model]
        alloc = allocation(p)
        d = drift(alloc, target)
        alerts = drift_alerts(d, threshold)
        r = hh_ret.loc[hh_ret.household_id == h.household_id].set_index("date")["return"]
        trades = rebalance_trades(p, target, defaults, px)
        trades.insert(0, "household_id", h.household_id)
        trades_all.append(trades)
        households.append({
            "household_id": h.household_id, "household_name": h.household_name,
            "advisor_id": h.advisor_id, "advisor_name": h.advisor_name, "model": h.model,
            "aum": float(p.market_value.sum()), "accounts": int(p.account_id.nunique()),
            "allocation": alloc.to_dict(), "target": target, "drift": d.to_dict(),
            "max_abs_drift": float(d.abs().max()), "alerts": alerts,
            "returns": period_returns(r), "monthly_returns": r.tolist(),
            "volatility": volatility(r), "max_drawdown": max_drawdown(r), "sharpe": sharpe_ratio(r),
            "top10_concentration": concentration_top_n(p), "income_yield": income_yield(p),
            "unclassified_value": float(p.loc[p.asset_class == "Unclassified", "market_value"].sum()),
        })
    hh = pd.DataFrame(households)
    adv = (hh.groupby(["advisor_id", "advisor_name"]).agg(
        aum=("aum", "sum"), households=("household_id", "count"),
        alerts=("alerts", lambda s: int(sum(1 for a in s if a))))
        .reset_index())
    adv = adv.merge(t["advisors"][["advisor_id", "channel", "office"]], on="advisor_id")
    return {"households": hh, "advisors": adv, "trades": pd.concat(trades_all, ignore_index=True),
            "positions": pos, "benchmark": bench, "household_returns": hh_ret}
