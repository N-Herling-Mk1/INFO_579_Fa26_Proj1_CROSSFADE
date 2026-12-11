# Local MongoDB setup (Windows laptop, Nov 29, 2026)

Repo copy of the site page `#p3/setup` (`project3/panels/setup.html`). How MongoDB was installed natively with `winget`, how it was checked, and the problems hit along the way. It was first used to test the INFO 579 Unit 13 assignment, before any Project 3 run.

**Status:** installed and verified. 9.0.8 was installed Nov 29; by Dec 11 the server reports **9.0.9** (`db.version()`). All 150 Project 3 tests pass on 9.0.9 (Dec 11, 2026), from a fresh download of the run-it-locally bundle; two logged runs compared with `compare_runs.ps1`: MATCH.

## What is installed

| Component | winget Id | Version | Folder (on PATH) |
|---|---|---|---|
| Server (`mongod`) | `MongoDB.Server` | 9.0.8 (Nov 29); 9.0.9 by Dec 11 | `C:\Program Files\MongoDB\Server\9.0\bin` |
| Shell (`mongosh`) | `MongoDB.Shell` | 2.14.1 | `%LOCALAPPDATA%\Programs\mongosh` |
| Database Tools (`mongoimport`, ...) | `MongoDB.DatabaseTools` | 100.20.1 | `C:\Program Files\MongoDB\Tools\100\bin` |

The server runs as the Windows service `MongoDB` (Running, Automatic) on `mongodb://localhost:27017`. Before this, a search of Program Files and `%LOCALAPPDATA%` found no MongoDB on the laptop.

## Install steps

1. **Use an admin shell.** The server installer registers a Windows service, which needs admin rights.
   ```powershell
   ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
   ```
   If it prints `False`: Win+X, then Terminal (Admin), or `Start-Process powershell -Verb RunAs`.
2. **Confirm the package Ids** with `winget search MongoDB --source winget`, then install:
   ```powershell
   $a = "--accept-package-agreements","--accept-source-agreements","-e"
   winget install --id MongoDB.Server        @a
   winget install --id MongoDB.Shell         @a
   winget install --id MongoDB.DatabaseTools @a
   ```
3. **Add the folders to the user PATH** (the server and tools installers don't do it):
   ```powershell
   $bins = Get-ChildItem "C:\Program Files\MongoDB","C:\Program Files\mongosh","$env:LOCALAPPDATA\Programs" -Recurse -Include mongod.exe,mongosh.exe,mongoimport.exe -EA 0 | % DirectoryName | Sort-Object -Unique
   "found:"; $bins
   $user = [Environment]::GetEnvironmentVariable("Path","User")
   [Environment]::SetEnvironmentVariable("Path", ((($user -split ';') + $bins | ? { $_ }) | Select-Object -Unique) -join ';', "User")
   ```
4. **Close every Windows Terminal window**, open a new one, and verify:
   ```powershell
   mongod --version; mongosh --version; mongoimport --version
   Get-Service MongoDB | ft Name, Status, StartType
   mongosh --quiet --eval "db.runCommand({ping:1})"     # { ok: 1 }
   ```

## Problems hit, and fixes

| Symptom | Cause | Fix |
|---|---|---|
| `mongod` / `mongosh` / `mongoimport` "not recognized" after install, even though PATH was saved | A new Windows Terminal tab copies the environment from when Terminal itself started | Close all Terminal windows and reopen, or reload PATH in the session: `$env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [Environment]::GetEnvironmentVariable("Path","User")` |
| `mongoimport`: `Failed: invalid $date value string: 2017-03-19`, 0 documents imported | `mongoimport` needs a full timestamp in `$date`; the Unit 13 `employee.json` has dates only | Import a copy with `T00:00:00Z` appended to each date (written to `%TEMP%`, original untouched), then check that `$type: "date"` matches every document. **Project 3's `collection.json` already uses full timestamps, so it isn't affected.** |
| A multi-line paste ran its lines in the wrong order (a file was written before the variable it used was set) | Pasting several lines at once into this terminal didn't run them in sequence | Paste lines that depend on each other one at a time, or put them in a `.ps1` file |
| `mongosh --eval '... "$equipment" ...'` gives `ReferenceError: $equipment is not defined` | Windows PowerShell 5.1 strips `"` characters inside an argument before passing it to an external program | Run the command inside interactive `mongosh`, or put it in a `.js` file and use `--file` |
| `clear` gives `ReferenceError: clear is not defined` in mongosh | mongosh has no `clear` command | `cls` or Ctrl+L |
| A long pasted line looks mangled when mongosh echoes it (e.g. `inpuinput:`) | mongosh redrawing the line on screen; the command runs as pasted | Ignore it. A real typo would raise an error instead of returning results |

## Smoke test

The first workload was the Unit 13 assignment (`find` queries on a `business` database): 9 employee and 11 training documents imported, every `hire_date` stored as a Date, 10 of 10 count checks passed, and every document returned by the 7 `find` queries had its `_id`. One of those queries uses a `$filter` expression in a `find` projection, which works on 9.0.8.

## What this changes for Project 3

- **[done Dec 11] Re-run the tests on the native server.** All 150 pass on 9.0.9. From the repo root (the tests drop and rebuild the `crossfade` database; the Unit 13 `business` database is not touched):
  ```powershell
  py -m pip install -r project3/tests/requirements.txt
  py -m pytest project3/tests
  ```
- **Skip the `docker run ... -p 27017:27017 mongo:8` line** in `project3/tests/README.md`. The native service already holds port 27017, so that container couldn't bind to it, and it isn't needed.
- **Port 27017 is taken by the native service.** The companion server design (`docs/server_design.md`, rule 3) already planned for this: the Docker `mongo` runs on the compose network with no port on the host.
- **Versions differ.** The Docker design uses `mongo:8`; the native server is 9.0.9. If a result differs between them, check this first.
