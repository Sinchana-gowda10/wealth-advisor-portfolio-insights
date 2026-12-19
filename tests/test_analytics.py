"""Analytics engine tests against hand-computed examples (worked numbers in comments)."""
import math

import numpy as np
import pandas as pd
import pytest

from wealth import analytics as a

story = pytest.mark.story
BAL = {"Equity": 0.55, "Fixed Income": 0.35, "Alternatives": 0.05, "Cash": 0.05}


# ------------------------------------------------------------------ returns
@story("US-06")
def test_twr_no_flows():
    # 100 -> 110 (+10%) -> 99 (-10%)
    assert a.monthly_twr([100, 110, 99], [0, 0, 0]) == pytest.approx([0.10, -0.10])


@story("US-06")
def test_twr_neutralises_start_of_month_flow():
    # month 1: 160 / (100 + 50) - 1 = 0.066667 ; month 2: 168 / 160 - 1 = 0.05
    assert a.monthly_twr([100, 160, 168], [0, 50, 0]) == pytest.approx([0.0666667, 0.05], rel=1e-5)


@story("US-06")
def test_twr_withdrawal_and_length_check():
    # 200 opening, 50 withdrawn at start, ends 159: 159 / 150 - 1 = 0.06
    assert a.monthly_twr([200, 159], [0, -50]) == pytest.approx([0.06])
    with pytest.raises(ValueError):
        a.monthly_twr([1, 2], [0])


@story("US-06")
def test_cumulative_and_annualized():
    assert a.cumulative_return([0.10, -0.10]) == pytest.approx(-0.01)  # 1.1 * 0.9 - 1
    m = 1.21 ** (1 / 24) - 1  # 24 months compounding to +21% -> 10% a year
    assert a.annualized_return([m] * 24) == pytest.approx(0.10)
    assert a.cumulative_return([]) == 0.0


@story("US-06")
def test_period_returns_ytd_1y_si():
    idx = pd.date_range("2025-10-31", periods=14, freq="ME")  # Oct-2025 .. Nov-2026
    r = pd.Series(0.01, index=idx)
    p = a.period_returns(r)
    assert p["1M"] == pytest.approx(0.01)
    assert p["3M"] == pytest.approx(1.01 ** 3 - 1)
    assert p["YTD"] == pytest.approx(1.01 ** 11 - 1)    # Jan..Nov 2026
    assert p["1Y"] == pytest.approx(1.01 ** 12 - 1)
    assert p["SI_cumulative"] == pytest.approx(1.01 ** 14 - 1)
    assert p["SI_annualized"] == pytest.approx(1.01 ** 12 - 1)


# ------------------------------------------------------------------ risk
@story("US-07")
def test_volatility_hand_computed():
    # mean 0.02, sample sd = sqrt((0.01^2 + 0.01^2) / 1) = 0.0141421 ; * sqrt(12) = 0.0489898
    assert a.volatility([0.01, 0.03]) == pytest.approx(0.0489898, rel=1e-5)
    assert a.volatility([0.01]) == 0.0


@story("US-07")
def test_max_drawdown_hand_computed():
    # wealth 1, 1.1, 0.88, 0.924, 0.8316 ; peak 1.1 ; trough 0.8316 -> -24.4%
    assert a.max_drawdown([0.10, -0.20, 0.05, -0.10]) == pytest.approx(-0.244)
    assert a.max_drawdown([0.01, 0.02]) == 0.0


@story("US-07")
def test_sharpe_hand_computed():
    # (0.02 - 0.04/12) * 12 = 0.2 ; 0.2 / 0.0489898 = 4.08248
    assert a.sharpe_ratio([0.01, 0.03], rf_annual=0.04) == pytest.approx(4.08248, rel=1e-5)
    assert a.sharpe_ratio([0.01, 0.01]) == 0.0  # zero volatility guard


# ------------------------------------------------------------------ allocation and drift
def _pos(rows):
    return pd.DataFrame(rows, columns=["account_id", "security_id", "asset_class", "market_value", "price"])


@story("US-05")
def test_allocation_weights():
    p = _pos([("A1", "E1", "Equity", 60, 1), ("A1", "F1", "Fixed Income", 30, 1), ("A1", "C1", "Cash", 10, 1)])
    w = a.allocation(p)
    assert w.to_dict() == pytest.approx({"Equity": 0.6, "Fixed Income": 0.3, "Alternatives": 0.0, "Cash": 0.1})


@story("US-05")
def test_allocation_keeps_unclassified_bucket():
    p = _pos([("A1", "E1", "Equity", 90, 1), ("A1", "X", "Unclassified", 10, 1)])
    assert a.allocation(p)["Unclassified"] == pytest.approx(0.10)


@story("US-01")
def test_drift_and_alert_threshold():
    cur = pd.Series({"Equity": 0.60, "Fixed Income": 0.30, "Alternatives": 0.0, "Cash": 0.10})
    d = a.drift(cur, BAL)
    assert d.to_dict() == pytest.approx({"Equity": 0.05, "Fixed Income": -0.05, "Alternatives": -0.05, "Cash": 0.05})
    assert a.drift_alerts(d, 0.05) == []            # exactly at threshold is not an alert
    assert a.drift_alerts(d, 0.04) == ["Equity", "Fixed Income", "Alternatives", "Cash"]


@story("US-04")
def test_alert_count_changes_with_threshold():
    d = pd.Series({"Equity": 0.08, "Fixed Income": -0.03, "Alternatives": 0.0, "Cash": -0.05})
    assert a.drift_alerts(d, 0.10) == []
    assert a.drift_alerts(d, 0.05) == ["Equity"]
    assert a.drift_alerts(d, 0.02) == ["Equity", "Fixed Income", "Cash"]


@story("US-08")
def test_concentration_top10():
    # 12 securities worth 1..12 ; top 10 = 3+..+12 = 75 ; total 78 -> 0.961538
    p = _pos([("A1", f"S{i}", "Equity", i, 1) for i in range(1, 13)])
    assert a.concentration_top_n(p, 10) == pytest.approx(75 / 78)


@story("US-08")
def test_concentration_aggregates_same_security_across_accounts():
    p = _pos([("A1", "S1", "Equity", 50, 1), ("A2", "S1", "Equity", 50, 1), ("A1", "S2", "Equity", 100, 1)])
    assert a.concentration_top_n(p, 1) == pytest.approx(0.5)


@story("US-09")
def test_income_yield_weighted():
    # (100 * 2% + 300 * 4%) / 400 = 3.5%
    p = pd.DataFrame({"market_value": [100, 300], "income_yield": [0.02, 0.04]})
    assert a.income_yield(p) == pytest.approx(0.035)
    p2 = pd.DataFrame({"market_value": [100, 100], "income_yield": [0.04, np.nan]})
    assert a.income_yield(p2) == pytest.approx(0.02)  # unmapped counts as zero yield


# ------------------------------------------------------------------ rebalancing
TARGET = {"Equity": 0.60, "Fixed Income": 0.30, "Alternatives": 0.05, "Cash": 0.05}
DEFAULTS = {"Equity": "E1", "Fixed Income": "F1", "Alternatives": "ALT1", "Cash": "MM1"}
PRICES = {"E1": 10.0, "E2": 20.0, "F1": 50.0, "ALT1": 25.0, "MM1": 1.0}


def _book():
    # total 100,000: equity 70k (A1 40k, A2 30k), fixed income 30k, no alts, no cash
    return _pos([("A1", "E1", "Equity", 40_000, 10.0), ("A2", "E2", "Equity", 30_000, 20.0),
                 ("A1", "F1", "Fixed Income", 30_000, 50.0)])


@story("US-02")
def test_rebalance_trades_hand_computed():
    t = a.rebalance_trades(_book(), TARGET, DEFAULTS, PRICES, min_trade=0)
    got = {(r.security_id, r.action): r.amount for r in t.itertuples()}
    # equity is 10k over: sold pro-rata 40/70 and 30/70
    assert got[("E1", "Sell")] == pytest.approx(5714.29, abs=0.01)
    assert got[("E2", "Sell")] == pytest.approx(4285.71, abs=0.01)
    # alts and cash 5k each, bought in the model default security in the largest account (A1)
    assert got[("ALT1", "Buy")] == pytest.approx(5000)
    assert got[("MM1", "Buy")] == pytest.approx(5000)
    assert set(t.loc[t.action == "Buy", "account_id"]) == {"A1"}
    assert ("F1", "Buy") not in got and ("F1", "Sell") not in got  # FI already on target
    assert t.loc[t.security_id == "ALT1", "quantity"].iloc[0] == pytest.approx(200.0)  # 5000 / 25


@story("US-02")
def test_rebalance_is_cash_neutral_and_restores_target():
    t = a.rebalance_trades(_book(), TARGET, DEFAULTS, PRICES, min_trade=0)
    buys = t.loc[t.action == "Buy", "amount"].sum()
    sells = t.loc[t.action == "Sell", "amount"].sum()
    assert buys == pytest.approx(sells, abs=0.02)
    after = a.allocation(a.apply_trades(_book(), t))
    assert a.drift(after, TARGET).abs().max() < 1e-6


@story("US-02")
def test_rebalance_skips_small_trades_and_ignores_unclassified():
    p = pd.concat([_book(), _pos([("A2", "X9", "Unclassified", 5_000, 1.0)])])
    t = a.rebalance_trades(p, TARGET, DEFAULTS, PRICES, min_trade=4_500)
    assert "X9" not in set(t.security_id)
    assert (t.amount >= 4_500).all()
    assert set(t.security_id) == {"E1", "ALT1", "MM1"}  # E2 sell 4,285.71 is under the minimum


@story("US-02")
def test_rebalance_empty_book():
    assert a.rebalance_trades(_pos([]), TARGET, DEFAULTS, PRICES).empty


@story("US-06")
def test_household_returns_aggregate_accounts():
    d = pd.to_datetime(["2026-09-30", "2026-10-31", "2026-11-30"])
    t = {"accounts": pd.DataFrame({"account_id": ["A1", "A2"], "household_id": ["H1", "H1"]}),
         "account_monthly_values": pd.DataFrame({
             "account_id": ["A1"] * 3 + ["A2"] * 3, "date": list(d) * 2,
             "market_value": [100, 110, 121, 100, 150, 150], "net_flow": [0, 0, 0, 0, 50, 0]})}
    r = a.household_returns(t)
    # Oct: 260 / (200 + 50) - 1 = 0.04 ; Nov: 271 / 260 - 1 = 0.0423077
    assert r["return"].tolist() == pytest.approx([0.04, 0.0423077], rel=1e-5)
