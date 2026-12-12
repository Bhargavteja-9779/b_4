#!/usr/bin/env python
"""Re-open the built Word files and check structure and formatting; writes REVIEW/docx_check.json."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from docx import Document

ROOT = Path(__file__).resolve().parents[1]
res = {}


def check(path: Path, kind: str):
    d = Document(path)
    paras = [p.text for p in d.paragraphs]
    text = "\n".join(paras)
    sect = d.sections[0]
    xml = sect._sectPr.xml
    out = {
        "file": str(path.relative_to(ROOT)),
        "opens": True,
        "paragraphs": len(paras),
        "tables": len(d.tables),
        "inline_images": len(d.inline_shapes),
        "line_numbering": "w:lnNumType" in xml,
        "page_number_field": "PAGE" in sect.footer._element.xml,
        "page_size_mm": [round(sect.page_width.mm), round(sect.page_height.mm)],
        "unresolved_markers": [m for m in ("{{", "}}", "TODO", "TBD", "nan%", " nan ", "<<", ">>", "@") if m in (re.sub(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", "", text) if m == "@" else text)],
        "placeholder_question_marks": len(re.findall(r"\(\?\)|\s\?\s", text)),
        "fonts": sorted({r.font.name for p in d.paragraphs for r in p.runs if r.font.name}),
    }
    if kind == "main":
        i = paras.index("Abstract")
        out["abstract_words"] = len(paras[i + 1].split())
        out["has_keywords"] = any(p.startswith("Keywords:") for p in paras)
        out["headings_found"] = [h for h in ("1 Introduction", "2 Materials and methods", "3 Results", "4 Discussion", "5 Conclusions", "References") if h in paras]
        out["back_matter_found"] = [h for h in ("Data availability statement", "Author contributions", "Funding", "Conflict of interest", "Generative AI statement", "Acknowledgments") if h in paras]
        out["figure_captions"] = len([p for p in paras if re.match(r"Figure \d+\.", p)])
        out["table_captions"] = len([p for p in paras if re.match(r"Table \d+\.", p)])
    return out


res["main"] = check(ROOT / "manuscript" / "Final_Manuscript.docx", "main")
res["supplement"] = check(ROOT / "supplementary" / "Supplementary_Material.docx", "supp")
res["cover_letter"] = check(ROOT / "manuscript" / "cover_letter.docx", "cover")
for name, pdf in (("main", ROOT / "manuscript" / "Final_Manuscript.pdf"), ("supplement", ROOT / "supplementary" / "Supplementary_Material.pdf")):
    if pdf.exists():
        info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout
        res[name]["pdf_pages"] = int(re.search(r"Pages:\s+(\d+)", info).group(1))
(ROOT / "REVIEW" / "docx_check.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1)[:3000])
