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

    for name, path in (
        ("p10", P10_PATH),
        ("p90", P90_PATH)
    ):
        if path.exists():
            out[name] = lgb.Booster(model_file=str(path))

    return out


@lru_cache(maxsize=1)
def _sales():

    stores = pd.read_csv(RAW / "stores.csv")

    quito = stores.loc[
        stores["city"] == "Quito",
        "store_nbr"
    ]

    df = pd.read_csv(
        RAW / "train.csv",
        usecols=[
            "date",
            "store_nbr",
            "family",
            "sales",
            "onpromotion"
        ],
        parse_dates=["date"]
    )

    df = df[df["store_nbr"].isin(quito)]

    return df[
        df["date"] >=
        df["date"].max() - pd.Timedelta(days=90)
    ]


@lru_cache(maxsize=1)
def _event_days():

    h = pd.read_csv(
        RAW / "holidays_events.csv",
        parse_dates=["date"]
    )

    h = h[
        (~h["transferred"]) &
        (
            (h["locale"] == "National") |
            (h["locale_name"] == "Quito")
        )
    ]

    return np.array(
        sorted(h["date"].unique()),
        dtype="datetime64[D]"
    )


def model_wape():

    """Validation WAPE of the saved model."""

    meta = load_meta()

    ab = pd.read_csv(PROC / "ablation.csv")

    row = ab[ab["Model"] == meta["best"]]

    return (
        float(row["WAPE_%"].iloc[0]) / 100
        if len(row)
        else 0.11
    )


@lru_cache(maxsize=8)
def make_forecast(store, horizon=7):

    """
    Generate a direct forecast for up to 7 days.

    Uses historical sales, weather, calendar and
    event features consistent with model training.
    """

    meta = load_meta()

    # Validate forecast horizon
    if not 1 <= horizon <= 7:
        raise ValueError(
            "Forecast horizon must be between 1 and 7 days."
        )

    # Validate store
    if int(store) not in meta["stores"]:
        raise ValueError(
            f"Store {store} is not supported. "
            "Only Quito stores from the training dataset are supported."
        )

    store = int(store)

    # Load historical sales
    hist = _sales()

    hist = hist[
        hist["store_nbr"] == store
    ].copy()

    if hist.empty:
        raise ValueError(
            f"No historical sales found for store {store}."
        )

    last = hist["date"].max()

    dates = pd.date_range(
        last + pd.Timedelta(days=1),
        periods=horizon
    )

    # Future promotion assumption
    promo = (
        hist.sort_values("date")
        .groupby("family")["onpromotion"]
        .apply(lambda s: s.tail(7).mean())
    )

    # Create future rows
    fut = pd.MultiIndex.from_product(
        [
            hist["family"].unique(),
            dates
        ],
        names=["family", "date"]
    ).to_frame(index=False)

    fut["store_nbr"] = store
    fut["sales"] = np.nan

    fut["onpromotion"] = fut["family"].map(promo)

    # Combine historical and future data
    df = pd.concat(
        [hist, fut],
        ignore_index=True
    )

    df = df.sort_values(
        ["family", "date"]
    ).reset_index(drop=True)

    # Sales lag features
    g = df.groupby("family")["sales"]

    for k in (7, 14, 21, 28):
        df[f"lag_{k}"] = g.shift(k)

    # Rolling averages
    df["rolling_mean_7"] = g.transform(
        lambda x: x.shift(7).rolling(7).mean()
    )

    df["rolling_mean_28"] = g.transform(
        lambda x: x.shift(7).rolling(28).mean()
    )

    # Calendar features
    df["day_of_week"] = df["date"].dt.day_of_week
    df["day_of_month"] = df["date"].dt.day
    df["month"] = df["date"].dt.month
    df["year"] = df["date"].dt.year

    # Historical weather features
    w = get_range(
        last - pd.Timedelta(days=40),
        dates[-1]
    )

    w = w.sort_values("date").reset_index(drop=True)

    base_t = w["temp_max"].rolling(
        28,
        min_periods=7
    ).mean()

    w["temp_dev"] = (
        w["temp_max"] - base_t
    ).round().clip(-4, 4)

    w["hot_flag"] = (
        w["temp_max"] > base_t + 1.5
    ).astype(int)

    w["rain_flag"] = (
        w["rain"] > 2
    ).astype(int)

    df = df.merge(
        w[
            [
                "date",
                "temp_dev",
                "hot_flag",
                "rain_flag"
            ]
        ],
        on="date",
        how="left"
    )

    # Holiday and event features
    ev = _event_days()

    if len(ev) == 0:
        raise ValueError("No event dates available.")

    d = df["date"].values.astype("datetime64[D]")

    idx = np.searchsorted(ev, d)

    nxt = (
        ev[np.minimum(idx, len(ev) - 1)] - d
    ).astype(int)

    prv = (
        d - ev[np.maximum(idx - 1, 0)]
    ).astype(int)

    df["event"] = np.isin(d, ev).astype(int)

    df["days_to_event"] = np.clip(nxt, 0, 14)

    df["days_since_event"] = np.clip(prv, 0, 14)

    # Select future rows
    X = df[df["date"].isin(dates)].copy()

    # IMPORTANT: Match categorical categories with training
    X["family"] = pd.Categorical(
        X["family"],
        categories=meta["families"]
    )

    X["store_nbr"] = pd.Categorical(
        X["store_nbr"],
        categories=meta["stores"]
    )

    # Model features
    feats = meta["features"]

    missing = set(feats) - set(X.columns)

    if missing:
        raise ValueError(
            f"Missing model features: {missing}"
        )

    # Main prediction
    log = meta.get("log_target", False)

    pred = _model().predict(X[feats])

    if log:
        pred = np.expm1(pred)

    X["pred"] = np.clip(pred, 0, None)

    # Quantile predictions
    for name, booster in _quantile_models().items():

        q = booster.predict(X[feats])

        if log:
            q = np.expm1(q)

        X[name] = np.clip(q, 0, None)

    # Maintain correct uncertainty band
    if "p10" in X:
        X["p10"] = np.minimum(
            X["p10"],
            X["pred"]
        )

    if "p90" in X:
        X["p90"] = np.maximum(
            X["p90"],
            X["pred"]
        )

    # Convert family back to string
    X["family"] = X["family"].astype(str)

    # Final forecast
    cols = (
        ["family", "date", "pred"] +
        [
            c for c in ("p10", "p90")
            if c in X.columns
        ]
    )

    forecast = X[cols].reset_index(drop=True)

    # Recent historical sales
    recent = hist[
        hist["date"] >= last - pd.Timedelta(days=45)
    ][
        ["family", "date", "sales"]
    ]

    return forecast, recent.reset_index(drop=True)


def default_stock(forecast, seed=7):

    """Generate illustrative stock levels for the demo."""

    rng = np.random.default_rng(seed)

    avg = forecast.groupby("family")["pred"].mean()

    return pd.DataFrame({
        "family": avg.index,
        "on_hand": (
            avg.values *
            rng.uniform(1.0, 6.0, len(avg))
        ).round(0),
        "on_order": 0.0
    })


def explain(row, lead_time):

    return (
        f"{row['family']}: expected "
        f"~{row['avg_daily']:.0f} units/day, "
        f"{row['on_hand']:.0f} on hand = "
        f"{row['days_of_cover']:.1f} days of cover "
        f"vs {lead_time}-day lead time. "
        f"Order {row['order_qty']:.0f} "
        f"(includes {row['safety_stock']:.0f} safety stock)."
    )


def run_agent(
    store,
    stock=None,
    lead_time=2,
    review_days=7,
    service=0.95,
    scenario=None
):

    """Full workflow: forecast -> scenario -> inventory -> alerts."""

    base, recent = make_forecast(store)

    # Apply optional scenario
    fc = (
        apply_scenario(base, **scenario)
        if scenario
        else base
    )

    # Generate illustrative stock if none provided
    if stock is None:
        stock = default_stock(base)

    # Inventory recommendations
    rec = recommend(
    fc,
    stock,
    lead_time=lead_time,
    review_days=review_days,
    service=service,
    err_pct=model_wape()
)

    # Generate alerts
    alerts = [
        explain(r, lead_time)
        for _, r in rec.iterrows()
        if r["risk"] != "LOW"
    ]

    return {
        "forecast": fc,
        "base": base,
        "recent": recent,
        "recommendations": rec,
        "alerts": alerts,
        "stock": stock
    }


if __name__ == "__main__":

    out = run_agent(44)

    print("\nINVENTORY RECOMMENDATIONS\n")

    print(
        out["recommendations"].to_string(index=False)
    )

    print("\nALERTS\n")

    for a in out["alerts"]:
        print("-", a)