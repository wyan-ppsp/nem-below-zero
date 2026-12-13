USE NemVicProject;
GO

-- Summarize price and demand by month
SELECT
    YEAR(IntervalStart) AS YearNumber,
    MONTH(IntervalStart) AS MonthNumber,
    COUNT(*) AS TotalIntervals,
    AVG(RRP) AS AveragePrice,
    MIN(RRP) AS MinimumPrice,
    MAX(RRP) AS MaximumPrice,
    AVG(TOTALDEMAND) AS AverageDemand,
    SUM(
        CASE WHEN RRP < 0 THEN 1 ELSE 0 END
    ) AS NegativeIntervals,
    CAST(
        100.0 * SUM(CASE WHEN RRP < 0 THEN 1 ELSE 0 END)
        / COUNT(*)
        AS DECIMAL(10,2)
    ) AS NegativePercent
FROM dbo.price_demand_clean
GROUP BY YEAR(IntervalStart), MONTH(IntervalStart)
ORDER BY YearNumber, MonthNumber;

-- Summarize price and demand by hour
SELECT
    DATEPART(HOUR, IntervalStart) AS HourOfDay,
    COUNT(*) AS TotalIntervals,
    AVG(RRP) AS AveragePrice,
    AVG(TOTALDEMAND) AS AverageDemand,
    SUM(
        CASE WHEN RRP < 0 THEN 1 ELSE 0 END
    ) AS NegativeIntervals,
    CAST(
        100.0 * SUM(CASE WHEN RRP < 0 THEN 1 ELSE 0 END)
        / COUNT(*)
        AS DECIMAL(10,2)
    ) AS NegativePercent
FROM dbo.price_demand_clean
GROUP BY DATEPART(HOUR, IntervalStart)
ORDER BY HourOfDay;

-- Compare weekdays and weekends
SET DATEFIRST 1;

SELECT
    CASE
        WHEN DATEPART(WEEKDAY, IntervalStart) IN (6, 7)
            THEN 'Weekend'
        ELSE 'Weekday'
    END AS DayType,
    COUNT(*) AS TotalIntervals,
    AVG(RRP) AS AveragePrice,
    AVG(TOTALDEMAND) AS AverageDemand,
    CAST(
        100.0 * SUM(CASE WHEN RRP < 0 THEN 1 ELSE 0 END)
        / COUNT(*)
        AS DECIMAL(10,2)
    ) AS NegativePercent
FROM dbo.price_demand_clean
GROUP BY
    CASE
        WHEN DATEPART(WEEKDAY, IntervalStart) IN (6, 7)
            THEN 'Weekend'
        ELSE 'Weekday'
    END
ORDER BY DayType;

-- Compare monthly mean and median prices
WITH MonthlyPrices AS (
    SELECT
        YEAR(IntervalStart) AS YearNumber,
    MONTH(IntervalStart) AS MonthNumber,
        RRP,
        PERCENTILE_CONT(0.5) WITHIN GROUP (
            ORDER BY RRP
        ) OVER (
            PARTITION BY YEAR(IntervalStart), MONTH(IntervalStart)
        ) AS MedianPrice
    FROM dbo.price_demand_clean
)
SELECT
    YearNumber,
    MonthNumber,
    AVG(RRP) AS AveragePrice,
    CAST(MAX(MedianPrice) AS DECIMAL(18,2)) AS MedianPrice
FROM MonthlyPrices
GROUP BY YearNumber, MonthNumber
ORDER BY YearNumber, MonthNumber;

-- Diagnose June prices using a threshold of AUD 1,000/MWh
SELECT
    COUNT(*) AS TotalIntervals,
    AVG(RRP) AS AveragePrice,
    SUM(
        CASE WHEN RRP > 1000 THEN 1 ELSE 0 END
    ) AS HighPriceIntervals,
    CAST(
        100.0 * SUM(CASE WHEN RRP > 1000 THEN 1 ELSE 0 END)
        / COUNT(*)
        AS DECIMAL(10,2)
    ) AS HighPricePercent,
    AVG(
        CASE WHEN RRP <= 1000 THEN RRP END
    ) AS AveragePriceAtOrBelow1000
FROM dbo.price_demand_clean
WHERE IntervalStart >= '20250601'
  AND IntervalStart < '20250701';