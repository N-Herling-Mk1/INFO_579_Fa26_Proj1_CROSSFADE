"""The Project 3 use cases (p3_use_cases.json) against the deliverables (INFO 579 Project 3).

  inventory    7 use cases for the find requirements, 7 for the pipeline requirements, and 2 designed-to-fail
               use cases per query file; ids P3-UC-01.. in order; every brief requirement 1(a)-(e) and
               2(a)-(e) covered by at least one use case.
  mapping      the graded commands in each file are exactly the commands the use cases name, one each; each
               command's comment names its use case (id and title) and the Project 1 use cases it adapts.
  coverage     for each use case, the requirements it claims (covers), the requirements its command's
               comment declares, and the requirements the command really uses (read from the captured
               filter / projection / pipeline) are the same set.
  results      each command returns what its use case expects (rows, and the key values in order where the
               pipeline sorts); the expectations were computed by oracle.py, not by MongoDB.
  errors       each designed-to-fail example sits in the file's labelled designed-to-fail section, exactly
               as the use case writes it, wrapped in designedToFail("<tag>", "<use case>", <code>, ...);
               running it on its own raises the error code the use case states; and running the whole file
               prints its three-line block for it:
                   ** [failure test - designed to fail] **
                   (error code)===><tag> (<use case>): error <code> <codeName>
                   (error status)==>(as expected): <MongoDB's message>
               while the graded commands still run clean (one captured call each).

Run:  python -m pytest project3/tests/test_use_cases.py -v      (repo root)
"""
import json
import os
import pathlib
import re
import tempfile
from decimal import Decimal

import pytest

from conftest import parse_commands, canon, find_features, agg_features, error_part

FILES = {"find": "finds", "pipeline": "aggs"}


def load_use_cases():
    """Read at import time, because the use cases parametrize the tests (same search order as conftest)."""
    here = pathlib.Path(__file__).resolve().parent
    given = [pathlib.Path(os.environ["CROSSFADE_P3_USE_CASES"])] if os.environ.get("CROSSFADE_P3_USE_CASES") else []
    for p in given + [here / "p3_use_cases.json", pathlib.Path.cwd() / "p3_use_cases.json", here.parent / "data" / "p3_use_cases.json"]:
        if p.is_file():
            return json.loads(p.read_text(encoding="utf-8"))["useCases"]
    return []


UCS = load_use_cases()
WORK = [u for u in UCS if not u.get("error")]
ERRS = [u for u in UCS if u.get("error")]


def tag_of(u):
    return (u["find"] + u["pipelines"])[0]


def file_key(u):
    return "finds" if tag_of(u).lstrip("E").startswith("F") else "aggs"


@pytest.fixture(scope="module")
def run(env, built):
    out = {}
    for key in ("finds", "aggs"):
        cmds = parse_commands(env.files[key])
        calls, err, cp = env.capture(env.files[key])
        assert err is None, f"{env.files[key].name} raised: {err}"
        assert len(calls) == len(cmds), f"{len(calls)} calls captured for {len(cmds)} tagged commands"
        out[key] = {"cmds": {c.tag: c for c in cmds}, "calls": {c.tag: call for c, call in zip(cmds, calls)},
                    "text": env.files[key].read_text(encoding="utf-8"), "stdout": cp.stdout}
    print(f"\n[use cases] {len(WORK)} working + {len(ERRS)} designed to fail, from {env.files['p3_use_cases'].name}")
    return out


def get(doc, path):
    for k in path.split("."):
        doc = doc[k]
    return doc


# ----------------------------------------------------------------------------- inventory
def test_inventory(env):
    ucs = json.loads(env.files["p3_use_cases"].read_text(encoding="utf-8"))["useCases"]
    assert [u["id"] for u in ucs] == [f"P3-UC-{i:02d}" for i in range(1, len(ucs) + 1)], "ids in order, no gaps"
    work = [u for u in ucs if not u.get("error")]
    assert sum(1 for u in work if u["find"]) == 7, "7 use cases for the find requirements"
    assert sum(1 for u in work if u["pipelines"]) == 7, "7 use cases for the pipeline requirements"
    errs = [u for u in ucs if u.get("error")]
    assert sum(1 for u in errs if u["find"]) == 2 and sum(1 for u in errs if u["pipelines"]) == 2, "2 designed-to-fail per file"
    tags = [t for u in work for t in u["find"] + u["pipelines"]]
    assert len(tags) == len(set(tags)), "each command belongs to one use case"


@pytest.mark.parametrize("req", [f"{g}{k}" for g in "12" for k in "abcde"])
def test_every_requirement_has_a_use_case(req):
    assert any(req in u["covers"] for u in WORK), f"no use case covers {req}"


# ----------------------------------------------------------------------------- mapping
@pytest.mark.parametrize("key", ["finds", "aggs"])
def test_file_commands_are_the_use_case_commands(run, key):
    want = sorted((tag_of(u) for u in WORK if file_key(u) == key), key=lambda t: int(t[1:]))
    have = list(run[key]["cmds"])
    assert have == want, f"file has {have}, use cases name {want}"


@pytest.mark.parametrize("u", WORK, ids=[u["id"] for u in WORK])
def test_comment_names_its_use_case(run, u):
    cmd = run[file_key(u)]["cmds"][tag_of(u)]
    flat = " ".join(l.lstrip("/ ").strip() for l in cmd.comment.splitlines())
    assert f"Use case {u['id']}: {u['title']}." in flat, f"comment of {tag_of(u)} must name {u['id']} and its title"
    assert set(cmd.use_cases) == set(u["from"]), f"header lists {cmd.use_cases}, use case adapts {u['from']}"
    assert f"Expected: {u['expect']['rows']} " in flat, "the comment's Expected line must match the use case"


# ----------------------------------------------------------------------------- coverage
@pytest.mark.parametrize("u", WORK, ids=[u["id"] for u in WORK])
def test_covers_declared_and_used(run, u):
    key, tag = file_key(u), tag_of(u)
    group = "1" if key == "finds" else "2"
    claimed = {c[1] for c in u["covers"] if c[0] == group}
    declared = set(run[key]["cmds"][tag].declared)
    used = (find_features if key == "finds" else agg_features)(run[key]["calls"][tag])
    assert claimed == declared, f"use case claims {sorted(claimed)}, comment declares {sorted(declared)}"
    assert claimed == used, f"use case claims {sorted(claimed)}, command really uses {sorted(used)}"


# ----------------------------------------------------------------------------- results
@pytest.mark.parametrize("u", WORK, ids=[u["id"] for u in WORK])
def test_expected_result(run, u):
    e = u["expect"]
    rows = run[file_key(u)]["calls"][tag_of(u)]["result"]
    assert len(rows) == e["rows"], f"{len(rows)} rows, use case expects {e['rows']}"
    got = [canon(get(r, e["key"])) for r in rows]
    # a numeric string in the JSON stands for a Decimal128 key (A7's bucket bounds)
    want = [canon(Decimal(v)) if isinstance(v, str) and re.fullmatch(r"-?\d+(\.\d+)?", v) else canon(v) for v in e["values"]]
    if not e["ordered"]:
        got, want = sorted(map(str, got)), sorted(map(str, want))
    assert got == want, f"{e['key']}: got {got}, use case expects {want}"


# ----------------------------------------------------------------------------- designed to fail
FAIL_LABEL = "** [failure test - designed to fail] **"


def executable(code):
    """Code lines only (no comments, no blank lines), each stripped, so indentation does not matter."""
    return "\n".join(l.strip() for l in code.replace("\r\n", "\n").splitlines() if l.strip() and not l.strip().startswith("//"))


@pytest.mark.parametrize("u", ERRS, ids=[u["id"] for u in ERRS])
def test_error_example_in_file(run, u):
    text = run[file_key(u)]["text"].replace("\r\n", "\n")
    errs = error_part(text)
    assert errs, "the file has no labelled designed-to-fail section (// DESIGNED TO FAIL ...)"
    code = u["expect"]["error_code"]
    assert f'designedToFail("{u["tag"]}", "{u["id"]}", {code}, () =>' in errs, \
        f'{u["tag"]} must run as designedToFail("{u["tag"]}", "{u["id"]}", {code}, () => ...)'
    assert executable(u["code"]) in executable(errs), f"{u['tag']} is not in the designed-to-fail section as the use case writes it"
    assert f"Use case {u['id']}: {u['title']}." in " ".join(l.lstrip("/ ").strip() for l in errs.splitlines()), "names its use case"
    assert executable(u["code"]) not in executable(text[: len(text) - len(errs)]), "must not sit among the graded commands"


CODE_TAG, STATUS_TAG = "(error code)===>", "(error status)==>"


@pytest.mark.parametrize("u", ERRS, ids=[u["id"] for u in ERRS])
def test_error_example_reported_when_file_runs(run, u):
    lines = [l.rstrip() for l in run[file_key(u)]["stdout"].splitlines()]
    hits = [i for i, l in enumerate(lines) if l.startswith(f"{CODE_TAG}{u['tag']} ({u['id']}):")]
    assert len(hits) == 1, f"expected one '{CODE_TAG}{u['tag']} ({u['id']})' line when the file runs, got {len(hits)}\n" + "\n".join(lines)
    i = hits[0]
    assert i > 0 and lines[i - 1] == FAIL_LABEL, f"the line before must be the header {FAIL_LABEL!r}, got {lines[i - 1]!r}"
    assert i + 1 < len(lines) and lines[i + 1].startswith(STATUS_TAG), f"the line after must start with {STATUS_TAG!r}"
    code = u["expect"]["error_code"]
    assert re.fullmatch(rf"{re.escape(CODE_TAG + u['tag'])} \({u['id']}\): error {code}( \S+)?", lines[i]), lines[i]
    assert lines[i + 1].startswith(f"{STATUS_TAG}(as expected): "), lines[i + 1]


@pytest.mark.parametrize("u", ERRS, ids=[u["id"] for u in ERRS])
def test_error_example_raises(env, built, u):
    code = executable(u["code"]).rstrip().rstrip(";")
    js = ('db = db.getSiblingDB("crossfade");\n'
          f"try {{ const r = ({code}); if (r && r.toArray) r.toArray(); print('NO_ERROR'); }}\n"
          "catch (e) { print('ERROR_CODE ' + e.code); }\n")
    with tempfile.TemporaryDirectory() as td:
        p = pathlib.Path(td) / "err.js"
        p.write_text(js, encoding="utf-8")
        cp = env.mongosh_run(p)
    m = re.search(r"ERROR_CODE (\d+)", cp.stdout)
    assert m, f"{u['tag']} did not fail: {cp.stdout.strip()} {cp.stderr.strip()}"
    assert int(m.group(1)) == u["expect"]["error_code"], f"error code {m.group(1)}, use case states {u['expect']['error_code']}"
