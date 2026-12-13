# Data sources and attribution

The Australian Energy Market Operator (AEMO) supplied the market data used in this analysis. Copyright in the underlying AEMO material remains with AEMO.

| Source | How it is used |
|---|---|
| VIC1 price and demand files, January to December 2025 | Five-minute regional prices (RRP) and demand (TOTALDEMAND) for price statistics, event boundaries and model evaluation |
| Public dispatch SCADA records | Unit output aggregated by fuel type. Five-minute energy estimates use MW times 5/60. These are approximate weights, not settlement measurements. |
| Registration and generation reference workbooks | Check unit identifiers and fuel classifications. A current registration snapshot cannot establish the full registration history for 2025. |
| Quarterly Energy Dynamics (QED) | Cross-check selected quarterly price frequencies and the scale of wind generation. For price comparisons, the published non-positive series includes zero. |

See the [data dictionary](DATA_DICTIONARY.md) for definitions and the [source audit](DATA_QUALITY.md) for workbook references and limits.

## AEMO links

- [Aggregated price and demand data](https://www.aemo.com.au/energy-systems/electricity/national-electricity-market-nem/data-nem/aggregated-data)
- [Generation and Load: public SCADA data](https://www.aemo.com.au/energy-systems/electricity/national-electricity-market-nem/data-nem/market-management-system-mms-data/generation-and-load)
- [AEMO Copyright Permissions](https://www.aemo.com.au/privacy-and-legal-notices/copyright-permissions)

## Reuse

AEMO grants general permission to use its publicly released material with accurate attribution to AEMO and identification of the material used. That permission excludes confidential documents and commissioned reports whose copyright belongs to others. The Generation and Load page describes the data as informational and not intended for commercial use. Check the source terms for your intended use. Third-party material is subject to its own terms.

The public Power BI snapshot contains aggregates derived from the 2025 data. The original five-minute files and the full-resolution report stay local. Data attribution does not grant a licence to the project code.
