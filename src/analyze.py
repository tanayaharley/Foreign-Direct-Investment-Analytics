"""FDI-to-GDP benchmarking, forecasting backtest, and dashboard:  python -m src.analyze"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"


def load_long(path: Path = ROOT / "FDI data.csv") -> pd.DataFrame:
    wide = pd.read_csv(path)
    long = wide.melt(id_vars="Sector", var_name="fiscal_year", value_name="fdi_usd_million")
    long["year"] = long["fiscal_year"].str[:4].astype(int)  # FY2000-01 -> 2000
    long["Sector"] = long["Sector"].str.replace(r"\s*\(.*", "", regex=True).str.strip()
    return long.rename(columns={"Sector": "sector"})


def build_database(long: pd.DataFrame, gdp: pd.DataFrame) -> sqlite3.Connection:
    con = sqlite3.connect(":memory:")
    long.to_sql("fdi", con, index=False)
    gdp.to_sql("gdp", con, index=False)
    return con


# --- one-step-ahead forecasters: history (oldest first) -> next value ---
def naive(h):
    return h[-1]


def moving_average(h, k=3):
    return float(np.mean(h[-k:]))


def linear_trend(h):
    slope, intercept = np.polyfit(np.arange(len(h)), h, 1)
    return float(intercept + slope * len(h))


def log_trend(h):
    slope, intercept = np.polyfit(np.arange(len(h)), np.log(h), 1)
    return float(np.exp(intercept + slope * len(h)))


def blend(h):
    """Average of the 3-year moving average and the linear trend."""
    return (moving_average(h) + linear_trend(h)) / 2


MODELS = {"naive": naive, "moving_average_3y": moving_average, "linear_trend": linear_trend,
          "log_linear_trend": log_trend, "ma_regression_blend": blend}


def backtest(totals: pd.Series, min_history: int = 5) -> dict:
    """Expanding window: each year is forecast from earlier years only."""
    values = totals.to_numpy(float)
    actual = values[min_history:]
    out = {}
    for name, model in MODELS.items():
        predicted = np.array([model(values[:i]) for i in range(min_history, len(values))])
        out[name] = {"mape": float(np.mean(np.abs(predicted / actual - 1))),
                     "mae_usd_million": float(np.mean(np.abs(predicted - actual)))}
    for scores in out.values():
        scores["mae_improvement_vs_naive"] = 1 - scores["mae_usd_million"] / out["naive"]["mae_usd_million"]
    return out


def dashboard(long, totals, gdp, under):
    top = long.groupby("sector")["fdi_usd_million"].sum().nlargest(10).sort_values()
    ratio = 1e6 * totals / gdp.set_index("year")["gdp_usd"]
    fig = make_subplots(rows=4, cols=1, subplot_titles=(
        "Total FDI inflow (US$ billion)", "FDI as a share of GDP",
        "Top 10 sectors, 2000-17 (US$ billion)",
        "Eight under-invested sectors (FDI per US$ million of GDP)"),
        vertical_spacing=0.07)
    blue = "#2a6fbb"
    fig.add_trace(go.Bar(x=totals.index, y=totals / 1e3, marker_color=blue), 1, 1)
    fig.add_trace(go.Scatter(x=ratio.index, y=ratio, mode="lines+markers", line_color=blue), 2, 1)
    fig.add_trace(go.Bar(x=top / 1e3, y=top.index.str.title().str[:32], orientation="h",
                         marker_color=blue), 3, 1)
    u = under.iloc[::-1]
    fig.add_trace(go.Bar(x=u["avg_fdi_per_million_gdp"], y=u["sector"].str.title().str[:32],
                         orientation="h", marker_color="#c0562b"), 4, 1)
    fig.update_yaxes(tickformat=".1%", row=2, col=1)
    fig.update_layout(title="Foreign direct investment in India, FY2000-01 to FY2016-17",
                      showlegend=False, height=1300, template="plotly_white")
    fig.write_html(RESULTS / "dashboard.html", include_plotlyjs="cdn")


def main():
    RESULTS.mkdir(exist_ok=True)
    long = load_long()
    gdp = pd.read_csv(ROOT / "data" / "india_gdp.csv")
    con = build_database(long, gdp)
    under = pd.read_sql((ROOT / "sql" / "under_invested.sql").read_text(), con)
    under.round(4).to_csv(RESULTS / "under_invested_sectors.csv", index=False)
    totals = long.groupby("year")["fdi_usd_million"].sum()
    scores = backtest(totals)
    (RESULTS / "forecast_backtest.json").write_text(json.dumps(scores, indent=2) + "\n")
    # Tidy extract to connect Tableau or Power BI to
    tidy = long.merge(gdp, on="year")
    tidy["fdi_to_gdp"] = 1e6 * tidy["fdi_usd_million"] / tidy["gdp_usd"]
    tidy.to_csv(RESULTS / "bi_extract.csv", index=False)
    dashboard(long, totals, gdp, under)
    print(under.to_string())
    print(json.dumps(scores, indent=2))


if __name__ == "__main__":
    main()
