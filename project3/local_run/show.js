// =============================================================================
// CROSSFADE | INFO 579 Project 3 | show.js  (not graded; a viewing aid)
// Runs one query file and prints what every find / aggregate in it returns.
// mongosh --file runs the commands but prints nothing for them; this shim wraps
// find() and aggregate() for this one run only (no file is changed), so each
// command prints a header and its documents, numbered in file order (F1..F7 /
// A1..A7). The designed-to-fail examples still print their own three-line blocks;
// they throw before printing results, so they take no number.
//
//   $env:SHOW_FILE = (Resolve-Path .\sub\find_queries.js).Path
//   mongosh --quiet --norc show.js
//   (or: powershell -ExecutionPolicy Bypass -File .\run_local.ps1 -Show)
// =============================================================================
const file = process.env.SHOW_FILE;
if (!file) { print("show.js: set SHOW_FILE to the path of find_queries.js or aggregate_pipelines.js"); quit(2); }
const tag = /aggregate/i.test(file) ? "A" : "F";
const proto = db.getSiblingDB("crossfade").getCollection("tracks").constructor.prototype;
const realFind = proto.find, realAgg = proto.aggregate;
let n = 0;
proto.find = function (q, p, o) {
  const r = realFind.call(this, q, p, o).toArray();
  print(`\n=== ${tag}${++n}: find -> ${r.length} document(s) ===`);
  printjson(r);
  return r;
};
proto.aggregate = function (pl, o) {
  const r = realAgg.call(this, pl, o).toArray();
  print(`\n=== ${tag}${++n}: aggregate -> ${r.length} row(s) ===`);
  printjson(r);
  return r;
};
print(`show.js: ${file}`);
load(file);
print(`\nshow.js: ${n} command(s) printed`);
