# =============================================================================
# CROSSFADE | INFO 579 Project 3 | compare_runs.ps1
# Compares two runs made with run_local.ps1 -Log (each a results folder or its .zip).
#
#   powershell -ExecutionPolicy Bypass -File .\compare_runs.ps1 -Mine .\results\PC1_20261211_133000.zip -Theirs .\nidhi_results.zip
#
# Checks, in order:
#   1. inputs      every SHA-256 in environment.txt (submission zip, test kit, the five graded files)
#   2. tests       test_results.txt line by line: same tests, same outcome
#   3. failures    the designed-to-fail "(error code)===>" lines in run_log.txt
#   4. context     versions and options side by side (shown, not judged: they may differ)
# Verdict: MATCH when 1-3 agree, otherwise DIFFER (exit 1).
# =============================================================================
param([Parameter(Mandatory = $true)][string]$Mine, [Parameter(Mandatory = $true)][string]$Theirs)
$ErrorActionPreference = "Stop"
$steps = 4
function Step($n, $msg) { Write-Host ""; Write-Host "[$n/$steps] $msg" -ForegroundColor Cyan }

function Open-Run($path) {
  $p = (Resolve-Path $path).Path
  if ($p -like "*.zip") {
    $dest = Join-Path ([IO.Path]::GetTempPath()) ("p3_cmp_" + [Guid]::NewGuid().ToString("N"))
    Expand-Archive $p -DestinationPath $dest -Force
    $p = $dest
  }
  $envFile = Get-ChildItem $p -Recurse -Filter environment.txt | Select-Object -First 1
  if (-not $envFile) { Write-Host "STOP: no environment.txt under $path (was it made with run_local.ps1 -Log?)" -ForegroundColor Red; exit 2 }
  $dir = $envFile.DirectoryName
  $kv = [ordered]@{}
  foreach ($line in Get-Content $envFile.FullName) { $i = $line.IndexOf(": "); if ($i -gt 0) { $kv[$line.Substring(0, $i)] = $line.Substring($i + 2) } }
  $res = Join-Path $dir "test_results.txt"; $log = Join-Path $dir "run_log.txt"
  [pscustomobject]@{
    Name    = Split-Path $dir -Leaf
    Env     = $kv
    Results = if (Test-Path $res) { @(Get-Content $res) } else { @() }
    Errors  = if (Test-Path $log) { @(Get-Content $log | Where-Object { $_ -like "(error code)===>*" }) } else { @() }
  }
}

# Compare-Object refuses an empty list, so handle empty sides here.
function Diff-Lines($x, $y) {
  if ($x.Count -eq 0 -and $y.Count -eq 0) { return @() }
  if ($x.Count -eq 0) { return @($y | ForEach-Object { [pscustomobject]@{ SideIndicator = "=>"; InputObject = $_ } }) }
  if ($y.Count -eq 0) { return @($x | ForEach-Object { [pscustomobject]@{ SideIndicator = "<="; InputObject = $_ } }) }
  return @(Compare-Object $x $y)
}

$a = Open-Run $Mine; $b = Open-Run $Theirs
Write-Host "compare_runs.ps1 | mine: $($a.Name) | theirs: $($b.Name)"
$bad = 0

Step 1 "inputs (SHA-256 of the submission zip, the test kit and the five graded files)"
$keys = @((@($a.Env.Keys) + @($b.Env.Keys)) | Where-Object { $_ -like "sha256 *" } | Sort-Object -Unique)
foreach ($k in $keys) {
  $same = $a.Env[$k] -eq $b.Env[$k]
  if (-not $same) { $bad++ }
  Write-Host ("      {0,-5} {1}" -f $(if ($same) { "same" } else { "DIFF" }), $k.Substring(7)) -ForegroundColor $(if ($same) { "Gray" } else { "Red" })
}

Step 2 "tests (test_results.txt: same tests, same outcome)"
Write-Host "      mine: $($a.Results.Count) tests | theirs: $($b.Results.Count) tests"
$d = Diff-Lines $a.Results $b.Results
if ($d.Count -eq 0) { Write-Host "      identical" }
else {
  $bad++
  foreach ($x in $d) { Write-Host ("      {0} {1}" -f $(if ($x.SideIndicator -eq "<=") { "only mine:  " } else { "only theirs:" }), $x.InputObject) -ForegroundColor Red }
}

Step 3 "designed-to-fail error codes (run_log.txt)"
$d = Diff-Lines $a.Errors $b.Errors
foreach ($l in $a.Errors) { Write-Host "      $l" }
if ($d.Count -eq 0) { Write-Host "      identical ($($a.Errors.Count) lines)" }
else { $bad++; foreach ($x in $d) { Write-Host ("      {0} {1}" -f $x.SideIndicator, $x.InputObject) -ForegroundColor Red } }

Step 4 "context (shown, not judged)"
foreach ($k in @("computer", "run_started", "os", "powershell", "python", "pytest", "mongosh", "mongodb_server", "options", "outcomes", "pytest_exit_code")) {
  Write-Host ("      {0,-17} {1,-38} | {2}" -f $k, $a.Env[$k], $b.Env[$k])
}

Write-Host ""
if ($bad -eq 0) { Write-Host "VERDICT: MATCH (same inputs, same test outcomes, same designed-to-fail codes)" -ForegroundColor Green; exit 0 }
Write-Host "VERDICT: DIFFER ($bad check(s) disagree; see red lines above)" -ForegroundColor Red
exit 1
