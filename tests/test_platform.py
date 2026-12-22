import json
from dataclasses import replace
from io import BytesIO
import pytest
from openpyxl import load_workbook
from clauselens.audit import reconcile
from clauselens.synthetic import generate
from clauselens.documents import extract,read_document
from clauselens.research import search,ai_extract,ai_research
from clauselens.reports import csv_bytes,workbook

def test_labeled_corpus():
    docs,terms,clauses,lines=generate(500,12000)
    rows,summary=reconcile(terms,lines)
    assert len(docs)==500 and len(terms)==500 and len(clauses)==2000
    assert summary["match_accuracy"]==1 and summary["vendors"]==24
    assert summary["flagged"]==1363 and summary["potential_cents"]>0

def test_ambiguous_contract_no_recovery():
    _,terms,_,lines=generate(1,1)
    rows,_=reconcile([terms[0],replace(terms[0],contract_id="C-OTHER")],lines)
    assert rows[0]["status"]=="AMBIGUOUS" and rows[0]["potential_cents"]==0 and rows[0]["quote"] is None

def test_duplicate_no_double_recovery():
    _,terms,_,lines=generate(1,1)
    duplicate={**lines[0],"line_id":"L-0000002"}
    rows,_=reconcile(terms,[lines[0],duplicate])
    assert rows[1]["status"]=="DUPLICATE" and rows[1]["potential_cents"]==duplicate["billed_cents"]
    assert sum(r["potential_cents"] for r in rows)==rows[0]["potential_cents"]+duplicate["billed_cents"]

def test_bad_currency_and_duplicate_line_id():
    _,terms,_,lines=generate(1,1)
    with pytest.raises(ValueError): reconcile(terms,[lines[0],lines[0]])
    with pytest.raises(ValueError): reconcile(terms,[{**lines[0],"currency":"EUR"}])

def test_extraction_quotes_and_invalid_dates():
    docs,terms,_,_=generate(2,3)
    pages=docs["C-0001"]; t,c=extract(pages)
    assert t[0].quote in pages[0] and c[-1].quote in pages[1]
    assert read_document("x.txt",("\f".join(pages)).encode())==pages
    with pytest.raises(ValueError): extract([pages[0].replace("2025-12-31","2024-12-31")])
    with pytest.raises(ValueError): extract(["unknown contract"])

def test_search_scope_and_no_hallucination():
    _,_,clauses,_=generate(4,20)
    assert [(c.contract_id,c.kind) for c in search(clauses,"What are the billing terms for C-0002?")]==[("C-0002","billing")]
    assert search(clauses,"C-9999 billing")==[]
    assert len(search(clauses,"C-0002"))==4
    assert search(clauses,"xyznonexistent")==[]

class Response:
    ok=True
    def __init__(self,data,provider): self.data=data; self.provider=provider
    def json(self):
        raw=json.dumps(self.data)
        return {"candidates":[{"finishReason":"STOP","content":{"parts":[{"text":raw}]}}]} if self.provider=="Gemini" else {"stop_reason":"end_turn","content":[{"type":"text","text":raw}]}

@pytest.mark.parametrize("provider",["Gemini","Claude"])
def test_provider_evidence_validation(monkeypatch,provider):
    monkeypatch.setenv("GEMINI_API_KEY","test-only"); monkeypatch.setenv("ANTHROPIC_API_KEY","test-only"); monkeypatch.setenv("CLAUDE_MODEL","claude-test")
    docs,_,clauses,_=generate(1,1); pages=docs["C-0001"]; quote=clauses[0].quote
    def post(url,**kwargs):
        assert "test-only" not in url
        assert kwargs["allow_redirects"] is False
        assert kwargs["headers"]["x-goog-api-key" if provider=="Gemini" else "x-api-key"]=="test-only"
        return Response({"clauses":[{"page":1,"kind":"pricing","quote":quote},{"page":2,"kind":"pricing","quote":quote},{"page":1,"kind":"billing","quote":"hallucination"}]},provider)
    assert ai_extract(provider,pages,post)==[{"page":1,"kind":"pricing","quote":quote}]
    out=ai_research(provider,"pricing",clauses,lambda *a,**k:Response({"ids":[1,999,1,"2"]},provider))
    assert len(out)==1 and out[0]["quote"]==quote

def test_exports_protect_cells():
    data=[{"quote":"=1+1","amount":123}]
    assert b"'=1+1" in csv_bytes(data)
    sheet=load_workbook(BytesIO(workbook(data,{"count":1})))["Evidence"]
    assert sheet["A2"].data_type!="f" and sheet["B2"].value==123

def test_dashboard_routes():
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_file("../dashboard.py",default_timeout=30).run()
    assert not app.exception
    for route in ["Dispute evidence","Contract library","Research assistant","Data & integration"]:
        app.radio[0].set_value(route).run()
        assert not app.exception,route

def test_local_ingestion(tmp_path):
    from clauselens.ingest import load_corpus
    docs,_,_,lines=generate(2,5)
    folder=tmp_path/"contracts"; folder.mkdir()
    for cid,pages in docs.items(): (folder/(cid+".txt")).write_text("\f".join(pages))
    invoices=tmp_path/"invoice.csv"; invoices.write_bytes(csv_bytes(lines))
    _,terms,_,loaded=load_corpus(folder,invoices)
    _,summary=reconcile(terms,loaded)
    assert summary["match_accuracy"] is None and summary["lines"]==5
