import argparse,json
from pathlib import Path
from .synthetic import generate
from .audit import reconcile
from .documents import records
from .reports import csv_bytes,workbook
from .ingest import load_corpus
def main():
    p=argparse.ArgumentParser(); p.add_argument("--contracts",type=int,default=500); p.add_argument("--invoices",type=int,default=12000); p.add_argument("--out",default="artifacts"); p.add_argument("--contract-dir"); p.add_argument("--invoice-csv"); a=p.parse_args()
    if bool(a.contract_dir)!=bool(a.invoice_csv): p.error("Provide both --contract-dir and --invoice-csv.")
    docs,terms,clauses,lines=load_corpus(a.contract_dir,a.invoice_csv) if a.contract_dir else generate(a.contracts,a.invoices)
    rows,summary=reconcile(terms,lines)
    out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
    (out/"summary.json").write_text(json.dumps(summary,indent=2)); (out/"terms.csv").write_bytes(csv_bytes(records(terms))); (out/"invoice_lines.csv").write_bytes(csv_bytes(lines)); (out/"evidence.csv").write_bytes(csv_bytes([r for r in rows if r["status"]!="OK"])); (out/"evidence.xlsx").write_bytes(workbook([r for r in rows if r["status"]!="OK"],summary))
    print(json.dumps(summary,indent=2))
if __name__=="__main__": main()
