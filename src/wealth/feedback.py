"""Advisor feedback: synthetic dataset + local NLP theme discovery.

1. generate()  writes data/feedback/advisor_feedback.csv (~250 items: survey comments,
   support tickets, interview notes). The latent theme used to write each item is NOT
   saved in the CSV; the pipeline has to rediscover it.
2. analyze()   TF-IDF (1-2 grams) + NMF topics, a small sentiment lexicon cross-check,
   theme sizes / sentiment / quotes / monthly trend -> data/processed/feedback_themes.json
   and docs/product/feedback_insights.md (+ charts).
"""
from __future__ import annotations

import json
import re

import numpy as np
import pandas as pd
from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import TfidfVectorizer

from .config import FEEDBACK, IMG, PROCESSED, PRODUCT_DOCS, SEED

N_ITEMS = 250
N_TOPICS = 12  # over-segment, then merge topics that map to the same named theme

# latent theme -> (product area, base weight, weight drift per month, sentiment mix N/Neu/P, templates)
THEMES = {
    "drift": ("Rebalancing", 0.20, +0.012, (0.75, 0.20, 0.05), [
        "I have no way to see which households have drifted from their model until quarterly review.",
        "Finding drifted accounts means exporting holdings to a spreadsheet and comparing to the model by hand.",
        "We need drift alerts. Clients sat {n} points overweight equity for months before anyone noticed.",
        "Allocation drift is invisible on the book view; I only catch it when a client calls.",
        "Please flag households that are outside their model band so I can rebalance before the review meeting.",
        "Rebalancing takes me most of a day because I check drift account by account.",
        "Drift against the model portfolio should be on the dashboard, not buried in a report.",
        "Cash keeps building up from deposits and nobody notices the drift until the allocation is way off model.",
        "A drift threshold alert by asset class would save hours of manual rebalancing checks.",
        "I want to sort my households by how far they drifted from the target allocation.",
    ]),
    "proposal": ("Proposals", 0.17, +0.004, (0.70, 0.25, 0.05), [
        "Building a rebalance proposal takes {m} minutes because I copy trades into a spreadsheet template.",
        "The proposal workflow times out and I lose the trades I entered.",
        "Creating a client proposal requires too many steps; I abandon it and do it in a spreadsheet.",
        "Proposal generation should suggest the trades automatically instead of me calculating them.",
        "It takes too long to go from spotting an issue to a client-ready proposal with suggested trades.",
        "Our compliance team wants proposals in a standard format but every advisor builds their own spreadsheet.",
        "I started a proposal, got pulled away, and had to start the proposal again from scratch.",
        "Suggested trades in the proposal would cut my prep time for client meetings in half.",
    ]),
    "performance": ("Performance reporting", 0.15, 0.0, (0.45, 0.40, 0.15), [
        "Clients ask why their return differs from the benchmark and I cannot explain the time-weighted return.",
        "Performance page shows returns but not since inception versus the benchmark.",
        "I need YTD and one year performance next to the benchmark for every household.",
        "Is the performance number time-weighted or money-weighted? The screen does not say.",
        "Benchmark comparison for performance would help explain market moves to clients.",
        "Risk numbers like volatility and drawdown are missing from the performance view.",
        "Performance charts look good but the benchmark line uses a different period.",
    ]),
    "data": ("Data quality", 0.14, -0.003, (0.80, 0.18, 0.02), [
        "Prices for some funds look stale; the value did not change for {k} months.",
        "Account totals do not match the custodian statement and I have to reconcile manually.",
        "A transferred-in position shows as unknown with no asset class, so the allocation is wrong.",
        "Missing prices make the household value jump around between month-ends.",
        "I found a reconciliation break between positions and the account total again this month.",
        "Stale pricing on a bond fund made the household look underweight fixed income.",
        "The custodian feed was late and prices were missing for the month-end valuation.",
    ]),
    "navigation": ("Navigation and speed", 0.13, -0.002, (0.60, 0.30, 0.10), [
        "The household page loads slowly and search does not find clients by last name.",
        "Too many clicks to get from the book overview to a single household.",
        "Search is slow and the page freezes when I open a large household.",
        "I get lost navigating between accounts and the household summary page.",
        "The page loads slowly every morning when I open my book of business.",
        "Please let me search households and jump straight to the household page.",
    ]),
    "help": ("Help and training", 0.11, 0.0, (0.40, 0.50, 0.10), [
        "New advisors do not know what Sharpe ratio or max drawdown mean; tooltips would help.",
        "There is no glossary, so junior staff ask me what TWR and drift mean.",
        "Onboarding training for the platform is a two hour video; a short in-app tour would be better.",
        "Please add help articles explaining how to read the allocation and model comparison.",
        "I could not find any documentation on how the drift threshold is defined.",
        "A help center with how-to guides would reduce the questions my assistants send me.",
        "Hover definitions on each metric would help me explain numbers to clients.",
    ]),
    "praise": ("General", 0.10, 0.0, (0.02, 0.18, 0.80), [
        "Love the new book overview, the AUM summary is clear and fast.",
        "The household dashboard is great and clients like the clean charts.",
        "Great improvement to the dashboard design, very easy to read.",
        "Really like the overview of my book, it saves me time every week.",
        "Nice clean dashboard, my clients love seeing the charts during meetings.",
    ]),
}
SOURCES = ["In-app survey", "Support ticket", "Advisor interview"]
TIERS = ["Platinum", "Gold", "Silver"]
POS_WORDS = {"love", "great", "like", "clean", "clear", "easy", "fast", "improvement", "saves", "nice", "good", "help", "helps"}
NEG_WORDS = {"no", "not", "cannot", "slow", "slowly", "stale", "missing", "wrong", "lose", "lost", "abandon", "freezes",
             "too", "invisible", "manual", "manually", "break", "late", "jump", "unknown", "never", "times", "hours", "out"}
THEME_LABELS = {  # keyword rules used to name NMF topics in plain English
    "Drift and rebalancing visibility": ["drift", "rebalanc", "model", "overweight", "threshold"],
    "Slow, manual proposal creation": ["proposal", "trades", "spreadsheet", "template"],
    "Performance vs benchmark clarity": ["performance", "benchmark", "return", "ytd", "inception"],
    "Data accuracy (prices, reconciliation)": ["price", "stale", "reconcil", "custodian", "missing"],
    "Navigation, search and speed": ["search", "page", "loads", "slow", "clicks", "navigat"],
    "Help, definitions and onboarding": ["help", "glossary", "tooltip", "onboarding", "training", "definition", "mean"],
    "Positive: dashboard and overview": ["love", "dashboard", "clean", "great", "overview", "like"],
}


def generate(seed: int = SEED, n: int = N_ITEMS) -> tuple[pd.DataFrame, pd.Series]:
    """Return (feedback table, hidden latent theme per row)."""
    rng = np.random.default_rng(seed + 7)
    months = pd.date_range("2026-01-01", "2026-11-01", freq="MS")
    rows, latent = [], []
    keys = list(THEMES)
    for i in range(n):
        mi = int(rng.integers(0, len(months)))
        w = np.array([max(0.01, THEMES[k][1] + THEMES[k][2] * mi) for k in keys])
        k = keys[rng.choice(len(keys), p=w / w.sum())]
        area, _, _, mix, templates = THEMES[k]
        text = rng.choice(templates).format(n=int(rng.integers(6, 15)), m=int(rng.integers(30, 90)), k=int(rng.integers(2, 5)))
        if rng.random() < 0.35:  # some items carry a second sentence from the same theme
            extra = rng.choice([t for t in templates if t != text]).format(n=8, m=45, k=3)
            text = f"{text} {extra}"
        day = int(rng.integers(0, 28))
        rows.append({
            "feedback_id": f"FB{i + 1:04d}",
            "date": (months[mi] + pd.Timedelta(days=day)).strftime("%Y-%m-%d"),
            "source": rng.choice(SOURCES, p=[0.45, 0.40, 0.15]),
            "advisor_id": f"ADV{int(rng.integers(1, 31)):02d}",
            "product_area": area,
            "client_tier": rng.choice(TIERS, p=[0.25, 0.45, 0.30]),
            "sentiment": rng.choice(["Negative", "Neutral", "Positive"], p=mix),
            "text": text,
        })
        latent.append(k)
    df = pd.DataFrame(rows).sort_values(["date", "feedback_id"]).reset_index(drop=True)
    lat = pd.Series(latent, index=[r["feedback_id"] for r in rows]).reindex(df.feedback_id).reset_index(drop=True)
    return df, lat


def lexicon_sentiment(text: str) -> int:
    toks = re.findall(r"[a-z]+", text.lower())
    score = sum(t in POS_WORDS for t in toks) - sum(t in NEG_WORDS for t in toks)
    return 1 if score > 0 else (-1 if score < 0 else 0)


def topic_model(texts: pd.Series, k: int = N_TOPICS, seed: int = SEED):
    vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), min_df=3, sublinear_tf=True)
    X = vec.fit_transform(texts)
    nmf = NMF(n_components=k, random_state=seed, init="nndsvda", solver="mu", max_iter=2000, tol=1e-6)
    W = nmf.fit_transform(X)
    terms = np.array(vec.get_feature_names_out())
    top = [list(terms[np.argsort(c)[::-1][:12]]) for c in nmf.components_]
    return W, top, nmf.components_, terms


def label_topics(top_terms: list[list[str]]) -> list[str]:
    labels = []
    for terms in top_terms:
        scores = {}
        for lab, kws in THEME_LABELS.items():
            scores[lab] = sum((12 - i) for i, t in enumerate(terms) for kw in kws if kw in t)
        best = max(scores, key=scores.get)
        if scores[best] == 0:
            best = "Other: " + ", ".join(terms[:3])
        labels.append(best)  # several NMF topics may map to one theme; they are merged
    return labels


def purity(assigned: pd.Series, latent: pd.Series) -> float:
    ct = pd.crosstab(assigned.values, latent.values)
    return float(ct.max(axis=1).sum() / ct.values.sum())


def analyze(df: pd.DataFrame) -> dict:
    W, top, H, terms = topic_model(df.text)
    labels = label_topics(top)
    df = df.copy()
    df["topic"] = W.argmax(axis=1)
    df["theme"] = [labels[t] for t in df.topic]
    df["topic_weight"] = W.max(axis=1)
    df["lexicon"] = df.text.map(lexicon_sentiment)
    lab_num = df.sentiment.map({"Negative": -1, "Neutral": 0, "Positive": 1})
    polar = lab_num != 0
    agreement = float((np.sign(df.lexicon[polar]) == lab_num[polar]).mean())
    df["month"] = df.date.str[:7]
    themes = []
    for t, g in df.groupby("theme"):
        quotes = g.sort_values("topic_weight", ascending=False).drop_duplicates("text").text.head(3).tolist()
        h1 = round(g[g.month <= "2026-06"].shape[0] / 6, 2)   # avg items per month, Jan-Jun
        h2 = round(g[g.month >= "2026-07"].shape[0] / 5, 2)   # avg items per month, Jul-Nov
        themes.append({
            "theme": t, "items": int(len(g)), "share": round(len(g) / len(df), 4),
            "negative_pct": round(float((g.sentiment == "Negative").mean()), 4),
            "positive_pct": round(float((g.sentiment == "Positive").mean()), 4),
            "net_sentiment": round(float((g.sentiment == "Positive").mean() - (g.sentiment == "Negative").mean()), 4),
            "top_terms": [str(x) for x in terms[np.argsort(H[[i for i, l in enumerate(labels) if l == t]].sum(axis=0))[::-1][:8]]],
            "nmf_topics_merged": int(sum(1 for l in labels if l == t)),
            "advisors": int(g.advisor_id.nunique()),
            "platinum_gold_pct": round(float(g.client_tier.isin(["Platinum", "Gold"]).mean()), 4),
            "per_month_jan_jun": h1, "per_month_jul_nov": h2,
            "monthly": g.groupby("month").size().reindex(sorted(df.month.unique()), fill_value=0).astype(int).to_dict(),
            "quotes": quotes,
        })
    themes.sort(key=lambda x: -x["items"])
    return {"items": int(len(df)), "date_min": df.date.min(), "date_max": df.date.max(),
            "by_source": df.source.value_counts().to_dict(),
            "sentiment": df.sentiment.value_counts().to_dict(),
            "lexicon_agreement": round(agreement, 4), "themes": themes,
            "assignments": df[["feedback_id", "theme"]]}


def _charts(res: dict) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    IMG.mkdir(parents=True, exist_ok=True)
    th = res["themes"][::-1]
    names = [t["theme"] for t in th]
    neg = [t["items"] * t["negative_pct"] for t in th]
    pos = [t["items"] * t["positive_pct"] for t in th]
    neu = [t["items"] - a - b for t, a, b in zip(th, neg, pos)]
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.barh(names, neg, color="#dc3c3d", label="Negative", edgecolor="white", linewidth=2)
    ax.barh(names, neu, left=neg, color="#b9b9b9", label="Neutral", edgecolor="white", linewidth=2)
    ax.barh(names, pos, left=np.add(neg, neu), color="#0aac23", label="Positive", edgecolor="white", linewidth=2)
    for i, t in enumerate(th):
        ax.text(t["items"] + 1, i, str(t["items"]), va="center", fontsize=9, color="#191919")
    ax.set_xlabel("Feedback items")
    ax.set_title("Feedback themes by size and sentiment (n=%d)" % res["items"], loc="left", fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(IMG / "feedback_themes.png", dpi=130)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 3.6))
    colors = ["#257de0", "#f47230", "#00b894"]
    for t, c in zip(res["themes"][:3], colors):
        m = t["monthly"]
        ax.plot(list(m), list(m.values()), color=c, linewidth=2, marker="o", markersize=4)
        ax.annotate(t["theme"], (len(m) - 1, list(m.values())[-1]), xytext=(6, 0), textcoords="offset points",
                    fontsize=8, color="#191919", va="center")
    ax.set_ylabel("Items per month")
    ax.set_title("Monthly volume, top 3 themes", loc="left", fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_xlim(-0.5, 10 + 4.5)
    ax.set_ylim(bottom=0)
    plt.setp(ax.get_xticklabels(), rotation=45, fontsize=8)
    fig.tight_layout()
    fig.savefig(IMG / "feedback_trend.png", dpi=130)
    plt.close(fig)


def write_markdown(res: dict) -> str:
    th = res["themes"]
    lines = ["# Advisor feedback synthesis", "",
             f"Source: `data/feedback/advisor_feedback.csv`, {res['items']} items dated {res['date_min']} to {res['date_max']} "
             f"({', '.join(f'{k}: {v}' for k, v in res['by_source'].items())}). Synthetic data, fictional platform.", "",
             "## Method", "",
             "- Text cleaned and vectorised with TF-IDF (unigrams + bigrams, English stop words, min_df=3).",
             f"- Non-negative matrix factorisation (NMF, {N_TOPICS} topics, fixed seed); each item is assigned to its highest-weight topic.",
             "- Topics are named from their top terms with a keyword rule table (`THEME_LABELS` in `src/wealth/feedback.py`); "
             f"topics that receive the same name are merged, giving {len(res['themes'])} themes.",
             f"- Validation: against the latent theme used by the synthetic generator (not stored in the CSV), "
             f"{res['purity']:.1%} of items land in the matching theme (purity).",
             f"- Sentiment comes from the support/survey tag on each item. A local word-list scorer agrees with the tag on "
             f"{res['lexicon_agreement']:.0%} of polar (non-neutral) items, used as a sanity check only.", "",
             "## Themes", "",
             "| # | Theme | Items | Share | Negative | Positive | Advisors | Per month Jan-Jun | Per month Jul-Nov | Top terms |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---|"]
    for i, t in enumerate(th, 1):
        lines.append(f"| {i} | {t['theme']} | {t['items']} | {t['share']:.0%} | {t['negative_pct']:.0%} | {t['positive_pct']:.0%} | "
                     f"{t['advisors']} | {t['per_month_jan_jun']:.1f} | {t['per_month_jul_nov']:.1f} | {', '.join(t['top_terms'][:5])} |")
    lines += ["", "![Themes](../img/feedback_themes.png)", "", "![Trend](../img/feedback_trend.png)", "",
              "## Example quotes", ""]
    for t in th:
        lines.append(f"**{t['theme']}** ({t['items']} items, {t['negative_pct']:.0%} negative)")
        lines.append("")
        for q in t["quotes"]:
            lines.append(f"> {q}")
            lines.append("")
    top = th[0]
    lines += ["## So what", "",
              f"1. **{top['theme']}** is the largest theme ({top['items']} items, {top['share']:.0%} of all feedback, "
              f"{top['negative_pct']:.0%} negative) and it is growing: {top['per_month_jan_jun']:.1f} items per month in Jan-Jun vs "
              f"{top['per_month_jul_nov']:.1f} in Jul-Nov. "
              f"{top['advisors']} of 30 advisors raised it.",
              ]
    prop = next((t for t in th if t["theme"].startswith("Slow, manual proposal")), None)
    if prop:
        lines.append(f"2. **{prop['theme']}** ({prop['items']} items, {prop['negative_pct']:.0%} negative) is the second half of the "
                     "same job: once drift is spotted, building the client proposal is manual. Together these two themes "
                     f"cover {(top['items'] + prop['items']) / res['items']:.0%} of feedback and point to one feature: "
                     "drift alerts with a one-click rebalance proposal (see `PRD_drift_alerts.md`).")
    hlp = next((t for t in th if t["theme"].startswith("Help")), None)
    if hlp:
        lines.append(f"3. **{hlp['theme']}** ({hlp['items']} items) is cheap to address and supports adoption: "
                     "metric tooltips, a glossary, a first-visit tour and a help center ship with the feature.")
    lines.append("")
    return "\n".join(lines)


def main() -> dict:
    FEEDBACK.mkdir(parents=True, exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    df, latent = generate()
    df.to_csv(FEEDBACK / "advisor_feedback.csv", index=False, lineterminator="\n")
    res = analyze(df)
    res["purity"] = round(purity(res["assignments"].theme, latent), 4)
    res["assignments"].to_csv(PROCESSED / "feedback_theme_assignments.csv", index=False, lineterminator="\n")
    out = {k: v for k, v in res.items() if k != "assignments"}
    (PROCESSED / "feedback_themes.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8", newline="\n")
    _charts(res)
    (PRODUCT_DOCS / "feedback_insights.md").write_text(write_markdown(res), encoding="utf-8", newline="\n")
    for t in res["themes"]:
        print(f"{t['items']:4d}  {t['negative_pct']:.0%} neg  {t['theme']}  {t['top_terms'][:5]}")
    print("lexicon agreement", res["lexicon_agreement"], "purity", res["purity"])
    return res


if __name__ == "__main__":
    main()
