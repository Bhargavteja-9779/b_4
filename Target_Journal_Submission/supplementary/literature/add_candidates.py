"""Verify additional candidates (Crossref with back-off) and merge them into candidates.json / citation_verification.json.
Usage: python3 -I add_candidates.py new.json [--drop key1,key2]"""
import json, sys, time, difflib, re, unicodedata, requests
def norm(s): return re.sub(r"[^a-z0-9 ]", "", unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower())
new = json.load(open(sys.argv[1]))
drop = set(sys.argv[3].split(",")) if len(sys.argv) > 3 and sys.argv[2] == "--drop" else set()
ver = [r for r in json.load(open("citation_verification.json")) if r["key"] not in drop]
cand = [c for c in json.load(open("candidates.json")) if c["key"] not in drop]
for c in new:
    r = None
    for att in range(6):
        r = requests.get("https://api.crossref.org/works", params={"query.bibliographic": c["title"] + " " + c["author"], "rows": 5,
                         "select": "DOI,title,author,issued,container-title,volume,issue,page,type,publisher"}, timeout=60)
        if r.status_code == 200: break
        time.sleep(8 * (att + 1))
    ok = False
    for it in r.json()["message"]["items"]:
        t = (it.get("title") or [""])[0]; yr = (it.get("issued", {}).get("date-parts") or [[None]])[0][0]
        fams = [norm(a.get("family", "")) for a in it.get("author", [])[:3]]
        if difflib.SequenceMatcher(None, norm(t), norm(c["title"])).ratio() >= 0.85 and any(norm(c["author"])[:5] in f for f in fams) and yr and abs(yr - c["year"]) <= 1:
            ver.append({"key": c["key"], "candidate": c, "status": "VERIFIED", "source": "crossref", "doi": it["DOI"], "title": t, "year": yr,
                        "authors": [f'{a.get("family","")}, {a.get("given","")}' for a in it.get("author", [])],
                        "container": (it.get("container-title") or [""])[0], "volume": it.get("volume"), "issue": it.get("issue"),
                        "pages": it.get("page"), "type": it.get("type"), "publisher": it.get("publisher")})
            print("VERIFIED  ", c["key"], it["DOI"], (it.get("container-title") or [""])[0], yr); ok = True; break
    if not ok: print("UNVERIFIED", c["key"])
    cand = [x for x in cand if x["key"] != c["key"]] + [c]
    time.sleep(1)
json.dump(ver, open("citation_verification.json", "w"), indent=1)
json.dump(cand, open("candidates.json", "w"), indent=1)
