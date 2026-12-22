"""Deterministic, fictional corpus with known reconciliation outcomes."""
from random import Random
from .documents import extract

def generate(contracts=500, invoices=12000, seed=42):
    if not 1<=contracts<=500 or not 1<=invoices<=100000:
        raise ValueError("Sample size out of bounds.")
    rng=Random(seed)
    docs={}; terms=[]; clauses=[]; lines=[]
    for i in range(contracts):
        cid=f"C-{i+1:04d}"; vendor=f"V-{i%24+1:02d}"; svc=f"ACCESS-{i:04d}"
        cents=rng.randrange(200,12500)
        pages=[f"Contract: {cid}; vendor={vendor}.\nPricing: service={svc}; unit=MONTH; rate={cents/100:.2f}; currency=USD; effective=2025-01-01 to 2025-12-31.\nBilling: Invoice monthly in arrears; itemize service and usage.",
               "Service commitment: 99.9% monthly availability; notify customer of planned maintenance.\nRenewal: Written notice 60 days prior to expiration."]
        docs[cid]=pages
        t,c=extract(pages); terms.extend(t); clauses.extend(c)
    for i in range(invoices):
        t=terms[i%contracts]; qty=rng.randint(1,15); unit_rate=t.cents; status="OK"
        vendor=t.vendor; service=t.service; currency=t.currency; unit=t.unit; billed_date="2025-10-15"
        if i%19==0: unit_rate+=max(1,t.cents//5); status="OVERBILL"
        elif i%37==0: unit_rate-=max(1,t.cents//10); status="UNDERBILL"
        elif i%61==0: billed_date="2026-01-01"; status="NO_MATCH"
        elif i%79==0: unit="HOUR"; status="NO_MATCH"
        if i%103==0 and lines:
            previous=dict(lines[-1]); previous.update(line_id=f"L-{i+1:07d}", expected_status="DUPLICATE"); lines.append(previous); continue
        lines.append(dict(line_id=f"L-{i+1:07d}",invoice_id=f"INV-{i+1:07d}",vendor=vendor,service=service,unit=unit,currency=currency,billed_date=billed_date,quantity=qty,billed_cents=qty*unit_rate,expected_status=status))
    return docs,terms,clauses,lines
