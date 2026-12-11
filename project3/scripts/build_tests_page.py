"""Build the Project 3 tests page and test kit.

    writes:  project3/panels/tests.html        (site page, #p3/tests)
             project3/tests/p3_test_kit.zip     (tests + every input in one flat folder)

The list of tests comes from pytest itself (`pytest --collect-only`), so the page always shows
the tests that exist; every test function must have a description in DESCR below, or the build
stops. The planted bugs and the validator rules are read from the test files.

    python project3/scripts/build_tests_page.py --last-run "146 passed on MongoDB 8.0.23, Dec 11, 2026"

Needs: pytest and pymongo (project3/tests/requirements.txt). MongoDB is NOT needed to build.
"""
import argparse
import html
import importlib
import re
import subprocess
import sys
import zipfile
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TESTS = ROOT / "project3" / "tests"
PAGE = ROOT / "project3" / "panels" / "tests.html"
KIT = TESTS / "p3_test_kit.zip"
STAMP = (2026, 12, 13, 0, 0, 0)

SUITES = OrderedDict([
    ("test_collection.py", ("Tasks 1-2", "collection.json and collection_creation.js",
                            "The migrated collection is exactly the Project 1 data, denormalized, with the right "
                            "fields, keys and BSON types; the creation script builds it, enforces the Project 1 "
                            "rules with a validator, and creates the indexes.")),
    ("test_queries.py", ("Tasks 3-4", "find_queries.js and aggregate_pipelines.js",
                         "Every graded command follows the brief's rules and returns exactly the answer worked "
                         "out independently from the Project 1 data.")),
    ("test_mutants.py", ("Tasks 3-4", "the tests themselves",
                         "Each command, broken in one plausible way, must make its test fail; a bug that "
                         "survives shows what the sample data cannot see.")),
    ("test_use_cases.py", ("Use cases", "p3_use_cases.json against both query files",
                           "The 14 use cases and the graded commands agree one to one: same requirements, same "
                           "expected results; the four designed-to-fail examples are in the files and fail "
                           "with the stated error codes.")),
])

# What each test function checks, and what a failure would mean. Keyed by function name.
DESCR = {
    # test_collection.py
    "test_json_is_list_of_15": ("collection.json parses as MongoDB Extended JSON into a list of exactly 15 documents.",
                                "a broken file, or a track lost or duplicated in the migration"),
    "test_json_fields_per_level": ("At each table's level in a document (track at the top, artist{}, scores[], "
                                   "scores[].model{}, the genre copies, probabilities[]) the fields are exactly that "
                                   "table's Project 1 columns, minus its foreign keys, plus the embedded documents.",
                                   "a dropped, renamed or extra field"),
    "test_json_no_foreign_key_columns": ("None of the 7 foreign-key columns of track, track_score and genre_probability "
                                         "appears anywhere at its level.",
                                         "the brief's 'discarding foreign keys' rule broken"),
    "test_json_primary_keys_kept": ("Every primary key is present and equals data.csv: track_id as _id, and artist_id, "
                                    "model_id and genre_id in their embedded documents.",
                                    "the brief's 'including primary keys' rule broken"),
    "test_json_bson_types_and_scale": ("Every value has the BSON type of its Project 1 column: Decimal128 with the "
                                       "DECIMAL scale kept, Date, BinData, boolean, int, string.",
                                       "a number stored as a double, a date as a string (the Unit 12 mistake)"),
    "test_json_values_equal_data_csv": ("Every document equals the one oracle.py builds on its own from data.csv.",
                                        "a wrong value anywhere in the migration"),
    "test_json_every_row_embedded_once": ("Every Project 1 row reachable from a track appears exactly once.",
                                          "a score or probability lost or duplicated"),
    "test_boundary_minimums": ("The brief's minimums: at least 3 related tables, at least 5 documents, embedded "
                               "documents present.", "the Task 1 floor not met"),
    "test_creation_runs_clean": ("collection_creation.js exits cleanly on an empty database.",
                                 "a script error"),
    "test_creation_result_equals_collection_json": ("What the script builds in crossfade.tracks equals "
                                                    "collection.json: same documents, values and BSON types.",
                                                    "the script and the JSON file drifting apart"),
    "test_creation_is_rerunnable": ("Running the script a second time succeeds and still leaves 15 documents.",
                                    "a script that only works once"),
    "test_validator_accepts_valid_track": ("A valid new track (a copy of 4817 with a new id and checksum) is accepted.",
                                           "a validator stricter than Project 1"),
    "test_validator_refuses": ("A track that breaks one Project 1 rule is refused with code 121 "
                               "(DocumentValidationFailure). One case per rule, listed below.",
                               "a Project 1 CHECK, ENUM or NOT NULL rule lost in the migration"),
    "test_indexes": ("The three indexes exist with the exact keys; the checksum index is unique.",
                     "an index missing or on the wrong fields"),
    "test_duplicate_upload_refused": ("Inserting a second track with an existing audio checksum fails with E11000, "
                                      "as in Project 1.", "duplicate uploads let in"),
    # test_queries.py
    "test_find_contract": ("The captured call is a find on tracks with a non-empty filter and projection; the "
                           "comment names Project 1 use cases that exist, explains the purpose in 3+ lines, and "
                           "every requirement (a)-(e) it declares is really used in the filter or projection.",
                           "a missing filter or projection, or a comment that claims an operator the query does not use"),
    "test_find_correct": ("The documents, projected fields and values equal oracle.py's answer; the sample data "
                          "gives at least one result.", "a wrong query"),
    "test_agg_contract": ("The captured call is an aggregate on tracks with at least 2 stages besides $sort, "
                          "$limit and $skip; use cases exist; declared requirements are really used.",
                          "a pipeline too short to count, or a false claim in the comment"),
    "test_agg_correct": ("The rows equal oracle.py's rows, in order; the sample data gives at least one row.",
                         "a wrong pipeline"),
    "test_file_shape": ("5-7 commands per file, tags in order (F1-F7, A1-A7), every command under its own tagged "
                        "comment. The labelled designed-to-fail section at the end is not counted.",
                        "the brief's 5-7 range broken, or an uncommented command"),
    "test_requirements_covered": ("Every requirement (a)-(e) of the file is used by at least one command, read "
                                  "from what the commands actually do.", "a brief requirement uncovered"),
    # test_mutants.py
    "test_mutant_killed": ("One planted bug is applied to a copy of the file and run; the command's result must "
                           "differ from the oracle's answer (or the script must fail). One case per bug, listed "
                           "below.", "a bug the sample data cannot tell apart from the right query"),
    # test_use_cases.py
    "test_inventory": ("p3_use_cases.json has ids P3-UC-01.. in order, 7 use cases for the find requirements, 7 for "
                       "the pipeline requirements, 2 designed-to-fail per file, and no command claimed twice.",
                       "the use-case set out of shape"),
    "test_every_requirement_has_a_use_case": ("Each brief requirement 1(a)-(e) and 2(a)-(e) is covered by at least "
                                              "one use case.", "a requirement no use case covers"),
    "test_file_commands_are_the_use_case_commands": ("The graded commands in each file are exactly the commands "
                                                     "the use cases name, one each.",
                                                     "an orphan command, or a use case with no command"),
    "test_comment_names_its_use_case": ("Each command's comment names its use case (id and title), lists the "
                                        "Project 1 use cases the use case adapts, and its Expected line matches.",
                                        "file and use cases drifting apart"),
    "test_covers_declared_and_used": ("The requirements a use case claims, the requirements its command's comment "
                                      "declares, and the requirements the command really uses are the same set.",
                                      "a use case or comment that over- or under-claims"),
    "test_expected_result": ("The command returns the rows the use case expects (from oracle.py): the count, and "
                             "the key values, in order where the pipeline sorts.",
                             "a use case whose stated output is wrong"),
    "test_error_example_in_file": ("Each designed-to-fail example is in the file's labelled designed-to-fail section "
                                   "exactly as the use case writes it, wrapped in designedToFail(tag, use case, code, ...), "
                                   "names its use case, and does not sit among the graded commands.",
                                   "an error example missing, edited, unlabelled, or mixed into the graded commands"),
    "test_error_example_reported_when_file_runs": ("Running the whole file prints one three-line block per example: "
                                                   "\"** [failure test - designed to fail] **\", then \"(error code)===>"
                                                   "<tag> (<use case>): error <code> <codeName>\", then \"(error status)==>"
                                                   "(as expected): <message>\", while the graded commands still run clean.",
                                                   "an error example that stops the script, stays silent, or fails "
                                                   "with another code"),
    "test_error_example_raises": ("Run on its own, each designed-to-fail example raises the MongoDB error code its "
                                  "use case states (51091, 51246, 15955, 2).",
                                  "an example that no longer fails, or fails for another reason"),
}

DOWNLOADS = [
    ("tests", "conftest.py", "fixtures: finds the inputs, checks mongod and mongosh, rebuilds the database, captures calls, parses commands"),
    ("tests", "oracle.py", "independent answers: the documents and every query result, from data.csv in plain Python"),
    ("tests", "capture.js", "mongosh shim that records every find / aggregate call and its result"),
    ("tests", "test_collection.py", "Tasks 1-2"),
    ("tests", "test_queries.py", "Tasks 3-4"),
    ("tests", "test_mutants.py", "planted bugs"),
    ("tests", "test_use_cases.py", "use cases against the files"),
    ("tests", "pytest.ini", "pytest settings"),
    ("tests", "requirements.txt", "pip requirements: pytest, pymongo"),
    ("tests", "README.md", "the same description in text"),
]
KIT_INPUTS = [  # (repo path, name in the kit)
    ("project1/data_export/data.csv", "data.csv"),
    ("project3/deliverables/collection.json", "collection.json"),
    ("project3/deliverables/collection_creation.js", "collection_creation.js"),
    ("project3/deliverables/find_queries.js", "find_queries.js"),
    ("project3/deliverables/aggregate_pipelines.js", "aggregate_pipelines.js"),
    ("project2/data/use_cases.json", "use_cases.json"),
    ("project3/data/p3_use_cases.json", "p3_use_cases.json"),
]


def esc(s):
    return html.escape(str(s), quote=False)


def code(s):
    return re.sub(r"(\$[A-Za-z]+|\b[FA]\d\b|E11000|collection\.json|collection_creation\.js|data\.csv|oracle\.py|"
                  r"p3_use_cases\.json|find_queries\.js|aggregate_pipelines\.js|crossfade\.tracks|_id\b)", r"<code>\1</code>", esc(s))


def step(i, n, msg):
    print(f"[{'#' * i}{'.' * (n - i)}] {i}/{n}  {msg}")


def collect():
    cp = subprocess.run([sys.executable, "-m", "pytest", str(TESTS), "-o", "addopts=", "--collect-only", "-q", "-p", "no:cacheprovider"],
                        capture_output=True, text=True, cwd=ROOT)
    ids = [l.strip() for l in cp.stdout.splitlines() if "::" in l]
    if not ids:
        sys.exit(f"[stop] pytest collected nothing:\n{cp.stdout}\n{cp.stderr}")
    out = OrderedDict()
    for nid in ids:
        f, rest = nid.split("::", 1)
        fn, _, case = rest.partition("[")
        out.setdefault(Path(f).name, OrderedDict()).setdefault(fn, []).append(case.rstrip("]") if case else "")
    return out


def build_kit():
    KIT.unlink(missing_ok=True)
    with zipfile.ZipFile(KIT, "w", zipfile.ZIP_DEFLATED) as z:
        def add(path, name):
            info = zipfile.ZipInfo(f"p3_test_kit/{name}", date_time=STAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, path.read_bytes())
        for _, name, _ in DOWNLOADS:
            add(TESTS / name, name)
        for rel, name in KIT_INPUTS:
            add(ROOT / rel, name)
    return KIT.stat().st_size


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--last-run", default="", help='e.g. "146 passed on MongoDB 8.0.23, Dec 11, 2026"')
    a = ap.parse_args()
    n = 5
    step(1, n, "collecting the tests with pytest")
    tests = collect()
    missing = sorted({fn for fns in tests.values() for fn in fns} - set(DESCR))
    if missing:
        sys.exit(f"[stop] no description in DESCR for: {missing}")
    total = sum(len(c) for fns in tests.values() for c in fns.values())

    step(2, n, "reading the planted bugs and validator rules")
    sys.path.insert(0, str(TESTS))
    mutants = importlib.import_module("test_mutants").MUTANTS
    breaks = list(importlib.import_module("test_collection").BREAKS)

    step(3, n, f"building {KIT.relative_to(ROOT)}")
    kit_size = build_kit()

    step(4, n, "writing the page")
    suite_rows = "\n".join(
        f'      <tr><td><a href="#{f}"><code>{f}</code></a></td><td>{esc(SUITES[f][0])}</td><td>{esc(SUITES[f][1])}</td>'
        f'<td class="num">{sum(len(c) for c in tests[f].values())}</td><td>{esc(SUITES[f][2])}</td></tr>' for f in SUITES)
    per_file = []
    for f in SUITES:
        rows = []
        for fn, cases in tests[f].items():
            what, catches = DESCR[fn]
            case_txt = "" if cases == [""] else '<div class="cases">' + " ".join(f"<span>{esc(c)}</span>" for c in cases) + "</div>"
            rows.append(f'      <tr><td><code>{fn}</code>{case_txt}</td><td class="num">{len(cases)}</td><td>{code(what)}</td><td>{code(catches)}</td></tr>')
        per_file.append(f'''  <h3 id="{f}"><code>{f}</code> &middot; {sum(len(c) for c in tests[f].values())} tests <a class="dlx" href="../tests/{f}" download>download</a></h3>
  <p class="note">{esc(SUITES[f][2])}</p>
  <table class="tt">
    <thead><tr><th>Test</th><th>Cases</th><th>What it checks</th><th>A failure would mean</th></tr></thead>
    <tbody>
{chr(10).join(rows)}
    </tbody>
  </table>''')
    mut_rows = "\n".join(f'      <tr><td><code>{esc(m[0])}</code></td><td><code>{esc(m[2])}</code></td><td>{esc(m[5])}</td></tr>' for m in mutants)
    brk_rows = "\n".join(f"<li>{esc(b)}</li>" for b in breaks)
    dl_rows = "\n".join(f'      <tr><td><a href="../tests/{name}" download><code>{name}</code></a></td><td>{esc(desc)}</td></tr>' for _, name, desc in DOWNLOADS)
    kit_list = ", ".join(f"<code>{n_}</code>" for _, n_ in KIT_INPUTS)
    last = f'<div class="callout"><p><strong>Last run: {esc(a.last_run)}.</strong></p></div>' if a.last_run else ""
    ARROW = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 1.5v9M4 7l4 4 4-4M2.5 14h11" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    page = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Project 3 tests</title>
<link rel="icon" href="../../assets/images/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="../../assets/images/favicon-32.png">
<link rel="stylesheet" href="../../assets/site.css?v=3f1e8bb3">
<!-- Generated by project3/scripts/build_tests_page.py from the test files. Edit the script, not this file. -->
<style>
  .flow {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 10px; margin: 14px 0; max-width: 1150px; }}
  .flow div {{ border: 1px solid var(--rule); border-radius: 6px; padding: 10px 12px; font-size: 14px; background: var(--paper); line-height: 1.45; }}
  .flow b {{ display: block; font: 600 13px var(--mono); color: var(--cyan); margin-bottom: 3px; }}
  table.tt, table.st {{ border-collapse: collapse; width: 100%; max-width: 1150px; font-size: 14px; margin: 8px 0 18px; }}
  table.tt th, table.st th {{ font: 600 12.5px var(--body); color: var(--ink-2); background: #f3f7fa; text-align: left; padding: 7px 10px; border-bottom: 1px solid var(--rule); }}
  table.tt td, table.st td {{ padding: 7px 10px; border-bottom: 1px solid var(--rule); vertical-align: top; line-height: 1.45; }}
  table.tt td:first-child {{ width: 30%; }}
  td.num {{ font: 600 13px var(--mono); text-align: center; width: 1%; white-space: nowrap; }}
  .cases {{ margin-top: 4px; display: flex; flex-wrap: wrap; gap: 3px; }}
  .cases span {{ font: 11px var(--mono); color: var(--ink-2); border: 1px solid var(--rule); border-radius: 3px; padding: 0 4px; background: #fafcfd; }}
  a.dlx {{ font: 12px var(--mono); margin-left: 8px; }}
  pre.run {{ font: 13px/1.5 var(--mono); background: #0f1b26; color: #d7e3ec; padding: 12px 14px; border-radius: 6px; max-width: 1150px; overflow: auto; }}
  .dlbig svg {{ width: 16px; height: 16px; margin-right: 8px; vertical-align: -3px; }}
  .prose ul li {{ max-width: 110ch; }}
</style>
</head>
<body>
<div class="panel wide">
  <h1>Tests</h1>
  <p class="group-line">Project 3 &middot; our own QC (the brief does not ask for tests) &middot; {total} tests in {len(SUITES)} files</p>
  <p class="lede">Python tests run the graded files on a real MongoDB and compare every result with answers worked out separately, in plain Python, from the Project 1 data. A failing test therefore points at a real fault in the migration or in a query, not at MongoDB.</p>
  {last}
  <div class="toolbar">
    <a class="btn primary dlbig" href="../tests/p3_test_kit.zip" download>{ARROW}Download the test kit (p3_test_kit.zip, {kit_size // 1024} KB)</a>
    <a class="btn" href="../tests/README.md" download>README.md</a>
  </div>

  <h2>How a run works</h2>
  <div class="flow">
    <div><b>1 &middot; environment</b><code>conftest.py</code> finds the inputs, checks that <code>mongod</code> and <code>mongosh</code> answer, and prints what it will use.</div>
    <div><b>2 &middot; build</b>It drops the <code>crossfade</code> database and runs <code>collection_creation.js</code> in <code>mongosh</code>.</div>
    <div><b>3 &middot; oracle</b><code>oracle.py</code> rebuilds the 15 documents from <code>data.csv</code> and works out every expected answer. It never reads the deliverables or asks MongoDB.</div>
    <div><b>4 &middot; capture</b><code>capture.js</code> runs each query file in <code>mongosh</code>, wraps <code>find</code> and <code>aggregate</code>, and records every call and its result as Extended JSON, so Python sees the exact BSON types.</div>
    <div><b>5 &middot; compare</b>pytest checks the brief&rsquo;s rules and compares each result with the oracle and with the use case.</div>
    <div><b>6 &middot; plant bugs</b>Each command is broken one way at a time; its test must now fail.</div>
  </div>

  <h2>Run it on your machine</h2>
  <p class="note">Needs Python 3.9+, a running MongoDB (8.0 tested; 9.0 should work) and <code>mongosh</code> on PATH or in <code>CROSSFADE_MONGOSH</code>. <b>The tests drop and rebuild the <code>crossfade</code> database.</b></p>
<pre class="run"># once
py -m pip install -r project3/tests/requirements.txt
Get-Service MongoDB          # Windows service; Start-Service MongoDB if it is stopped

# from the repo root
py -m pytest project3/tests                          # all {total}
py -m pytest project3/tests/test_use_cases.py -v     # one file
py -m pytest project3/tests -s                       # also prints the (a)-(e) coverage map

# or from the unzipped test kit (every input is in the folder)
cd p3_test_kit
py -m pytest</pre>
  <p class="note">Other server: <code>$env:CROSSFADE_MONGO_URI = "mongodb://host:port"</code>. Any input can be swapped with <code>--data</code>, <code>--collection</code>, <code>--creation</code>, <code>--finds</code>, <code>--aggs</code>, <code>--use-cases</code> or <code>--p3-use-cases</code>.</p>

  <h2>The four files</h2>
  <table class="st">
    <thead><tr><th>File</th><th>Covers</th><th>Target</th><th>Tests</th><th>What it proves</th></tr></thead>
    <tbody>
{suite_rows}
    </tbody>
  </table>

  <h2>Every test</h2>
  <p class="note">Listed by pytest from the test files when this page was built. &ldquo;Cases&rdquo; counts the parametrized runs of a test.</p>
{chr(10).join(per_file)}

  <h2 id="mutants">Planted bugs ({len(mutants)})</h2>
  <p class="note">One per graded command. Each must be caught, or the test suite has a blind spot.</p>
  <table class="st">
    <thead><tr><th>Bug</th><th>Command</th><th>Why it is a bug</th></tr></thead>
    <tbody>
{mut_rows}
    </tbody>
  </table>

  <h2 id="validator">Project 1 rules the validator must enforce ({len(breaks)})</h2>
  <div class="prose"><ul>
{brk_rows}
  </ul></div>

  <h2>What the tests could miss</h2>
  <div class="prose"><ul>
    <li>Correctness is checked only on the Project 1 sample data. A query that is wrong only on rows that do not exist yet (for example ties in a <code>$sort</code>) can pass.</li>
    <li>The (e) &ldquo;reshapes&rdquo; check is structural: a <code>$project</code> with a computed, renamed or nested field. Whether the reshape is useful is a judgement the tests cannot make.</li>
    <li>A planted <code>$min</code>-for-<code>$max</code> bug in A7 cannot be caught: on this data every recording&rsquo;s smallest and largest model divergence fall in the same bucket. A7&rsquo;s planted bug buckets per score instead, which the tests do catch.</li>
    <li>The use-case expectations were computed by <code>oracle.py</code>; if the oracle and a use case were wrong in the same way, the tests would agree with both.</li>
    <li>Dates are stored as UTC midnight or the literal time; Project 1 has no time zone, so none is assumed.</li>
  </ul></div>

  <h2>Downloads</h2>
  <table class="st">
    <thead><tr><th>File</th><th>What it is</th></tr></thead>
    <tbody>
{dl_rows}
      <tr><td><a href="../tests/p3_test_kit.zip" download><code>p3_test_kit.zip</code></a></td><td>all of the above plus the inputs ({kit_list}), in one folder</td></tr>
    </tbody>
  </table>
  <p class="note">Generated by <code>python project3/scripts/build_tests_page.py</code>.</p>
</div>
</body>
</html>
'''
    PAGE.write_text(page.replace("\n", "\r\n"), encoding="utf-8", newline="")
    step(5, n, "done")
    print(f"[done] {total} tests in {len(SUITES)} files, {len(mutants)} planted bugs; page and kit ({kit_size:,} B) written")


if __name__ == "__main__":
    main()
