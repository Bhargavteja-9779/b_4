"""OpenAlex search helper used for the prior-art search (supplementary/literature).
Usage: python3 -I oa_search.py out.jsonl "query" [n] [from_year] ; prints year|cites|venue|title|doi and appends records (with abstract) to out.jsonl"""
import sys, json, requests
out, q = sys.argv[1], sys.argv[2]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 10
fy = sys.argv[4] if len(sys.argv) > 4 else "2010"
r = requests.get("https://api.openalex.org/works", params={
    "search": q, "per-page": n, "filter": f"from_publication_date:{fy}-01-01",
    "select": "id,doi,title,publication_year,cited_by_count,primary_location,type,authorships,abstract_inverted_index",
    "sort": "relevance_score:desc"}, timeout=60)
m = r.json()
print(f"### {q} | total hits: {m['meta']['count']}")
def abstract(ii):
    if not ii: return ""
    pos = {}
    for w, ps in ii.items():
        for p in ps: pos[p] = w
    return " ".join(pos[k] for k in sorted(pos))
with open(out, "a") as fh:
    for w in m["results"]:
        loc = (w.get("primary_location") or {}).get("source") or {}
        au = [a["author"]["display_name"] for a in w.get("authorships", [])[:4]]
        rec = {"query": q, "year": w["publication_year"], "cites": w["cited_by_count"], "venue": loc.get("display_name"),
               "title": w["title"], "doi": w.get("doi"), "type": w.get("type"), "authors": au, "abstract": abstract(w.get("abstract_inverted_index"))}
        fh.write(json.dumps(rec) + "\n")
        print(f"{rec['year']} | {rec['cites']:4d} | {(rec['venue'] or '-')[:34]:34s} | {rec['title'][:105]} | {rec['doi']}")
