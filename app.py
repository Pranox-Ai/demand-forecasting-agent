import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "src"))

import agent                      # noqa: E402
from weather import get_forecast  # noqa: E402

PROC = ROOT / "data" / "processed"

st.set_page_config(page_title="Demand Forecasting Agent", layout="wide")
st.title("Demand Forecasting Agent")
st.caption("Context-aware retail demand forecasting + inventory decisions")

meta = agent.load_meta()
stores = meta["stores"]

# ---------- sidebar ----------
store = st.sidebar.selectbox(
    "Store", stores, index=stores.index(44) if 44 in stores else 0)
lead = st.sidebar.slider("Supplier lead time (days)", 1, 7, 2)
service = st.sidebar.select_slider("Service level", [0.90, 0.95, 0.99], value=0.95)
page = st.sidebar.radio(
    "Screen", ["Overview", "Forecast", "Signals", "Inventory", "What-if", "Evidence"])
st.sidebar.markdown("---")
st.sidebar.caption(
    "Model trained on the Favorita grocery dataset (Quito stores, real Quito "
    "weather via Open-Meteo). Live Davangere weather is shown on the Signals screen.")

# ---------- state ----------
base, recent = agent.make_forecast(store)
skey = f"stock_{store}"
if skey not in st.session_state:
    st.session_state[skey] = agent.default_stock(base)
st.session_state.setdefault("events", [])
stock = st.session_state[skey]

res = agent.run_agent(store, stock, lead, service)
rec = res["recommendations"]
fdates = f"{base['date'].min():%d %b %Y} to {base['date'].max():%d %b %Y}"

# ---------- screens ----------
if page == "Overview":
    st.subheader(f"Store {store} · forecast week {fdates}")
    st.caption("Demo as-of date = end of the Favorita data (15 Aug 2017). "
               "Live Davangere weather on the Signals screen is for today.")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Predicted demand (7 days)", f"{base['pred'].sum():,.0f} units")
    c2.metric("Families at HIGH risk", int((rec["risk"] == "HIGH").sum()))
    c3.metric("Families to reorder", int((rec["order_qty"] > 0).sum()))
    c4.metric("Model WAPE (validation)", f"{agent.model_wape() * 100:.1f}%")
    st.markdown("#### Agent alerts")
    if res["alerts"]:
        for a in res["alerts"]:
            st.warning(a)
    else:
        st.success("All families have sufficient cover.")

elif page == "Forecast":
    st.subheader("7-day demand forecast")
    fam = st.selectbox("Product family", sorted(base["family"].unique()))
    h = recent[recent["family"] == fam].rename(columns={"sales": "units"})
    f = base[base["family"] == fam]
    fig = go.Figure()
    fig.add_scatter(x=h["date"], y=h["units"], mode="lines+markers",
                    name="History")
    if "p10" in f.columns:
        fig.add_scatter(x=f["date"], y=f["p90"], mode="lines",
                        line=dict(width=0), showlegend=False, hoverinfo="skip")
        fig.add_scatter(x=f["date"], y=f["p10"], mode="lines",
                        line=dict(width=0), fill="tonexty",
                        fillcolor="rgba(100,160,255,0.25)",
                        name="P10 to P90 range")
    fig.add_scatter(x=f["date"], y=f["pred"], mode="lines+markers",
                    name="Forecast (expected)")
    fig.update_layout(yaxis_title="units")
    st.plotly_chart(fig, use_container_width=True)
    show = [c for c in ("date", "p10", "pred", "p90") if c in f.columns]
    st.dataframe(f[show].round(0), use_container_width=True)

elif page == "Signals":
    st.subheader("External signals")
    a, b = st.columns(2)
    with a:
        st.markdown("**Live weather forecast, Davangere (Open-Meteo)**")
        try:
            st.dataframe(get_forecast().round(1), use_container_width=True)
        except Exception as e:
            st.error(f"Weather API unreachable: {e}")
        st.markdown("**Footfall proxy: store transactions (last 60 days)**")
        tx = agent.transactions()
        tx = tx[tx["store_nbr"] == store].tail(60)
        st.plotly_chart(px.line(tx, x="date", y="transactions"),
                        use_container_width=True)
    with b:
        st.markdown("**Local events (manager input)**")
        with st.form("event_form", clear_on_submit=True):
            name = st.text_input("Event name", "College Cultural Fest")
            date = st.date_input("Date")
            att = st.number_input("Expected attendance", 0, 100000, 2000, step=100)
            cat = st.selectbox("Category", ["College", "Festival", "Sports", "Market"])
            if st.form_submit_button("Add event"):
                st.session_state["events"].append(
                    {"event": name, "date": str(date), "attendance": int(att),
                     "category": cat})
        if st.session_state["events"]:
            st.dataframe(pd.DataFrame(st.session_state["events"]),
                         use_container_width=True)
        st.caption("Events feed the What-if screen as manager assumptions.")

elif page == "Inventory":
    st.subheader("Inventory and reorder recommendations")
    st.caption("Edit current stock below; recommendations update. Safety stock "
               "is computed from the model's P10 to P90 uncertainty band.")
    edited = st.data_editor(
        stock, use_container_width=True, hide_index=True,
        disabled=["family"], key=f"ed_{store}")
    st.session_state[skey] = edited
    res = agent.run_agent(store, edited, lead, service)
    rec = res["recommendations"]
    st.dataframe(rec, use_container_width=True, hide_index=True)
    st.markdown("#### Why the agent recommends this")
    for a in res["alerts"] or ["No reorder risk right now."]:
        st.write("• " + a)

elif page == "What-if":
    st.subheader("What-if simulation")
    st.caption("Scenario multipliers are manager assumptions applied on top of "
               "the ML forecast, not learned effects.")
    ev_att = sum(e["attendance"] for e in st.session_state["events"])
    c1, c2, c3, c4 = st.columns(4)
    temp = c1.slider("Temperature change (°C)", -5.0, 10.0, 0.0, 0.5)
    rain = c2.checkbox("Heavy rain")
    att = c3.number_input("Event attendance", 0, 100000, int(ev_att), step=500)
    foot = c4.slider("Footfall change (%)", -30, 50, 0)
    scen = dict(temp_delta=temp, heavy_rain=rain,
                event_attendance=att, footfall_pct=foot)
    s = agent.run_agent(store, stock, lead, service, scenario=scen)
    cmp = res["recommendations"][["family", "avg_daily", "order_qty", "risk"]].merge(
        s["recommendations"][["family", "avg_daily", "order_qty", "risk"]],
        on="family", suffixes=("_base", "_scenario"))
    cmp["order_change"] = cmp["order_qty_scenario"] - cmp["order_qty_base"]
    st.dataframe(cmp, use_container_width=True, hide_index=True)
    tot = pd.DataFrame({
        "scenario": ["Base", "What-if"],
        "units": [res["forecast"]["pred"].sum(), s["forecast"]["pred"].sum()]})
    st.plotly_chart(px.bar(tot, x="scenario", y="units", text_auto=".0f"),
                    use_container_width=True)

elif page == "Evidence":
    st.subheader("Does external context help? (ablation on held-out weeks)")
    ab = PROC / "ablation.csv"
    if ab.exists():
        d = pd.read_csv(ab)
        st.dataframe(d.round(2), use_container_width=True, hide_index=True)
        st.plotly_chart(px.bar(d, x="Model", y="WAPE_%", text_auto=".2f"),
                        use_container_width=True)
    cov = meta.get("coverage")
    if cov is not None:
        st.info(f"Uncertainty band check: {cov * 100:.0f}% of actual sales on "
                f"held-out weeks fell inside the P10 to P90 range "
                f"(ideal is about 80%).")
    fam = PROC / "ablation_by_family.csv"
    if fam.exists():
        st.markdown("**Per family** (gain > 0 means external signals helped)")
        st.dataframe(pd.read_csv(fam), use_container_width=True, hide_index=True)
    st.caption("Time-based split: trained before 2017-06-01, tested after. "
               "Weather in testing is observed weather, not archived forecasts.")