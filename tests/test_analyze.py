import pandas as pd
import pytest

from src.analyze import ROOT, backtest, build_database, linear_trend, load_long, moving_average


def test_long_format_keeps_every_dollar():
    wide = pd.read_csv(ROOT / "FDI data.csv")
    long = load_long()
    assert len(long) == wide.shape[0] * 17
    assert long["fdi_usd_million"].sum() == pytest.approx(wide.iloc[:, 1:].to_numpy().sum())
    assert long["sector"].nunique() == wide.shape[0]


def test_forecasters():
    assert moving_average([1, 2, 3, 4]) == 3
    assert linear_trend([1, 2, 3, 4]) == pytest.approx(5)


def test_backtest_on_perfect_line():
    r = backtest(pd.Series(range(10, 30)))
    assert r["linear_trend"]["mae_usd_million"] == pytest.approx(0, abs=1e-9)
    assert r["naive"]["mae_usd_million"] == pytest.approx(1)


def test_under_invested_query():
    rows = [(s, y, v) for y in range(2000, 2005) for s, v in
            [("LOW", 1), ("LOW2", 2), ("MID", 50), ("HIGH", 500), ("MISCELLANEOUS X", 0)]]
    con = build_database(pd.DataFrame(rows, columns=["sector", "year", "fdi_usd_million"]),
                         pd.DataFrame({"year": range(2000, 2005), "gdp_usd": 1e12}))
    out = pd.read_sql((ROOT / "sql" / "under_invested.sql").read_text(), con)
    assert out["sector"].tolist() == ["LOW", "LOW2"]
    assert out.loc[0, "avg_fdi_per_million_gdp"] == pytest.approx(1.0)
