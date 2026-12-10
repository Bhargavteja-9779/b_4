# Review round 8 — journal-guideline compliance and reporting (simulated editorial office)

Checked against `journal_selection/evidence/frontiers_author_guidelines.txt` and `selected_journal.md`.

| # | Requirement | Status | Action |
|---|---|---|---|
| 8.1 | Word or LaTeX file with page and line numbers | Word, continuous line numbers and page numbers (builder `add_line_numbers`, `add_page_number_footer`); PDF rendering inspected. | none |
| 8.2 | One abstract paragraph, no citations or figure/table references; 5–8 keywords | Abstract ≈ 300 words, no citation or figure reference; 8 keywords. | none |
| 8.3 | ≤ 12,000 words main text | ≈ 7,000 words (builder count excludes abstract, captions, tables and references). | none |
| 8.4 | Figures 85 or 180 mm wide, ≥ 8 pt text, panel letters | Widths 85/170/180 mm; text 8 pt at native size; panel letters (A), (B), … added to all multi-panel figures in this round (170 mm is within the permitted 180 mm limit but not one of the two standard widths; 7 figures use it). | **Decision:** widths of 170 mm replaced by 180 mm in the manuscript source so that every figure is 85 or 180 mm. |
| 8.5 | Tables editable, caption above, cited in order | Yes (Word tables). Tables 1 and 2 are cited in order. | none |
| 8.6 | Required back matter incl. generative-AI declaration | Present; author/funding/COI/model-version fields are bracketed placeholders because the agent must not invent them. | The authors must complete them before submission (listed in final_audit.md as blocking items). |
| 8.7 | References author-date, every reference verified | 54 references, all VERIFIED (Crossref, one by OpenAlex); builder refuses unverified keys. | Citation audit re-run in this round (see final_audit.md). |
| 8.8 | No identifying information beyond what is required | The author block is a placeholder; no personal data were written to any file. | none |
