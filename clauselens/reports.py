"""CSV evidence exports; neutralize spreadsheet formula injection."""
import csv
from io import StringIO,BytesIO
from openpyxl import Workbook

def safe(value):
    return "'"+value if isinstance(value,str) and value.lstrip().startswith(("=","+","-","@","\t","\r")) else value

def csv_bytes(rows):
    if not rows: return b""
    f=StringIO(); writer=csv.DictWriter(f,fieldnames=list(rows[0])); writer.writeheader()
    writer.writerows({k:safe(v) for k,v in r.items()} for r in rows)
    return f.getvalue().encode("utf-8")

def workbook(rows,summary):
    wb=Workbook(write_only=True); overview=wb.create_sheet("Audit summary"); overview.append(["Metric","Value"])
    for k,v in summary.items(): overview.append([k,str(v) if isinstance(v,dict) else v])
    sheet=wb.create_sheet("Evidence")
    if rows:
        sheet.append(list(rows[0])); 
        for r in rows: sheet.append([safe(v) for v in r.values()])
    f=BytesIO(); wb.save(f); return f.getvalue()
