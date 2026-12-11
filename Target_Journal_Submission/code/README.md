# Group-wise cross-conformal calibration for genomic prediction of unseen groups (code and reproducibility package)

Code, configuration and tests that reproduce every number, table and figure of the manuscript
*Group-wise cross-conformal calibration restores interval coverage for genomic prediction of unseen groups of crop lines,
whereas relatedness scaling and covariate-shift weighting do not* (target journal: Frontiers in Plant Science).
The package name `relcp` comes from the relatedness-scaled variant RM-CP that this study was designed to test; the main
result is that group-wise cross-fitting (key `grp`) restores coverage and the relatedness scaling (key `grp_norm`) does not help.

## What the code does

Compares prediction-interval procedures for genomic predictors (GBLUP, RKHS/Gaussian-kernel mixed model, LightGBM, MLP)
on seven real crop panels (BGLR wheat, IRRI rice breeding lines, SoyNAM; and, in the extension, apple, loblolly pine, Rice Diversity Panel 1 and maize) under

* **leave-groups-out** 5-fold validation (whole families or genotype clusters held out), and
* **random** 5-fold validation (exchangeable control).

Interval procedures: Gaussian plug-in, model-based PEV, split conformal, random-fold cross-conformal, group cross-conformal (key `grp`), **RM-CP** (group cross-fitting + cross-fitted relatedness-scaled widths, key `grp_norm`), and three ablations
(`grp_norm_naive`, `grp_mond`, `rand_norm`). The extension adds covariate-shift weighted conformal prediction (Tibshirani et al. 2019; keys `wcp_rand`, `wcp_grp`, `wcp_rho`, weights from a penalised logistic regression on ten principal coordinates of the GRM), group CV+ (`grp_cvp`, `rand_cvp`), a known-truth simulation of structured populations and a label-free shift index. The design (datasets, seeds, hyperparameters, robustness grid) is frozen in
`config/default.yaml` (`config/quick.yaml` = reduced version for pipeline verification).

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt            # or: conda env create -f environment.yml
python -m pytest -q tests                  # 23 unit tests, a few seconds
python run_all.py --mode quick             # reduced end-to-end run (outputs in ../results/quick)
python run_all.py --mode full              # complete study incl. the extension (original stages about 2.3 h; extension about 6-8 h on 4 CPU cores; resumable)
python run_all.py --mode full --stages ext_download,ext_audit,ext_main,ext_extra,ext_cvp,ext_sens,ext_simulation,ext_analysis   # extension only
```

Extension stages (full mode; design in `../supplementary/extension_preregistration.md`, configuration in `config/extension.yaml`): `ext_download`, `ext_audit`, `ext_main` (seven panels, GBLUP and kernel model, seeds 0-4), `ext_extra` (maize with the published genetic groups), `ext_cvp` (group CV+), `ext_sens` (sensitivity of the weight model), `ext_simulation` (known-truth simulation, weight variants, CV+) and `ext_analysis` (tables, statistics, figures `figE1`-`figE3`).

`run_all.py` stages: `download` (public data with SHA-256 manifest), `audit` (label-free leakage audit), `development`
(choice of the difficulty-function family on the mouse development panel), `main`, `robustness`, `generalization`, `analysis`.
Select stages with `--stages main,analysis`. Finished units are stored as parquet files in `../results/raw` and skipped on re-run,
so an interrupted run resumes where it stopped.

Device handling: the neural baseline uses CUDA or Apple MPS if available (config `study.device: auto`), otherwise CPU.
Everything else runs on CPU.

## Layout

```
config/            default.yaml (frozen design), quick.yaml
src/relcp/
  data/            loaders (wheat, rice, SoyNAM, mouse-dev; extension: apple, pine, rdp1, maize in loaders_ext.py), QC, grouping, leakage audit, simulate.py (known-truth scenarios)
  preprocessing/   fold-wise standardisation, kernels, relatedness, near-duplicate detection
  models/          kernel mixed model (REML, PEV), LightGBM, MLP, conformal building blocks, weights.py (covariate-shift weights, weighted quantile)
  training/        cross-fitting, per-fold interval construction, resumable runner
  evaluation/      coverage / width / interval score / conditional-coverage metrics
  statistics/      Wilcoxon tests, bootstrap, cluster bootstrap, Holm
  visualization/   publication figures (PNG + PDF, journal sizing)
experiments/       dev_normalizer.py (rule fixed before the run), exp_main.py, exp_robustness.py, exp_generalization.py, exp_extension.py, exp_simulation.py
scripts/           download_data.py, leakage_audit.py, analyze.py (tables, metrics.json, statistics.json, figures), download_extension.py, leakage_audit_extension.py, analyze_extension.py
tests/             unit tests (conformal validity, REML/PEV, fold construction, leakage checks)
```

## Outputs (full mode)

| Path | Content |
|---|---|
| `../results/raw/*.parquet` | per-line predictions, intervals and relatedness for every (dataset, protocol, seed, model, scenario) unit |
| `../results/raw_results.csv`, `point_metrics.csv`, `per_group_coverage.csv` | consolidated machine-readable results |
| `../results/metrics.json`, `statistics.json` | headline metrics and every hypothesis test (with assumptions, effect sizes, Holm-adjusted p) |
| `../results/audit/leakage_audit.json` | dataset audit |
| `../results/development/` | development experiment and frozen selection |
| `../results/experiment_logs/` | run logs, `environment.json` (hardware, packages) |
| `../results/extension/raw/*.parquet` | per-line results of the extension (tags `ext`, `cvp`, `wcps0`-`wcps5`) |
| `../results/extension/simulation_*.csv`, `shift_index_cells.csv`, `metrics_extension.json`, `statistics_extension.json` | simulation replicates, shift index, headline numbers and tests of the extension |
| `../results/extension/audit/leakage_audit_extension.json` | audit of the four additional panels |
| `../tables/`, `../figures/` | CSV + Markdown tables (`ext_*` for the extension), PNG + PDF figures (`figE*` for the extension) |

## Data

All data are public and fetched by `scripts/download_data.py` (BGLR and SoyNAM R packages from CRAN; rice files from
ricediversity.org, Spindel et al. 2015). Raw data are not committed (`data/raw` is git-ignored); `data/raw/MANIFEST.json`
records source URLs and checksums. The four extension panels are fetched by `scripts/download_extension.py` (R packages ASRgenomics and statgenGWAS from CRAN; Rice Diversity Panel 1 files from ricediversity.org; checksums in `data/raw/MANIFEST_extension.json`).

## Limitations to keep in mind

* Wheat, rice and maize groups are genotype clusters, not breeding families; SoyNAM, apple and loblolly pine have biological families and the Rice Diversity Panel has five subpopulations.
* The extension used only the two kernel predictors; the simulation uses unlinked SNPs, additive effects and a weak predictor.
* Traits are line means or line effects (not plot-level data); no environment shift is studied.
* LightGBM and the MLP use fixed, untuned hyperparameters and fewer seeds than the kernel models (compute budget).
* No finite-sample coverage theorem is claimed for RM-CP or for group-wise cross-conformal calibration (related theory: hierarchical jackknife+ of Lee, Barber and Willett, 2026); coverage is assessed empirically.
* Cells of the same dataset share lines and population structure; p-values summarise consistency across the studied cells.

## Observed run times and interruptions (reported run)

**Original study.** Stage wall-clock on 4 CPU cores (no GPU): main 45.7 min (after the last restart; earlier segments were also completed), robustness 84.2 min,
generalisation 8.8 min, analysis a few minutes, 324 stored result units. The reported run was interrupted four times (once deliberately to add
diagnostic logging, three times because the cloud container running it was restarted). Finished units are stored as parquet files and skipped on
resume, so each interruption cost only the unit in progress; the seeds and the outer folds are fixed by the configuration, so a recomputed unit gives
identical point predictions and relatedness values. (The interval procedures that draw random inner partitions are not bit-identical when a unit is
recomputed under a different run tag; see the determinism check below.)

**Extension study.** 160 `ext` units (seven panels plus the maize published-groups sensitivity panel, GBLUP and RKHS, both protocols, seeds 0-4), 42 group-CV+ units, six
sensitivity settings (36 units) and the simulation (360 replicate tasks, about 2 min each pass on 2 workers). The summed per-fold timings stored in the raw
units are about 50 CPU-minutes for the `ext` units, 10 for CV+ and 37 for the sensitivity units; wall-clock was longer because the container was
restarted twice during the extension (finished units were skipped on resume) and because two concurrent runs on four cores slowed each other
(one SoyNAM unit took about 18 min instead of about 1.5 min); the logs are in `results/extension/logs/`.

**Determinism check.** The extension re-runs the three original panels with the weighted procedures attached. `analyze_extension.py` compares 60 re-run units
with the stored original units: point predictions and relatedness values are identical (maximum difference 0), whereas the random-partition procedures
(random-fold CV, split conformal) differ at the Monte-Carlo level (mean absolute difference in cell coverage 0.004 for random-fold cross-conformal, 0.0006 for
group cross-conformal; largest single cell 0.02). The numbers are in `results/extension/metrics_extension.json` (key `determinism`). Re-running a stage
(`--stages ...`) reproduces the stored files of that stage when the run tag is unchanged.

## Verification performed on this package

* `python -m pytest -q tests`: 23 tests pass.
* `python run_all.py --mode quick` from an empty `results/quick` folder runs end to end (all stages, tables, figures).
* `python scripts/analyze.py full` regenerates `results/metrics.json`, `results/statistics.json`, all tables and figures from the stored per-line results.
* `python ../manuscript/build_manuscript.py --pdf` rebuilds the manuscript; every number in it is read from the result files (see `manuscript/number_audit.json`).

