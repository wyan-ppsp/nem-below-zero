"""Recreate the four embedded Power BI tables from the local reporting exports."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def summarise(p):
    df = pd.read_csv(p / "pbi_intervals.csv").merge(
        pd.read_csv(p / "pbi_calendar.csv"), on="Date", validate="many_to_one"
    )
    # One shared key for the two slicers (e.g. 10 and 11 for January).
    df["Period"] = df.MonthNumber * 10 + (df.DayType == "Weekend").astype(int)
    df["N"] = 1
    df["Neg"] = df.IsNegative.astype(int)
    df["Valid"] = df.IsGenerationValid.astype(int)
    df["VN"] = df.Neg * df.Valid
    df["VP"] = df.RRP * df.Valid
    for k in [
        "Wind_MW",
        "Solar_MW",
        "WindPositiveEnergyProxyMWh",
        "WindSpotValueProxyAUD",
        "SolarPositiveEnergyProxyMWh",
        "SolarSpotValueProxyAUD",
    ]:
        df[k] = df[k].where(df.IsGenerationValid, 0)
    cal = df[["Period", "MonthName", "MonthNumber", "DayType"]].drop_duplicates()
    # Keep additive components so multi-month selections use weighted totals.
    h = (
        df.groupby(["Period", "Hour"])[
            [
                "N",
                "Neg",
                "Valid",
                "VN",
                "RRP",
                "TOTALDEMAND",
                "VP",
                "Wind_MW",
                "Solar_MW",
                "WindPositiveEnergyProxyMWh",
                "WindSpotValueProxyAUD",
                "SolarPositiveEnergyProxyMWh",
                "SolarSpotValueProxyAUD",
            ]
        ]
        .sum()
        .reset_index()
    )
    s = (
        df.groupby(["Period", "PriceState"])[
            ["SolarPositiveEnergyProxyMWh", "SolarSpotValueProxyAUD"]
        ]
        .sum()
        .reset_index()
        .merge(pd.read_csv(p / "pbi_price_states.csv"))
    )
    g = (
        df[df.Valid == 1]
        .groupby(
            [
                "Period",
                "DemandGroup",
                "WindSolarGroup",
                "DemandGroupOrder",
                "WindSolarGroupOrder",
            ]
        )[["VN", "Valid"]]
        .sum()
        .reset_index()
    )

    assert (
        len(df) == 105120
        and h.Valid.sum() == g.Valid.sum() == 103761
        and h.Neg.sum() == 25177
    )
    for a in [h, s, g]:
        for c in a.columns:
            if c not in [
                "Period",
                "Hour",
                "PriceState",
                "PriceStateOrder",
                "DemandGroup",
                "WindSolarGroup",
                "DemandGroupOrder",
                "WindSolarGroupOrder",
            ]:
                assert np.allclose(
                    a.groupby("Period")[c].sum(),
                    df.groupby("Period")[c].sum(),
                    rtol=1e-10,
                    atol=1e-6,
                ), c

    for col in ["DemandGroupOrder", "WindSolarGroupOrder"]:
        g[col] = g[col].astype(int)
    return {"DimDate": cal, "FactIntervals": h, "DimPriceState": s, "MarketGroups": g}


if __name__ == "__main__":
    folder = Path(__file__).resolve().parents[1] / "outputs" / "powerbi"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=folder)
    parser.add_argument("--output-dir", type=Path, default=folder / "summary")
    args = parser.parse_args()
    tables = summarise(args.input_dir)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, data in tables.items():
        data.to_csv(args.output_dir / (name + ".csv"), index=False)
        print(f"{name}: {len(data):,} rows")
