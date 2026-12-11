# =============================================================================
# CROSSFADE · INFO 579 Project 3 · run_local.ps1
# Runs the submission exactly as handed in, then the full test suite against it.
#
#   powershell -ExecutionPolicy Bypass -File .\run_local.ps1
#   powershell -ExecutionPolicy Bypass -File .\run_local.ps1 -Uri mongodb://host:27017
#
# Needs: MongoDB Server running, mongosh on PATH, Python (py launcher).
# The tests DROP and rebuild the database named "crossfade". Nothing else is touched.
# =============================================================================
param([string]$Uri = "mongodb://127.0.0.1:27017")
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $MyInvocation.MyCommand.Path)
$steps = 7
function Step($n, $msg) { Write-Host ""; Write-Host "[$n/$steps] $msg" -ForegroundColor Cyan }
function Need($ok, $msg) { if (-not $ok) { Write-Host "STOP: $msg" -ForegroundColor Red; exit 1 } }

Step 1 "checking mongosh, MongoDB ($Uri) and Python"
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

Step 4 "find_queries.js (Task 3): expect two designed-to-fail blocks, each '(as expected)'"
mongosh --quiet $Uri --file .\sub\find_queries.js
Need ($LASTEXITCODE -eq 0) "find_queries.js failed"

Step 5 "aggregate_pipelines.js (Task 4): expect two designed-to-fail blocks, each '(as expected)'"
mongosh --quiet $Uri --file .\sub\aggregate_pipelines.js
Need ($LASTEXITCODE -eq 0) "aggregate_pipelines.js failed"

Step 6 "unpacking p3_test_kit.zip and installing its Python packages"
Expand-Archive .\p3_test_kit.zip -DestinationPath . -Force
py -m pip install -q -r .\p3_test_kit\requirements.txt
Need ($LASTEXITCODE -eq 0) "pip install failed"
Write-Host "      ok"

Step 7 "pytest: the test kit against the files in the submission (target: all passed)"
$env:CROSSFADE_MONGO_URI = $Uri
Push-Location .\p3_test_kit
py -m pytest -v --collection ..\sub\collection.json --creation ..\sub\collection_creation.js --finds ..\sub\find_queries.js --aggs ..\sub\aggregate_pipelines.js
$rc = $LASTEXITCODE
Pop-Location
Write-Host ""
if ($rc -eq 0) { Write-Host "DONE: all tests passed." -ForegroundColor Green } else { Write-Host "DONE: pytest reported failures (exit $rc); see above." -ForegroundColor Yellow }
exit $rc
