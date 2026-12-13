/* Run first in SSMS after setting the CSV path below.
   A full rerun replaces validated annual rows instead of appending duplicates.
   Existing fact rows remain unchanged if staging or validation fails. */
IF DB_ID(N'NemVicProject') IS NULL
    CREATE DATABASE NemVicProject;
GO
USE NemVicProject;
GO
SET NOCOUNT ON;
SET XACT_ABORT ON;
IF OBJECT_ID(N'dbo.price_demand_clean', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.price_demand_clean (
        REGION VARCHAR(10) NOT NULL,
        SETTLEMENTDATE DATETIME2(0) NOT NULL,
        TOTALDEMAND DECIMAL(18,5) NOT NULL,
        RRP DECIMAL(18,5) NOT NULL,
        PERIODTYPE VARCHAR(20) NOT NULL,
        SourceFile VARCHAR(100) NOT NULL,
        IntervalStart DATETIME2(0) NOT NULL,
        CONSTRAINT PK_price_demand_clean PRIMARY KEY (REGION, PERIODTYPE, SETTLEMENTDATE)
    );
END;
IF NOT EXISTS (
    SELECT 1 FROM sys.key_constraints
    WHERE parent_object_id = OBJECT_ID(N'dbo.price_demand_clean') AND type = 'PK'
)
BEGIN
    IF EXISTS (
        SELECT 1 FROM dbo.price_demand_clean
        GROUP BY REGION, PERIODTYPE, SETTLEMENTDATE HAVING COUNT(*) > 1
    )
        THROW 50001, 'Review existing duplicate keys before adding the primary key.', 1;
    ALTER TABLE dbo.price_demand_clean ADD CONSTRAINT PK_price_demand_clean
        PRIMARY KEY (REGION, PERIODTYPE, SETTLEMENTDATE);
END;
DROP TABLE IF EXISTS #PriceDemandImport;
CREATE TABLE #PriceDemandImport (
    REGION VARCHAR(10) NOT NULL, SETTLEMENTDATE DATETIME2(0) NOT NULL,
    TOTALDEMAND DECIMAL(18,5) NOT NULL, RRP DECIMAL(18,5) NOT NULL,
    PERIODTYPE VARCHAR(20) NOT NULL, SourceFile VARCHAR(100) NOT NULL,
    IntervalStart DATETIME2(0) NOT NULL
);
BEGIN TRY
    BULK INSERT #PriceDemandImport
    FROM 'C:\path\to\vic_price_demand_2025_clean.csv'
    WITH (FORMAT='CSV', FIRSTROW=2, ROWTERMINATOR='0x0a',
          CODEPAGE='65001', KEEPNULLS, TABLOCK, MAXERRORS=1);
    DECLARE @ExpectedIntervals INT = DATEDIFF(MINUTE,'20250101','20260101') / 5;
    IF (SELECT COUNT(*) FROM #PriceDemandImport) <> @ExpectedIntervals
        THROW 50002, 'Staged count does not match the configured 2025 timeline.', 1;
    IF EXISTS (
        SELECT 1 FROM #PriceDemandImport
        WHERE REGION <> 'VIC1' OR RTRIM(PERIODTYPE) <> 'TRADE'
           OR IntervalStart < '20250101' OR IntervalStart >= '20260101'
           OR IntervalStart <> DATEADD(MINUTE,-5,SETTLEMENTDATE)
    )
        THROW 50003, 'Unexpected region, period type, dates or timestamp convention.', 1;
    IF EXISTS (
        SELECT 1 FROM #PriceDemandImport
        GROUP BY REGION, PERIODTYPE, SETTLEMENTDATE HAVING COUNT(*) > 1
    )
        THROW 50004, 'Duplicate keys in the staged CSV.', 1;
    IF EXISTS (
        SELECT 1 FROM (
            SELECT IntervalStart, LAG(IntervalStart) OVER (ORDER BY IntervalStart) AS PreviousStart
            FROM #PriceDemandImport
        ) AS gaps
        WHERE PreviousStart IS NOT NULL AND IntervalStart <> DATEADD(MINUTE,5,PreviousStart)
    )
        THROW 50005, 'Staged timeline has a non-five-minute gap.', 1;
    BEGIN TRANSACTION;
        DELETE FROM dbo.price_demand_clean;
        INSERT INTO dbo.price_demand_clean
            (REGION,SETTLEMENTDATE,TOTALDEMAND,RRP,PERIODTYPE,SourceFile,IntervalStart)
        SELECT REGION,SETTLEMENTDATE,TOTALDEMAND,RRP,RTRIM(PERIODTYPE),SourceFile,IntervalStart
        FROM #PriceDemandImport;
    COMMIT TRANSACTION;
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;

-- One copy of each quality check.
SELECT COUNT(*) AS TotalRows, COUNT(DISTINCT SourceFile) AS SourceFiles,
    MIN(IntervalStart) AS FirstInterval, MAX(IntervalStart) AS LastInterval,
    AVG(RRP) AS AveragePrice, AVG(TOTALDEMAND) AS AverageDemand,
    SUM(CASE WHEN RRP < 0 THEN 1 ELSE 0 END) AS NegativeIntervals,
    SUM(CASE WHEN RRP < 0 THEN 1 ELSE 0 END)*1.0/NULLIF(COUNT(*),0) AS NegativeShare
FROM dbo.price_demand_clean;
SELECT COUNT(*) AS DuplicateGroups FROM (
    SELECT REGION,PERIODTYPE,SETTLEMENTDATE FROM dbo.price_demand_clean
    GROUP BY REGION,PERIODTYPE,SETTLEMENTDATE HAVING COUNT(*) > 1
) AS duplicates;
WITH gaps AS (
    SELECT IntervalStart, LAG(IntervalStart) OVER (
        PARTITION BY REGION,PERIODTYPE ORDER BY IntervalStart
    ) AS PreviousStart FROM dbo.price_demand_clean
)
SELECT COUNT(*) AS NonFiveMinuteGaps FROM gaps
WHERE PreviousStart IS NOT NULL AND IntervalStart <> DATEADD(MINUTE,5,PreviousStart);
