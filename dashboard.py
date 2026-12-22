"""Original, dark contract intelligence workspace. Public hosting uses synthetic data."""
import os, time, threading, html
from collections import defaultdict
import pandas as pd
import streamlit as st
from clauselens.synthetic import generate
from clauselens.audit import reconcile
from clauselens.documents import extract, read_document, records
from clauselens.research import search, ai_extract, ai_research
from clauselens.reports import csv_bytes, workbook

st.set_page_config(page_title="ClauseLens | Contract intelligence", page_icon="◈",layout="wide",initial_sidebar_state="expanded")
st.markdown("""<style>
:root {color-scheme:dark}
.stApp {background:radial-gradient(ellipse at 86% 0%,#231c40 0%,transparent 40%),#0d111e;color:#eaf0ff}
[data-testid="stSidebar"] {background:#121728;border-right:1px solid #29334c}
[data-testid="stHeader"]{background:transparent}
.block-container{padding-top:2rem;max-width:1320px}
.brand{font-size:25px;font-weight:850;letter-spacing:-1px;margin:10px 0 2px}
.brand span{color:#9f8bff}
.small{font-size:11px;color:#a2aec8;letter-spacing:1.5px;text-transform:uppercase}
.hero{position:relative;overflow:hidden;border:1px solid #393454;border-radius:22px;padding:32px 35px;margin-bottom:20px;background:linear-gradient(120deg,#1b2240,#252045 72%,#171d34);box-shadow:0 12px 50px #0003}
.hero:after{content:"";position:absolute;width:220px;height:220px;right:-50px;top:-70px;border:1px solid #8173cc55;border-radius:50%;box-shadow:0 0 0 30px #8173cc12,0 0 0 60px #8173cc0d;pointer-events:none}
.hero h1{font-size:clamp(27px,3vw,45px);line-height:1.09;margin:13px 0 9px;letter-spacing:-1.7px;max-width:790px;padding:0}
.hero p{color:#b9c3db;max-width:730px;margin:0;font-size:15px}
.tag{display:inline-block;color:#c3b5ff;background:#8270e720;border:1px solid #8b78fb45;padding:5px 10px;border-radius:20px;font-size:11px;font-weight:650}
[data-testid="stMetric"]{background:linear-gradient(135deg,#171e31,#191b32);border:1px solid #303a55;border-radius:15px;padding:16px;transition:transform .2s,border-color .2s}
[data-testid="stMetric"]:hover{transform:translateY(-2px);border-color:#9480ff}
[data-testid="stMetricLabel"]{color:#a8b3cd}
[data-testid="stMetricValue"]{font-weight:750;letter-spacing:-1px;font-size:clamp(20px,2vw,31px)}
.stButton button,.stDownloadButton button{border-radius:10px;transition:all .2s;border:1px solid #514b75}
.stButton button:hover,.stDownloadButton button:hover{border-color:#a697ff;box-shadow:0 3px 20px #8a72fe22}
.evidence{background:#161d30;border-left:3px solid #a48eff;border-radius:10px;padding:13px 17px;margin:12px 0}
.evidence small{color:#b8a9ff;font-weight:650}
.evidence p{color:#e5e9f5;margin:6px 0}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
@media(max-width:650px){.hero{padding:23px}.block-container{padding-top:1rem}.hero h1{letter-spacing:-.8px}}
</style>""",unsafe_allow_html=True)

@st.cache_data(show_spinner=False,max_entries=2,ttl=3600)
def sample(n):
    docs,terms,clauses,lines=generate(500,n)
    rows,summary=reconcile(terms,lines)
    return docs,terms,clauses,lines,rows,summary

@st.cache_resource
def quota():
    return {"lock":threading.Lock(),"day":0,"calls":0}

@st.cache_data(show_spinner=False,max_entries=64,ttl=3600)
def model_call(provider,operation,args):
    state=quota()
    with state["lock"]:
        day=int(time.time()//86400)
        if day!=state["day"]: state.update(day=day,calls=0)
        if state["calls"]>=12: raise RuntimeError("Shared daily AI review limit reached. Offline review remains available.")
        state["calls"]+=1
    return ai_extract(provider,args) if operation=="extract" else ai_research(provider,args[0],args[1])

def money(c): return f"${c/100:,.2f}"
def evidence_card(contract,page,kind,quote):
    st.markdown(f'<div class="evidence"><small>{html.escape(str(contract))} · PAGE {int(page)} · {html.escape(str(kind).upper())}</small><p>{html.escape(str(quote))}</p></div>',unsafe_allow_html=True)
with st.sidebar:
    st.markdown('<div class="brand"><span>◈</span> ClauseLens</div><div class="small">Contract intelligence</div>',unsafe_allow_html=True)
    st.divider()
    view=st.radio("WORKSPACE",["Overview","Dispute evidence","Contract library","Research assistant","Data & integration"])
    st.divider()
    n=st.selectbox("Invoice benchmark",[12000,50000,100000],format_func=lambda x:f"{x:,} lines")
    provider=st.selectbox("Research provider",["Offline","Gemini","Claude"])
    available=provider=="Offline" or (provider=="Gemini" and bool(os.getenv("GEMINI_API_KEY"))) or (provider=="Claude" and bool(os.getenv("ANTHROPIC_API_KEY") and os.getenv("CLAUDE_MODEL")))
    st.caption("Local analysis ready" if provider=="Offline" else ("Provider configured · reviews on request" if available else "Provider not configured · offline available"))
    st.caption("Fictional data only • No real disputes submitted")
with st.spinner("Reconciling contract rates…"):
    docs,terms,clauses,lines,rows,summary=sample(n)
df=pd.DataFrame(rows)
flagged=df[df.status!="OK"]
st.markdown('<section class="hero"><span class="tag">AUDIT WORKSPACE · SYNTHETIC DATA</span><h1>Every charge, backed by a clause.</h1><p>Trace telecom invoice exceptions to effective contract terms, review supporting evidence, and prepare analyst-ready reports.</p></section>',unsafe_allow_html=True)
if view=="Overview":
    c=st.columns(4)
    c[0].metric("Contracts analyzed",f"{len(docs):,}")
    c[1].metric("Invoice lines",f"{summary['lines']:,}")
    c[2].metric("Review required",f"{summary['flagged']:,}")
    c[3].metric("Potential recovery",money(summary["potential_cents"]))
    st.caption(f"{summary['vendors']} fictional vendors · SQL audit {summary['elapsed_seconds']:.3f}s · Label agreement {summary['match_accuracy']:.1%}. Synthetic ground truth, not production accuracy.")
    a,b=st.columns([1,1])
    with a:
        st.subheader("Exceptions by category")
        st.bar_chart(flagged.groupby("status").size().rename("Invoice lines"),color="#a695ff")
    with b:
        st.subheader("Potential recovery by vendor")
        st.bar_chart(flagged.groupby("vendor").potential_cents.sum().div(100).nlargest(8).rename("USD"),color="#5ecbd6")
    st.subheader("Priority review queue")
    st.dataframe(flagged.sort_values("potential_cents",ascending=False)[["line_id","vendor","contract_id","status","potential_cents"]].head(20).assign(potential_usd=lambda f:f.pop("potential_cents")/100),hide_index=True,use_container_width=True)
elif view=="Dispute evidence":
    st.subheader("Investigate an exception")
    cats=st.multiselect("Finding",sorted(flagged.status.unique()),default=sorted(flagged.status.unique()))
    vs=st.selectbox("Vendor",["All"]+sorted(df.vendor.unique()))
    selected=flagged[flagged.status.isin(cats)]
    if vs!="All": selected=selected[selected.vendor==vs]
    st.caption(f"{len(selected):,} matching exceptions")
    st.dataframe(selected[["line_id","vendor","status","contract_id","billed_cents","expected_cents","potential_cents"]].head(1000),hide_index=True,use_container_width=True)
    if not selected.empty:
        line=st.selectbox("Evidence line",selected.line_id.head(1000).tolist())
        r=selected[selected.line_id==line].iloc[0]
        c=st.columns(3); c[0].metric("Billed",money(r.billed_cents)); c[1].metric("Expected","Unresolved" if pd.isna(r.expected_cents) else money(r.expected_cents)); c[2].metric("Potential",money(r.potential_cents))
        if pd.notna(r.quote): evidence_card(r.contract_id,r.page,"Pricing",r.quote)
        else: st.warning("No unique effective clause. Review manually; no rate-variance recovery is calculated.")
    st.download_button("Export filtered CSV",csv_bytes(selected.to_dict("records")),"clauselens-evidence.csv","text/csv")
    if st.button("Prepare Excel evidence"):
        with st.spinner("Preparing workbook…"):
            filtered_summary={"scope":"Filtered exceptions","invoice_benchmark":n,"selected_findings":", ".join(cats),"vendor_filter":vs,"evidence_rows":len(selected),"potential_cents":int(selected.potential_cents.sum())}
            st.session_state["xlsx"]=workbook(selected.to_dict("records"),filtered_summary)
            st.session_state["xlsx_filter"]=(n,tuple(cats),vs)
    if st.session_state.get("xlsx_filter")== (n,tuple(cats),vs):
        st.download_button("Download Excel evidence",st.session_state["xlsx"],"clauselens-evidence.xlsx","application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
elif view=="Contract library":
    st.subheader("Source contracts")
    cid=st.selectbox("Contract ID",list(docs))
    pages=docs[cid]
    for i,page in enumerate(pages,1):
        with st.expander(f"Document page {i}",expanded=i==1): st.code(page,language=None)
    for clause in [c for c in clauses if c.contract_id==cid]: evidence_card(cid,clause.page,clause.kind,clause.quote)
    st.download_button("Export extracted pricing terms",csv_bytes(records(terms)),"contract-terms.csv","text/csv")
    if provider!="Offline":
        st.caption("Sends only this selected fictional contract to the chosen AI provider. Verified quotes are candidates, not approved pricing.")
        if st.button("Extract clauses using "+provider,disabled=not available):
            try:
                with st.spinner("Extracting and validating verbatim evidence…"): result=model_call(provider,"extract",pages)
                st.session_state["extraction"]=(cid,provider,result)
            except (ValueError,RuntimeError) as exc: st.error(str(exc))
        saved=st.session_state.get("extraction")
        if saved and saved[:2]==(cid,provider):
            st.success(f"{len(saved[2])} source-verified candidate clauses")
            for item in saved[2]: evidence_card(cid,item["page"],item["kind"],item["quote"])
elif view=="Research assistant":
    st.subheader("Ask your contract library")
    cid=st.selectbox("Scope",["All contracts"]+list(docs))
    question=st.text_input("Question",placeholder="What are the billing terms for C-0001?",max_chars=500)
    pool=clauses if cid=="All contracts" else [c for c in clauses if c.contract_id==cid]
    if question:
        found=search(pool,question)
        st.markdown("**Source evidence**")
        if not found: st.info("No matching evidence. Try a contract ID, pricing, billing, service commitment or renewal.")
        for c in found: evidence_card(c.contract_id,c.page,c.kind,c.quote)
        if provider!="Offline" and found:
            st.caption("AI selects relevant citations from these fictional excerpts. No unsourced answer is generated.")
            if st.button("Research with "+provider,disabled=not available):
                try:
                    with st.spinner("Checking source citations…"):
                        result=model_call(provider,"research",(question,found)); st.session_state["research"]=(cid,question,provider,result)
                except (ValueError,RuntimeError) as exc: st.error(str(exc))
            saved=st.session_state.get("research")
            if saved and saved[:3]==(cid,question,provider):
                st.success(f"{len(saved[3])} citations selected by {provider}")
                for item in saved[3]: evidence_card(item["contract"],item["page"],"AI-selected evidence",item["quote"])
else:
    st.subheader("Data & integration")
    st.markdown("**Alteryx-ready exports** — load these two CSV files into the provided Python tool adapter.")
    c=st.columns(2)
    c[0].download_button("Contract terms CSV",csv_bytes(records(terms)),"terms.csv","text/csv")
    c[1].download_button("Invoice lines CSV",csv_bytes(lines),"invoice-lines.csv","text/csv")
    st.info("Alteryx Designer is not required for this dashboard. The adapter is included in GitHub; Designer execution has not been verified.")
    if os.getenv("ALLOW_LOCAL_UPLOADS")=="1":
        st.subheader("Local contract review")
        uploaded=st.file_uploader("Normalized TXT or text PDF",type=["txt","pdf"])
        if uploaded:
            try:
                pages=read_document(uploaded.name,uploaded.getvalue()); t,c=extract(pages)
                st.dataframe(pd.DataFrame(records(t)),hide_index=True)
                for item in c: evidence_card(item.contract_id,item.page,item.kind,item.quote)
            except Exception: st.error("Document could not be parsed. Check the supported format and size.")
    else: st.caption("Public demo is restricted to fictional data. Enable local uploads only in a private environment.")
st.divider()
st.caption("ClauseLens AI · Evidence-first finance workflows · No automatic recovery claims or real dispute submissions.")
