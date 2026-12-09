"""Gradient-boosted trees baseline (LightGBM)."""
from __future__ import annotations

import numpy as np

from relcp.preprocessing.genotype import FoldContext


class LGBMFitted:
    def __init__(self, model, ctx):
        self.model, self.ctx = model, ctx

    def predict(self, te: np.ndarray) -> np.ndarray:
        return self.model.predict(self.ctx.Z[te])


class LGBMModel:
    kind = "lgbm"

    def __init__(self, cfg: dict, n_jobs: int = 4):
        self.cfg, self.n_jobs = cfg, n_jobs

    def fit(self, ctx: FoldContext, tr: np.ndarray, y: np.ndarray, seed: int = 0, state=None, **_):
        import lightgbm as lgb

        c = {k: v for k, v in self.cfg.items() if k != "kind"}
        m = lgb.LGBMRegressor(random_state=seed, n_jobs=self.n_jobs, verbose=-1, **c)
        m.fit(ctx.Z[tr], np.asarray(y, dtype=np.float64))
        return LGBMFitted(m, ctx)
