"""
Streamlit dashboard — Place Laurier due diligence (stretch goal).

Run locally:   streamlit run app/dashboard.py
Reads the raw tables through src.data_access (Neon PostgreSQL if DATABASE_URL is set,
else local CSVs), applies the full cleaning rules from the audit, and displays the five
decisive investment-committee charts plus filters.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.data_access import load_tables  # noqa: E402

st.set_page_config(page_title="Place Laurier — Investment Committee Dashboard", layout="wide")


@st.cache_data(show_spinner="Loading and cleaning Place Laurier tables…")
def build_facts() -> pd.DataFrame:
    T = load_tables()
    o = T["orders"].drop_duplicates().copy()
    it = T["order_items"].drop_duplicates().copy()
    c = T["customers"].copy()
    p = T["products"].copy()
    r = T["reviews"].drop_duplicates().copy()

    # Cleaning rules (matching notebooks/eda_place_laurier.ipynb)
    it["_ph"] = it["unit_price"] >= 99999
    it = it.sort_values(["order_id", "item_seq", "_ph"]).drop_duplicates(["order_id", "item_seq"], keep="first")
    it = it[it["quantity"] > 0].copy()
    it["freight_value"] = it["freight_value"].abs()
    it = it.merge(p[["product_id", "list_price"]], on="product_id", how="left")
    it.loc[it["_ph"], "unit_price"] = it.loc[it["_ph"], "list_price"]
    it["line"] = it["unit_price"] * it["quantity"]

    agg = it.groupby("order_id").agg(items_value=("line", "sum"), freight=("freight_value", "sum"))
    agg["order_value"] = agg["items_value"] + agg["freight"]
    main_seller = it.sort_values("line", ascending=False).drop_duplicates("order_id").set_index("order_id")["seller_id"]
    rev = r.sort_values("review_ts").groupby("order_id")["review_score"].last()

    F = (
        o.merge(c[["customer_id", "region"]], on="customer_id", how="left")
         .merge(agg, on="order_id", how="left")
         .merge(main_seller.rename("main_seller"), on="order_id", how="left")
         .merge(rev, on="order_id", how="left")
    )
    bad = F["delivered_ts"].notna() & F["shipped_ts"].notna() & (F["delivered_ts"] < F["shipped_ts"])
    F.loc[bad, "delivered_ts"] = pd.NaT

    F["is_sale"] = ~F["order_status"].isin(["canceled", "unavailable"])
    F["is_canceled"] = F["order_status"].eq("canceled")
    F["month"] = F["order_purchase_ts"].dt.to_period("M").dt.to_timestamp()
    F["approval_h"] = (F["order_approved_ts"] - F["order_purchase_ts"]).dt.total_seconds() / 3600
    F["delivery_days"] = (F["delivered_ts"] - F["order_purchase_ts"]).dt.total_seconds() / 86400
    F["is_delivered"] = F["delivered_ts"].notna() & F["order_status"].eq("delivered")
    F["is_late"] = F["delivered_ts"].dt.normalize() > F["estimated_delivery_date"]
    F["review_valid"] = F["review_score"].notna() & ~F["is_canceled"]
    return F


F = build_facts()

st.title("Place Laurier — Investment Committee Dashboard")
st.caption(
    "Marché Nordique Capital · Audited 2024–2025 export · "
    "GMV excludes cancelled/unavailable orders · Aggregated view only (Law 25 compliant)"
)

regions = st.sidebar.multiselect("Filter by Québec region", sorted(F["region"].dropna().unique()), default=None)
fulfil = st.sidebar.multiselect("Filter by fulfilment", ["laurier", "seller"], default=None)

F_view = F.copy()
if regions:
    F_view = F_view[F_view["region"].isin(regions)]
if fulfil:
    F_view = F_view[F_view["fulfillment"].isin(fulfil)]

S = F_view[F_view["is_sale"] & F_view["order_value"].notna()]
D = F_view[F_view["is_delivered"]]
R = D[D["review_valid"]]

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Audited GMV", f"{S['order_value'].sum()/1e6:,.2f} M$")
k2.metric("Sales Orders", f"{len(S):,}")
k3.metric("AOV", f"{S['order_value'].mean():,.0f} $")
k4.metric("On-Time Rate", f"{100*(1-D['is_late'].mean()):.1f} %")
k5.metric("Mean Review", f"{R['review_score'].mean():.2f} ★")

c1, c2 = st.columns(2)
with c1:
    st.subheader("1 · Monthly GMV (Q1)")
    st.bar_chart(S.groupby("month")["order_value"].sum())
with c2:
    st.subheader("2 · Late-Delivery Rate by Region (Q12)")
    st.bar_chart(D.groupby("region")["is_late"].mean().mul(100).sort_values())

c3, c4 = st.columns(2)
with c3:
    st.subheader("3 · Review Score Distribution: On Time vs Late (Q19)")
    st.bar_chart(
        pd.crosstab(R["review_score"], R["is_late"], normalize="columns")
          .mul(100)
          .rename(columns={False: "On time (%)", True: "Late (%)"})
    )
with c4:
    st.subheader("4 · Simpson's Paradox: Delivery Days by Region & Fulfilment (Q14)")
    tbl = D.groupby(["region", "fulfillment"])["delivery_days"].mean().unstack()
    if {"laurier", "seller"}.issubset(tbl.columns):
        tbl["Laurier − Seller (d)"] = tbl["laurier"] - tbl["seller"]
    st.dataframe(tbl.round(2), use_container_width=True)

st.subheader("5 · Cancellation Rate by Approval Delay (Q16)")
C = F_view[F_view["order_status"] != "processing"].copy()
C["approval_bucket"] = pd.cut(C["approval_h"], [-0.01, 6, 24, 48, 1e6], labels=["<= 6 h", "6-24 h", "24-48 h", "> 48 h"])
st.bar_chart(C.groupby("approval_bucket", observed=True)["is_canceled"].mean().mul(100))

cnt = S.groupby("customer_id").size()
if len(cnt) > 0:
    rep_pct = 100 * (cnt > 1).mean()
    rep_gmv = 100 * S[S["customer_id"].isin(cnt[cnt > 1].index)]["order_value"].sum() / S["order_value"].sum()
    st.info(
        f"**Repeat buyers (Q5):** {rep_pct:.1f} % of buyers place ≥ 2 orders and generate **{rep_gmv:.1f} % of GMV**."
    )
