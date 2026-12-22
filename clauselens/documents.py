"""Strict, evidence-preserving extraction for the documented contract template."""
from dataclasses import dataclass, asdict
from datetime import date
from decimal import Decimal
import re

PRICE = re.compile(r"Pricing: service=([A-Z0-9_-]{1,32}); unit=([A-Z0-9_-]{1,16}); rate=([0-9]{1,7}\.[0-9]{2}); currency=([A-Z]{3}); effective=(\d{4}-\d{2}-\d{2}) to (\d{4}-\d{2}-\d{2})\.")
HEADER = re.compile(r"Contract: ([A-Z0-9_-]{1,40}); vendor=([A-Z0-9_-]{1,40})\.")
@dataclass(frozen=True)
class Term:
    contract_id: str
    vendor: str
    service: str
    unit: str
    cents: int
    currency: str
    valid_from: str
    valid_to: str
    page: int
    quote: str
@dataclass(frozen=True)
class Clause:
    contract_id: str
    page: int
    kind: str
    quote: str

def extract(pages: list[str]):
    """One contract per document. Unknown/ambiguous layouts fail closed."""
    if not pages or len(pages)>100 or sum(map(len,pages))>300_000:
        raise ValueError("Document must contain 1–100 text pages (300,000 characters max).")
    headers=[m for p in pages for l in p.splitlines() if (m:=HEADER.fullmatch(l.strip()))]
    if len(headers)!=1:
        raise ValueError("Expected exactly one contract/vendor header.")
    cid,vendor=headers[0].groups()
    terms=[]; clauses=[]
    for i,page in enumerate(pages,1):
        for line in page.splitlines():
            line=line.strip()
            if line.startswith("Pricing:"):
                m=PRICE.fullmatch(line)
                if not m: raise ValueError("Unsupported pricing format; normalize and review manually.")
                svc,unit,rate,cur,start,end=m.groups()
                if date.fromisoformat(start)>date.fromisoformat(end): raise ValueError("Invalid effective period.")
                terms.append(Term(cid,vendor,svc,unit,int(Decimal(rate)*100),cur,start,end,i,line))
                clauses.append(Clause(cid,i,"pricing",line))
            elif line.startswith(("Billing:","Service commitment:","Renewal:")):
                clauses.append(Clause(cid,i,line.split(":")[0].lower(),line))
    if not terms: raise ValueError("No supported pricing clauses found.")
    return terms,clauses

def read_document(name: str, data: bytes):
    if len(data)>5_000_000: raise ValueError("File exceeds 5 MB.")
    if name.lower().endswith(".txt"):
        return data.decode("utf-8").split("\f")
    if name.lower().endswith(".pdf"):
        from pypdf import PdfReader
        from io import BytesIO
        reader=PdfReader(BytesIO(data))
        if reader.is_encrypted or not 1<=len(reader.pages)<=100: raise ValueError("Encrypted or oversized PDF.")
        pages=[p.extract_text() or "" for p in reader.pages]
        if not any(p.strip() for p in pages): raise ValueError("Scanned PDF needs OCR before import.")
        return pages
    raise ValueError("Only UTF-8 TXT or text-based PDF supported.")

def records(items):
    return [asdict(item) for item in items]
