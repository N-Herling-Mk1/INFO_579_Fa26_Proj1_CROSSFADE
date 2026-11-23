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

    f3 = lambda s: s["top_genre"]["name"] == "jazz" and any(
        p["genre"]["name"] == "hiphop" and p["probability"] >= D("0.25") for p in s["probabilities"])
    A["F3"] = [project(d, ["title", "artist.stage_name", "release_date"]) for d in docs if first_score(d, f3)]

    A["F4"] = [project(d, ["title", "artist.artist_id", "artist.stage_name", "artist.country", "artist.payout_rate"])
               for d in docs if d["artist"]["verified"] is True and d["artist"]["country"] in ("GB", "DE")]

    A["F5"] = [project(d, ["title", "artist.stage_name", "release_date"]) for d in docs
               if not (d["ingest_status"] == "rejected" or d["ingest_status"] == "awaiting scoring"
                       or d["artist"]["verified"] is False)]

    A["F6"] = [project(d, ["title", "artist.stage_name", "ingest_status", "release_date"]) for d in docs
               if len(d["scores"]) == 0 and d["ingest_status"] != "rejected"]

    cut = datetime(2026, 4, 1, tzinfo=timezone.utc)
    f7 = lambda s: s["model"]["version_label"] == RRM and s["scored_on"] < cut
    A["F7"] = [project(d, ["title", "scores.$"], first_score(d, f7)) for d in docs if first_score(d, f7)]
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

    # A2 genre shelves under the production model
    prod = sorted(((d, s) for d, s in scores if s["model"]["version_label"] == RRM),
                  key=lambda x: -x[1]["top_probability"])
    shelves = OrderedDict()
    for d, s in prod:
        shelves.setdefault(s["top_genre"]["name"], []).append(
            {"track_id": d["_id"], "title": d["title"], "top_probability": s["top_probability"]})
    A["A2"] = sorted(({"_id": g, "recordings": recs, "shelf_size": len(recs)} for g, recs in shelves.items()),
                     key=lambda r: (-r["shelf_size"], r["_id"]))

    # A3 fingerprint chips
    rows = []
    for d, s in scores:
        if s["model"]["version_label"] != RRM:
            continue
        chips = sorted(({"genre": p["genre"]["name"], "probability": p["probability"]}
                        for p in s["probabilities"] if p["probability"] >= D("0.10")), key=lambda c: -c["probability"])
        rows.append({"track_id": d["_id"], "title": d["title"], "posterior_entropy": s["posterior_entropy"], "chips": chips})
    A["A3"] = sorted(rows, key=lambda r: -r["posterior_entropy"])

    # A4 artist-facing card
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
    A["A4"] = sorted(rows, key=lambda r: (r["card"]["artist"], r["card"]["track"]))

    # A5 review queue: models disagree on top genre
    rows = []
    for d in docs:
        tops = {s["top_genre"]["name"] for s in d["scores"]}
        if len(tops) > 1:
            divs = [s["model_divergence"] for s in d["scores"] if s["model_divergence"] is not None]
            rows.append({"_id": d["_id"], "title": d["title"], "top_genres": sorted(tops),
                         "models": [s["model"]["version_label"] for s in d["scores"]],
                         "max_divergence": max(divs) if divs else None})
    A["A5"] = sorted(rows, key=lambda r: -(r["max_divergence"] or D(-1)))

    # A6 artists between genres
    art = OrderedDict()
    for d, s in scores:
        art.setdefault(d["artist"]["artist_id"], (d["artist"], [], set()))
        art[d["artist"]["artist_id"]][1].append(s["posterior_entropy"])
        art[d["artist"]["artist_id"]][2].add(d["title"])
    rows = [{"artist": {"artist_id": a["artist_id"], "stage_name": a["stage_name"]},
             "payout": {"verified": a["verified"], "rate_per_stream": a["payout_rate"]},
             "between_genres": {"mean_entropy": r4(mean(es)), "scores": len(es)},
             "catalogue": sorted(ts)} for a, es, ts in art.values()]
    A["A6"] = sorted(rows, key=lambda r: -r["between_genres"]["mean_entropy"])
    return A


# Fields whose order MongoDB does not define ($addToSet): compared as sorted lists.
UNORDERED_FIELDS = {"A5": ["top_genres"]}
