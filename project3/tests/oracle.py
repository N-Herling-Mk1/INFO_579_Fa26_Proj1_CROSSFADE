"""Independent answers for the Project 3 tests, computed in plain Python from data.csv.

Nothing here reads the deliverables, the schema file or project3/scripts/build_collection.py. The column
types and scales are typed by hand from the Project 1 physical model (SPEC), the denormalization is done
again from scratch (oracle_docs), and every find / aggregate answer is a hand-written predicate or fold
over those documents. If a test fails, either the migration or the query disagrees with this second,
separately written account of the same data.
"""
import csv
import re
from collections import OrderedDict
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_EVEN

# ----------------------------------------------------------------------------- Project 1 column types (by hand)
# (column, kind, scale); kinds: int, str, dec, date, datetime, bin, bool. Order = Project 1 column order.
SPEC = {
    "artist": [("artist_id", "int", None), ("stage_name", "str", None), ("country", "str", None),
               ("joined_date", "date", None), ("payout_rate", "dec", 5), ("verified", "bool", None)],
    "track": [("track_id", "int", None), ("artist_id", "int", None), ("title", "str", None),
              ("duration", "int", None), ("release_date", "date", None), ("audio_checksum", "bin", None),
              ("ingest_status", "str", None)],
    "genre": [("genre_id", "int", None), ("name", "str", None), ("description", "str", None)],
    "scoring_model": [("model_id", "int", None), ("version_label", "str", None), ("fusion_type", "str", None),
                      ("embedding_dimension", "int", None), ("segment_length", "int", None),
                      ("training_corpus", "str", None), ("holdout_accuracy", "dec", 4), ("deployed_on", "date", None)],
    "track_score": [("track_id", "int", None), ("model_id", "int", None), ("genre_id", "int", None),
                    ("top_probability", "dec", 4), ("posterior_entropy", "dec", 4), ("model_divergence", "dec", 4),
                    ("segment_variance", "dec", 4), ("scored_on", "datetime", None)],
    "genre_probability": [("track_id", "int", None), ("model_id", "int", None), ("genre_id", "int", None),
                          ("probability", "dec", 4)],
}
# Foreign-key columns (Project 1 physical model): must not appear as fields in MongoDB.
FKS = {"track": {"artist_id"}, "track_score": {"track_id", "model_id", "genre_id"},
       "genre_probability": {"track_id", "model_id", "genre_id"}}


def snake(s):
    return re.sub(r"[^a-z0-9]+", "_", s.strip().lower()).strip("_")


def load_bulk(path):
    """data.csv as laid out in data.xlsx: per table a title row, a header row, data rows, a blank row."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    tables, i = {}, 0
    while i < len(rows):
        r = [c.strip() for c in rows[i]]
        if r and r[0] and not any(r[1:]):
            name, header = snake(r[0]), [snake(c) for c in rows[i + 1] if c.strip()]
            data, j = [], i + 2
            while j < len(rows) and any(c.strip() for c in rows[j]):
                data.append({h: (v if v != "" else None) for h, v in zip(header, rows[j][:len(header)])})
                j += 1
            tables[name] = data
            i = j
        else:
            i += 1
    return tables


def cast(v, kind, scale):
    if v is None:
        return None
    if kind == "int":
        return int(v)
    if kind == "dec":
        return Decimal(v).quantize(Decimal(1).scaleb(-scale))
    if kind == "date":
        return datetime.strptime(v, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    if kind == "datetime":
        return datetime.strptime(v, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    if kind == "bin":
        return bytes.fromhex(v[2:] if v.lower().startswith("0x") else v)
    if kind == "bool":
        return v == "1"
    return v


def typed_tables(path):
    raw = load_bulk(path)
    return {t: [{c: cast(r.get(c), k, s) for c, k, s in SPEC[t]} for r in raw[t]] for t in SPEC}


def strip_fk(table, row):
    return OrderedDict((c, row[c]) for c, _, _ in SPEC[table] if c not in FKS.get(table, ()))


def oracle_docs(path):
    """The 15 track documents, built again from data.csv. Keys in Project 1 column order."""
    T = typed_tables(path)
    artist = {r["artist_id"]: r for r in T["artist"]}
    model = {r["model_id"]: r for r in T["scoring_model"]}
    genre = {r["genre_id"]: r for r in T["genre"]}
    docs = []
    for tr in sorted(T["track"], key=lambda r: r["track_id"]):
        d = OrderedDict(_id=tr["track_id"])
        for c, v in strip_fk("track", tr).items():
            if c != "track_id":
                d[c] = v
        d["artist"] = strip_fk("artist", artist[tr["artist_id"]])
        d["scores"] = []
        for s in sorted((s for s in T["track_score"] if s["track_id"] == tr["track_id"]), key=lambda s: s["model_id"]):
            sc = OrderedDict(model=strip_fk("scoring_model", model[s["model_id"]]),
                             top_genre=strip_fk("genre", genre[s["genre_id"]]))
            sc.update(strip_fk("track_score", s))
            ps = sorted((p for p in T["genre_probability"]
                         if p["track_id"] == s["track_id"] and p["model_id"] == s["model_id"]), key=lambda p: p["genre_id"])
            sc["probabilities"] = [OrderedDict(genre=strip_fk("genre", genre[p["genre_id"]]),
                                               **strip_fk("genre_probability", p)) for p in ps]
            d["scores"].append(sc)
        docs.append(d)
    return docs, T


# ----------------------------------------------------------------------------- helpers
D = Decimal
RRM = "beardown_rrm"


def r4(x):
    return D(x).quantize(D("0.0001"), rounding=ROUND_HALF_EVEN)


def mean(xs):
    xs = list(xs)
    return sum(xs, D(0)) / len(xs)


def get(doc, path):
    for p in path.split("."):
        if doc is None:
            return None
        doc = doc.get(p)
    return doc


def project(doc, fields, positional=None):
    """Inclusion projection over dotted paths; `positional` = (array field, element) for "field.$"."""
    out = {"_id": doc["_id"]}
    for f in fields:
        if f.endswith(".$"):
            out[f[:-2]] = [positional]
            continue
        head, *rest = f.split(".")
        if head not in doc:
            continue
        if not rest:
            out[head] = doc[head]
        else:
            sub = project_sub(doc[head], ".".join(rest))
            if sub is not None:
                out.setdefault(head, {}).update(sub)
    return out


def project_sub(val, path):
    if isinstance(val, dict):
        head, *rest = path.split(".")
        if head not in val:
            return None
        return {head: val[head]} if not rest else {head: project_sub(val[head], ".".join(rest))}
    return None


# ----------------------------------------------------------------------------- find answers
def first_score(doc, pred):
    return next((s for s in doc["scores"] if pred(s)), None)


def find_answers(docs):
    """{tag: list of expected result documents (order not significant)}."""
    A = {}
    A["F1"] = [project(d, ["title", "artist.stage_name", "ingest_status"]) for d in docs
               if "static" in d["title"].lower() or "static" in d["artist"]["stage_name"].lower()]

    f2 = lambda s: s["model"]["version_label"] == RRM and s["posterior_entropy"] >= D("0.6")
    A["F2"] = [project(d, ["title", "artist.stage_name", "scores.$"], first_score(d, f2))
               for d in docs if first_score(d, f2)]

    A["F3"] = [project(d, ["title", "artist.artist_id", "artist.stage_name", "artist.country", "artist.payout_rate"])
               for d in docs if d["artist"]["verified"] is True and d["artist"]["country"] in ("GB", "DE")]

    A["F4"] = [project(d, ["title", "artist.stage_name", "release_date"]) for d in docs
               if not (d["ingest_status"] == "rejected" or d["ingest_status"] == "awaiting scoring"
                       or d["artist"]["verified"] is False)]

    cut = datetime(2026, 4, 1, tzinfo=timezone.utc)
    f5 = lambda s: s["model"]["version_label"] == RRM and s["scored_on"] < cut
    A["F5"] = [project(d, ["title", "scores.$"], first_score(d, f5)) for d in docs if first_score(d, f5)]

    A["F6"] = [project(d, ["title", "release_date", "duration", "ingest_status", "artist.stage_name"])
               for d in docs if d["artist"]["artist_id"] == 1048]

    A["F7"] = [{"_id": d["_id"], "title": d["title"], "artist": {"stage_name": d["artist"]["stage_name"]},
                "scores": [{"model": {"version_label": s["model"]["version_label"]}} for s in d["scores"]]}
               for d in docs if d["ingest_status"] == "scored"
               and not any(s["model"]["version_label"] == RRM for s in d["scores"])]
    return A


# ----------------------------------------------------------------------------- aggregate answers
def agg_answers(docs):
    """{tag: (expected rows, how to compare)}; compare = 'ordered' or a key for unordered rows."""
    A = {}
    scores = [(d, s) for d in docs for s in d["scores"]]

    # A1 per model version
    by = OrderedDict()
    for d, s in scores:
        by.setdefault(s["model"]["version_label"], []).append(s)
    rows = []
    for label, ss in by.items():
        divs = [s["model_divergence"] for s in ss if s["model_divergence"] is not None]
        rows.append({"_id": label, "model_id": ss[0]["model"]["model_id"],
                     "holdout_accuracy": ss[0]["model"]["holdout_accuracy"], "tracks_scored": len(ss),
                     "max_divergence": max(divs) if divs else None,
                     "mean_top_prob": r4(mean(s["top_probability"] for s in ss)),
                     "mean_entropy": r4(mean(s["posterior_entropy"] for s in ss))})
    A["A1"] = sorted(rows, key=lambda r: (-r["holdout_accuracy"], r["_id"]))

    # A2 fingerprint chips (equal entropies ordered by track id)
    rows = []
    for d, s in scores:
        if s["model"]["version_label"] != RRM:
            continue
        chips = sorted(({"genre": p["genre"]["name"], "probability": p["probability"]}
                        for p in s["probabilities"] if p["probability"] >= D("0.10")), key=lambda c: -c["probability"])
        rows.append({"track_id": d["_id"], "title": d["title"], "posterior_entropy": s["posterior_entropy"], "chips": chips})
    A["A2"] = sorted(rows, key=lambda r: (-r["posterior_entropy"], r["track_id"]))

    # A3 artist-facing card
    rows = []
    for d in docs:
        if d["ingest_status"] != "scored":
            continue
        ps = first_score(d, lambda s: s["model"]["version_label"] == RRM)
        rows.append({"card": {"artist": d["artist"]["stage_name"], "track": d["title"],
                              "minutes": round(d["duration"] / 60, 2),
                              "released": d["release_date"].strftime("%Y-%m")},
                     "models_scored": len(d["scores"]),
                     "production_verdict": None if ps is None else
                     {"genre": ps["top_genre"]["name"], "confidence": ps["top_probability"]}})
    A["A3"] = sorted(rows, key=lambda r: (r["card"]["artist"], r["card"]["track"]))

    # A4 station blend suggestions: each score's two strongest genres, as a sorted pair
    pairs = OrderedDict()
    for d, s in scores:
        top2 = sorted(s["probabilities"], key=lambda p: -p["probability"])[:2]
        blend = " + ".join(sorted(p["genre"]["name"] for p in top2))
        recs, votes = pairs.setdefault(blend, (set(), [0]))
        recs.add(d["title"]); votes[0] += 1
    A["A4"] = sorted(({"blend": b, "station_size": len(r), "model_votes": v[0], "recordings": sorted(r)}
                      for b, (r, v) in pairs.items()),
                     key=lambda r: (-r["station_size"], -r["model_votes"], r["blend"]))

    # A5 upload pipeline dashboard
    stages = OrderedDict()
    for d in sorted(docs, key=lambda d: (d["release_date"], d["_id"])):
        st = stages.setdefault(d["ingest_status"], {"titles": [], "artists": set()})
        st["titles"].append(d["title"]); st["artists"].add(d["artist"]["stage_name"])
    A["A5"] = sorted(({"stage": k, "recordings": len(v["titles"]), "titles": v["titles"], "artists": sorted(v["artists"])}
                      for k, v in stages.items()), key=lambda r: (-r["recordings"], r["stage"]))

    # A6 payout readiness by country
    ctry = OrderedDict()
    for d in docs:
        c = ctry.setdefault(d["artist"]["country"] or "(none)", {"artists": set(), "payable": 0, "held": 0})
        c["artists"].add(d["artist"]["stage_name"])
        c["payable" if d["artist"]["verified"] else "held"] += 1
    A["A6"] = sorted(({"country": k, "artists": sorted(v["artists"]),
                       "recordings": {"payable": v["payable"], "held": v["held"]}} for k, v in ctry.items()),
                     key=lambda r: (-r["recordings"]["held"], r["country"]))

    # A7 recordings bucketed by their largest model divergence
    bounds = [D("0"), D("0.02"), D("0.04"), D("0.06"), D("1")]
    per = []
    for d in docs:
        divs = [s["model_divergence"] for s in d["scores"] if s["model_divergence"] is not None]
        if divs:
            per.append((max(divs), d["_id"], d["title"]))
    buckets = OrderedDict()
    for mx, _, title in sorted(per):
        lo = next(b for b, hi in zip(bounds, bounds[1:]) if b <= mx < hi)
        buckets.setdefault(lo, []).append(title)
    A["A7"] = [{"_id": lo, "recordings": len(t), "titles": t} for lo, t in buckets.items()]
    return A


# Fields whose order MongoDB does not define ($addToSet): compared as sorted lists.
UNORDERED_FIELDS = {}
