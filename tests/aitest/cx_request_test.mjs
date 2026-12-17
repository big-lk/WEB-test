import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
const app = fs.readFileSync(new URL('../../public/aitest/app.js', import.meta.url), 'utf8');
const source = (app.match(/function cxRequestOptions\([^]*?\n\}/)?.[0] || '') + '\n' + (app.match(/function cxStrength\([^]*?\n\}/)?.[0] || '');
assert.ok(source, 'actual request helper must exist');
const context = { URLSearchParams, QUERY: new URLSearchParams('arc6Variant=cx'), PROTOCOL: '', AB_PROTOCOL: false };   // 12/16 以降の app.js は PROTOCOL/AB_PROTOCOL を参照する（ここは AB でない経路）
vm.createContext(context); vm.runInContext(source, context);
const call = (id, query) => JSON.parse(JSON.stringify(context.cxRequestOptions(id, new URLSearchParams(query))));
for (const id of ['TEST-cx', 'PREVIEW-cx', 'SIMTEST-cx']) {
  const options = call(id, 'arc6Variant=cx');
  assert.equal(options.arc6, 'takeover');
  assert.equal(options.arc6Variant, 'cx');
  assert.equal(options.t3Pick, 'takeover');
  assert.equal(options.adaptive, 'off');
  assert.equal(options.cardCheck, 'off');
  assert.equal(options.cxIso, 'on');   // 12/6 20:33 既定
}
assert.equal(call('TEST-cx', 'arc6Variant=cx&iso=0').cxIso, 'off');
for (const [id, query] of [['P001','arc6Variant=cx'], ['TEST-cx',''], ['TEST-cx','arc6Variant=mix'],['TEST-cx','arc6Variant=other']]) {
  assert.deepEqual(call(id, query), {});
}
assert.ok(app.includes('...cxRequestOptions(session.sessionId),'), 'helper must be used by the request sender');
console.log('PASS: cx preview request routing; formal/default/mix unchanged; sender integrated.');

const promptSource = app.match(/function cxTurnPrompt\([^]*?\n\}/)?.[0];
assert.ok(promptSource);
vm.runInContext(promptSource, context);
const prompt = (id, t, q='arc6Variant=cx') => context.cxTurnPrompt(id, t, new URLSearchParams(q));
assert.equal(prompt('TEST-x', 1), null);
assert.match(prompt('TEST-x', 2).guide, /案Aと案B/);
assert.match(prompt('TEST-x', 3).guide, /食事中や食後/);
for (const t of [5,6]) {
  assert.match(prompt('TEST-x',t).guide, /続けたいことや変えたいこと/);
  assert.doesNotMatch(prompt('TEST-x',t).guide, /自分で決め|任せ|AIが勝手/);
}
for (const id of ['P001','TEST-x']) assert.equal(prompt(id,2,id==='P001'?'arc6Variant=cx':'arc6Variant=mix'),null);
assert.ok(app.includes(': cxPrompt ? cxPrompt.guide : cueGuide('));
assert.ok(app.includes(': cxPrompt ? cxPrompt.placeholder : compact ?'));
console.log('PASS: cx-only six-turn guides and placeholders match conversation; no R/L examples.');

assert.ok(app.includes('kind === "ai" && turn === 6 && cxRequestOptions(session.sessionId).arc6Variant'));
const css=fs.readFileSync(new URL('../../public/aitest/styles.css',import.meta.url),'utf8');
assert.match(css,/\.message-bubble\.cx-final-summary\s*\{\s*white-space:\s*pre-wrap/);
console.log('PASS: only cx final summary preserves its section and bullet line breaks.');
