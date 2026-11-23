// capture.js - mongosh shim used by the Project 3 tests.
// Wraps Collection.find and Collection.aggregate, runs the script named in CAPTURE_IN with load(),
// and writes every call (filter, projection or pipeline, and the full result) to CAPTURE_OUT as
// canonical Extended JSON, so Python sees the exact BSON types.
//   CAPTURE_IN=find_queries.js CAPTURE_OUT=out.json mongosh --quiet --norc <uri> capture.js
const fs = require('fs');
const calls = [];
const proto = db.getSiblingDB('crossfade').getCollection('tracks').constructor.prototype;
const realFind = proto.find, realAgg = proto.aggregate;
proto.find = function (filter, projection, options) {
  const rows = realFind.call(this, filter, projection, options).toArray();
  calls.push({ op: 'find', collection: this.getName(), filter: filter ?? {}, projection: projection ?? null, result: rows });
  return rows;
};
proto.aggregate = function (pipeline, options) {
  const rows = realAgg.call(this, pipeline, options).toArray();
  calls.push({ op: 'aggregate', collection: this.getName(), pipeline: pipeline, result: rows });
  return rows;
};
let error = null;
try { load(process.env.CAPTURE_IN); } catch (e) { error = String(e && e.message || e); }
fs.writeFileSync(process.env.CAPTURE_OUT, EJSON.stringify({ calls, error }, { relaxed: false }));
print(`[capture] ${calls.length} call(s) recorded${error ? ' - ERROR: ' + error : ''}`);
