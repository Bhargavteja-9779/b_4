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
T3 = pd.read_csv(ROOT / "tables" / "table3_intervals_group_shift.csv").set_index("key")
T3B = pd.read_csv(ROOT / "tables" / "table3b_intervals_random_control.csv").set_index("key")
D = M["derived"]

TITLE = ("Group-wise cross-conformal calibration restores interval coverage for genomic prediction of unseen groups of crop lines, "
         "whereas relatedness scaling does not improve it")

paras = [
    "[Date]",
    "To the Editor-in-Chief and the Handling Editor\nFrontiers in Plant Science, section Plant Breeding",
    f"Re: Submission of an Original Research article entitled “{TITLE}”",
    "Dear Editor,",
    "Genomic selection ranks breeding candidates by predicted genetic value, but breeders also need to know how far a prediction may be from the truth. "
    "We submit a study of whether prediction intervals for genomic prediction keep their stated coverage when the candidates belong to families or groups "
    "that were not in the training population, which is the usual situation when a programme predicts new crosses. The study uses three public crop panels "
    f"(wheat, rice and the SoyNAM soybean population; {M['n_trait_cells']} trait cells), four predictors (GBLUP, a kernel mixed model, gradient boosting and a neural network), "
    "nine interval procedures, predefined seeds (five for the kernel models, three for the two slower models), hypotheses and an analysis plan written before the full evaluation, and Holm-adjusted tests.",
    f"The main findings are as follows. Leave-groups-out validation lowered the correlation between predictions and phenotypes by {D['accuracy_drop_mean_r']:.2f} on average, and intervals calibrated with "
    f"random folds under-covered the nominal 90% (random-fold cross-conformal {T3.loc['cv_rand','coverage']:.3f}, split conformal {T3.loc['split','coverage']:.3f}, Gaussian plug-in {T3.loc['gauss','coverage']:.3f}), most clearly "
    "in SoyNAM, which has real families. Calibrating on residuals from cross-fitting over whole groups restored coverage "
    f"({T3.loc['grp','coverage']:.3f}) at a {D['width_increase_pct_grp_vs_cv_rand']:.0f}% increase in interval width and one extra cross-fitting pass, and was conservative when there was no shift "
    f"({T3B.loc['grp','coverage']:.3f}). We also tested a relatedness-scaled refinement that we had designed and pre-specified as the primary expectation (RM-CP). It did not improve on group-wise calibration "
    "and was significantly worse than group-wise calibration in the ablation on two metrics (the marginal coverage gap and the interval score); an exploratory analysis indicates that the size of the prediction error was unrelated to relatedness in these panels. "
    "Coverage within individual held-out groups stayed uneven, and ranking candidates by interval lower bounds did not change the selection.",
    "We believe the manuscript suits the readership of the Plant Breeding section for three reasons: it addresses a practical problem for breeders with data and code that are public, "
    "it reports a negative result for a plausible, pre-specified method rather than only the successful part, and it gives concrete recommendations (calibrate by cross-fitting over families "
    "or clusters, compare random and leave-groups-out accuracy, and report coverage within groups). We do not present group-wise cross-fitting as a new conformal method; it is an application of "
    "cross-conformal prediction to the structure of breeding data, and the manuscript states the limits of the novelty and of the evidence (three panels, genotype clusters rather than "
    "families in two of them, retrospective cross-validation).",
    "Declarations. The work is original, has not been published and is not under consideration elsewhere [authors to confirm]. All authors have approved the submission [authors to confirm]. "
    "All datasets are public, and the code, frozen configuration, per-line raw results and the scripts that generate every number, table and figure are provided in the submission package "
    "[repository DOI to be added]. Generative AI use: the study design, code, experiments, statistics, figures and the first draft of the manuscript were produced autonomously by an AI coding agent "
    "under the constraints set by the authors, as declared in the generative-AI statement of the manuscript; the authors are responsible for verifying the content before submission "
    "[authors to complete their verification statement].",
    "Suggested reviewers and exclusions: [to be supplied by the authors; none are proposed here].",
    "Competing interests: [to be completed by the authors].",
    "Thank you for considering our manuscript.",
    "Sincerely,\n[Corresponding author name, affiliation and contact details]",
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
doc.core_properties.author = ""
doc.core_properties.title = "Cover letter"
doc.save(ROOT / "manuscript" / "cover_letter.docx")
print("wrote", ROOT / "manuscript" / "cover_letter.docx")
