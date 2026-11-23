"""Build the Project 3 `tracks` collection from the Project 1 sample data.

Writes two graded files from the same rows, so they cannot disagree:
    project3/deliverables/collection.json         Task 1: the collection, MongoDB Extended JSON (relaxed)
    project3/deliverables/collection_creation.js  Task 2: createCollection + $jsonSchema validator,
                                                  insertMany (mongosh literals), indexes

Source: project1/data_export/csv/*.csv, written from the graded data.xlsx by tools/export_p1_data.py (which
checks every cell against the workbook). Column types come from the Project 1 schema, so DECIMAL keeps its
scale and DATE/DATETIME/BINARY/BIT become Date, Decimal128, BinData and boolean.

Aggregate boundary (6 tables, one document per track; see project3/docs/p3_plan.md):
    track                        -> the document, _id = track_id
    artist                       -> artist{}                          (replaces track.artist_id)
    track_score                  -> scores[]                          (track_id, model_id, genre_id dropped)
    scoring_model                -> scores[].model{}
    genre (top genre)            -> scores[].top_genre{}
    genre_probability + genre    -> scores[].probabilities[].genre{}  (track_id, model_id, genre_id dropped)
Every primary-key VALUE survives (track_id as _id, artist_id / model_id / genre_id inside their embedded
documents); every foreign-key COLUMN is gone.

From the repository root:
    python project3/scripts/build_collection.py
"""
import base64
import csv
import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CSV_DIR = ROOT / "project1" / "data_export" / "csv"
SCHEMA = ROOT / "project1" / "source" / "physical_model" / "crossfade_schema.sql"
OUT = ROOT / "project3" / "deliverables"
TABLES = ("track", "artist", "track_score", "genre_probability", "scoring_model", "genre")

# Foreign-key columns, dropped: the link survives as nesting or as the embedded table's own PK.
DROP = {
    "track": {"artist_id"},
    "track_score": {"track_id", "model_id", "genre_id"},
    "genre_probability": {"track_id", "model_id", "genre_id"},
}


def step(i, n, msg):
    print(f"[{i}/{n}] {msg}", flush=True)


# ----------------------------------------------------------------------------- read
def column_types():
    """{table: {column: sql_type}} in schema order, from the CREATE TABLE statements."""
    types, table = {}, None
    for line in SCHEMA.read_text(encoding="utf-8").splitlines():
        m = re.match(r"CREATE TABLE (\w+)", line)
        if m:
            table = m.group(1); types[table] = {}; continue
        m = re.match(r"\s+(\w+) ([A-Z]+(?:\([\d,]+\))?)", line)
        if table and m and m.group(1) not in ("PRIMARY", "UNIQUE", "CONSTRAINT", "KEY"):
            types[table][m.group(1)] = m.group(2)
    return types


def read(table):
    with open(CSV_DIR / f"{table}.csv", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    return [{k.strip().lower().replace(" ", "_"): v for k, v in r.items()} for r in rows]


# ----------------------------------------------------------------------------- typed values
class Dec(str):   pass   # DECIMAL text with the column's scale kept, e.g. "0.00400"
class Day(str):   pass   # ISO date-time text, UTC
class Bin(bytes): pass   # BINARY(n)


def typed(value, sql_type):
    """CSV text -> Python value tagged with its BSON type. Empty cell = NULL."""
    if value == "":
        return None
    t = sql_type.upper()
    if t.startswith("DECIMAL"):
        scale = int(re.search(r",(\d+)\)", t).group(1))
        return Dec(f"{float(value):.{scale}f}")
    if t in ("TINYINT", "SMALLINT", "MEDIUMINT", "INT"):
        return int(value)
    if t == "DATE":
        return Day(f"{value}T00:00:00Z")
    if t == "DATETIME":
        return Day(datetime.strptime(value, "%Y-%m-%d %H:%M:%S").strftime("%Y-%m-%dT%H:%M:%SZ"))
    if t.startswith("BINARY"):
        return Bin(bytes.fromhex(value[2:] if value.lower().startswith("0x") else value))
    if t.startswith("BIT"):
        return value == "1"
    return value


def row_doc(table, row, types):
    return {c: typed(row[c], types[table][c]) for c in types[table] if c not in DROP.get(table, ())}


# ----------------------------------------------------------------------------- build
def build():
    types = column_types()
    T = {t: read(t) for t in TABLES}
    by = lambda t, col: {r[col]: r for r in T[t]}
    artist, model, genre = by("artist", "artist_id"), by("scoring_model", "model_id"), by("genre", "genre_id")
    docs = []
    for tr in sorted(T["track"], key=lambda r: int(r["track_id"])):
        d = {"_id": int(tr["track_id"])}
        d.update({k: v for k, v in row_doc("track", tr, types).items() if k != "track_id"})
        d["artist"] = row_doc("artist", artist[tr["artist_id"]], types)
        scores = []
        for s in sorted((r for r in T["track_score"] if r["track_id"] == tr["track_id"]), key=lambda r: int(r["model_id"])):
            sc = {"model": row_doc("scoring_model", model[s["model_id"]], types),
                  "top_genre": row_doc("genre", genre[s["genre_id"]], types)}
            sc.update(row_doc("track_score", s, types))
            probs = [p for p in T["genre_probability"] if p["track_id"] == s["track_id"] and p["model_id"] == s["model_id"]]
            sc["probabilities"] = [{"genre": row_doc("genre", genre[p["genre_id"]], types),
                                    **row_doc("genre_probability", p, types)}
                                   for p in sorted(probs, key=lambda r: int(r["genre_id"]))]
            scores.append(sc)
        d["scores"] = scores
        docs.append(d)
    return docs, T


# ----------------------------------------------------------------------------- writers
def to_ejson(v):
    """Relaxed Extended JSON (what mongoimport and bson.json_util read)."""
    if isinstance(v, dict):  return {k: to_ejson(x) for k, x in v.items()}
    if isinstance(v, list):  return [to_ejson(x) for x in v]
    if isinstance(v, Dec):   return {"$numberDecimal": str(v)}
    if isinstance(v, Day):   return {"$date": str(v)}
    if isinstance(v, Bin):   return {"$binary": {"base64": base64.b64encode(v).decode(), "subType": "00"}}
    return v


def to_shell(v, ind=0):
    """mongosh literal: NumberDecimal, ISODate, BinData."""
    pad, pad1 = "  " * ind, "  " * (ind + 1)
    if isinstance(v, dict):
        if all(not isinstance(x, (dict, list)) for x in v.values()) and len(v) <= 4:   # short leaf object on one line
            return "{ " + ", ".join(f"{json.dumps(k)}: {to_shell(x)}" for k, x in v.items()) + " }"
        return "{\n" + ",\n".join(f"{pad1}{json.dumps(k)}: {to_shell(x, ind + 1)}" for k, x in v.items()) + f"\n{pad}}}"
    if isinstance(v, list):
        if not v: return "[]"
        return "[\n" + ",\n".join(pad1 + to_shell(x, ind + 1) for x in v) + f"\n{pad}]"
    if isinstance(v, Dec):   return f'NumberDecimal("{v}")'
    if isinstance(v, Day):   return f'ISODate("{v}")'
    if isinstance(v, Bin):   return f'BinData(0, "{base64.b64encode(v).decode()}")'
    if v is None:            return "null"
    if v is True:            return "true"
    if v is False:           return "false"
    return json.dumps(v, ensure_ascii=False)


CREATION_HEAD = r'''// =============================================================================
// CROSSFADE · INFO 579 Project 3 · Task 2: collection_creation.js
// info579_group_1 (Herling, Nathan; Pabari, Nidhi Nilesh)
//
// Creates the `tracks` collection: one document per recording, with its artist,
// every model score and each score's ten genre probabilities embedded (6 Project 1
// tables: track, artist, track_score, scoring_model, genre_probability, genre).
// Run in mongosh:   mongosh --file collection_creation.js
// =============================================================================

// Work in the CROSSFADE database. MongoDB creates it on the first write below.
db = db.getSiblingDB("crossfade");

// Start from a clean collection so the script can be re-run during development:
// a second run would otherwise fail on duplicate _id values.
db.tracks.drop();

// Create `tracks` with a $jsonSchema validator that carries the Project 1 table
// rules into MongoDB: NOT NULL columns become required fields, ENUM columns become
// enums, CHECK constraints become minimum/maximum bounds, and column types become
// BSON types (DECIMAL -> decimal, DATE/DATETIME -> date, BINARY -> binData,
// BIT -> bool). The ingest pipeline (UC-04) then cannot store a probability of 1.2,
// a negative duration, or an ingest status the moderation queue does not know.
db.createCollection("tracks", {
  validator: { $jsonSchema: {
    bsonType: "object",
    required: ["_id", "title", "duration", "release_date", "audio_checksum", "ingest_status", "artist", "scores"],
    properties: {
      _id:            { bsonType: "int", minimum: 0, description: "track_id (Project 1 PK)" },
      title:          { bsonType: "string", maxLength: 128 },
      duration:       { bsonType: "int", minimum: 1, maximum: 65535, description: "seconds; ck_track_1 duration > 0" },
      release_date:   { bsonType: "date" },
      audio_checksum: { bsonType: "binData", description: "SHA-256 of the audio, BINARY(32)" },
      ingest_status:  { enum: ["awaiting scoring", "scored", "rejected"] },
      artist: {
        bsonType: "object",
        required: ["artist_id", "stage_name", "joined_date", "payout_rate", "verified"],
        properties: {
          artist_id:   { bsonType: "int", minimum: 0 },
          stage_name:  { bsonType: "string", maxLength: 64 },
          country:     { bsonType: ["string", "null"], minLength: 2, maxLength: 2, description: "ISO 3166-1 alpha-2; NULL allowed" },
          joined_date: { bsonType: "date" },
          payout_rate: { bsonType: "decimal", exclusiveMinimum: true, minimum: 0, maximum: 1, description: "ck_artist_1 payout_rate > 0" },
          verified:    { bsonType: "bool" }
        }
      },
      scores: {
        bsonType: "array",
        items: {
          bsonType: "object",
          required: ["model", "top_genre", "top_probability", "posterior_entropy", "scored_on", "probabilities"],
          properties: {
            model: {
              bsonType: "object",
              required: ["model_id", "version_label", "fusion_type", "embedding_dimension", "segment_length", "training_corpus", "holdout_accuracy", "deployed_on"],
              properties: {
                model_id:            { bsonType: "int", minimum: 0, maximum: 255 },
                version_label:       { bsonType: "string", maxLength: 32 },
                fusion_type:         { enum: ["concat", "gated"] },
                embedding_dimension: { bsonType: "int", minimum: 1 },
                segment_length:      { bsonType: "int", minimum: 1 },
                training_corpus:     { bsonType: "string", maxLength: 16 },
                holdout_accuracy:    { bsonType: "decimal", minimum: 0, maximum: 1 },
                deployed_on:         { bsonType: "date" }
              }
            },
            top_genre: {
              bsonType: "object",
              required: ["genre_id", "name"],
              properties: {
                genre_id:    { bsonType: "int", minimum: 0, maximum: 9 },
                name:        { bsonType: "string", maxLength: 9 },
                description: { bsonType: ["string", "null"], maxLength: 80 }
              }
            },
            top_probability:   { bsonType: "decimal", minimum: 0, maximum: 1 },
            posterior_entropy: { bsonType: "decimal", minimum: 0, maximum: 1 },
            model_divergence:  { bsonType: ["decimal", "null"], minimum: 0, maximum: 1 },
            segment_variance:  { bsonType: ["decimal", "null"], minimum: 0, maximum: 0.25 },
            scored_on:         { bsonType: "date" },
            probabilities: {
              bsonType: "array",
              minItems: 10, maxItems: 10,
              items: {
                bsonType: "object",
                required: ["genre", "probability"],
                properties: {
                  genre: {
                    bsonType: "object",
                    required: ["genre_id", "name"],
                    properties: {
                      genre_id:    { bsonType: "int", minimum: 0, maximum: 9 },
                      name:        { bsonType: "string", maxLength: 9 },
                      description: { bsonType: ["string", "null"], maxLength: 80 }
                    }
                  },
                  probability: { bsonType: "decimal", minimum: 0, maximum: 1 }
                }
              }
            }
          }
        }
      }
    }
  } },
  validationLevel: "strict",
  validationAction: "error"
});

// Load the catalogue: the 15 Project 1 recordings, each written once with its
// artist and all of its scores, the way the ingest service writes a track after
// scoring (UC-04, UC-11). Reference rows that no track uses drop out: artist 1049
// (no uploads yet) and scoring model 3 (beardown_rrm_cfg17, never scored a track).
db.tracks.insertMany(
'''

CREATION_TAIL = r''');

// Duplicate-upload guard (UC-04, UC-15): Project 1 kept audio_checksum UNIQUE
// (uq_track_audio_checksum). A unique index keeps that rule, so re-uploading the
// same audio file is refused with E11000 instead of creating a second track.
db.tracks.createIndex({ audio_checksum: 1 }, { unique: true, name: "uq_audio_checksum" });

// Station matching (UC-10, UC-12) looks for scores under one model inside an
// ambiguity window; a compound multikey index on the score's model and entropy
// serves that lookup without scanning every embedded score.
db.tracks.createIndex({ "scores.model.version_label": 1, "scores.posterior_entropy": 1 }, { name: "ix_score_model_entropy" });

// Payouts are grouped by artist (UC-01, UC-02). stage_name was UNIQUE in the
// artist table, but it repeats here (one copy per track), so this index cannot be
// unique; the artist's own key artist_id is indexed instead.
db.tracks.createIndex({ "artist.artist_id": 1 }, { name: "ix_artist_id" });
'''


def main():
    n = 5
    step(1, n, f"schema types + 6 tables from {CSV_DIR.relative_to(ROOT)}")
    docs, T = build()
    step(2, n, "checking the collection")
    ns = sum(len(d["scores"]) for d in docs)
    npb = sum(len(s["probabilities"]) for d in docs for s in d["scores"])
    assert len(docs) == len(T["track"]) == 15, "one document per track"
    assert ns == len(T["track_score"]), "every track_score row embedded once"
    assert npb == len(T["genre_probability"]), "every genre_probability row embedded once"
    assert all(len(s["probabilities"]) == 10 for d in docs for s in d["scores"]), "10 probabilities per score"
    for d in docs:   # no FK column survives at the levels where it was a column
        assert "artist_id" not in d and all(k not in s for s in d["scores"] for k in DROP["track_score"])
    print(f"      {len(docs)} documents, {ns} scores, {npb} probabilities", flush=True)

    OUT.mkdir(parents=True, exist_ok=True)
    step(3, n, "writing collection.json")
    cj = OUT / "collection.json"
    cj.write_text(json.dumps(to_ejson(docs), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    try:
        from bson import json_util
        back = json_util.loads(cj.read_text(encoding="utf-8"))
        assert len(back) == 15
        print("      bson.json_util.loads: ok", flush=True)
    except ImportError:
        print("      (pymongo not installed: skipped the bson.json_util parse check)", flush=True)

    step(4, n, "writing collection_creation.js")
    body = "[\n" + ",\n".join("  " + to_shell(d, 1) for d in docs) + "\n]"
    cc = OUT / "collection_creation.js"
    cc.write_text(CREATION_HEAD + body + "\n" + CREATION_TAIL, encoding="utf-8")

    step(5, n, f"wrote {cj.relative_to(ROOT)} ({cj.stat().st_size / 1024:.1f} KB), "
               f"{cc.relative_to(ROOT)} ({cc.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    sys.exit(main())
