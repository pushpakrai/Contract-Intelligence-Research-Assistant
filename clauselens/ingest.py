"""Private local ingestion for normalized contract documents and invoice CSVs."""
import csv
from pathlib import Path
from .audit import FIELDS
from .documents import read_document,extract

def load_corpus(directory, invoice_csv):
    directory=Path(directory); invoice_csv=Path(invoice_csv)
    paths=sorted(p for p in directory.iterdir() if p.is_file() and p.suffix.lower() in (".txt",".pdf"))
    if not 1<=len(paths)<=500: raise ValueError("Provide 1–500 supported contract documents.")
    docs={}; terms=[]; clauses=[]
    for path in paths:
        if path.stat().st_size>5_000_000: raise ValueError("Contract exceeds 5 MB.")
        pages=read_document(path.name,path.read_bytes()); t,c=extract(pages)
        cid=t[0].contract_id
        if cid in docs: raise ValueError("Duplicate contract ID; review documents before ingestion.")
        docs[cid]=pages; terms.extend(t); clauses.extend(c)
    if invoice_csv.stat().st_size>25_000_000: raise ValueError("Invoice CSV exceeds 25 MB.")
    lines=[]
    with invoice_csv.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if not reader.fieldnames or not set(FIELDS[:-1]).issubset(reader.fieldnames): raise ValueError("Invoice CSV is missing required columns.")
        for row in reader:
            if len(lines)>=100000: raise ValueError("Invoice CSV exceeds 100,000 lines.")
            record={k:row[k] for k in FIELDS[:-1]}
            record["quantity"]=int(record["quantity"]); record["billed_cents"]=int(record["billed_cents"])
            lines.append(record)
    return docs,terms,clauses,lines
