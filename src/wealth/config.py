"""Shared constants. All data is synthetic; the platform is fictional."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
RAW = DATA / "raw"
QUALITY = DATA / "quality"
FEEDBACK = DATA / "feedback"
USAGE = DATA / "usage"
PROCESSED = DATA / "processed"
DOCS = ROOT / "docs"
PRODUCT_DOCS = DOCS / "product"
IMG = DOCS / "img"
WEB = ROOT / "web"
SITE = ROOT / "site"

SEED = 42
AS_OF = "2026-11-30"
INCEPTION = "2023-11-30"
N_MONTHS = 36                  # monthly returns; 37 month-end price points
RISK_FREE_ANNUAL = 0.04        # assumed risk-free rate for Sharpe
DRIFT_THRESHOLD = 0.05         # 5 percentage points absolute
MIN_TRADE = 250.0              # skip trades smaller than this (USD)
ASSET_CLASSES = ["Equity", "Fixed Income", "Alternatives", "Cash"]
MODELS = {
    "Conservative": {"Equity": 0.30, "Fixed Income": 0.55, "Alternatives": 0.05, "Cash": 0.10},
    "Balanced":     {"Equity": 0.55, "Fixed Income": 0.35, "Alternatives": 0.05, "Cash": 0.05},
    "Growth":       {"Equity": 0.75, "Fixed Income": 0.15, "Alternatives": 0.07, "Cash": 0.03},
}
BENCHMARK_NAME = "Meridian 60/40 Composite (fictional)"
