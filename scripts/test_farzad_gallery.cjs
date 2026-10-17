// Exercise the actual static gallery script without installing browser packages.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const path = require('node:path');
const project = fs.realpathSync(path.resolve(__dirname, '..'));
assert.equal(fs.realpathSync(process.cwd()), project);
const target = fs.realpathSync(path.resolve(process.argv[2]));
const relativeTarget = path.relative(project, target);
assert.ok(relativeTarget && !relativeTarget.startsWith('..') && !path.isAbsolute(relativeTarget));
const page = fs.readFileSync(target, 'utf8');
const script = page.match(/<script>([\s\S]*?)<\/script>/)[1];
const store = new Map();
let exported, downloads = 0;
function load() {
  const rows = Array.from({length: 20}, () => {
    const select = {value: 'pending_review'}, textarea = {value: ''};
    return {querySelector: key => key === 'select' ? select : textarea,
      addEventListener() {}};
  });
  const reviewer = {value: '', addEventListener() {}}, button = {}, message = {};
  const document = {
    querySelector: key => ({'#reviewer':reviewer,'#export':button,'#message':message})[key],
    querySelectorAll: () => rows,
    createElement: () => ({click() { downloads++; }})
  };
  vm.runInNewContext(script, {document, localStorage: {
    getItem: key => store.get(key), setItem: (key, value) => store.set(key, value)
  }, Blob: class {constructor(parts) { exported = JSON.parse(parts.join('')); }},
  URL: {createObjectURL: () => 'blob:offline-test', revokeObjectURL() {}},
  setTimeout: fn => fn()});
  return {rows, reviewer, button, message};
}
let ui = load();
assert.ok(ui.rows.every(r => r.querySelector('select').value === 'pending_review'));
ui.button.onclick();
assert.equal(downloads, 0, 'reviewer required');
ui.reviewer.value = 'test-reviewer';
ui.button.onclick();
assert.equal(exported.automatic_publication, false);
assert.ok(exported.decisions.every(d => d.review_status === 'pending_review'));
ui.rows[0].querySelector('select').value = 'needs_correction';
ui.rows[0].querySelector('textarea').value = 'Correct polygon edge';
ui.button.onclick();
assert.equal(exported.decisions[0].review_status, 'needs_correction');
assert.equal(exported.decisions[0].note, 'Correct polygon edge');
assert.ok(exported.decisions.slice(1).every(d => d.review_status === 'pending_review'));
ui = load();
assert.equal(ui.reviewer.value, 'test-reviewer');
assert.equal(ui.rows[0].querySelector('select').value, 'needs_correction');
console.log('Gallery script: pending defaults, reviewer gate, JSON export, correction note, persistence: passed (5 checks; simulated DOM).');
