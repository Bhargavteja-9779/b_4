#!/usr/bin/env python
"""One-command reproduction of the whole study.

    python run_all.py --mode quick    # pipeline verification on reduced computation (minutes, not for reporting)
    python run_all.py --mode full     # the complete experiment reported in the manuscript

Stages (each is resumable: finished units are skipped):
  0 environment/hardware record   1 data download   2 leakage audit   3 development experiment (normalizer choice)
  4 main experiment   5 robustness/sensitivity   6 generalisation   7 analysis (metrics, statistics, tables, figures)
"""
from __future__ import annotations

import argparse
import json
import logging
import platform
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "experiments"))
sys.path.insert(0, str(ROOT / "scripts"))

from relcp.utils.config import load_config  # noqa: E402
from relcp.utils.device import describe_hardware  # noqa: E402
from relcp.utils.paths import get_paths  # noqa: E402

STAGES = ["download", "audit", "development", "main", "robustness", "generalization", "analysis"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["quick", "full"], default="quick")
    ap.add_argument("--stages", default=",".join(STAGES), help="comma-separated subset of: " + ",".join(STAGES))
    a = ap.parse_args()
    cfg = load_config(a.mode)
    P = get_paths(a.mode)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s",
                        handlers=[logging.StreamHandler(), logging.FileHandler(P["logs"] / "run_all.log")])
    log = logging.getLogger("relcp")
    stages = a.stages.split(",")
    t_all = time.time()

    env = {"mode": a.mode, "hardware": describe_hardware(), "platform": platform.platform(),
           "packages": subprocess.run([sys.executable, "-m", "pip", "freeze"], capture_output=True, text=True).stdout
           .splitlines()[:400]}
    (P["results"] / "environment.json").write_text(json.dumps(env, indent=1))
    log.info("hardware: %s", env["hardware"])

    if "download" in stages:
        import download_data
        download_data.main()
    if "audit" in stages:
        import leakage_audit
        leakage_audit.main(a.mode)
    if "development" in stages:
        import dev_normalizer
        res = dev_normalizer.main(a.mode)
        if res["selected"] != cfg["uq"]["normalizer"]:
            log.warning("development rule selects %s but config freezes %s", res["selected"], cfg["uq"]["normalizer"])
    for name, mod in (("main", "exp_main"), ("robustness", "exp_robustness"), ("generalization", "exp_generalization")):
        if name in stages:
            t0 = time.time()
            __import__(mod).run(cfg, P["raw"])
            log.info("stage %s finished in %.1f min", name, (time.time() - t0) / 60)
    if "analysis" in stages:
        import analyze
        analyze.main(a.mode)
    log.info("all requested stages finished in %.1f min", (time.time() - t_all) / 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
