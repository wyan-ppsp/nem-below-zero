USE NemVicProject;
GO

-- Calculate demand thresholds and compare demand groups
WITH DemandThresholds AS (
    SELECT DISTINCT
        PERCENTILE_CONT(1.0 / 3) WITHIN GROUP (
            ORDER BY TOTALDEMAND
        ) OVER () AS LowerThreshold,
        PERCENTILE_CONT(2.0 / 3) WITHIN GROUP (
            ORDER BY TOTALDEMAND
        ) OVER () AS UpperThreshold
    FROM dbo.price_demand_clean
),
DemandGroups AS (
    SELECT
        p.RRP,
        p.TOTALDEMAND,
        t.LowerThreshold,
        t.UpperThreshold,
        CASE
            WHEN p.TOTALDEMAND <= t.LowerThreshold
                THEN 'Low'
            WHEN p.TOTALDEMAND <= t.UpperThreshold
                THEN 'Medium'
            ELSE 'High'
        END AS DemandGroup,
        CASE
            WHEN p.TOTALDEMAND <= t.LowerThreshold THEN 1
            WHEN p.TOTALDEMAND <= t.UpperThreshold THEN 2
            ELSE 3
        END AS GroupOrder
    FROM dbo.price_demand_clean AS p
    CROSS JOIN DemandThresholds AS t
)
SELECT
    DemandGroup,
    COUNT(*) AS TotalIntervals,
    CAST(MAX(LowerThreshold) AS DECIMAL(18,5))
        AS LowerThresholdMW,
    CAST(MAX(UpperThreshold) AS DECIMAL(18,5))
        AS UpperThresholdMW,
    MIN(TOTALDEMAND) AS MinimumDemandMW,
    MAX(TOTALDEMAND) AS MaximumDemandMW,
    AVG(TOTALDEMAND) AS AverageDemandMW,
    AVG(RRP) AS AveragePrice,
    SUM(CASE WHEN RRP < 0 THEN 1 ELSE 0 END)
        AS NegativeIntervals,
    CAST(
        100.0 * SUM(CASE WHEN RRP < 0 THEN 1 ELSE 0 END)
        / COUNT(*)
        AS DECIMAL(10,2)
    ) AS NegativePercent
FROM DemandGroups
GROUP BY DemandGroup, GroupOrder
ORDER BY GroupOrder;