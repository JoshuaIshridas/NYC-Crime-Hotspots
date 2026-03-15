# NYC Crime Hotspot Heatmap 

**Goal:** Predict and visualize which NYC precincts are most likely to have the highest counts for a selected crime type *next month*, using simple rolling averages.

## Quickstart
1) **Create and activate env**
```bash
pip install -r requirements.txt
```

2) **Run the app**
```bash
streamlit run app.py
```

## Data sources
- **NYPD Complaint Data (Historic & Current YTD)** via NYC Open Data.
  - We access a filtered CSV over HTTP using the NYC Open Data endpoint. You can alternatively download a CSV manually and point the app to it.
- **NYPD Precincts GeoJSON** (polygon boundaries) from NYC GIS.

## How it works
- You choose a crime type (e.g., ROBBERY).
- The app fetches the last N months of complaint records (with geo + date).
- Aggregates to **monthly counts per precinct**.
- Predicts **next month** using a **rolling average** (baseline) or an optional simple **Linear Regression** on time index.
- Ranks precincts and renders a **Folium choropleth map** + a bar chart of top precincts.

## Files
- `app.py` — Streamlit UI and visualization.
- `data_prep.py` — Functions to load and clean NYC Open Data; monthly aggregation.
- `model.py` — Rolling-average and linear regression predictors.
- `config.py` — Tunables (months of history, endpoint URLs, etc.).

## Notes
- Internet access is required the first time to fetch the data and precinct polygons (or place local files and set paths in the sidebar).
- This is a simple baseline intended for quick delivery. See the "Extensions" section inside the app for ideas to iterate later.