# Journal verification log

Every statement about the target journal, the evidence file it comes from, how it was obtained, and its status.
Status: VERIFIED (read directly from an official or primary source), MEASURED (computed by the scripts in `evidence/`),
UNVERIFIED (could not be confirmed; flagged for the submitting author).

| # | Statement | Source file (in `evidence/`) | Status |
|---|---|---|---|
| 1 | Frontiers in Plant Science: JIF 5.9, CiteScore 10.8, JIF quartile Q1, CiteScore quartile Q1 (JCR 2025, released 2026) | `frontiers_impact_page_2026.txt`, `frontiers_jif.json`, `frontiers_plant_science_about.txt` ("Impact 5.9 Impact Factor 10.8 CiteScore") | VERIFIED on the publisher's page; the publisher reproduces Clarivate/Scopus values |
| 2 | JCR subject category and rank of the journal | - | UNVERIFIED (Clarivate portal not accessible) |
| 3 | ISSN 1664-462X; abbreviation Front. Plant Sci.; indexed in Web of Science, Scopus, DOAJ | `frontiers_plant_science_about.txt` | VERIFIED |
| 4 | Sections include Plant Breeding, Plant Bioinformatics, Functional and Applied Plant Genomics, Technical Advances in Plant Science | `frontiers_plant_science_about.txt` | VERIFIED |
| 5 | Original Research: <= 12,000 words, Abstract/Introduction/Materials and Methods/Results/Discussion, fee-bearing | `frontiers_plant_science_article_types.txt` | VERIFIED |
| 6 | Author-guideline requirements (line numbers, abstract rules, 5-8 keywords, figure and table rules, AI declaration) | `frontiers_author_guidelines.txt` | VERIFIED |
| 7 | Reference style for this journal (Harvard vs Vancouver) | guidelines say each journal uses one of the two; not stated per journal | UNVERIFIED - author-date used, confirm at submission |
| 8 | Median submission-to-acceptance 58 d (n = 327, 70% <= 72 d) | `tl.py`, `tl_batch1.json/.log` | MEASURED (PubMed history dates, research articles, 2025-01 onward) |
| 9 | Stratified: median 65 d, P25 45, P75 97, P90 144, 57% <= 72 d (n = 641) | `tl_strat.py`, `tl_strat.json/.log` | MEASURED |
| 10 | Comparator journals' timelines | `tl_batch1.json`, `tl_batch2.json` | MEASURED |
| 11 | APC amount | - | UNVERIFIED (not retrieved from the fee page) |
| 12 | Probability that this manuscript is accepted within 72 days | - | NOT KNOWABLE; the sample is conditional on acceptance, excludes rejected papers, and is not a service-level promise |

## Methodological notes on the timeline measurement

* Dates: PubMed `History` entries with status `received` and `accepted`; negative or missing intervals dropped; non-research
  publication types (reviews, editorials, letters, comments, errata, retractions, news, systematic reviews, meta-analyses) dropped.
* First-decision time was **not** used as a proxy for acceptance (explicitly avoided).
* Run 1 pulled the most recent records per ISSN; the stratified run re-sampled up to 40 records per calendar month to remove
  recency/ordering effects. The two medians differ (58 vs 65 d), which is itself a reminder of sampling uncertainty (per-month medians
  for Frontiers in Plant Science range from 42.5 to 98 d).
* Survivorship: only accepted and published papers are observed; recent months can be biased toward fast papers.
* Crossref assertions were used only for Springer-family journals; Elsevier journals expose no usable dates and were dropped.
