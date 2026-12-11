// =============================================================================
// CROSSFADE · INFO 579 Project 3 · Task 3: find_queries.js
// info579_group_1 (Herling, Nathan; Pabari, Nidhi Nilesh)
//
// One find query per use case. The use cases are defined in project3/data/p3_use_cases.json
// (site: Project 3 > Use cases). Each command's comment gives its tag, the Project 1 use
// cases it adapts (UC-##), the brief requirements it covers, its Project 3 use case, the
// business need, its input, and the result expected on the Project 1 sample data.
//
//   [All tags for find_queries.js - are coded as F]
//
//   tag  use case   title  [brief requirements: 1 = find, 2 = pipelines]
//   F1   P3-UC-01  Search the catalogue by title or artist  [1(a) 1(c)]
//   F2   P3-UC-02  Fill a station that matches its blend and window  [1(b) 1(c) 1(d)]
//   F3   P3-UC-03  Route a royalty run to the processor's countries  [1(c)]
//   F4   P3-UC-04  Pick the home page's featured shelf  [1(c) 1(e)]
//   F5   P3-UC-05  Re-score after a model redeployment  [1(b) 1(c) 1(d)]
//   F6   P3-UC-06  Show artists their own catalogue, whatever its stage  [1(c)]
//   F7   P3-UC-07  Queue recordings the production model has never scored  [1(b) 1(c)]
//
//
// [** ALERT ** (Feature not a Bug) ** ALERT **]
//
//
// The section at the end runs two examples designed to fail (approved by the INFO 579
// instructor, explicitly labelled). Each runs inside designedToFail(), which catches the
// error and prints a three-line block headed "** [failure test - designed to fail] **"
// with the error code and status; the graded commands above are not affected:
//   EF1  P3-UC-15  Catalogue search with raw user input  [designed to fail]
//   EF2  P3-UC-16  Show a recording's matching score without matching on the array  [designed to fail]
//
// Run in mongosh:   mongosh --file find_queries.js
// =============================================================================

// -----------------------------------------------------------------------------
// STARTER KIT for Nidhi (built by project3/scripts/build_nidhi_kit.py).
// The query code has been taken out. Under each command's comment there is one
// STUB line. Replace each STUB with your own db.tracks.find(filter, projection) for that use case.
// Keep every comment line exactly as it is: the tests read them.
// Run the tests against this file (repo root):
//   py -m pytest project3/tests/test_use_cases.py project3/tests/test_queries.py --finds <path to this file>
// -----------------------------------------------------------------------------

db = db.getSiblingDB("crossfade");

// [F1] UC-03 · requirements (a) $regex, (c) embedded document
// Use case P3-UC-01: Search the catalogue by title or artist.
// Catalogue search box. A listener types "static"; the search must match a
// recording title or an artist's stage name, case-insensitively and anywhere in
// the text, so new uploads by lesser-known artists surface as readily as hits.
// The stage name is embedded in each track, so one query searches both.
// Input: Search text "static".
// Expected: 3 documents, _id 4817, 4818, 4821.
// TODO (Nidhi): write F1 here, then delete the STUB line.
db.tracks.find({ _todo: "F1" }, { _id: 1 });   // STUB: matches no document

// [F2] UC-10, UC-12 · requirements (b) $elemMatch, (c) embedded document, (d) positional $
// Use case P3-UC-02: Fill a station that matches its blend and window.
// Station candidates. A station runs on the production model (beardown_rrm) and
// wants recordings that sit genuinely between genres: posterior entropy of at
// least 0.6 under THAT model. $elemMatch makes both conditions hold on the same
// score (not one score for the model and another for the entropy), and the
// positional $ returns only that matching score instead of every model's score.
// Input: Model beardown_rrm, posterior entropy >= 0.6.
// Expected: 2 documents, _id 4825, 4826.
// TODO (Nidhi): write F2 here, then delete the STUB line.
db.tracks.find({ _todo: "F2" }, { _id: 1 });   // STUB: matches no document

// [F3] UC-02, UC-01 · requirement (c) query on embedded documents
// Use case P3-UC-03: Route a royalty run to the processor's countries.
// Payout run for the European payment processor. Royalties are routed by the
// artist's country and only verified artists are paid, so the run filters on
// two fields of the embedded artist document and returns what the payout file
// needs: stage name, country and per-stream rate for each recording.
// Input: Countries GB and DE, verified = true.
// Expected: 4 documents, _id 4819, 4820, 4827, 4828.
// TODO (Nidhi): write F3 here, then delete the STUB line.
db.tracks.find({ _todo: "F3" }, { _id: 1 });   // STUB: matches no document

// [F4] UC-03, UC-04, UC-02 · requirements (c) embedded document, (e) $nor
// Use case P3-UC-04: Pick the home page's featured shelf.
// Featured-uploads shelf on the home page. A recording may be featured only if
// NONE of the following holds: moderation rejected it, it is still waiting to be
// scored (no genre placement to show), or its artist is unverified (cannot yet
// be paid for the plays the shelf would bring).
// Input: None.
// Expected: 10 documents, _id 4817, 4818, 4819, 4820, 4821, 4822, 4825, 4826, 4827, 4828.
// TODO (Nidhi): write F4 here, then delete the STUB line.
db.tracks.find({ _todo: "F4" }, { _id: 1 });   // STUB: matches no document

// [F5] UC-09, UC-08 · requirements (b) $elemMatch, (c) embedded document, (d) positional $
// Use case P3-UC-05: Re-score after a model redeployment.
// Re-score list for a model redeployment. Scores produced before a model
// version's redeployment date must be recomputed with the new build. The ops
// console passes the model and its redeployment date as parameters; here the
// production model beardown_rrm is redeployed on 2026-04-01. $elemMatch keeps
// model and date on the same score, and $ returns only the score to recompute.
// Input: Model beardown_rrm, redeployed 2026-04-01.
// Expected: 4 documents, _id 4820, 4822, 4823, 4824.
// TODO (Nidhi): write F5 here, then delete the STUB line.
db.tracks.find({ _todo: "F5" }, { _id: 1 });   // STUB: matches no document

// [F6] UC-03, UC-04 · requirement (c) query on embedded documents
// Use case P3-UC-06: Show artists their own catalogue, whatever its stage.
// Artist's own catalogue page in the artist product. An artist sees every upload
// they have made, whatever its stage: scored, still waiting for the models, or
// rejected by moderation, so they know what listeners can hear and what needs
// attention. Filters on the embedded artist id (served by ix_artist_id); here
// Saltmarsh Tapes (artist 1048) opens the page.
// Input: Artist 1048 (Saltmarsh Tapes).
// Expected: 3 documents, _id 4829, 4830, 4831.
// TODO (Nidhi): write F6 here, then delete the STUB line.
db.tracks.find({ _todo: "F6" }, { _id: 1 });   // STUB: matches no document

// [F7] UC-09, UC-04 · requirements (b) $elemMatch, (c) embedded document
// Use case P3-UC-07: Queue recordings the production model has never scored.
// Production-model coverage gap. Stations default to the production model
// (beardown_rrm), so a streamable recording that this model has never scored
// cannot be placed on most stations. List scored recordings with NO score from
// beardown_rrm ($not around $elemMatch), with the versions that did score them,
// so the ingest service queues them for the production model.
// Input: Model beardown_rrm.
// Expected: 3 documents, _id 4819, 4821, 4828.
// TODO (Nidhi): write F7 here, then delete the STUB line.
db.tracks.find({ _todo: "F7" }, { _id: 1 });   // STUB: matches no document

// [** ALERT ** (Feature not a Bug) ** ALERT **]

// =============================================================================
// --------------------------- HELPER FUNCTION --------------------------------- 
// DESIGNED TO FAIL: two find queries kept for teaching, approved by the INFO 579 instructor.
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

// ------------------- DESIGNED TO THROW ERROR --------------------
// [EF1] UC-03 · DESIGNED TO FAIL (error 51091): raw user input in $regex
// Use case P3-UC-15: Catalogue search with raw user input.
// Expected: Error 51091: Regular expression is invalid: missing closing parenthesis.
// Fix: Escape user text before building a $regex (or search a text index), so input such as ( [
//      * + ? is matched literally.
designedToFail("EF1", "P3-UC-15", 51091, () =>
  db.tracks.find(
    { $or: [ { title: { $regex: "(static", $options: "i" } },
             { "artist.stage_name": { $regex: "(static", $options: "i" } } ] },
    { title: 1, "artist.stage_name": 1 }
  )
);

// ------------------- DESIGNED TO THROW ERROR --------------------
// [EF2] UC-09 · DESIGNED TO FAIL (error 51246): positional $ with no array condition
// Use case P3-UC-16: Show a recording's matching score without matching on the array.
// Expected: Error 51246: positional operator '.$' couldn't find a matching element in the
//           array.
// Fix: Positional $ needs a condition on the same array in the filter, as F2 and F5 have.
designedToFail("EF2", "P3-UC-16", 51246, () =>
  db.tracks.find(
    { title: "Copper Lanterns" },
    { title: 1, "scores.$": 1 }
  )
);
