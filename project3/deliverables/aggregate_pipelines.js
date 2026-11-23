// =============================================================================
// CROSSFADE · INFO 579 Project 3 · Task 4: aggregate_pipelines.js
// info579_group_1 (Herling, Nathan; Pabari, Nidhi Nilesh)
//
// Aggregate pipelines on the `tracks` collection built by collection_creation.js.
// Every pipeline has at least 2 stages besides $sort, $limit and $skip. Each
// comment gives the pipeline's tag, the Project 1 use cases it serves (UC-##),
// the brief requirements it covers, and the business question it answers.
// Run in mongosh:   mongosh --file aggregate_pipelines.js
// =============================================================================

db = db.getSiblingDB("crossfade");

// [A1] UC-08 · requirements (a) $unwind, (b) $group with accumulators
// Model-version report. Several BEARDOWN versions are in service at once and
// their outputs are weighted by holdout accuracy. For each version: how many
// recordings it has scored, how confident it is on average (top probability),
// how often it leaves a recording between genres (mean posterior entropy), and
// its holdout accuracy, so the team can see whether accuracy and confidence agree.
db.tracks.aggregate([
  { $unwind: "$scores" },
  { $group: {
      _id: "$scores.model.version_label",
      model_id:          { $first: "$scores.model.model_id" },
      holdout_accuracy:  { $first: "$scores.model.holdout_accuracy" },
      tracks_scored:     { $sum: 1 },
      mean_top_prob:     { $avg: "$scores.top_probability" },
      mean_entropy:      { $avg: "$scores.posterior_entropy" },
      max_divergence:    { $max: "$scores.model_divergence" } } },
  { $project: {
      model_id: 1, holdout_accuracy: 1, tracks_scored: 1, max_divergence: 1,
      mean_top_prob: { $round: ["$mean_top_prob", 4] },
      mean_entropy:  { $round: ["$mean_entropy", 4] } } },
  { $sort: { holdout_accuracy: -1, _id: 1 } }
]);

// [A2] UC-11, UC-05 · requirements (a) $unwind, (c) $group with $push
// Genre shelves for the browse page. Under the production model (beardown_rrm),
// group recordings by their top genre and push each recording onto its genre's
// shelf with the confidence of that placement, so the shelf can list its most
// clearly placed recordings first.
db.tracks.aggregate([
  { $unwind: "$scores" },
  { $match: { "scores.model.version_label": "beardown_rrm" } },
  { $sort: { "scores.top_probability": -1 } },
  { $group: {
      _id: "$scores.top_genre.name",
      recordings: { $push: { track_id: "$_id", title: "$title", top_probability: "$scores.top_probability" } },
      shelf_size: { $sum: 1 } } },
  { $sort: { shelf_size: -1, _id: 1 } }
]);

// [A3] UC-11, UC-12 · requirement (d) $project with $filter on an array
// Genre "fingerprint" chips on each recording's page. A recording between genres
// is described by every genre that holds at least 0.10 of its probability under
// the production model, not only by its top genre. $filter keeps those genres
// from the ten-element probability array; $map turns them into chip labels,
// strongest genre first.
db.tracks.aggregate([
  { $unwind: "$scores" },
  { $match: { "scores.model.version_label": "beardown_rrm" } },
  { $project: {
      _id: 0,
      track_id: "$_id",
      title: 1,
      posterior_entropy: "$scores.posterior_entropy",
      chips: { $sortArray: {
        input: { $map: {
          input: { $filter: { input: "$scores.probabilities", as: "p",
                              cond: { $gte: ["$$p.probability", NumberDecimal("0.10")] } } },
          as: "p",
          in: { genre: "$$p.genre.name", probability: "$$p.probability" } } },
        sortBy: { probability: -1 } } } } },
  { $sort: { posterior_entropy: -1 } }
]);

// [A4] UC-03, UC-11 · requirement (e) $project that reshapes the output document
// Artist-facing track card in the artist analytics product. Reshape each scored
// recording into the card the front end renders: who and what, running time in
// minutes, release month, how many model versions have placed it, and the
// production model's verdict lifted out of the scores array into one flat field
// (null when beardown_rrm has not scored the recording yet).
db.tracks.aggregate([
  { $match: { ingest_status: "scored" } },
  { $project: {
      _id: 0,
      card: {
        artist:   "$artist.stage_name",
        track:    "$title",
        minutes:  { $round: [{ $divide: ["$duration", 60] }, 2] },
        released: { $dateToString: { format: "%Y-%m", date: "$release_date" } } },
      models_scored: { $size: "$scores" },
      production_verdict: { $ifNull: [ { $first: { $map: {
        input: { $filter: { input: "$scores", as: "s", cond: { $eq: ["$$s.model.version_label", "beardown_rrm"] } } },
        as: "s",
        in: { genre: "$$s.top_genre.name", confidence: "$$s.top_probability" } } } }, null ] } } },
  { $sort: { "card.artist": 1, "card.track": 1 } }
]);

// [A5] UC-08, UC-11 · requirements (a) $unwind, (b) $group with accumulators
// Human review queue. When model versions disagree about a recording's top
// genre, an editor listens before it is placed on a shelf. Group the scores of
// each recording, collect the distinct top genres, keep the largest divergence,
// and keep only recordings with more than one top genre.
db.tracks.aggregate([
  { $unwind: "$scores" },
  { $group: {
      _id: "$_id",
      title:          { $first: "$title" },
      top_genres:     { $addToSet: "$scores.top_genre.name" },
      models:         { $push: "$scores.model.version_label" },
      max_divergence: { $max: "$scores.model_divergence" } } },
  { $match: { $expr: { $gt: [{ $size: "$top_genres" }, 1] } } },
  { $sort: { max_divergence: -1 } }
]);

// [A6] UC-11, UC-01 · requirements (a) $unwind, (b) $group, (e) reshaping $project
// Artists whose catalogue sits most between genres: the artists CROSSFADE is
// built for, and the ones to feature in artist outreach. Average the posterior
// entropy over all of an artist's scores, then reshape into an outreach row with
// the artist's identity, payout status and catalogue.
db.tracks.aggregate([
  { $unwind: "$scores" },
  { $group: {
      _id: "$artist.artist_id",
      stage_name:   { $first: "$artist.stage_name" },
      verified:     { $first: "$artist.verified" },
      payout_rate:  { $first: "$artist.payout_rate" },
      mean_entropy: { $avg: "$scores.posterior_entropy" },
      scores:       { $sum: 1 },
      titles:       { $addToSet: "$title" } } },
  { $project: {
      _id: 0,
      artist: { artist_id: "$_id", stage_name: "$stage_name" },
      payout: { verified: "$verified", rate_per_stream: "$payout_rate" },
      between_genres: { mean_entropy: { $round: ["$mean_entropy", 4] }, scores: "$scores" },
      catalogue: { $sortArray: { input: "$titles", sortBy: 1 } } } },
  { $sort: { "between_genres.mean_entropy": -1 } }
]);
