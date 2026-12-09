# RM-CP: relatedness-matched conformal prediction for genomic selection of unseen groups

Code, configuration and tests that reproduce every number, table and figure of the manuscript
*Calibrating genomic prediction intervals for candidates from unseen groups* (target journal: Frontiers in Plant Science).

## What the code does

Compares prediction-interval procedures for genomic predictors (GBLUP, RKHS/Gaussian-kernel mixed model, LightGBM, MLP)
on three real crop panels (BGLR wheat, IRRI rice breeding lines, SoyNAM) under

* **leave-groups-out** 5-fold validation (whole families or genotype clusters held out), and
* **random** 5-fold validation (exchangeable control).

Interval procedures: Gaussian plug-in, model-based PEV, split conformal, random-fold cross-conformal, group cross-conformal,
**RM-CP** (group cross-fitting + cross-fitted relatedness-scaled widths, key `grp_norm`), and three ablations
(`grp_norm_naive`, `grp_mond`, `rand_norm`). The design (datasets, seeds, hyperparameters, robustness grid) is frozen in
`config/default.yaml` (`config/quick.yaml` = reduced version for pipeline verification).

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt            # or: conda env create -f environment.yml
python -m pytest -q tests                  # 18 unit tests, a few seconds
python run_all.py --mode quick             # reduced end-to-end run (outputs in ../results/quick)
python run_all.py --mode full              # complete study (hours on CPU; resumable)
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
