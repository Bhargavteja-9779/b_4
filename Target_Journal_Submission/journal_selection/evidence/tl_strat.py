"""Stratified (monthly windows) submission->acceptance timeline from PubMed history dates."""
import sys, json, time, statistics as st, datetime as dt
sys.path.insert(0, "/tmp/claude-0/s/394260117135/scratchpad")
import tl
from tl import get, post, EU, EXCL, ymd, summarize
import xml.etree.ElementTree as ET

def month_windows(start=(2025,1), end=(2026,11)):
    y, m = start
    while (y, m) <= end:
        yield y, m
        m += 1
        if m == 13: y, m = y+1, 1

def strat(issn, per=40):
    rows, per_month = [], {}
    for y, m in month_windows():
        term = f'"{issn}"[ISSN] AND {y}/{m:02d}/01:{y}/{m:02d}/28[edat]'
        r = get(EU+"esearch.fcgi", {"db":"pubmed","term":term,"retmax":per,"retmode":"json","sort":"relevance"})
        if r is None: continue
        ids = r.json()["esearchresult"]["idlist"]
        if not ids: continue
        time.sleep(0.4)
        rr = post(EU+"efetch.fcgi", {"db":"pubmed","id":",".join(ids),"retmode":"xml"})
        if rr is None: continue
        got = []
        for art in ET.fromstring(rr.content).findall(".//PubmedArticle"):
            if {p.text for p in art.findall(".//PublicationType")} & EXCL: continue
            rec = acc = None
            for d in art.findall(".//PubmedData/History/PubMedPubDate"):
                if d.get("PubStatus") == "received": rec = ymd(d)
                if d.get("PubStatus") == "accepted": acc = ymd(d)
            if rec and acc and acc >= rec: got.append((acc-rec).days)
        per_month[f"{y}-{m:02d}"] = (len(got), st.median(got) if got else None)
        rows += got
    return rows, per_month

out = {}
for spec in sys.argv[2:]:
    name, issn = spec.split("|")
    rows, pm = strat(issn)
    out[name] = {"issn": issn, **summarize(rows), "per_month_n_median": pm}
    print(name, {k: v for k, v in out[name].items() if k != "per_month_n_median"}, flush=True)
    json.dump(out, open(sys.argv[1], "w"), indent=1)
