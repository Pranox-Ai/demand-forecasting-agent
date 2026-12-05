import json
from functools import lru_cache
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

from weather import get_range
from inventory import recommend, apply_scenario

PROJECT_DIR = Path(__file__).resolve().parent.parent
RAW = PROJECT_DIR / "data" / "raw"
PROC = PROJECT_DIR / "data" / "processed"
MODEL_PATH = PROJECT_DIR / "models" / "demand_model.txt"
P10_PATH = PROJECT_DIR / "models" / "demand_model_p10.txt"
P90_PATH = PROJECT_DIR / "models" / "demand_model_p90.txt"
META_PATH = PROJECT_DIR / "models" / "meta.json"


def load_meta():
    with open(META_PATH) as f:
        return json.load(f)


@lru_cache(maxsize=1)
def _model():
    return lgb.Booster(model_file=str(MODEL_PATH))


@lru_cache(maxsize=1)
def _quantile_models():
    out = {}
    for name, path in (("p10", P10_PATH), ("p90", P90_PATH)):
        if path.exists():
            out[name] = lgb.Booster(model_file=str(path))
    return out


@lru_cache(maxsize=1)
def _sales():
    stores = pd.read_csv(RAW / "stores.csv")
    quito = stores.loc[stores["city"] == "Quito", "store_nbr"]
    df = pd.read_csv(
        RAW / "train.csv",
        usecols=["date", "store_nbr", "family", "sales", "onpromotion"],
        parse_dates=["date"],
    )
    df = df[df["store_nbr"].isin(quito)]
    return df[df["date"] >= df["date"].max() - pd.Timedelta(days=90)]


@lru_cache(maxsize=1)
def transactions():
    return pd.read_csv(RAW / "transactions.csv", parse_dates=["date"])


@lru_cache(maxsize=1)
def _event_days():
    h = pd.read_csv(RAW / "holidays_events.csv", parse_dates=["date"])
    h = h[(~h["transferred"]) &
          ((h["locale"] == "National") | (h["locale_name"] == "Quito"))]
    return np.array(sorted(h["date"].unique()), dtype="datetime64[D]")


def model_wape():
    """Validation WAPE of the saved model, as a fraction (fallback safety stock)."""
    meta = load_meta()
    ab = pd.read_csv(PROC / "ablation.csv")
    row = ab[ab["Model"] == meta["best"]]
    return float(row["WAPE_%"].iloc[0]) / 100 if len(row) else 0.11


@lru_cache(maxsize=8)
def make_forecast(store, horizon=7):
    """Direct 7-day forecast with a P10-P90 band. All lag features are >= 7
    days old, so every feature for the forecast week is known at forecast time."""
    meta = load_meta()

    hist = _sales()
    hist = hist[hist["store_nbr"] == store].copy()
    last = hist["date"].max()
    dates = pd.date_range(last + pd.Timedelta(days=1), periods=horizon)

    # future rows (sales unknown); promo assumed = recent average
    promo = hist.sort_values("date").groupby("family")["onpromotion"].apply(
        lambda s: s.tail(7).mean())
    fut = pd.MultiIndex.from_product(
        [hist["family"].unique(), dates], names=["family", "date"]
    ).to_frame(index=False)
    fut["store_nbr"] = store
    fut["sales"] = np.nan
    fut["onpromotion"] = fut["family"].map(promo)

    df = pd.concat([hist, fut], ignore_index=True)
    df = df.sort_values(["family", "date"]).reset_index(drop=True)

    g = df.groupby("family")["sales"]
    for k in (7, 14, 21, 28):
        df[f"lag_{k}"] = g.shift(k)
    df["rolling_mean_7"] = g.transform(lambda x: x.shift(7).rolling(7).mean())
    df["rolling_mean_28"] = g.transform(lambda x: x.shift(7).rolling(28).mean())

    df["day_of_week"] = df["date"].dt.day_of_week
    df["day_of_month"] = df["date"].dt.day
    df["month"] = df["date"].dt.month
    df["year"] = df["date"].dt.year

    # weather: coarse flags only (same as training)
    w = get_range(last - pd.Timedelta(days=40), dates[-1])
    w = w.sort_values("date").reset_index(drop=True)
    base_t = w["temp_max"].rolling(28, min_periods=7).mean()
    w["temp_dev"] = (w["temp_max"] - base_t).round().clip(-4, 4)
    w["hot_flag"] = (w["temp_max"] > base_t + 1.5).astype(int)
    w["rain_flag"] = (w["rain"] > 2).astype(int)
    df = df.merge(w[["date", "temp_dev", "hot_flag", "rain_flag"]],
                  on="date", how="left")

    # events
    ev = _event_days()
    d = df["date"].values.astype("datetime64[D]")
    idx = np.searchsorted(ev, d)
    nxt = (ev[np.minimum(idx, len(ev) - 1)] - d).astype(int)
    prv = (d - ev[np.maximum(idx - 1, 0)]).astype(int)
    df["event"] = np.isin(d, ev).astype(int)
    df["days_to_event"] = np.clip(nxt, 0, 14)
    df["days_since_event"] = np.clip(prv, 0, 14)

    # footfall proxy (transactions, lagged 7 days)
    tx = transactions()
    tx = tx[tx["store_nbr"] == store].set_index("date")["transactions"]
    tx = tx.reindex(pd.date_range(tx.index.min(), dates[-1]))
    txf = pd.DataFrame({
        "tx_lag7": tx.shift(7),
        "tx_roll7": tx.shift(7).rolling(7, min_periods=3).mean(),
    })
    txf.index.name = "date"
    df = df.merge(txf.reset_index(), on="date", how="left")

    X = df[df["date"].isin(dates)].copy()
    X["family"] = X["family"].astype("category")
    X["store_nbr"] = X["store_nbr"].astype("category")

    feats = meta["features"]
    log = meta.get("log_target")

    pred = _model().predict(X[feats])
    if log:
        pred = np.expm1(pred)
    X["pred"] = np.clip(pred, 0, None)

    # uncertainty band from the quantile models
    for name, booster in _quantile_models().items():
        q = booster.predict(X[feats])
        if log:
            q = np.expm1(q)
        X[name] = np.clip(q, 0, None)
    if "p10" in X:
        X["p10"] = np.minimum(X["p10"], X["pred"])
    if "p90" in X:
        X["p90"] = np.maximum(X["p90"], X["pred"])

    X["family"] = X["family"].astype(str)

    cols = ["family", "date", "pred"] + [c for c in ("p10", "p90") if c in X]
    forecast = X[cols].reset_index(drop=True)
    recent = hist[hist["date"] >= last - pd.Timedelta(days=45)][
        ["family", "date", "sales"]]
    return forecast, recent


def default_stock(forecast, seed=7):
    """Demo stock levels: 1 to 6 days of cover per family."""
    rng = np.random.default_rng(seed)
    avg = forecast.groupby("family")["pred"].mean()
    return pd.DataFrame({
        "family": avg.index,
        "on_hand": (avg.values * rng.uniform(1.0, 6.0, len(avg))).round(0),
        "on_order": 0.0,
    })


def explain(row, lead_time):
    return (
        f"{row['family']}: expected ~{row['avg_daily']:.0f} units/day, "
        f"{row['on_hand']:.0f} on hand = {row['days_of_cover']:.1f} days of cover "
        f"vs {lead_time}-day lead time. Order {row['order_qty']:.0f} "
        f"(includes {row['safety_stock']:.0f} safety stock)."
    )


def run_agent(store, stock=None, lead_time=2, service=0.95, scenario=None):
    """Full workflow: forecast -> (scenario) -> inventory -> explanations."""
    base, recent = make_forecast(store)
    fc = apply_scenario(base, **scenario) if scenario else base
    if stock is None:
        stock = default_stock(base)
    rec = recommend(fc, stock, lead_time=lead_time,
                    service=service, err_pct=model_wape())
    alerts = [explain(r, lead_time) for _, r in rec.iterrows()
              if r["risk"] != "LOW"]
    return {"forecast": fc, "base": base, "recent": recent,
            "recommendations": rec, "alerts": alerts, "stock": stock}


if __name__ == "__main__":
    out = run_agent(44)
    print(out["recommendations"].to_string(index=False))
    print()
    for a in out["alerts"]:
        print("-", a)