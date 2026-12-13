USE NemVicProject;
GO

-- Identify consecutive negative-price events
WITH NegativeIntervals AS (
    SELECT
        REGION,
        PERIODTYPE,
        IntervalStart,
        SETTLEMENTDATE AS IntervalEnd,
        RRP,
        LAG(IntervalStart) OVER (
            PARTITION BY REGION, PERIODTYPE
            ORDER BY IntervalStart
        ) AS PreviousNegativeStart
    FROM dbo.price_demand_clean
    WHERE RRP < 0
),
EventStarts AS (
    SELECT
        *,
        CASE
            WHEN PreviousNegativeStart IS NULL
                OR IntervalStart <>
                   DATEADD(MINUTE, 5, PreviousNegativeStart)
            THEN 1
            ELSE 0
        END AS IsNewEvent
    FROM NegativeIntervals
),
EventNumbers AS (
    SELECT
        *,
        SUM(IsNewEvent) OVER (
            PARTITION BY REGION, PERIODTYPE
            ORDER BY IntervalStart
            ROWS UNBOUNDED PRECEDING
        ) AS EventID
    FROM EventStarts
)
SELECT
    REGION,
    PERIODTYPE,
    EventID,
    MIN(IntervalStart) AS EventStart,
    MAX(IntervalEnd) AS EventEnd,
    COUNT(*) AS NegativeIntervals,
    COUNT(*) * 5 AS DurationMinutes,
    MIN(RRP) AS MinimumPrice,
    AVG(RRP) AS AveragePrice
FROM EventNumbers
GROUP BY REGION, PERIODTYPE, EventID
ORDER BY DurationMinutes DESC, EventStart;

-- Summarize all negative-price events
WITH NegativeIntervals AS (
    SELECT
        REGION,
        PERIODTYPE,
        IntervalStart,
        LAG(IntervalStart) OVER (
            PARTITION BY REGION, PERIODTYPE
            ORDER BY IntervalStart
        ) AS PreviousNegativeStart
    FROM dbo.price_demand_clean
    WHERE RRP < 0
),
EventStarts AS (
    SELECT
        *,
        CASE
            WHEN PreviousNegativeStart IS NULL
                OR IntervalStart <>
                   DATEADD(MINUTE, 5, PreviousNegativeStart)
            THEN 1
            ELSE 0
        END AS IsNewEvent
    FROM NegativeIntervals
),
EventNumbers AS (
    SELECT
        *,
        SUM(IsNewEvent) OVER (
            PARTITION BY REGION, PERIODTYPE
            ORDER BY IntervalStart
            ROWS UNBOUNDED PRECEDING
        ) AS EventID
    FROM EventStarts
),
EventSummary AS (
    SELECT
        REGION,
        PERIODTYPE,
        EventID,
        COUNT(*) AS IntervalCount,
        COUNT(*) * 5 AS DurationMinutes
    FROM EventNumbers
    GROUP BY REGION, PERIODTYPE, EventID
)
SELECT
    COUNT(*) AS TotalEvents,
    SUM(IntervalCount) AS TotalNegativeIntervals,
    CAST(
        SUM(DurationMinutes) / 60.0
        AS DECIMAL(12,2)
    ) AS TotalNegativeHours,
    CAST(
        AVG(CAST(DurationMinutes AS DECIMAL(12,2)))
        AS DECIMAL(12,2)
    ) AS AverageDurationMinutes,
    MIN(DurationMinutes) AS ShortestDurationMinutes,
    MAX(DurationMinutes) AS LongestDurationMinutes
FROM EventSummary;