# Nidhi #todo

CROSSFADE | INFO 579 Project 3 | run it on your laptop and send Nathan the results. Windows 11. Written Dec 11, 2026. Web page with the same content: https://n-herling-mk1.github.io/INFO_579_Fa26_Proj1_CROSSFADE/#p3/nidhi

## Goal

Run our Project 3 submission and all 150 of our tests on your own Windows 11 laptop. This is a second, independent run: if your results match Nathan's, the submission works the same on two different machines.

Nothing here changes the graded files. The tests create (and re-create) one database called "crossfade" on your local MongoDB. Nothing else on your computer is touched.

Time: about 20-30 minutes the first time (mostly installing MongoDB), about 1 minute for the run itself.

## Deliverable to Nathan

1. The ONE results zip the run writes, in p3_local_run\results\ (named like <YOURCOMPUTER>_<yyyyMMdd>_<HHmmss>.zip, about 7-8 KB).
2. Whether the run ended with: DONE: all selected tests passed
3. Anything that was confusing or did not match these instructions.

By Sat Dec 12 evening if you can. Project 3 is due Sun Dec 13, 2026, 11:59 PM.

Nathan runs compare_runs.ps1 with his results zip and yours. It checks that both runs tested the same files (SHA-256 fingerprints), got the same 150 test outcomes and the same four designed-to-fail error codes, and ends VERDICT: MATCH or VERDICT: DIFFER.

## Step 1 of 6: Check what is already installed

Open Windows PowerShell: Start menu, type PowerShell, press Enter. All commands on this page go there; copy each block exactly.

```powershell
mongosh --version
py --version
Get-Service MongoDB
```

| Command | What it does |
|---|---|
| `mongosh --version` | Prints the MongoDB shell version if mongosh is installed and on your PATH. |
| `py --version` | Prints the Python version through the py launcher, which our script uses. |
| `Get-Service MongoDB` | Shows the MongoDB server's Windows service and whether it is Running. |

You should see:

- A version number, a Python 3 version, and a line with Running.
- All three work: skip to Step 4. Any says "not recognized" or "Cannot find any service": do Step 2 (MongoDB) and/or Step 3 (Python) for the missing piece.

## Step 2 of 6: Install MongoDB Server and mongosh (only if missing)

The server installs as a Windows service, which needs an administrator window for 2a-2c.

**2a. Open PowerShell as administrator (Win+X, "Terminal (Admin)") and check it really is admin**

```powershell
([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
```

| Command | What it does |
|---|---|
| `([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)` | Prints True in an administrator window, False otherwise. |

**2b. Install the server, the shell and the tools**

```powershell
$a = "--accept-package-agreements","--accept-source-agreements","-e"
winget install --id MongoDB.Server        @a
winget install --id MongoDB.Shell         @a
winget install --id MongoDB.DatabaseTools @a
```

| Command | What it does |
|---|---|
| `$a = "--accept-package-agreements","--accept-source-agreements","-e"` | Stores the winget flags: accept the licence prompts, and match each package id exactly. |
| `winget install --id MongoDB.Server        @a` | Installs mongod, the database server, as the Windows service MongoDB. |
| `winget install --id MongoDB.Shell         @a` | Installs mongosh, the shell our script talks to the server with. |
| `winget install --id MongoDB.DatabaseTools @a` | Installs mongoimport and friends (not used by the tests; part of a normal setup). |

**2c. Add them to your PATH (the installers do not do this)**

```powershell
$bins = Get-ChildItem "C:\Program Files\MongoDB","C:\Program Files\mongosh","$env:LOCALAPPDATA\Programs" -Recurse -Include mongod.exe,mongosh.exe,mongoimport.exe -EA 0 | % DirectoryName | Sort-Object -Unique
"found:"; $bins
$user = [Environment]::GetEnvironmentVariable("Path","User")
[Environment]::SetEnvironmentVariable("Path", ((($user -split ';') + $bins | ? { $_ }) | Select-Object -Unique) -join ';', "User")
```

| Command | What it does |
|---|---|
| `$bins = Get-ChildItem "C:\Program Files\MongoDB","C:\Program Files\mongosh","$env:LOCALAPPDATA\Programs" -Recurse -Include mongod.exe,mongosh.exe,mongoimport.exe -EA 0 \| % DirectoryName \| Sort-Object -Unique` | Finds the folders that hold mongod.exe, mongosh.exe and mongoimport.exe. |
| `"found:"; $bins` | Shows those folders, so you can see they were found. |
| `$user = [Environment]::GetEnvironmentVariable("Path","User")` | Reads your current user PATH. |
| `[Environment]::SetEnvironmentVariable("Path", ((($user -split ';') + $bins \| ? { $_ }) \| Select-Object -Unique) -join ';', "User")` | Adds the found folders to your user PATH, without duplicates. Only NEW windows see the change. |

**2d. Close EVERY PowerShell / Terminal window, open a new normal one, and check**

```powershell
mongosh --version
Get-Service MongoDB
mongosh --quiet --eval "db.runCommand({ping:1})"
```

| Command | What it does |
|---|---|
| `mongosh --version` | mongosh is now found. |
| `Get-Service MongoDB` | The service exists; Status should be Running. |
| `mongosh --quiet --eval "db.runCommand({ping:1})"` | Asks the server to answer; it must print { ok: 1 }. |

You should see:

- The last command prints { ok: 1 }.

> If Get-Service shows Stopped: in an administrator window run  Start-Service MongoDB

## Step 3 of 6: Install Python (only if "py --version" failed)

Install Python 3 from https://www.python.org/downloads/ (the Windows installer). It includes the py launcher our script uses. Do NOT use the Microsoft Store version of Python: it has no py.

**Then open a NEW PowerShell window and check**

```powershell
py --version
```

| Command | What it does |
|---|---|
| `py --version` | Prints Python 3.x.x. |

You should see:

- A Python 3 version.

## Step 4 of 6: Download the run-it-locally bundle into an empty folder

This makes a folder on your Desktop called p3_check and downloads the bundle straight from our project site, so the file name is always right (a browser may add "(1)").

```powershell
New-Item -ItemType Directory "$env:USERPROFILE\Desktop\p3_check" -Force | Out-Null
cd "$env:USERPROFILE\Desktop\p3_check"
Invoke-WebRequest "https://n-herling-mk1.github.io/INFO_579_Fa26_Proj1_CROSSFADE/project3/local_run/p3_local_run.zip" -OutFile .\p3_local_run.zip
(Get-Item .\p3_local_run.zip).Length
```

| Command | What it does |
|---|---|
| `New-Item -ItemType Directory "$env:USERPROFILE\Desktop\p3_check" -Force \| Out-Null` | Creates Desktop\p3_check (no error if it already exists). |
| `cd "$env:USERPROFILE\Desktop\p3_check"` | Moves into that folder. |
| `Invoke-WebRequest "https://n-herling-mk1.github.io/INFO_579_Fa26_Proj1_CROSSFADE/project3/local_run/p3_local_run.zip" -OutFile .\p3_local_run.zip` | Downloads the bundle from the project site as p3_local_run.zip. |
| `(Get-Item .\p3_local_run.zip).Length` | Prints its size in bytes. Nathan's verified run used 345958; if yours differs, tell Nathan the number and carry on. |

**Unpack it and look inside**

```powershell
Expand-Archive .\p3_local_run.zip -DestinationPath . -Force
cd .\p3_local_run
ls
```

| Command | What it does |
|---|---|
| `Expand-Archive .\p3_local_run.zip -DestinationPath . -Force` | Unzips it into a folder p3_local_run (overwrites an older copy). |
| `cd .\p3_local_run` | Moves into it. Steps 5 and 6 run from here. |
| `ls` | Lists the 7 files below. |

You should see:

- 7 files:
- run_local.ps1 - the one script you run in Step 5
- project03_info579_group_1.zip - our submission, exactly as handed in
- p3_test_kit.zip - our 150 tests
- compare_runs.ps1 - what Nathan uses to compare your results with his
- show.js, print_db.js - optional viewers (see Optional extras)
- RUN_LOCAL.md - the general guide to the bundle

## Step 5 of 6: Run everything (one command)

Still inside the p3_local_run folder:

```powershell
powershell -ExecutionPolicy Bypass -File .\run_local.ps1 -Log
```

| Command | What it does |
|---|---|
| `powershell -ExecutionPolicy Bypass -File .\run_local.ps1 -Log` | Starts a fresh Windows PowerShell that allows this one script to run (your settings are not changed) and runs it. -Log also saves everything for Step 6. |

You should see:

- It prints 9 numbered steps. A good run looks like this:
- [1/9] checks mongosh, MongoDB and Python ... ok
- [2/9] unzips the submission into .\sub and lists the five graded files
- [3/9] runs collection_creation.js ... tracks: 15 documents (expected 15)
- [4/9] skipped (add -PrintDb to print it)
- [5/9] runs find_queries.js: two blocks starting ** [failure test - designed to fail] **, each ending (as expected)
- [6/9] runs aggregate_pipelines.js: two more of those blocks, also (as expected)
- [7/9] unzips the test kit and installs pytest and pymongo ... ok (needs internet the first time)
- [8/9] runs the 150 tests against the files in .\sub ... 150 passed
- [9/9] writes the results folder and zip ... zipped: <path>\results\<YOURCOMPUTER>_<date>_<time>.zip
- DONE: all selected tests passed (tests: all).

> The four designed-to-fail commands FAIL ON PURPOSE (instructor-approved, labelled). That is correct; it is not a problem with your setup.

> A "1 warning" about anyio / CallSpec2 near the end is harmless; ignore it.

> If the run does NOT end with "all selected tests passed", do not try to fix anything: still do Step 6 and send the zip (if one was written) plus a copy of the red/yellow lines. The point is to see what happens on your machine, good or bad.

## Step 6 of 6: Send Nathan the results zip

```powershell
explorer .\results
```

| Command | What it does |
|---|---|
| `explorer .\results` | Opens the results folder in File Explorer. |

You should see:

- Send Nathan the ONE .zip file in it, named like <YOURCOMPUTER>_<yyyyMMdd>_<HHmmss>.zip (about 7-8 KB). It holds four small text files:
- run_log.txt - everything that was shown on screen
- environment.txt - your Windows / PowerShell / Python / MongoDB versions, the options used, and a SHA-256 fingerprint of every file tested
- test_results.txt - one line per test with its outcome
- pytest_junit.xml - the test tool's own report

> It contains no passwords and nothing from outside this folder; it does show your computer name and Windows user name.

> In your message to Nathan, also say whether the run ended with "DONE: all selected tests passed", and anything that was confusing or did not match these instructions.

## If something goes wrong

| What you see | What to do |
|---|---|
| "mongosh" / "mongod" is not recognized | Do Step 2c, then CLOSE ALL PowerShell windows and open a new one. |
| STOP: mongosh is not on PATH | Same as above. |
| STOP: the Python launcher 'py' is not on PATH | Do Step 3 (python.org installer), then open a new window. |
| STOP: MongoDB is not answering | In an administrator window: Start-Service MongoDB, then run Step 5 again. |
| "running scripts is disabled on this system" | Use the exact Step 5 command; its "-ExecutionPolicy Bypass" part fixes this. |
| STOP: pip install failed | The first run needs internet (it installs pytest and pymongo). Check the connection, run Step 5 again. |
| Invoke-WebRequest fails | Open https://n-herling-mk1.github.io/INFO_579_Fa26_Proj1_CROSSFADE/#p3/overview, use "Download the run-it-locally bundle", save it in Desktop\p3_check, rename it to p3_local_run.zip if Windows added "(1)", then continue Step 4 at Expand-Archive. |
| ReferenceError ... is not defined (your own mongosh --eval) | PowerShell drops inner double quotes. Use double outside, single inside: mongosh --eval "db.getSiblingDB('crossfade').tracks.countDocuments()" |
| Anything else | Send Nathan the zip (if any) and a copy of the screen. Do not try to fix test files. |

## Optional extras (not needed for the check)

- `powershell -ExecutionPolicy Bypass -File .\run_local.ps1 -Show`: Also prints what every query and pipeline returns.
- `powershell -ExecutionPolicy Bypass -File .\run_local.ps1 -PrintDb`: Also prints the whole database (15 documents).

Optional practice, not needed for the check: write the 7 find queries yourself in nidhi_find_queries.js (and, as a stretch, pipelines in nidhi_aggregate_pipelines.js). Each starter is the graded file with the query code taken out: every comment is kept, and each command has one STUB line to replace. Test it from a copy of the repo:

```powershell
git clone https://github.com/N-Herling-Mk1/INFO_579_Fa26_Proj1_CROSSFADE.git
cd INFO_579_Fa26_Proj1_CROSSFADE
py -m pip install -r project3/tests/requirements.txt
py -m pytest project3/tests/test_use_cases.py project3/tests/test_queries.py --finds=C:\path\to\nidhi_find_queries.js
```
