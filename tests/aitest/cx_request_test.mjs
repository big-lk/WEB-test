import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
const app = fs.readFileSync(new URL('../../public/aitest/app.js', import.meta.url), 'utf8');
const source = app.match(/function cxRequestOptions\([^]*?\n\}/)?.[0];
assert.ok(source, 'actual request helper must exist');
const context = { URLSearchParams, QUERY: new URLSearchParams('arc6Variant=cx') };
vm.createContext(context); vm.runInContext(source, context);
const call = (id, query) => JSON.parse(JSON.stringify(context.cxRequestOptions(id, new URLSearchParams(query))));
for (const id of ['TEST-cx', 'PREVIEW-cx', 'SIMTEST-cx']) {
  const options = call(id, 'arc6Variant=cx');
  assert.equal(options.arc6, 'takeover');
  assert.equal(options.arc6Variant, 'cx');
  assert.equal(options.t3Pick, 'takeover');
  assert.equal(options.adaptive, 'off');
  assert.equal(options.cardCheck, 'off');
}
for (const [id, query] of [['P001','arc6Variant=cx'], ['TEST-cx',''], ['TEST-cx','arc6Variant=mix'],['TEST-cx','arc6Variant=other']]) {
  assert.deepEqual(call(id, query), {});
}
assert.ok(app.includes('...cxRequestOptions(session.sessionId),'), 'helper must be used by the request sender');
console.log('PASS: cx preview request routing; formal/default/mix unchanged; sender integrated.');
