# CROSSFADE · Project 3 · run it locally

INFO 579, info579_group_1. Everything needed to run the Project 3 submission and its tests on your own machine.

## What is in this bundle

| File | What it is |
|---|---|
| `project03_info579_group_1.zip` | the submission, exactly as uploaded to D2L (the five graded files) |
| `p3_test_kit.zip` | our pytest suite and its inputs (not graded; our own QC) |
| `run_local.ps1` | runs everything below in order, with progress prints; options below |
| `show.js` | runs one query file and prints what each `find` / `aggregate` returns (not graded; a viewing aid) |
| `print_db.js` | prints the database: validator settings, indexes, every document (read-only; a viewing aid) |
| `compare_runs.ps1` | compares two `-Log` results (folders or zips): inputs, test outcomes, designed-to-fail codes |
| `RUN_LOCAL.md` | this file |

## Before you start

- MongoDB Server running (`Get-Service MongoDB` → Running) and `mongosh` on PATH. Install steps: site page Project 3 > Local MongoDB.
- Python with the `py` launcher.
- The tests **drop and rebuild the database `crossfade`**. Nothing else is touched.

## One command

Unzip this bundle into an empty folder, open PowerShell there, and run:

```powershell
powershell -ExecutionPolicy Bypass -File .\run_local.ps1
```

### Options (they combine)

| Add | Effect |
|---|---|
| `-Log` | also write everything to `results\<COMPUTER>_<date>_<time>\` and zip it (see below) |
| `-Show` | steps 5-6 also print what every query and pipeline returns |
| `-PrintDb` | step 4 prints the whole database (validator, indexes, all 15 documents) |
| `-Only finds` | run only the `find_queries.js` tests (51) |
| `-Only aggs` | run only the `aggregate_pipelines.js` tests (51) |
| `-Only fails` | run only the designed-to-fail tests (12: 4 examples x 3 checks) |
| `-Only collection` | run only the `collection.json` / `collection_creation.js` tests (37) |
| `-Only none` | run and print, no tests |
| `-Uri mongodb://host:port` | another MongoDB server |

```powershell
powershell -ExecutionPolicy Bypass -File .\run_local.ps1 -Only finds -Show
powershell -ExecutionPolicy Bypass -File .\run_local.ps1 -Only none -PrintDb
```

The `finds` and `aggs` selections each hold that file's command tests, planted bugs, use cases and its two designed-to-fail examples; the 11 tests of the use-case list itself (inventory, requirement coverage) run only with the full suite.

## Save a run, and compare two runs

```powershell
powershell -ExecutionPolicy Bypass -File .\run_local.ps1 -Log
```

Step 9 writes `results\<COMPUTER>_<yyyyMMdd_HHmmss>\` and a zip of it:

| File | Holds |
|---|---|
| `run_log.txt` | everything shown on screen |
| `environment.txt` | machine, OS, PowerShell / Python / pytest / mongosh / MongoDB versions, run options, outcome counts, SHA-256 of the submission zip, the test kit and the five graded files |
| `test_results.txt` | one line per test, `<file>::<test>  PASSED/FAILED/ERROR/SKIPPED`, sorted |
| `pytest_junit.xml` | pytest's own report |

Compare two runs (yours and a partner's, or two of yours):

```powershell
powershell -ExecutionPolicy Bypass -File .\compare_runs.ps1 -Mine .\results\<yours>.zip -Theirs .\<theirs>.zip
```

It checks the input hashes, the test outcomes line by line and the designed-to-fail error codes, shows the versions side by side, and ends `VERDICT: MATCH` or `VERDICT: DIFFER`.

## Print the database

```powershell
mongosh --quiet --norc print_db.js                                   # every document in full
$env:PRINT_DB_SUMMARY = "1"; mongosh --quiet --norc print_db.js      # one line per document
```

## See one file's results

`mongosh --file` runs the commands but prints nothing for them. `show.js` prints each command's documents, numbered F1..F7 / A1..A7 in file order:

```powershell
$env:SHOW_FILE = (Resolve-Path .\sub\find_queries.js).Path
mongosh --quiet --norc show.js
$env:SHOW_FILE = (Resolve-Path .\sub\aggregate_pipelines.js).Path
mongosh --quiet --norc show.js
```

For a single statement, open `mongosh`, type `use crossfade`, and paste it.

## Or step by step

```powershell
Expand-Archive .\project03_info579_group_1.zip -DestinationPath .\sub -Force
mongosh --quiet --file .\sub\collection_creation.js
mongosh --quiet --eval "db.getSiblingDB('crossfade').tracks.countDocuments()"     # 15
mongosh --quiet --file .\sub\find_queries.js           # two designed-to-fail blocks, each "(as expected)"
mongosh --quiet --file .\sub\aggregate_pipelines.js    # two designed-to-fail blocks, each "(as expected)"

Expand-Archive .\p3_test_kit.zip -DestinationPath . -Force
py -m pip install -r .\p3_test_kit\requirements.txt
$sub = (Resolve-Path .\sub).Path                     # point the tests at the submitted files
$env:CROSSFADE_COLLECTION = "$sub\collection.json"
$env:CROSSFADE_CREATION   = "$sub\collection_creation.js"
$env:CROSSFADE_FINDS      = "$sub\find_queries.js"
$env:CROSSFADE_AGGS       = "$sub\aggregate_pipelines.js"
cd .\p3_test_kit
py -m pytest
```

Set the input files through these environment variables, not as `--collection PATH` options: run from the kit folder with no test path, pytest roots itself in the wrong folder and rejects those options.

Use double quotes outside and single quotes inside for `--eval` in PowerShell; the other way round, PowerShell drops the inner quotes.

## What you should see

- `tracks` holds **15** documents.
- Each query file prints two blocks like this, and nothing else:

```
** [failure test - designed to fail] **
(error code)===>EF1 (P3-UC-15): error 51091 Location51091
(error status)==>(as expected): Regular expression is invalid: missing closing parenthesis
```

  These four commands fail on purpose (instructor-approved, labelled). `UNEXPECTED` in a block means something changed.
- pytest ends with every test passed (150 as of Dec 11, 2026).
