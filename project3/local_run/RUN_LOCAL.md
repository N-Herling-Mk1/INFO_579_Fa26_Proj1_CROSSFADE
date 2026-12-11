# CROSSFADE · Project 3 · run it locally

INFO 579, info579_group_1. Everything needed to run the Project 3 submission and its tests on your own machine.

## What is in this bundle

| File | What it is |
|---|---|
| `project03_info579_group_1.zip` | the submission, exactly as uploaded to D2L (the five graded files) |
| `p3_test_kit.zip` | our pytest suite and its inputs (not graded; our own QC) |
| `run_local.ps1` | runs everything below in order, with progress prints |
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

## Or step by step

```powershell
Expand-Archive .\project03_info579_group_1.zip -DestinationPath .\sub -Force
mongosh --quiet --file .\sub\collection_creation.js
mongosh --quiet --eval "db.getSiblingDB('crossfade').tracks.countDocuments()"     # 15
mongosh --quiet --file .\sub\find_queries.js           # two designed-to-fail blocks, each "(as expected)"
mongosh --quiet --file .\sub\aggregate_pipelines.js    # two designed-to-fail blocks, each "(as expected)"

Expand-Archive .\p3_test_kit.zip -DestinationPath . -Force
cd .\p3_test_kit
py -m pip install -r requirements.txt
py -m pytest -v --collection ..\sub\collection.json --creation ..\sub\collection_creation.js --finds ..\sub\find_queries.js --aggs ..\sub\aggregate_pipelines.js
```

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
