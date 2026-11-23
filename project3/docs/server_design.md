# CROSSFADE Project 3: companion server, design intent

**Status: design only (Nov 22, 2026). No server code exists yet.** This is a companion to the graded work, never part of the graded zip.

## Purpose

Show the five graded files working against a real MongoDB. Run each `find` query and aggregation pipeline exactly as it will be submitted, and show its result next to the answer computed independently from the Project 1 data, with a match/mismatch badge.

## Decisions (Nov 22, 2026)

| Decision | Choice |
|---|---|
| Where it lives | In this repo, extending the existing site. The static Project 1–3 pages keep working with no server running. |
| First build | A live query console only. The flair (replica set, peer-to-peer nodes) and an in-browser test runner can come later. |
| Order | Lock the deliverables and tests first, then build the site on them. **Done:** see "Initial build files" below. |
| Workflow | Stage B (Python, no front end) is finished; the console is stages C and D. |

## Architecture

```
docker compose up
 ├─ mongo   mongo:8, on the compose network only (no port on the host)
 └─ web     python:3.12-slim + mongosh + Flask (gunicorn) -> http://127.0.0.1:5579
             ├─ /            the existing static site, served as it is today
             └─ /api/p3/...  the console's backend
```

| Route | What it does |
|---|---|
| `GET /api/p3/health` | Mongo ping and version, mongosh version, document count in `crossfade.tracks` |
| `POST /api/p3/reset` | Drop `crossfade`, run `collection_creation.js` |
| `GET /api/p3/commands` | F1–F7 and A1–A6 parsed from the deliverables: tag, use cases, requirements, comment, code |
| `POST /api/p3/run/<tag>` | Run the real file through `tests/capture.js`; return the result documents, time taken, the oracle's expected answer and whether they match |

**Console page** (new Project 3 page in the same shell):
- the command list on the left;
- the selected command's comment and code in the middle;
- its result on the right, as a table or JSON;
- a match/mismatch badge against the oracle.

## Design rules

1. **Only the committed `.js` files run.** There's no free-form query box, so nothing typed into the page reaches the database, and what's shown is exactly what gets submitted.
2. **One code path with the tests.** The server reuses `tests/capture.js` (runs a script in mongosh and records each command and its result) and `tests/oracle.py` (expected answers from `data.csv`), so the console and the tests can't disagree.
3. **Mongo stays inside Docker.** A native MongoDB service may already be on port 27017; the compose database doesn't touch it.
4. **Dev loop:**
   - During development: native Flask with auto-reload against a local `mongod`.
   - At ship time only: Docker.
   - `boot_p3.ps1`, with progress output: start Docker Desktop if it's down, `compose up`, smoke-test every route.
5. **Offline-safe.** Opened without the server (plain files or GitHub Pages), the console page says "server offline" and how to start it. The rest of the site is unaffected.
6. **No synthetic data.**
   - The database is what `collection_creation.js` builds.
   - The expected answers come from `data.csv`, the export of the graded `data.xlsx`.

## Initial build files (in the repo now)

| File | Role |
|---|---|
| `project3/deliverables/collection.json` | Task 1: 15 track documents, Extended JSON |
| `project3/deliverables/collection.pdf` | Task 1: the boundary paragraph |
| `project3/deliverables/collection_creation.js` | Task 2: `$jsonSchema` validator, `insertMany`, 3 indexes |
| `project3/deliverables/find_queries.js` | Task 3: F1–F7 |
| `project3/deliverables/aggregate_pipelines.js` | Task 4: A1–A6 |
| `project3/scripts/build_collection.py` | Writes `collection.json` and `collection_creation.js` from the same Project 1 rows |
| `project3/scripts/build_collection_pdf.py` | Writes `collection.pdf` |
| `project3/tests/capture.js` | mongosh shim: records each `find` and `aggregate` with its result. **The console reuses this.** |
| `project3/tests/oracle.py` | Expected answers from `data.csv`, independent of the deliverables. **The console reuses this.** |
| `project3/tests/conftest.py` | Finds files and the server, parses tagged commands, compares values |
| `project3/tests/test_collection.py` | 37 tests: Tasks 1–2 |
| `project3/tests/test_queries.py` | 30 tests: Tasks 3–4 |
| `project3/tests/test_mutants.py` | 13 planted bugs, all must be caught |
| `project3/tests/README.md` | How to run the tests and what they could miss |

As of Nov 22, 2026 all 80 tests pass on MongoDB 8.0.

## Planned files (not written yet)

| File | Role |
|---|---|
| `docker-compose.yml` (repo root) | The `mongo` and `web` services |
| `project3/server/Dockerfile` | python:3.12-slim + mongosh + the app |
| `project3/server/app.py` | Flask: serves the site and `/api/p3/*` |
| `project3/server/requirements.txt` | flask, gunicorn, pymongo |
| `project3/panels/console.html` | The console page |
| `boot_p3.ps1` | Start, smoke-test and stop the stack |

## Open questions

1. **Free-form query box:** leave it out (recommended), or add one that is read-only and has a timeout?
2. **Mongo port on the host:** keep it internal, or also map it to 27018 so Compass can open the console's database?
3. **Web port:** 5579 proposed.
