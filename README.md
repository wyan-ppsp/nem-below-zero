# NEM Below Zero

**Negative Electricity Prices and the Market Value of Wind and Solar Generation**

Why can renewable generators receive much lower average spot prices than the market average? This study uses 2025 five-minute AEMO data for Victoria (VIC1) to examine negative-price exposure, wind and solar capture prices, and historical classification models. Analysis uses Python and SQL Server, with an Excel summary and an interactive Power BI report.

## Key findings

- **Negative prices were frequent and concentrated in long events.** Prices were below zero in **23.95%** of the year's 105,120 intervals, across **1,862 events**. In the event sample with at least 95% valid generation coverage, events lasting two hours or more accounted for **12% of events and 81% of negative-price time**.
- **Wind and solar captured different prices in the same market.** On matched intervals, the market averaged **AUD 78.12/MWh**. Wind captured **AUD 47.13/MWh** and utility-scale solar captured **AUD 26.45/MWh**. An estimated **45.60%** of utility-scale solar generation occurred during negative prices. Those intervals contributed **−AUD 10.36/MWh** to the annual solar capture price, using total annual solar generation in the analysis sample as the denominator.
- **Wind and solar output improved historical classification.** Adding observed output to demand and calendar features raised Q4 logistic regression ROC AUC from **0.8800 to 0.9379**.
- **Five-minute persistence ranked first in Q4.** The previous price sign achieved ROC AUC **0.9626**, ahead of logistic regression (**0.9379**) and random forest (**0.9322**). Both fitted models use actual demand and generation from the same interval, so these results do not establish advance forecast performance. See the [benchmark comparison](FINDINGS.md#q4-algorithm-and-benchmark-comparison).

**Next step.** Test how alternative price assumptions change wind and solar spot value, and whether a price-state model adds value at a longer forecast horizon using information available at issue time.

## Data and checks

Price-only statistics use all **105,120** intervals. Generation and model analyses use **103,761** intervals retained under the main coverage policy. Capture prices weight spot prices by generation estimated from SCADA. Solar generation weights use positive output, including positive output during negative prices. Negative solar readings were retained for the source audit, and their physical cause remains unresolved. Rooftop PV is outside the generation dataset.

The Python event and demand-group results were cross-checked against SQL Server exports. The project also audits unit-level SCADA readings and compares model results across expanding time windows.

See [FINDINGS.md](FINDINGS.md) for full results and [reconciliation](docs/RECONCILIATION.md) for validation evidence.

## Figures

- [Q4 negative-price classification](outputs/negative_price_model_evaluation.png)
- [Monthly wind and solar capture prices](outputs/renewable_capture_price_monthly.png)
- [Solar generation and value by price state](outputs/solar_price_states.png)
- [Demand and residual demand](outputs/residual_demand_comparison.png)

## Explore the project

| Start with | Contents |
|---|---|
| [FINDINGS.md](FINDINGS.md) | Results and their interpretation |
| [Power BI report](powerbi/NEM_Below_Zero.pbix) | Download and open in Power BI Desktop. Explore Market Overview and Renewable Value by month and by weekday or weekend. |
| [Excel summary](outputs/reporting/VIC_Energy_Summary_2025.xlsx) | Overview, Renewables, Models and MarketData, including four editable charts |
| [notebooks](notebooks/) | Executed analysis notebooks |
| [SQL scripts](sql_notebook/) | Import checks, market patterns, negative-price events and demand groups |
| [Methodology](docs/METHODOLOGY.md) | Analysis design and validation |
| [Data dictionary](docs/DATA_DICTIONARY.md) | Fields, units, time conventions and derived measures |
| [Data quality](docs/DATA_QUALITY.md) | Coverage rules, DUID evidence and generation audits |
| [Reconciliation](docs/RECONCILIATION.md) | Evidence and cross-checks |

Both pages matched the annual headline figures. Use the month and day-type slicers to compare all charts. Selections within individual charts have more limited effects. See [Power BI summary tables](docs/METHODOLOGY.md#power-bi-summary-tables) for details.

## Configuration and data

Keep both configuration files in the project root:

- `project_config.json` stores the year, region, interval length, directory names and quality policy.
- `project_config.py` reads those settings and resolves project-relative paths for notebooks and scripts.

Start Jupyter from the folder containing these files. Moving the project does not require editing each notebook.

To reproduce the analysis, place the AEMO source files in these directories:

| Local directory | Inputs |
|---|---|
| `data_raw/` | Twelve `PRICE_AND_DEMAND_2025??_VIC1.csv` files |
| `data_raw/generation_scada/` | Monthly generation SCADA archives |
| `data_raw/generation_info/` | Mapping, registration, generation-reference and QED workbooks used by the notebooks |

Set `VIC_DATA_ROOT` to use an existing raw-data directory. Set `VIC_PROJECT_ROOT` only if you launch a notebook outside the project tree.

The main policy is `all_categories`: it conservatively flags coverage problems across all mapped VIC generation categories. A separate `wind_solar` policy checks sensitivity to using only wind and solar coverage.

## Run the Python analysis

The [validation environment](docs/ENVIRONMENT.md) used Python 3.13.9. Install the required packages and launch Jupyter:

```shell
python -m pip install pandas numpy scikit-learn matplotlib openpyxl notebook nbclient nbformat
jupyter notebook
```

Run the notebooks from top to bottom in this order:

| Order | Notebook | Purpose |
|---|---|---|
| 1 | [01_data_quality_check.ipynb](notebooks/01_data_quality_check.ipynb) | Clean and validate annual price and demand data |
| 2 | [02_generation_full_year.ipynb](notebooks/02_generation_full_year.ipynb) | Check SCADA layouts, map units, aggregate generation and construct quality flags |
| 3 | [03_negative_price_model.ipynb](notebooks/03_negative_price_model.ipynb) | Q4 retrospective classification with logistic regression, random forest and simple benchmarks |
| 4 | [04_renewable_capture_price.ipynb](notebooks/04_renewable_capture_price.ipynb) | Capture prices and negative-output diagnostics |
| 5 | [05_model_time_validation.ipynb](notebooks/05_model_time_validation.ipynb) | Expanding-window evaluation and month-feature sensitivity |
| 6 | [06_negative_event_conditions.ipynb](notebooks/06_negative_event_conditions.ipynb) | Event duration, coverage sensitivity and same-hour comparisons |
| 7 | [07_generation_source_audit.ipynb](notebooks/07_generation_source_audit.ipynb) | DUID evidence, gap runs, quality-policy sensitivity and external checks |
| 8 | [08_solar_price_states.ipynb](notebooks/08_solar_price_states.ipynb) | Solar energy and value decomposition by price state |
| 9 | [09_residual_demand_comparison.ipynb](notebooks/09_residual_demand_comparison.ipynb) | Demand versus residual-demand proxy comparisons |

Run the notebooks first to generate the local CSV and JSON files. Keep the 12 monthly price and demand files available for `verify_price_outputs.py`.

Then verify the results and build the reporting tables:

```shell
python scripts/verify_price_outputs.py
python scripts/verify_findings.py
python scripts/prepare_reporting_data.py
python scripts/prepare_powerbi_summary.py
python scripts/verify_reporting_exports.py
```

The [reporting script](scripts/prepare_reporting_data.py) writes to `outputs/powerbi/`. The [summary script](scripts/prepare_powerbi_summary.py) recreates the four tables in `outputs/powerbi/summary/`. The published PBIX contains a fixed 2025 snapshot and opens independently of these files.

Open the supplied workbook directly in Excel. Rebuilding it with `scripts/build_excel_summary.mjs` requires the managed Artifact Tool dependency in addition to Node.js.

## Run the SQL analysis

Use SQL Server Management Studio with SQL Server. Run:

1. [01_import_and_checks.sql](sql_notebook/01_import_and_checks.sql): replace the example path in `BULK INSERT` with the SQL Server-accessible path to your `outputs/vic_price_demand_2025_clean.csv`, then run the whole script.
2. [02_market_patterns.sql](sql_notebook/02_market_patterns.sql): monthly, hourly and demand-pattern summaries.
3. [03_negative_price_events.sql](sql_notebook/03_negative_price_events.sql): continuous negative-price event analysis.
4. [04_demand_groups.sql](sql_notebook/04_demand_groups.sql): demand-tertile comparisons.

Script 01 stages and validates the import before replacing fact rows in a transaction. Run it twice against the intended project database to check that both runs retain **105,120 rows** without duplicates.

The SQL event and demand-group summaries matched the Python results. See [SQL reconciliation](docs/SQL_RECONCILIATION.md) for the checks and threshold precision.

To repeat the comparison, export SQL 03 and 04 as `outputs/sql_03_event_summary.csv` and `outputs/sql_04_demand_groups.csv`, then run `python scripts/verify_sql_exports.py`.

## What is included

- Main notebooks, supporting Python functions, SQL, configuration and essential method/evidence documents.
- Four figures and the Excel summary workbook, listed in [docs/public_outputs.json](docs/public_outputs.json). These are the only files published under outputs/.
- The compact Power BI report in `powerbi/`.

Raw data, generated CSV and JSON files under `outputs/`, and the full-resolution Power BI report stay local.

To build a code-and-summary ZIP after generating the required outputs:

```shell
python scripts/build_public_release.py --destination dist/NEM_Below_Zero_2025.zip
```

## Interpretation and limits

- **Retrospective classification:** model features are same-interval realised demand and generation. Reported scores do not demonstrate advance forecasting.
- **Association:** the analysis does not identify independent causal effects of wind, solar or demand on price.
- **Scope:** current results apply to VIC1 in 2025; other NEM regions are possible extensions. Storage modelling is outside this version's scope.
- **Demand and generation:** regional market demand is not all behind-the-meter consumption. Rooftop PV is absent from the generation series, and `TOTALDEMAND - Wind - Solar` is an analytical proxy, not a complete physical balance.
- **Energy and value:** SCADA MW multiplied by 5/60 is an energy approximation, not settlement metering. Capture values are spot-market proxies rather than realised project profit, PPA revenue or a full financial model.
- **Validation:** see [verification boundaries](docs/RECONCILIATION.md#verification-boundaries) and the [data-quality audit](docs/DATA_QUALITY.md) for completed checks and remaining gaps.

## Data sources

The analysis uses 2025 Victorian electricity market data from the Australian Energy Market Operator (AEMO), including regional prices, demand and unit-level generation records.

See [Data sources and attribution](docs/DATA_SOURCES.md) for dataset details and usage terms.
