#!/usr/bin/env python
"""Download the three public genomic-prediction datasets used in the study.

Sources (all public, redistributed under their original licences):
  * wheat  : CIMMYT wheat lines, R package BGLR (CRAN, GPL-3)      -> data/raw/wheat/wheat.RData
  * soynam : SoyNAM nested association mapping, R package SoyNAM (CRAN, GPL-3) -> data/raw/soynam/soynam.RData
  * rice   : IRRI elite breeding lines, Spindel et al. (2015) PLoS Genetics,
             hosted by the Rice Diversity project (ricediversity.org)

Only the named archive members are extracted (no path traversal).  A SHA-256 manifest is written to
data/raw/MANIFEST.json so that downstream users can verify they analyse byte-identical inputs.
"""
from __future__ import annotations

import hashlib
import json
import sys
import tarfile
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

CRAN = "https://cran.r-project.org/src/contrib/"
RICE = "https://ricediversity.org/data/Spindel_2015_PLOS/GS_datasets/"

TARBALLS = {
    "wheat": (CRAN + "BGLR_1.1.4.tar.gz", "BGLR/data/wheat.RData"),
    "mice": (CRAN + "BGLR_1.1.4.tar.gz", "BGLR/data/mice.RData"),  # development-only set (not evaluated)
    "soynam": (CRAN + "SoyNAM_1.6.2.tar.gz", "SoyNAM/data/soynam.RData"),
}
RICE_FILES = {
    "2012DSRYT_Predicted_means_FINAL_PUBLIC.csv": "phenotypes/2012DSRYT_Predicted_means_FINAL_PUBLIC.csv",
    "2012WSRYT_Predicted_means_FINAL_PUBLIC.csv": "phenotypes/2012WSRYT_Predicted_means_FINAL_PUBLIC.csv",
    "MET_crfilt_.90_outliers_removed_for_RRBlup_line_corrected.csv":
        "genotypes/MET_crfilt_.90_outliers_removed_for_RRBlup_line_corrected.csv",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        print(f"[skip] {dest.name} exists")
        return
    print(f"[get ] {url}")
    with requests.get(url, stream=True, timeout=300) as r:
        r.raise_for_status()
        with open(dest, "wb") as fh:
            for chunk in r.iter_content(1 << 20):
                fh.write(chunk)


def extract_member(tar_path: Path, member: str, dest: Path) -> None:
    if dest.exists():
        return
    with tarfile.open(tar_path) as tf:
        m = tf.getmember(member)
        if not m.isfile() or m.name.startswith("/") or ".." in Path(m.name).parts:
            raise RuntimeError(f"unsafe archive member {m.name}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        with tf.extractfile(m) as src, open(dest, "wb") as out:
            out.write(src.read())


def main() -> int:
    manifest = {}
    for name, (url, member) in TARBALLS.items():
        tar_path = RAW / ("wheat" if name == "mice" else name) / Path(url).name
        fetch(url, tar_path)
        dest = RAW / name / Path(member).name
        extract_member(tar_path, member, dest)
        manifest[f"{name}/{dest.name}"] = {"sha256": sha256(dest), "source": url, "member": member}
    for fname, rel in RICE_FILES.items():
        dest = RAW / "rice" / fname
        fetch(RICE + rel, dest)
        manifest[f"rice/{fname}"] = {"sha256": sha256(dest), "source": RICE + rel}
    (RAW / "MANIFEST.json").write_text(json.dumps(manifest, indent=2))
    print(json.dumps({k: v["sha256"][:12] for k, v in manifest.items()}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
