"""Build Nidhi's starter kit for Project 3 (site page: Project 3 > nidhi #to_do, route #p3/nidhi).

    python project3/scripts/build_nidhi_kit.py          (repo root; standard library only)

Reads the graded query files and writes, in project3/nidhi/:
    nidhi_find_queries.js          find_queries.js with every graded command's code replaced by a STUB
    nidhi_aggregate_pipelines.js   aggregate_pipelines.js, same treatment (stretch task)
<<<<<<< HEAD
    nidhi_kit.zip                  the two starters + NIDHI_TODO.md + NIDHI_RUN_INSTRUCTIONS.txt
=======
    nidhi_kit.zip                  the two starters + NIDHI_TODO.md
>>>>>>> b377f19699642b48dfcba3b64609579a30110970

What is kept, word for word: the file header, every command's comment block (tag, Project 1 use cases,
brief requirements, Project 3 use case, business need, input, expected result) and the designed-to-fail
section at the end (it runs, and each example prints its error as "** [failure test - designed to fail] **").
The tests read those comments, so they must stay as they are.

What is replaced: the code under each `// [F#]` / `// [A#]` comment, by one stub call that runs and returns
nothing (it filters on a field no document has). One stub per command keeps the file runnable and keeps one
captured call per tagged command, so the tests can check each command separately while the others are
still stubs: a stub fails its own command's tests and nothing else.
"""
import pathlib
import re
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
P3 = ROOT / "project3"
SRC = {"find": P3 / "deliverables" / "find_queries.js", "agg": P3 / "deliverables" / "aggregate_pipelines.js"}
OUT = P3 / "nidhi"
DST = {"find": OUT / "nidhi_find_queries.js", "agg": OUT / "nidhi_aggregate_pipelines.js"}
TODO_MD = OUT / "NIDHI_TODO.md"
<<<<<<< HEAD
RUN_TXT = OUT / "NIDHI_RUN_INSTRUCTIONS.txt"      # written by hand: complete Windows 11 steps for T1-T2 and T5
=======
>>>>>>> b377f19699642b48dfcba3b64609579a30110970
ZIP = OUT / "nidhi_kit.zip"
TAG_RE = re.compile(r"^//\s*\[([FA]\d+)\]")          # graded commands only (EF#/EA# are in the designed-to-fail section)
ZIP_DATE = (2026, 12, 11, 0, 0, 0)                   # fixed, so rebuilding unchanged files gives the same zip

BANNER = """// -----------------------------------------------------------------------------
// STARTER KIT for Nidhi (built by project3/scripts/build_nidhi_kit.py).
// The query code has been taken out. Under each command's comment there is one
// STUB line. Replace each STUB with your own {what} for that use case.
// Keep every comment line exactly as it is: the tests read them.
// Run the tests against this file (repo root):
//   {cmd}
// -----------------------------------------------------------------------------
"""
CMD = {"find": "py -m pytest project3/tests/test_use_cases.py project3/tests/test_queries.py --finds=<path to this file>",
       "agg": "py -m pytest project3/tests/test_use_cases.py project3/tests/test_queries.py --aggs=<path to this file>"}
WHAT = {"find": "db.tracks.find(filter, projection)", "agg": "db.tracks.aggregate([...])"}


def stub(kind, tag):
    if kind == "find":
        return [f"// TODO (Nidhi): write {tag} here, then delete the STUB line.",
                f'db.tracks.find({{ _todo: "{tag}" }}, {{ _id: 1 }});   // STUB: matches no document']
    return [f"// TODO (Nidhi): write {tag} here, then delete the STUB line.",
            f'db.tracks.aggregate([ {{ $match: {{ _todo: "{tag}" }} }}, {{ $project: {{ _id: 1 }} }} ]);   // STUB: matches no document']


def starter(kind):
    lines = SRC[kind].read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    out, tags, i, banner_done = [], [], 0, False
    while i < len(lines):
        line = lines[i]
        if not banner_done and line.startswith("db = db.getSiblingDB"):
            out += BANNER.format(what=WHAT[kind], cmd=CMD[kind]).rstrip("\n").split("\n") + [""]
            banner_done = True
        m = TAG_RE.match(line.strip())
        if not m:
            out.append(line)
            i += 1
            continue
        tag = m.group(1)
        tags.append(tag)
        while i < len(lines) and lines[i].strip().startswith("//"):     # the comment block, kept
            out.append(lines[i])
            i += 1
        # skip the code: up to the next tag, a hand-written "// [** ..." note, or the designed-to-fail banner
        while i < len(lines) and not TAG_RE.match(lines[i].strip()) and not lines[i].startswith(("/*", "// ====", "// [**")):
            i += 1
        out += stub(kind, tag) + [""]
    if not banner_done:
        sys.exit(f"ERROR: no `db = db.getSiblingDB` line in {SRC[kind].name}")
    return "\n".join(out).rstrip("\n") + "\n", tags


def main():
    steps = 4
    OUT.mkdir(parents=True, exist_ok=True)
    for n, kind in enumerate(("find", "agg"), 1):
        print(f"[{n}/{steps}] {SRC[kind].relative_to(ROOT)} -> {DST[kind].relative_to(ROOT)}", flush=True)
        text, tags = starter(kind)
        DST[kind].write_text(text, encoding="utf-8", newline="\n")
        print(f"      stubbed {len(tags)} commands: {' '.join(tags)}", flush=True)
        if len(tags) not in range(5, 8):
            sys.exit(f"ERROR: expected 5-7 graded commands in {SRC[kind].name}, found {len(tags)}")
<<<<<<< HEAD
    print(f"[3/{steps}] checking {TODO_MD.relative_to(ROOT)} and {RUN_TXT.name}", flush=True)
    for p in (TODO_MD, RUN_TXT):
        if not p.is_file():
            sys.exit(f"ERROR: {p} is missing (it is written by hand)")
    print(f"[4/{steps}] writing {ZIP.relative_to(ROOT)}", flush=True)
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for p in (DST["find"], DST["agg"], TODO_MD, RUN_TXT):
=======
    print(f"[3/{steps}] checking {TODO_MD.relative_to(ROOT)}", flush=True)
    if not TODO_MD.is_file():
        sys.exit(f"ERROR: {TODO_MD} is missing (it is written by hand)")
    print(f"[4/{steps}] writing {ZIP.relative_to(ROOT)}", flush=True)
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for p in (DST["find"], DST["agg"], TODO_MD):
>>>>>>> b377f19699642b48dfcba3b64609579a30110970
            info = zipfile.ZipInfo(f"nidhi_kit/{p.name}", ZIP_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, p.read_bytes())
    print(f"done: {ZIP.relative_to(ROOT)} ({ZIP.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
