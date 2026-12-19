"""Product artifacts for v1.1.0, built from the processed data.

  docs/product/content_data_handoff.md  21 data-quality exceptions handed off to the Content/Data team
  docs/product/backlog.xlsx             15 user stories as an Excel Table with RICE formulas (openpyxl)
  docs/product/sprint_review.pptx       7-slide sprint review deck (python-pptx)

Usage: python -m wealth.artifacts
"""
from __future__ import annotations

import json
import re
from datetime import datetime

import pandas as pd

from .config import DOCS, IMG, PROCESSED, PRODUCT_DOCS, QUALITY, RAW, ROOT

AUTHOR = "Sinchana H M"
TYPE_INFO = {
    # check: (title, owner team, SLA, why it matters, handoff note template)
    "RECON_BREAK": ("Reconciliation breaks", "Content/Data", "1 business day",
                    "Positions do not add up to the custodian total, so drift and trades for the household may be wrong.",
                    "Please reconcile {ids} against the custodian statement for 2026-11-30 and either correct the positions "
                    "or confirm the custodian total. Until fixed, advisors are told to confirm with operations before trading."),
    "MISSING_PRICE_ASOF": ("Missing prices at the as-of date", "Content/Data", "1 business day",
                           "The 2026-11-30 valuation uses the prior month-end price, so household values, drift and suggested trades may be off (KI-04).",
                           "Please load the 2026-11-30 closing prices for {ids} from the pricing vendor and re-run the month-end valuation. "
                           "Proposals for affected households should not be sent until the price is confirmed."),
    "MISSING_PRICE_HIST": ("Missing historical prices", "Content/Data", "5 business days",
                           "Only history is affected (returns for that month); current values and trades are not (KI-01).",
                           "Please backfill the missing month-end prices for {ids} so that historical returns are complete. "
                           "No impact on current proposals."),
    "STALE_PRICE": ("Stale prices", "Content/Data", "2 business days",
                    "The price has not moved for 4 month-ends, so the security's weight and the household drift may be misstated.",
                    "Please confirm whether {ids} are still priced by the vendor (suspended, delisted or feed mapping error) and supply "
                    "current prices or a fair-value price."),
    "UNMAPPED_SEC": ("Unmapped securities", "Content/Data", "2 business days",
                     "The position is shown as Unclassified and left out of drift and trades (KI-02).",
                     "Please add {ids} to the security master with asset class, sector, region and income yield. They arrived as in-kind "
                     "transfers in the 2026-11-30 custodian file."),
}


def _bucket(row) -> str:
    if row.check == "MISSING_PRICE":
        return "MISSING_PRICE_ASOF" if row.severity == "High" else "MISSING_PRICE_HIST"
    return row.check


def handoff_items() -> pd.DataFrame:
    exc = pd.read_csv(QUALITY / "exceptions.csv")
    pos = pd.read_csv(RAW / "holdings.csv").merge(pd.read_csv(RAW / "accounts.csv"), on="account_id")
    hm = pd.read_csv(PROCESSED / "household_metrics.csv").set_index("household_id")
    rows = []
    for e in exc.itertuples():
        if e.check == "RECON_BREAK":
            p = pos.loc[pos.account_id == e.entity_id]
            value = abs(float(re.search(r"diff ([-+][\d,\.]+)", e.detail).group(1).replace(",", "")))
            value_label = "break amount"
        else:
            p = pos.loc[pos.security_id == e.entity_id]
            value = float(p.market_value.sum())
            value_label = "position value"
        hhs = sorted(p.household_id.unique())
        b = _bucket(e)
        rows.append({"exception_id": e.exception_id, "type": b, "severity": e.severity, "entity_id": e.entity_id, "detail": e.detail,
                     "households": len(hhs), "alerting_households": int(sum(hm.loc[h, "alert_count"] > 0 for h in hhs)),
                     "value": round(value, 2), "value_label": value_label, "owner_team": TYPE_INFO[b][1], "sla": TYPE_INFO[b][2]})
    return pd.DataFrame(rows)


def write_handoff(items: pd.DataFrame) -> str:
    order = ["RECON_BREAK", "MISSING_PRICE_ASOF", "UNMAPPED_SEC", "STALE_PRICE", "MISSING_PRICE_HIST"]
    L = ["# Content/Data handoff: data-quality exceptions", "",
         f"Source: `data/quality/exceptions.csv` (as of 2026-11-30). **{len(items)} exceptions** in {items.type.nunique()} groups, "
         "all owned by the **Content/Data** team (security master, pricing and custodian data). Product tracks them; "
         "Engineering owns the app-side mitigations in `known_issues.md`.", "",
         "SLA is the expected time to fix after handoff, in business days, set by severity and by whether current proposals are affected.", "",
         "## Summary", "",
         "| Group | Exceptions | Severity | Households affected | Of which alerting | Value at risk | Owner team | Fix SLA |",
         "|---|---:|---|---:|---:|---:|---|---|"]
    for b in order:
        g = items.loc[items.type == b]
        L.append(f"| {TYPE_INFO[b][0]} | {len(g)} | {'/'.join(sorted(g.severity.unique()))} | {g.households.sum()} | "
                 f"{g.alerting_households.sum()} | ${g.value.sum():,.2f} | {TYPE_INFO[b][1]} | {TYPE_INFO[b][2]} |")
    L += [f"| **Total** | **{len(items)}** | | | | | | |", "",
          "Household counts are summed per exception; a household holding two affected securities is counted twice.", ""]
    for b in order:
        g = items.loc[items.type == b]
        title, team, sla, why, note = TYPE_INFO[b]
        L += [f"## {title} ({len(g)})", "", f"**Impact:** {why}", "", f"**Owner team:** {team} | **Expected fix SLA:** {sla}", "",
              "| ID | Entity | Detail | Households | Alerting | Value |", "|---|---|---|---:|---:|---:|"]
        for r in g.itertuples():
            L.append(f"| {r.exception_id} | {r.entity_id} | {r.detail} | {r.households} | {r.alerting_households} | ${r.value:,.2f} ({r.value_label}) |")
        L += ["", "**Handoff note (text for the Content/Data team):**", "",
              "> " + note.format(ids=", ".join(f"{r.entity_id} ({r.exception_id})" for r in g.itertuples())), ""]
    return "\n".join(L)


# ------------------------------------------------------------------ Excel backlog
def build_backlog_xlsx(path) -> dict:
    from openpyxl import Workbook
    from openpyxl.formatting.rule import ColorScaleRule, DataBarRule
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.table import Table, TableStyleInfo
    from openpyxl.workbook.properties import CalcProperties

    S = json.loads((PROCESSED / "backlog.json").read_text(encoding="utf-8"))["stories"]
    wb = Workbook()
    ws = wb.active
    ws.title = "Backlog"
    headers = ["ID", "Title", "User story", "Acceptance criteria", "Reach", "Impact", "Confidence", "Effort",
               "RICE", "Priority", "Points", "Sprint", "Status", "Reach source"]
    ws.append(headers)
    n = len(S)
    last = n + 1
    for i, s in enumerate(S, start=2):
        ws.append([s["id"], s["title"], s["story"], "\n".join(f"{k}. {a}" for k, a in enumerate(s["ac"], 1)),
                   s["reach"], s["impact"], s["conf"], s["effort"],
                   f"=E{i}*F{i}*G{i}/H{i}", f"=RANK(I{i},$I$2:$I${last},0)", s["points"],
                   f"Sprint {s['sprint']}" if s["sprint"] else "Backlog", "Done" if s["sprint"] else "Not started", s["reach_src"]])
    ref = f"A1:N{last}"
    t = Table(displayName="UserStories", ref=ref)
    t.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
    ws.add_table(t)  # Excel Tables carry their own header filter buttons
    widths = [8, 34, 60, 80, 8, 8, 11, 8, 8, 9, 8, 10, 12, 50]
    for col, w in zip("ABCDEFGHIJKLMN", widths):
        ws.column_dimensions[col].width = w
    for row in ws.iter_rows(min_row=2, max_row=last):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    for r in range(2, last + 1):
        ws[f"G{r}"].number_format = "0%"
        ws[f"I{r}"].number_format = "0.0"
    ws.freeze_panes = "C2"
    ws.conditional_formatting.add(f"I2:I{last}", ColorScaleRule(start_type="min", start_color="F8F9FB", mid_type="percentile",
                                                               mid_value=50, mid_color="9DC8F7", end_type="max", end_color="1B64BE"))
    ws.conditional_formatting.add(f"I2:I{last}", DataBarRule(start_type="num", start_value=0, end_type="max", color="257DE0"))

    sm = wb.create_sheet("Summary")
    sm["A1"] = "Backlog summary (live formulas over the UserStories table on the Backlog sheet)"
    sm["A1"].font = Font(bold=True, size=12)
    sm.append([])
    sm.append(["Sprint", "Done", "Not started", "Stories", "Story points", "Avg RICE"])
    hdr = 3
    for c in sm[hdr]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1757AC")
    rng = lambda col: f"Backlog!${col}$2:${col}${last}"
    labels = ["Sprint 1", "Sprint 2", "Backlog"]
    for k, lab in enumerate(labels):
        r = hdr + 1 + k
        sm.append([lab,
                   f'=COUNTIFS({rng("L")},A{r},{rng("M")},"Done")',
                   f'=COUNTIFS({rng("L")},A{r},{rng("M")},"Not started")',
                   f'=COUNTIFS({rng("L")},A{r})',
                   f'=SUMIFS({rng("K")},{rng("L")},A{r})',
                   f'=IFERROR(AVERAGEIFS({rng("I")},{rng("L")},A{r}),0)'])
    tot = hdr + 1 + len(labels)
    sm.append(["Total", f"=SUM(B{hdr + 1}:B{tot - 1})", f"=SUM(C{hdr + 1}:C{tot - 1})", f"=SUM(D{hdr + 1}:D{tot - 1})",
               f"=SUM(E{hdr + 1}:E{tot - 1})", f"=AVERAGE({rng('I')})"])
    for c in sm[tot]:
        c.font = Font(bold=True)
    sm.append([])
    sm.append(["Top story by RICE", f'=INDEX({rng("B")},MATCH(MAX({rng("I")}),{rng("I")},0))'])
    sm.append(["Stories with RICE >= 10", f'=COUNTIFS({rng("I")},">=10")'])
    for r in range(hdr + 1, tot + 1):
        sm[f"F{r}"].number_format = "0.0"
    for col, w in zip("ABCDEF", [24, 10, 12, 10, 13, 10]):
        sm.column_dimensions[col].width = w
    sm.column_dimensions["B"].width = 34

    wb.properties.creator = AUTHOR
    wb.properties.lastModifiedBy = AUTHOR
    wb.properties.title = "Portfolio Insights backlog (RICE)"
    wb.calculation = CalcProperties(fullCalcOnLoad=True)
    wb.save(path)
    return {"rows": n, "rice_formula": "=E{r}*F{r}*G{r}/H{r}", "summary_formulas": sum(1 for row in sm.iter_rows() for c in row
                                                                                       if isinstance(c.value, str) and c.value.startswith("="))}


# ------------------------------------------------------------------ sprint review deck
def build_deck(path, items: pd.DataFrame) -> int:
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.util import Emu, Inches, Pt

    ps = json.loads((PROCESSED / "portfolio_summary.json").read_text(encoding="utf-8"))
    um = json.loads((PROCESSED / "usage_metrics.json").read_text(encoding="utf-8"))
    fb = json.loads((PROCESSED / "feedback_themes.json").read_text(encoding="utf-8"))
    S = json.loads((PROCESSED / "backlog.json").read_text(encoding="utf-8"))["stories"]
    tr = (DOCS / "test_results.md").read_text(encoding="utf-8")
    m = re.search(r"Total: (\d+) tests, (\d+) passed, (\d+) failed", tr)
    by_file = re.findall(r"\| `(tests/[^`]+)` \| (\d+) \| (\d+) \| (\d+) \|", tr)
    trace = re.search(r"(\d+) of (\d+) in-scope user stories covered", tr)

    INK, MUTED, ACCENT = RGBColor(0x19, 0x19, 0x19), RGBColor(0x5C, 0x5C, 0x5C), RGBColor(0x17, 0x57, 0xAC)
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    blank = prs.slide_layouts[6]
    W = prs.slide_width

    def text(slide, x, y, w, h, s, size=16, bold=False, color=INK):
        tb = slide.shapes.add_textbox(x, y, w, h)
        tf = tb.text_frame
        tf.word_wrap = True
        lines = s if isinstance(s, list) else [s]
        for k, line in enumerate(lines):
            para = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
            para.text = line
            para.font.size, para.font.bold, para.font.color.rgb = Pt(size), bold, color
            para.space_after = Pt(6)
        return tb

    def header(title, sub=None, n=None):
        s = prs.slides.add_slide(blank)
        bar = s.shapes.add_shape(1, 0, 0, W, Inches(0.12))
        bar.fill.solid(); bar.fill.fore_color.rgb = ACCENT; bar.line.fill.background()
        text(s, Inches(0.6), Inches(0.35), Inches(12), Inches(0.8), title, 30, True)
        if sub:
            text(s, Inches(0.6), Inches(1.05), Inches(12), Inches(0.5), sub, 15, False, MUTED)
        text(s, Inches(0.6), Inches(7.0), Inches(12), Inches(0.4),
             f"Sprint review | Portfolio Insights v1.0.0 | Meridian Wealth Platform (fictional, synthetic data) | {n}/7", 10, False, MUTED)
        return s

    def table(slide, x, y, w, rows, col_w, size=12):
        shp = slide.shapes.add_table(len(rows), len(rows[0]), x, y, w, Inches(0.4) * len(rows))
        tb = shp.table
        for j, cw in enumerate(col_w):
            tb.columns[j].width = Emu(int(w * cw))
        for i, row in enumerate(rows):
            for j, v in enumerate(row):
                cell = tb.cell(i, j)
                cell.text = str(v)
                for p in cell.text_frame.paragraphs:
                    p.font.size, p.font.bold = Pt(size), i == 0
        return tb

    f = {x["step"]: x for x in um["funnel"]}
    th = fb["themes"][0]
    # 1 goal
    s = header("Sprint review: drift alerts and one-click proposals", "Sprints 1-2 (2 x 2 weeks) | Product Analyst, Meridian Wealth Platform", 1)
    sp = {n: [x for x in S if x["sprint"] == n] for n in (1, 2)}
    text(s, Inches(0.6), Inches(1.9), Inches(12), Inches(4.8), [
        "Goal: surface every drifted household on the screen advisors already use, and turn a drift alert into a client-ready proposal in two clicks.",
        f"Why: {ps['households_with_alerts']} of {ps['households']} households ({ps['alert_rate']:.0%}) are outside their model band, "
        f"holding ${ps['aum_in_alert_households'] / 1e6:,.1f}M of ${ps['total_aum'] / 1e6:,.1f}M AUM.",
        f"Delivered: {len(sp[1]) + len(sp[2])} stories, {sum(x['points'] for x in sp[1])} + {sum(x['points'] for x in sp[2])} story points "
        "(Sprint 1 + Sprint 2), all Done.",
        "Shipped as v1.0.0 on GitHub Pages; this deck covers evidence, demo, quality and next steps."], 20)
    # 2 insights
    s = header("What advisors told us and what they did", "Feedback (250 items, TF-IDF + NMF themes) and usage (Jun-Nov 2026 event log)", 2)
    s.shapes.add_picture(str(IMG / "feedback_themes.png"), Inches(0.4), Inches(1.6), width=Inches(6.3))
    s.shapes.add_picture(str(IMG / "usage_funnel.png"), Inches(6.75), Inches(1.6), width=Inches(6.3))
    text(s, Inches(0.6), Inches(5.0), Inches(12.2), Inches(1.9), [
        f"Top theme: {th['theme']} - {th['items']} items ({th['share']:.0%}), {th['negative_pct']:.0%} negative, rising "
        f"{th['per_month_jan_jun']:.1f} -> {th['per_month_jul_nov']:.1f} items per month.",
        f"Only {f['view_drift_report']['pct_of_sessions']:.1%} of {um['sessions']:,} sessions reach drift; {um['proposal_abandon_rate']:.0%} of proposals "
        f"abandoned; median {um['time_to_proposal_min']['median']:.0f} min to complete; {um['alert_households_proposal_coverage_90d']:.1%} of drifted "
        "households got a proposal in 90 days."], 15)
    # 3 RICE top 5
    s = header("Prioritised stories: RICE top 5", "RICE = Reach x Impact x Confidence / Effort; reach measured from usage, feedback and portfolio data", 3)
    top = sorted(S, key=lambda x: -x["rice"])[:5]
    table(s, Inches(0.6), Inches(1.7), Inches(12.1),
          [["Rank", "ID", "Story", "Reach", "Impact", "Conf.", "Effort", "RICE", "Sprint"]] +
          [[k, x["id"], x["title"], x["reach"], x["impact"], f"{x['conf']:.0%}", x["effort"], x["rice"], x["sprint"] or "Backlog"]
           for k, x in enumerate(top, 1)], [0.06, 0.07, 0.43, 0.07, 0.07, 0.07, 0.07, 0.07, 0.09], 14)
    text(s, Inches(0.6), Inches(4.6), Inches(12), Inches(1.5),
         ["Full backlog with live RICE formulas: docs/product/backlog.xlsx (15 stories).",
          "US-15 tax-aware rebalancing stays in the backlog (needs cost-basis data)."], 15, False, MUTED)
    # 4 demo
    s = header("Demo: drift alert to client-ready proposal in 2 clicks", "Drift alerts list (left) and the generated rebalance proposal (right)", 4)
    shots = DOCS / "img" / "screenshots"
    s.shapes.add_picture(str(shots / "02_drift_alerts.png"), Inches(0.4), Inches(1.6), width=Inches(6.2))
    s.shapes.add_picture(str(shots / "04_rebalance_proposal.png"), Inches(6.75), Inches(1.6), width=Inches(6.2))
    text(s, Inches(0.6), Inches(5.65), Inches(12), Inches(1.2), [
        f"Executing every generated proposal leaves {ps['alerts_remaining_after_proposals']} of {ps['households_with_alerts']} households outside the band "
        f"(largest residual {ps['max_abs_drift_after_proposals'] * 100:.1f} pp). Buys equal sells; trades under $250 skipped."], 15)
    # 5 tests
    s = header("Quality: test results", "pytest + Playwright, run locally and in GitHub Actions on every push", 5)
    table(s, Inches(0.6), Inches(1.7), Inches(7.2), [["Test file", "Passed", "Failed", "Skipped"]] + [list(r) for r in by_file],
          [0.55, 0.15, 0.15, 0.15], 14)
    text(s, Inches(8.2), Inches(1.7), Inches(4.6), Inches(4.5), [
        f"{m.group(1)} tests: {m.group(2)} passed, {m.group(3)} failed.",
        f"Traceability: {trace.group(1)} of {trace.group(2)} in-scope stories covered by tagged tests.",
        "Bugs found in testing and fixed with regression tests: $0.00 trades in the rebalancing engine; '-0.0%' display."], 18)
    # 6 known issues
    s = header("Known issues and owner teams", "Each issue routed to Product, Content/Data or Engineering, with a workaround", 6)
    ki = (PRODUCT_DOCS / "known_issues.md").read_text(encoding="utf-8")
    ki_rows = re.findall(r"^\| (KI-\d+) \| ([^|]+) \| (\w+) \| ([^|]+) \| ([^|]+) \|$", ki, re.M)
    table(s, Inches(0.6), Inches(1.7), Inches(12.1), [["ID", "Issue", "Severity", "Owner team", "Status"]] +
          [[a, b.strip(), c, d.strip(), e.strip()] for a, b, c, d, e in ki_rows], [0.08, 0.5, 0.1, 0.14, 0.18], 13)
    groups = items.groupby("type").size()
    text(s, Inches(0.6), Inches(5.3), Inches(12), Inches(1.4), [
        f"Content/Data handoff: {len(items)} data-quality exceptions in {len(groups)} groups with fix SLAs (docs/product/content_data_handoff.md).",
        f"Most urgent: {int(groups.get('RECON_BREAK', 0))} reconciliation breaks and {int(groups.get('MISSING_PRICE_ASOF', 0))} as-of missing prices (1 business day)."], 15)
    # 7 next steps
    s = header("Next steps", "Proposed for the next two sprints, pending prioritisation", 7)
    text(s, Inches(0.6), Inches(1.8), Inches(12), Inches(5), [
        "1. Measure launch impact against PRD baselines: proposal coverage of drifted households (19.0% -> 60%), "
        "time to proposal (44 min -> < 5 min), abandonment (36% -> < 15%).",
        "2. Engineering: show only as-of exceptions in the banner (KI-01) and generate fewer, larger trades (KI-03).",
        "3. Content/Data: close the 21 exceptions within SLA, starting with reconciliation breaks and as-of prices.",
        "4. Product: write US-15 tax-aware rebalancing requirements and secure cost-basis data (KI-05).",
        "5. Re-run the feedback synthesis after one quarter to check whether drift-theme negativity falls below 40%."], 19)

    prs.core_properties.author = AUTHOR
    prs.core_properties.last_modified_by = AUTHOR
    prs.core_properties.title = "Sprint review: drift alerts and one-click proposals"
    prs.core_properties.created = prs.core_properties.modified = datetime(2026, 12, 19, 12, 0, 0)
    prs.save(path)
    return len(prs.slides)


def main() -> None:
    items = handoff_items()
    (PRODUCT_DOCS / "content_data_handoff.md").write_text(write_handoff(items), encoding="utf-8", newline="\n")
    items.to_csv(PROCESSED / "content_data_handoff.csv", index=False, lineterminator="\n")
    info = build_backlog_xlsx(PRODUCT_DOCS / "backlog.xlsx")
    slides = build_deck(PRODUCT_DOCS / "sprint_review.pptx", items)
    print(json.dumps({"handoff_items": len(items), "groups": items.groupby("type").size().to_dict(), **info, "slides": slides}))


if __name__ == "__main__":
    main()
