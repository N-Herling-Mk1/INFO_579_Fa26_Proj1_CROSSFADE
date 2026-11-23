"""Planted bugs: proof that test_queries.py can fail.

Each mutant is one plausible mistake in one command (a dropped $elemMatch, a case-sensitive $regex, a
missing $nor branch, ...). The mutated script is run through the same capture shim, and the mutant must
be KILLED: its result for that command must differ from the oracle's answer. A surviving mutant means the
sample data cannot tell the bug apart from the right query, i.e. a hole in what the tests can see.

Run:  python -m pytest project3/tests/test_mutants.py -v      (repo root)
"""
import pathlib
import tempfile

import pytest

from conftest import parse_commands, canon
from oracle import oracle_docs, find_answers, agg_answers, UNORDERED_FIELDS

# (id, file key, tag, old text, new text, why it is a bug)
MUTANTS = [
    ("F1-case-sensitive", "finds", "F1", ', $options: "i"', "", "search box misses 'Static' with a capital S"),
    ("F2-no-elemMatch", "finds", "F2",
     '{ scores: { $elemMatch: { "model.version_label": "beardown_rrm",\n                            posterior_entropy: { $gte: NumberDecimal("0.6") } } } }',
     '{ "scores.model.version_label": "beardown_rrm", "scores.posterior_entropy": { $gte: NumberDecimal("0.6") } }',
     "model and entropy may come from different scores; $ returns the wrong score"),
    ("F3-inner-no-elemMatch", "finds", "F3",
     'probabilities: { $elemMatch: { "genre.name": "hiphop", probability: { $gte: NumberDecimal("0.25") } } }',
     '"probabilities.genre.name": "hiphop", "probabilities.probability": { $gte: NumberDecimal("0.25") }',
     "hip-hop and the 0.25 threshold may be different probabilities"),
    ("F4-not-embedded", "finds", "F4", '"artist.country": { $in', 'country: { $in', "country lives in the embedded artist"),
    ("F5-nor-branch-dropped", "finds", "F5", ',\n            { "artist.verified": false } ]', " ]", "features unverified artists who cannot be paid"),
    ("F6-rejected-kept", "finds", "F6", ', ingest_status: { $ne: "rejected" }', "", "rejected uploads counted as backlog"),
    ("F7-no-elemMatch", "finds", "F7",
     '{ scores: { $elemMatch: { "model.version_label": "beardown_rrm",\n                            scored_on: { $lt: ISODate("2026-04-01T00:00:00Z") } } } }',
     '{ "scores.model.version_label": "beardown_rrm", "scores.scored_on": { $lt: ISODate("2026-04-01T00:00:00Z") } }',
     "re-scores a track whose OTHER model ran before the date"),
    ("A1-sum-not-avg", "aggs", "A1", 'mean_top_prob:     { $avg:', 'mean_top_prob:     { $sum:', "total reported as a mean"),
    ("A2-all-models", "aggs", "A2", '  { $match: { "scores.model.version_label": "beardown_rrm" } },\n  { $sort: { "scores.top_probability": -1 } },',
     '  { $sort: { "scores.top_probability": -1 } },', "shelves mix every model's verdict"),
    ("A3-threshold", "aggs", "A3", 'NumberDecimal("0.10")', 'NumberDecimal("0.20")', "weaker second genres disappear"),
    ("A4-unscored-cards", "aggs", "A4", '{ $match: { ingest_status: "scored" } }', '{ $match: { ingest_status: { $ne: "x" } } }',
     "cards for rejected and unscored uploads"),
    ("A5-gte", "aggs", "A5", '{ $gt: [{ $size: "$top_genres" }, 1] }', '{ $gte: [{ $size: "$top_genres" }, 1] }',
     "every scored track lands in the review queue"),
    ("A6-max-not-avg", "aggs", "A6", 'mean_entropy: { $avg: "$scores.posterior_entropy" }', 'mean_entropy: { $max: "$scores.posterior_entropy" }',
     "ranks artists by one outlier score"),
]


@pytest.fixture(scope="module")
def answers(env, built):
    docs, _ = oracle_docs(env.files["data"])
    return {**find_answers(docs), **agg_answers(docs)}


def result_for(env, path, tag):
    calls, err, _ = env.capture(path)
    if err:
        return None, err
    tags = [c.tag for c in parse_commands(path)]
    return calls[tags.index(tag)]["result"], None


def same(tag, got, want):
    if tag.startswith("F"):
        k = lambda d: str(d["_id"])
        return sorted((canon(d) for d in got), key=k) == sorted((canon(d) for d in want), key=k)
    un = UNORDERED_FIELDS.get(tag, [])
    return [canon(r, un) for r in got] == [canon(r, un) for r in want]


@pytest.mark.parametrize("mid,key,tag,old,new,why", MUTANTS, ids=[m[0] for m in MUTANTS])
def test_mutant_killed(env, answers, mid, key, tag, old, new, why):
    src = env.files[key].read_text(encoding="utf-8")
    assert src.count(old) >= 1, f"mutation anchor not found in {env.files[key].name} (file changed?)"
    with tempfile.TemporaryDirectory() as td:
        p = pathlib.Path(td) / env.files[key].name
        p.write_text(src.replace(old, new), encoding="utf-8")   # every occurrence (F1 has two $regex)
        got, err = result_for(env, p, tag)
    if err:
        return  # the mutant does not even run: killed
    assert not same(tag, got, answers[tag]), f"mutant SURVIVED ({why}): the sample data cannot tell this bug apart"
