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
    ("F3-not-embedded", "finds", "F3", '"artist.country": { $in', 'country: { $in', "country lives in the embedded artist"),
    ("F4-nor-branch-dropped", "finds", "F4", ',\n            { "artist.verified": false } ]', " ]", "features unverified artists who cannot be paid"),
    ("F5-no-elemMatch", "finds", "F5",
     '{ scores: { $elemMatch: { "model.version_label": "beardown_rrm",\n                            scored_on: { $lt: ISODate("2026-04-01T00:00:00Z") } } } }',
     '{ "scores.model.version_label": "beardown_rrm", "scores.scored_on": { $lt: ISODate("2026-04-01T00:00:00Z") } }',
     "re-scores a track whose OTHER model ran before the date"),
    ("A1-sum-not-avg", "aggs", "A1", 'mean_top_prob:     { $avg:', 'mean_top_prob:     { $sum:', "total reported as a mean"),
    ("A2-threshold", "aggs", "A2", 'NumberDecimal("0.10")', 'NumberDecimal("0.20")', "weaker second genres disappear"),
    ("A3-unscored-cards", "aggs", "A3", '{ $match: { ingest_status: "scored" } }', '{ $match: { ingest_status: { $ne: "x" } } }',
     "cards for rejected and unscored uploads"),
    ("F6-not-embedded", "finds", "F6", '{ "artist.artist_id": 1048 }', '{ artist_id: 1048 }', "artist_id lives in the embedded artist"),
    ("F7-no-not", "finds", "F7", 'scores: { $not: { $elemMatch: { "model.version_label": "beardown_rrm" } } } }',
     'scores: { $elemMatch: { "model.version_label": { $ne: "beardown_rrm" } } } }',
     "'some score is not rrm' is not 'no score is rrm'"),
    ("A4-top-one", "aggs", "A4", 'sortBy: { probability: -1 } } }, 2 ]', 'sortBy: { probability: -1 } } }, 1 ]',
     "a single genre is not a blend"),
    ("A5-all-artists-pushed", "aggs", "A5", 'titles:     { $push: "$title" }', 'titles:     { $addToSet: "$artist.stage_name" }',
     "titles replaced by artists: the dashboard no longer shows which uploads are stuck"),
    ("A6-verified-only", "aggs", "A6", '  { $group: {\n      _id: { $ifNull:', '  { $match: { "artist.verified": true } },\n  { $group: {\n      _id: { $ifNull:',
     "held payouts vanish from the readiness report"),
    ("A7-per-score", "aggs", "A7",
     '  { $group: {\n      _id: "$_id",\n      title: { $first: "$title" },\n      max_divergence: { $max: "$scores.model_divergence" } } },\n  { $sort: { max_divergence: 1, _id: 1 } },\n  { $bucket: {\n      groupBy: "$max_divergence",',
     '  { $bucket: {\n      groupBy: "$scores.model_divergence",',
     "counts every model's score, so a recording scored by two models is counted twice"),
    # A $min-for-$max mutant on A7 survives: on this data every recording's smallest and largest divergence
    # fall in the same bucket (README, "What it could miss"); A7-per-score is used instead.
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
