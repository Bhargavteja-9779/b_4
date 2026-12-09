"""Small fully-connected network on standardised markers (standard deep-learning baseline for genomic prediction)."""
from __future__ import annotations

import numpy as np

from relcp.preprocessing.genotype import FoldContext
from relcp.utils.device import get_device


class MLPFitted:
    def __init__(self, net, ctx, y_mu, y_sd, device):
        self.net, self.ctx, self.y_mu, self.y_sd, self.device = net, ctx, y_mu, y_sd, device

    def predict(self, te: np.ndarray) -> np.ndarray:
        import torch

        self.net.eval()
        with torch.no_grad():
            x = torch.from_numpy(self.ctx.Z[te]).to(self.device)
            return self.net(x).squeeze(-1).cpu().numpy().astype(np.float64) * self.y_sd + self.y_mu


class MLPModel:
    kind = "mlp"

    def __init__(self, cfg: dict, device: str = "auto"):
        self.cfg, self.device = cfg, get_device(device)

    def fit(self, ctx: FoldContext, tr: np.ndarray, y: np.ndarray, seed: int = 0, state=None, **_):
        import torch
        from torch import nn

        c = self.cfg
        g = torch.Generator().manual_seed(int(seed))
        torch.manual_seed(int(seed))
        y = np.asarray(y, dtype=np.float64)
        mu, sd = float(y.mean()), float(y.std() + 1e-8)
        yt = ((y - mu) / sd).astype(np.float32)
        X = ctx.Z[tr]
        n, p = X.shape
        perm = np.random.default_rng(seed).permutation(n)
        nv = max(int(c["val_frac"] * n), 1)
        va, fi = perm[:nv], perm[nv:]
        dev = self.device
        Xt, Yt = torch.from_numpy(X).to(dev), torch.from_numpy(yt).to(dev)
        layers, d_in = [], p
        for h in c["hidden"]:
            layers += [nn.Linear(d_in, h), nn.ReLU(), nn.Dropout(c["dropout"])]
            d_in = h
        net = nn.Sequential(*layers, nn.Linear(d_in, 1)).to(dev)
        opt = torch.optim.AdamW(net.parameters(), lr=c["lr"], weight_decay=c["weight_decay"])
        best, best_state, bad = np.inf, None, 0
        fi_t, va_t = torch.from_numpy(fi).to(dev), torch.from_numpy(va).to(dev)
        bs = c["batch_size"]
        for _ep in range(c["epochs"]):
            net.train()
            order = fi_t[torch.randperm(len(fi_t), generator=g).to(dev)]
            for i in range(0, len(order), bs):
                b = order[i:i + bs]
                opt.zero_grad()
                loss = nn.functional.mse_loss(net(Xt[b]).squeeze(-1), Yt[b])
                loss.backward()
                opt.step()
            net.eval()
            with torch.no_grad():
                vl = nn.functional.mse_loss(net(Xt[va_t]).squeeze(-1), Yt[va_t]).item()
            if vl < best - 1e-5:
                best, bad = vl, 0
                best_state = {k: v.detach().clone() for k, v in net.state_dict().items()}
            else:
                bad += 1
                if bad >= c["patience"]:
                    break
        if best_state is not None:
            net.load_state_dict(best_state)
        return MLPFitted(net, ctx, mu, sd, dev)
