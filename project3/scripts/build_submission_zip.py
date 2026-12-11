"""Build the Project 3 submission zip: project3/submission/project03_info579_group_1.zip.

The brief: "Compress all the deliverables into a single zip file ... The name file must follow the
format: project03_groupcode.zip". Our group code is info579_group_1.

The zip holds the five graded files from project3/deliverables/ and nothing else, flat (no folders).
Every entry gets the same fixed timestamp, so rebuilding from unchanged files gives a byte-identical
zip and git shows no change. Rerun this after any deliverable changes.

    python project3/scripts/build_submission_zip.py
"""
import hashlib
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "project3" / "deliverables"
OUT = ROOT / "project3" / "submission" / "project03_info579_group_1.zip"
FILES = ["collection.json", "collection.pdf", "collection_creation.js", "find_queries.js", "aggregate_pipelines.js"]
STAMP = (2026, 12, 13, 0, 0, 0)  # the due date; fixed so the zip is reproducible


def main():
    missing = [f for f in FILES if not (SRC / f).is_file()]
    if missing:
        sys.exit(f"[stop] missing from {SRC}: {', '.join(missing)}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    total = 0
    with zipfile.ZipFile(OUT, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for i, name in enumerate(FILES, 1):
            data = (SRC / name).read_bytes()
            info = zipfile.ZipInfo(name, date_time=STAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, data)
            total += len(data)
            bar = "#" * i + "." * (len(FILES) - i)
            print(f"[{bar}] {i}/{len(FILES)}  {name:<24} {len(data):>9,} B  sha256 {hashlib.sha256(data).hexdigest()[:16]}")
    with zipfile.ZipFile(OUT) as z:
        names = z.namelist()
        bad = z.testzip()
    if names != FILES or bad:
        sys.exit(f"[stop] zip check failed: names={names} bad={bad}")
    print(f"[done] {OUT.relative_to(ROOT)}  {OUT.stat().st_size:,} B zipped from {total:,} B  ({len(names)} files, checked)")


if __name__ == "__main__":
    main()
