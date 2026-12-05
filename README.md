# Demand Forecasting Agent

Context-aware retail demand forecasting + inventory decisions.
Built for the TCS Technology Day Hackathon.

## Problem
Demand forecasts that use only historical POS sales miss real-world signals
(local events, weather, customer traffic), causing overstock and stockouts.

## What it does
1. Forecasts the next 7 days of demand per product family, with a P10 to P90 range
2. Uses calendar, event/holiday, weather and footfall-proxy signals
3. Converts forecasts into reorder quantities using safety stock from the model's uncertainty band
4. Explains each recommendation in plain English
5. What-if simulator for temperature, rain, event attendance and footfall

## Results (held-out weeks, time-based split)
| Model | WAPE |
|---|---|
| Baseline (4-week same-weekday average) | 12.60% |
| ML, sales history only | 10.30% |
| + weather | 10.52% |
| + events (shipped model) | **9.87%** |
| + footfall proxy | 10.06% |

- Shipped model has about 22% lower error than the baseline.
- P10 to P90 band covers 82% of actual sales (target 80%).
- Event awareness gave the clearest gain. Weather and footfall proxy showed no
  measurable gain on this dataset, and we report that honestly. They remain
  available as inputs and as what-if scenarios.

## Architecture
Favorita sales + holidays + transactions + Open-Meteo weather
-> feature engineering (all lags >= 7 days, no leakage)
-> LightGBM (mean + P10 + P90)
-> inventory engine (demand over lead time + band-based safety stock)
-> agent (forecast -> scenario -> inventory -> explanations)
-> Streamlit dashboard

## Run
```bash
python3.12 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
# put Favorita CSVs (train, stores, holidays_events, transactions) in data/raw/
python src/feature_engineering.py
python src/train_model.py
streamlit run app.py
```

## Honest limitations
- Trained and validated on Favorita (Ecuador, Quito stores) because it is the
  public dataset with sales, transactions and holidays. The pipeline is
  store-agnostic. Live Davangere weather and manual events are used in the demo.
- Stock levels in the demo are simulated. In production they come from the
  store's inventory system.
- What-if multipliers are manager assumptions on top of the ML forecast, not
  learned effects.
- Backtest uses observed weather, not archived weather forecasts.
- Footfall is proxied by store transactions, with no physical sensor.

## Project structure
src/ (weather, feature_engineering, train_model, inventory, agent), app.py, data/, models/