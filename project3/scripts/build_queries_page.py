"""Build the Project 3 queries page from the graded files themselves.

    reads:   project3/deliverables/find_queries.js, aggregate_pipelines.js, project3/data/p3_use_cases.json
    writes:  project3/panels/queries.html   (site page, #p3/queries)

Every command is shown exactly as it is in the file (comment and code), with its use case, the brief
requirements it covers and its expected result, so the page cannot drift from what is submitted.

    python project3/scripts/build_queries_page.py
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DELIV = ROOT / "project3" / "deliverables"
SRC = ROOT / "project3" / "data" / "p3_use_cases.json"
PAGE = ROOT / "project3" / "panels" / "queries.html"
ERR_MARK = "// DESIGNED TO FAIL"     # opens the labelled designed-to-fail section at the end of each file
REQ = {"1": {"a": "$regex", "b": "$elemMatch", "c": "embedded documents", "d": "positional $", "e": "$nor"},
       "2": {"a": "$unwind", "b": "$group + accumulators", "c": "$group + $push", "d": "$filter in $project", "e": "reshaping $project"}}


BUGFIG = ('  <figure class="bug"><img src="../design/img/bug_vs_feature.png" alt="Cartoon: a plain bug labelled BUG '
          'beside the same bug in a suit labelled FEATURE"><figcaption>Feature, not a bug. These commands fail on purpose: '
          'each is wrapped in <code>designedToFail()</code>, which catches the error and prints a three-line block: '
          '<code>** [failure test - designed to fail] **</code>, <code>(error code)===&gt;&lt;tag&gt; (&lt;use case&gt;): error &lt;code&gt;</code>, '
          '<code>(error status)==&gt;(as expected): &lt;message&gt;</code>. '
          'They are not graded commands.</figcaption></figure>')


def esc(s):
    return html.escape(s, quote=False)


def commands(name, prefix):
    text = (DELIV / name).read_text(encoding="utf-8").replace("\r\n", "\n")
    cut = text.find(ERR_MARK)
    graded, errs = (text, "") if cut < 0 else (text[:cut], text[text.rfind("// ====", 0, cut):])
    live = re.sub(r"/\*.*?\*/", "", graded, flags=re.S)
    out = []
    for m in re.finditer(r"(// \[(" + prefix + r"\d+)\][^\n]*\n(?://[^\n]*\n)*)(db\.tracks\.(?:find|aggregate)\(.*?\n\]?\);)", live, re.S):
        out.append((m.group(2), m.group(1) + m.group(3)))
    return out, errs.strip("\n")


def main():
    data = json.loads(SRC.read_text(encoding="utf-8"))
    by_tag = {t: u for u in data["useCases"] for t in u["find"] + u["pipelines"]}
    print("[#..] 1/3  reading the two query files")
    sections = []
    for name, prefix, group, title in (("find_queries.js", "F", "1", "Task 3 &middot; find queries"),
                                       ("aggregate_pipelines.js", "A", "2", "Task 4 &middot; aggregate pipelines")):
        cmds, err = commands(name, prefix)
        missing = [t for t, _ in cmds if t not in by_tag]
        if missing:
            sys.exit(f"[stop] {name}: no use case for {missing}")
        # coverage matrix
        head = "".join(f"<th>({k})<br><span>{esc(v)}</span></th>" for k, v in REQ[group].items())
        rows = []
        for t, _ in cmds:
            u = by_tag[t]
            cells = "".join(f'<td class="c">{"<span class=dot></span>" if group + k in u["covers"] else ""}</td>' for k in REQ[group])
            rows.append(f'<tr><td><a href="#{t}"><code>{t}</code></a></td><td>{u["id"]} &middot; {esc(u["title"])}</td>{cells}</tr>')
        tot = "".join(f'<td class="c">{sum(1 for t, _ in cmds if group + k in by_tag[t]["covers"])}</td>' for k in REQ[group])
        cards = []
        for t, src in cmds:
            u = by_tag[t]
            chips = "".join(f'<span class="req">{group}({c[1]})</span>' for c in u["covers"])
            cards.append(f'''  <div class="q" id="{t}">
    <h3><span class="id">{t}</span>{esc(u["title"])} {chips}</h3>
    <p class="meta">{u["id"]} &middot; adapted from Project 2 {", ".join(u["from"])} &middot; <a href="../../index.html#p3/usecases" target="_top">use case</a></p>
    <p class="meta"><b>Expected:</b> {esc(u["output"])}</p>
    <pre>{esc(src)}</pre>
  </div>''')
        errblock = (f'  <details class="err" open><summary>Designed to fail: the labelled section at the end of <code>{name}</code> '
                    f'(runs with the file and reports each error; approved by the instructor)</summary>\n{BUGFIG}\n'
                    f'<pre>{esc(err)}</pre></details>') if err else ""
        sections.append(f'''  <h2>{title}: <code>{name}</code> <a class="dl" href="../deliverables/{name}" download>download</a> <a class="dl" href="../deliverables/{name}" target="_blank" rel="noopener">open</a></h2>
  <table class="cov">
    <thead><tr><th>Tag</th><th>Use case</th>{head}</tr></thead>
    <tbody>
      {chr(10).join("      " + r for r in rows).strip()}
      <tr class="tot"><td></td><td>commands covering each requirement</td>{tot}</tr>
    </tbody>
  </table>
{chr(10).join(cards)}
{errblock}''')
    print("[##.] 2/3  writing the page")
    page = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Queries and pipelines</title>
<link rel="icon" href="../../assets/images/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="../../assets/images/favicon-32.png">
<link rel="stylesheet" href="../../assets/site.css?v=3f1e8bb3">
<!-- Generated by project3/scripts/build_queries_page.py from the graded files. Edit the files, then rebuild. -->
<style>
  .q {{ border: 1px solid var(--rule); border-left: 4px solid var(--cyan); border-radius: 6px; padding: 12px 16px; margin: 12px 0; max-width: 1150px; }}
  .q h3 {{ margin: 0 0 4px; font: 600 16px var(--body); }}
  .q h3 .id {{ font-family: var(--mono); color: var(--cyan); margin-right: 8px; }}
  .q .meta {{ font-size: 13.5px; color: var(--ink-2); margin: 3px 0; max-width: none; }}
  .q pre, details.err pre {{ margin: 8px 0 4px; font: 12.5px/1.5 var(--mono); background: #f6f8fa; border: 1px solid var(--rule); padding: 10px 12px; overflow: auto; }}
  .req {{ display: inline-block; font: 11.5px var(--mono); padding: 0 6px; margin-left: 4px; border-radius: 3px; color: #067fa8; border: 1px solid #9fdcef; background: var(--cyan-wash); vertical-align: 2px; }}
  table.cov {{ border-collapse: collapse; font-size: 14px; margin: 10px 0; }}
  table.cov th, table.cov td {{ border: 1px solid var(--rule); padding: 5px 10px; }}
  table.cov th {{ background: #f3f7fa; font: 600 12.5px var(--body); color: var(--ink-2); text-align: center; }}
  table.cov th span {{ font: 400 11px var(--body); }}
  table.cov td.c {{ text-align: center; }}
  table.cov tr.tot td {{ font: 600 12.5px var(--mono); color: var(--ink-2); background: #f8fbfd; }}
  .dot {{ display: inline-block; width: 11px; height: 11px; border-radius: 50%; background: #2e9e5b; }}
  a.dl {{ font: 12.5px var(--mono); margin-left: 8px; }}
  details.err {{ max-width: 1150px; margin: 14px 0 24px; border: 1px solid #f0b9c2; border-radius: 6px; padding: 8px 14px; background: #fffafa; }}
  details.err summary {{ cursor: pointer; color: #b0303f; font-size: 14px; }}
  figure.bug {{ margin: 12px 0 8px; max-width: 380px; }}
  figure.bug img {{ width: 100%; height: auto; border: 1px solid var(--rule); border-radius: 6px; background: #fff; }}
  figure.bug figcaption {{ font-size: 13px; color: var(--ink-2); margin-top: 6px; }}
</style>
</head>
<body>
<div class="panel wide">
  <h1>Queries and pipelines</h1>
  <p class="group-line">Project 3 &middot; Tasks 3 and 4 &middot; the graded files, as submitted &middot; {data["updated"]}</p>
  <p class="lede">Every command from <code>find_queries.js</code> and <code>aggregate_pipelines.js</code>, shown exactly as it is in the file, with its use case, the brief requirements it covers and the result it returns on the Project 1 sample data. One command per use case.</p>
{chr(10).join(sections)}
  <p class="note">Generated by <code>python project3/scripts/build_queries_page.py</code>. The tests on the <a href="../../index.html#p3/tests" target="_top">Tests</a> page check that these files and the use cases agree.</p>
</div>
</body>
</html>
'''
    PAGE.write_text(page.replace("\n", "\r\n"), encoding="utf-8", newline="")
    print(f"[###] 3/3  done: {PAGE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
