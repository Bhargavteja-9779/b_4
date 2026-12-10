# Group-wise cross-conformal calibration for genomic prediction of unseen groups (code and reproducibility package)

Code, configuration and tests that reproduce every number, table and figure of the manuscript
*Group-wise cross-conformal calibration restores interval coverage for genomic prediction of unseen groups of crop lines,
whereas relatedness scaling does not improve it* (target journal: Frontiers in Plant Science).
The package name `relcp` comes from the relatedness-scaled variant RM-CP that this study was designed to test; the main
result is that group-wise cross-fitting (key `grp`) restores coverage and the relatedness scaling (key `grp_norm`) does not help.

## What the code does

Compares prediction-interval procedures for genomic predictors (GBLUP, RKHS/Gaussian-kernel mixed model, LightGBM, MLP)
on three real crop panels (BGLR wheat, IRRI rice breeding lines, SoyNAM) under

* **leave-groups-out** 5-fold validation (whole families or genotype clusters held out), and
* **random** 5-fold validation (exchangeable control).

Interval procedures: Gaussian plug-in, model-based PEV, split conformal, random-fold cross-conformal, group cross-conformal (key `grp`), **RM-CP** (group cross-fitting + cross-fitted relatedness-scaled widths, key `grp_norm`), and three ablations
(`grp_norm_naive`, `grp_mond`, `rand_norm`). The design (datasets, seeds, hyperparameters, robustness grid) is frozen in
`config/default.yaml` (`config/quick.yaml` = reduced version for pipeline verification).

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt            # or: conda env create -f environment.yml
python -m pytest -q tests                  # 18 unit tests, a few seconds
python run_all.py --mode quick             # reduced end-to-end run (outputs in ../results/quick)
python run_all.py --mode full              # complete study (about 2.3 h of computation on 4 CPU cores; resumable)
```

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
  data/            loaders (wheat, rice, SoyNAM, mouse-dev), QC, grouping, leakage audit
  preprocessing/   fold-wise standardisation, kernels, relatedness, near-duplicate detection
  models/          kernel mixed model (REML, PEV), LightGBM, MLP, conformal building blocks
  training/        cross-fitting, per-fold interval construction, resumable runner
  evaluation/      coverage / width / interval score / conditional-coverage metrics
  statistics/      Wilcoxon tests, bootstrap, cluster bootstrap, Holm
  visualization/   publication figures (PNG + PDF, journal sizing)
experiments/       dev_normalizer.py (pre-registered rule), exp_main.py, exp_robustness.py, exp_generalization.py
scripts/           download_data.py, leakage_audit.py, analyze.py (tables, metrics.json, statistics.json, figures)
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
| `../tables/`, `../figures/` | CSV + Markdown tables, PNG + PDF figures |

## Data

All data are public and fetched by `scripts/download_data.py` (BGLR and SoyNAM R packages from CRAN; rice files from
ricediversity.org, Spindel et al. 2015). Raw data are not committed (`data/raw` is git-ignored); `data/raw/MANIFEST.json`
records source URLs and checksums.

## Limitations to keep in mind

* Wheat and rice groups are genotype clusters, not breeding families; only SoyNAM has biological families.
* Traits are line means or line effects (not plot-level data); no environment shift is studied.
* LightGBM and the MLP use fixed, untuned hyperparameters and fewer seeds than the kernel models (compute budget).
* No finite-sample coverage theorem is claimed for RM-CP; coverage is assessed empirically.
* Cells of the same dataset share lines and population structure; p-values summarise consistency across the studied cells.

## Observed run times and interruptions (reported run)

Stage wall-clock on 4 CPU cores (no GPU): main 45.7 min (after the last restart; earlier segments were also completed), robustness 84.2 min,
generalisation 8.8 min, analysis a few minutes, 324 stored result units. The reported run was interrupted four times (once deliberately to add
diagnostic logging, three times because the cloud container running it was restarted). Because finished units are stored as parquet files and skipped,
each interruption cost only the unit in progress; seeds are fixed by the configuration, so a recomputed unit is identical. Re-running a stage
(`--stages ...`) after any change reproduces the same files.

## Verification performed on this package

* `python -m pytest -q tests`: 18 tests pass.
* `python run_all.py --mode quick` from an empty `results/quick` folder runs end to end (all stages, tables, figures).
* `python scripts/analyze.py full` regenerates `results/metrics.json`, `results/statistics.json`, all tables and figures from the stored per-line results.
* `python ../manuscript/build_manuscript.py --pdf` rebuilds the manuscript; every number in it is read from the result files (see `manuscript/number_audit.json`).

