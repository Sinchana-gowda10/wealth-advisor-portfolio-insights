"""Feedback pipeline: dataset shape, NLP theme recovery, sentiment helpers."""
import json

import pandas as pd
import pytest

from wealth import feedback as fb
from wealth.config import FEEDBACK, PROCESSED

story = pytest.mark.story


@pytest.fixture(scope="module")
def generated():
    return fb.generate()


@pytest.fixture(scope="module")
def result(generated):
    return fb.analyze(generated[0])


@story("US-01")
def test_feedback_dataset_shape(generated):
    df, latent = generated
    assert len(df) == 250
    assert {"feedback_id", "date", "source", "advisor_id", "product_area", "client_tier", "sentiment", "text"} <= set(df.columns)
    assert df.feedback_id.is_unique
    assert set(df.sentiment) == {"Negative", "Neutral", "Positive"}
    assert "theme" not in df.columns and "latent" not in df.columns  # pipeline must rediscover themes


@story("US-01")
def test_committed_csv_is_reproducible(generated):
    on_disk = pd.read_csv(FEEDBACK / "advisor_feedback.csv")
    pd.testing.assert_frame_equal(on_disk, generated[0].reset_index(drop=True), check_dtype=False)


@story("US-01")
def test_nlp_recovers_latent_themes(generated, result):
    assert fb.purity(result["assignments"].theme, generated[1]) >= 0.85
    assert 5 <= len(result["themes"]) <= 9


@story("US-01")
def test_largest_theme_is_drift_and_growing(result):
    top = result["themes"][0]
    assert top["theme"] == "Drift and rebalancing visibility"
    assert top["negative_pct"] > 0.6
    assert top["per_month_jul_nov"] > top["per_month_jan_jun"]


@story("US-02")
def test_proposal_theme_found(result):
    names = [t["theme"] for t in result["themes"]]
    assert "Slow, manual proposal creation" in names


@story("US-12")
def test_help_theme_found(result):
    assert any(t["theme"].startswith("Help") for t in result["themes"])


def test_theme_counts_sum_to_items(result):
    assert sum(t["items"] for t in result["themes"]) == result["items"] == 250
    for t in result["themes"]:
        assert 1 <= len(t["quotes"]) <= 3
        assert sum(t["monthly"].values()) == t["items"]


@pytest.mark.parametrize("text,expected", [
    ("Love the clean dashboard, great work", 1),
    ("The page loads slowly and search is not working", -1),
    ("The household has three accounts", 0),
])
def test_lexicon_sentiment(text, expected):
    assert fb.lexicon_sentiment(text) == expected


def test_label_topics_falls_back_to_other():
    assert fb.label_topics([["zebra", "quartz"]]) == ["Other: zebra, quartz"]
    assert fb.label_topics([["drift", "model"], ["proposal", "trades"]]) == [
        "Drift and rebalancing visibility", "Slow, manual proposal creation"]


def test_processed_json_matches_pipeline(result):
    saved = json.loads((PROCESSED / "feedback_themes.json").read_text(encoding="utf-8"))
    assert [(t["theme"], t["items"]) for t in saved["themes"]] == [(t["theme"], t["items"]) for t in result["themes"]]
