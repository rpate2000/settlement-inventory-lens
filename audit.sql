CREATE TABLE facts(instruction INTEGER NOT NULL, kind INTEGER NOT NULL, shares INTEGER NOT NULL, minute INTEGER NOT NULL, PRIMARY KEY(instruction,kind)) WITHOUT ROWID;
INSERT INTO facts
WITH RECURSIVE ids(n) AS (VALUES(0) UNION ALL SELECT n+1 FROM ids WHERE n<1499999),
kind(k) AS (VALUES(0),(1),(2),(3))
SELECT n,k,
 CASE k WHEN 0 THEN 750+(n*127+314159)%1401
 WHEN 1 THEN MIN(80+(n*73+314159)%521,750+(n*127+314159)%1401-(40+(n*113+314159)%461))
 WHEN 2 THEN 40+(n*113+314159)%461
 ELSE 620+(n*109+314159)%1301 END,
 CASE k WHEN 0 THEN 0 WHEN 1 THEN 60+(n*23+314159)%90
 WHEN 2 THEN 240+(n*37+314159)%241 ELSE 300 END
FROM ids CROSS JOIN kind;
CREATE TEMP VIEW ledger AS
SELECT instruction, instruction%4 AS market, (instruction/4)%3 AS asset,
 SUM(CASE WHEN kind=0 THEN shares ELSE 0 END) opening,
 SUM(CASE WHEN kind=1 THEN shares ELSE 0 END) reserved,
 SUM(CASE WHEN kind=2 THEN shares ELSE 0 END) loaned,
 MAX(CASE WHEN kind=2 THEN minute ELSE 0 END) recall,
 SUM(CASE WHEN kind=3 THEN shares ELSE 0 END) due
FROM facts GROUP BY instruction;
CREATE TEMP TABLE reconstructed AS SELECT * FROM ledger;
WITH cutoffs(cutoff) AS (VALUES(300),(360),(420))
SELECT market,asset,cutoff,COUNT(*) instructions,SUM(due) dueShares,
 SUM(CASE WHEN opening-reserved-loaned+CASE WHEN recall<=cutoff THEN loaned ELSE 0 END<due THEN 1 ELSE 0 END) shortInstructions,
 SUM(MAX(0,due-opening+reserved+loaned-CASE WHEN recall<=cutoff THEN loaned ELSE 0 END)) shortShares,
 SUM(CASE WHEN recall<=cutoff THEN loaned ELSE 0 END) returnedShares
FROM reconstructed CROSS JOIN cutoffs GROUP BY market,asset,cutoff ORDER BY market,asset,cutoff;
