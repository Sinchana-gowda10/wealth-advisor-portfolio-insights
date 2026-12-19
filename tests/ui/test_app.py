"""Playwright UI tests for the Portfolio Insights app (served from site/)."""
import json
import re
import time

import pandas as pd
import pytest
from playwright.sync_api import expect

from wealth.config import PROCESSED, QUALITY, ROOT

pytestmark = pytest.mark.ui
story = pytest.mark.story

HM = pd.read_csv(PROCESSED / "household_metrics.csv")
TRADES = pd.read_csv(PROCESSED / "rebalance_trades.csv")
REQUIRED_TERMS = ["aum", "twr", "drift", "model-portfolio", "rebalancing", "sharpe", "max-drawdown", "ria", "broker-dealer"]


def kpi_text(page, testid):
    return page.get_by_test_id(testid).locator(".value").inner_text()


# ---------------------------------------------------------------- book overview
@story("US-10")
def test_overview_kpis_match_processed_data(open_app):
    page = open_app("#/overview")
    assert kpi_text(page, "kpi-households") == "600"
    assert kpi_text(page, "kpi-accounts") == "1,500"
    assert kpi_text(page, "kpi-aum") == f"${HM.aum.sum() / 1e6:.1f}M"
    assert page.get_by_test_id("alert-count").first.inner_text() == str(int((HM.alert_count > 0).sum()))
    assert page.locator("#ch-model .main-svg").count() > 0
    assert not open_app.errors


@story("US-10")
def test_advisor_filter_scopes_the_book(open_app):
    page = open_app("#/overview")
    adv = HM.advisor_id.value_counts().index[0]
    page.select_option("#advisor-select", adv)
    sub = HM.loc[HM.advisor_id == adv]
    assert kpi_text(page, "kpi-households") == str(len(sub))
    assert page.get_by_test_id("alert-count").first.inner_text() == str(int((sub.alert_count > 0).sum()))
    assert page.locator("#alert-badge").inner_text() == str(int((sub.alert_count > 0).sum()))


@story("US-10")
def test_household_search(open_app):
    page = open_app("#/overview")
    page.fill("#hh-search", "HH0042")
    rows = page.get_by_test_id("household-table").locator("tbody tr")
    expect(rows).to_have_count(1)
    rows.first.locator("a").click()
    expect(page.locator("h1")).to_contain_text("HH0042")


# ---------------------------------------------------------------- household view
@story("US-05")
@story("US-06")
@story("US-07")
def test_household_view_metrics_and_charts(open_app):
    h = HM.iloc[0]
    page = open_app(f"#/household/{h.household_id}")
    expect(page.locator(".js-plotly-plot")).to_have_count(3)
    assert kpi_text(page, "kpi-1y") == f"{h.return_1y * 100:.1f}%"
    assert kpi_text(page, "kpi-vol") == f"{h.volatility * 100:.1f}%"
    assert kpi_text(page, "kpi-mdd") == f"{h.max_drawdown * 100:.1f}%"
    assert kpi_text(page, "kpi-sharpe") == f"{h.sharpe:.2f}"
    perf = page.get_by_test_id("perf-table").locator("tbody tr")
    expect(perf).to_have_count(5)
    expect(perf.nth(1)).to_contain_text("YTD")
    # allocation chart carries current and target series for four asset classes
    traces = page.evaluate("document.getElementById('ch-alloc').data.map(t => [t.name, t.x.length])")
    assert traces == [["Current", 4], ["Target", 4]]


@story("US-08")
@story("US-09")
def test_top_holdings_concentration_and_yield(open_app):
    h = HM.iloc[5]
    page = open_app(f"#/household/{h.household_id}")
    expect(page.get_by_test_id("top-holdings").locator("tbody tr")).to_have_count(10)
    assert kpi_text(page, "kpi-conc") == f"{h.top10_concentration * 100:.1f}%"
    assert kpi_text(page, "kpi-yield") == f"{h.income_yield * 100:.2f}%"


@story("US-11")
@story("US-05")
def test_unclassified_and_reconciliation_banners(open_app):
    unc = HM.loc[HM.unclassified_value > 0].iloc[0]
    page = open_app(f"#/household/{unc.household_id}")
    expect(page.get_by_test_id("dq-banner")).to_contain_text("Unclassified holdings")
    exc = pd.read_csv(QUALITY / "exceptions.csv")
    acc = exc.loc[exc.check == "RECON_BREAK", "entity_id"].iloc[0]
    accounts = pd.read_csv(ROOT / "data" / "raw" / "accounts.csv")
    hh = accounts.loc[accounts.account_id == acc, "household_id"].iloc[0]
    page.goto(page.url.split("#")[0] + f"#/household/{hh}")
    expect(page.get_by_test_id("dq-banner")).to_contain_text(acc)


def test_no_negative_zero_percentages(open_app):
    """Regression: values that round to zero used to render as '-0.0%'."""
    page = open_app("#/household/HH0001")
    assert "-0.0%" not in page.locator("#app").inner_text()


# ---------------------------------------------------------------- drift alerts
@story("US-01")
def test_alert_list_count_and_order(open_app):
    page = open_app("#/alerts")
    expected = HM.loc[HM.alert_count > 0].sort_values("max_abs_drift", ascending=False)
    assert page.get_by_test_id("alert-count").inner_text() == str(len(expected))
    rows = page.get_by_test_id("alert-table").locator("tbody tr")
    expect(rows).to_have_count(len(expected))
    first_ids = [rows.nth(i).get_attribute("data-household") for i in range(5)]
    assert first_ids == expected.household_id.head(5).tolist()


@story("US-01")
def test_in_band_household_not_listed(open_app):
    page = open_app("#/alerts")
    calm = HM.loc[HM.alert_count == 0, "household_id"].iloc[0]
    assert page.locator(f'tr[data-household="{calm}"]').count() == 0
    page.goto(page.url.split("#")[0] + f"#/household/{calm}")
    expect(page.get_by_test_id("hh-status")).to_contain_text("Within")


@story("US-04")
@pytest.mark.parametrize("pp", [10, 2.5])
def test_threshold_change_updates_alerts(open_app, pp):
    page = open_app("#/alerts")
    page.fill("#threshold", str(pp))
    page.dispatch_event("#threshold", "change")
    drift_cols = ["drift_equity", "drift_fixed_income", "drift_alternatives", "drift_cash"]
    expected = int((HM[drift_cols].abs().max(axis=1) > pp / 100 + 1e-12).sum())
    expect(page.get_by_test_id("alert-count")).to_have_text(str(expected))
    page.reload()
    expect(page.locator("#threshold")).to_have_value(str(pp))  # remembered


# ---------------------------------------------------------------- proposal (top feature)
@story("US-02")
def test_create_proposal_from_alert(open_app):
    page = open_app("#/alerts")
    row = page.get_by_test_id("alert-table").locator("tbody tr").first
    hid = row.get_attribute("data-household")
    row.get_by_test_id("create-proposal").click()
    expect(page.get_by_test_id("proposal")).to_contain_text("Rebalance proposal")
    expected = TRADES.loc[TRADES.household_id == hid]
    expect(page.get_by_test_id("trade-row")).to_have_count(len(expected))
    buys = float(page.get_by_test_id("total-buys").inner_text().replace("$", "").replace(",", ""))
    sells = float(page.get_by_test_id("total-sells").inner_text().replace("$", "").replace(",", ""))
    assert buys == pytest.approx(expected.loc[expected.action == "Buy", "amount"].sum(), abs=0.01)
    assert abs(buys - sells) < 1.0  # cash-neutral
    after = page.get_by_test_id("proposal-allocation").locator("tbody tr td:nth-child(5)").all_inner_texts()
    target = page.get_by_test_id("proposal-allocation").locator("tbody tr td:nth-child(3)").all_inner_texts()
    for a, t in zip(after, target):
        assert abs(float(a.rstrip("%")) - float(t.rstrip("%"))) <= 5.0


@story("US-02")
def test_proposal_from_household_page(open_app):
    hid = HM.loc[HM.alert_count > 0, "household_id"].iloc[3]
    page = open_app(f"#/household/{hid}")
    page.get_by_test_id("create-proposal").click()
    expect(page).to_have_url(re.compile(f"#/proposal/{hid}$"))
    expect(page.get_by_test_id("proposal")).to_contain_text(hid)


@story("US-03")
def test_proposal_download(open_app, tmp_path):
    hid = HM.loc[HM.alert_count > 0, "household_id"].iloc[0]
    page = open_app(f"#/proposal/{hid}")
    with page.expect_download() as dl:
        page.click("#btn-download")
    d = dl.value
    assert d.suggested_filename == f"proposal_{hid}_2026-11-30.html"
    path = tmp_path / d.suggested_filename
    d.save_as(path)
    html = path.read_text(encoding="utf-8")
    assert html.startswith("<!DOCTYPE html>")
    assert "Rebalance proposal" in html and hid in html
    assert html.count('data-testid="trade-row"') == int((TRADES.household_id == hid).sum())
    assert "not an order" in html


@story("US-03")
def test_print_button_and_print_layout(open_app):
    hid = HM.loc[HM.alert_count > 0, "household_id"].iloc[0]
    page = open_app(f"#/proposal/{hid}")
    page.evaluate("window.__printed = 0; window.print = () => { window.__printed += 1; }; 0")
    page.click("#btn-print")
    assert page.evaluate("window.__printed") == 1
    page.emulate_media(media="print")
    expect(page.locator(".topbar")).to_be_hidden()
    expect(page.locator("#btn-download")).to_be_hidden()
    expect(page.get_by_test_id("proposal")).to_be_visible()


@story("US-02")
@story("US-03")
def test_alert_to_client_ready_proposal_in_two_clicks(open_app):
    """Measures the new workflow: clicks and elapsed time from the alert list to a downloaded proposal."""
    page = open_app("#/alerts")
    t0 = time.perf_counter()
    page.get_by_test_id("create-proposal").first.click()                 # click 1
    with page.expect_download():
        page.click("#btn-download")                                       # click 2
    elapsed = time.perf_counter() - t0
    names = [e["name"] for e in page.evaluate("window.MWP_EVENTS")]
    assert names[-2:] == ["proposal_opened", "proposal_downloaded"]
    assert elapsed < 5.0
    out = ROOT / "test-results"
    out.mkdir(exist_ok=True)
    (out / "ui_metrics.json").write_text(json.dumps({"clicks_alert_to_download": 2, "seconds_alert_to_download": round(elapsed, 3)}),
                                         encoding="utf-8")


# ---------------------------------------------------------------- in-app help
@story("US-12")
@story("US-07")
@pytest.mark.parametrize("route", ["#/overview", "#/household/HH0001", "#/alerts"])
def test_every_metric_has_a_tooltip(open_app, route):
    page = open_app(route)
    labels = page.locator(".kpi .label")
    for i in range(labels.count()):
        assert labels.nth(i).locator(".term").count() == 1, labels.nth(i).inner_text()
    keys = page.eval_on_selector_all(".term[data-term]", "els => els.map(e => e.dataset.term)")
    glossary = page.evaluate("Object.keys(window.GLOSSARY)")
    assert keys and set(keys) <= set(glossary)


@story("US-12")
def test_tooltip_on_hover_and_keyboard(open_app):
    page = open_app("#/household/HH0001")
    term = page.locator('.term[data-term="sharpe"]').first
    term.hover()
    tip = page.locator("#tooltip")
    expect(tip).to_be_visible()
    expect(tip).to_contain_text("risk-free")
    page.mouse.move(0, 0)
    expect(tip).to_be_hidden()
    page.locator('.term[data-term="max-drawdown"]').first.focus()
    expect(tip).to_contain_text("peak")
    page.keyboard.press("Escape")
    expect(tip).to_be_hidden()


@story("US-12")
def test_glossary_has_required_terms_and_search(open_app):
    page = open_app("#/glossary")
    for k in REQUIRED_TERMS:
        expect(page.locator(f"#glossary-{k}")).to_be_visible()
    page.fill("#glossary-search", "drift")
    visible = page.locator(".g-item:visible")
    assert 1 <= visible.count() < page.locator(".g-item").count()
    for t in visible.all_inner_texts():
        assert "drift" in t.lower()
    page.fill("#glossary-search", "zzzz")
    expect(page.locator("#glossary-empty")).to_be_visible()


@story("US-14")
def test_help_center_articles(open_app):
    page = open_app("#/help")
    cards = page.get_by_test_id("help-list").locator("a")
    n = page.evaluate("window.HELP_ARTICLES.length")
    assert n >= 6
    expect(cards).to_have_count(n)
    cards.filter(has_text="Create a rebalance proposal").click()
    art = page.get_by_test_id("help-article")
    expect(art).to_contain_text("Create rebalance proposal")
    assert art.locator("ol li").count() >= 3
    page.get_by_role("link", name="Help Center").first.click()
    expect(page.get_by_test_id("help-list")).to_be_visible()


@story("US-13")
def test_onboarding_tour_runs_once(open_app):
    page = open_app("#/overview", tour_done=False)
    tour = page.locator("#tour .tour-card")
    expect(tour).to_be_visible()
    for i in range(1, 6):
        expect(page.locator("#tour-progress")).to_have_text(f"Step {i} of 5")
        page.click("#tour-next")
    expect(tour).to_be_hidden()
    page.reload()
    page.wait_for_selector("#app h1")
    expect(tour).to_be_hidden()


@story("US-13")
def test_tour_skip_and_restart(open_app):
    page = open_app("#/overview", tour_done=False)
    page.click("#tour-skip")
    expect(page.locator("#tour .tour-card")).to_be_hidden()
    page.goto(page.url.split("#")[0] + "#/help")
    page.click("#restart-tour")
    expect(page.locator("#tour .tour-card")).to_be_visible()
    expect(page.locator("#tour-progress")).to_have_text("Step 1 of 5")


def test_all_routes_load_without_console_errors(open_app):
    page = open_app("#/overview")
    for r in ["#/alerts", "#/household/HH0100", "#/proposal/HH0100", "#/help", "#/help/data-quality", "#/glossary", "#/household/NOPE"]:
        page.goto(page.url.split("#")[0] + r)
        page.wait_for_timeout(150)
    assert open_app.errors == []
