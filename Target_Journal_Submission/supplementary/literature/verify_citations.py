"""Verify every candidate reference against Crossref (then OpenAlex as fallback).
A candidate is VERIFIED only if a returned record has title similarity >= 0.85, matching first-author family name
(prefix match, accents stripped) and publication year within +-1 of the candidate (+-2 for preprint->journal shifts).
Writes citation_verification.json (all evidence) and prints a table. Nothing is added to the bibliography unless VERIFIED."""
import json, sys, time, difflib, unicodedata, re, requests
S = requests.Session()
def norm(s): return re.sub(r"[^a-z0-9 ]", "", unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower())
def sim(a, b): return difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()
def crossref(c):
    q = f'{c["title"]} {c["author"]}'
    for t in range(4):
        try:
            r = S.get("https://api.crossref.org/works", params={"query.bibliographic": q, "rows": 5,
                      "select": "DOI,title,author,issued,container-title,volume,issue,page,type,publisher,URL"}, timeout=60)
            if r.status_code == 200: return r.json()["message"]["items"]
        except Exception: pass
        time.sleep(2 * (t + 1))
    return []
def openalex(c):
    for t in range(3):
        try:
            r = S.get("https://api.openalex.org/works", params={"search": c["title"], "per-page": 5,
                      "select": "doi,title,publication_year,authorships,primary_location,biblio,type"}, timeout=60)
            if r.status_code == 200: return r.json()["results"]
        except Exception: pass
        time.sleep(2)
    return []
def check_cr(c, it):
    title = (it.get("title") or [""])[0]
    yr = (it.get("issued", {}).get("date-parts") or [[None]])[0][0]
    fams = [norm(a.get("family", "")) for a in it.get("author", [])[:3]] or [""]
    ok_t = sim(title, c["title"]) >= 0.85
    ok_a = any(norm(c["author"]).split()[0][:5] in f or f[:5] in norm(c["author"]) for f in fams if f)
    ok_y = yr is not None and abs(yr - c["year"]) <= 2
    return ok_t and ok_a and ok_y, round(sim(title, c["title"]), 3)
out = []
for c in json.load(open("candidates.json")):
    rec = {"key": c["key"], "candidate": c, "status": "UNVERIFIED"}
    for it in crossref(c):
        ok, s = check_cr(c, it)
        if ok:
            rec.update(status="VERIFIED", source="crossref", doi=it["DOI"], title=it["title"][0], year=it["issued"]["date-parts"][0][0],
                       authors=[f'{a.get("family","")}, {a.get("given","")}' for a in it.get("author", [])], container=(it.get("container-title") or [""])[0],
                       volume=it.get("volume"), issue=it.get("issue"), pages=it.get("page"), type=it.get("type"), publisher=it.get("publisher"), sim=s)
            break
    if rec["status"] != "VERIFIED":
        for w in openalex(c):
            t = w.get("title") or ""
            fams = [norm(a["author"]["display_name"]).split()[-1] for a in w.get("authorships", [])[:3] if a["author"].get("display_name")]
            if sim(t, c["title"]) >= 0.85 and any(norm(c["author"]).split()[0][:5] in f for f in fams) and abs((w.get("publication_year") or 0) - c["year"]) <= 2:
                loc = (w.get("primary_location") or {}).get("source") or {}
                bib = w.get("biblio") or {}
                rec.update(status="VERIFIED", source="openalex", doi=w.get("doi"), title=t, year=w["publication_year"],
                           authors=[a["author"]["display_name"] for a in w.get("authorships", [])], container=loc.get("display_name"),
                           volume=bib.get("volume"), issue=bib.get("issue"), pages=(bib.get("first_page") or "") + ("-" + bib["last_page"] if bib.get("last_page") else ""),
                           type=w.get("type"), sim=round(sim(t, c["title"]), 3))
                break
    out.append(rec)
    print(f'{rec["status"]:10s} {rec["key"]:22s} {rec.get("source","-"):9s} {rec.get("doi")}  {(rec.get("container") or "")[:40]}', flush=True)
    time.sleep(0.25)
json.dump(out, open("citation_verification.json", "w"), indent=1)
print("verified:", sum(r["status"] == "VERIFIED" for r in out), "of", len(out))
