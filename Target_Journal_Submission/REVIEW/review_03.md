# Review round 3 — plant breeder / domain expert (simulated reviewer)

| # | Concern | Severity | Verification | Action |
|---|---|---|---|---|
| 3.1 | Wheat and rice "groups" are genotype clusters, not pedigree families; the shift is not the breeder's new-cross scenario. | major | True; only SoyNAM has real families. Already the first limitation. | **Strengthened:** limitation now also says that group labels (and the cluster definition) are required at calibration time, and the SoyNAM `gen_cluster` scenario is reported honestly: when clusters cut across families the shift nearly disappears and all procedures agree (Section 3.6). |
| 3.2 | SoyNAM phenotypes are line effects estimated from unbalanced multi-environment data. | moderate | Section 2.2 and limitation 7 state this; interval refers to those effects, not single-environment performance. | Kept. |
| 3.3 | Breeders care about the lower bound for selection; does it help? | moderate | Section 3.9 and Supplementary Table S9: no improvement; for constant-width intervals the lower-bound ranking equals the point ranking by construction. | Kept: negative result reported, with the reason. |
| 3.4 | Coverage within families matters more than marginal coverage. | major | Section 3.8 reports within-group coverage: random-fold cross-conformal covers < 80% in a quarter of held-out (group, trait, predictor) combinations and group cross-conformal reduces but does not remove this; Supplementary Tables S11/S12. | Kept; the Discussion warns that the interval is not a 90% statement about a specific family. |
| 3.5 | Genotype-by-environment interaction, multi-trait and multi-environment prediction are ignored. | minor | Limitation 6 (relatedness only one source of difficulty; G×E not modelled). | Kept. |
| 3.6 | Hyperparameters of LightGBM and the MLP are not tuned. | minor | Limitation 2 states this and that the conformal construction does not depend on the model. | Kept. |
