// =============================================================================
// CROSSFADE · INFO 579 Project 3 · Task 4: aggregate_pipelines.js
// info579_group_1 (Herling, Nathan; Pabari, Nidhi Nilesh)
//
// One pipeline per use case. The use cases are defined in project3/data/p3_use_cases.json
// (site: Project 3 > Use cases). Each command's comment gives its tag, the Project 1 use
// cases it adapts (UC-##), the brief requirements it covers, its Project 3 use case, the
// business need, its input, and the result expected on the Project 1 sample data.
//
//   [All tags for aggregate_pipelines.js - are coded as A]
//
//   tag  use case   title  [brief requirements: 1 = find, 2 = pipelines]
//   A1   P3-UC-08  Weight each model version by its measured accuracy  [2(a) 2(b) 2(e)]
//   A2   P3-UC-09  Show genre chips on each recording's page  [2(a) 2(d) 2(e)]
//   A3   P3-UC-10  Build the artist-facing track card  [2(d) 2(e)]
//   A4   P3-UC-11  Suggest station blends the catalogue can already fill  [2(a) 2(b) 2(e)]
//   A5   P3-UC-12  Count recordings at each stage of the upload pipeline  [2(b) 2(c) 2(e)]
//   A6   P3-UC-13  Check payout readiness by country before a royalty run  [2(b) 2(e)]
//   A7   P3-UC-14  Measure how strongly model versions disagree  [2(a) 2(b)]
//
// [** ALERT ** (Feature not a Bug) ** ALERT **]
//
// The section at the end runs two examples designed to fail (approved by the INFO 579
// instructor, explicitly labelled). Each runs inside designedToFail(), which catches the
// error and prints a three-line block headed "** [failure test - designed to fail] **"
// with the error code and status; the graded commands above are not affected:
//   EA1  P3-UC-17  Model-version report without a grouping key  [designed to fail]
//   EA2  P3-UC-18  Scoring cost per model run, including unscored uploads  [designed to fail]
//
// Run in mongosh:   mongosh --file aggregate_pipelines.js
// =============================================================================

// -----------------------------------------------------------------------------
// STARTER KIT for Nidhi (built by project3/scripts/build_nidhi_kit.py).
// The query code has been taken out. Under each command's comment there is one
// STUB line. Replace each STUB with your own db.tracks.aggregate([...]) for that use case.
// Keep every comment line exactly as it is: the tests read them.
// Run the tests against this file (repo root):
//   py -m pytest project3/tests/test_use_cases.py project3/tests/test_queries.py --aggs=<path to this file>
// -----------------------------------------------------------------------------

db = db.getSiblingDB("crossfade");

// [A1] UC-08 · requirements (a) $unwind, (b) $group with accumulators, (e) reshaping $project
// Use case P3-UC-08: Weight each model version by its measured accuracy.
// Model-version report. Several BEARDOWN versions are in service at once and
// their outputs are weighted by holdout accuracy. For each version: how many
// recordings it has scored, how confident it is on average (top probability),
// how often it leaves a recording between genres (mean posterior entropy), and
// its holdout accuracy, so the team can see whether accuracy and confidence agree.
// Input: None.
// Expected: 4 rows; _id in result order: beardown_3sec, beardown_rrm, beardown,
//           beardown_rrm_cfg12.
// TODO (Nidhi): write A1 here, then delete the STUB line.
db.tracks.aggregate([ { $match: { _todo: "A1" } }, { $project: { _id: 1 } } ]);   // STUB: matches no document

// [A2] UC-11, UC-12 · requirements (a) $unwind, (d) $project with $filter on an array, (e) reshaping $project
// Use case P3-UC-09: Show genre chips on each recording's page.
// Genre "fingerprint" chips on each recording's page. A recording between genres
// is described by every genre that holds at least 0.10 of its probability under
// the production model, not only by its top genre. $filter keeps those genres
// from the ten-element probability array; $map turns them into chip labels,
// strongest genre first.
// Equal entropies are listed by track id, so the order never changes between runs.
// Input: Model beardown_rrm, chip threshold 0.10.
// Expected: 10 rows; track_id in result order: 4826, 4825, 4827, 4820, 4823, 4829, 4817, 4818,
//           4822, 4824.
// TODO (Nidhi): write A2 here, then delete the STUB line.
db.tracks.aggregate([ { $match: { _todo: "A2" } }, { $project: { _id: 1 } } ]);   // STUB: matches no document

// [A3] UC-03, UC-11 · requirements (d) $project with $filter on an array, (e) $project that reshapes the output document
// Use case P3-UC-10: Build the artist-facing track card.
// Artist-facing track card in the artist analytics product. Reshape each scored
// recording into the card the front end renders: who and what, running time in
// minutes, release month, how many model versions have placed it, and the
// production model's verdict lifted out of the scores array into one flat field
// (null when beardown_rrm has not scored the recording yet).
// Input: None (all scored recordings).
// Expected: 13 rows; card.track in result order: Afterimage Club, Stahlwerk, Cathedral Static,
//           Hymn for a Server Room, Glass Meridian, Second Weather, Marigold Dub, Plaza at
//           Noon, Tapeworm Blues, Dust on the Dial, Harbour Lights Waltz, Copper Lanterns, Low
//           Tide Signal.
// TODO (Nidhi): write A3 here, then delete the STUB line.
db.tracks.aggregate([ { $match: { _todo: "A3" } }, { $project: { _id: 1 } } ]);   // STUB: matches no document

// [A4] UC-10, UC-12, UC-11 · requirements (a) $unwind, (b) $group with accumulators, (e) reshaping $project
// Use case P3-UC-11: Suggest station blends the catalogue can already fill.
// Station blend suggestions. Listeners compose stations from genre blends; the
// catalogue team suggests ready-made blends the catalogue can already fill. For
// every model's score, take the recording's two strongest genres as a pair; group
// by pair, counting the distinct recordings in it and how many model scores put
// them there. A pair with several recordings that the models agree on is a station
// the catalogue can sustain today.
// Input: None (every model's scores).
// Expected: 12 rows; blend in result order: disco + pop, hiphop + jazz, blues + jazz, blues +
//           rock, classical + jazz, classical + metal, classical + pop, country + rock, disco +
//           reggae, hiphop + reggae, metal + rock, blues + country.
// TODO (Nidhi): write A4 here, then delete the STUB line.
db.tracks.aggregate([ { $match: { _todo: "A4" } }, { $project: { _id: 1 } } ]);   // STUB: matches no document

// [A5] UC-04 · requirements (b) $group with accumulators, (c) $group with $push, (e) reshaping $project
// Use case P3-UC-12: Count recordings at each stage of the upload pipeline.
// Upload pipeline dashboard. The ingest team's question from Project 1: how many
// recordings sit at each stage of the upload pipeline? One row per stage with
// the count, the titles in release order and the artists involved, so a stuck
// stage and whose uploads are stuck in it show at a glance.
// Input: None.
// Expected: 3 rows; stage in result order: scored, awaiting scoring, rejected.
// TODO (Nidhi): write A5 here, then delete the STUB line.
db.tracks.aggregate([ { $match: { _todo: "A5" } }, { $project: { _id: 1 } } ]);   // STUB: matches no document

// [A6] UC-02, UC-01 · requirements (b) $group with accumulators, (e) reshaping $project
// Use case P3-UC-13: Check payout readiness by country before a royalty run.
// Payout readiness by country, before a royalty run. Payments are routed by the
// artist's country and only verified artists are paid. For each country, count
// the recordings whose plays can be paid now and those whose payouts are held
// (unverified artist); recordings whose artist has no country on file cannot be
// routed at all and are grouped under "(none)". Countries with held money first.
// Input: None.
// Expected: 7 rows; country in result order: (none), AU, CA, DE, GB, MX, US.
// TODO (Nidhi): write A6 here, then delete the STUB line.
db.tracks.aggregate([ { $match: { _todo: "A6" } }, { $project: { _id: 1 } } ]);   // STUB: matches no document

// [A7] UC-08, UC-11 · requirements (a) $unwind, (b) $group with accumulators
// Use case P3-UC-14: Measure how strongly model versions disagree.
// How strongly do model versions disagree? Before setting the threshold for the
// human review queue, the data team needs the spread of disagreement: take
// each recording's largest model divergence, then bucket recordings by it. A
// threshold should cut the long tail, not the bulk of the catalogue. Titles are
// listed from least to most divergent within each bucket.
// Input: Bucket edges 0, 0.02, 0.04, 0.06, 1.
// Expected: 4 rows; _id in result order: 0, 0.02, 0.04, 0.06.
// TODO (Nidhi): write A7 here, then delete the STUB line.
db.tracks.aggregate([ { $match: { _todo: "A7" } }, { $project: { _id: 1 } } ]);   // STUB: matches no document

// [** ALERT ** (Feature not a Bug) ** ALERT **]

// =============================================================================
// --------------------------- HELPER FUNCTION ---------------------------------  
// DESIGNED TO FAIL: two pipelines kept for teaching, approved by the INFO 579 instructor.
// These are NOT graded commands. They run on purpose: each one is wrapped in
// designedToFail(), which runs it, catches the error MongoDB raises, and prints
//   ** [failure test - designed to fail] **
//   (error code)===><tag> (<use case>): error <code> <codeName>
//   (error status)==>(as expected): <MongoDB's error message>
// If one ever runs WITHOUT an error, or raises a different code, the status says UNEXPECTED.
// The script carries on either way, so the graded commands above are never affected.
// =============================================================================
function designedToFail(tag, useCase, expectedCode, run) {
  const header = "** [failure test - designed to fail] **";
  let code, status;
  try {
    let r = run();
    if (r && typeof r.toArray === "function") r = r.toArray();   // a cursor only runs when it is read
    code   = `${tag} (${useCase}): no error`;
    status = `(UNEXPECTED, expected error ${expectedCode}): it ran without an error`;
  } catch (e) {
    const verdict = e.code === expectedCode ? "as expected" : `UNEXPECTED, expected error ${expectedCode}`;
    code   = `${tag} (${useCase}): error ${e.code} ${e.codeName || ""}`.trimEnd();
    status = `(${verdict}): ${e.message}`;
  }
  print(header);
  print(`(error code)===>${code}`);
  print(`(error status)==>${status}`);
}

// [EA1] UC-08 · DESIGNED TO FAIL (error 15955): $group without _id
// Use case P3-UC-17: Model-version report without a grouping key.
// Expected: Error 15955: a group specification must include an _id.
// Fix: Use _id: null for one overall total, or a field path such as
//      "$scores.model.version_label" for one row per version (as A1 does).
designedToFail("EA1", "P3-UC-17", 15955, () =>
  db.tracks.aggregate([
    { $unwind: "$scores" },
    { $group: { tracks_scored: { $sum: 1 },
                mean_entropy: { $avg: "$scores.posterior_entropy" } } }
  ])
);

// [EA2] UC-04 · DESIGNED TO FAIL (error 2, BadValue): $divide by an empty scores array
// Use case P3-UC-18: Scoring cost per model run, including unscored uploads.
// Expected: Error 2 (BadValue): can't $divide by zero (triggered by the data: 4830 has an empty
//           scores array).
// Fix: Match ingest_status "scored" first, or guard the divisor with $cond, so empty score
//      arrays never reach $divide.
designedToFail("EA2", "P3-UC-18", 2, () =>
  db.tracks.aggregate([
    { $match: { ingest_status: { $ne: "rejected" } } },
    { $project: { title: 1,
                  seconds_per_score: { $divide: ["$duration", { $size: "$scores" }] } } },
    { $sort: { seconds_per_score: -1 } }
  ])
);
