"""Data-quality checks (unit) and the generated dataset (integration)."""
import pandas as pd
import pytest

from wealth import data_quality as dq
from wealth.analytics import load
from wealth.config import RAW, QUALITY

story = pytest.mark.story


@story("US-11")
def test_reconciliation_break_detected_with_tolerance():
    h = pd.DataFrame({"account_id": ["A1", "A1", "A2"], "market_value": [50.0, 50.0, 10.0]})
    t = pd.DataFrame({"account_id": ["A1", "A2"], "reported_market_value": [100.50, 25.0]})
    out = dq.reconciliation_breaks(h, t, tol=1.0)
    assert out.entity_id.tolist() == ["A2"]            # A1 within $1, A2 off by $15
    assert "+15.00" in out.detail.iloc[0]


@story("US-11")
def test_missing_price_severity():
    p = pd.DataFrame({"date": ["2026-10-31", "2026-11-30"], "security_id": ["S1", "S2"], "price": [None, None]})
    out = dq.missing_prices(p)
    assert dict(zip(out.entity_id, out.severity)) == {"S1": "Medium", "S2": "High"}


@story("US-11")
def test_stale_price_requires_three_unchanged_month_ends():
    dates = ["2026-08-31", "2026-09-30", "2026-10-31", "2026-11-30"]
    p = pd.DataFrame({"date": dates * 3, "security_id": ["S1"] * 4 + ["S2"] * 4 + ["MM"] * 4,
                      "price": [10, 11, 11, 11, 10, 10, 12, 12, 1, 1, 1, 1]})
    sec = pd.DataFrame({"security_id": ["S1", "S2", "MM"], "asset_class": ["Equity", "Equity", "Cash"]})
    out = dq.stale_prices(p, sec)
    assert out.entity_id.tolist() == ["S1"]  # S2 only 2 unchanged, cash is exempt


@story("US-11")
def test_unmapped_securities():
    h = pd.DataFrame({"account_id": ["A1", "A1"], "security_id": ["S1", "ZZZ"], "market_value": [1.0, 2.0]})
    sec = pd.DataFrame({"security_id": ["S1"]})
    assert dq.unmapped_securities(h, sec).entity_id.tolist() == ["ZZZ"]


# ---------------------------------------------------------------- generated dataset
@pytest.fixture(scope="module")
def tables():
    return load(RAW)


@story("US-10")
def test_dataset_volumes(tables):
    assert len(tables["advisors"]) == 30
    assert len(tables["households"]) == 600
    assert len(tables["accounts"]) == 1500
    assert len(tables["securities"]) == 300
    assert tables["prices"].date.nunique() == 37            # inception + 36 month-ends
    assert len(tables["benchmark"]) == 36
    assert set(tables["securities"].asset_class) == {"Equity", "Fixed Income", "Alternatives", "Cash"}
    assert set(tables["households"].model) == {"Conservative", "Balanced", "Growth"}
    assert tables["households"].groupby("advisor_id").size().min() >= 5


@story("US-05")
def test_model_targets_sum_to_one(tables):
    s = tables["models"].groupby("model").target_weight.sum()
    assert s.round(10).eq(1.0).all()


@story("US-11")
def test_positions_tie_to_latest_account_values(tables):
    last = tables["account_monthly_values"].query("date == date.max()").set_index("account_id").market_value
    pos = tables["holdings"].groupby("account_id").market_value.sum()
    assert (pos - last.reindex(pos.index)).abs().max() < 1.0


@story("US-11")
def test_exceptions_file_matches_injected_defects():
    exc = pd.read_csv(QUALITY / "exceptions.csv")
    assert exc.groupby("check").size().to_dict() == {
        "MISSING_PRICE": 8, "RECON_BREAK": 6, "STALE_PRICE": 3, "UNMAPPED_SEC": 4}
    assert exc.equals(dq.run_checks(dq.load_raw()).astype(exc.dtypes.to_dict()))
