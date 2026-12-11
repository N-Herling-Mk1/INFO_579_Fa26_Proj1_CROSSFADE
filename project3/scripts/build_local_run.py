"""Build the Project 3 "run it locally" bundle: project3/local_run/p3_local_run.zip.

    python project3/scripts/build_local_run.py          (repo root; standard library only)

One download with everything needed to run the submission and the tests on a fresh machine:
    p3_local_run/project03_info579_group_1.zip   the submission, as uploaded (from project3/submission/)
    p3_local_run/p3_test_kit.zip                 the pytest suite and its inputs (from project3/tests/)
    p3_local_run/run_local.ps1                   runs it all in order, with progress prints (-Log, -Show, -PrintDb, -Only)
    p3_local_run/show.js                         prints what every find / aggregate in a query file returns
    p3_local_run/print_db.js                     prints the database: validator, indexes, every document
    p3_local_run/compare_runs.ps1                compares two run_local.ps1 -Log results (inputs, outcomes, error codes)
    p3_local_run/RUN_LOCAL.md                    the same steps by hand

Run it after build_submission_zip.py and build_tests_page.py, so it packs their latest output.
Site: the "Run it locally" button on the Project 3 overview (#p3/overview).
"""
import pathlib
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
P3 = ROOT / "project3"
OUT = P3 / "local_run" / "p3_local_run.zip"
FILES = [P3 / "submission" / "project03_info579_group_1.zip",
         P3 / "tests" / "p3_test_kit.zip",
         P3 / "local_run" / "run_local.ps1",
         P3 / "local_run" / "show.js",
         P3 / "local_run" / "print_db.js",
         P3 / "local_run" / "compare_runs.ps1",
         P3 / "local_run" / "RUN_LOCAL.md"]
STAMP = (2026, 12, 13, 0, 0, 0)          # fixed, so an unchanged bundle rebuilds byte for byte


def main():
    n = len(FILES) + 1
    for p in FILES:
        if not p.is_file():
            sys.exit(f"[stop] missing {p.relative_to(ROOT)} (build it first)")
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for i, p in enumerate(FILES, 1):
            data = p.read_bytes()
            if p.suffix in (".ps1", ".md", ".js"):          # Windows line endings for the PowerShell user
                data = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            info = zipfile.ZipInfo(f"p3_local_run/{p.name}", STAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)
            print(f"[{i}/{n}] {p.name:32s} {len(data):>9,} B", flush=True)
    with zipfile.ZipFile(OUT) as z:
        bad = z.testzip()
        if bad:
            sys.exit(f"[stop] {bad} is corrupt in {OUT.name}")
    print(f"[{n}/{n}] done: {OUT.relative_to(ROOT)} ({OUT.stat().st_size:,} B, checked)")


if __name__ == "__main__":
    main()
