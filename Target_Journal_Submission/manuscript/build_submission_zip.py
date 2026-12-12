#!/usr/bin/env python
"""Assemble the upload package (Submission_Package.zip) from the built files and verify it."""
from __future__ import annotations

import re
import shutil
import zipfile
from pathlib import Path

import docx
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUTDIR = ROOT / "submission_package"
ZIP = ROOT / "Submission_Package.zip"
TITLE = ("Group-wise cross-conformal calibration restores interval coverage for genomic prediction of unseen groups of crop lines, "
         "whereas relatedness scaling and covariate-shift weighting do not")

# figure order = order of appearance in the assembled manuscript source
src = (ROOT / "manuscript" / "source" / "manuscript.md").read_text()
order = re.findall(r"<<FIGURE\|([^|]+)\|", src)
assert len(order) == 13, order

if OUTDIR.exists():
    shutil.rmtree(OUTDIR)
(OUTDIR / "Figures").mkdir(parents=True)

files = {
    "1_Manuscript.docx": ROOT / "manuscript" / "Final_Manuscript.docx",
    "2_Cover_letter.docx": ROOT / "manuscript" / "cover_letter.docx",
    "3_Supplementary_Material.docx": ROOT / "supplementary" / "Supplementary_Material.docx",
    "4_Supplementary_File_S1_Extension_Protocol.docx": ROOT / "supplementary" / "Supplementary_File_S1_Extension_Protocol.docx",
    "Manuscript_reading_copy.pdf": ROOT / "manuscript" / "Final_Manuscript.pdf",
}
for name, f in files.items():
    shutil.copy(f, OUTDIR / name)

import subprocess
import tempfile

for i, fname in enumerate(order, 1):
    # re-render the vector figure at 400 dpi so that the width at print size (85 or 180 mm) is at least 300 dpi
    pdf = ROOT / "figures" / (Path(fname).stem + ".pdf")
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["pdftoppm", "-r", "400", "-png", "-singlefile", str(pdf), str(Path(d) / "f")], check=True)
        im = Image.open(Path(d) / "f.png")
        im.load()
        clean = Image.new("RGB", im.size, "white")
        clean.paste(im.convert("RGB"))            # no embedded text chunks
        clean.save(OUTDIR / "Figures" / f"Figure_{i:02d}.png", dpi=(400, 400))

(OUTDIR / "Submission_information.txt").write_text(f"""Journal: Frontiers in Plant Science (section: Plant Breeding)
Article type: Original Research

Title:
{TITLE}

Running title: Conformal intervals for genomic prediction under group shift

Authors:
Bhargav Teja P N
Rajay Vedaraj I S (corresponding author), Rajay@vit.ac.in

Keywords: conformal prediction; genomic selection; prediction intervals; group shift; covariate shift; relatedness; cross-validation; crop breeding

Funding: no financial support was received.
Conflict of interest: none.
Data and code: all datasets are public (see the Data availability statement); the code is available on request.

Files
1_Manuscript.docx                      main manuscript (title page, abstract, text, references, tables, figure captions)
2_Cover_letter.docx                    cover letter
3_Supplementary_Material.docx          Supplementary Tables S1-S27 and Supplementary Figures S1-S4
4_Supplementary_File_S1_Extension_Protocol.docx   protocol of the extension study
Figures/Figure_01.png ... Figure_13.png  figures, numbered as in the manuscript (400 dpi)
Manuscript_reading_copy.pdf            PDF of the manuscript for reading only
""")

with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(OUTDIR.rglob("*")):
        if f.is_file():
            z.write(f, "Submission_Package/" + f.relative_to(OUTDIR).as_posix())

# verification: re-open every docx, check metadata and scan for process traces
bad = [r"\bagent\b", r"python", r"\.py\b", r"results/", r"code/", r"\bgit\b", r"\{\{", r"TODO", r"placeholder", r"nan%"]
print("zip:", ZIP, round(ZIP.stat().st_size / 1e6, 2), "MB")
with zipfile.ZipFile(ZIP) as z:
    print(len(z.namelist()), "entries; test:", z.testzip())
for f in sorted(OUTDIR.glob("*.docx")):
    d = docx.Document(f)
    txt = "\n".join(p.text for p in d.paragraphs)
    for t in d.tables:
        for r in t.rows:
            for c in r.cells:
                txt += "\n" + c.text
    hits = {p: len(re.findall(p, txt)) for p in bad if re.search(p, txt)}
    cp = d.core_properties
    print(f.name, "| words", len(txt.split()), "| author:", cp.author, "| comments:", repr(cp.comments), "| trace hits:", hits or "none")

shutil.rmtree(OUTDIR)
