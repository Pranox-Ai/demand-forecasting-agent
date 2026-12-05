import numpy as np
import pandas as pd
from pathlib import Path

from weather import get_history

PROJECT_DIR = Path(__file__).resolve().parent.parent

RAW = PROJECT_DIR / "data" / "raw"
OUTPUT_PATH = PROJECT_DIR / "data" / "processed" / "features.csv"


def create_features():

    print("Loading sales dataset...")

    df = pd.read_csv(RAW / "train.csv")
    df["date"] = pd.to_datetime(df["date"])

    # Keep only Quito stores (weather is Quito weather)
    stores = pd.read_csv(RAW / "stores.csv")
    quito = stores.loc[stores["city"] == "Quito", "store_nbr"]
    df = df[df["store_nbr"].isin(quito)]
    print("Quito stores:", df["store_nbr"].nunique())

    df = df.sort_values(
        ["store_nbr", "family", "date"]
    ).reset_index(drop=True)

    # Calendar features
    df["day_of_week"] = df["date"].dt.day_of_week
    df["day_of_month"] = df["date"].dt.day
    df["month"] = df["date"].dt.month
    df["year"] = df["date"].dt.year

    # Sales history: every lag >= 7 days, so a 7-day-ahead forecast is valid
    groups = df.groupby(["store_nbr", "family"])["sales"]

    df["lag_7"] = groups.shift(7)
    df["lag_14"] = groups.shift(14)
    df["lag_21"] = groups.shift(21)
    df["lag_28"] = groups.shift(28)

    df["rolling_mean_7"] = groups.transform(
        lambda x: x.shift(7).rolling(7).mean()
    )
    df["rolling_mean_28"] = groups.transform(
        lambda x: x.shift(7).rolling(28).mean()
    )

        # Weather: coarse flags only (continuous values let trees memorise dates)
    w = get_history().sort_values("date").reset_index(drop=True)
    base_t = w["temp_max"].rolling(28, min_periods=7).mean()
    w["temp_dev"] = (w["temp_max"] - base_t).round().clip(-4, 4)
    w["hot_flag"] = (w["temp_max"] > base_t + 1.5).astype(int)
    w["rain_flag"] = (w["rain"] > 2).astype(int)
    df = df.merge(w[["date", "temp_dev", "hot_flag", "rain_flag"]],
                  on="date", how="left")

    # Events: holidays/events, national or Quito, not transferred
    h = pd.read_csv(RAW / "holidays_events.csv")
    h["date"] = pd.to_datetime(h["date"])
    h = h[(~h["transferred"]) &
          ((h["locale"] == "National") | (h["locale_name"] == "Quito"))]
    ev = np.array(sorted(h["date"].unique()), dtype="datetime64[D]")

    d = df["date"].values.astype("datetime64[D]")
    idx = np.searchsorted(ev, d)
    nxt = (ev[np.minimum(idx, len(ev) - 1)] - d).astype(int)
    prv = (d - ev[np.maximum(idx - 1, 0)]).astype(int)

    df["event"] = np.isin(d, ev).astype(int)
    df["days_to_event"] = np.clip(nxt, 0, 14)     # events are known in advance
    df["days_since_event"] = np.clip(prv, 0, 14)

    # Footfall proxy: store transactions, lagged 7+ days (no leakage)
    tx = pd.read_csv(RAW / "transactions.csv")
    tx["date"] = pd.to_datetime(tx["date"])
    tx = tx.sort_values(["store_nbr", "date"])
    tg = tx.groupby("store_nbr")["transactions"]
    tx["tx_lag7"] = tg.shift(7)
    tx["tx_roll7"] = tg.transform(lambda x: x.shift(7).rolling(7).mean())
    df = df.merge(
        tx[["date", "store_nbr", "tx_lag7", "tx_roll7"]],
        on=["date", "store_nbr"], how="left"
    )

    print("\nFeature engineering completed!")
    print(df.columns.tolist())

    df = df.dropna(subset=["lag_28", "rolling_mean_28"]).copy()

    df.to_csv(OUTPUT_PATH, index=False)

    print("\nSaved to:", OUTPUT_PATH)
    print("Final dataset shape:", df.shape)


if __name__ == "__main__":
    create_features()