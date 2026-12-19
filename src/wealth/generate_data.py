"""Generate the seeded synthetic dataset for the fictional Meridian Wealth Platform.

Outputs (data/raw/):
  advisors.csv, households.csv, accounts.csv, securities.csv, prices.csv,
  benchmark.csv, models.csv, holdings.csv, account_monthly_values.csv,
  cash_flows.csv, account_totals.csv

The simulation buys each account into its household's model at inception and
then lets it drift (buy-and-hold) with client cash flows hitting the cash
sleeve. Some advisors rebalance at months 12 and 24, others never do, which
creates a realistic spread of drift. A handful of data-feed defects are
injected on purpose so the data-quality checks have something to find.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import ASSET_CLASSES, AS_OF, INCEPTION, MODELS, N_MONTHS, RAW, SEED

FIRST = ["Avery", "Jordan", "Priya", "Marcus", "Elena", "Tomas", "Grace", "Rahul", "Nadia", "Owen",
         "Leah", "Victor", "Imani", "Caleb", "Sofia", "Daniel", "Mei", "Hugo", "Anika", "Felix",
         "Rosa", "Kenji", "Laila", "Gabriel", "Zara", "Peter", "Ines", "Dev", "Clara", "Simon"]
LAST = ["Hartwell", "Okafor", "Lindqvist", "Ramos", "Castell", "Brennan", "Iyer", "Novak", "Whitford",
        "Achebe", "Moreau", "Sato", "Delgado", "Fairbanks", "Kowalski", "Mendel", "Quinlan", "Varga",
        "Ashby", "Thorne", "Bellamy", "Kerr", "Lowell", "Pryce", "Ruiz", "Sterling", "Tamura", "Underwood",
        "Vance", "Winslow", "Yates", "Zeller", "Abbott", "Corwin", "Draper", "Ellery", "Frost", "Garrow"]
NAME_A = ["North", "Silver", "Granite", "Harbor", "Summit", "Cedar", "Bright", "Iron", "Blue", "Red",
          "Stone", "Clear", "Pioneer", "Eagle", "Maple", "Atlas", "Lumen", "Vertex", "Crescent", "Falcon"]
NAME_B = ["gate", "brook", "field", "ridge", "point", "water", "crest", "vale", "wood", "haven"]
EQ_SECTORS = ["Technology", "Healthcare", "Financials", "Industrials", "Consumer", "Energy",
              "Utilities", "Materials", "Communication", "Real Estate"]
EQ_SUFFIX = {"Technology": "Systems", "Healthcare": "Therapeutics", "Financials": "Bancorp",
             "Industrials": "Industries", "Consumer": "Brands", "Energy": "Energy",
             "Utilities": "Power", "Materials": "Materials", "Communication": "Media",
             "Real Estate": "Properties"}
FI_SECTORS = ["Government", "Corporate IG", "Corporate HY", "Municipal", "Securitized"]
ALT_SECTORS = ["Real Assets", "Hedge Strategies", "Private Credit", "Commodities"]
COUNTS = {"Equity": 180, "Fixed Income": 80, "Alternatives": 30, "Cash": 10}


def month_ends() -> pd.DatetimeIndex:
    dates = pd.date_range(INCEPTION, periods=N_MONTHS + 1, freq="ME")
    assert str(dates[-1].date()) == AS_OF
    return dates


def make_securities(rng: np.random.Generator) -> pd.DataFrame:
    rows, used = [], set()
    i = 0
    for ac, n in COUNTS.items():
        for _ in range(n):
            i += 1
            while True:
                stem = rng.choice(NAME_A) + rng.choice(NAME_B)
                if ac == "Equity":
                    sector = rng.choice(EQ_SECTORS)
                    region = rng.choice(["US", "Developed ex-US", "Emerging Markets"], p=[0.65, 0.25, 0.10])
                    name = f"{stem.capitalize()} {EQ_SUFFIX[sector]}"
                    yld = round(float(rng.uniform(0.0, 0.04)), 4)
                elif ac == "Fixed Income":
                    sector = rng.choice(FI_SECTORS)
                    region = rng.choice(["US", "Global"], p=[0.8, 0.2])
                    name = f"{stem.capitalize()} {sector} Bond Fund"
                    yld = round(float(rng.uniform(0.03, 0.065)), 4)
                elif ac == "Alternatives":
                    sector = rng.choice(ALT_SECTORS)
                    region = "Global"
                    name = f"{stem.capitalize()} {sector} Fund"
                    yld = round(float(rng.uniform(0.01, 0.06)), 4)
                else:
                    sector = "Money Market"
                    region = "US"
                    name = f"{stem.capitalize()} Money Market Fund"
                    yld = round(float(rng.uniform(0.04, 0.048)), 4)
                if name not in used:
                    used.add(name)
                    break
            rows.append({"security_id": f"SEC{i:04d}", "name": name, "asset_class": ac,
                         "sector": sector, "region": region, "income_yield": yld})
    return pd.DataFrame(rows)


def make_prices(rng: np.random.Generator, sec: pd.DataFrame, dates: pd.DatetimeIndex):
    T = len(dates) - 1
    # correlated factor returns: equity, fixed income, alternatives
    cov = np.array([[0.040**2, 0.2 * 0.040 * 0.014, 0.5 * 0.040 * 0.022],
                    [0.2 * 0.040 * 0.014, 0.014**2, 0.3 * 0.014 * 0.022],
                    [0.5 * 0.040 * 0.022, 0.3 * 0.014 * 0.022, 0.022**2]])
    factors = rng.multivariate_normal([0.0085, 0.0028, 0.0045], cov, size=T)
    rets = np.zeros((T, len(sec)))
    for j, r in enumerate(sec.itertuples()):
        if r.asset_class == "Equity":
            beta = rng.normal(1.0, 0.2)
            rets[:, j] = beta * factors[:, 0] + rng.normal(0.0005, 0.045, T)
        elif r.asset_class == "Fixed Income":
            beta = rng.normal(1.0, 0.25)
            rets[:, j] = beta * factors[:, 1] + rng.normal(0.0, 0.006, T)
        elif r.asset_class == "Alternatives":
            beta = rng.normal(1.0, 0.3)
            rets[:, j] = beta * factors[:, 2] + rng.normal(0.0, 0.015, T)
        else:
            rets[:, j] = r.income_yield / 12  # accumulating money market NAV
    start = np.where(sec.asset_class == "Cash", 1.0, rng.uniform(20, 250, len(sec)))
    levels = start * np.vstack([np.ones(len(sec)), np.cumprod(1 + rets, axis=0)])
    prices = pd.DataFrame(np.round(levels, 4), index=dates, columns=sec.security_id)
    bench_r = 0.6 * factors[:, 0] + 0.4 * factors[:, 1]
    bench = pd.DataFrame({"date": dates[1:], "equity_index_return": factors[:, 0],
                          "bond_index_return": factors[:, 1], "benchmark_return": bench_r})
    bench["benchmark_level"] = 100 * np.cumprod(1 + bench_r)
    return prices, bench


def inject_price_defects(rng, prices: pd.DataFrame, sec: pd.DataFrame) -> pd.DataFrame:
    """Missing and stale prices, as a real vendor feed would occasionally deliver."""
    p = prices.copy()
    non_cash = sec.loc[sec.asset_class != "Cash", "security_id"].to_numpy()
    picks = rng.choice(non_cash, size=11, replace=False)
    # 6 historic gaps, 2 gaps in the latest month
    for sid in picks[:6]:
        p.loc[p.index[rng.integers(3, len(p) - 2)], sid] = np.nan
    for sid in picks[6:8]:
        p.loc[p.index[-1], sid] = np.nan
    # 3 securities whose price has not moved for the last 4 month-ends (stale)
    for sid in picks[8:11]:
        p.loc[p.index[-4]:, sid] = p.loc[p.index[-4], sid]
    return p


def simulate(seed: int = SEED) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    dates = month_ends()
    sec = make_securities(rng)
    clean_prices, bench = make_prices(rng, sec, dates)
    prices = inject_price_defects(rng, clean_prices, sec)
    val_prices = prices.ffill()  # valuation uses last available price

    # advisors
    adv_names = set()
    advisors = []
    for i in range(30):
        while True:
            nm = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
            if nm not in adv_names:
                adv_names.add(nm)
                break
        advisors.append({"advisor_id": f"ADV{i + 1:02d}", "advisor_name": nm,
                         "channel": rng.choice(["RIA", "Broker-dealer"], p=[0.55, 0.45]),
                         "office": rng.choice(["Northeast", "Southeast", "Midwest", "West", "Southwest"]),
                         "rebalance_discipline": round(float(rng.beta(2, 2)), 2)})
    advisors = pd.DataFrame(advisors)

    # households: uneven book sizes
    weights = rng.gamma(2.0, 1.0, 30)
    hh_adv = np.concatenate([np.repeat(advisors.advisor_id.to_numpy(), 5),
                             rng.choice(advisors.advisor_id, size=450, p=weights / weights.sum())])
    rng.shuffle(hh_adv)
    model_names = list(MODELS)
    households = []
    for i, a in enumerate(hh_adv):
        households.append({"household_id": f"HH{i + 1:04d}", "advisor_id": a,
                           "household_name": f"{rng.choice(LAST)} Household",
                           "model": rng.choice(model_names, p=[0.28, 0.45, 0.27]),
                           "inception_date": INCEPTION})
    households = pd.DataFrame(households)

    # accounts: 1,500 split across households (each at least 1)
    extra = rng.multinomial(900, np.ones(600) / 600)
    n_acc = 1 + extra
    accounts = []
    k = 0
    for hh, n in zip(households.household_id, n_acc):
        for _ in range(n):
            k += 1
            typ = rng.choice(["Taxable", "Retirement"], p=[0.5, 0.5])
            reg = rng.choice(["Individual", "Joint", "Trust"]) if typ == "Taxable" else rng.choice(["Traditional IRA", "Roth IRA", "Rollover IRA"])
            accounts.append({"account_id": f"AC{k:05d}", "household_id": hh,
                             "account_type": typ, "registration": reg})
    accounts = pd.DataFrame(accounts)

    hh_value = rng.lognormal(np.log(650_000), 0.9, 600)
    sec_by_ac = {ac: sec.loc[sec.asset_class == ac, "security_id"].to_numpy() for ac in ASSET_CLASSES}
    col = {s: j for j, s in enumerate(prices.columns)}
    P = val_prices.to_numpy()
    disc = advisors.set_index("advisor_id").rebalance_discipline
    hh_model = households.set_index("household_id").model

    holdings_rows, value_rows, flow_rows = [], [], []
    for h_idx, hh in enumerate(households.itertuples()):
        accs = accounts.loc[accounts.household_id == hh.household_id]
        split = rng.dirichlet(np.ones(len(accs)) * 2)
        target = MODELS[hh_model[hh.household_id]]
        rebalances = rng.random() < disc[hh.advisor_id]
        for (acc, share) in zip(accs.itertuples(), split):
            v0 = max(5_000.0, hh_value[h_idx] * share)
            picks, wts = [], []
            for ac in ASSET_CLASSES:
                n = {"Equity": rng.integers(6, 13), "Fixed Income": rng.integers(3, 7),
                     "Alternatives": rng.integers(1, 3), "Cash": 1}[ac]
                ids = rng.choice(sec_by_ac[ac], size=n, replace=False)
                w = rng.dirichlet(np.ones(n) * 3) * target[ac]
                picks.extend(ids)
                wts.extend(w)
            idx = np.array([col[s] for s in picks])
            wts = np.array(wts)
            shares = wts * v0 / P[0, idx]
            cash_pos = len(picks) - 1  # last pick is the cash fund
            value_rows.append((acc.account_id, dates[0], float(shares @ P[0, idx]), 0.0))
            for t in range(1, len(dates)):
                flow = 0.0
                u = rng.random()
                cur_val = float(shares @ P[t - 1, idx])
                if u < 0.10:
                    flow = round(float(cur_val * rng.uniform(0.01, 0.06)), 2)
                elif u < (0.16 if acc.account_type == "Retirement" else 0.12):
                    cash_val = shares[cash_pos] * P[t - 1, idx[cash_pos]]
                    flow = -round(float(min(cash_val, cur_val * rng.uniform(0.005, 0.03))), 2)
                # flow at start of month, into/out of the cash sleeve
                shares[cash_pos] += flow / P[t - 1, idx[cash_pos]]
                if rebalances and t in (12, 24):
                    tot = float(shares @ P[t - 1, idx])
                    shares = wts / wts.sum() * tot / P[t - 1, idx]
                if flow != 0.0:
                    flow_rows.append((acc.account_id, dates[t], flow))
                value_rows.append((acc.account_id, dates[t], float(shares @ P[t, idx]), flow))
            for s, q, j in zip(picks, shares, idx):
                holdings_rows.append((acc.account_id, s, round(float(q), 4)))

    holdings = pd.DataFrame(holdings_rows, columns=["account_id", "security_id", "quantity"])
    holdings = holdings.groupby(["account_id", "security_id"], as_index=False).quantity.sum()
    last_px = val_prices.iloc[-1]
    holdings["price"] = holdings.security_id.map(last_px)
    holdings["market_value"] = (holdings.quantity * holdings.price).round(2)

    values = pd.DataFrame(value_rows, columns=["account_id", "date", "market_value", "net_flow"])
    flows = pd.DataFrame(flow_rows, columns=["account_id", "date", "amount"])

    # Unmapped securities: 4 in-kind transfers of positions the security master does not know.
    unmapped_acc = rng.choice(accounts.account_id, size=4, replace=False)
    um_rows = []
    for n, acc in enumerate(unmapped_acc):
        q, px = float(rng.integers(50, 400)), round(float(rng.uniform(15, 120)), 4)
        um_rows.append({"account_id": acc, "security_id": f"SEC9{n + 1:03d}", "quantity": q,
                        "price": px, "market_value": round(q * px, 2)})
    um = pd.DataFrame(um_rows)
    holdings = pd.concat([holdings, um], ignore_index=True)
    last = values.date == dates[-1]
    for r in um.itertuples():
        m = last & (values.account_id == r.account_id)
        values.loc[m, "market_value"] += r.market_value
        values.loc[m, "net_flow"] += r.market_value
        flows.loc[len(flows)] = (r.account_id, dates[-1], r.market_value)

    values["market_value"] = values.market_value.round(2)
    values["net_flow"] = values.net_flow.round(2)

    # custodian-reported account totals; 6 deliberate reconciliation breaks
    totals = holdings.groupby("account_id", as_index=False).market_value.sum()
    totals.columns = ["account_id", "reported_market_value"]
    breaks = rng.choice(totals.index, size=6, replace=False)
    totals.loc[breaks, "reported_market_value"] += rng.choice([-1, 1], 6) * rng.uniform(500, 25_000, 6)
    totals["reported_market_value"] = totals.reported_market_value.round(2)
    totals["as_of"] = AS_OF

    models = pd.DataFrame([{"model": m, "asset_class": ac, "target_weight": w}
                           for m, t in MODELS.items() for ac, w in t.items()])
    prices_long = prices.reset_index(names="date").melt(id_vars="date", var_name="security_id", value_name="price")
    advisors = advisors.drop(columns="rebalance_discipline")
    return {"advisors": advisors, "households": households, "accounts": accounts, "securities": sec,
            "prices": prices_long, "benchmark": bench, "models": models, "holdings": holdings,
            "account_monthly_values": values, "cash_flows": flows, "account_totals": totals}


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    tables = simulate()
    for name, df in tables.items():
        out = df.copy()
        for c in out.columns:
            if pd.api.types.is_datetime64_any_dtype(out[c]):
                out[c] = out[c].dt.strftime("%Y-%m-%d")
        out.to_csv(RAW / f"{name}.csv", index=False, lineterminator="\n")
        print(f"{name:24s} {len(out):>7,d} rows")


if __name__ == "__main__":
    main()
