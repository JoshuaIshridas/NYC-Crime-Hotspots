import streamlit as st
import pandas as pd
import numpy as np
import geopandas as gpd
import folium
from branca.colormap import linear
from streamlit_folium import st_folium
import requests

from config import DEFAULT_CRIME_TYPES, PRECINCT_GEOJSON_URL, HISTORY_MONTHS, ROLLING_WINDOW
from data_prep import fetch_nypd_data, monthly_counts_by_precinct
from model import predict_next_month_rolling, predict_next_month_linear

st.set_page_config(page_title="NYC Crime Hotspots (Fast)", layout="wide")

st.title("NYC Crime Hotspot Heatmap — Quick Baseline")
st.write("""
Select a crime type and method to predict **next month's** precinct hotspots using recent history.
""")

with st.sidebar:
    crime = st.selectbox("Crime type", DEFAULT_CRIME_TYPES, index=0)
    months = st.slider("History window (months)", 6, 36, HISTORY_MONTHS, step=3)
    method = st.radio("Prediction method", ["Rolling average", "Linear trend"], index=0)
    topk = st.slider("Top area to highlight (number of precincts)", 5, 30, 15)
    st.markdown("---")
    st.caption("Optional: Replace remote URLs with local files if needed.")

@st.cache_data(show_spinner=True)
def load_precincts():
    try:
        gdf = gpd.read_file(PRECINCT_GEOJSON_URL)
        # Normalize precinct code field
        if "precinct" in gdf.columns:
            gdf["addr_pct_cd"] = gdf["precinct"].astype(int)
        elif "Precinct" in gdf.columns:
            gdf["addr_pct_cd"] = gdf["Precinct"].astype(int)
        else:
            # try a generic guess
            for col in gdf.columns:
                if "precinct" in col.lower():
                    gdf["addr_pct_cd"] = gdf[col].astype(int)
                    break
        return gdf[["addr_pct_cd", "geometry"]]
    except Exception as e:
        st.error(f"Failed to load precinct polygons: {e}")
        return None

@st.cache_data(show_spinner=True)
def load_counts(crime, months):
    df = fetch_nypd_data(months=months, crime_filter=crime)
    counts = monthly_counts_by_precinct(df)
    return counts

gdf = load_precincts()
counts = load_counts(crime, months)

if gdf is None or counts is None or counts.empty:
    st.warning("No data available. Try increasing history or check connectivity.")
    st.stop()

# Predict next month
if method == "Rolling average":
    preds = predict_next_month_rolling(counts, window=ROLLING_WINDOW)
else:
    preds = predict_next_month_linear(counts)

# Merge with precinct polygons
gpred = gdf.merge(preds, on="addr_pct_cd", how="left")
gpred["pred_fill"] = gpred["pred"].fillna(0)

# Rank and pick top-k
top = gpred.sort_values("pred_fill", ascending=False).head(topk).copy()
top = gpd.GeoDataFrame(top, geometry="geometry", crs=gpred.crs)

for df_ in (gpred, top):
    for col in df_.columns:
        if pd.api.types.is_datetime64_any_dtype(df_[col]):
            df_[col] = df_[col].astype(str)

# Build Folium map
center = [40.7128, -74.0060]
m = folium.Map(location=center, zoom_start=10, control_scale=True)

# Choropleth-style coloring
vmax = gpred["pred_fill"].quantile(0.95) if gpred["pred_fill"].max() > 0 else 1
cmap = linear.OrRd_09.scale(0, vmax)


folium.GeoJson(
    gpred.to_json(),
    style_function=lambda feat: {
        "fillColor": cmap(feat["properties"]["pred_fill"] or 0),
        "color": "#444",
        "weight": 1,
        "fillOpacity": 0.6,
    },
    highlight_function=lambda feat: {
    "fillColor": cmap(feat["properties"]["pred_fill"] or 0),
    "fillOpacity": 0.8,
    "color": "blue",
    "weight": 4,
    },
    tooltip=folium.features.GeoJsonTooltip(
        fields=["addr_pct_cd", "pred"],
        aliases=["Precinct", "Predicted next month"],
        labels=True
    ),
    name="Predicted intensity"
).add_to(m)

# Highlight top-k precinct borders
top_ids = set(top["addr_pct_cd"].tolist())

folium.GeoJson(
    gpred.to_json(),
    style_function=lambda feat: {
        "fill": False,
        "color": "black" if feat["properties"]["addr_pct_cd"] in top_ids else "none",
        "weight": 3 if feat["properties"]["addr_pct_cd"] in top_ids else 0,
    },
    highlight_function=lambda feat: {
        "fillColor": "#ffff00",
        "fillOpacity": 0.3,
    },
    name=f"Top {topk}"
).add_to(m)

cmap.add_to(m)
st_map = st_folium(m, width=1200, height=650)

st.subheader("Top precincts by predicted count")
top_tbl = top[["addr_pct_cd", "pred"]].sort_values("pred", ascending=False).rename(columns={"addr_pct_cd": "Precinct", "pred": "Predicted next month"})
st.dataframe(top_tbl, use_container_width=True)

with st.expander("Notes & Extensions"):
    st.markdown("""
    - **Method:** This is a quick baseline using either a rolling average or a simple linear trend per precinct.
    - **Limitations:** No control for seasonality or covariates; subject to reporting and policing biases.
    - **Next steps (if you have time):**
        - Add seasonality via SARIMA/Prophet; include holiday flags.
        - Add 311 calls, subway stops, nightlife POIs for better features.
        - Switch to H3 hex cells for finer spatial resolution.
        - Evaluate with backtesting metrics like Hit@k and PAI.
    """)