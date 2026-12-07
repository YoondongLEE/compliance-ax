SELECT p.category,COUNT(*) AS total,SUM(r.state<>'PASS') AS flagged,
 ROUND(100.0*SUM(r.state<>'PASS')/COUNT(*),1) AS flagged_pct
FROM validation_results r JOIN product_requests p ON p.id=r.request
WHERE r.run=? GROUP BY p.category ORDER BY flagged_pct DESC,total DESC;
