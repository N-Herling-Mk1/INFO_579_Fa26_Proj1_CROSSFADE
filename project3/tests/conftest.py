"""Shared set-up for the CROSSFADE Project 3 (MongoDB) tests.

Finds the input files, checks mongod + mongosh, rebuilds the `crossfade` database from
collection_creation.js, runs the query scripts through a capture shim (capture.js), and parses the
scripts into tagged, commented commands.

Files are looked for in this order: command-line option, environment variable, this folder, the
current folder, the repository layout. So the tests run the same from a clone of the repo or from a
folder holding the test kit plus the deliverables downloaded from the site:

    data.csv                  Project 1 sample data, bulk view (site: Home > Project 1 data)
    collection.json           Task 1
    collection_creation.js    Task 2
    find_queries.js           Task 3
    aggregate_pipelines.js    Task 4
    use_cases.json            the Project 1 use cases (comes with the test kit)
    p3_use_cases.json         the Project 3 use cases (comes with the test kit)

Connection: CROSSFADE_MONGO_URI (default mongodb://127.0.0.1:27017); mongosh from CROSSFADE_MONGOSH
or PATH. The tests DROP and rebuild the `crossfade` database on that server.
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
from datetime import datetime
from decimal import Decimal

import pytest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent.parent if (HERE.parent.parent / "project1").is_dir() else None
DB = "crossfade"

CANDIDATES = {
    "data": ("CROSSFADE_DATA", "data.csv", "project1/data_export/data.csv"),
    "collection": ("CROSSFADE_COLLECTION", "collection.json", "project3/deliverables/collection.json"),
    "creation": ("CROSSFADE_CREATION", "collection_creation.js", "project3/deliverables/collection_creation.js"),
    "finds": ("CROSSFADE_FINDS", "find_queries.js", "project3/deliverables/find_queries.js"),
    "aggs": ("CROSSFADE_AGGS", "aggregate_pipelines.js", "project3/deliverables/aggregate_pipelines.js"),
    "use_cases": ("CROSSFADE_USE_CASES", "use_cases.json", "project2/data/use_cases.json"),
    "p3_use_cases": ("CROSSFADE_P3_USE_CASES", "p3_use_cases.json", "project3/data/p3_use_cases.json"),
}


def pytest_addoption(parser):
    g = parser.getgroup("crossfade")
    for k in CANDIDATES:
        g.addoption("--" + k.replace("_", "-"), dest=k)
    g.addoption("--mongo-uri", dest="mongo_uri")
    g.addoption("--mongosh", dest="mongosh")


def find_file(config, key):
    env, name, repo_rel = CANDIDATES[key]
    given = config.getoption(key) or os.environ.get(env)
    places = [pathlib.Path(given)] if given else []
    places += [HERE / name, pathlib.Path.cwd() / name] + ([REPO / repo_rel] if REPO else [])
    for p in places:
        if p.is_file():
            return p.resolve()
    raise pytest.UsageError(f"cannot find {name}; looked in: " + ", ".join(map(str, places)) +
                            f". Put it next to the tests or pass --{key.replace('_', '-')} PATH.")


# ----------------------------------------------------------------------------- environment
class Env:
    def __init__(self, config):
        self.files = {k: find_file(config, k) for k in CANDIDATES}
        self.uri = config.getoption("mongo_uri") or os.environ.get("CROSSFADE_MONGO_URI", "mongodb://127.0.0.1:27017")
        self.mongosh = config.getoption("mongosh") or os.environ.get("CROSSFADE_MONGOSH") or shutil.which("mongosh")
        if not self.mongosh:
            pytest.exit("mongosh not found: install it (https://www.mongodb.com/try/download/shell) or set CROSSFADE_MONGOSH", 2)
        from pymongo import MongoClient
        self.client = MongoClient(self.uri, serverSelectionTimeoutMS=3000)
        try:
            self.server = self.client.server_info()["version"]
        except Exception as e:  # noqa: BLE001
            pytest.exit(f"cannot reach MongoDB at {self.uri}: {e}. Start mongod (or docker compose up mongo).", 2)
        self.db = self.client[DB]

    def mongosh_run(self, script, extra_env=None, timeout=120):
        env = dict(os.environ, **(extra_env or {}))
        return subprocess.run([self.mongosh, "--quiet", "--norc", self.uri, str(script)],
                              capture_output=True, text=True, timeout=timeout, env=env)

    def rebuild(self):
        """Drop `crossfade` and run collection_creation.js; returns the CompletedProcess."""
        self.client.drop_database(DB)
        return self.mongosh_run(self.files["creation"])

    def capture(self, script):
        """Run a query script through capture.js; returns (calls, error, CompletedProcess)."""
        from bson import json_util
        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td) / "calls.json"
            cp = self.mongosh_run(HERE / "capture.js", {"CAPTURE_IN": str(script), "CAPTURE_OUT": str(out)})
            if not out.exists():
                return [], f"capture produced no output: {cp.stderr or cp.stdout}", cp
            data = json_util.loads(out.read_text(encoding="utf-8"))
        return data["calls"], data["error"], cp


def pytest_configure(config):
    config._crossfade_env = None


@pytest.fixture(scope="session")
def env(request):
    e = Env(request.config)
    print(f"\n[env] MongoDB {e.server} at {e.uri}; mongosh {e.mongosh}")
    for k, p in e.files.items():
        print(f"[env] {k:10s} {p}")
    return e


@pytest.fixture(scope="session")
def built(env):
    """`crossfade.tracks` freshly built by collection_creation.js."""
    print("[build] dropping `crossfade`, running collection_creation.js")
    cp = env.rebuild()
    assert cp.returncode == 0, f"collection_creation.js failed:\n{cp.stdout}\n{cp.stderr}"
    return cp


# ----------------------------------------------------------------------------- parsing the .js deliverables
TAG_RE = re.compile(r"^//\s*\[([FA]\d+)\]\s*(.*)$")


class Command:
    def __init__(self, tag, header, comment, code):
        self.tag, self.header, self.comment, self.code = tag, header, comment, code
        self.use_cases = re.findall(r"UC-\d{2}", header)
        self.declared = sorted(set(re.findall(r"\(([a-e])\)", header)))

    def __repr__(self):
        return f"<{self.tag}>"


def parse_commands(path):
    """Split a query script into tagged commands: the `// [F1] ...` comment block and the code under it."""
    lines = pathlib.Path(path).read_text(encoding="utf-8").splitlines()
    cmds, i = [], 0
    while i < len(lines):
        m = TAG_RE.match(lines[i].strip())
        if not m:
            i += 1
            continue
        tag, header, comment = m.group(1), m.group(2), [lines[i]]
        i += 1
        while i < len(lines) and lines[i].strip().startswith("//"):
            comment.append(lines[i]); i += 1
        code = []
        # stop at the next tag, or at the labelled designed-to-fail section at the end of the file
        while i < len(lines) and not TAG_RE.match(lines[i].strip()) and not lines[i].startswith(("/*", "// ====")):
            code.append(lines[i]); i += 1
        cmds.append(Command(tag, header, "\n".join(comment), "\n".join(code).strip()))
    return cmds


ERR_MARK = "// DESIGNED TO FAIL"   # banner line that opens the labelled designed-to-fail section at the end of a query file


def graded_part(text):
    """The file up to the designed-to-fail section (those examples run on purpose but are not graded commands)."""
    i = text.find(ERR_MARK)
    return text if i < 0 else text[:i]


def error_part(text):
    """The labelled designed-to-fail section at the end of a query file ('' if there is none)."""
    i = text.find(ERR_MARK)
    return "" if i < 0 else text[i:]


def count_calls(path, method):
    """Graded calls of db.<coll>.<method>( : outside comments (// lines and /* ... */ blocks) and before the
    designed-to-fail section."""
    raw = re.sub(r"/\*.*?\*/", "", graded_part(pathlib.Path(path).read_text(encoding="utf-8")), flags=re.S)
    text = "\n".join(l for l in raw.splitlines() if not l.strip().startswith("//"))
    return len(re.findall(r"\bdb\.\w+\." + method + r"\s*\(", text))


# ----------------------------------------------------------------------------- comparing values
def canon(v, unordered=()):
    """BSON / Python value -> comparable plain value. Numbers compare by value (Decimal), dates as ISO."""
    from bson.decimal128 import Decimal128
    from bson.int64 import Int64
    if isinstance(v, dict):
        return {k: (sorted(canon(x) for x in v[k]) if k in unordered and isinstance(v[k], list) else canon(v[k], unordered))
                for k in v}
    if isinstance(v, (list, tuple)):
        return [canon(x, unordered) for x in v]
    if isinstance(v, Decimal128):
        return ("num", v.to_decimal().normalize())
    if isinstance(v, bool) or v is None:
        return v
    if isinstance(v, (int, Int64)):
        return ("num", Decimal(int(v)).normalize())
    if isinstance(v, float):
        return ("num", Decimal(repr(round(v, 10))).normalize())
    if isinstance(v, Decimal):
        return ("num", v.normalize())
    if isinstance(v, datetime):
        return v.replace(tzinfo=None).isoformat()
    if isinstance(v, bytes):
        return v.hex()
    return v


def walk(node, fn):
    """Call fn(key, value) for every key in a nested dict/list structure."""
    if isinstance(node, dict):
        for k, v in node.items():
            fn(k, v)
            walk(v, fn)
    elif isinstance(node, list):
        for x in node:
            walk(x, fn)


ACCUMULATORS = {"$sum", "$avg", "$min", "$max", "$first", "$last", "$push", "$addToSet", "$count",
                "$stdDevPop", "$stdDevSamp", "$mergeObjects", "$top", "$bottom", "$topN", "$bottomN"}
UNCOUNTED = {"$sort", "$limit", "$skip"}


def find_features(call):
    f, p = call["filter"], call["projection"] or {}
    keys = []
    walk(f, lambda k, v: keys.append(k))
    have = set()
    if "$regex" in keys or any(hasattr(v, "pattern") for v in _values(f)): have.add("a")
    if "$elemMatch" in keys: have.add("b")
    if any("." in k and not k.startswith("$") for k in keys): have.add("c")
    if any(k.endswith(".$") for k in p): have.add("d")
    if "$nor" in keys: have.add("e")
    return have


def _values(node):
    out = []
    walk(node, lambda k, v: out.append(v))
    return out


def agg_features(call):
    have = set()
    for st in call["pipeline"]:
        (name, body), = st.items()
        if name == "$unwind": have.add("a")
        if name == "$group":
            accs = {next(iter(v)) for k, v in body.items() if k != "_id" and isinstance(v, dict) and v}
            if accs & ACCUMULATORS: have.add("b")
            if "$push" in accs: have.add("c")
        if name == "$project":
            keys = []
            walk(body, lambda k, v: keys.append(k))
            if "$filter" in keys: have.add("d")
            if any(isinstance(v, (dict, str)) for k, v in body.items() if k != "_id"): have.add("e")
    return have


def counted_stages(call):
    return [next(iter(st)) for st in call["pipeline"] if next(iter(st)) not in UNCOUNTED]
