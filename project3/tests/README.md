# CROSSFADE Project 3 tests (MongoDB)

These are our own QC; the brief doesn't ask for them. Full description, every test, and a downloadable kit: site page Project 3 > Tests (`#p3/tests`). pytest + pymongo against a real `mongod`, with the query scripts run in `mongosh` through `capture.js`.
The expected answers come from `oracle.py`, which builds the documents again from `data.csv` in plain Python. It doesn't read the deliverables, the schema file or `build_collection.py`, so a failing test means the migration or a query disagrees with an independent account of the same data.

| File | Tests | What it proves |
|---|---|---|
| `test_collection.py` | 37 | `collection.json` parses as Extended JSON. Every column of the 6 tables is at its level with the right BSON type and DECIMAL scale; no FK columns; PKs kept; values equal `data.csv`. `collection_creation.js` runs clean, twice, and leaves exactly `collection.json` (same values and types). The validator accepts a valid track and refuses 11 broken Project 1 rules (code 121). Indexes exist; a duplicate checksum is refused (E11000). |
| `test_queries.py` | 32 | Per command: a tagged comment, use cases that exist in `use_cases.json`, and declared requirements (a)–(e) that it really uses, read from the captured filter/projection/pipeline. Every find has a filter and a projection; every pipeline has ≥2 counted stages. Results equal the oracle. Per file: 5–7 commands, tags in order, (a)–(e) all covered. The labelled designed-to-fail section at the end of each file is not counted as commands. |
| `test_mutants.py` | 14 | One planted bug per command (dropped `$elemMatch`, case-sensitive `$regex`, missing `$nor` branch, `$sum` for `$avg`, …). Each must be killed. A survivor means the sample data can't see that bug. |
| `test_use_cases.py` | 67 | The 18 use cases in `p3_use_cases.json` (14 graded + 4 designed to fail) against the files: 7 find + 7 pipeline use cases + 2 designed-to-fail per file; every requirement 1(a)–(e), 2(a)–(e) covered; each command is exactly one use case's command and its comment names it; claimed = declared = really-used requirements; each command returns the use case's expected rows (computed by `oracle.py`); each designed-to-fail example is in the file's labelled designed-to-fail section as written, wrapped in `designedToFail()`, raises the stated error code when run on its own, and prints its three-line block (`** [failure test - designed to fail] **`, `(error code)===>…`, `(error status)==>(as expected): …`) when the whole file runs. |

## Run

Needs `mongod` running and `mongosh` on PATH (or `CROSSFADE_MONGOSH`). **The tests drop and rebuild the `crossfade` database.**

```powershell
# one-time
py -m pip install -r project3/tests/requirements.txt
# MongoDB Community Server + mongosh installed locally (site page Project 3 > Local MongoDB); Docker not needed

# from the repo root
py -m pytest project3/tests                # all 150
py -m pytest project3/tests -s             # also prints the (a)-(e) coverage map
```

Other server: `$env:CROSSFADE_MONGO_URI = "mongodb://host:port"`. Any input can be swapped with `--data`, `--collection`, `--creation`, `--finds`, `--aggs` or `--use-cases`.

## Rebuild the deliverables

```powershell
py project3/scripts/build_collection.py       # collection.json + collection_creation.js (same rows)
py project3/scripts/build_collection_pdf.py   # collection.pdf
```
`find_queries.js` and `aggregate_pipelines.js` are written by hand.

## What it could miss

- Correctness is checked only on the Project 1 sample data. A query that is wrong only on rows that don't exist yet (for example ties in a `$sort`) can pass.
- The (e) "reshapes" check is structural: a `$project` with a computed, renamed or nested field. Whether the reshape is *useful* is a judgement the tests can't make.
- `scored_on` and the dates are stored as UTC midnight / the literal time. Project 1 has no time zone, so none is assumed.
- A planted `$min`-for-`$max` bug in A7 cannot be caught: on this data every recording's smallest and largest model divergence fall in the same bucket. A7's planted bug instead buckets per score rather than per recording, which the tests do catch.
