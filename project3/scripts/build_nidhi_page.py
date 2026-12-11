"""Build Nidhi's #todo material from ONE source, so the page and the instructions file cannot drift apart.

    python project3/scripts/build_nidhi_page.py        (repo root; standard library only)

writes:
    project3/panels/nidhi.html                  site page "Nidhi #todo" (#p3/nidhi)
    project3/nidhi/NIDHI_RUN_INSTRUCTIONS.txt   the same content as plain text (download link at the top of the page)
    project3/nidhi/NIDHI_TODO.md                the same content as Markdown (goes in nidhi_kit.zip)

Then run build_nidhi_kit.py, which packs the .txt and .md into nidhi_kit.zip with the starter files.
Edit the content below, never the three outputs.
"""
import html
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
P3 = ROOT / "project3"
PAGE = P3 / "panels" / "nidhi.html"
TXT = P3 / "nidhi" / "NIDHI_RUN_INSTRUCTIONS.txt"
MD = P3 / "nidhi" / "NIDHI_TODO.md"

SITE = "https://n-herling-mk1.github.io/INFO_579_Fa26_Proj1_CROSSFADE"
BUNDLE = f"{SITE}/project3/local_run/p3_local_run.zip"
BUNDLE_SIZE = "345958"
WRITTEN = "Dec 11, 2026"

# ============================================================================== content
TITLE = "Nidhi #todo"
SUBTITLE = "CROSSFADE | INFO 579 Project 3 | run it on your laptop and send Nathan the results"

GOAL = [
    "Run our Project 3 submission and all 150 of our tests on your own Windows 11 laptop. This is a second, "
    "independent run: if your results match Nathan's, the submission works the same on two different machines.",
    "Nothing here changes the graded files. The tests create (and re-create) one database called \"crossfade\" on "
    "your local MongoDB. Nothing else on your computer is touched.",
    "Time: about 20-30 minutes the first time (mostly installing MongoDB), about 1 minute for the run itself.",
]
DELIVERABLE = [
    "The ONE results zip the run writes, in p3_local_run\\results\\ (named like <YOURCOMPUTER>_<yyyyMMdd>_<HHmmss>.zip, about 7-8 KB).",
    "Whether the run ended with: DONE: all selected tests passed",
    "Anything that was confusing or did not match these instructions.",
]
DUE = "By Sat Dec 12 evening if you can. Project 3 is due Sun Dec 13, 2026, 11:59 PM."
WHAT_NATHAN_DOES = ("Nathan runs compare_runs.ps1 with his results zip and yours. It checks that both runs tested the "
                    "same files (SHA-256 fingerprints), got the same 150 test outcomes and the same four "
                    "designed-to-fail error codes, and ends VERDICT: MATCH or VERDICT: DIFFER.")

# Each step: title, intro paragraphs, command groups [(label or "", [(command, what it does), ...])],
#            expect (what you should see), notes.
STEPS = [
    {
        "title": "Check what is already installed",
        "intro": ["Open Windows PowerShell: Start menu, type PowerShell, press Enter. All commands on this page go "
                  "there; copy each block exactly."],
        "groups": [("", [
            ("mongosh --version", "Prints the MongoDB shell version if mongosh is installed and on your PATH."),
            ("py --version", "Prints the Python version through the py launcher, which our script uses."),
            ("Get-Service MongoDB", "Shows the MongoDB server's Windows service and whether it is Running."),
        ])],
        "expect": ["A version number, a Python 3 version, and a line with Running.",
                   "All three work: skip to Step 4. Any says \"not recognized\" or \"Cannot find any service\": "
                   "do Step 2 (MongoDB) and/or Step 3 (Python) for the missing piece."],
    },
    {
        "title": "Install MongoDB Server and mongosh (only if missing)",
        "intro": ["The server installs as a Windows service, which needs an administrator window for 2a-2c."],
        "groups": [
            ("2a. Open PowerShell as administrator (Win+X, \"Terminal (Admin)\") and check it really is admin", [
                ("([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)",
                 "Prints True in an administrator window, False otherwise."),
            ]),
            ("2b. Install the server, the shell and the tools", [
                ('$a = "--accept-package-agreements","--accept-source-agreements","-e"',
                 "Stores the winget flags: accept the licence prompts, and match each package id exactly."),
                ("winget install --id MongoDB.Server        @a", "Installs mongod, the database server, as the Windows service MongoDB."),
                ("winget install --id MongoDB.Shell         @a", "Installs mongosh, the shell our script talks to the server with."),
                ("winget install --id MongoDB.DatabaseTools @a", "Installs mongoimport and friends (not used by the tests; part of a normal setup)."),
            ]),
            ("2c. Add them to your PATH (the installers do not do this)", [
                ('$bins = Get-ChildItem "C:\\Program Files\\MongoDB","C:\\Program Files\\mongosh","$env:LOCALAPPDATA\\Programs" -Recurse -Include mongod.exe,mongosh.exe,mongoimport.exe -EA 0 | % DirectoryName | Sort-Object -Unique',
                 "Finds the folders that hold mongod.exe, mongosh.exe and mongoimport.exe."),
                ('"found:"; $bins', "Shows those folders, so you can see they were found."),
                ('$user = [Environment]::GetEnvironmentVariable("Path","User")', "Reads your current user PATH."),
                ("[Environment]::SetEnvironmentVariable(\"Path\", ((($user -split ';') + $bins | ? { $_ }) | Select-Object -Unique) -join ';', \"User\")",
                 "Adds the found folders to your user PATH, without duplicates. Only NEW windows see the change."),
            ]),
            ("2d. Close EVERY PowerShell / Terminal window, open a new normal one, and check", [
                ("mongosh --version", "mongosh is now found."),
                ("Get-Service MongoDB", "The service exists; Status should be Running."),
                ('mongosh --quiet --eval "db.runCommand({ping:1})"', "Asks the server to answer; it must print { ok: 1 }."),
            ]),
        ],
        "expect": ["The last command prints { ok: 1 }."],
        "notes": ["If Get-Service shows Stopped: in an administrator window run  Start-Service MongoDB"],
    },
    {
        "title": "Install Python (only if \"py --version\" failed)",
        "intro": ["Install Python 3 from https://www.python.org/downloads/ (the Windows installer). It includes the "
                  "py launcher our script uses. Do NOT use the Microsoft Store version of Python: it has no py."],
        "groups": [("Then open a NEW PowerShell window and check", [
            ("py --version", "Prints Python 3.x.x."),
        ])],
        "expect": ["A Python 3 version."],
    },
    {
        "title": "Download the run-it-locally bundle into an empty folder",
        "intro": ["This makes a folder on your Desktop called p3_check and downloads the bundle straight from our "
                  "project site, so the file name is always right (a browser may add \"(1)\")."],
        "groups": [
            ("", [
                ('New-Item -ItemType Directory "$env:USERPROFILE\\Desktop\\p3_check" -Force | Out-Null',
                 "Creates Desktop\\p3_check (no error if it already exists)."),
                ('cd "$env:USERPROFILE\\Desktop\\p3_check"', "Moves into that folder."),
                (f'Invoke-WebRequest "{BUNDLE}" -OutFile .\\p3_local_run.zip',
                 "Downloads the bundle from the project site as p3_local_run.zip."),
                ("(Get-Item .\\p3_local_run.zip).Length",
                 f"Prints its size in bytes. Nathan's verified run used {BUNDLE_SIZE}; if yours differs, tell Nathan the number and carry on."),
            ]),
            ("Unpack it and look inside", [
                ("Expand-Archive .\\p3_local_run.zip -DestinationPath . -Force", "Unzips it into a folder p3_local_run (overwrites an older copy)."),
                ("cd .\\p3_local_run", "Moves into it. Steps 5 and 6 run from here."),
                ("ls", "Lists the 7 files below."),
            ]),
        ],
        "expect": ["7 files:",
                   "run_local.ps1 - the one script you run in Step 5",
                   "project03_info579_group_1.zip - our submission, exactly as handed in",
                   "p3_test_kit.zip - our 150 tests",
                   "compare_runs.ps1 - what Nathan uses to compare your results with his",
                   "show.js, print_db.js - optional viewers (see Optional extras)",
                   "RUN_LOCAL.md - the general guide to the bundle"],
    },
    {
        "title": "Run everything (one command)",
        "intro": ["Still inside the p3_local_run folder:"],
        "groups": [("", [
            ("powershell -ExecutionPolicy Bypass -File .\\run_local.ps1 -Log",
             "Starts a fresh Windows PowerShell that allows this one script to run (your settings are not changed) "
             "and runs it. -Log also saves everything for Step 6."),
        ])],
        "expect": ["It prints 9 numbered steps. A good run looks like this:",
                   "[1/9] checks mongosh, MongoDB and Python ... ok",
                   "[2/9] unzips the submission into .\\sub and lists the five graded files",
                   "[3/9] runs collection_creation.js ... tracks: 15 documents (expected 15)",
                   "[4/9] skipped (add -PrintDb to print it)",
                   "[5/9] runs find_queries.js: two blocks starting ** [failure test - designed to fail] **, each ending (as expected)",
                   "[6/9] runs aggregate_pipelines.js: two more of those blocks, also (as expected)",
                   "[7/9] unzips the test kit and installs pytest and pymongo ... ok (needs internet the first time)",
                   "[8/9] runs the 150 tests against the files in .\\sub ... 150 passed",
                   "[9/9] writes the results folder and zip ... zipped: <path>\\results\\<YOURCOMPUTER>_<date>_<time>.zip",
                   "DONE: all selected tests passed (tests: all)."],
        "notes": ["The four designed-to-fail commands FAIL ON PURPOSE (instructor-approved, labelled). That is correct; "
                  "it is not a problem with your setup.",
                  "A \"1 warning\" about anyio / CallSpec2 near the end is harmless; ignore it.",
                  "If the run does NOT end with \"all selected tests passed\", do not try to fix anything: still do "
                  "Step 6 and send the zip (if one was written) plus a copy of the red/yellow lines. The point is to "
                  "see what happens on your machine, good or bad."],
    },
    {
        "title": "Send Nathan the results zip",
        "intro": [],
        "groups": [("", [
            ("explorer .\\results", "Opens the results folder in File Explorer."),
        ])],
        "expect": ["Send Nathan the ONE .zip file in it, named like <YOURCOMPUTER>_<yyyyMMdd>_<HHmmss>.zip (about 7-8 KB). It holds four small text files:",
                   "run_log.txt - everything that was shown on screen",
                   "environment.txt - your Windows / PowerShell / Python / MongoDB versions, the options used, and a SHA-256 fingerprint of every file tested",
                   "test_results.txt - one line per test with its outcome",
                   "pytest_junit.xml - the test tool's own report"],
        "notes": ["It contains no passwords and nothing from outside this folder; it does show your computer name and "
                  "Windows user name.",
                  "In your message to Nathan, also say whether the run ended with \"DONE: all selected tests passed\", "
                  "and anything that was confusing or did not match these instructions."],
    },
]

TROUBLE = [
    ('"mongosh" / "mongod" is not recognized', "Do Step 2c, then CLOSE ALL PowerShell windows and open a new one."),
    ("STOP: mongosh is not on PATH", "Same as above."),
    ("STOP: the Python launcher 'py' is not on PATH", "Do Step 3 (python.org installer), then open a new window."),
    ("STOP: MongoDB is not answering", "In an administrator window: Start-Service MongoDB, then run Step 5 again."),
    ('"running scripts is disabled on this system"', 'Use the exact Step 5 command; its "-ExecutionPolicy Bypass" part fixes this.'),
    ("STOP: pip install failed", "The first run needs internet (it installs pytest and pymongo). Check the connection, run Step 5 again."),
    ("Invoke-WebRequest fails", f'Open {SITE}/#p3/overview, use "Download the run-it-locally bundle", save it in Desktop\\p3_check, '
                                'rename it to p3_local_run.zip if Windows added "(1)", then continue Step 4 at Expand-Archive.'),
    ("ReferenceError ... is not defined (your own mongosh --eval)", "PowerShell drops inner double quotes. Use double outside, single inside: "
                                                                      "mongosh --eval \"db.getSiblingDB('crossfade').tracks.countDocuments()\""),
    ("Anything else", "Send Nathan the zip (if any) and a copy of the screen. Do not try to fix test files."),
]

EXTRAS = [
    ("powershell -ExecutionPolicy Bypass -File .\\run_local.ps1 -Show", "Also prints what every query and pipeline returns."),
    ("powershell -ExecutionPolicy Bypass -File .\\run_local.ps1 -PrintDb", "Also prints the whole database (15 documents)."),
]
PRACTICE = ("Optional practice, not needed for the check: write the 7 find queries yourself in nidhi_find_queries.js "
            "(and, as a stretch, pipelines in nidhi_aggregate_pipelines.js). Each starter is the graded file with the "
            "query code taken out: every comment is kept, and each command has one STUB line to replace. Test it from a "
            "copy of the repo:")
PRACTICE_CMDS = [
    ("git clone https://github.com/N-Herling-Mk1/INFO_579_Fa26_Proj1_CROSSFADE.git", "Copies the repo (once)."),
    ("cd INFO_579_Fa26_Proj1_CROSSFADE", "Moves into it."),
    ("py -m pip install -r project3/tests/requirements.txt", "Installs the test packages."),
    ("py -m pytest project3/tests/test_use_cases.py project3/tests/test_queries.py --finds=C:\\path\\to\\nidhi_find_queries.js",
     "Tests your file. A STUB fails only its own command's tests, so you can do one query at a time."),
]


# ============================================================================== text output
def txt():
    W = 79
    L = ["=" * W, f" {SUBTITLE}", f" info579_group_1 | Windows 11 | written {WRITTEN}", f" Web page with the same content: {SITE}/#p3/nidhi", "=" * W, ""]

    def head(t):
        L.extend(["", "-" * W, f" {t}", "-" * W])

    def wrap(s, ind="", first=None):
        import textwrap
        L.extend(textwrap.wrap(s, W, initial_indent=first if first is not None else ind, subsequent_indent=ind) or [""])

    head("GOAL")
    for p in GOAL:
        wrap(p); L.append("")
    head("DELIVERABLE TO NATHAN")
    for i, d in enumerate(DELIVERABLE, 1):
        wrap(d, "    ", f" {i}. ")
    L.append(""); wrap(DUE); L.append(""); wrap(WHAT_NATHAN_DOES)
    for n, s in enumerate(STEPS, 1):
        head(f"STEP {n} OF {len(STEPS)} - {s['title']}")
        for p in s["intro"]:
            wrap(p); L.append("")
        for label, cmds in s["groups"]:
            if label:
                wrap(label); L.append("")
            for c, _ in cmds:
                L.append(f"    {c}")
            L.append("")
            L.append("    What each line does:")
            for c, what in cmds:
                short = c if len(c) <= 40 else c[:37] + "..."
                wrap(what, "        ", f"      {short}  ->  ")
            L.append("")
        if s.get("expect"):
            L.append("  You should see:")
            for e in s["expect"]:
                wrap(e, "      ", "    - ")
            L.append("")
        for nt in s.get("notes", []):
            wrap(nt, "      ", "  NOTE: ")
        L.append("")
    head("IF SOMETHING GOES WRONG")
    for what, fix in TROUBLE:
        wrap(f"{what}", "    ", "  * ")
        wrap(fix, "      ", "      -> ")
    head("OPTIONAL EXTRAS (not needed for the check)")
    L.append("Inside p3_local_run:"); L.append("")
    for c, what in EXTRAS:
        L.append(f"    {c}"); wrap(what, "        ", "        ")
    L.append(""); wrap(PRACTICE); L.append("")
    for c, what in PRACTICE_CMDS:
        L.append(f"    {c}"); wrap(what, "        ", "        ")
    L.extend(["", f"Starter files: {SITE}/project3/nidhi/nidhi_kit.zip", "", "=" * W, ""])
    out = "\n".join(L)
    assert all(ord(ch) < 128 for ch in out), "keep the .txt plain ASCII"
    return out


# ============================================================================== markdown output
def md():
    L = [f"# {TITLE}", "", f"{SUBTITLE}. Windows 11. Written {WRITTEN}. Web page with the same content: {SITE}/#p3/nidhi", "",
         "## Goal", ""]
    L += [p + "\n" for p in GOAL]
    L += ["## Deliverable to Nathan", ""] + [f"{i}. {d}" for i, d in enumerate(DELIVERABLE, 1)] + ["", DUE, "", WHAT_NATHAN_DOES, ""]
    for n, s in enumerate(STEPS, 1):
        L += [f"## Step {n} of {len(STEPS)}: {s['title']}", ""] + [p + "\n" for p in s["intro"]]
        for label, cmds in s["groups"]:
            if label:
                L += [f"**{label}**", ""]
            L += ["```powershell"] + [c for c, _ in cmds] + ["```", ""]
            L += ["| Command | What it does |", "|---|---|"] + [f"| `{c.replace('|', chr(92) + '|')}` | {w} |" for c, w in cmds] + [""]
        if s.get("expect"):
            L += ["You should see:", ""] + [f"- {e}" for e in s["expect"]] + [""]
        L += [f"> {nt}\n" for nt in s.get("notes", [])]
    L += ["## If something goes wrong", "", "| What you see | What to do |", "|---|---|"]
    L += [f"| {a} | {b} |" for a, b in TROUBLE] + ["", "## Optional extras (not needed for the check)", ""]
    L += [f"- `{c}`: {w}" for c, w in EXTRAS] + ["", PRACTICE, "", "```powershell"] + [c for c, _ in PRACTICE_CMDS] + ["```", ""]
    return "\n".join(L)


# ============================================================================== html output
def e(s):
    return html.escape(s, quote=False)


def page():
    ARROW = ('<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 1.5v9M4 7l4 4 4-4M2.5 14h11" fill="none" '
             'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    toc = "".join(f'<a href="#step{n}">{n}. {e(s["title"])}</a>' for n, s in enumerate(STEPS, 1))
    steps = []
    for n, s in enumerate(STEPS, 1):
        parts = [f'  <section class="step" id="step{n}"><h2><span class="n">Step {n}</span>{e(s["title"])}</h2>']
        parts += [f"    <p>{e(p)}</p>" for p in s["intro"]]
        for label, cmds in s["groups"]:
            if label:
                parts.append(f'    <p class="lbl">{e(label)}</p>')
            parts.append('    <pre class="cmd">' + "\n".join(e(c) for c, _ in cmds) + "</pre>")
            rows = "".join(f"<tr><td><code>{e(c)}</code></td><td>{e(w)}</td></tr>" for c, w in cmds)
            parts.append(f'    <table class="what"><thead><tr><th>Command</th><th>What it does</th></tr></thead><tbody>{rows}</tbody></table>')
        if s.get("expect"):
            parts.append('    <div class="expect"><b>You should see</b><ul>' + "".join(f"<li>{e(x)}</li>" for x in s["expect"]) + "</ul></div>")
        parts += [f'    <p class="note">{e(nt)}</p>' for nt in s.get("notes", [])]
        parts.append("  </section>")
        steps.append("\n".join(parts))
    trouble = "".join(f"<tr><td>{e(a)}</td><td>{e(b)}</td></tr>" for a, b in TROUBLE)
    extras = "".join(f"<tr><td><code>{e(c)}</code></td><td>{e(w)}</td></tr>" for c, w in EXTRAS)
    practice = "".join(f"<tr><td><code>{e(c)}</code></td><td>{e(w)}</td></tr>" for c, w in PRACTICE_CMDS)
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{TITLE}</title>
<link rel="icon" href="../../assets/images/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="../../assets/images/favicon-32.png">
<link rel="stylesheet" href="../../assets/site.css?v=3f1e8bb3">
<!-- Generated by project3/scripts/build_nidhi_page.py (same source as NIDHI_RUN_INSTRUCTIONS.txt). Edit the script, then rebuild. -->
<style>
  pre.cmd {{ font: 12.5px/1.55 var(--mono); background: #f6f8fa; border: 1px solid var(--rule); border-radius: 6px; padding: 10px 14px; overflow-x: auto; color: var(--ink); margin: 6px 0 8px; max-width: 1100px; }}
  a.dl {{ display: inline-flex; align-items: center; gap: 6px; padding: 5px 12px 5px 9px; border: 1px solid #b9dcec; border-radius: 4px; background: var(--cyan-wash); color: var(--cyan); font: 13px var(--mono); text-decoration: none; }}
  a.dl svg {{ width: 15px; height: 15px; }}
  a.dl:hover {{ background: var(--cyan); color: #fff; border-color: var(--cyan); }}
  a.dl.main {{ font-weight: 700; }}
  .dls {{ display: flex; flex-wrap: wrap; gap: 8px; margin: 10px 0 6px; }}
  .goal {{ display: grid; grid-template-columns: 1fr 1fr; gap: 14px; max-width: 1100px; margin: 10px 0; }}
  .goal > div {{ border: 1px solid var(--rule); border-radius: 6px; padding: 12px 16px; }}
  .goal > div.deliv {{ border-left: 4px solid #2e9e5b; background: #f4fbf6; }}
  .goal h2 {{ margin: 0 0 6px; font-size: 17px; }}
  .goal p, .goal li {{ font-size: 14.5px; line-height: 1.5; }}
  .toc {{ display: flex; flex-wrap: wrap; gap: 6px; margin: 8px 0 4px; }}
  .toc a {{ font: 12.5px var(--mono); padding: 2px 8px; border: 1px solid var(--rule); border-radius: 4px; text-decoration: none; color: var(--ink-2); }}
  .toc a:hover {{ border-color: var(--cyan); color: var(--cyan); }}
  section.step {{ border: 1px solid var(--rule); border-left: 4px solid var(--cyan); border-radius: 6px; padding: 10px 16px 12px; margin: 14px 0; max-width: 1100px; }}
  section.step h2 {{ margin: 2px 0 6px; font-size: 18px; }}
  section.step h2 .n {{ font: 600 13px var(--mono); color: var(--cyan); margin-right: 10px; }}
  section.step p {{ max-width: none; font-size: 14.5px; }}
  p.lbl {{ font-weight: 600; margin: 10px 0 2px; }}
  table.what, table.tr {{ border-collapse: collapse; width: 100%; font-size: 13.5px; margin: 4px 0 8px; table-layout: fixed; }}
  table.what th, table.tr th {{ font: 600 12px var(--body); color: var(--ink-2); background: #f3f7fa; text-align: left; padding: 5px 8px; border-bottom: 1px solid var(--rule); }}
  table.what td, table.tr td {{ padding: 5px 8px; border-bottom: 1px solid var(--rule); vertical-align: top; overflow-wrap: anywhere; }}
  table.what td:first-child {{ width: 46%; }}
  table.what td code {{ font-size: 12px; }}
  table.tr td:first-child {{ width: 38%; }}
  .expect {{ background: #f4fbf6; border: 1px solid #cfe9d8; border-radius: 6px; padding: 8px 14px; margin: 8px 0; }}
  .expect ul {{ margin: 4px 0 0 18px; }}
  .expect li {{ font-size: 14px; margin: 2px 0; }}
  p.note {{ border-left: 3px solid var(--amber); background: var(--amber-wash); padding: 6px 12px; margin: 6px 0; font-size: 14px; }}
</style>
</head>
<body>
<div class="panel wide">
  <h1>{TITLE}</h1>
  <p class="group-line">Project 3 &middot; partner run &middot; Pabari, Nidhi Nilesh &middot; Windows 11 &middot; written {WRITTEN} &middot; project due Sun Dec 13, 11:59 PM</p>
  <p class="lede">Run Project 3 and all its tests on your laptop, then send Nathan one small results zip. Everything on this page is also in one plain-text file you can keep open while you work.</p>
  <div class="dls">
    <a class="dl main" href="../nidhi/NIDHI_RUN_INSTRUCTIONS.txt" download title="This page as plain text">{ARROW}NIDHI_RUN_INSTRUCTIONS.txt</a>
    <a class="dl" href="../local_run/p3_local_run.zip" download title="The bundle Step 4 downloads">{ARROW}p3_local_run.zip</a>
  </div>

  <div class="goal">
    <div><h2>Goal</h2>{"".join(f"<p>{e(p)}</p>" for p in GOAL)}</div>
    <div class="deliv"><h2>Deliverable to Nathan</h2><ol>{"".join(f"<li>{e(d)}</li>" for d in DELIVERABLE)}</ol><p><b>{e(DUE)}</b></p><p>{e(WHAT_NATHAN_DOES)}</p></div>
  </div>

  <div class="toc">{toc}<a href="#trouble">If something goes wrong</a><a href="#extras">Optional extras</a></div>

{chr(10).join(steps)}

  <h2 id="trouble">If something goes wrong</h2>
  <table class="tr"><thead><tr><th>What you see</th><th>What to do</th></tr></thead><tbody>{trouble}</tbody></table>

  <h2 id="extras">Optional extras (not needed for the check)</h2>
  <p>Inside <code>p3_local_run</code>:</p>
  <table class="what"><thead><tr><th>Command</th><th>What it does</th></tr></thead><tbody>{extras}</tbody></table>
  <p>{e(PRACTICE)}</p>
  <table class="what"><thead><tr><th>Command</th><th>What it does</th></tr></thead><tbody>{practice}</tbody></table>
  <div class="dls">
    <a class="dl" href="../nidhi/nidhi_kit.zip" download>{ARROW}nidhi_kit.zip</a>
    <a class="dl" href="../nidhi/nidhi_find_queries.js" download>{ARROW}nidhi_find_queries.js</a>
    <a class="dl" href="../nidhi/nidhi_aggregate_pipelines.js" download>{ARROW}nidhi_aggregate_pipelines.js</a>
  </div>
  <p class="note">Generated by <code>python project3/scripts/build_nidhi_page.py</code> from the same source as <code>NIDHI_RUN_INSTRUCTIONS.txt</code>, so the page and the file always say the same thing.</p>
</div>
</body>
</html>
'''


def main():
    print("[1/3] writing", TXT.relative_to(ROOT), flush=True)
    TXT.write_text(txt(), encoding="utf-8", newline="\r\n")
    print("[2/3] writing", MD.relative_to(ROOT), flush=True)
    MD.write_text(md(), encoding="utf-8", newline="\r\n")
    print("[3/3] writing", PAGE.relative_to(ROOT), flush=True)
    PAGE.write_text(page(), encoding="utf-8", newline="\r\n")
    print(f"done: {len(STEPS)} steps, {len(TROUBLE)} troubleshooting rows; then run build_nidhi_kit.py")


if __name__ == "__main__":
    main()
