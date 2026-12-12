#!/usr/bin/env python
"""Convert the time-stamped extension protocol (markdown, unchanged) into Supplementary File S1 (docx)."""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from docx import Document
from docx.shared import Pt

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "supplementary" / "extension_preregistration.md"
OUT = ROOT / "supplementary" / "Supplementary_File_S1_Extension_Protocol.docx"
AUTHORS = "Bhargav Teja P N; Rajay Vedaraj I S"

NOTE = ("**Supplementary File S1.** Protocol of the extension study, reproduced without changes from the version-controlled file "
        "extension_preregistration.md. The file was first committed on 10 December 2026, before any extension result was computed; "
        "the amendments A1 to A4 and the disclosed correction at the end were added to it later, each before the runs it concerns. "
        "File names mentioned in the text refer to the project files, which are available from the corresponding author on request.\n\n---\n\n")

with tempfile.TemporaryDirectory() as d:
    tmp = Path(d) / "protocol.md"
    tmp.write_text(NOTE + SRC.read_text())
    subprocess.run(["pandoc", str(tmp), "-f", "markdown", "-o", str(OUT)], check=True)

doc = Document(OUT)
for st in doc.styles:
    try:
        if st.font is not None:
            st.font.name = "Times New Roman"
    except Exception:
        pass
doc.styles["Normal"].font.size = Pt(11)
cp = doc.core_properties
cp.author = AUTHORS
cp.last_modified_by = ""
cp.comments = ""
cp.title = "Supplementary File S1: Protocol of the extension study"
doc.save(OUT)
print("wrote", OUT)
