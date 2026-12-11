# nidhi #to_do — CROSSFADE Project 3

INFO 579, info579_group_1. Project 3 is due **Sun Dec 13, 2026, 11:59 PM**. Site page: Project 3 > nidhi #to_do (`#p3/nidhi`).

Two jobs: (1) run the project and its tests on your own laptop, as a second, independent run; (2) write the Project 3 `find` queries yourself from the use cases, and let the tests check them. Your queries are practice and a cross-check; the graded files stay as they are.

## Tasks

| # | Task | Done when |
|---|---|---|
| T1 | Install MongoDB Server, mongosh and the Python packages (site page Project 3 > Local MongoDB). | `mongosh --quiet --eval "db.runCommand({ping:1})"` prints `{ ok: 1 }` |
| T2 | Run the whole test suite, unchanged, with `run_local.ps1 -Log`, and send Steve the results zip it writes. | the run ends `DONE: all selected tests passed`; Steve has your `results\<COMPUTER>_<date>_<time>.zip` |
| T3 | Write the 7 `find` queries (F1–F7) in `nidhi_find_queries.js`. | every F1–F7 test passes against your file |
| T4 | Stretch: write pipelines in `nidhi_aggregate_pipelines.js`, A5 and A6 first. | their tests pass against your file |
| T5 | Report back. | Steve has your T2 results zip, your `.js` file(s), your pytest summary lines, and a note on anything that failed or confused you |

## T2: run the suite as shipped, and send the results

<<<<<<< HEAD
Full step-by-step version, including installs and troubleshooting: `NIDHI_RUN_INSTRUCTIONS.txt` (in this kit, and on the page). Short version:

=======
>>>>>>> b377f19699642b48dfcba3b64609579a30110970
Use the run-it-locally bundle (the button on the Project 3 overview page), in an empty folder:

```powershell
Invoke-WebRequest "https://n-herling-mk1.github.io/INFO_579_Fa26_Proj1_CROSSFADE/project3/local_run/p3_local_run.zip" -OutFile .\p3_local_run.zip
Expand-Archive .\p3_local_run.zip -DestinationPath . -Force
cd .\p3_local_run
powershell -ExecutionPolicy Bypass -File .\run_local.ps1 -Log
```

`-Log` shows everything on screen as usual and also writes it to a results folder, then zips it:
`results\<COMPUTER>_<date>_<time>.zip`, holding `run_log.txt` (the screen output), `environment.txt` (versions and a SHA-256 of every input file), `test_results.txt` (one line per test with its outcome) and `pytest_junit.xml`. **Send Steve that zip.** He compares it with his own run using `compare_runs.ps1`: same inputs, same 150 outcomes, same four designed-to-fail error codes.

The tests drop and rebuild a database named `crossfade` on your local MongoDB. Nothing else is touched.

## T3: write the find queries

T3 and T4 run the tests from a copy of the repo: `git clone https://github.com/N-Herling-Mk1/INFO_579_Fa26_Proj1_CROSSFADE.git`, then `py -m pip install -r project3/tests/requirements.txt` in it.

1. Open `nidhi_find_queries.js` (in this kit). Under each command's comment there is a `STUB` line. Replace it with your own `db.tracks.find(filter, projection)`.
2. Keep every comment line as it is. The tests read the comments (use case, requirements, expected rows).
3. Use the comment above each stub: it says what the query is for, its input, which operators the brief wants it to use, and how many documents (and which `_id`s) it should return.
4. Don't open `project3/deliverables/find_queries.js` or the site's Queries page until you're done; that's the point of writing them yourself.
5. Test as you go (repo root; put your file anywhere and give its path):

```powershell
py -m pytest project3/tests/test_use_cases.py project3/tests/test_queries.py --finds=C:\path\to\nidhi_find_queries.js
```

A stub fails only its own command's tests, so you can do one query at a time and watch the failures drop. The pipeline tests in the same run use our `aggregate_pipelines.js`, so they pass either way. Leave out `test_mutants.py`: it plants bugs by editing our exact query text, so it doesn't apply to your file.

| Tag | Use case | Operators the comment asks for | Slides |
|---|---|---|---|
| F1 | P3-UC-01 Search the catalogue by title or artist | `$regex` (case-insensitive), `$or`, embedded field | unit13_mongo_query p18, 22, 25 |
| F2 | P3-UC-02 Fill a station that matches its blend and window | `$elemMatch`, positional `$` | p28–30, 34 |
| F3 | P3-UC-03 Route a royalty run to the processor's countries | embedded fields, `$in` | p12, 25 |
| F4 | P3-UC-04 Pick the home page's featured shelf | `$nor`, embedded field | p18, 25 |
| F5 | P3-UC-05 Re-score after a model redeployment | `$elemMatch`, date comparison, positional `$` | p24, 28–30, 34 |
| F6 | P3-UC-06 Show artists their own catalogue, whatever its stage | embedded field | p25 |
| F7 | P3-UC-07 Queue recordings the production model has never scored | `$elemMatch` (negated) | p28–30 |

## T4 (stretch): pipelines

Same idea with `nidhi_aggregate_pipelines.js` and `--aggs=C:\path\to\nidhi_aggregate_pipelines.js`. Start with A5 (count uploads at each pipeline stage: `$group` with `$sum` and `$push`, then a reshaping `$project`) and A6 (payout readiness by country: `$group` with `$sum`, then a reshaping `$project`). Each comment says which requirements the pipeline must use and the rows it must return, in order. Slides: unit14_mongo_agg p13–16, 29–36.

## T5: report back

Send Steve: your T2 results zip, your `.js` file(s), the pytest summary lines from your own runs, and a line for anything that failed, was unclear, or where you think a use case asks for something different from what its comment says.
