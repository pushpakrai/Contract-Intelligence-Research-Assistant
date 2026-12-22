"""Auditable SQLite reconciliation; balances exclusively as integer cents."""
import sqlite3
from collections import Counter
from datetime import date
from pathlib import Path
from time import perf_counter
from .documents import Term

SQL=Path(__file__).resolve().parents[1]/"sql"/"reconcile.sql"
FIELDS=("line_id","invoice_id","vendor","service","unit","currency","billed_date","quantity","billed_cents","expected_status")
def reconcile(terms, lines):
    if not 1<=len(lines)<=100000 or not 1<=len(terms)<=10000: raise ValueError("Unsupported dataset size.")
    if len({r["line_id"] for r in lines})!=len(lines): raise ValueError("Invoice line IDs must be unique.")
    for r in lines:
        for k in FIELDS[:7]:
            if not isinstance(r[k],str) or not 1<=len(r[k])<=100: raise ValueError(f"Invalid {k}")
        if date.fromisoformat(r["billed_date"]).isoformat()!=r["billed_date"]: raise ValueError("Use ISO date format.")
        if type(r["quantity"]) is not int or not 1<=r["quantity"]<=1_000_000 or type(r["billed_cents"]) is not int or not 0<=r["billed_cents"]<=10**12: raise ValueError("Invalid invoice amount or quantity.")
    if {r["currency"] for r in lines}!={"USD"}: raise ValueError("This version audits USD only; separate currency conversion is required.")
    start=perf_counter()
    with sqlite3.connect(":memory:") as db:
        db.row_factory=sqlite3.Row
        db.executescript("""CREATE TABLE terms(contract_id TEXT,vendor TEXT,service TEXT,unit TEXT,cents INTEGER,currency TEXT,valid_from TEXT,valid_to TEXT,page INTEGER,quote TEXT);
        CREATE TABLE invoices(line_id TEXT PRIMARY KEY,invoice_id TEXT,vendor TEXT,service TEXT,unit TEXT,currency TEXT,billed_date TEXT,quantity INTEGER,billed_cents INTEGER,expected_status TEXT);
        CREATE INDEX term_lookup ON terms(vendor,service,unit,currency,valid_from,valid_to);""")
        db.executemany("INSERT INTO terms VALUES (?,?,?,?,?,?,?,?,?,?)",[(t.contract_id,t.vendor,t.service,t.unit,t.cents,t.currency,t.valid_from,t.valid_to,t.page,t.quote) for t in terms])
        db.executemany("INSERT INTO invoices VALUES (?,?,?,?,?,?,?,?,?,?)", [tuple(r.get(k) for k in FIELDS) for r in lines])
        rows=[dict(r) for r in db.execute(SQL.read_text())]
    counts=Counter(r["status"] for r in rows)
    spend=sum(r["billed_cents"] for r in rows); potential=sum(r["potential_cents"] for r in rows)
    labels=[r for r in rows if r["expected_status"] is not None]
    result={"lines":len(rows),"vendors":len({r["vendor"] for r in rows}),"spend_cents":spend,"potential_cents":potential,"flagged":len(rows)-counts["OK"],"statuses":dict(counts),"elapsed_seconds":round(perf_counter()-start,4),"match_accuracy":sum(r["status"]==r["expected_status"] for r in labels)/len(labels) if labels else None}
    return rows,result
