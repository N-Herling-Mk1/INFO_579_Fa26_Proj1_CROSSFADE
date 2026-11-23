"""Tasks 1 and 2: collection.json and collection_creation.js (INFO 579 Project 3).

  json      collection.json parses as Extended JSON and is exactly the denormalization of data.csv that
            oracle.py builds on its own: 15 documents, every Project 1 column of the 6 tables at its level,
            right BSON type, DECIMAL scale kept, no foreign-key columns, primary keys kept.
  boundary  the brief's minimums: at least 3 related tables, at least 5 documents, embedded documents.
  creation  collection_creation.js runs clean in mongosh, twice, and leaves exactly collection.json in
            crossfade.tracks (same values, same BSON types).
  validator the $jsonSchema validator accepts a valid new track and refuses each Project 1 rule broken
            one at a time (code 121, DocumentValidationFailure).
  indexes   the three indexes exist; a duplicate audio checksum is refused (E11000), as in Project 1.

Run:  python -m pytest project3/tests/test_collection.py -v      (repo root)
"""
import copy
from decimal import Decimal

import pytest
from bson import json_util, Decimal128

from conftest import canon
from oracle import oracle_docs, SPEC, FKS

LEVELS = {  # where each table's row lives in a document
    "track": lambda d: [d],
    "artist": lambda d: [d["artist"]],
    "track_score": lambda d: d["scores"],
    "scoring_model": lambda d: [s["model"] for s in d["scores"]],
    "genre": lambda d: [s["top_genre"] for s in d["scores"]] + [p["genre"] for s in d["scores"] for p in s["probabilities"]],
    "genre_probability": lambda d: [p for s in d["scores"] for p in s["probabilities"]],
}
NESTED = {"track": {"artist", "scores", "_id"}, "track_score": {"model", "top_genre", "probabilities"},
          "genre_probability": {"genre"}}


@pytest.fixture(scope="module")
def cj(env):
    return json_util.loads(env.files["collection"].read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def oracle(env):
    return oracle_docs(env.files["data"])


def expected_field_set(table):
    cols = {c for c, _, _ in SPEC[table]} - FKS.get(table, set())
    if table == "track":
        cols = (cols - {"track_id"}) | {"_id"}
    return cols | NESTED.get(table, set())


# ----------------------------------------------------------------------------- json
def test_json_is_list_of_15(cj):
    assert isinstance(cj, list) and len(cj) == 15


@pytest.mark.parametrize("table", list(LEVELS))
def test_json_fields_per_level(cj, table):
    want = expected_field_set(table)
    for d in cj:
        for node in LEVELS[table](d):
            assert set(node) == want, f"{table} at _id {d['_id']}: {sorted(set(node) ^ want)}"


@pytest.mark.parametrize("table", ["track", "track_score", "genre_probability"])
def test_json_no_foreign_key_columns(cj, table):
    for d in cj:
        for node in LEVELS[table](d):
            leaked = FKS[table] & set(node)
            assert not leaked, f"FK column(s) {leaked} kept at {table} level in _id {d['_id']}"


def test_json_primary_keys_kept(cj, oracle):
    docs, T = oracle
    assert sorted(d["_id"] for d in cj) == sorted(r["track_id"] for r in T["track"])
    assert all("artist_id" in d["artist"] for d in cj)
    assert all("model_id" in s["model"] and "genre_id" in s["top_genre"] for d in cj for s in d["scores"])
    assert all("genre_id" in p["genre"] for d in cj for s in d["scores"] for p in s["probabilities"])


def bson_kind(v):
    if v is None: return None
    if isinstance(v, bool): return "bool"
    if isinstance(v, int): return "int"
    if isinstance(v, Decimal128): return "dec"
    if isinstance(v, str): return "str"
    if isinstance(v, bytes): return "bin"
    if hasattr(v, "isoformat"): return "date"
    return type(v).__name__


@pytest.mark.parametrize("table", list(LEVELS))
def test_json_bson_types_and_scale(cj, table):
    for d in cj:
        for node in LEVELS[table](d):
            for col, kind, scale in SPEC[table]:
                key = "_id" if (table, col) == ("track", "track_id") else col
                if key not in node:
                    continue
                v = node[key]
                k = bson_kind(v)
                want = {"datetime": "date"}.get(kind, kind)
                assert k in (want, None), f"{table}.{col} in _id {d['_id']}: {k}, want {want}"
                if k == "dec":
                    exp = -v.to_decimal().as_tuple().exponent
                    assert exp == scale, f"{table}.{col} = {v} has scale {exp}, Project 1 DECIMAL scale is {scale}"


def test_json_values_equal_data_csv(cj, oracle):
    docs, _ = oracle
    got = sorted(cj, key=lambda d: d["_id"])
    for g, w in zip(got, docs):
        assert canon(g) == canon(w), f"_id {w['_id']} differs from data.csv"


def test_json_every_row_embedded_once(cj, oracle):
    _, T = oracle
    assert sum(len(d["scores"]) for d in cj) == len(T["track_score"])
    assert sum(len(s["probabilities"]) for d in cj for s in d["scores"]) == len(T["genre_probability"])
    assert all(len(s["probabilities"]) == 10 for d in cj for s in d["scores"]), "rule I2: ten probabilities per score"


# ----------------------------------------------------------------------------- boundary minimums
def test_boundary_minimums(cj):
    tables_present = {t for t in LEVELS if any(LEVELS[t](d) for d in cj)}
    assert len(tables_present) >= 3, "at least 3 related tables"
    assert len(cj) >= 5, "at least 5 documents"
    assert all(isinstance(d["artist"], dict) and isinstance(d["scores"], list) for d in cj), "embedded documents"


# ----------------------------------------------------------------------------- creation script
def test_creation_runs_clean(built):
    assert built.returncode == 0
    assert "error" not in (built.stdout + built.stderr).lower(), built.stdout + built.stderr


def test_creation_result_equals_collection_json(env, built, cj):
    from bson.codec_options import CodecOptions
    raw = env.db.get_collection("tracks", codec_options=CodecOptions())
    got = sorted(raw.find(), key=lambda d: d["_id"])
    want = sorted(cj, key=lambda d: d["_id"])
    assert len(got) == len(want) == 15
    for g, w in zip(got, want):
        # same values AND same BSON types: compare canonical Extended JSON
        assert json_util.dumps(g, json_options=json_util.CANONICAL_JSON_OPTIONS) == \
               json_util.dumps(w, json_options=json_util.CANONICAL_JSON_OPTIONS), f"_id {w['_id']}"


def test_creation_is_rerunnable(env, built):
    cp = env.mongosh_run(env.files["creation"])
    assert cp.returncode == 0, cp.stderr
    assert env.db.tracks.count_documents({}) == 15


# ----------------------------------------------------------------------------- validator
def _valid_new(env):
    d = copy.deepcopy(env.db.tracks.find_one({"_id": 4817}))
    d["_id"] = 990001
    d["audio_checksum"] = bytes(range(32))
    return d


BREAKS = {
    "probability 1.2 (ck_genre_probability_1)": lambda d: d["scores"][0]["probabilities"][0].__setitem__("probability", Decimal128("1.2000")),
    "unknown ingest_status (ENUM)":            lambda d: d.__setitem__("ingest_status", "pending"),
    "duration 0 (ck_track_1)":                 lambda d: d.__setitem__("duration", 0),
    "9 probabilities (rule I2)":                lambda d: d["scores"][0]["probabilities"].pop(),
    "payout_rate 0 (ck_artist_1)":             lambda d: d["artist"].__setitem__("payout_rate", Decimal128("0.00000")),
    "title missing (NOT NULL)":                lambda d: d.pop("title"),
    "country 3 letters (CHAR(2))":             lambda d: d["artist"].__setitem__("country", "USA"),
    "fusion_type unknown (ENUM)":              lambda d: d["scores"][0]["model"].__setitem__("fusion_type", "mlp"),
    "segment_variance 0.3 (ck_track_score_4)": lambda d: d["scores"][0].__setitem__("segment_variance", Decimal128("0.3000")),
    "genre_id 10 (ck_genre_1)":                lambda d: d["scores"][0]["top_genre"].__setitem__("genre_id", 10),
    "probability stored as double (type)":     lambda d: d["scores"][0]["probabilities"][0].__setitem__("probability", 0.5),
}


def test_validator_accepts_valid_track(env, built):
    d = _valid_new(env)
    try:
        env.db.tracks.insert_one(d)
    finally:
        env.db.tracks.delete_one({"_id": d["_id"]})


@pytest.mark.parametrize("rule", list(BREAKS))
def test_validator_refuses(env, built, rule):
    from pymongo.errors import WriteError
    d = _valid_new(env)
    BREAKS[rule](d)
    try:
        with pytest.raises(WriteError) as ei:
            env.db.tracks.insert_one(d)
        assert ei.value.code == 121, ei.value
    finally:
        env.db.tracks.delete_one({"_id": d["_id"]})
    assert env.db.tracks.count_documents({}) == 15


# ----------------------------------------------------------------------------- indexes
def test_indexes(env, built):
    ix = {i["name"]: i for i in env.db.tracks.list_indexes()}
    assert ix["uq_audio_checksum"]["unique"] is True and dict(ix["uq_audio_checksum"]["key"]) == {"audio_checksum": 1}
    assert dict(ix["ix_score_model_entropy"]["key"]) == {"scores.model.version_label": 1, "scores.posterior_entropy": 1}
    assert dict(ix["ix_artist_id"]["key"]) == {"artist.artist_id": 1}


def test_duplicate_upload_refused(env, built):
    from pymongo.errors import DuplicateKeyError
    d = _valid_new(env)
    d["audio_checksum"] = env.db.tracks.find_one({"_id": 4818})["audio_checksum"]
    try:
        with pytest.raises(DuplicateKeyError):
            env.db.tracks.insert_one(d)
    finally:
        env.db.tracks.delete_one({"_id": d["_id"]})
