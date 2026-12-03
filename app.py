"""Streamlit dashboard for the derivatives valuation and control demo."""

import pandas as pd
import streamlit as st

from derivatives_recon.data import sample_positions, sample_sources
from derivatives_recon.portfolio import MarketState, attribute_pnl, mark_portfolio
from derivatives_recon.reconciliation import Tolerances, reconcile
from derivatives_recon.storage import Store

st.set_page_config(page_title="Valuation Control Lab", page_icon="📊", layout="wide")
st.title("Derivatives Valuation & P&L Reconciliation")
st.caption("A fictional, reproducible workflow built around transparent European option marks.")

with st.sidebar:
    st.header("Control settings")
    absolute = st.number_input("Absolute tolerance (price points)", min_value=0.0, value=1.0, step=0.25)
    relative = st.number_input("Relative tolerance", min_value=0.0, value=0.0001, step=0.0001,
                               format="%.4f")
    st.caption("Break when |A − B| exceeds absolute + relative × max(|A|, |B|).")

positions = sample_positions()
primary, secondary, valuation_date = sample_sources()
results = reconcile(primary, secondary, Tolerances(absolute, relative))
base = MarketState(positions[0].expiry.replace(year=2026, month=12, day=3), 5985.25)
# A modest illustrative one-day market move for the P&L attribution panel.
prior = MarketState(base.valuation_date.replace(day=2), 5962.0, -0.002, -0.0005)
current = MarketState(base.valuation_date, base.spot, 0.0, 0.0)
marks = mark_portfolio(positions, current)
pnl = [attribute_pnl(position, prior, current) for position in positions]

col1, col2, col3, col4 = st.columns(4)
col1.metric("Positions", len(positions))
col2.metric("Portfolio market value", f"${sum(x['market_value'] for x in marks):,.0f}")
col3.metric("P&L (illustrative)", f"${sum(x['total_pnl'] for x in pnl):,.0f}")
col4.metric("Exceptions", sum(row["status"] != "PASS" for row in results))

tab1, tab2, tab3, tab4 = st.tabs(["Reconciliation", "Portfolio & Greeks", "P&L attribution", "Audit trail"])
with tab1:
    frame = pd.DataFrame(results)
    exceptions = frame[frame.status != "PASS"]
    st.subheader("Source comparison")
    st.dataframe(frame, use_container_width=True, hide_index=True)
    st.download_button("Download full reconciliation CSV", frame.to_csv(index=False),
                       "reconciliation.csv", "text/csv")
    st.subheader("Exception report")
    st.dataframe(exceptions, use_container_width=True, hide_index=True)
    if st.button("Save this run and audit event", type="primary"):
        import uuid
        Store().save_run(str(uuid.uuid4()), valuation_date, absolute, relative, results)
        st.success("Run saved to data/reconciliation.sqlite with an audit event.")
with tab2:
    st.write("Signed positions use quantity × contract multiplier. Greeks are portfolio-scaled.")
    st.dataframe(pd.DataFrame(marks)[["position_id", "instrument_id", "quantity", "unit_price",
        "market_value", "delta_exposure", "gamma_exposure", "vega_exposure", "theta_exposure"]],
        use_container_width=True, hide_index=True)
with tab3:
    pnl_frame = pd.DataFrame(pnl)
    st.caption("Sequential repricing order: spot → volatility → rate → one-day carry. Residual closes any numerical gap.")
    st.dataframe(pnl_frame, use_container_width=True, hide_index=True)
    st.bar_chart(pnl_frame.set_index("instrument_id")[["spot_pnl", "vol_pnl", "rate_pnl", "carry_pnl"]])
with tab4:
    try:
        st.dataframe(pd.DataFrame(Store().audit_events()), use_container_width=True, hide_index=True)
    except Exception as exc:
        st.info(f"No saved run yet. Save a run in Reconciliation to create an audit event. ({exc})")
