# app.py — Streamlit dashboard that reads Excel or cleaned CSV and preprocesses automatically
import os
import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Retail Analytics Dashboard", layout="wide")
st.title("📊 Superstore Sales Dashboard")

# --- 1. load file (CSV if exists, otherwise Excel) ---
CSV = "cleaned_superstore.csv"
XLSX = "Sample - Superstore.xlsx"

if os.path.exists(CSV):
    df = pd.read_csv(CSV, encoding='latin-1') # <-- This is the edited line
elif os.path.exists(XLSX):
    df = pd.read_excel(XLSX)
else:
    st.error("Data file not found. Put cleaned_superstore.csv or 'Sample - Superstore.xlsx' in the same folder as app.py.")
    st.stop()

# The rest of your code remains the same.
# --- 2. preprocessing (safe, idempotent) ---
# parse Order Date
if "Order Date" in df.columns:
    df["Order Date"] = pd.to_datetime(df["Order Date"], errors="coerce")
    df = df.dropna(subset=["Order Date"])
    df["Year"] = df["Order Date"].dt.year
    df["Month"] = df["Order Date"].dt.month_name()
    # order-month for time series
    df["Order_Month"] = df["Order Date"].dt.to_period("M").dt.to_timestamp()
else:
    st.error("'Order Date' column not found in the dataset.")
    st.stop()

# fill missing numeric with median
numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
for c in numeric_cols:
    df[c] = df[c].fillna(df[c].median())

# fill missing categorical with 'Unknown'
categorical_cols = df.select_dtypes(include=["object"]).columns.tolist()
for c in categorical_cols:
    df[c] = df[c].fillna("Unknown")

# save a cleaned copy (optional)
if not os.path.exists(CSV):
    try:
        df.to_csv(CSV, index=False)
    except Exception:
        pass

# --- 3. sidebar filters ---
categories = sorted(df["Category"].dropna().unique().tolist()) if "Category" in df.columns else []
years = sorted(df["Year"].dropna().unique().tolist())

selected_categories = st.sidebar.multiselect("Category", options=categories, default=categories)
selected_years = st.sidebar.multiselect("Year", options=years, default=years)

df_filtered = df.copy()
if categories:
    df_filtered = df_filtered[df_filtered["Category"].isin(selected_categories)]
if len(years) > 0:
    df_filtered = df_filtered[df_filtered["Year"].isin(selected_years)]

# --- 4. KPI cards ---
col1, col2, col3 = st.columns(3)
col1.metric("Total Sales", f"${df_filtered['Sales'].sum():,.0f}")
col2.metric("Total Profit", f"${df_filtered['Profit'].sum():,.0f}")
col3.metric("Total Quantity", f"{int(df_filtered['Quantity'].sum()):,}")

st.markdown("---")

# --- 5. Charts ---
# Bar: Sales by Category
if "Category" in df_filtered.columns:
    bar = df_filtered.groupby("Category", as_index=False)["Sales"].sum().sort_values("Sales", ascending=False)
    fig_bar = px.bar(bar, x="Category", y="Sales", title="Total Sales by Category", color="Category")
    st.plotly_chart(fig_bar, use_container_width=True)
else:
    st.info("No 'Category' column to show bar chart.")

# Line: Monthly Sales Trend
ts = df_filtered.groupby("Order_Month", as_index=False)["Sales"].sum().sort_values("Order_Month")
if not ts.empty:
    fig_line = px.line(ts, x="Order_Month", y="Sales", title="Monthly Sales Trend", markers=True)
    fig_line.update_xaxes(tickformat="%Y-%m")
    st.plotly_chart(fig_line, use_container_width=True)
else:
    st.info("Not enough date data to show time series.")

# Scatter: Sales vs Profit
if {"Sales", "Profit"}.issubset(df_filtered.columns):
    fig_scatter = px.scatter(df_filtered, x="Sales", y="Profit", color="Category" if "Category" in df_filtered.columns else None,
                             size="Quantity" if "Quantity" in df_filtered.columns else None,
                             hover_data=["Sub-Category"] if "Sub-Category" in df_filtered.columns else None,
                             title="Sales vs Profit")
    st.plotly_chart(fig_scatter, use_container_width=True)

# Heatmap: correlation
corr_cols = [c for c in ["Sales","Profit","Quantity","Discount"] if c in df_filtered.columns]
if len(corr_cols) >= 2:
    corr = df_filtered[corr_cols].corr()
    fig_heat = px.imshow(corr, text_auto=True, title="Correlation Heatmap")
    st.plotly_chart(fig_heat, use_container_width=True)

st.write("Data preview:")
st.dataframe(df_filtered.head(10))