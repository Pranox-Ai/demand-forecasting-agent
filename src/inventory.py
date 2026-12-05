import numpy as np
import pandas as pd

# z-scores for target service levels
Z = {0.90: 1.28, 0.95: 1.645, 0.99: 2.33}

# an 80% interval (P10-P90) spans 2 * 1.2816 standard deviations
Z_80 = 2 * 1.2816


def recommend(forecast, stock, lead_time=2, review_days=7,
              service=0.95, err_pct=0.11):
    """
    forecast: DataFrame [family, date, pred, (p10, p90)]  daily predicted demand
    stock:    DataFrame [family, on_hand, on_order]
    lead_time: supplier lead time in days
    review_days: how many days of demand one order should cover
    err_pct: fallback forecast error (model WAPE) if no P10/P90 band is available
    """
    z = Z.get(service, 1.645)
    cover = lead_time + review_days

    daily = forecast.groupby("family")["pred"].mean().rename("avg_daily")
    df = stock.merge(daily, on="family")
    df = df[df["avg_daily"] >= 1].copy()   # ignore near-zero-demand families

    # expected demand over lead time + review period
    df["demand_cover"] = df["avg_daily"] * cover

    # safety stock from the model's own uncertainty band when available
    if {"p10", "p90"}.issubset(forecast.columns):
        spread = (forecast["p90"] - forecast["p10"]).groupby(
            forecast["family"]).mean()
        sigma = (spread / Z_80).rename("sigma_daily")
        df = df.merge(sigma, on="family")
        df["safety_stock"] = z * df["sigma_daily"] * np.sqrt(cover)
    else:
        df["safety_stock"] = z * err_pct * df["avg_daily"] * np.sqrt(cover)

    df["target_stock"] = df["demand_cover"] + df["safety_stock"]
    df["net_stock"] = df["on_hand"] + df["on_order"]
    df["order_qty"] = np.ceil(
        (df["target_stock"] - df["net_stock"]).clip(lower=0)
    )

    df["days_of_cover"] = df["on_hand"] / df["avg_daily"].replace(0, np.nan)

    def risk(row):
        if row["days_of_cover"] < lead_time:
            return "HIGH"
        if row["days_of_cover"] < lead_time + 2:
            return "MEDIUM"
        return "LOW"

    df["risk"] = df.apply(risk, axis=1)

    return df[[
        "family", "avg_daily", "on_hand", "on_order", "days_of_cover",
        "safety_stock", "target_stock", "order_qty", "risk"
    ]].round(1)


def apply_scenario(forecast, temp_delta=0.0, heavy_rain=False,
                   event_attendance=0, footfall_pct=0.0, sensitivity=None):
    """
    What-if layer: manager-set adjustments applied on top of the ML forecast.
    NOT learned effects, label these as scenario assumptions in the demo.
    sensitivity: dict family -> % demand change per +1 degree C
    """
    f = forecast.copy()
    sens = sensitivity or {"BEVERAGES": 0.02, "ICE CREAM": 0.03}
    factor = (
        (1 + f["family"].map(sens).fillna(0.0) * temp_delta)
        * (1 + footfall_pct / 100.0)
        * (1 + min(event_attendance / 20000.0, 0.25))
    )
    if heavy_rain:
        factor = factor * 0.97
    for c in ("pred", "p10", "p90"):
        if c in f.columns:
            f[c] = f[c] * factor
    return f