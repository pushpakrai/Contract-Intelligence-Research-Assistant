WITH ranked AS (
 SELECT i.*, ROW_NUMBER() OVER (
  PARTITION BY invoice_id,vendor,service,unit,currency,billed_date,quantity,billed_cents
  ORDER BY line_id) AS duplicate_rank
 FROM invoices i
), matched AS (
 SELECT i.line_id, COUNT(t.contract_id) AS matches,
 CASE WHEN COUNT(t.contract_id)=1 THEN MIN(t.contract_id) END AS contract_id,
 CASE WHEN COUNT(t.contract_id)=1 THEN MIN(t.cents)*i.quantity END AS expected_cents,
 CASE WHEN COUNT(t.contract_id)=1 THEN MIN(t.page) END AS page,
 CASE WHEN COUNT(t.contract_id)=1 THEN MIN(t.quote) END AS quote
 FROM ranked i LEFT JOIN terms t ON i.vendor=t.vendor AND i.service=t.service
 AND i.unit=t.unit AND i.currency=t.currency
 AND i.billed_date BETWEEN t.valid_from AND t.valid_to
 GROUP BY i.line_id
), classified AS (
 SELECT i.*,m.matches,m.contract_id,m.expected_cents,m.page,m.quote,
 CASE WHEN i.duplicate_rank>1 THEN 'DUPLICATE'
 WHEN m.matches=0 THEN 'NO_MATCH' WHEN m.matches>1 THEN 'AMBIGUOUS'
 WHEN i.billed_cents>m.expected_cents THEN 'OVERBILL'
 WHEN i.billed_cents<m.expected_cents THEN 'UNDERBILL' ELSE 'OK' END AS status
 FROM ranked i JOIN matched m USING(line_id)
)
SELECT *,
 CASE WHEN status='OVERBILL' THEN billed_cents-expected_cents
 WHEN status='DUPLICATE' THEN billed_cents ELSE 0 END AS potential_cents
FROM classified ORDER BY line_id;
