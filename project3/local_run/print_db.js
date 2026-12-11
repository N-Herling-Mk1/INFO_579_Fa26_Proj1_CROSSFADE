// =============================================================================
// CROSSFADE | INFO 579 Project 3 | print_db.js  (not graded; a viewing aid)
// Prints the database as collection_creation.js left it: the collection's
// validator settings, its indexes, then every document in _id order, each under
// a header line. Read-only: nothing is written.
//
//   mongosh --quiet --norc print_db.js                         every document in full
//   $env:PRINT_DB_SUMMARY = "1"; mongosh --quiet --norc print_db.js    header lines only
//   (or: powershell -ExecutionPolicy Bypass -File .\run_local.ps1 -PrintDb)
// =============================================================================
const d = db.getSiblingDB("crossfade");
const c = d.tracks;
const summary = (process.env.PRINT_DB_SUMMARY || "") === "1";
const n = c.countDocuments();
print(`database crossfade | collection tracks | ${n} document(s)${summary ? " | summary only" : ""}`);
if (n === 0) { print("print_db.js: the collection is empty; run collection_creation.js first"); quit(1); }

const info = d.getCollectionInfos({ name: "tracks" })[0] || {};
const opts = info.options || {};
const schema = (opts.validator || {}).$jsonSchema;
print("\n--- validator ---");
print(`validationLevel: ${opts.validationLevel || "(default)"} | validationAction: ${opts.validationAction || "(default)"}`);
print(`required top-level fields: ${schema && schema.required ? schema.required.join(", ") : "(none)"}`);

print("\n--- indexes ---");
c.getIndexes().forEach(ix => print(`${ix.name.padEnd(24)} ${JSON.stringify(ix.key)}${ix.unique ? "  unique" : ""}`));

let i = 0, scores = 0, probs = 0;
c.find().sort({ _id: 1 }).forEach(doc => {
  i++;
  const s = (doc.scores || []).length;
  const p = (doc.scores || []).reduce((a, x) => a + (x.probabilities || []).length, 0);
  scores += s; probs += p;
  print(`\n=== tracks ${i}/${n}: _id ${doc._id} | '${doc.title}' | ${doc.artist ? doc.artist.stage_name : "?"} | ${doc.ingest_status} | ${s} score(s), ${p} probabilities ===`);
  if (!summary) printjson(doc);
});
print(`\nprint_db.js: ${i} document(s), ${scores} embedded scores, ${probs} embedded probabilities`);
