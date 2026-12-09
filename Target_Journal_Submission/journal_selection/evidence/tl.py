"""Measure empirical submission->acceptance time per journal from article-history metadata.
Sources: PubMed (History: received/accepted) and Crossref (Springer-style assertions).
Usage: python tl.py out.json "Name|ISSN|pubmed|2025-01" ...
"""
import sys, json, time, statistics as st, re, datetime as dt
import xml.etree.ElementTree as ET
import requests

S = requests.Session()
EU = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
EXCL = {"Review", "Editorial", "Comment", "Letter", "Published Erratum", "Retraction of Publication",
        "Retracted Publication", "News", "Systematic Review", "Meta-Analysis", "Corrected and Republished Article",
        "Expression of Concern", "Introductory Journal Article", "Biography", "Interview"}

def get(url, params=None, tries=4):
    for i in range(tries):
        try:
            r = S.get(url, params=params, timeout=60)
            if r.status_code == 200:
                return r
            time.sleep(1.5 * (i + 1))
        except Exception:
            time.sleep(1.5 * (i + 1))
    return None

def post(url, data, tries=4):
    for i in range(tries):
        try:
            r = S.post(url, data=data, timeout=120)
            if r.status_code == 200:
                return r
            time.sleep(1.5 * (i + 1))
        except Exception:
            time.sleep(1.5 * (i + 1))
    return None

def ymd(el):
    try:
        return dt.date(int(el.findtext("Year")), int(el.findtext("Month")), int(el.findtext("Day")))
    except Exception:
        return None

def pubmed(issn, since, n=400):
    term = f'"{issn}"[ISSN] AND {since.replace("-", "/")}/01:2026/12/31[dp]'
    r = get(EU + "esearch.fcgi", {"db": "pubmed", "term": term, "retmax": n, "sort": "pub_date", "retmode": "json"})
    if r is None:
        return None, 0
    ids = r.json()["esearchresult"]["idlist"]
    total = int(r.json()["esearchresult"]["count"])
    rows = []
    for k in range(0, len(ids), 100):
        time.sleep(0.4)
        rr = post(EU + "efetch.fcgi", {"db": "pubmed", "id": ",".join(ids[k:k + 100]), "retmode": "xml"})
        if rr is None:
            continue
        root = ET.fromstring(rr.content)
        for art in root.findall(".//PubmedArticle"):
            pts = {p.text for p in art.findall(".//PublicationType")}
            if pts & EXCL:
                continue
            rec = acc = None
            for d in art.findall(".//PubmedData/History/PubMedPubDate"):
                s = d.get("PubStatus")
                if s == "received": rec = ymd(d)
                if s == "accepted": acc = ymd(d)
            if rec and acc and acc >= rec:
                rows.append((acc - rec).days)
    return rows, total

MON = {m: i for i, m in enumerate(["January","February","March","April","May","June","July","August","September",
                                    "October","November","December"], 1)}
def pdate(s):
    m = re.match(r"(\d{1,2}) (\w+) (\d{4})", s or "")
    if not m: return None
    try: return dt.date(int(m.group(3)), MON[m.group(2)], int(m.group(1)))
    except Exception: return None

def crossref(issn, since, n=300):
    rows, cursor, seen = [], "*", 0
    while seen < n:
        r = get(f"https://api.crossref.org/journals/{issn}/works",
                {"rows": 100, "cursor": cursor, "select": "DOI,assertion,type",
                 "filter": f"from-pub-date:{since},type:journal-article"})
        if r is None: break
        m = r.json()["message"]
        items = m["items"]
        if not items: break
        for it in items:
            seen += 1
            a = {x["name"]: x.get("value") for x in it.get("assertion", []) if "name" in x}
            rec, acc = pdate(a.get("received")), pdate(a.get("accepted"))
            if rec and acc and acc >= rec:
                rows.append((acc - rec).days)
        cursor = m.get("next-cursor")
        time.sleep(0.3)
    return rows, seen

def summarize(rows):
    if not rows: return {"n": 0}
    rows = sorted(rows)
    q = lambda p: rows[min(len(rows) - 1, int(p * len(rows)))]
    return {"n": len(rows), "median": st.median(rows), "mean": round(st.mean(rows), 1), "p25": q(.25), "p75": q(.75),
            "p90": q(.9), "share_le72": round(sum(x <= 72 for x in rows) / len(rows), 3)}

if __name__ == "__main__":
    out = sys.argv[1]
    res = {}
    for spec in sys.argv[2:]:
        name, issn, src, since = spec.split("|")
        rows, total = (pubmed if src == "pubmed" else crossref)(issn, since)
        res[name] = {"issn": issn, "source": src, "since": since, "records_scanned": total, **summarize(rows or [])}
        print(name, res[name], flush=True)
        json.dump(res, open(out, "w"), indent=1)
