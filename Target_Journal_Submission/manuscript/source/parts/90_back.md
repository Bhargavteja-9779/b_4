@back:Data availability statement
All datasets analysed are public: the wheat and mouse panels are distributed with the BGLR R package (CRAN); the rice panel is the IRRI elite breeding-line panel of Spindel et al. (2015) from the Rice Diversity resource; SoyNAM genotypes and phenotypes are from SoyBase and the SoyNAM R package; the apple and loblolly-pine panels are distributed with the R package ASRgenomics, the maize panel with the R package statgenGWAS (both CRAN), and the Rice Diversity Panel 1 files with the Rice Diversity resource (ricediversity.org). Download addresses, file checksums and the exact preprocessing are in code/src/relcp/data, code/scripts/download_extension.py and results/audit/leakage_audit.json and results/extension/audit/leakage_audit_extension.json. The protocol of the extension (supplementary/extension_preregistration.md; a time-stamped file, not an external registry entry) was committed to the project repository before any extension result was computed, and its amendments before the runs they concern. The code, frozen configuration, per-line raw prediction and interval tables (results/raw), summary tables, figures and the scripts that generate every number in this manuscript are provided in the supplementary archive [repository DOI to be added by the authors on acceptance].

@back:Author contributions
[To be completed by the human authors using the CRediT taxonomy. The roles of conceptualisation, methodology, software, formal analysis, investigation, writing and visualisation were carried out by an AI agent as described in the generative-AI statement; the human authors are responsible for supervision, verification and the decision to submit.]

@back:Funding
[To be completed by the authors. No external funding was used for the computations, which ran on a four-core CPU container.]

@back:Conflict of interest
[To be completed by the authors, who must declare any commercial or financial relationships that could be construed as a potential conflict of interest.]

@back:Generative AI statement
This study, from the choice of research question through the experiments, statistics, figures and first draft of this manuscript, was carried out autonomously by a large-language-model-based coding agent (Claude Code, Anthropic; model and version [to be completed by the authors]) on instruction of the authors, who specified only the constraints on the target journal. The agent wrote and tested all code, ran all experiments, generated all numbers, tables and figures from machine-written result files, verified every reference against Crossref, and drafted and revised the text; ten simulated adversarial review rounds were also written by the agent and are provided in the supplementary archive. The reported results were not produced by hand. [The human authors must verify the scientific content, the references and the accuracy of every statement before submission and complete this paragraph to describe their own verification.]

@back:Acknowledgments
We thank the maintainers of the public datasets and software used.

@back:Supplementary material
Supplementary Tables S1–S27 and Supplementary Figures S1–S4 are in the file Supplementary_Material.docx. They cover point accuracy, the random-validation control, breakdowns by predictor and by panel, group-bootstrap coverage intervals, the ablation, robustness, efficiency, selection, the relatedness–error dependence, worst-covered groups, every statistical test and the development experiment (S1–S14), and the extension study: weights diagnostics, simulation variants and results, per-panel and overall coverage, the shift index, the maize groups, accuracy, the extension tests, the weighting sensitivity analysis, CV+ on real data and in simulation, and the leave-one-panel-out check (S15–S27). The supplementary archive also contains the literature matrix, the novelty defence, the leakage audit and the simulated review rounds.

@references
