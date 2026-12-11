# CROSSFADE, Project 3: NoSQL Database

INFO 579 (SQL/NoSQL Databases), Fall 2026. info579_group_1: Herling, Nathan; Pabari, Nidhi Nilesh. Due **Sun Dec 13, 2026, 11:59 PM**.

**Status (Dec 11, 2026):** all five graded files are built and in the submission zip. 14 use cases (7 find, 7 pipelines) plus 4 designed-to-fail examples (instructor-approved, explicitly labelled): they run in a section at the end of each query file, each wrapped in `designedToFail()`, which catches the error and prints a three-line block: `** [failure test - designed to fail] **`, `(error code)===><tag> (<use case>): error <code> <codeName>`, `(error status)==>(as expected): <message>`. 150 tests, all passed on MongoDB 9.0.9 (Windows) on Dec 11, 2026, from a fresh download of `local_run/p3_local_run.zip` against the files inside the submission zip; two logged runs (`run_local.ps1 -Log`) compared with `compare_runs.ps1`: MATCH. Partner tasks: site page `#p3/nidhi`. Site: [CROSSFADE, Project 3](https://n-herling-mk1.github.io/INFO_579_Fa26_Proj1_CROSSFADE/#p3).

## Deliverables (zipped as `submission/project03_info579_group_1.zip`)

| Task | File | Status |
|---|---|---|
| 1 | `collection.json`, `collection.pdf` | built, tested |
| 2 | `collection_creation.js` | built, tested |
| 3 | `find_queries.js` | 7 queries (F1–F7) + 2 designed to fail (EF1, EF2), tested |
| 4 | `aggregate_pipelines.js` | 7 pipelines (A1–A7) + 2 designed to fail (EA1, EA2), tested |

Graded files live in `deliverables/`; the submission zip is built from that folder only.

## Aggregate boundary

One document per track. Six tables joined by foreign keys in the Project 1 schema: `track` (root), `track_score` → `scores[]`, `genre_probability` → `scores[].probabilities[]`, plus `artist`, `scoring_model` and `genre` embedded as subdocuments. `play` stays out (it grows with every listen), and with it the listener-side tables. 15 documents, 27 scores, 270 probabilities.

## Layout

```
deliverables/      the five graded files
submission/        project03_info579_group_1.zip (the five files, flat)
data/              p3_use_cases.json: the use cases, single source for the use-case page, PDF, queries page and tests
tests/             pytest suite (150 tests, see tests/README.md) + p3_test_kit.zip (tests and every input, flat)
local_run/         p3_local_run.zip (submission zip + test kit + run_local.ps1 + show.js + print_db.js + compare_runs.ps1 + RUN_LOCAL.md): run everything on a fresh machine;
                   run_local.ps1 -Log / -Show / -PrintDb / -Only finds|aggs|fails|collection|none; compare_runs.ps1 checks two -Log runs
<<<<<<< HEAD
nidhi/             partner kit: NIDHI_RUN_INSTRUCTIONS.txt (Windows 11 run + send-results steps), NIDHI_TODO.md,
                   nidhi_find_queries.js, nidhi_aggregate_pipelines.js, nidhi_kit.zip
=======
nidhi/             partner starter kit: NIDHI_TODO.md, nidhi_find_queries.js, nidhi_aggregate_pipelines.js, nidhi_kit.zip
>>>>>>> b377f19699642b48dfcba3b64609579a30110970
bson/              collection.bson: the same 15 documents as binary BSON (companion, not graded)
brief/             info579_project03.pdf
design/            aggregate-boundary diagrams (dark, light), example document (track 4818), images
docs/              p3_use_cases.pdf, local_mongodb_setup.md, p3_plan.md (Nov plan), server_design.md (shelved)
panels/            site pages: overview, taskmap, usecases, nidhi, aggregate, queries, tests, flair, server, setup, brief
scripts/           build scripts (below)
index.html         redirect stub to ../#p3
```

## Rebuilding (repo root)

`find_queries.js` and `aggregate_pipelines.js` are written by hand. After changing either, or the use cases, run in this order:

```
python project3/scripts/build_use_cases.py        # usecases.html + docs/p3_use_cases.pdf  (from data/p3_use_cases.json)
python project3/scripts/build_queries_page.py     # queries.html                           (from the two .js files)
python project3/scripts/build_tests_page.py       # tests.html + tests/p3_test_kit.zip
python project3/scripts/build_submission_zip.py   # submission/project03_info579_group_1.zip
python project3/scripts/build_local_run.py        # local_run/p3_local_run.zip (after the two above)
python project3/scripts/build_nidhi_kit.py        # nidhi/ starters + nidhi_kit.zip
```

The collection side:

```
python project3/scripts/build_collection.py       # collection.json + collection_creation.js (same rows)
python project3/scripts/build_collection_pdf.py   # collection.pdf
python project3/scripts/build_collection_bson.py  # bson/collection.bson
python project3/scripts/build_aggregate_svg.py    # both diagrams into design/
python project3/scripts/build_example_document.py # design/example_document_4818.json
```

## Tests

```
py -m pip install -r project3/tests/requirements.txt
py -m pytest project3/tests          # needs mongod running and mongosh on PATH; drops and rebuilds the `crossfade` database
```
