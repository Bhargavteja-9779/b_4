#!/usr/bin/env python
"""Build Final_Manuscript.docx (and .pdf via LibreOffice) from manuscript/source/manuscript.md.

Design goals
  * every number in the text is pulled from a machine-generated result file (placeholders, see below);
  * every citation key must exist in supplementary/literature/citation_verification.json with status VERIFIED;
    the reference list contains exactly the cited keys (citation audit written to manuscript/citation_audit.json);
  * Frontiers in Plant Science layout: single spacing, continuous line numbers, page numbers, Harvard (author-date)
    references, tables as editable Word tables placed after the references, figure captions at the end followed by the figures.

Source syntax (markdown subset)
  # Title                          -> title
  @abstract / @keywords / @back:Heading  -> block markers (see manuscript.md)
  ## 1 Introduction / ### 2.1 ...  -> headings
  [@a; @b]  -> (A et al., 2001; B, 2008)      @a  -> A et al. (2001)   (narrative)
  {{m:accuracy.mean_r_group|.2f}}             -> value from results/metrics.json (dotted path)
  {{c:table3_intervals_group_shift;key=grp_norm;coverage|.3f}}  -> value from a results table CSV
  {{t:H2_family;name substring;p_holm|.3g}}   -> value from results/statistics.json (unique substring match)
  {{a:wheat.n_lines|d}} audit JSON; {{d:validity_by_kind.binned|.3f}} development selection JSON; {{k:uq.inner_folds}} frozen config
  H_{2}, x^{2}                                -> sub/superscript;   **bold**, *italic*
  <<FIGURE|file.png|width_mm|Caption text>>     <<TABLE|csv|col:Header:fmt,col:Header:fmt|Caption text>>
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt

ROOT = Path(__file__).resolve().parents[1]
MODE = "quick" if "--quick" in sys.argv else ("supp" if "--supp" in sys.argv else "full")
SRC = ROOT / "manuscript" / "source" / {"full": "manuscript.md", "quick": "manuscript_test.md", "supp": "supplement.md"}[MODE]
OUT = {"full": ROOT / "manuscript" / "Final_Manuscript.docx", "quick": ROOT / "manuscript" / "test_build.docx",
       "supp": ROOT / "supplementary" / "Supplementary_Material.docx"}[MODE]
RES = ROOT / "results" / "quick" if MODE == "quick" else ROOT / "results"
TABLES = RES / "tables" if MODE == "quick" else ROOT / "tables"
FIGS = RES / "figures" if MODE == "quick" else ROOT / "figures"
PREFIX = "S" if MODE == "supp" else ""
VER = {r["key"]: r for r in json.load(open(ROOT / "supplementary" / "literature" / "citation_verification.json"))}
METRICS = json.load(open(RES / "metrics.json"))
STATS = json.load(open(RES / "statistics.json"))
_EXT = ROOT / "results" / "extension"
EXTM = json.load(open(_EXT / "metrics_extension.json")) if (MODE != "quick" and (_EXT / "metrics_extension.json").exists()) else {}
EXTS = json.load(open(_EXT / "statistics_extension.json")) if (MODE != "quick" and (_EXT / "statistics_extension.json").exists()) else {"tests": []}
import yaml  # noqa: E402
AUDIT = json.load(open(ROOT / "results" / "audit" / "leakage_audit.json"))
DEV = json.load(open(ROOT / "results" / "development" / "dev_normalizer_selection.json"))
CONFIG = yaml.safe_load(open(ROOT / "code" / "config" / "default.yaml"))
CONFIGX = yaml.safe_load(open(ROOT / "code" / "config" / "extension.yaml"))
_AX = ROOT / "results" / "extension" / "audit" / "leakage_audit_extension.json"
AUDITX = json.load(open(_AX)) if _AX.exists() else {}
FONT = "Times New Roman"
USED_NUMBERS: list[dict] = []   # audit trail: every placeholder, its source and the formatted value


# ----------------------------------------------------------------------------------------------------- numbers
def _fmt(v, f):
    if f == "d" and abs(v) >= 1000:   # thousands separator for counts, consistent with the literal counts in the text
        return format(int(v), ",d")
    return format(v, f) if f else str(v)


def resolve_number(spec: str) -> str:
    body, _, f = spec.partition("|")
    kind, _, rest = body.partition(":")
    if kind in ("m", "a", "d", "k", "x", "ke", "ax"):
        v = {"m": METRICS, "a": AUDIT, "d": DEV, "k": CONFIG, "x": EXTM, "ke": CONFIGX, "ax": AUDITX}[kind]
        for part in rest.split("."):
            v = v[int(part)] if isinstance(v, list) else v[part]
        out = _fmt(v, f)
    elif kind == "c":
        table, *conds, col = rest.split(";")
        df = pd.read_csv(TABLES / f"{table}.csv")
        for c in conds:
            k, _, val = c.partition("=")
            df = df[df[k].astype(str) == val]
        if len(df) != 1:
            raise ValueError(f"table lookup not unique: {spec} -> {len(df)} rows")
        out = _fmt(df.iloc[0][col], f)
    elif kind in ("t", "xt"):
        fam, sub, field = rest.split(";")
        hits = [t for t in (STATS if kind == "t" else EXTS)["tests"] if t["family"] == fam and sub in t["name"]]
        if len(hits) != 1:
            raise ValueError(f"stat lookup not unique: {spec} -> {len(hits)} hits")
        v = hits[0][field]
        out = _fmt(v, f)
    elif kind in ("s", "xs"):   # aggregate over a family of tests: s:family;agg;field[;name substring]
        fam, agg, field, *sub = rest.split(";")
        hits = [h for h in (STATS if kind == "s" else EXTS)["tests"] if h["family"] == fam and (not sub or sub[0] in h["name"])]
        vals = np.array([h[field] for h in hits if h.get(field) is not None], dtype=float)
        vals = vals[~np.isnan(vals)]
        if len(vals) == 0:
            raise ValueError(f"aggregate over empty set: {spec}")
        if agg in ("min", "max", "median", "mean"):
            v = float(getattr(np, agg)(vals))
        elif agg == "count":
            v = int(len(vals))
        elif agg.startswith("count_lt="):
            v = int((vals < float(agg.split("=")[1])).sum())
        elif agg.startswith("count_gt="):
            v = int((vals > float(agg.split("=")[1])).sum())
        else:
            raise ValueError(spec)
        out = _fmt(v, f)
    else:
        raise ValueError(spec)
    USED_NUMBERS.append({"placeholder": spec, "value": out})
    return out


# ------------------------------------------------------------------------------------------------- citations
def _nc(x: str) -> str:
    """Names stored in capitals by the registry (e.g. PATTERSON) are shown in title case."""
    return x.title() if len(x) > 1 and x.isupper() else x


def _surname(a: str) -> str:
    return _nc(a.split(",")[0].strip() if "," in a else a.strip().split(" ")[-1])


def cite_label(key: str, narrative: bool) -> str:
    r = VER[key]
    au = r["authors"]
    sn = [_surname(a) for a in au]
    if len(sn) == 1:
        s = sn[0]
    elif len(sn) == 2:
        s = f"{sn[0]} and {sn[1]}"
    else:
        s = f"{sn[0]} et al."
    return f"{s} ({r['year']})" if narrative else f"{s}, {r['year']}"


def initials(a: str) -> str:
    if "," in a:
        fam, _, giv = a.partition(",")
    else:
        parts = a.strip().split(" ")
        fam, giv = parts[-1], " ".join(parts[:-1])
    ini = " ".join(p[0].upper() + "." for p in re.split(r"[ \-\.]+", giv.strip()) if p)
    return f"{_nc(fam.strip())}, {ini}".strip().rstrip(",")


def reference_entry(key: str) -> str:
    r = VER[key]
    au = [initials(a) for a in r["authors"]]
    if len(au) > 10:
        au = au[:10] + ["et al."]
    if len(au) > 1 and au[-1] != "et al.":
        names = ", ".join(au[:-1]) + ", and " + au[-1]
    else:
        names = ", ".join(au)
    t = (r.get("title") or "").rstrip(".")
    cont = r.get("container") or ""
    vol = f" {r['volume']}" if r.get("volume") else ""
    pg = f", {r['pages'].replace('-', '–')}" if r.get("pages") else ""
    doi = (r.get("doi") or "").replace("https://doi.org/", "")
    s = f"{names} ({r['year']}). {t}."
    if cont:
        s += f" *{cont}*{vol}{pg}."
    if doi:
        s += f" doi: {doi}"
    return s


CITE_RE = re.compile(r"\[@([^\]]+)\]|(?<![\w\[])@([a-z][a-z0-9]+)")
CITED: list[str] = []


def sub_citations(text: str) -> str:
    def par(m):
        if m.group(1):
            keys = [k.strip().lstrip("@") for k in m.group(1).split(";")]
            for k in keys:
                if k not in VER or VER[k]["status"] != "VERIFIED":
                    raise KeyError(f"citation key not verified: {k}")
                CITED.append(k)
            return "(" + "; ".join(cite_label(k, False) for k in keys) + ")"
        k = m.group(2)
        if k not in VER or VER[k]["status"] != "VERIFIED":
            raise KeyError(f"citation key not verified: {k}")
        CITED.append(k)
        return cite_label(k, True)
    return CITE_RE.sub(par, text)


# ---------------------------------------------------------------------------------------------- docx helpers
def set_font(run, size=12, bold=None, italic=None, sub=False, sup=False):
    run.font.name = FONT
    run._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if sub:
        run.font.subscript = True
    if sup:
        run.font.superscript = True


TOKEN = re.compile(r"(\*\*[^*]+\*\*|\*[^*\s][^*]*\*|_\{[^}]*\}|\^\{[^}]*\})")


def add_inline(p, text: str, size=12, bold=False, italic=False):
    for tok in TOKEN.split(text):
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**") and len(tok) > 4:
            set_font(p.add_run(tok[2:-2]), size, True, italic)
        elif tok.startswith("*") and tok.endswith("*") and len(tok) > 2:
            set_font(p.add_run(tok[1:-1]), size, bold, True)
        elif tok.startswith("_{"):
            set_font(p.add_run(tok[2:-1]), size, bold, italic, sub=True)
        elif tok.startswith("^{"):
            set_font(p.add_run(tok[2:-1]), size, bold, italic, sup=True)
        else:
            set_font(p.add_run(tok), size, bold, italic)


def para(doc, text="", size=12, bold=False, italic=False, align=None, space_after=6, keep_next=False, style=None):
    p = doc.add_paragraph(style=style)
    pf = p.paragraph_format
    pf.space_after, pf.space_before, pf.line_spacing = Pt(space_after), Pt(0), 1.0
    pf.keep_with_next = keep_next
    if align:
        p.alignment = align
    if text:
        add_inline(p, text, size, bold, italic)
    return p


def add_page_number_footer(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for kind, txt in (("begin", None), (None, "PAGE"), ("end", None)):
        r = p.add_run()
        set_font(r, 10)
        if kind:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), kind)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = txt
        r._r.append(el)


def add_line_numbers(section):
    ln = OxmlElement("w:lnNumType")
    ln.set(qn("w:countBy"), "1")
    ln.set(qn("w:restart"), "continuous")
    ln.set(qn("w:distance"), "360")
    section._sectPr.append(ln)


def shade(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def set_cell_border(table):
    tbl = table._tbl
    tblPr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "bottom"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "8")
        el.set(qn("w:color"), "000000")
        borders.append(el)
    el = OxmlElement("w:insideH")
    el.set(qn("w:val"), "single")
    el.set(qn("w:sz"), "2")
    el.set(qn("w:color"), "BBBBBB")
    borders.append(el)
    tblPr.append(borders)


def add_table(doc, csv: str, colspec: list[tuple[str, str, str]], caption: str, number: int):
    df = pd.read_csv(TABLES / f"{csv}.csv")
    cap = para(doc, "", space_after=4, keep_next=True)
    add_inline(cap, f"**Table {PREFIX}{number}.** {caption}", 10)
    t = doc.add_table(rows=1, cols=len(colspec))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_cell_border(t)
    for j, (_, head, _) in enumerate(colspec):
        c = t.rows[0].cells[j]
        c.text = ""
        add_inline(c.paragraphs[0], head, 9, bold=True)
        shade(c, "EDEDED")
    for _, row in df.iterrows():
        cells = t.add_row().cells
        for j, (col, _, f) in enumerate(colspec):
            v = row[col]
            s = "" if pd.isna(v) else (format(v, f) if f and not isinstance(v, str) else str(v))
            cells[j].text = ""
            add_inline(cells[j].paragraphs[0], s, 9)
    total = 160.0
    pad = 4.2
    needs = []
    for col, head, f in colspec:
        vals = [len(str(x)) if isinstance(x, str) else (len(format(x, f)) if f and not pd.isna(x) else 4) for x in df[col].tolist()]
        body = min(1.6 * max(vals + [3]), 45.0)
        words = [w for w in re.split(r"[\s/-]+", head) if w] or [head]
        hd = 1.8 * max(len(w) for w in words)
        needs.append(max(body, hd) + pad)
    is_text = [bool(df[col].map(lambda x: isinstance(x, str)).any()) for col, _, _ in colspec]
    if sum(needs) <= total:
        widths = [total * x / sum(needs) for x in needs]
    else:
        # keep numeric columns at their natural width; text columns wrap and absorb the shortfall
        fixed = sum(n for n, tx in zip(needs, is_text) if not tx)
        flex = sum(n for n, tx in zip(needs, is_text) if tx)
        avail = max(total - fixed, 18.0 * sum(is_text))
        widths = [(n * avail / flex if tx else n) for n, tx in zip(needs, is_text)]
        widths = [w * total / sum(widths) for w in widths] if sum(widths) > total else widths
    t.autofit = False
    for j, col in enumerate(t.columns):
        col.width = Mm(widths[j])
    for r in t.rows:
        for j, c in enumerate(r.cells):
            c.width = Mm(widths[j])
    for r in t.rows:
        for c in r.cells:
            for p in c.paragraphs:
                p.paragraph_format.space_after = Pt(1)
                p.paragraph_format.line_spacing = 1.0
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    for i, r in enumerate(t.rows):
        trPr = r._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        if i == 0:
            trPr.append(OxmlElement("w:tblHeader"))
    para(doc, "", space_after=8)
    return t


def add_figure(doc, fname: str, width_mm: float, caption: str, number: int):
    f = FIGS / fname
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(f), width=Mm(width_mm))
    cap = para(doc, "", space_after=10)
    add_inline(cap, f"**Figure {PREFIX}{number}.** {caption}", 10)


# -------------------------------------------------------------------------------------------------- the build
def check_cross_references(text: str, n_fig: int, n_tab: int) -> None:
    """Every 'Figure N' / 'Table N' mentioned in the text must exist, and every figure/table must be mentioned."""
    body = re.sub(r"<<(FIGURE|TABLE)[^>]*>>", "", text)
    for kind, n in (("Figure", n_fig), ("Table", n_tab)):
        cited = {int(m) for m in re.findall(rf"{kind}s? (\d+)", body)}
        cited |= {int(m) for grp in re.findall(rf"{kind}s? (\d+(?:[,–-]\d+)*)", body) for m in re.findall(r"\d+", grp)}
        bad = sorted(c for c in cited if c < 1 or c > n)
        missing = [i for i in range(1, n + 1) if i not in cited]
        if bad or missing:
            raise ValueError(f"{kind} cross-reference problem: mentioned but not defined {bad}; defined but not mentioned {missing}")


def parse_source(text: str):
    blocks, cur = [], []
    for line in text.split("\n"):
        if not line.strip():
            if cur:
                blocks.append("\n".join(cur))
                cur = []
        else:
            cur.append(line)
    if cur:
        blocks.append("\n".join(cur))
    return blocks


def main() -> None:
    if MODE == "full":
        parts = sorted((ROOT / "manuscript" / "source" / "parts").glob("*.md"))
        text = "\n\n".join(p.read_text().strip() for p in parts)
        SRC.write_text(text + "\n")
    else:
        text = SRC.read_text()
    failures: list[str] = []

    def _safe(m):
        try:
            return resolve_number(m.group(1))
        except Exception as e:   # collect every failing placeholder, report together
            failures.append(f"{{{{{m.group(1)}}}}} -> {type(e).__name__}: {e}")
            return "?"

    text = re.sub(r"\{\{([^}]+)\}\}", _safe, text)
    if failures:
        raise ValueError(f"{len(failures)} placeholder(s) failed:\n  " + "\n  ".join(failures))
    for bad in ("TODO", "TBD", "FIXME", "XXX", "{{", "}}", "nan%", " nan "):
        if bad in text:
            raise ValueError(f"unfinished text marker in manuscript source: {bad!r}")
    blocks = parse_source(text)
    doc = Document()
    sec = doc.sections[0]
    sec.orientation = WD_ORIENT.PORTRAIT
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    sec.left_margin = sec.right_margin = Mm(25)
    sec.top_margin = sec.bottom_margin = Mm(25)
    add_page_number_footer(sec)
    add_line_numbers(sec)
    doc.styles["Normal"].font.name = FONT
    doc.styles["Normal"].font.size = Pt(12)

    tables, figures = [], []
    n_words = 0
    in_body = False
    title = ""
    for b in blocks:
        if b.startswith("# "):
            title = b[2:].strip()
            para(doc, sub_citations(title), 16, bold=True, space_after=10)
        elif b.startswith("@meta"):
            for ln in b.split("\n")[1:]:
                para(doc, sub_citations(ln), 11, space_after=3)
        elif b.startswith("@abstract"):
            para(doc, "Abstract", 14, bold=True, space_after=4, keep_next=True)
            body = sub_citations(" ".join(b.split("\n")[1:]))
            para(doc, body, 12, space_after=8)
        elif b.startswith("@keywords"):
            p = para(doc, "", space_after=8)
            add_inline(p, "**Keywords:** " + sub_citations(b.split("\n", 1)[1].strip()), 12)
        elif b.startswith("@wordcount"):
            wc_par = para(doc, "", 11, italic=True, space_after=8)   # filled at the end
        elif b.startswith("@back:"):
            in_body = False
            head, *rest = b.split("\n")
            para(doc, head[len("@back:"):].strip(), 14, bold=True, space_after=4, keep_next=True)
            if rest:
                para(doc, sub_citations(" ".join(rest)), 12, space_after=8)
        elif b.startswith("@references"):
            refs_marker = para(doc, "References", 14, bold=True, space_after=4, keep_next=True)
            refs_anchor = doc.add_paragraph()   # replaced after all citations are known
            in_body = False
        elif b.startswith("## "):
            in_body = True
            para(doc, sub_citations(b[3:].strip()), 14, bold=True, space_after=4, keep_next=True)
        elif b.startswith("### "):
            para(doc, sub_citations(b[4:].strip()), 12, bold=True, space_after=3, keep_next=True)
        elif b.startswith("#### "):
            para(doc, sub_citations(b[5:].strip()), 12, bold=True, italic=True, space_after=3, keep_next=True)
        elif b.startswith("<<FIGURE"):
            _, f, w, cap = [x.strip() for x in b.strip("<>").split("|", 3)]
            figures.append((f, float(w), sub_citations(cap)))
            if MODE == "supp":
                add_figure(doc, f, float(w), sub_citations(cap), len(figures))
        elif b.startswith("<<TABLE"):
            _, csv, spec, cap = [x.strip() for x in b.strip("<>").split("|", 3)]
            cols = [tuple(c.split(":")) if c.count(":") == 2 else (c.split(":")[0], c.split(":")[1], "") for c in spec.split(",")]
            tables.append((csv, cols, sub_citations(cap)))
            if MODE == "supp":
                add_table(doc, csv, cols, sub_citations(cap), len(tables))
        elif b.startswith("@equation"):
            body = sub_citations(b.split("\n", 1)[1].strip())
            p = para(doc, "", space_after=8, align=WD_ALIGN_PARAGRAPH.CENTER)
            add_inline(p, body, 12, italic=False)
            if in_body:
                n_words += len(re.findall(r"\w+", body))
        else:
            body = sub_citations(" ".join(b.split("\n")))
            para(doc, body, 12, space_after=6)
            if in_body:
                n_words += len(re.findall(r"\w+", re.sub(r"\([^()]*\d{4}[a-z]?\)", "", body)))
    # reference list: exactly the cited keys
    keys = sorted(set(CITED), key=lambda k: (_surname(VER[k]["authors"][0]).lower(), VER[k]["year"]))
    anchor = refs_anchor
    for k in keys:
        p = doc.add_paragraph()
        p.paragraph_format.space_after, p.paragraph_format.line_spacing = Pt(4), 1.0
        p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = Mm(8), Mm(-8)
        add_inline(p, reference_entry(k), 11)
        anchor._p.addprevious(p._p)
    anchor._p.getparent().remove(anchor._p)
    # tables (after references) then figure captions + figures
    if MODE != "supp":
        for i, (csv, cols, cap) in enumerate(tables, 1):
            add_table(doc, csv, cols, cap, i)
        for i, (f, w, cap) in enumerate(figures, 1):
            add_figure(doc, f, w, cap, i)
    if MODE == "full":
        check_cross_references(text, len(figures), len(tables))
    if "wc_par" in locals():
        add_inline(wc_par, f"Word count (main text): {n_words:,}; figures: {len(figures)}; tables: {len(tables)}.", 11, italic=True)
    cp = doc.core_properties
    cp.title = title if MODE != "supp" else "Supplementary material: " + title
    cp.author = "Bhargav Teja P N; Rajay Vedaraj I S"
    cp.last_modified_by = ""
    cp.comments = ""
    cp.subject = "Original Research, Frontiers in Plant Science"
    import datetime as _dt
    cp.created = cp.modified = _dt.datetime.now(_dt.timezone.utc).replace(tzinfo=None)
    doc.save(OUT)
    tag = "" if MODE != "supp" else "_supplement"
    (ROOT / "manuscript" / f"citation_audit{tag}.json").write_text(json.dumps(
        {"cited_keys": keys, "n_cited": len(keys), "all_verified": all(VER[k]["status"] == "VERIFIED" for k in keys),
         "dois": {k: VER[k].get("doi") for k in keys}}, indent=1))
    (ROOT / "manuscript" / f"number_audit{tag}.json").write_text(json.dumps(USED_NUMBERS, indent=1))
    print(f"wrote {OUT}  words={n_words} refs={len(keys)} figures={len(figures)} tables={len(tables)} numbers={len(USED_NUMBERS)}")
    if "--pdf" in sys.argv:
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(OUT.parent), str(OUT)], check=True,
                       capture_output=True)
        print("wrote PDF")


if __name__ == "__main__":
    main()
