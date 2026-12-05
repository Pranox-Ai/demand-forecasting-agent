import json
import numpy as np
import pandas as pd
import lightgbm as lgb

from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent

DATA_PATH = PROJECT_DIR / "data" / "processed" / "features.csv"
MODEL_PATH = PROJECT_DIR / "models" / "demand_model.txt"
P10_PATH = PROJECT_DIR / "models" / "demand_model_p10.txt"
P90_PATH = PROJECT_DIR / "models" / "demand_model_p90.txt"
META_PATH = PROJECT_DIR / "models" / "meta.json"
ABLATION_PATH = PROJECT_DIR / "data" / "processed" / "ablation.csv"
FAMILY_PATH = PROJECT_DIR / "data" / "processed" / "ablation_by_family.csv"

LOG = False  # raw target (log target hurt weather/event features)


def evaluate(actual, predicted):
    err = np.abs(actual - predicted)
    mae = err.mean()
    rmse = np.sqrt(((actual - predicted) ** 2).mean())
    wape = err.sum() / np.abs(actual).sum() * 100
    return mae, rmse, wape


def fit(train, features, objective="regression", alpha=None):
    # regularised to avoid memorising dates through date-level features
    params = dict(
        objective=objective,
        n_estimators=400,
        learning_rate=0.05,
        num_leaves=63,
        min_child_samples=100,
        reg_lambda=5.0,
        colsample_bytree=0.8,
        subsample=0.8,
        subsample_freq=1,
        max_bin=127,
        random_state=42,
        n_jobs=2,
        verbosity=-1,
    )
    if alpha is not None:
        params["alpha"] = alpha
    m = lgb.LGBMRegressor(**params)
    y = np.log1p(train["sales"]) if LOG else train["sales"]
    m.fit(train[features], y)
    return m


def predict(m, df, features):
    p = m.predict(df[features])
    return (np.expm1(p) if LOG else p).clip(min=0)


def train_model():

    print("Loading dataset...")

    df = pd.read_csv(DATA_PATH)
    df["date"] = pd.to_datetime(df["date"])

    df["family"] = df["family"].astype("category")
    df["store_nbr"] = df["store_nbr"].astype("category")

    POS = [
        "store_nbr", "family", "onpromotion",
        "day_of_week", "day_of_month", "month", "year",
        "lag_7", "lag_14", "lag_21", "lag_28",
        "rolling_mean_7", "rolling_mean_28",
    ]
    WEATHER = ["temp_dev", "hot_flag", "rain_flag"]
    EVENTS = ["event", "days_to_event", "days_since_event"]
    FOOTFALL = ["tx_lag7", "tx_roll7"]

    feature_sets = {
        "POS only": POS,
        "+ Weather": POS + WEATHER,
        "+ Events": POS + WEATHER + EVENTS,
        "+ Footfall (full)": POS + WEATHER + EVENTS + FOOTFALL,
    }

    train = df[df["date"] < "2017-06-01"].copy()
    val = df[df["date"] >= "2017-06-01"].copy()
    y_val = val["sales"]

    print("Training records:", len(train))
    print("Validation records:", len(val))

    base = val[["lag_7", "lag_14", "lag_21", "lag_28"]].mean(axis=1)
    rows = [("Baseline (4-wk weekday avg)", *evaluate(y_val, base))]

    preds, models = {}, {}

    for name, feats in feature_sets.items():
        print(f"\nTraining: {name}")
        m = fit(train, feats)
        p = predict(m, val, feats)
        preds[name], models[name] = p, m
        r = evaluate(y_val, p)
        rows.append((name, *r))
        print(f"MAE {r[0]:.2f} | RMSE {r[1]:.2f} | WAPE {r[2]:.2f}%")

    res = pd.DataFrame(rows, columns=["Model", "MAE", "RMSE", "WAPE_%"])
    print("\nABLATION RESULTS")
    print(res.round(2).to_string(index=False))
    res.to_csv(ABLATION_PATH, index=False)

    # Per-family: where do external signals actually help?
    fam = val[["family", "sales"]].copy()
    fam["e_pos"] = np.abs(y_val.values - preds["POS only"])
    fam["e_full"] = np.abs(y_val.values - preds["+ Events"])
    agg = fam.groupby("family", observed=True).agg(
        sales=("sales", "sum"), e_pos=("e_pos", "sum"), e_full=("e_full", "sum")
    )
    agg = agg[agg["sales"] > 1000]
    agg["WAPE_pos_%"] = agg["e_pos"] / agg["sales"] * 100
    agg["WAPE_full_%"] = agg["e_full"] / agg["sales"] * 100
    agg["gain_pp"] = agg["WAPE_pos_%"] - agg["WAPE_full_%"]
    agg = agg.sort_values("gain_pp", ascending=False)
    out = agg[["WAPE_pos_%", "WAPE_full_%", "gain_pp"]].round(2)
    print("\nPER-FAMILY (gain_pp > 0 means external signals helped)")
    print(out.to_string())
    out.to_csv(FAMILY_PATH)

    # Save the best model by WAPE (honest choice) + metadata for the app
    best = min(feature_sets, key=lambda k: evaluate(y_val, preds[k])[2])
    print("\nBest model:", best)
    models[best].booster_.save_model(str(MODEL_PATH))

    # Quantile models (P10 / P90) on the best feature set -> uncertainty band
    feats = feature_sets[best]
    print("\nTraining quantile models (P10, P90)...")
    q10 = fit(train, feats, objective="quantile", alpha=0.1)
    q90 = fit(train, feats, objective="quantile", alpha=0.9)
    lo = np.minimum(predict(q10, val, feats), preds[best])
    hi = np.maximum(predict(q90, val, feats), preds[best])
    coverage = float(((y_val.values >= lo) & (y_val.values <= hi)).mean())
    print(f"P10-P90 coverage on validation: {coverage * 100:.1f}% (ideal ~80%)")
    q10.booster_.save_model(str(P10_PATH))
    q90.booster_.save_model(str(P90_PATH))

    json.dump({
        "best": best,
        "features": feats,
        "log_target": LOG,
        "coverage": coverage,
        "families": sorted(df["family"].cat.categories.tolist()),
        "stores": sorted(int(s) for s in df["store_nbr"].cat.categories),
    }, open(META_PATH, "w"), indent=2)
    print("Saved models and", META_PATH)


if __name__ == "__main__":
    train_model()