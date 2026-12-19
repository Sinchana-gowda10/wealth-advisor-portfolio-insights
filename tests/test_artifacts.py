"""v1.1.0 product artifacts: owner routing, Content/Data handoff, Excel backlog, sprint review deck."""
import json
import re

import pandas as pd
import pytest
from openpyxl import load_workbook
from pptx import Presentation

from wealth.config import PROCESSED, PRODUCT_DOCS, QUALITY

TEAMS = {"Product", "Content/Data", "Engineering"}
STORIES = json.loads((PROCESSED / "backlog.json").read_text(encoding="utf-8"))["stories"]


def test_every_known_issue_routed_to_a_team():
    md = (PRODUCT_DOCS / "known_issues.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| (KI-\d+) \| [^|]+ \| \w+ \| ([^|]+) \| [^|]+ \|$", md, re.M)
    assert len(rows) == 6
    assert {t.strip() for _, t in rows} == TEAMS
    assert md.count("- **Owner team:**") == 6


def test_handoff_covers_all_exceptions():
    exc = pd.read_csv(QUALITY / "exceptions.csv")
    md = (PRODUCT_DOCS / "content_data_handoff.md").read_text(encoding="utf-8")
    for eid in exc.exception_id:
        assert f"| {eid} |" in md
    assert md.count("**Handoff note (text for the Content/Data team):**") == 5
    assert md.count("**Expected fix SLA:**") == 5
    items = pd.read_csv(PROCESSED / "content_data_handoff.csv")
    assert len(items) == len(exc) == 21
    assert set(items.owner_team) == {"Content/Data"}
    assert items.sla.notna().all()


@pytest.fixture(scope="module")
def wb():
    return load_workbook(PRODUCT_DOCS / "backlog.xlsx")


def test_backlog_table_has_all_stories(wb):
    ws = wb["Backlog"]
    assert "UserStories" in ws.tables
    t = ws.tables["UserStories"]
    assert t.ref == "A1:N16"
    assert [c.value for c in ws[1]][:13] == ["ID", "Title", "User story", "Acceptance criteria", "Reach", "Impact", "Confidence",
                                            "Effort", "RICE", "Priority", "Points", "Sprint", "Status"]
    assert [ws[f"A{r}"].value for r in range(2, 17)] == [s["id"] for s in STORIES]


def test_rice_is_a_live_formula_matching_backlog(wb):
    ws = wb["Backlog"]
    for r, s in zip(range(2, 17), STORIES):
        assert ws[f"I{r}"].value == f"=E{r}*F{r}*G{r}/H{r}"
        assert ws[f"J{r}"].value.startswith("=RANK(")
        e, f, g, h = (ws[f"{c}{r}"].value for c in "EFGH")
        assert round(e * f * g / h, 1) == s["rice"]


def test_conditional_formatting_and_summary_countifs(wb):
    ws = wb["Backlog"]
    ranges = [str(cf.sqref) for cf in ws.conditional_formatting]
    assert "I2:I16" in ranges
    sm = wb["Summary"]
    formulas = [c.value for row in sm.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith("=")]
    assert sum("COUNTIFS(" in f for f in formulas) >= 7
    # what the COUNTIFS cells must evaluate to, from the same data
    sprints = pd.Series([f"Sprint {s['sprint']}" if s["sprint"] else "Backlog" for s in STORIES]).value_counts().to_dict()
    assert sprints == {"Sprint 2": 8, "Sprint 1": 6, "Backlog": 1}
    assert [sm[f"A{r}"].value for r in (4, 5, 6)] == ["Sprint 1", "Sprint 2", "Backlog"]


def test_workbook_author(wb):
    assert wb.properties.creator == "Sinchana H M"
    assert wb.properties.lastModifiedBy == "Sinchana H M"


@pytest.fixture(scope="module")
def deck():
    return Presentation(PRODUCT_DOCS / "sprint_review.pptx")


def test_deck_has_seven_slides_with_expected_titles(deck):
    assert len(deck.slides) == 7
    titles = [next(sh.text_frame.text for sh in s.shapes if sh.has_text_frame and sh.text_frame.text.strip()) for s in deck.slides]
    for want, got in zip(["Sprint review", "What advisors told us", "Prioritised stories", "Demo", "Quality", "Known issues", "Next steps"], titles):
        assert got.startswith(want)


def test_deck_charts_screenshots_and_tables(deck):
    pics = [sum(1 for sh in s.shapes if sh.shape_type == 13) for s in deck.slides]
    assert pics[1] == 2 and pics[3] == 2           # feedback + usage charts; alert + proposal screenshots
    tables = [sum(1 for sh in s.shapes if sh.has_table) for s in deck.slides]
    assert tables[2] == tables[4] == tables[5] == 1
    rice = deck.slides[2].shapes
    tbl = next(sh.table for sh in rice if sh.has_table)
    assert len(tbl.rows) == 6
    assert tbl.cell(1, 1).text == sorted(STORIES, key=lambda s: -s["rice"])[0]["id"]


def test_deck_shapes_inside_slide(deck):
    W, H = deck.slide_width, deck.slide_height
    for i, s in enumerate(deck.slides, 1):
        for sh in s.shapes:
            assert sh.left >= 0 and sh.top >= 0, (i, sh.name)
            assert sh.left + sh.width <= W and sh.top + sh.height <= H, (i, sh.name)


def test_deck_author_metadata(deck):
    assert deck.core_properties.author == "Sinchana H M"
    assert deck.core_properties.last_modified_by == "Sinchana H M"
