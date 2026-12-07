WITH counts AS (
 SELECT i.code,COUNT(*) AS occurrences FROM validation_results r
 JOIN validation_issues i ON i.result=r.id WHERE r.run=? GROUP BY i.code
) SELECT *,DENSE_RANK() OVER(ORDER BY occurrences DESC) AS frequency_rank
FROM counts ORDER BY occurrences DESC,code LIMIT 5;
