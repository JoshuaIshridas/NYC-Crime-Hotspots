import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import requests
from urllib.parse import urlencode
from config import HISTORIC_BASE, CURRENT_BASE, COLUMNS

def _soql_where_clause(months=24, crime_filter=None):
    # Pull records since a cutoff date (ISO format)
    end = pd.Timestamp.today().normalize()
    start = (end - pd.DateOffset(months=months)).date().isoformat()
    clauses = [f"cmplnt_fr_dt >= '{start}'"]
    # Only rows with a valid precinct and coordinates
    clauses.append("addr_pct_cd IS NOT NULL")
    clauses.append("latitude IS NOT NULL")
    clauses.append("longitude IS NOT NULL")
    if crime_filter:
        # Match offense description containing the crime keyword
        # Example: ofns_desc like 'ROBBERY'
        clauses.append(f"upper(ofns_desc) like upper('%{crime_filter}%')")
    return " AND ".join(clauses)

def _build_url(base, where, limit=50000):
    params = {
        "$select": ",".join(COLUMNS),
        "$where": where,
        "$limit": limit,
    }
    return base + "?" + urlencode(params)

def fetch_nypd_data(months=24, crime_filter=None, use_historic=True, use_current=True):
    frames = []
    where = _soql_where_clause(months=months, crime_filter=crime_filter)
    if use_historic:
        url = _build_url(HISTORIC_BASE, where)
        frames.append(pd.read_csv(url, dtype=str))
    if use_current:
        url = _build_url(CURRENT_BASE, where)
        frames.append(pd.read_csv(url, dtype=str))
    if not frames:
        raise ValueError("No dataset sources selected.")
    df = pd.concat(frames, ignore_index=True)
    return _clean(df)

def _clean(df: pd.DataFrame) -> pd.DataFrame:
    # Parse dates; remove rows without precinct code
    df = df.copy()
    df["cmplnt_fr_dt"] = pd.to_datetime(df["cmplnt_fr_dt"], errors="coerce")
    df = df.dropna(subset=["cmplnt_fr_dt", "addr_pct_cd"])
    # Keep only needed columns
    keep = set([c for c in df.columns if c in set(COLUMNS)])
    df = df[list(keep)]
    # Cast precinct to int (where possible)
    df["addr_pct_cd"] = pd.to_numeric(df["addr_pct_cd"], errors="coerce").astype("Int64")
    # Normalize offense description
    if "ofns_desc" in df.columns:
        df["ofns_desc"] = df["ofns_desc"].fillna("").str.upper()
    return df

def monthly_counts_by_precinct(df: pd.DataFrame) -> pd.DataFrame:
    # Create year-month period
    m = df.copy()
    m["ym"] = m["cmplnt_fr_dt"].dt.to_period("M").dt.to_timestamp()
    agg = (
        m.groupby(["addr_pct_cd", "ym"], dropna=True)
         .size()
         .reset_index(name="count")
         .sort_values(["addr_pct_cd", "ym"])
    )
    # Ensure continuous monthly index per precinct
    out_frames = []
    for pct, g in agg.groupby("addr_pct_cd"):
        idx = pd.period_range(g["ym"].min().to_period("M"), g["ym"].max().to_period("M"), freq="M").to_timestamp()
        g2 = g.set_index("ym").reindex(idx).rename_axis("ym").reset_index()
        g2["addr_pct_cd"] = pct
        g2["count"] = g2["count"].fillna(0).astype(int)
        out_frames.append(g2)
    res = pd.concat(out_frames, ignore_index=True)
    return res[["addr_pct_cd", "ym", "count"]]