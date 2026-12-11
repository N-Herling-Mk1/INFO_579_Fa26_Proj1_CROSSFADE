"""Build project3/bson/collection.bson: the Task 1 collection as real binary BSON.

collection.json is MongoDB Extended JSON (text). This writes the same 15 documents as binary BSON,
one after another, which is the layout mongodump produces. Load it with:

    mongorestore --db crossfade --collection tracks project3/bson/collection.bson

Every document is checked: it must decode back to exactly the document read from collection.json,
and the whole file must decode to the same 15 documents in the same order. The output is
deterministic, so rebuilding from an unchanged collection.json leaves git clean.

collection.bson is a companion to the graded files, not one of them: the brief asks for
collection.json, and build_submission_zip.py does not include this file.

    python project3/scripts/build_collection_bson.py      (needs: pip install pymongo)
"""
import hashlib
import sys
from pathlib import Path

try:
    import bson
    from bson import json_util
except ImportError:
    sys.exit("[stop] needs the bson package that ships with pymongo:  pip install pymongo")

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "project3" / "deliverables" / "collection.json"
OUT = ROOT / "project3" / "bson" / "collection.bson"


def main():
    print(f"[1/3] reading {SRC.relative_to(ROOT)} as Extended JSON")
    docs = json_util.loads(SRC.read_text(encoding="utf-8"))
    if not isinstance(docs, list) or not docs:
        sys.exit("[stop] collection.json must be a non-empty list of documents")

    print(f"[2/3] encoding {len(docs)} documents to BSON")
    chunks = []
    for i, d in enumerate(docs, 1):
        b = bson.encode(d)
        if bson.decode(b) != d:
            sys.exit(f"[stop] document _id={d.get('_id')} does not round-trip")
        chunks.append(b)
        done = int(30 * i / len(docs))
        print(f"\r      [{'#' * done}{'.' * (30 - done)}] {i}/{len(docs)}  _id={d.get('_id')}  {len(b):>5} B", end="")
    print()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    data = b"".join(chunks)
    OUT.write_bytes(data)

    print("[3/3] checking the file")
    back = list(bson.decode_file_iter(open(OUT, "rb")))
    if back != docs:
        sys.exit("[stop] collection.bson does not decode to the same documents")
    print(f"[done] {OUT.relative_to(ROOT)}  {len(data):,} B  {len(back)} documents  "
          f"sha256 {hashlib.sha256(data).hexdigest()[:16]}  (round-trip checked)")


if __name__ == "__main__":
    main()
