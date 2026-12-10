#!/usr/bin/env python
"""One-command reproduction of the whole study.

    python run_all.py --mode quick    # pipeline verification on reduced computation (minutes, not for reporting)
    python run_all.py --mode full     # the complete experiment reported in the manuscript

Stages (each is resumable: finished units are skipped):
  0 environment/hardware record   1 data download   2 leakage audit   3 development experiment (normalizer choice)
  4 main experiment   5 robustness/sensitivity   6 generalisation   7 analysis (metrics, statistics, tables, figures)
Extension study (pre-registered in supplementary/extension_preregistration.md; --mode full only, resumable):
  ext_download  ext_audit  ext_main (7 panels x 2 kernel predictors, weighted CP)  ext_extra (maize genetic groups)
  ext_cvp (group CV+)  ext_sens (weight-model sensitivity)  ext_simulation (known-truth simulation, weight variants, CV+)
  ext_analysis (tables, statistics, figures of the extension)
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
EXT_STAGES = ["ext_download", "ext_audit", "ext_main", "ext_extra", "ext_cvp", "ext_sens", "ext_simulation", "ext_analysis"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["quick", "full"], default="quick")
    ap.add_argument("--stages", default=None, help="comma-separated subset of: " + ",".join(STAGES + EXT_STAGES)
                    + " (default: the original stages, plus the extension stages in --mode full)")
    a = ap.parse_args()
    cfg = load_config(a.mode)
    P = get_paths(a.mode)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s",
                        handlers=[logging.StreamHandler(), logging.FileHandler(P["logs"] / "run_all.log")])
    log = logging.getLogger("relcp")
    stages = a.stages.split(",") if a.stages else STAGES + (EXT_STAGES if a.mode == "full" else [])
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
    if any(s in stages for s in EXT_STAGES):
        import exp_extension
        import exp_simulation
        if "ext_download" in stages:
            import download_extension
            download_extension.main()
        if "ext_audit" in stages:
            import leakage_audit_extension
            leakage_audit_extension.main()
        for st, which in (("ext_main", "main"), ("ext_extra", "extra"), ("ext_cvp", "cvp"), ("ext_sens", "sens")):
            if st in stages:
                t0 = time.time()
                exp_extension.run(which)
                log.info("stage %s finished in %.1f min", st, (time.time() - t0) / 60)
        if "ext_simulation" in stages:
            t0 = time.time()
            exp_simulation.run()
            exp_simulation.run_variants()
            exp_simulation.run_cvp()
            log.info("stage ext_simulation finished in %.1f min", (time.time() - t0) / 60)
        if "ext_analysis" in stages:
            import analyze_extension
            analyze_extension.main()
    log.info("all requested stages finished in %.1f min", (time.time() - t_all) / 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
