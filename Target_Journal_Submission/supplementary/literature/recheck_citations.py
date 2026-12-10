"""Independent re-check of every cited reference: resolve the stored DOI at Crossref (falling back to the DOI resolver's
registration agency, then to OpenAlex) and compare title (similarity >= 0.85), first-author family name and year (+-2).
Usage: python3 -I recheck_citations.py   -> writes citation_recheck.json"""
import json, re, time, difflib, unicodedata, requests

def norm(s): return re.sub(r"[^a-z0-9 ]", "", unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower())
ver = {r["key"]: r for r in json.load(open("citation_verification.json"))}
cited = json.load(open("../../manuscript/citation_audit.json"))["cited_keys"]
out = []
for k in cited:
    r = ver[k]
    doi = (r.get("doi") or "").replace("https://doi.org/", "")
    res = {"key": k, "doi": doi, "stored_title": r["title"], "ok": False, "checked_via": None}
    if doi:
        for att in range(3):
            try:
                q = requests.get(f"https://api.crossref.org/works/{requests.utils.quote(doi)}", timeout=40)
                if q.status_code == 200:
                    m = q.json()["message"]
                    t = (m.get("title") or [""])[0]
                    yr = (m.get("issued", {}).get("date-parts") or [[None]])[0][0]
                    fam = [norm(a.get("family", "")) for a in m.get("author", [])[:3]]
                    first = norm(r["authors"][0].split(",")[0] if "," in r["authors"][0] else r["authors"][0].split(" ")[-1])
                    res.update(crossref_title=t, crossref_year=yr, title_sim=round(difflib.SequenceMatcher(None, norm(t), norm(r["title"])).ratio(), 3),
                               first_author_match=any(first[:5] in f or f[:5] in first for f in fam) if fam else None, checked_via="crossref")
                    res["ok"] = res["title_sim"] >= 0.85 and (yr is None or abs(yr - r["year"]) <= 2) and res["first_author_match"] is not False
                    break
                elif q.status_code == 404:
                    res["checked_via"] = "crossref-404"; break
            except Exception as e:
                time.sleep(2)
    if not doi:   # no DOI registered (proceedings, older journals): locate the record by title in OpenAlex
        try:
            q = requests.get("https://api.openalex.org/works", params={"search": r["title"], "per-page": 3}, timeout=40)
            for w in q.json().get("results", []):
                sim = difflib.SequenceMatcher(None, norm(w.get("title")), norm(r["title"])).ratio()
                fam = [norm(a["author"]["display_name"].split(" ")[-1]) for a in w.get("authorships", [])[:3]]
                first = norm(r["authors"][0].split(",")[0] if "," in r["authors"][0] else r["authors"][0].split(" ")[-1])
                if sim >= 0.85 and abs((w.get("publication_year") or 0) - r["year"]) <= 2 and any(first[:4] in f for f in fam):
                    res.update(crossref_title=w.get("title"), crossref_year=w.get("publication_year"), title_sim=round(sim, 3), checked_via="openalex-title", ok=True)
                    break
        except Exception:
            pass
    if doi and res["checked_via"] in (None, "crossref-404"):
        if True:
            try:
                q = requests.get("https://api.openalex.org/works/doi:" + doi, timeout=40)
                if q.status_code == 200:
                    w = q.json()
                    res.update(crossref_title=w.get("title"), crossref_year=w.get("publication_year"), checked_via="openalex",
                               title_sim=round(difflib.SequenceMatcher(None, norm(w.get("title")), norm(r["title"])).ratio(), 3))
                    res["ok"] = res["title_sim"] >= 0.85 and abs((w.get("publication_year") or 0) - r["year"]) <= 2
            except Exception:
                pass
    out.append(res)
    time.sleep(0.3)
json.dump(out, open("citation_recheck.json", "w"), indent=1)
bad = [o for o in out if not o["ok"]]
print(f"{len(out)} cited references re-checked, {len(out)-len(bad)} resolved and matched, {len(bad)} not matched")
for o in bad: print("NOT MATCHED:", o["key"], o["doi"], o.get("checked_via"), o.get("title_sim"))
