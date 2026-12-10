# Final audit (consistency, reproducibility, citations, deviations, decision)

Date of audit: 2026-12-10. Performed by the research agent on the package in this repository; not an independent human audit.

## 1. Consistency audit

| Check | Method | Result |
|---|---|---|
| Every number in the manuscript comes from a result file | The builder resolves 214 placeholders (`manuscript/number_audit.json`) from `results/metrics.json`, `results/statistics.json`, `results/audit/leakage_audit.json`, `results/development/*.json`, `code/config/default.yaml` and `tables/*.csv`; it aborts on unresolved or malformed placeholders and on "nan". A scan of the source for literal numbers found only design parameters (thresholds, fold counts, hyper-parameters) and one unsupported range, which was removed. | PASS |
| Abstract ↔ Results ↔ Discussion ↔ Conclusions ↔ cover letter agree | All quote the same placeholders; the cover letter reads the same tables; `claim_evidence_map.md` pairs 12 headline claims with their source values. | PASS |
| Terminology | RM-CP is "relatedness-matched conformal prediction, scaled by relatedness" (Introduction), "RM-CP (relatedness-scaled)" in tables/figures; group cross-conformal (key `grp`) is the recommended procedure in all documents, including Figure 1 and the README. | PASS (one stale "proposed procedure" in the limitations corrected) |
| Figure/table cross-references | Builder checks that every "Figure N"/"Table N" is defined and every defined item is cited (10 figures, 2 tables); the supplement was inspected by hand (Tables S1–S14, Figures S1–S4 in the order cited). | PASS |
| Section numbering | Discussion 4.1–4.4, Limitations 4.5, Conclusions 5. | PASS (a duplicate "4.4" was renumbered) |
| Journal formatting | `REVIEW/docx_check.json`: Word file re-opened; line numbering and page-number field present; A4; Times New Roman; abstract 316 words; 8 keywords; required back matter present; 10 figure and 2 table captions; PDF converted (23 pages). | PASS |

## 2. Reproducibility audit

| Item | Evidence |
|---|---|
| Unit tests | `python -m pytest -q tests`: 18 passed (conformal quantile and coverage under exchangeability, normalised/Mondrian intervals, fold construction, leakage checks, REML/PEV, statistics helpers). |
| Quick mode from scratch | `python run_all.py --mode quick` run from an empty `results/quick` folder: all seven stages completed in 10.1 min without error (main 5.8 min, robustness 1.2 min, generalisation 0.2 min, analysis included); outputs: `results/quick/{metrics.json, statistics.json, tables/, figures/}`; log `results/quick_run.log`. |
| Full run | `run_all.py --mode full --stages main,robustness,generalization`: 324 result units, 1,978,260 per-line records; main 45.7 min (final segment), robustness 84.2 min, generalisation 8.8 min on 4 CPU cores; resumed after four interruptions (the first deliberate, three container restarts); only the unit in progress was recomputed each time. Analysis stage (`scripts/analyze.py full`) was re-run several times after text-driven additions; it regenerates all tables, figures, `metrics.json` and `statistics.json` in a few minutes. |
| Determinism | Seeds are predefined in the configuration (0–4; 100–101 for development) and fold assignment is derived from a keyed hash of dataset, protocol, seed and fold count; LightGBM/MLP threads may cause floating-point differences at the 1e-6 level, which were not investigated. |
| Data | Public sources, SHA-256 manifest (`code/data/raw/MANIFEST.json`, raw files not committed); label-free audit re-run in this session (`results/audit/leakage_audit.json`; SoyNAM source now reads 2011–2013). |
| Environment | `results/environment.json` (hardware, packages); `code/requirements.txt`, `code/environment.yml`. |
| Repository size | `.git` is about 215 MB because the per-line parquet units (≈100 MB) are committed; the authors may prefer to deposit them in an archive with a DOI. |

## 3. Citation audit

54 cited keys, all with status VERIFIED in `supplementary/literature/citation_verification.json`; every key was re-resolved independently in this session (`supplementary/literature/citation_recheck.json`, script `recheck_citations.py`): Crossref by DOI for 50 references, OpenAlex title search for the four without a DOI (Demšar 2006, Holm 1979, Ke et al. 2017, Boström and Johansson 2020); 54/54 matched on title (similarity ≥ 0.85), first author and year. One reference (Bhattacharyya and Barber, Electron. J. Stat. 2026) was added in review round 7 and verified through OpenAlex. No reference was supplied from memory without a registry match. Descriptions of what the cited studies did or found (for example Kumar et al. 2026 and the human polygenic-score conformal studies) rely on the titles, abstracts and metadata retrieved during the literature search, not on full texts; the authors should check these statements against the full papers before submission.

## 4. Deviations from the pre-specified plan and other disclosures

1. The hypothesis document lists two comparators for H5; the analysis script (written before the results) tests three. Reported as coded; disclosed in Section 2.11.
2. Sections 3.7–3.8 and Figures 8–10 are post hoc, exploratory analyses added after the null result for RM-CP; they are labelled as such.
3. The method that was designed to be the contribution (RM-CP) did not help; the manuscript's title, abstract and recommendation were reframed around group-wise cross-fitting (an ablation variant that was part of the pre-specified design). This is a post hoc change of emphasis, stated in the manuscript.
4. The full-evaluation run was restarted once for diagnostics and three times after infrastructure interruptions (Section 2.1); no design parameter was changed after the full evaluation started.
5. The initial screening record of the ≥ 15 candidate topics was not saved as a file (the decision is summarised in `supplementary/novelty_defense.md`).
6. Quantities that were never measured and that the manuscript therefore does not claim: article-processing charge of the target journal; whether Frontiers in Plant Science uses Harvard or Vancouver style; JCR category rank in Clarivate's portal (see `journal_selection/journal_verification.md`).
7. The ten review rounds are simulated and written by the same agent; they are not a substitute for peer review.

## 5. Items that only the human authors can complete (blocking before submission)

* Author names, affiliations, corresponding author, ORCID iDs, author contributions (CRediT), funding, competing interests, acknowledgements.
* The generative-AI statement (name and version of the tool, description of the human verification) and, before submission, a full human verification of the scientific content and references; the declarations in the cover letter.
* A repository DOI for the code and raw results.
* Confirmation of the journal's reference style and article-processing charge in the submission portal.

## 6. Decision

**Decision: READY FOR SUBMISSION — conditional on the human-only items in Section 5.**

This is the agent's judgement about the scientific package, not a prediction that the paper will be accepted, and not a statement that nothing remains to be done. The reasoning:

* **What is complete.** The pre-specified design was run in full (324 units, 1,978,260 per-line records; three datasets, 14 trait cells, four predictors, two protocols, nine interval procedures, 19 robustness scenarios). Every number in the manuscript is traced to a machine-generated result file (214 values in `manuscript/number_audit.json`); the 54 references were re-resolved against Crossref/OpenAlex; the unit tests pass (18); a from-scratch quick-mode run finished without errors; the DOCX files were re-opened and checked against the journal's formatting rules; ten simulated review rounds were run and their findings were fixed in the text, the code or the analysis.
* **Why no further experiment was started.** The main hypothesis for the new method (RM-CP) was tested as designed and **was not supported**; the paper reports that and recommends the simpler, group-wise cross-conformal procedure, whose coverage was within −0.002 and +0.025 of nominal in every one of the 14 cells. The remaining weaknesses (rejection-risk report: novelty HIGH, external validity HIGH, baseline adequacy MEDIUM) would be reduced only by new data panels with real family structure, a weighted-conformal baseline or a theoretical result. These are extensions beyond this study's pre-specified scope; adding them now, after seeing the results, would change the question rather than strengthen the answer, and no experiment in the current design is outstanding. The paper states these limits in Section 4.5.
* **Residual risk (not zero).** A reviewer may regard the advance as incremental, the three panels as too few, and the 72-day figure as an empirical median that the journal does not promise. See `REVIEW/rejection_risk_report.md` for all 13 categories.
* **What would change this decision to NOT READY.** Failure of any Section 5 item (author, funding, competing-interest and generative-AI declarations; human verification of the content and references; repository DOI; confirmation of reference style and fee), or a human check of the cited papers' full texts that contradicts a statement in the Introduction or Discussion.

