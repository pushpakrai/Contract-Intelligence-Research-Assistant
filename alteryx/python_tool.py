"""Paste into Alteryx Designer Python tool after making repository importable."""
from ayx import Alteryx
import pandas as pd
from clauselens.documents import Term
from clauselens.audit import reconcile

terms=Alteryx.read("#1")
invoices=Alteryx.read("#2")
model=[Term(**{**r,"cents":int(r["cents"]),"page":int(r["page"])}) for r in terms.to_dict("records")]
records=invoices.to_dict("records")
for record in records:
    record["quantity"]=int(record["quantity"])
    record["billed_cents"]=int(record["billed_cents"])
    record.pop("expected_status",None)
rows,summary=reconcile(model,records)
Alteryx.write(pd.DataFrame(rows),1)
Alteryx.write(pd.DataFrame([{"metric":k,"value":str(v)} for k,v in summary.items()]),2)
