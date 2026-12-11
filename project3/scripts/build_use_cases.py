"""Build the Project 3 use-case page and PDF from one source file.

    source:  project3/data/p3_use_cases.json
    writes:  project3/panels/usecases.html   (site page, #p3/usecases)
             project3/docs/p3_use_cases.pdf  (downloadable reference)

The query and pipeline code shown for each use case is read from the deliverables
(find_queries.js, aggregate_pipelines.js) by tag, so the page always shows the submitted code.
The error use cases carry their own code in the JSON: they are designed to fail and are not in
the graded files.

    python project3/scripts/build_use_cases.py      (needs: pip install reportlab)
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "project3" / "data" / "p3_use_cases.json"
DELIV = ROOT / "project3" / "deliverables"
PAGE = ROOT / "project3" / "panels" / "usecases.html"
PDF = ROOT / "project3" / "docs" / "p3_use_cases.pdf"

REQ_FIND = [("a", "$regex"), ("b", "$elemMatch"), ("c", "query on embedded documents"),
            ("d", "$ to return the matching array element"), ("e", "$nor")]
REQ_AGG = [("a", "$unwind stage"), ("b", "$group with accumulators"), ("c", "$group with $push"),
           ("d", "$project with $filter on an array"), ("e", "$project that reshapes the output")]


def step(i, n, msg):
    print(f"[{'#' * i}{'.' * (n - i)}] {i}/{n}  {msg}")


def code_by_tag():
    """Map F1..F7 and A1..A6 to their comment + statement, read from the deliverables."""
    out = {}
    for name, prefix in (("find_queries.js", "F"), ("aggregate_pipelines.js", "A")):
        text = (DELIV / name).read_text(encoding="utf-8").replace("\r\n", "\n")
        for m in re.finditer(r"(// \[(" + prefix + r"\d+)\][^\n]*\n(?://[^\n]*\n)*)(db\.tracks\.(?:find|aggregate)\(.*?\n\]?\);)", text, re.S):
            out[m.group(2)] = m.group(1) + m.group(3)
    return out


def coverage(ucs):
    """Which use cases (and their tags) cover each brief requirement, from each use case's "covers" list."""
    find_cov = {k: [] for k, _ in REQ_FIND}
    agg_cov = {k: [] for k, _ in REQ_AGG}
    for u in ucs:
        if u.get("error"):
            continue
        for c in u["covers"]:
            group, letter = c[0], c[1]
            if group == "1":
                find_cov[letter].append((u["id"], ", ".join(u["find"])))
            else:
                agg_cov[letter].append((u["id"], ", ".join(u["pipelines"])))
    return find_cov, agg_cov


def covers_text(u):
    names = {**{"1" + k: f"find ({k}) {n}" for k, n in REQ_FIND}, **{"2" + k: f"pipeline ({k}) {n}" for k, n in REQ_AGG}}
    tags = {"1": ", ".join(u["find"]), "2": ", ".join(u["pipelines"])}
    if u.get("error"):
        return ["designed to fail; not a graded command"]
    return [f"{names[c]}: {tags[c[0]]}" for c in u["covers"]]


# ----------------------------------------------------------------------------- HTML
def esc(s):
    return html.escape(s, quote=False)


def code_inline(s):
    """Escape text, then show $operators and tags in code style."""
    s = esc(s)
    return re.sub(r"(\$[A-Za-z]+|\b[FA]\d+\b|\bE[FA]\d\b|_id\b|\"[^\"]+\")", r"<code>\1</code>", s)


def dots(tags, error):
    if not tags:
        return '<td class="c"></td>'
    cls = "dot err" if error else "dot"
    return f'<td class="c"><span class="{cls}" title="{"designed to fail" if error else "covered"}"></span> <span class="tg">{", ".join(tags)}</span></td>'


def uc_card(u, code):
    kind = {"find": "queries", "pipeline": "aggregate pipelines", "both": "both"}[u["kind"]]
    badges = f'<span class="kb {u["kind"]}">{kind}</span>' + (' <span class="kb err">designed to fail</span>' if u.get("error") else "")
    req = "".join(f"<li>{code_inline(r)}</li>" for r in covers_text(u))
    blocks = []
    for t in u["find"] + u["pipelines"]:
        src = u["code"] if u.get("error") else code.get(t)
        if src:
            blocks.append(f'<details><summary><code>{t}</code> {"(designed to fail)" if u.get("error") else "from " + ("find_queries.js" if t.startswith("F") else "aggregate_pipelines.js")}</summary><pre>{esc(src)}</pre></details>')
    lesson = f'<dt>Lesson</dt><dd>{code_inline(u["lesson"])}</dd>' if u.get("lesson") else ""
    return f'''  <article class="uc{" e" if u.get("error") else ""}" id="{u["id"]}">
    <header><span class="id">{u["id"]}</span> <h3>{esc(u["title"])}</h3> {badges}</header>
    <p class="from">Adapted from Project 2 {", ".join(u["from"])} &middot; {esc(u["actor"])}</p>
    <p>{code_inline(u["statement"])}</p>
    <dl>
      <dt>Covers</dt><dd><ul>{req}</ul></dd>
      <dt>Input</dt><dd>{code_inline(u["input"])}</dd>
      <dt>Expected output</dt><dd>{code_inline(u["output"])}</dd>
      {lesson}
      <dt>MongoDB features</dt><dd>{code_inline(u["features"])}</dd>
    </dl>
    {"".join(blocks)}
  </article>'''


def build_html(data, code):
    ucs = data["useCases"]
    rows = []
    for u in ucs:
        num = u["id"].split("-")[-1]
        tail = ' <span class="kb err sm">designed to fail</span>' if u.get("error") else (' <span class="kb both sm">both</span>' if u["kind"] == "both" else "")
        trc = ' class="er"' if u.get("error") else ""
        req_cells = "".join(
            f'<td class="r{" g1" if k == "a" else ""}">{"<span class=dot></span>" if g + k in u["covers"] else ""}</td>'
            for g, reqs in (("1", REQ_FIND), ("2", REQ_AGG)) for k, _ in reqs)
        rows.append(f'      <tr{trc}><td class="n"><a href="#{u["id"]}">({num})</a></td><td class="t"><a href="#{u["id"]}">{esc(u["title"])}</a>{tail}</td>'
                    + dots(u["find"], u.get("error")) + dots(u["pipelines"], u.get("error")) + req_cells + "</tr>")
    tot = lambda g, k: sum(1 for u in ucs if g + k in u.get("covers", []))
    rows.append('      <tr class="tot"><td></td><td>use cases covering each requirement</td><td></td><td></td>' + "".join(
        f'<td class="r{" g1" if k == "a" else ""}">{tot(g, k)}</td>' for g, reqs in (("1", REQ_FIND), ("2", REQ_AGG)) for k, _ in reqs) + "</tr>")
    find_cov, agg_cov = coverage(ucs)
    nf = sorted({t for u in ucs if not u.get("error") for t in u["find"]}, key=lambda s: int(s[1:]))
    na = sorted({t for u in ucs if not u.get("error") for t in u["pipelines"]}, key=lambda s: int(s[1:]))

    def cov_rows(cov, reqs, label):
        r = []
        for k, name in reqs:
            hits = cov[k]
            ok = bool(hits)
            who = "; ".join(f'<a href="#{i}">{i}</a> ({esc(t)})' for i, t in hits) or "none"
            r.append(f'      <tr><td class="c">{"<span class=dot></span>" if ok else "<span class=miss>#_todo</span>"}</td><td>{label} ({k}) {code_inline(name)}</td><td>{who}</td></tr>')
        return "\n".join(r)

    sections = []
    for title, pick in (("Use cases for queries (requirements 1a&ndash;1e)", lambda u: u["kind"] == "find" and not u.get("error")),
                        ("Use cases for aggregate pipelines (requirements 2a&ndash;2e)", lambda u: u["kind"] == "pipeline" and not u.get("error")),
                        ("Use cases for both", lambda u: u["kind"] == "both" and not u.get("error"))):
        cards = "\n".join(uc_card(u, code) for u in ucs if pick(u))
        if not cards:
            continue
        sections.append(f'  <h2>{title}</h2>\n{cards}')
    errf = "\n".join(uc_card(u, code) for u in ucs if u.get("error") and u["kind"] == "find")
    erra = "\n".join(uc_card(u, code) for u in ucs if u.get("error") and u["kind"] == "pipeline")
    outside = "\n".join(f'      <tr><td><code>{a}</code></td><td>{esc(b)}</td><td>{code_inline(c)}</td></tr>' for a, b, c in data["outside"])
    ARROW = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 1.5v9M4 7l4 4 4-4M2.5 14h11" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Project 3 use cases</title>
<link rel="icon" href="../../assets/images/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="../../assets/images/favicon-32.png">
<link rel="stylesheet" href="../../assets/site.css?v=3f1e8bb3">
<!-- Generated by project3/scripts/build_use_cases.py from project3/data/p3_use_cases.json. Edit the JSON, not this file. -->
<style>
  table.ucmap {{ border-collapse: collapse; font-size: 15px; margin: 10px 0 6px; min-width: 760px; }}
  table.ucmap th {{ font: 600 12.5px var(--body); color: var(--ink-2); background: #f3f7fa; text-align: left; padding: 7px 12px; border-bottom: 1px solid var(--rule); }}
  table.ucmap td {{ padding: 7px 12px; border-bottom: 1px solid var(--rule); vertical-align: middle; }}
  table.ucmap td.n {{ font: 600 14px var(--mono); width: 1%; white-space: nowrap; }}
  table.ucmap td.c {{ white-space: nowrap; }}
  table.ucmap th.grp {{ text-align: center; }}
  table.ucmap th.r, table.ucmap td.r {{ text-align: center; width: 26px; padding: 7px 4px; }}
  table.ucmap .g1 {{ border-left: 1px solid var(--rule); }}
  table.ucmap tr.tot td {{ font: 600 12px var(--mono); color: var(--ink-2); background: #f8fbfd; }}
  table.ucmap td.r .dot {{ width: 10px; height: 10px; box-shadow: 0 0 0 2px #d8f0e2; }}
  .legend.reqkey {{ font-size: 12.5px; line-height: 1.6; }}
  table.ucmap tr.er td {{ background: #fff8f6; }}
  table.ucmap a, table.cov a {{ color: inherit; text-decoration: none; }}
  table.ucmap a:hover, table.cov a:hover {{ color: var(--cyan); text-decoration: underline; }}
  .dot {{ display: inline-block; width: 12px; height: 12px; border-radius: 50%; background: #2e9e5b; box-shadow: 0 0 0 3px #d8f0e2; vertical-align: -1px; }}
  .dot.err {{ background: #d6455d; box-shadow: 0 0 0 3px #fadde2; }}
  .tg {{ font: 12.5px var(--mono); color: var(--ink-2); margin-left: 4px; }}
  .miss {{ font: 700 12px var(--mono); color: #b0306a; }}
  .legend {{ font: 13px var(--body); color: var(--ink-2); margin: 4px 0 12px; }}
  .legend .dot {{ margin: 0 4px 0 10px; }}
  .kb {{ display: inline-block; font: 600 11.5px var(--mono); padding: 1px 7px; border-radius: 3px; border: 1px solid; vertical-align: 2px; }}
  .kb.find {{ color: #067fa8; border-color: #9fdcef; background: var(--cyan-wash); }}
  .kb.pipeline {{ color: #6a3fb0; border-color: #cdb9ef; background: #f5f0fd; }}
  .kb.both {{ color: #1f7a3a; border-color: #9fd3b5; background: #eef8f2; }}
  .kb.err {{ color: #b0303f; border-color: #f0b9c2; background: #fdf0f2; }}
  .kb.sm {{ font-size: 10.5px; margin-left: 6px; }}
  table.cov {{ border-collapse: collapse; font-size: 14px; margin: 8px 0; min-width: 760px; }}
  table.cov th {{ font: 600 12.5px var(--body); color: var(--ink-2); background: #f3f7fa; text-align: left; padding: 6px 10px; border-bottom: 1px solid var(--rule); }}
  table.cov td {{ padding: 6px 10px; border-bottom: 1px solid var(--rule); vertical-align: top; }}
  table.cov tr.hd td {{ background: #f2f6f9; font-weight: 600; }}
  article.uc {{ border: 1px solid var(--rule); border-left: 4px solid var(--cyan); border-radius: 6px; padding: 12px 18px; margin: 12px 0; max-width: 1100px; }}
  article.uc.e {{ border-left-color: #d6455d; background: #fffafa; }}
  article.uc header {{ display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap; }}
  article.uc h3 {{ margin: 0; font-size: 17px; }}
  article.uc .id {{ font: 600 13px var(--mono); color: var(--cyan); }}
  article.uc .from {{ font-size: 13px; color: var(--ink-2); margin: 2px 0 8px; }}
  article.uc p {{ max-width: none; }}
  article.uc dl {{ display: grid; grid-template-columns: 150px 1fr; gap: 4px 14px; margin: 8px 0; font-size: 14.5px; }}
  article.uc dt {{ font-weight: 600; color: var(--ink-2); }}
  article.uc dd {{ margin: 0; }}
  article.uc dd ul {{ margin: 0; padding-left: 18px; }}
  article.uc details {{ margin: 6px 0; }}
  article.uc summary {{ cursor: pointer; font-size: 13.5px; color: var(--cyan); }}
  article.uc pre {{ font: 12.5px/1.45 var(--mono); background: #f6f8fa; border: 1px solid var(--rule); padding: 10px 12px; overflow: auto; }}
  .dlbig svg {{ width: 16px; height: 16px; margin-right: 8px; vertical-align: -3px; }}
</style>
</head>
<body>
<div class="panel wide">
  <h1>Use cases</h1>
  <p class="group-line">Project 3 &middot; the Project 2 use cases adapted to the <code>tracks</code> aggregate &middot; {data["updated"]}</p>

  <table class="ucmap">
    <thead>
      <tr><th rowspan="2">(n)</th><th rowspan="2">Use case</th><th rowspan="2">Queries (<code>find</code>)</th><th rowspan="2">Aggregate pipelines</th>
          <th colspan="5" class="grp g1">1 &middot; find requirements</th><th colspan="5" class="grp g1">2 &middot; pipeline requirements</th></tr>
      <tr><th class="r g1">a</th><th class="r">b</th><th class="r">c</th><th class="r">d</th><th class="r">e</th><th class="r g1">a</th><th class="r">b</th><th class="r">c</th><th class="r">d</th><th class="r">e</th></tr>
    </thead>
    <tbody>
{chr(10).join(rows)}
    </tbody>
  </table>
  <p class="legend"><span class="dot"></span>covered by a graded query or pipeline <span class="dot err"></span>designed to throw an error (in a labelled section that runs and reports the error, approved by the instructor)</p>
  <p class="legend reqkey"><b>1</b> find: (a) <code>$regex</code> &middot; (b) <code>$elemMatch</code> &middot; (c) query on embedded documents &middot; (d) <code>$</code> returns the matching array element &middot; (e) <code>$nor</code><br>
     <b>2</b> pipelines: (a) <code>$unwind</code> &middot; (b) <code>$group</code> with accumulators &middot; (c) <code>$group</code> with <code>$push</code> &middot; (d) <code>$project</code> with <code>$filter</code> on an array &middot; (e) <code>$project</code> that reshapes the output</p>

  <div class="toolbar">
    <a class="btn primary dlbig" href="../docs/p3_use_cases.pdf" download>{ARROW}Download the use cases (p3_use_cases.pdf)</a>
    <a class="btn" href="../docs/p3_use_cases.pdf" target="_blank" rel="noopener">Open the PDF</a>
    <a class="btn" href="../data/p3_use_cases.json" download>Download the source (JSON)</a>
  </div>

  <div class="prose">
  <p>Seven use cases serve the brief&rsquo;s find requirements (1a&ndash;1e) and seven serve the pipeline requirements (2a&ndash;2e), one graded command each: 7 queries and 7 pipelines, the top of the brief&rsquo;s 5&ndash;7. A use case may cover requirements in both groups; none does yet. All 14 are adapted from Project 2 use cases; eight Project 2 use cases need data outside the aggregate, fully or in part, and are listed at the end. Every expected output below comes from running the submitted files on MongoDB 8.0 against <code>collection.json</code>.</p>
  </div>

  <h2>Brief requirements, by use case</h2>
  <table class="cov">
    <thead><tr><th></th><th>Requirement</th><th>Covered by</th></tr></thead>
    <tbody>
      <tr class="hd"><td></td><td colspan="2">Requirements for find queries</td></tr>
      <tr><td class="c"><span class="dot"></span></td><td>5&ndash;7 <code>find</code> queries, each with a filter and a projection</td><td>{len(nf)}: {", ".join(nf)}</td></tr>
{cov_rows(find_cov, REQ_FIND, "find")}
      <tr class="hd"><td></td><td colspan="2">Requirements for aggregate pipelines</td></tr>
      <tr><td class="c"><span class="dot"></span></td><td>5&ndash;7 pipelines, at least 2 stages each (not counting <code>$limit</code>, <code>$skip</code>, <code>$sort</code>)</td><td>{len(na)}: {", ".join(na)}; A3, A5 and A6 have 2 counted stages, the others 3 or 4</td></tr>
{cov_rows(agg_cov, REQ_AGG, "pipeline")}
      <tr class="hd"><td></td><td colspan="2">Designed to fail (two per file)</td></tr>
      <tr><td class="c"><span class="dot err"></span></td><td><code>find_queries.js</code></td><td><a href="#P3-UC-15">P3-UC-15</a> (EF1), <a href="#P3-UC-16">P3-UC-16</a> (EF2)</td></tr>
      <tr><td class="c"><span class="dot err"></span></td><td><code>aggregate_pipelines.js</code></td><td><a href="#P3-UC-17">P3-UC-17</a> (EA1), <a href="#P3-UC-18">P3-UC-18</a> (EA2)</td></tr>
    </tbody>
  </table>
  <p class="note">The four error cases sit in a labelled section at the end of <code>find_queries.js</code> and <code>aggregate_pipelines.js</code>. They run with the file: each is wrapped in <code>designedToFail()</code>, which catches the error and prints a three-line block (<code>** [failure test - designed to fail] **</code>, then <code>(error code)===&gt;&lt;tag&gt; (&lt;use case&gt;): error &lt;code&gt;</code>, then <code>(error status)==&gt;(as expected): &lt;message&gt;</code>), so the script carries on and the graded commands are unaffected. Approved by the INFO 579 instructor, provided they are explicitly labelled.</p>

{chr(10).join(sections)}

  <h2>Use cases designed to throw errors</h2>
  <p class="note">Each one fails on purpose, with the exact MongoDB 8.0 error, and says what the working version does instead. They run in a labelled section at the end of each file and report their error on the terminal; the INFO 579 instructor approved including them, explicitly labelled.</p>
  <figure style="margin:14px 0 18px;max-width:420px"><img src="../design/img/bug_vs_feature.png" alt="Cartoon: a plain bug labelled BUG beside the same bug in a suit labelled FEATURE" style="width:100%;height:auto;border:1px solid var(--rule);border-radius:6px;background:#fff"><figcaption style="font-size:13px;color:var(--ink-2);margin-top:6px">Feature, not a bug: these four commands fail on purpose. Each runs, fails with the stated MongoDB error, and is reported on the terminal as <code>** [failure test - designed to fail] **</code>.</figcaption></figure>
  <h3 class="sub">In <code>find_queries.js</code></h3>
{errf}
  <h3 class="sub">In <code>aggregate_pipelines.js</code></h3>
{erra}

  <h2>Project 2 use cases outside the boundary, fully or in part</h2>
  <table class="cov">
    <thead><tr><th>Project 2</th><th>Use case</th><th>Why it is outside</th></tr></thead>
    <tbody>
{outside}
    </tbody>
  </table>
  <p class="note">Generated by <code>python project3/scripts/build_use_cases.py</code> from <code>project3/data/p3_use_cases.json</code>.</p>
</div>
</body>
</html>
'''


# ----------------------------------------------------------------------------- PDF
def build_pdf(data, code):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    ss = getSampleStyleSheet()
    INK, DIM, RULE, WASH = colors.HexColor("#0f1b26"), colors.HexColor("#4a5a68"), colors.HexColor("#cfd9e2"), colors.HexColor("#f3f7fa")
    GREEN, RED = colors.HexColor("#2e9e5b"), colors.HexColor("#d6455d")
    H1 = ParagraphStyle("H1", parent=ss["Heading1"], fontSize=17, leading=21, textColor=INK, spaceAfter=2)
    SUB = ParagraphStyle("SUB", parent=ss["BodyText"], fontSize=9.5, textColor=DIM, spaceAfter=8)
    H2 = ParagraphStyle("H2", parent=ss["Heading2"], fontSize=13, leading=16, textColor=INK, spaceBefore=10, spaceAfter=4)
    H3 = ParagraphStyle("H3", parent=ss["Heading3"], fontSize=11.5, leading=14, textColor=INK, spaceBefore=4, spaceAfter=2)
    BODY = ParagraphStyle("BODY", parent=ss["BodyText"], fontSize=11, leading=14.5, textColor=INK, spaceAfter=4)
    SMALL = ParagraphStyle("SMALL", parent=BODY, fontSize=9.5, leading=12.5)
    CELL = ParagraphStyle("CELL", parent=ss["BodyText"], fontSize=9, leading=11.5, textColor=INK)
    MONO = ParagraphStyle("MONO", parent=CELL, fontName="Courier", fontSize=7.8, leading=9.6)

    def p(s, st=BODY):
        return Paragraph(esc(s).replace("\n", "<br/>"), st)

    def grid(rows, widths, head=True):
        t = Table(rows, colWidths=widths, repeatRows=1 if head else 0)
        st = [("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
              ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]
        if head:
            st += [("BACKGROUND", (0, 0), (-1, 0), WASH), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
        t.setStyle(TableStyle(st))
        return t

    ucs = data["useCases"]
    story = [Paragraph("CROSSFADE &middot; Project 3 use cases", H1),
             Paragraph(f"INFO 579 &middot; info579_group_1 (Herling, Nathan; Pabari, Nidhi Nilesh) &middot; {data['updated']}", SUB),
             p("The Project 2 use cases adapted to the tracks aggregate. Each use case gives its statement, the brief "
               "requirements it covers, its input and expected output, and the MongoDB features it uses. Expected outputs "
               "come from running the submitted files on MongoDB 8.0 against collection.json. Four use cases are designed "
               "to throw errors; they run in a labelled section at the end of each file, each printing a block headed \"** [failure test - designed to fail] **\" "
               "with its error code (approved by the instructor), and are not graded commands.")]

    from reportlab.graphics.shapes import Circle, Drawing

    def disc(err):
        d = Drawing(9, 9)
        d.add(Circle(4.5, 4.5, 3.6, fillColor=RED if err else GREEN, strokeColor=None))
        return d

    def dot(tags, err):
        if not tags:
            return ""
        t = Table([[disc(err), Paragraph(", ".join(tags), CELL)]], colWidths=[0.16 * inch, None])
        t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                               ("RIGHTPADDING", (0, 0), (-1, -1), 2), ("TOPPADDING", (0, 0), (-1, -1), 0),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
        return t
    letters = [(g, k) for g, reqs in (("1", REQ_FIND), ("2", REQ_AGG)) for k, _ in reqs]
    HC = ParagraphStyle("HC", parent=CELL, fontName="Helvetica-Bold", alignment=1)
    rows = [[Paragraph("(n)", CELL), Paragraph("Use case", CELL), Paragraph("find", CELL), Paragraph("pipeline", CELL),
             Paragraph("1 find", HC)] + [""] * 4 + [Paragraph("2 pipelines", HC)] + [""] * 4,
            ["", "", "", ""] + [Paragraph(k, HC) for _, k in letters]]
    for u in ucs:
        title = esc(u["title"]) + (" <i>(designed to fail)</i>" if u.get("error") else (" <i>(both)</i>" if u["kind"] == "both" else ""))
        rows.append([Paragraph(u["id"].split("-")[-1], CELL), Paragraph(title, CELL), dot(u["find"], u.get("error")), dot(u["pipelines"], u.get("error"))]
                    + [disc(False) if g + k in u["covers"] else "" for g, k in letters])
    glance = Table(rows, colWidths=[0.32 * inch, 2.75 * inch, 0.62 * inch, 0.68 * inch] + [0.26 * inch] * 10, repeatRows=2)
    glance.setStyle(TableStyle([
        ("SPAN", (0, 0), (0, 1)), ("SPAN", (1, 0), (1, 1)), ("SPAN", (2, 0), (2, 1)), ("SPAN", (3, 0), (3, 1)),
        ("SPAN", (4, 0), (8, 0)), ("SPAN", (9, 0), (13, 0)),
        ("BACKGROUND", (0, 0), (-1, 1), WASH), ("LINEBELOW", (0, 1), (-1, -1), 0.4, RULE),
        ("LINEBEFORE", (4, 0), (4, -1), 0.4, RULE), ("LINEBEFORE", (9, 0), (9, -1), 0.4, RULE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("ALIGN", (4, 0), (-1, -1), "CENTER"),
        ("LEFTPADDING", (4, 0), (-1, -1), 1), ("RIGHTPADDING", (4, 0), (-1, -1), 1),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]))
    legend = Table([[disc(False), Paragraph("covered by a graded query or pipeline", SMALL), disc(True), Paragraph("designed to throw an error", SMALL)]],
                   colWidths=[0.18 * inch, 2.6 * inch, 0.18 * inch, 2.6 * inch], hAlign="LEFT")
    legend.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    reqkey = Paragraph("<b>1</b> find: (a) $regex, (b) $elemMatch, (c) query on embedded documents, (d) $ returns the matching array element, "
                       "(e) $nor. <b>2</b> pipelines: (a) $unwind, (b) $group with accumulators, (c) $group with $push, "
                       "(d) $project with $filter on an array, (e) $project that reshapes the output.", SMALL)
    story += [Paragraph("Use cases at a glance", H2), glance,
              legend, reqkey]

    find_cov, agg_cov = coverage(ucs)
    nf = sorted({t for u in ucs if not u.get("error") for t in u["find"]}, key=lambda x: int(x[1:]))
    na = sorted({t for u in ucs if not u.get("error") for t in u["pipelines"]}, key=lambda x: int(x[1:]))
    crow = [[Paragraph(h, CELL) for h in ("Requirement", "Covered by")]]
    crow.append([Paragraph("<b>find</b>: 5-7 queries with filter and projection", CELL), Paragraph(f"{len(nf)}: {nf[0]}-{nf[-1]}", CELL)])
    for k, name in REQ_FIND:
        crow.append([Paragraph(f"find ({k}) {esc(name)}", CELL), Paragraph("; ".join(f"{i} ({esc(t)})" for i, t in find_cov[k]) or "none", CELL)])
    crow.append([Paragraph("<b>pipelines</b>: 5-7, at least 2 counted stages each", CELL), Paragraph(f"{len(na)}: {na[0]}-{na[-1]}; A3, A5 and A6 have 2 counted stages, the others 3 or 4", CELL)])
    for k, name in REQ_AGG:
        crow.append([Paragraph(f"pipeline ({k}) {esc(name)}", CELL), Paragraph("; ".join(f"{i} ({esc(t)})" for i, t in agg_cov[k]) or "none", CELL)])
    crow.append([Paragraph("designed to fail: find_queries.js", CELL), Paragraph("P3-UC-08 (EF1), P3-UC-09 (EF2)", CELL)])
    crow.append([Paragraph("designed to fail: aggregate_pipelines.js", CELL), Paragraph("P3-UC-10 (EA1), P3-UC-11 (EA2)", CELL)])
    story += [Paragraph("Brief requirements, by use case", H2), grid(crow, [3.0 * inch, 4.0 * inch])]

    groups = [("Use cases for queries", lambda u: u["kind"] == "find" and not u.get("error")),
              ("Use cases for aggregate pipelines", lambda u: u["kind"] == "pipeline" and not u.get("error")),
              ("Use cases for both", lambda u: u["kind"] == "both" and not u.get("error")),
              ("Use cases designed to throw errors", lambda u: u.get("error"))]
    for gtitle, pick in groups:
        story.append(Paragraph(gtitle, H2))
        for u in ucs:
            if not pick(u):
                continue
            kv = [["Adapted from", "Project 2 " + ", ".join(u["from"])], ["Actor", u["actor"]],
                  ["Covers", "\n".join(covers_text(u))], ["Input", u["input"]], ["Expected output", u["output"]]]
            if u.get("lesson"):
                kv.append(["Lesson", u["lesson"]])
            kv += [["MongoDB features", u["features"]], ["Code", ", ".join(u["find"] + u["pipelines"])]]
            t = grid([[Paragraph(f"<b>{esc(a)}</b>", CELL), p(b, CELL)] for a, b in kv], [1.3 * inch, 5.7 * inch], head=False)
            block = [Paragraph(f'{u["id"]} &middot; {esc(u["title"])}' + (' <font color="#d6455d">(designed to fail)</font>' if u.get("error") else ""), H3),
                     p(u["statement"], SMALL), t]
            if u.get("error"):
                block.append(Paragraph(esc(u["code"]).replace("\n", "<br/>").replace("  ", "&nbsp;&nbsp;"), MONO))
            block.append(Spacer(1, 6))
            story.append(KeepTogether(block))

    out = [[Paragraph(h, CELL) for h in ("Project 2", "Use case", "Why it is outside")]]
    out += [[Paragraph(a, CELL), p(b, CELL), p(c, CELL)] for a, b, c in data["outside"]]
    story += [Paragraph("Project 2 use cases outside the boundary, fully or in part", H2), grid(out, [0.75 * inch, 2.6 * inch, 3.65 * inch])]

    PDF.parent.mkdir(parents=True, exist_ok=True)
    SimpleDocTemplate(str(PDF), pagesize=letter, leftMargin=0.75 * inch, rightMargin=0.75 * inch,
                      topMargin=0.7 * inch, bottomMargin=0.7 * inch, title="CROSSFADE Project 3 use cases",
                      author="info579_group_1").build(story)


def main():
    step(1, 4, f"reading {SRC.relative_to(ROOT)}")
    data = json.loads(SRC.read_text(encoding="utf-8"))
    step(2, 4, "reading query and pipeline code from the deliverables")
    code = code_by_tag()
    need = {t for u in data["useCases"] if not u.get("error") for t in u["find"] + u["pipelines"]}
    missing = sorted(need - set(code))
    if missing:
        sys.exit(f"[stop] tags not found in the deliverables: {missing}")
    step(3, 4, f"writing {PAGE.relative_to(ROOT)}")
    PAGE.write_text(build_html(data, code).replace("\n", "\r\n"), encoding="utf-8", newline="")
    step(4, 4, f"writing {PDF.relative_to(ROOT)}")
    build_pdf(data, code)
    print(f"[done] {len(data['useCases'])} use cases, {len(code)} tagged statements; page and PDF written")


if __name__ == "__main__":
    main()
