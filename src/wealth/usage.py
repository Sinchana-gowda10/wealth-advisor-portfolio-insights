"""Product usage analytics: synthetic event log + adoption, funnel and time-to-proposal.

generate()  -> data/usage/usage_events.csv (~20k events, Jun-Nov 2026, the legacy workflow
               before drift alerts existed: drift is found via a buried "drift report" page
               and proposals are built manually).
analyze()   -> data/processed/usage_metrics.json, docs/product/usage_insights.md, charts.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from .config import IMG, PROCESSED, PRODUCT_DOCS, RAW, SEED, USAGE

START, END = pd.Timestamp("2026-06-01"), pd.Timestamp("2026-11-30 23:59")
FUNNEL = ["session_start", "view_book_overview", "view_household", "view_drift_report",
          "proposal_started", "proposal_completed", "proposal_exported"]
FEATURES = ["view_book_overview", "search_household", "view_household", "view_performance",
            "view_drift_report", "proposal_started", "proposal_completed", "proposal_exported", "view_help"]


def generate(seed: int = SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed + 11)
    hh = pd.read_csv(RAW / "households.csv")
    books = hh.groupby("advisor_id").household_id.apply(list).to_dict()
    advisors = sorted(books)
    activity = rng.gamma(4.0, 1.0, len(advisors))
    activity = activity / activity.mean() * 4.4          # sessions per week on average
    days = (END.normalize() - START).days + 1
    rows = []
    sid = 0
    for adv, rate in zip(advisors, activity):
        n_sessions = rng.poisson(rate * days / 7)
        drift_affinity = rng.beta(1.2, 9)                   # how often this advisor opens the drift report
        for _ in range(n_sessions):
            sid += 1
            s = f"S{sid:06d}"
            t = START + pd.Timedelta(days=int(rng.integers(0, days))) + pd.Timedelta(
                hours=float(rng.uniform(7.5, 18)))
            ev = []

            def add(name, h=None, dt_min=None):
                nonlocal t
                t = t + pd.Timedelta(minutes=float(dt_min if dt_min is not None else rng.uniform(0.2, 3)))
                ev.append((s, adv, t, name, h))

            add("session_start", dt_min=0)
            if rng.random() < 0.93:
                add("view_book_overview")
            if rng.random() < 0.35:
                add("search_household")
            if rng.random() < 0.74:
                for _ in range(rng.integers(1, 4)):
                    h = rng.choice(books[adv])
                    add("view_household", h)
                    if rng.random() < 0.45:
                        add("view_performance", h)
                    started = False
                    if rng.random() < drift_affinity:
                        add("view_drift_report", h)
                        started = rng.random() < 0.55
                    elif rng.random() < 0.03:
                        started = True
                    if started:
                        add("proposal_started", h)
                        if rng.random() < 0.58:
                            add("proposal_completed", h, dt_min=float(rng.lognormal(np.log(42), 0.45)))
                            if rng.random() < 0.82:
                                add("proposal_exported", h)
            if rng.random() < 0.04:
                add("view_help")
            add("session_end")
            rows.extend(ev)
    df = pd.DataFrame(rows, columns=["session_id", "advisor_id", "timestamp", "event_name", "household_id"])
    df = df.sort_values(["timestamp", "session_id"]).reset_index(drop=True)
    df.insert(0, "event_id", [f"E{i + 1:06d}" for i in range(len(df))])
    df["timestamp"] = df.timestamp.dt.strftime("%Y-%m-%d %H:%M:%S")
    return df


def analyze(ev: pd.DataFrame, households_with_alerts: set[str] | None = None) -> dict:
    ev = ev.copy()
    ev["ts"] = pd.to_datetime(ev.timestamp)
    sessions = ev.session_id.nunique()
    # funnel: share of sessions reaching each step
    reached = {s: int(ev.loc[ev.event_name == s, "session_id"].nunique()) for s in FUNNEL}
    funnel = []
    prev = None
    for s in FUNNEL:
        n = reached[s]
        funnel.append({"step": s, "sessions": n, "pct_of_sessions": round(n / sessions, 4),
                       "step_conversion": None if prev is None else round(n / prev, 4)})
        prev = n
    # proposals: pair start -> completion within a session and household
    st = ev.loc[ev.event_name == "proposal_started", ["session_id", "household_id", "ts"]]
    co = ev.loc[ev.event_name == "proposal_completed", ["session_id", "household_id", "ts"]]
    pairs = st.merge(co, on=["session_id", "household_id"], how="left", suffixes=("_s", "_c"))
    pairs["minutes"] = (pairs.ts_c - pairs.ts_s).dt.total_seconds() / 60
    done = pairs.dropna(subset=["minutes"])
    ttp = done.minutes
    # adoption in the last 30 days
    last30 = ev.loc[ev.ts >= END.normalize() - pd.Timedelta(days=29)]
    active30 = last30.advisor_id.nunique()
    adoption = {f: round(last30.loc[last30.event_name == f, "advisor_id"].nunique() / active30, 4) for f in FEATURES}
    session_share = {f: round(ev.loc[ev.event_name == f, "session_id"].nunique() / sessions, 4) for f in FEATURES}
    wk = ev.assign(week=ev.ts.dt.to_period("W-SUN").dt.start_time.dt.strftime("%Y-%m-%d"))
    wau = wk.groupby("week").advisor_id.nunique()
    per_adv = ev.loc[ev.event_name == "session_start"].groupby("advisor_id").size()
    out = {
        "events": int(len(ev)), "sessions": int(sessions), "advisors": int(ev.advisor_id.nunique()),
        "period": [str(ev.ts.min().date()), str(ev.ts.max().date())],
        "event_counts": ev.event_name.value_counts().to_dict(),
        "funnel": funnel,
        "proposals_started": int(len(pairs)), "proposals_completed": int(len(done)),
        "proposal_abandon_rate": round(1 - len(done) / len(pairs), 4),
        "time_to_proposal_min": {"median": round(float(ttp.median()), 1), "p75": round(float(ttp.quantile(0.75)), 1),
                                 "p90": round(float(ttp.quantile(0.9)), 1), "mean": round(float(ttp.mean()), 1)},
        "drift_report_to_proposal": round(reached["proposal_started"] / reached["view_drift_report"], 4),
        "household_to_drift_report": round(reached["view_drift_report"] / reached["view_household"], 4),
        "adoption_last30_advisors": adoption, "active_advisors_last30": int(active30),
        "session_share": session_share,
        "wau": wau.to_dict(), "wau_mean": round(float(wau.iloc[1:-1].mean()), 1),
        "sessions_per_advisor_week": round(float(per_adv.mean() / 26), 2),
        "advisors_never_opened_drift_report": int(len(set(ev.advisor_id) - set(ev.loc[ev.event_name == "view_drift_report", "advisor_id"]))),
    }
    if households_with_alerts is not None:
        last90 = ev.loc[(ev.ts >= END.normalize() - pd.Timedelta(days=89)) & (ev.event_name == "proposal_completed")]
        got = set(last90.household_id.dropna()) & households_with_alerts
        out["alert_households"] = len(households_with_alerts)
        out["alert_households_with_proposal_90d"] = len(got)
        out["alert_households_proposal_coverage_90d"] = round(len(got) / len(households_with_alerts), 4)
    return out, ttp


def _charts(m: dict, ttp: pd.Series) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    IMG.mkdir(parents=True, exist_ok=True)
    labels = {"session_start": "Session", "view_book_overview": "Book overview", "view_household": "Household view",
              "view_drift_report": "Drift report", "proposal_started": "Proposal started",
              "proposal_completed": "Proposal completed", "proposal_exported": "Proposal exported"}
    f = m["funnel"]
    fig, ax = plt.subplots(figsize=(9, 3.8))
    names = [labels[x["step"]] for x in f][::-1]
    vals = [x["sessions"] for x in f][::-1]
    ax.barh(names, vals, color="#257de0", edgecolor="white", linewidth=2)
    for i, x in enumerate(f[::-1]):
        conv = "" if x["step_conversion"] is None else f"  ({x['step_conversion']:.0%} of previous)"
        ax.text(x["sessions"] + 30, i, f"{x['sessions']:,}{conv}", va="center", fontsize=8.5, color="#191919")
    ax.set_xlim(0, max(vals) * 1.45)
    ax.set_xlabel("Sessions reaching step")
    ax.set_title("Session funnel, Jun-Nov 2026 (legacy workflow)", loc="left", fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(IMG / "usage_funnel.png", dpi=130); plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 3.2))
    ax.hist(ttp, bins=24, color="#257de0", edgecolor="white", linewidth=1.5)
    ax.axvline(m["time_to_proposal_min"]["median"], color="#191919", linewidth=1, linestyle="--")
    ax.annotate(f"median {m['time_to_proposal_min']['median']:.0f} min", (m["time_to_proposal_min"]["median"], ax.get_ylim()[1] * 0.9),
                xytext=(6, 0), textcoords="offset points", fontsize=9)
    ax.set_xlabel("Minutes from proposal started to completed")
    ax.set_ylabel("Proposals")
    ax.set_title("Time to proposal (completed proposals, n=%d)" % len(ttp), loc="left", fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(IMG / "usage_time_to_proposal.png", dpi=130); plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 3.2))
    w = m["wau"]
    ax.plot(range(len(w)), list(w.values()), color="#257de0", linewidth=2, marker="o", markersize=3)
    ax.set_xticks(range(0, len(w), 4), [list(w)[i] for i in range(0, len(w), 4)], fontsize=8, rotation=45)
    ax.set_ylim(0, 31)
    ax.set_ylabel("Active advisors")
    ax.set_title("Weekly active advisors (of 30)", loc="left", fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(IMG / "usage_wau.png", dpi=130); plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 3.6))
    ad = m["adoption_last30_advisors"]
    names = list(ad)[::-1]
    ax.barh(names, [ad[n] * 100 for n in names], color="#257de0", edgecolor="white", linewidth=2)
    for i, n in enumerate(names):
        ax.text(ad[n] * 100 + 1, i, f"{ad[n]:.0%}", va="center", fontsize=8.5)
    ax.set_xlim(0, 112)
    ax.set_xlabel("% of active advisors using feature, last 30 days")
    ax.set_title("Feature adoption", loc="left", fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(IMG / "usage_adoption.png", dpi=130); plt.close(fig)


def write_markdown(m: dict) -> str:
    f = {x["step"]: x for x in m["funnel"]}
    t = m["time_to_proposal_min"]
    L = ["# Product usage insights", "",
         f"Source: `data/usage/usage_events.csv`, {m['events']:,} events, {m['sessions']:,} sessions, {m['advisors']} advisors, "
         f"{m['period'][0]} to {m['period'][1]}. This is the legacy workflow before drift alerts: advisors find drift via a "
         "separate drift report page and build proposals manually. Synthetic data, fictional platform.", "",
         "## Engagement", "",
         f"- Weekly active advisors average **{m['wau_mean']}** of 30 (full weeks only); {m['sessions_per_advisor_week']} sessions per advisor per week.",
         f"- {m['active_advisors_last30']} advisors were active in the last 30 days.", "",
         "![Weekly active advisors](../img/usage_wau.png)", "",
         "## Feature adoption (last 30 days, % of active advisors)", "",
         "| Feature | Advisors using | Share of all sessions (Jun-Nov) |", "|---|---:|---:|"]
    for k, v in m["adoption_last30_advisors"].items():
        L.append(f"| {k} | {v:.0%} | {m['session_share'][k]:.1%} |")
    L += ["", "![Adoption](../img/usage_adoption.png)", "",
          "## Funnel: session to exported proposal", "",
          "A session counts at a step if it contains that event; a few proposals start from the household page without the drift report.", "",
          "| Step | Sessions | % of sessions | Conversion from previous step |", "|---|---:|---:|---:|"]
    for x in m["funnel"]:
        conv = "-" if x["step_conversion"] is None else f"{x['step_conversion']:.1%}"
        L.append(f"| {x['step']} | {x['sessions']:,} | {x['pct_of_sessions']:.1%} | {conv} |")
    L += ["", "![Funnel](../img/usage_funnel.png)", "",
          "## Time to proposal", "",
          f"- {m['proposals_started']} proposals started, {m['proposals_completed']} completed: **{m['proposal_abandon_rate']:.0%} abandoned**.",
          f"- Completed proposals took a median **{t['median']:.0f} minutes** (p75 {t['p75']:.0f}, p90 {t['p90']:.0f}).", "",
          "![Time to proposal](../img/usage_time_to_proposal.png)", "",
          "## Key drop-offs", "",
          f"1. **Household view to drift report: {m['household_to_drift_report']:.1%}.** Only {f['view_drift_report']['pct_of_sessions']:.1%} of sessions ever reach drift; "
          + (f"{m['advisors_never_opened_drift_report']} advisors never opened the drift report in six months." if m['advisors_never_opened_drift_report'] else "Every advisor has opened it, but rarely."),
          f"2. **Proposal started to completed: {f['proposal_completed']['step_conversion']:.1%}.** {m['proposal_abandon_rate']:.0%} of proposals are abandoned, "
          f"and the ones that finish take a median {t['median']:.0f} minutes."]
    if "alert_households" in m:
        L.append(f"3. **Coverage gap.** {m['alert_households']} households are outside their model band today (5 pp threshold), "
                 f"but only {m['alert_households_with_proposal_90d']} of them ({m['alert_households_proposal_coverage_90d']:.1%}) "
                 "received a completed proposal in the last 90 days.")
    L += ["", "## So what", "",
          "Drift is found too rarely (it lives on a page few advisors open) and acted on too slowly (manual proposals). "
          "Moving drift onto the book overview as alerts and generating the proposal in one click attacks both drop-offs. "
          "These numbers are the baselines for the success metrics in `PRD_drift_alerts.md`.", ""]
    return "\n".join(L)


def main(households_with_alerts: set[str] | None = None) -> dict:
    USAGE.mkdir(parents=True, exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    ev = generate()
    ev.to_csv(USAGE / "usage_events.csv", index=False, lineterminator="\n")
    if households_with_alerts is None:
        p = PROCESSED / "household_metrics.csv"
        if p.exists():
            hm = pd.read_csv(p)
            households_with_alerts = set(hm.loc[hm.alert_count > 0, "household_id"])
    m, ttp = analyze(ev, households_with_alerts)
    (PROCESSED / "usage_metrics.json").write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8", newline="\n")
    _charts(m, ttp)
    (PRODUCT_DOCS / "usage_insights.md").write_text(write_markdown(m), encoding="utf-8", newline="\n")
    print({k: m[k] for k in ["events", "sessions", "proposal_abandon_rate", "time_to_proposal_min", "household_to_drift_report"]})
    print(m.get("alert_households"), m.get("alert_households_with_proposal_90d"))
    return m


if __name__ == "__main__":
    main()
