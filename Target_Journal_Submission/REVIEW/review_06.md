# Review round 6 — clarity, structure and writing (simulated reviewer)

| # | Concern | Severity | Verification | Action |
|---|---|---|---|---|
| 6.1 | The method name RM-CP is introduced as "relatedness-matched conformal prediction" but later called "relatedness-scaled"; the reader cannot tell what "matched" refers to. | moderate | Introduction defined RM-CP only as "relatedness-matched"; Section 2.6 explains that "matching" is the correspondence between calibration and candidate relatedness. | **Fixed:** the Introduction now says that the interval is scaled by a function of relatedness; figure 1 and Section 2.7 use the same name for the same object; results tables use "RM-CP (relatedness-scaled)". |
| 6.2 | Figure 1 still carried the original method title and showed only RM-CP, while the paper recommends group cross-conformal. | major | Opened the figure. | **Fixed:** regenerated figure shows the group cross-conformal pipeline and marks the RM-CP-only elements. |
| 6.3 | Frontiers wants panel letters (A), (B) in captions. | minor | Captions used "left/right" and "(a)/(b)". | **Fixed** in figure code (`_letters`) and captions. |
| 6.4 | Thousand separators were inconsistent (73,147 vs 39778). | minor | Rendered text checked. | **Fixed** in the builder (counts ≥ 1000 are printed with separators). |
| 6.5 | Surname of one reference was printed in capitals (Patterson and Thompson). | minor | Registry stored the name in capitals. | **Fixed** (title-casing in the builder). |
| 6.6 | Results sections end with explanations for the null result, but 3.4's closing sentence ("the null result stands") was ambiguous. | minor | Re-read. | **Fixed** ("the advantage of relatedness scaling that was pre-specified as the primary expectation was not demonstrated"). |
| 6.7 | Over-confident wording: "which confirms that the implementation is correct". | minor | Under exchangeability coverage ≈ nominal is consistent with, not proof of, a correct implementation. | **Fixed.** |
| 6.8 | Unsupported numeric range ("r is 0.3–0.6") in the explanation of the null result. | minor | Literal number scan of the source found it. | **Fixed** ("moderate"). |
