# =============================================================================
# CROSSFADE | INFO 579 Project 3 | run_local.ps1
# Runs the submission exactly as handed in, then the test suite against it.
#
#   powershell -ExecutionPolicy Bypass -File .\run_local.ps1                    everything, 150 tests
#   powershell -ExecutionPolicy Bypass -File .\run_local.ps1 -Log               + write everything to a results folder and zip
#   powershell -ExecutionPolicy Bypass -File .\run_local.ps1 -Show              + every query's result
#   powershell -ExecutionPolicy Bypass -File .\run_local.ps1 -PrintDb           + print the whole database
#   powershell -ExecutionPolicy Bypass -File .\run_local.ps1 -Only finds        find_queries.js tests (51)
#   powershell -ExecutionPolicy Bypass -File .\run_local.ps1 -Only aggs         aggregate_pipelines.js tests (51)
#   powershell -ExecutionPolicy Bypass -File .\run_local.ps1 -Only fails        designed-to-fail tests (12)
#   powershell -ExecutionPolicy Bypass -File .\run_local.ps1 -Only collection   collection.json + creation tests (37)
#   powershell -ExecutionPolicy Bypass -File .\run_local.ps1 -Only none         no tests (run + print only)
#   (switches combine, e.g. -Log -Show -PrintDb;  -Uri mongodb://host:27017 for another server)
#
# -Log writes .\results\<COMPUTER>_<yyyyMMdd_HHmmss>\ and a zip of it next to the folder:
#   run_log.txt        everything shown on screen
#   environment.txt    machine, versions, run options, SHA-256 of every input file, outcome counts
#   test_results.txt   one line per test: <file>::<test>  PASSED|FAILED|ERROR|SKIPPED (sorted)
#   pytest_junit.xml   pytest's own machine-readable report
# Two results zips can be compared with compare_runs.ps1.
#
# Needs: MongoDB Server running, mongosh on PATH, Python (py launcher).
# The tests DROP and rebuild the database named "crossfade". Nothing else is touched.
# =============================================================================
param(
  [string]$Uri = "mongodb://127.0.0.1:27017",
  [switch]$Show,
  [switch]$PrintDb,
  [switch]$Log,
  [ValidateSet("all", "finds", "aggs", "fails", "collection", "none")][string]$Only = "all"
)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $MyInvocation.MyCommand.Path)
$steps = 9
$started = Get-Date

# ---- output: to the screen, and with -Log also to run_log.txt -------------------------------
$ResultDir = $null; $LogFile = $null
if ($Log) {
  $ResultDir = Join-Path (Get-Location) ("results\{0}_{1}" -f $env:COMPUTERNAME, $started.ToString("yyyyMMdd_HHmmss"))
  New-Item -ItemType Directory -Force $ResultDir | Out-Null
  $LogFile = Join-Path $ResultDir "run_log.txt"
}
function LogLines($lines) { if ($LogFile -and $lines) { Add-Content -Path $LogFile -Value $lines -Encoding UTF8 } }
function Say($msg, $color = "Gray") { Write-Host $msg -ForegroundColor $color; LogLines $msg }
function Step($n, $msg) { Say ""; Say "[$n/$steps] $msg" Cyan }
function Skip($why) { Say "      skipped ($why)" DarkGray }
function Need($ok, $msg) { if (-not $ok) { Say "STOP: $msg" Red; exit 1 } }
# Run a native command; its output goes to the screen and, with -Log, to run_log.txt as well.
function Run([scriptblock]$cmd) {
  if ($LogFile) { & $cmd | Tee-Object -Variable captured; LogLines $captured } else { & $cmd }
}

# Which tests each -Only value runs (pytest -k expressions over the test ids; counts as of Dec 11, 2026).
$K = @{
  finds = "find or F1 or F2 or F3 or F4 or F5 or F6 or F7 or UC-01 or UC-02 or UC-03 or UC-04 or UC-05 or UC-06 or UC-07 or UC-15 or UC-16"
  aggs  = "agg or A1 or A2 or A3 or A4 or A5 or A6 or A7 or UC-08 or UC-09 or UC-10 or UC-11 or UC-12 or UC-13 or UC-14 or UC-17 or UC-18"
  fails = "error_example"
}
$runFinds = $Only -in @("all", "finds", "fails", "none")
$runAggs  = $Only -in @("all", "aggs", "fails", "none")
Say "run_local.ps1 | tests: $Only | show results: $([bool]$Show) | print database: $([bool]$PrintDb) | log: $([bool]$Log) | $Uri"
if ($Log) { Say "results folder: $ResultDir" }

Step 1 "checking mongosh, MongoDB and Python"
Need (Get-Command mongosh -ErrorAction SilentlyContinue) "mongosh is not on PATH (site: Project 3 > Local MongoDB)"
Need (Get-Command py -ErrorAction SilentlyContinue) "the Python launcher 'py' is not on PATH"
$ping = mongosh --quiet $Uri --eval "db.runCommand({ping:1}).ok"
Need ("$ping".Trim() -eq "1") "MongoDB is not answering at $Uri (Get-Service MongoDB)"
Say "      ok"

Step 2 "unpacking project03_info579_group_1.zip into .\sub (the five graded files)"
Expand-Archive .\project03_info579_group_1.zip -DestinationPath .\sub -Force
Get-ChildItem .\sub | ForEach-Object { Say ("      {0,-26} {1,8} B" -f $_.Name, $_.Length) }

Step 3 "collection_creation.js (Task 2)"
Run { mongosh --quiet $Uri --file .\sub\collection_creation.js }
Need ($LASTEXITCODE -eq 0) "collection_creation.js failed"
$n = mongosh --quiet $Uri --eval "db.getSiblingDB('crossfade').tracks.countDocuments()"
Say "      tracks: $("$n".Trim()) documents (expected 15)"

Step 4 "print the database (validator, indexes, every document)"
if ($PrintDb) { Run { mongosh --quiet --norc $Uri .\print_db.js }; Need ($LASTEXITCODE -eq 0) "print_db.js failed" }
else { Skip "add -PrintDb to print it" }

# Steps 5-6 run each query file as the grader would. With -Show they run through show.js instead,
# which also prints what every find / aggregate returns (=== F1: find -> 3 document(s) === ...).
function RunQueries($name) {
  $path = (Resolve-Path ".\sub\$name").Path
  if ($Show) { $env:SHOW_FILE = $path; Run { mongosh --quiet --norc $Uri .\show.js } }
  else       { Run { mongosh --quiet $Uri --file $path } }
  Need ($LASTEXITCODE -eq 0) "$name failed"
}
$mode = if ($Show) { " + every command's result (-Show)" } else { "" }

Step 5 "find_queries.js (Task 3): expect two designed-to-fail blocks, each '(as expected)'$mode"
if ($runFinds) { RunQueries "find_queries.js" } else { Skip "-Only $Only" }

Step 6 "aggregate_pipelines.js (Task 4): expect two designed-to-fail blocks, each '(as expected)'$mode"
if ($runAggs) { RunQueries "aggregate_pipelines.js" } else { Skip "-Only $Only" }

$rc = 0
$junit = if ($ResultDir) { Join-Path $ResultDir "pytest_junit.xml" } else { $null }
if ($Only -eq "none") {
  Step 7 "test kit"; Skip "-Only none"
  Step 8 "pytest";   Skip "-Only none"
} else {
  Step 7 "unpacking p3_test_kit.zip and installing its Python packages"
  Expand-Archive .\p3_test_kit.zip -DestinationPath . -Force
  py -m pip install -q --disable-pip-version-check --no-warn-script-location -r .\p3_test_kit\requirements.txt
  Need ($LASTEXITCODE -eq 0) "pip install failed"
  Say "      ok"

  Step 8 "pytest: the test kit against the files in the submission (tests: $Only)"
  # The tests take their input files from environment variables. (Passing them as --collection PATH etc.
  # without a test path makes pytest root itself in the wrong folder and never load the kit's conftest.py.)
  $sub = (Resolve-Path .\sub).Path
  $env:CROSSFADE_MONGO_URI  = $Uri
  $env:CROSSFADE_COLLECTION = Join-Path $sub "collection.json"
  $env:CROSSFADE_CREATION   = Join-Path $sub "collection_creation.js"
  $env:CROSSFADE_FINDS      = Join-Path $sub "find_queries.js"
  $env:CROSSFADE_AGGS       = Join-Path $sub "aggregate_pipelines.js"
  Say "      testing: $sub\{collection.json, collection_creation.js, find_queries.js, aggregate_pipelines.js}"
  $extra = @()
  if ($junit) { $extra += "--junitxml=$junit" }
  Push-Location .\p3_test_kit
  switch ($Only) {
    "all"        { Run { py -m pytest @extra } }
    "collection" { Run { py -m pytest test_collection.py @extra } }
    default      { $expr = $K[$Only]; Say "      -k `"$expr`""; Run { py -m pytest -k $expr @extra } }
  }
  $rc = $LASTEXITCODE
  Pop-Location
}

Step 9 "results files"
if (-not $Log) { Skip "add -Log to write them" }
else {
  # test_results.txt: one sorted line per test, from pytest's junit report
  $counts = [ordered]@{ PASSED = 0; FAILED = 0; ERROR = 0; SKIPPED = 0 }
  if ($junit -and (Test-Path $junit)) {
    [xml]$j = Get-Content $junit -Raw
    $rows = foreach ($tc in $j.SelectNodes("//testcase")) {
      $o = if ($tc.SelectSingleNode("failure")) { "FAILED" } elseif ($tc.SelectSingleNode("error")) { "ERROR" }
           elseif ($tc.SelectSingleNode("skipped")) { "SKIPPED" } else { "PASSED" }
      $counts[$o]++
      "{0}::{1}  {2}" -f $tc.GetAttribute("classname"), $tc.GetAttribute("name"), $o
    }
    $rows | Sort-Object | Set-Content -Path (Join-Path $ResultDir "test_results.txt") -Encoding UTF8
    Say ("      test_results.txt   {0} tests: {1} passed, {2} failed, {3} errors, {4} skipped" -f `
         ($counts.Values | Measure-Object -Sum).Sum, $counts.PASSED, $counts.FAILED, $counts.ERROR, $counts.SKIPPED)
  } else { Say "      test_results.txt   (no tests run)" }

  # environment.txt: who ran what, on what, with which inputs
  $envLines = @(
    "run_started: $($started.ToString('yyyy-MM-dd HH:mm:ss zzz'))",
    "run_finished: $((Get-Date).ToString('yyyy-MM-dd HH:mm:ss zzz'))",
    "computer: $env:COMPUTERNAME",
    "user: $env:USERNAME",
    "os: $([Environment]::OSVersion.VersionString)",
    "powershell: $($PSVersionTable.PSVersion)",
    "python: $((py -c "import sys; print(sys.version.split()[0])" | Out-String).Trim())",
    "pytest: $((py -c "import pytest; print(pytest.__version__)" | Out-String).Trim())",
    "mongosh: $((mongosh --version | Out-String).Trim())",
    "mongodb_server: $((mongosh --quiet $Uri --eval 'db.version()' | Out-String).Trim())",
    "uri: $Uri",
    "options: Only=$Only Show=$([bool]$Show) PrintDb=$([bool]$PrintDb) Log=True",
    "pytest_exit_code: $rc",
    "outcomes: passed=$($counts.PASSED) failed=$($counts.FAILED) error=$($counts.ERROR) skipped=$($counts.SKIPPED)"
  )
  foreach ($f in @(".\project03_info579_group_1.zip", ".\p3_test_kit.zip") + (Get-ChildItem .\sub | Sort-Object Name | ForEach-Object { $_.FullName })) {
    $item = Get-Item $f
    $envLines += "sha256 {0}: {1}" -f $(if ($item.DirectoryName -like "*\sub") { "sub/$($item.Name)" } else { $item.Name }), (Get-FileHash $item.FullName -Algorithm SHA256).Hash.ToLower()
  }
  $envLines | Set-Content -Path (Join-Path $ResultDir "environment.txt") -Encoding UTF8
  Say "      environment.txt    machine, versions, options, input hashes"
  Say "      run_log.txt        everything shown on screen"
  $zip = "$ResultDir.zip"
  Compress-Archive -Path $ResultDir -DestinationPath $zip -Force
  Say "      zipped:            $zip" Green
}

Say ""
if ($Only -eq "none") { Say "DONE: ran the files; no tests (-Only none)." Green; exit 0 }
if ($rc -eq 0) { Say "DONE: all selected tests passed (tests: $Only)." Green } else { Say "DONE: pytest reported failures (exit $rc); see above." Yellow }
exit $rc
