# =============================================================================
# CROSSFADE | INFO 579 Project 3 | run_local.ps1
# Runs the submission exactly as handed in, then the test suite against it.
#
#   powershell -ExecutionPolicy Bypass -File .\run_local.ps1                    everything, 150 tests
#   powershell -ExecutionPolicy Bypass -File .\run_local.ps1 -Show              + every query's result
#   powershell -ExecutionPolicy Bypass -File .\run_local.ps1 -PrintDb           + print the whole database
#   powershell -ExecutionPolicy Bypass -File .\run_local.ps1 -Only finds        find_queries.js tests (51)
#   powershell -ExecutionPolicy Bypass -File .\run_local.ps1 -Only aggs         aggregate_pipelines.js tests (51)
#   powershell -ExecutionPolicy Bypass -File .\run_local.ps1 -Only fails        designed-to-fail tests (12)
#   powershell -ExecutionPolicy Bypass -File .\run_local.ps1 -Only collection   collection.json + creation tests (37)
#   powershell -ExecutionPolicy Bypass -File .\run_local.ps1 -Only none         no tests (run + print only)
#   (switches combine, e.g. -Only finds -Show -PrintDb;  -Uri mongodb://host:27017 for another server)
#
# Needs: MongoDB Server running, mongosh on PATH, Python (py launcher).
# The tests DROP and rebuild the database named "crossfade". Nothing else is touched.
# =============================================================================
param(
  [string]$Uri = "mongodb://127.0.0.1:27017",
  [switch]$Show,
  [switch]$PrintDb,
  [ValidateSet("all", "finds", "aggs", "fails", "collection", "none")][string]$Only = "all"
)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $MyInvocation.MyCommand.Path)
$steps = 8
function Step($n, $msg) { Write-Host ""; Write-Host "[$n/$steps] $msg" -ForegroundColor Cyan }
function Skip($why) { Write-Host "      skipped ($why)" -ForegroundColor DarkGray }
function Need($ok, $msg) { if (-not $ok) { Write-Host "STOP: $msg" -ForegroundColor Red; exit 1 } }

# Which tests each -Only value runs (pytest -k expressions over the test ids; counts as of Dec 11, 2026).
$K = @{
  finds = "find or F1 or F2 or F3 or F4 or F5 or F6 or F7 or UC-01 or UC-02 or UC-03 or UC-04 or UC-05 or UC-06 or UC-07 or UC-15 or UC-16"
  aggs  = "agg or A1 or A2 or A3 or A4 or A5 or A6 or A7 or UC-08 or UC-09 or UC-10 or UC-11 or UC-12 or UC-13 or UC-14 or UC-17 or UC-18"
  fails = "error_example"
}
$runFinds = $Only -in @("all", "finds", "fails", "none")
$runAggs  = $Only -in @("all", "aggs", "fails", "none")
Write-Host "run_local.ps1 | tests: $Only | show results: $([bool]$Show) | print database: $([bool]$PrintDb) | $Uri"

Step 1 "checking mongosh, MongoDB and Python"
Need (Get-Command mongosh -ErrorAction SilentlyContinue) "mongosh is not on PATH (site: Project 3 > Local MongoDB)"
Need (Get-Command py -ErrorAction SilentlyContinue) "the Python launcher 'py' is not on PATH"
$ping = mongosh --quiet $Uri --eval "db.runCommand({ping:1}).ok"
Need ("$ping".Trim() -eq "1") "MongoDB is not answering at $Uri (Get-Service MongoDB)"
Write-Host "      ok"

Step 2 "unpacking project03_info579_group_1.zip into .\sub (the five graded files)"
Expand-Archive .\project03_info579_group_1.zip -DestinationPath .\sub -Force
Get-ChildItem .\sub | ForEach-Object { Write-Host ("      {0,-26} {1,8} B" -f $_.Name, $_.Length) }

Step 3 "collection_creation.js (Task 2)"
mongosh --quiet $Uri --file .\sub\collection_creation.js
Need ($LASTEXITCODE -eq 0) "collection_creation.js failed"
$n = mongosh --quiet $Uri --eval "db.getSiblingDB('crossfade').tracks.countDocuments()"
Write-Host "      tracks: $("$n".Trim()) documents (expected 15)"

Step 4 "print the database (validator, indexes, every document)"
if ($PrintDb) { mongosh --quiet --norc $Uri .\print_db.js; Need ($LASTEXITCODE -eq 0) "print_db.js failed" }
else { Skip "add -PrintDb to print it" }

# Steps 5-6 run each query file as the grader would. With -Show they run through show.js instead,
# which also prints what every find / aggregate returns (=== F1: find -> 3 document(s) === ...).
function RunQueries($name) {
  $path = (Resolve-Path ".\sub\$name").Path
  if ($Show) { $env:SHOW_FILE = $path; mongosh --quiet --norc $Uri .\show.js }
  else       { mongosh --quiet $Uri --file $path }
  Need ($LASTEXITCODE -eq 0) "$name failed"
}
$mode = if ($Show) { " + every command's result (-Show)" } else { "" }

Step 5 "find_queries.js (Task 3): expect two designed-to-fail blocks, each '(as expected)'$mode"
if ($runFinds) { RunQueries "find_queries.js" } else { Skip "-Only $Only" }

Step 6 "aggregate_pipelines.js (Task 4): expect two designed-to-fail blocks, each '(as expected)'$mode"
if ($runAggs) { RunQueries "aggregate_pipelines.js" } else { Skip "-Only $Only" }

if ($Only -eq "none") {
  Step 7 "test kit"; Skip "-Only none"
  Step 8 "pytest";   Skip "-Only none"
  Write-Host ""; Write-Host "DONE: ran the files; no tests (-Only none)." -ForegroundColor Green
  exit 0
}

Step 7 "unpacking p3_test_kit.zip and installing its Python packages"
Expand-Archive .\p3_test_kit.zip -DestinationPath . -Force
py -m pip install -q --disable-pip-version-check --no-warn-script-location -r .\p3_test_kit\requirements.txt
Need ($LASTEXITCODE -eq 0) "pip install failed"
Write-Host "      ok"

Step 8 "pytest: the test kit against the files in the submission (tests: $Only)"
# The tests take their input files from environment variables. (Passing them as --collection PATH etc.
# without a test path makes pytest root itself in the wrong folder and never load the kit's conftest.py.)
$sub = (Resolve-Path .\sub).Path
$env:CROSSFADE_MONGO_URI  = $Uri
$env:CROSSFADE_COLLECTION = Join-Path $sub "collection.json"
$env:CROSSFADE_CREATION   = Join-Path $sub "collection_creation.js"
$env:CROSSFADE_FINDS      = Join-Path $sub "find_queries.js"
$env:CROSSFADE_AGGS       = Join-Path $sub "aggregate_pipelines.js"
Write-Host "      testing: $sub\{collection.json, collection_creation.js, find_queries.js, aggregate_pipelines.js}"
Push-Location .\p3_test_kit
switch ($Only) {
  "all"        { py -m pytest }
  "collection" { py -m pytest test_collection.py }
  default      { $expr = $K[$Only]; Write-Host "      -k `"$expr`""; py -m pytest -k $expr }
}
$rc = $LASTEXITCODE
Pop-Location
Write-Host ""
if ($rc -eq 0) { Write-Host "DONE: all selected tests passed (tests: $Only)." -ForegroundColor Green } else { Write-Host "DONE: pytest reported failures (exit $rc); see above." -ForegroundColor Yellow }
exit $rc
