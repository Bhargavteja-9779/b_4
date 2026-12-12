# Final audit (consistency, reproducibility, citations, deviations, decision)

Date of audit: 2026-12-11, with an addendum of 2026-12-12 (Section 7). Covers the original study of 2026-12-10 and the extension. Performed by the research agent on the package in this repository; not an independent human audit.

Scope of the package now: seven panels (wheat, rice, SoyNAM; apple, pine, Rice Diversity Panel, maize), 27 trait cells, interval procedures including weighted conformal prediction and group CV+, a known-truth simulation, and a shift index.

## 1. Consistency audit

| Check | Method | Result |
|---|---|---|
| Every number in the manuscript comes from a result file | The builder resolves 403 placeholders (`manuscript/number_audit.json`) from `results/metrics.json`, `results/statistics.json`, `results/extension/metrics_extension.json`, `results/extension/statistics_extension.json`, the audit files, `results/development/*.json`, the configuration files and `tables/*.csv`; it aborts on unresolved or malformed placeholders and on "nan". Literal numbers in the sources are design parameters (thresholds, fold counts, hyper-parameters, settings of the weighting sensitivity analysis). | PASS |
| Abstract ↔ Results ↔ Discussion ↔ Conclusions ↔ cover letter agree | All quote the same placeholders; the cover letter reads the same tables; `claim_evidence_map.md` pairs 26 claims with their source values. The abstract was rewritten for the integrated study (349 words, limit 350). | PASS |
| Terminology | RM-CP = relatedness-matched conformal prediction scaled by relatedness; group cross-conformal (`grp`) is the recommended procedure; "time-stamped protocol", never "pre-registered", for the extension protocol (the file is in the git history, not in an external registry). | PASS |
| Figure/table cross-references | Builder checks that every "Figure N"/"Table N" is defined and every defined item is cited (13 figures, 6 tables); the supplement has 27 tables and 4 figures, cited as S1–S27 and S1–S4 in the back matter (hard-coded numbers S15–S27 were checked by hand against the supplement order). | PASS |
| Word limit | 11,862 words of main text counted by the builder (limit 12,000 for Frontiers in Plant Science, original article, as recorded in `journal_selection/selected_journal.md`); abstract 349 words. The margin is only about 140 words and the portal's counting rule (headings, in-text citations) may differ from the builder's. | PASS under the builder's rule; confirm in the portal |
| Journal formatting | `REVIEW/docx_check.json`: Word files re-opened; line numbering and page-number field present; A4; Times New Roman; 8 keywords; required back matter present; 13 figure and 6 table captions; no unresolved markers; main PDF 33 pages, supplement PDF 29 pages, cover letter opens. | PASS |
| Figures | Figures 11–13 (E1–E3) and the existing figures were inspected visually; the final analysis regenerated them without a layout change. | PASS (visual check by the agent) |

## 2. Reproducibility audit

| Item | Evidence |
|---|---|
| Unit tests | `python -m pytest -q code/tests`: 23 passed (adds the determinism and group-holdout test of the simulation). |
| Original study | Unchanged since the first audit: 324 result units, 1,978,260 per-line records; quick mode from scratch finished in 10.1 min; full run resumed after four interruptions. |
| Extension runs | 160 main units (8 panel variants × 2 protocols × 2 predictors × 5 seeds), 42 group-CV+ units, 36 weighting-sensitivity units, simulation (9 scenarios × 40 replicates, plus variants and CV+ files); 988,696 per-line records in the extension analysis. The summed per-fold timings are about 50, 10 and 37 CPU-minutes for the three unit groups (wall-clock was longer). The container was restarted twice during the extension; the units in progress were recomputed and finished units were skipped. Two concurrent runs slowed each other, so they were run one after the other. |
| Determinism | Re-running the original panels reproduces point predictions and relatedness values exactly (60 units compared, maximum difference 0). Random-partition interval procedures re-draw their partitions (mean absolute coverage difference 0.0006 for group cross-conformal, 0.0038 for random-fold cross-conformal, largest single cell 0.02; split conformal up to 0.08). This corrects the original statement that a recomputed unit is identical; the Methods (Section 2.12), the README and the protocol (disclosed correction of expectation E3) now say so. |
| Pipeline entry point | `run_all.py --mode full` now includes the extension stages (`ext_download`, `ext_audit`, `ext_main`, `ext_extra`, `ext_cvp`, `ext_sens`, `ext_simulation`, `ext_analysis`). The syntax and `--help` were checked, **but the extension stages were run one by one through their scripts, not through a single end-to-end `run_all.py` call**. |
| Data | Public sources with SHA-256 manifests (`code/data/raw/MANIFEST.json`, `MANIFEST_extension.json`; raw files not committed); label-free leakage audits for the original panels and for the four new ones (0 duplicates or near-duplicates spanning groups after excluding 10 apple lines). |
| Environment | `results/environment.json`, `code/requirements.txt`, `code/environment.yml`. No new Python dependency was needed. |
| Repository size | `.git` holds the per-line parquet units of both studies (about 230 MB together); the authors may prefer to deposit them in an archive with a DOI. |

## 3. Citation audit

63 cited keys; all were re-resolved in this session by script (`supplementary/literature/recheck_citations.py`, `citation_recheck.json`): Crossref by DOI, OpenAlex title search for those without a DOI; 63/63 matched on title, first author and year. Nine references were added for the extension (Lee, Barber and Willett 2026; Dunn et al. 2023; Allohibi 2026; Barber et al. 2023; Balding and Nichols 1995; Zhao et al. 2011; Resende et al. 2012; Kumar et al. 2015; Millet et al. 2016). No reference was supplied from memory without a registry match. **Descriptions of what the cited studies did or proved rely on titles, abstracts and metadata, not on full texts**; this concerns above all the statements on hierarchical exchangeability and the jackknife+ (Lee et al. 2026), conformal prediction for polygenic scores (Dunn et al. 2023; Allohibi 2026), and the data descriptions of the four new panels. The authors must read these papers before submission.

## 4. Deviations from the plan, amendments and other disclosures

1. The original study's disclosures remain: H5 comparators (three tested, two listed), exploratory Sections 3.7–3.9 and Figures 8–10, RM-CP reframed as a negative result with group cross-conformal as the recommended procedure, the full run restarted four times, the topic-screening record not saved, quantities never measured (APC, reference style, JCR rank), and the ten review rounds being simulated.
2. **The extension was designed after the original results were seen**, in response to a review-style audit (no weighted baseline, three panels, no validity condition). Its protocol (`supplementary/extension_preregistration.md`) was committed before any extension result existed; it is a time-stamped file in the git history, not an external registry entry, and is described that way in the manuscript.
3. Amendments A1–A4 (larger simulation after a smoke test, published maize groups as a sensitivity analysis, two further weight settings after the frozen setting over-covered, group CV+ comparator) each state what had been seen when they were written. The two additional weight settings of A3 are post hoc relative to the frozen result; the frozen setting remains the pre-specified result of family W.
4. The shift index R was defined after the original results were known; its tests (S1, S2) are partly circular and are labelled descriptive in the text. The finding that strong regularisation (C = 0.01) lowers the over-coverage of weighted CP was obtained in the sensitivity analysis and is reported as such.
5. Disclosed correction of expectation E3 (determinism, Section 2 above).
6. The SoyNAM random-protocol control (seeds 2–4) was completed after two container restarts; no result was discarded and no parameter changed.
7. The 27-cell analysis uses the second run for the 14 original cells; Sections 3.1–3.9 use the first run. Differences are Monte-Carlo-sized and stated in Section 2.12.
8. Quantities never measured and therefore not claimed: article-processing charge, reference style of the journal, JCR rank, the 72-day timeline as a promise.

## 5. Items that only the human authors can complete (blocking before submission)

* Affiliations (and ORCID iDs) of the two authors; confirmation that the author contributions describe what each author did. (Names, corresponding author, funding and competing interests were supplied on 2026-12-12.)
* The generative-AI statement (name and version of the tool; description of the human verification) and a full human verification of the scientific content and of the references, in particular the nine references added for the extension and the statements on the theory of Lee et al. (2026).
* The code is promised "on request"; the authors must be able to provide it (a repository DOI would be better).
* Confirmation in the submission portal of the journal's reference style, word-count rule and article-processing charge.
* A decision whether the extension protocol should additionally be deposited in an external registry (it cannot be called pre-registered as it stands).

## 6. Decision

**Decision: READY FOR SUBMISSION — conditional on the human-only items in Section 5.**

This is the agent's judgement about the scientific package, not a prediction that the paper will be accepted, and not a statement that nothing remains to be done. The reasoning:

* **What is complete.** The original design and the extension were run in full; each number in the manuscript is traced to a machine-generated result file (403 values); the 63 references were re-resolved; 23 unit tests pass; the DOCX and PDF files were rebuilt from the final analysis and re-opened; 13 simulated review rounds were run and their findings were fixed in the text, the code or the analysis.
* **What the extension changed.** The first version's weaknesses (no weighted baseline, three panels, no stated validity condition) were addressed: weighted conformal prediction was added as a baseline and over-covers or falls between under every setting tried, with intervals about 50–60% wider than group cross-conformal (median relative width 4.63 and 4.88 against 3.05); four further panels (13 cells) replicated the main result (confirmatory tests N1 and N2 supported after Holm); a simulation with known truth showed near-nominal coverage of group cross-conformal in the seven exchangeable scenarios and a small loss in the one violated scenario; a shift index describes when random-fold calibration fails. The relatedness-scaled variant (RM-CP) still does not help.
* **Why this is not NOT-READY.** No experiment of the pre-specified design is outstanding and no result contradicts the reported claims. The remaining weaknesses are structural, not missing runs: the evidence is empirical, the theory used is not proved for the exact procedure, and only one panel has real families.
* **Residual risk (not zero).** See `REVIEW/rejection_risk_report.md` (14 categories): novelty HIGH, external validity MEDIUM–HIGH, ethics and AI declarations MEDIUM–HIGH, protocol amendments MEDIUM, writing density MEDIUM. A reviewer may regard the advance as an empirical application of existing theory.
* **What would change this decision to NOT READY.** Failure of any Section 5 item, or a human check of the cited papers that contradicts a statement in the Introduction or Discussion, or a reviewer-requested experiment that reverses the headline result (for example group cross-conformal failing on a panel with real families).

## 7. Addendum of 2026-12-12: author details, declarations and upload package

* **Author details given by the authors:** Bhargav Teja P N; Rajay Vedaraj I S (corresponding author, e-mail given in the manuscript). Funding: none. Competing interests: none. Code: available on request. These are now in the manuscript (title page, back matter), the cover letter, the document properties of all Word files and `Submission_information.txt`. The affiliations and the name and version of the AI tool were not supplied and remain visible brackets.
* **Generative-AI declaration kept.** The study was carried out with an AI coding assistant; the journal requires the use to be declared, so the statement was rewritten in plain terms (what the assistant did, that the authors take responsibility, that no AI tool is an author) and not removed. The sentence that the authors reviewed the results and references is true only after they have done so (`REVIEW/author_checklist.md`).
* **Traces of the working process removed from the submission files:** references to repository paths and scripts in the text (replaced by statements that the code is available on request and by Supplementary File S1 for the protocol), narration of container restarts (now one sentence on resumable runs), the "review-style audit" wording, "agent" wording, the generic python-docx comment and the 2013 creation date in the Word metadata, embedded text chunks in the figure files. The internal review files, claim map and risk report are not part of the upload package. Stock phrases typical of generated text (for example "delve", "notably", "crucial", "landscape") were searched for and are absent; the prose is nevertheless dense (about 200 semicolons) and the authors should read it and edit it in their own voice.
* **Consequence for reproducibility:** with the code on request instead of in a public repository, an editor or reviewer can no longer re-run the study without contacting the authors; the risk report (item 8) was raised accordingly. Frontiers encourages public deposition.
* **Package:** `Submission_Package.zip` (manuscript, cover letter, supplementary material, Supplementary File S1, 13 figures at 400 dpi named as in the text, a reading copy of the manuscript in PDF, submission information). Word files were re-opened and scanned after the build.
