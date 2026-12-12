#!/usr/bin/env python
"""Build cover_letter.docx. Numbers are read from the machine-generated result tables (no hand-typed results)."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from docx import Document
from docx.shared import Mm, Pt

ROOT = Path(__file__).resolve().parents[1]
M = json.load(open(ROOT / "results" / "metrics.json"))
X = json.load(open(ROOT / "results" / "extension" / "metrics_extension.json"))
XS = {t["name"][:2]: t for t in json.load(open(ROOT / "results" / "extension" / "statistics_extension.json"))["tests"]}
T3 = pd.read_csv(ROOT / "tables" / "table3_intervals_group_shift.csv").set_index("key")
OV = pd.read_csv(ROOT / "tables" / "ext_table_overall.csv")
OV = OV[(OV.protocol == "group") & (OV.cells == "all")].set_index("method")
OVR = pd.read_csv(ROOT / "tables" / "ext_table_overall.csv")
OVR = OVR[(OVR.protocol == "random") & (OVR.cells == "all")].set_index("method")
PC = pd.read_csv(ROOT / "tables" / "ext_table_panel_coverage.csv").set_index("panel")
SS = X["simulation_summary"]
D = M["derived"]

TITLE = ("Group-wise cross-conformal calibration restores interval coverage for genomic prediction of unseen groups of crop lines, "
         "whereas relatedness scaling and covariate-shift weighting do not")
NC = f"{X['n_cells_original']} + {X['n_cells_new']}"

paras = [
    "12 December 2026",
    "To the Editor-in-Chief and the Handling Editor\nFrontiers in Plant Science, section Plant Breeding",
    f"Re: Submission of an Original Research article entitled “{TITLE}”",
    "Dear Editor,",
    "Genomic selection ranks breeding candidates by predicted genetic value, but breeders also need to know how far a prediction may be from the truth. "
    "We submit a study of whether prediction intervals for genomic prediction keep their stated coverage when the candidates belong to families or groups "
    "that were not in the training population, which is the usual situation when a programme predicts new crosses. The study uses seven public crop panels "
    f"(wheat, rice, the SoyNAM soybean population, apple, loblolly pine, the Rice Diversity Panel and maize; {NC} trait cells), up to four predictors (GBLUP, a kernel mixed model, gradient boosting and a neural network "
    "on the first three panels; the two kernel predictors on the others), twelve interval procedures including covariate-shift-weighted conformal prediction, predefined seeds, "
    "hypotheses and an analysis plan written before the evaluation, and Holm-adjusted tests. The four additional panels, the weighted procedures and a known-truth simulation "
    "were added after the first results in an extension whose protocol was time-stamped before any new result was computed, with four amendments that are disclosed.",
    f"The main findings are as follows. Leave-groups-out validation lowered the correlation between predictions and phenotypes by {D['accuracy_drop_mean_r']:.2f} on average in the first three panels, and intervals calibrated with "
    f"random folds under-covered the nominal 90% (random-fold cross-conformal {OV.loc['cv_rand','coverage']:.3f} over all {int(OV.loc['grp','n_cells'])} cells; {PC.loc['Rice diversity panel','cv_rand']:.3f} in the Rice Diversity Panel, "
    f"{PC.loc['SoyNAM','cv_rand']:.3f} in SoyNAM). Calibrating on residuals from cross-fitting over whole groups restored coverage "
    f"({OV.loc['grp','coverage']:.3f}; within 0.03 of nominal in {int(OV.loc['grp','n_within_0.03'])} of {int(OV.loc['grp','n_cells'])} cells) at one extra cross-fitting pass and a modest increase in width, and the result replicated on the four new panels "
    f"(Holm-adjusted p = {XS['N1']['p_holm']:.4f} and {XS['N2']['p_holm']:.4f} in the confirmatory tests). The relatedness-scaled refinement that we had designed and pre-specified as the primary expectation (RM-CP) did not improve on group-wise "
    f"calibration (absolute gap {OV.loc['grp_norm','abs_gap']:.3f} against {OV.loc['grp','abs_gap']:.3f}), because the size of the prediction error did not depend on relatedness. Weighted conformal prediction, the standard remedy for covariate shift, "
    f"did not replace it: with weights estimated from genotypes it over-covered with much wider intervals when whole groups were held out (coverage {OV.loc['wcp_grp','coverage']:.3f}, relative width {OV.loc['wcp_grp','width_rel']:.1f} against {OV.loc['grp','width_rel']:.1f}). "
    f"In simulations with known truth, group-wise calibration reached {SS['grp_cov_min_exch']:.2f} to {SS['grp_cov_max_exch']:.2f} whenever the held-out groups were exchangeable with the training groups, and a label-free shift index computed on the training lines tracked "
    "the coverage deficit of random-fold calibration. Coverage within individual held-out groups stayed uneven, and ranking candidates by interval lower bounds did not change the selection.",
    "We believe the manuscript suits the readership of the Plant Breeding section for three reasons: it addresses a practical problem for breeders and uses only public data, "
    "it reports negative results for two plausible methods (relatedness scaling and covariate-shift weighting) rather than only the successful part, and it gives concrete recommendations (calibrate by cross-fitting over families "
    "or clusters, compare random and leave-groups-out accuracy or compute the shift index, and report coverage within groups). We do not present group-wise cross-fitting as a new conformal method: it is an application of "
    "cross-conformal prediction to the structure of breeding data, closely related to recent theory for hierarchically exchangeable data (Lee, Barber and Willett, 2026), for which we claim no guarantee; the manuscript states the limits of the novelty and of the evidence "
    "(genotype clusters rather than families in three of the panels, an additive simulation with a weak predictor, only two kernel predictors in the extension, retrospective cross-validation).",
    "Declarations. The work is original, has not been published and is not under consideration elsewhere. Both authors have approved the submission. "
    "All datasets are public and listed in the Data availability statement; the code is available from the corresponding author on reasonable request. "
    "Generative AI use: a generative-AI coding assistant was used, at our direction, to write and test the analysis code, run the experiments, produce the tables and figures "
    "and draft and revise the text, as declared in the Generative AI statement of the manuscript; we reviewed the results and the manuscript and take full responsibility for the content.",
    "Funding and competing interests: the authors received no financial support for this work and declare no commercial or financial relationships that could be construed as a potential conflict of interest.",
    "Thank you for considering our manuscript.",
    "Sincerely,\nRajay Vedaraj I S (corresponding author) and Bhargav Teja P N\nRajay@vit.ac.in",
]

doc = Document()
s = doc.sections[0]
s.page_width, s.page_height = Mm(210), Mm(297)
s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Mm(25)
st = doc.styles["Normal"]
st.font.name = "Times New Roman"
st.font.size = Pt(12)
for t in paras:
    p = doc.add_paragraph(t)
    p.paragraph_format.space_after = Pt(8)
cp = doc.core_properties
cp.author = "Bhargav Teja P N; Rajay Vedaraj I S"
cp.last_modified_by = ""
cp.comments = ""
import datetime as _dt
cp.created = cp.modified = _dt.datetime.now(_dt.timezone.utc).replace(tzinfo=None)
cp.title = "Cover letter"
doc.save(ROOT / "manuscript" / "cover_letter.docx")
print("wrote", ROOT / "manuscript" / "cover_letter.docx")
