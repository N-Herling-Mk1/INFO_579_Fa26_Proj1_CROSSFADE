"""Tasks 3 and 4: find_queries.js and aggregate_pipelines.js (INFO 579 Project 3).

  contract     every command has a `// [F#]` / `// [A#]` comment naming its use cases (UC-##, which must
               exist in use_cases.json) and the brief requirements it covers; the requirements it
               declares are ones it really uses (read from the captured filter / projection / pipeline,
               not from the text); find has a filter AND a projection; a pipeline has at least 2 stages
               besides $sort, $limit and $skip.
  correctness  each result equals the independent answer from data.csv (oracle.py): same documents,
               same projected fields and values; pipelines with a $sort also in the same order.
  coverage     5 to 7 commands per file, tags unique and in order, every command commented, and every
               requirement (a)-(e) met at least once by what the commands actually do.

Run:  python -m pytest project3/tests/test_queries.py -v      (repo root)
"""
import json

import pytest

from conftest import (parse_commands, count_calls, canon, find_features, agg_features, counted_stages)
from oracle import oracle_docs, find_answers, agg_answers, UNORDERED_FIELDS

FIND_REQ = {"a": "$regex", "b": "$elemMatch", "c": "query on embedded documents",
            "d": "positional $ projection", "e": "$nor"}
AGG_REQ = {"a": "$unwind", "b": "$group with accumulators", "c": "$group with $push",
           "d": "$project with $filter", "e": "$project that reshapes"}


@pytest.fixture(scope="module")
def data(env, built):
    docs, _ = oracle_docs(env.files["data"])
    ucs = {u["id"] for u in json.loads(env.files["use_cases"].read_text(encoding="utf-8"))["useCases"]}
    out = {"ucs": ucs, "find": {}, "aggregate": {}}
    for kind, key in (("find", "finds"), ("aggregate", "aggs")):
        cmds = parse_commands(env.files[key])
        calls, err, cp = env.capture(env.files[key])
        print(f"[capture] {env.files[key].name}: {len(calls)} call(s)")
        out[kind] = {"cmds": cmds, "calls": calls, "error": err, "path": env.files[key]}
    out["find_ans"], out["agg_ans"] = find_answers(docs), agg_answers(docs)
    return out


def pair(data, kind, tag):
    d = data[kind]
    assert d["error"] is None, f"script raised: {d['error']}"
    tags = [c.tag for c in d["cmds"]]
    assert len(d["calls"]) == len(tags), f"{len(d['calls'])} calls captured for {len(tags)} tagged commands"
    i = tags.index(tag)
    return d["cmds"][i], d["calls"][i]


# Dec 11, 2026: 7 find queries and 7 pipelines, the top of the brief's 5-7 range.
FIND_TAGS = [f"F{i}" for i in range(1, 8)]
AGG_TAGS = [f"A{i}" for i in range(1, 8)]


# ----------------------------------------------------------------------------- find
@pytest.mark.parametrize("tag", FIND_TAGS)
def test_find_contract(data, tag):
    cmd, call = pair(data, "find", tag)
    assert call["op"] == "find" and call["collection"] == "tracks"
    assert call["filter"], "brief: every find needs a filter"
    assert call["projection"], "brief: every find needs a projection"
    assert cmd.use_cases and set(cmd.use_cases) <= data["ucs"], f"use cases {cmd.use_cases} not all in use_cases.json"
    have = find_features(call)
    missing = set(cmd.declared) - have
    assert not missing, f"declares {[FIND_REQ[m] for m in missing]} but does not use it"
    assert len(cmd.comment.splitlines()) >= 3, "comment must explain the business purpose"


@pytest.mark.parametrize("tag", FIND_TAGS)
def test_find_correct(data, tag):
    _, call = pair(data, "find", tag)
    got = sorted((canon(d) for d in call["result"]), key=lambda d: str(d["_id"]))
    want = sorted((canon(d) for d in data["find_ans"][tag]), key=lambda d: str(d["_id"]))
    assert [d["_id"] for d in got] == [d["_id"] for d in want], "different documents returned"
    assert got == want, "same documents, different projected fields or values"
    assert want, "the sample data must give this query at least one result"


# ----------------------------------------------------------------------------- aggregate
@pytest.mark.parametrize("tag", AGG_TAGS)
def test_agg_contract(data, tag):
    cmd, call = pair(data, "aggregate", tag)
    assert call["op"] == "aggregate" and call["collection"] == "tracks"
    st = counted_stages(call)
    assert len(st) >= 2, f"brief: at least 2 stages besides $sort/$limit/$skip; counted {st}"
    assert cmd.use_cases and set(cmd.use_cases) <= data["ucs"]
    have = agg_features(call)
    missing = set(cmd.declared) - have
    assert not missing, f"declares {[AGG_REQ[m] for m in missing]} but does not use it"
    assert len(cmd.comment.splitlines()) >= 3


@pytest.mark.parametrize("tag", AGG_TAGS)
def test_agg_correct(data, tag):
    _, call = pair(data, "aggregate", tag)
    un = UNORDERED_FIELDS.get(tag, [])
    got = [canon(r, un) for r in call["result"]]
    want = [canon(r, un) for r in data["agg_ans"][tag]]
    assert len(got) == len(want), f"{len(got)} rows, want {len(want)}"
    assert got == want
    assert want, "the sample data must give this pipeline at least one row"


# ----------------------------------------------------------------------------- file-level coverage
@pytest.mark.parametrize("kind,key,method,prefix", [("find", "finds", "find", "F"), ("aggregate", "aggs", "aggregate", "A")])
def test_file_shape(data, env, kind, key, method, prefix):
    cmds = data[kind]["cmds"]
    assert 5 <= len(cmds) <= 7, f"brief: 5-7 commands, found {len(cmds)}"
    assert [c.tag for c in cmds] == [f"{prefix}{i}" for i in range(1, len(cmds) + 1)], "tags unique and in order"
    assert count_calls(env.files[key], method) == len(cmds), "every command must sit under its own tagged comment"


@pytest.mark.parametrize("kind,feat,req", [("find", find_features, FIND_REQ), ("aggregate", agg_features, AGG_REQ)])
def test_requirements_covered(data, kind, feat, req):
    have = {}
    for cmd, call in zip(data[kind]["cmds"], data[kind]["calls"]):
        for f in feat(call):
            have.setdefault(f, []).append(cmd.tag)
    print(f"\n[coverage] {kind}: " + ", ".join(f"({k}) {req[k]}: {have.get(k, [])}" for k in sorted(req)))
    missing = [req[k] for k in req if k not in have]
    assert not missing, f"no command uses: {missing}"
