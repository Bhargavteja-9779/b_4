#!/usr/bin/env python
"""Download the four additional public panels used by the extension study (see supplementary/extension_preregistration.md).

Sources (all public, redistributed under their original licences):
  * apple, pine : R package ASRgenomics (CRAN, GPL-3)       -> data/raw/{apple,pine}/*.rda
  * maize       : DROPS maize panel, R package statgenGWAS (CRAN, GPL-3) -> data/raw/maize/*.rda
  * rdp1        : Rice Diversity Panel 1, 44K SNP set, Zhao et al. (2011) Nat Commun (ricediversity.org)
A SHA-256 manifest is written to data/raw/MANIFEST_extension.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from download_data import CRAN, RAW, extract_member, fetch, sha256  # noqa: E402

RDP = "https://www.ricediversity.org/data/sets/44kgwas/"
TARBALLS = {
    "apple": (CRAN + "ASRgenomics_1.1.6.tar.gz", ["ASRgenomics/data/pheno.apple.rda", "ASRgenomics/data/geno.apple.rda"]),
    "pine": (CRAN + "ASRgenomics_1.1.6.tar.gz", ["ASRgenomics/data/pheno.pine.rda", "ASRgenomics/data/geno.pine926.rda"]),
    "maize": (CRAN + "statgenGWAS_1.0.14.tar.gz", ["statgenGWAS/data/dropsMarkers.rda", "statgenGWAS/data/dropsPheno.rda"]),
}
RDP_FILES = ["RiceDiversity.44K.germplasm.csv", "RiceDiversity.44K.MSU6.Genotypes.csv.gz",
             "RiceDiversity_44K_Phenotypes_34traits_PLINK.txt"]


def main() -> int:
    manifest = {}
    for name, (url, members) in TARBALLS.items():
        tar_path = RAW / name / Path(url).name
        fetch(url, tar_path)
        for member in members:
            dest = RAW / name / Path(member).name
            extract_member(tar_path, member, dest)
            manifest[f"{name}/{dest.name}"] = {"sha256": sha256(dest), "source": url, "member": member}
    for f in RDP_FILES:
        dest = RAW / "rdp1" / f
        fetch(RDP + f, dest)
        manifest[f"rdp1/{f}"] = {"sha256": sha256(dest), "source": RDP + f}
    (RAW / "MANIFEST_extension.json").write_text(json.dumps(manifest, indent=2))
    print(json.dumps({k: v["sha256"][:12] for k, v in manifest.items()}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
