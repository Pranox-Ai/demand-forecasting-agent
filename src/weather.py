import pandas as pd
import requests
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
CACHE = PROJECT_DIR / "data" / "raw" / "weather_quito.csv"

DAILY = "temperature_2m_max,temperature_2m_min,precipitation_sum"
QUITO = (-0.18, -78.47)


def _to_df(d):
    return pd.DataFrame({
        "date": pd.to_datetime(d["time"]),
        "temp_max": d["temperature_2m_max"],
        "temp_min": d["temperature_2m_min"],
        "rain": d["precipitation_sum"],
    })


def get_history(start="2013-01-01", end="2017-08-15"):
    """Quito historical weather (used for training). Cached after first call."""
    if CACHE.exists():
        return pd.read_csv(CACHE, parse_dates=["date"])
    r = requests.get("https://archive-api.open-meteo.com/v1/archive", params={
        "latitude": QUITO[0], "longitude": QUITO[1],
        "start_date": start, "end_date": end,
        "daily": DAILY, "timezone": "America/Guayaquil"}).json()["daily"]
    df = _to_df(r)
    df.to_csv(CACHE, index=False)
    return df


def get_range(start, end):
    """Quito weather for any date range (used to build the forecast week).
    Falls back to recent cached weather if the API is unreachable."""
    s = pd.Timestamp(start).strftime("%Y-%m-%d")
    e = pd.Timestamp(end).strftime("%Y-%m-%d")
    try:
        r = requests.get("https://archive-api.open-meteo.com/v1/archive", params={
            "latitude": QUITO[0], "longitude": QUITO[1],
            "start_date": s, "end_date": e,
            "daily": DAILY, "timezone": "America/Guayaquil"},
            timeout=20).json()["daily"]
        return _to_df(r)
    except Exception:
        days = pd.date_range(s, e)
        tail = get_history().tail(28).reset_index(drop=True)
        out = tail.iloc[[i % len(tail) for i in range(len(days))]].copy()
        out["date"] = days
        return out.reset_index(drop=True)


def get_forecast(lat=14.4644, lon=75.9218, days=7):
    """Live 7-day forecast (default: Davangere) for the demo."""
    r = requests.get("https://api.open-meteo.com/v1/forecast", params={
        "latitude": lat, "longitude": lon, "forecast_days": days,
        "daily": DAILY, "timezone": "Asia/Kolkata"}, timeout=20).json()["daily"]
    return _to_df(r)


if __name__ == "__main__":
    print(get_history().head())
    print(get_forecast())