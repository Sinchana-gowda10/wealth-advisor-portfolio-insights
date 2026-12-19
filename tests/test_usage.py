"""Usage analytics: event log shape and funnel arithmetic."""
import json

import pandas as pd
import pytest

from wealth import usage
from wealth.config import PROCESSED, USAGE

story = pytest.mark.story


@pytest.fixture(scope="module")
def events():
    return pd.read_csv(USAGE / "usage_events.csv")


@story("US-10")
def test_event_log_volume_and_schema(events):
    assert 18_000 <= len(events) <= 24_000
    assert list(events.columns) == ["event_id", "session_id", "advisor_id", "timestamp", "event_name", "household_id"]
    assert events.event_id.is_unique
    assert events.advisor_id.nunique() == 30
    assert set(usage.FUNNEL) <= set(events.event_name)


@story("US-02")
def test_funnel_on_tiny_log():
    rows = [("S1", "A", "2026-11-01 09:00:00", "session_start", None),
            ("S1", "A", "2026-11-01 09:01:00", "view_book_overview", None),
            ("S1", "A", "2026-11-01 09:02:00", "view_household", "H1"),
            ("S1", "A", "2026-11-01 09:03:00", "view_drift_report", "H1"),
            ("S1", "A", "2026-11-01 09:04:00", "proposal_started", "H1"),
            ("S1", "A", "2026-11-01 09:34:00", "proposal_completed", "H1"),
            ("S2", "B", "2026-11-02 09:00:00", "session_start", None),
            ("S2", "B", "2026-11-02 09:05:00", "proposal_started", "H2")]
    ev = pd.DataFrame(rows, columns=["session_id", "advisor_id", "timestamp", "event_name", "household_id"])
    m, ttp = usage.analyze(ev, {"H1", "H2", "H3"})
    f = {x["step"]: x for x in m["funnel"]}
    assert f["session_start"]["sessions"] == 2
    assert f["proposal_started"]["sessions"] == 2
    assert f["proposal_completed"]["step_conversion"] == pytest.approx(0.5)
    assert m["proposal_abandon_rate"] == pytest.approx(0.5)
    assert m["time_to_proposal_min"]["median"] == pytest.approx(30.0)
    assert m["alert_households_with_proposal_90d"] == 1
    assert m["alert_households_proposal_coverage_90d"] == pytest.approx(1 / 3, abs=1e-4)


@story("US-02")
def test_saved_metrics_match_recomputation(events):
    saved = json.loads((PROCESSED / "usage_metrics.json").read_text(encoding="utf-8"))
    m, _ = usage.analyze(events)
    assert saved["events"] == m["events"] == len(events)
    assert saved["proposal_abandon_rate"] == m["proposal_abandon_rate"]
    assert saved["funnel"] == m["funnel"]
