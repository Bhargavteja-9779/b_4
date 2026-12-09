"""Replace preprint/report matches by the published versions, pinned by DOI and re-verified against Crossref.
Also adds entries found later in the prior-art search."""
import json, requests, time
PINS = {  # key: (DOI of the published version, candidate first-author family name)
    "ding2023": "10.1038/s41586-023-06079-4",
    "gneiting2007": "10.1198/016214506000001437",
    "hou2024": "10.1038/s41588-024-01792-w",
    "xu2025predinterval": "10.1038/s41588-025-02360-6",
}
ver = {r["key"]: r for r in json.load(open("citation_verification.json"))}
ver.pop("hou2025", None)   # superseded by the published Nature Genetics version (hou2024)
for key, doi in PINS.items():
    for attempt in range(6):
        r = requests.get("https://api.crossref.org/works/" + doi, timeout=60)
        if r.status_code == 200:
            break
        time.sleep(10 * (attempt + 1))
    assert r.status_code == 200, (key, r.status_code)
    m = r.json()["message"]
    ver[key] = {"key": key, "status": "VERIFIED", "source": "crossref (DOI-pinned)", "doi": m["DOI"], "title": m["title"][0],
                "year": m["issued"]["date-parts"][0][0],
                "authors": [f'{a.get("family","")}, {a.get("given","")}' for a in m.get("author", [])],
                "container": (m.get("container-title") or [""])[0], "volume": m.get("volume"), "issue": m.get("issue"),
                "pages": m.get("page") or m.get("article-number"), "type": m.get("type"), "publisher": m.get("publisher")}
    print(key, ver[key]["year"], ver[key]["container"], ver[key]["volume"], ver[key]["pages"], ver[key]["authors"][:2], ver[key]["title"][:80])
    time.sleep(0.3)
json.dump(list(ver.values()), open("citation_verification.json", "w"), indent=1)
print("entries:", len(ver))
