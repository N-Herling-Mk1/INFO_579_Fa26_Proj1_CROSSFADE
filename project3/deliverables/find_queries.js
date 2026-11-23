// =============================================================================
// CROSSFADE · INFO 579 Project 3 · Task 3: find_queries.js
// info579_group_1 (Herling, Nathan; Pabari, Nidhi Nilesh)
//
// find queries on the `tracks` collection built by collection_creation.js.
// Every query has a filter and a projection. Each comment gives the query's tag,
// the Project 1 use cases it serves (UC-##), the brief requirements it covers,
// and the business question it answers.
// Run in mongosh:   mongosh --file find_queries.js
// =============================================================================

db = db.getSiblingDB("crossfade");

// [F1] UC-03 · requirements (a) $regex, (c) embedded document
// Catalogue search box. A listener types "static"; the search must match a
// recording title or an artist's stage name, case-insensitively and anywhere in
// the text, so new uploads by lesser-known artists surface as readily as hits.
// The stage name is embedded in each track, so one query searches both.
db.tracks.find(
  { $or: [ { title: { $regex: "static", $options: "i" } },
           { "artist.stage_name": { $regex: "static", $options: "i" } } ] },
  { _id: 1, title: 1, "artist.stage_name": 1, ingest_status: 1 }
);

// [F2] UC-10, UC-12 · requirements (b) $elemMatch, (d) positional $
// Station candidates. A station runs on the production model (beardown_rrm) and
// wants recordings that sit genuinely between genres: posterior entropy of at
// least 0.6 under THAT model. $elemMatch makes both conditions hold on the same
// score (not one score for the model and another for the entropy), and the
// positional $ returns only that matching score instead of every model's score.
db.tracks.find(
  { scores: { $elemMatch: { "model.version_label": "beardown_rrm",
                            posterior_entropy: { $gte: NumberDecimal("0.6") } } } },
  { title: 1, "artist.stage_name": 1, "scores.$": 1 }
);

// [F3] UC-11, UC-12 · requirement (b) $elemMatch (nested)
// Jazz / hip-hop crossover shelf. Find recordings that some model scored as jazz
// at the top while still giving hip-hop at least 0.25 of the probability: a
// second genre strong enough for a blend station to use. The inner $elemMatch
// ties genre and threshold to the same probability; the outer one ties that
// probability to a score whose top genre is jazz.
db.tracks.find(
  { scores: { $elemMatch: {
      "top_genre.name": "jazz",
      probabilities: { $elemMatch: { "genre.name": "hiphop", probability: { $gte: NumberDecimal("0.25") } } } } } },
  { title: 1, "artist.stage_name": 1, release_date: 1 }
);

// [F4] UC-02, UC-01 · requirement (c) query on embedded documents
// Payout run for the European payment processor. Royalties are routed by the
// artist's country and only verified artists are paid, so the run filters on
// two fields of the embedded artist document and returns what the payout file
// needs: stage name, country and per-stream rate for each recording.
db.tracks.find(
  { "artist.verified": true, "artist.country": { $in: ["GB", "DE"] } },
  { title: 1, "artist.artist_id": 1, "artist.stage_name": 1, "artist.country": 1, "artist.payout_rate": 1 }
);

// [F5] UC-03, UC-04, UC-02 · requirements (e) $nor, (c) embedded document
// Featured-uploads shelf on the home page. A recording may be featured only if
// NONE of the following holds: moderation rejected it, it is still waiting to be
// scored (no genre placement to show), or its artist is unverified (cannot yet
// be paid for the plays the shelf would bring).
db.tracks.find(
  { $nor: [ { ingest_status: "rejected" },
            { ingest_status: "awaiting scoring" },
            { "artist.verified": false } ] },
  { title: 1, "artist.stage_name": 1, release_date: 1 }
);

// [F6] UC-04 · requirements: $size on an array, $ne
// Scoring backlog for the ingest pipeline. A recording becomes streamable only
// once at least one model has scored it, so the pipeline lists uploads that have
// no score yet and have not been rejected by moderation (a rejected upload is
// never scored, so it is not backlog).
db.tracks.find(
  { scores: { $size: 0 }, ingest_status: { $ne: "rejected" } },
  { title: 1, "artist.stage_name": 1, ingest_status: 1, release_date: 1 }
);

// [F7] UC-09, UC-08 · requirements (b) $elemMatch, (d) positional $
// Re-score list for a model redeployment. Scores produced before a model
// version's redeployment date must be recomputed with the new build. The ops
// console passes the model and its redeployment date as parameters; here the
// production model beardown_rrm is redeployed on 2026-04-01. $elemMatch keeps
// model and date on the same score, and $ returns only the score to recompute.
db.tracks.find(
  { scores: { $elemMatch: { "model.version_label": "beardown_rrm",
                            scored_on: { $lt: ISODate("2026-04-01T00:00:00Z") } } } },
  { title: 1, "scores.$": 1 }
);
