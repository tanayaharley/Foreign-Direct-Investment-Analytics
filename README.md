# Foreign Direct Investment Analytics

FDI into India across 63 sectors, FY2000-01 to FY2016-17: which sectors attract investment, which are
persistently passed over, and how predictable the totals are.

## Findings

- **Services lead** with about 18% of all inflows, followed by computer software, construction development, and telecom.
- **Eight structurally under-invested sectors** by FDI-to-GDP ratio
  ([query](sql/under_invested.sql), [table](results/under_invested_sectors.csv)): defence industries, coir,
  mathematical and drawing instruments, coal production, dye-stuffs, photographic film and paper, industrial
  instruments, glue and gelatin. Each sat below the median sector in at least 94% of years.
- **For national totals, simple forecasts do not beat "same as last year".** One-step-ahead backtest on 12 years:

| Method | MAPE | Mean error (US$ million) | vs. naive |
|---|---|---|---|
| Naive (last year) | 30.5% | 7,140 | |
| Linear trend | 33.0% | 7,217 | 1% worse |
| Moving average + trend | 32.8% | 7,494 | 5% worse |
| 3-year moving average | 34.8% | 8,393 | 18% worse |

- **By sector, blending last year with the 3-year average beats naive by 6.8%.** Sector inflows swing a lot, so
  pulling toward the recent average helps. Each of 63 sectors is forecast one year ahead. The method was chosen on
  2008-12 and then scored once on 2013-16 (`results/sector_forecast_backtest.json`).

With only 17 annual points and swings as large as those around 2008, there is little for these models to learn.

## Contents

| Path | What it is |
|---|---|
| `src/analyze.py`, `sql/` | GDP benchmarking, forecast backtest, dashboard |
| `results/dashboard.html` | Interactive dashboard (download and open) |
| `results/bi_extract.csv` | Tidy extract for Tableau or Power BI |
| `Project_5- FDIA.pbix` | Power BI dashboard |
| `foreign_direct_investment_analysis.py`, `clean_FDI.csv` | Original 2024 analysis |
| `Research Article.pdf`, `Foreign Direct Investment Analytics.pptx` | Report and slides |

## Run it

```bash
pip install -r requirements.txt
python -m pytest
python -m src.analyze
```

GDP figures: World Bank, indicator NY.GDP.MKTP.CD. Fiscal years are matched to the calendar year they start in.
