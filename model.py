import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression

def predict_next_month_rolling(df_counts: pd.DataFrame, window: int = 3) -> pd.DataFrame:
    """Given monthly counts per precinct, predict next month by rolling mean."""
    preds = []
    for pct, g in df_counts.groupby("addr_pct_cd"):
        g = g.sort_values("ym")
        g["pred"] = g["count"].rolling(window=window).mean()
        # Next month timestamp
        if not len(g):
            continue
        next_month = (g["ym"].max() + pd.offsets.MonthBegin(1))
        last_pred = g["pred"].iloc[-1]
        preds.append({"addr_pct_cd": pct, "ym": next_month, "pred": float(last_pred if pd.notnull(last_pred) else g["count"].iloc[-1])})
    out = pd.DataFrame(preds)
    out["pred"] = pd.to_numeric(out["pred"], errors="coerce").fillna(0).clip(lower=0).round(0).astype(int)
    return out

def predict_next_month_linear(df_counts: pd.DataFrame) -> pd.DataFrame:
    """Simple linear regression over time index per precinct to predict next month."""
    preds = []
    for pct, g in df_counts.groupby("addr_pct_cd"):
        g = g.sort_values("ym")
        if len(g) < 3:
            # not enough data; fallback to last count
            next_month = (g["ym"].max() + pd.offsets.MonthBegin(1))
            preds.append({"addr_pct_cd": pct, "ym": next_month, "pred": float(g["count"].iloc[-1])})
            continue
        # time index
        g = g.copy()
        g["t"] = (g["ym"] - g["ym"].min()) / pd.Timedelta(days=30)
        X = g[["t"]].values
        y = g["count"].values
        lr = LinearRegression()
        lr.fit(X, y)
        next_t = (g["ym"].max() + pd.offsets.MonthBegin(1) - g["ym"].min()) / pd.Timedelta(days=30)
        yhat = lr.predict([[next_t]])[0]
        preds.append({"addr_pct_cd": pct, "ym": (g["ym"].max() + pd.offsets.MonthBegin(1)), "pred": float(max(0.0, yhat))})
    out = pd.DataFrame(preds)
    out["pred"] = pd.to_numeric(out["pred"], errors="coerce").fillna(0).clip(lower=0).round(0).astype(int)
    return out