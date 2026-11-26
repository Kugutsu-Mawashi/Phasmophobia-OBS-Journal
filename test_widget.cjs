// Behavioral tests of the delivered widget with its actual supplied markup.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const html = fs.readFileSync(path.join(__dirname, 'overlay/widget.html'), 'utf8');
const source = fs.readFileSync(path.join(__dirname, 'overlay/widget.js'), 'utf8');
function setup(scriptName, environment) {
  const elements = Array.from(html.matchAll(/<(?:div|li)\b([^>]*\bclass="(?:evidence|ghost)"[^>]*)>/g), match => {
    const attrs = match[1], dataset = {};
    for (const attr of attrs.matchAll(/data-([\w-]+)="([^"]*)"/g)) {
      const key = attr[1].replace(/-([a-z])/g, (_, c) => c.toUpperCase());
      dataset[key] = attr[2];
    }
    const collapsed = new Set();
    return {kind: /class="evidence"/.test(attrs) ? 'evidence' : 'ghost', dataset,
      classList: {toggle: (name, on) => on ? collapsed.add(name) : collapsed.delete(name), contains: n => collapsed.has(n)},
      setAttribute() {}};
  });
  const heading = {}, subtitle = {}, difficulty = {}, handlers = {};
  const document = {
    getElementById: id => id === 'difficulty-label' ? difficulty : null,
    querySelectorAll(selector) {
      const kind = selector.startsWith('.evidence') ? 'evidence' : 'ghost';
      const attr = selector.match(/\[data-([\w-]+)="([^"]*)"\]/);
      return elements.filter(e => e.kind === kind && (!attr || e.dataset[attr[1].replace(/-([a-z])/g, (_, c) => c.toUpperCase())] === attr[2]));
    },
    querySelector(selector) {
      if (selector === '.overlay-heading') return heading;
      if (selector === '.overlay-heading-subtitle') return subtitle;
      return this.querySelectorAll(selector)[0];
    }
  };
  const window = {location: {origin: 'https://streamelements.com'}, addEventListener: (n, fn) => handlers[n] = fn};
  const context = {window, document, AbortController, setTimeout: () => 1, clearTimeout() {},
    fetch: () => new Promise(() => {}), Date, console};
  Object.assign(context, environment || {});
  vm.createContext(context); vm.runInContext(scriptName ? fs.readFileSync(path.join(__dirname, 'overlay', scriptName), 'utf8') : source, context);
  const evidence = id => elements.find(e => e.kind === 'evidence' && e.dataset.evidence === id);
  const ghost = name => elements.find(e => e.kind === 'ghost' && e.dataset.ghost === name);
  const snapshot = (values = {}, session = 'contract1') => ({schema:1,available:true,session,
    evidence:Object.fromEntries(context.phasmoEvidence.map(id => [id, values[id] || 'default']))});
  return {context, api:window.overlayState, handlers, evidence, ghost, snapshot, subtitle, difficulty};
}
let count = 0;
function test(name, fn) { fn(setup()); count++; console.log('PASS ' + name); }
test('actual markup has seven evidence icons and three extras', ({context}) => {
  assert.equal(context.document.querySelectorAll('.evidence').length, 10);
  assert.equal(context.document.querySelectorAll('.ghost').length, 30);
});
test('found, rejected and clearing journal marks update icons and candidates', ({api,evidence,ghost,snapshot}) => {
  api.applyJournal(snapshot({'emf-5':'found'}));
  assert.equal(evidence('emf-5').dataset.state,'found');
  assert.equal(ghost('Spirit').classList.contains('is-collapsed'),false);
  assert.equal(ghost('Banshee').classList.contains('is-collapsed'),true);
  api.applyJournal(snapshot({'emf-5':'rejected'}));
  assert.equal(ghost('Spirit').classList.contains('is-collapsed'),true);
  api.applyJournal(snapshot());
  assert.equal(ghost('Spirit').classList.contains('is-collapsed'),false);
});
test('extra commands survive journal polling and reset on a new contract', ({api,evidence,snapshot}) => {
  api.applyJournal(snapshot()); api.handleChatMessage('!am');
  api.applyJournal(snapshot({'dots':'found'})); assert.equal(evidence('mist').dataset.state,'found');
  api.applyJournal(snapshot({},'contract2')); assert.equal(evidence('mist').dataset.state,'default');
});
test('journal owns evidence while connected and legacy commands work when disconnected', ({api,evidence,snapshot}) => {
  api.handleChatMessage('!e5'); assert.equal(evidence('emf-5').dataset.state,'found');
  api.applyJournal(snapshot()); api.handleChatMessage('!e5'); assert.equal(evidence('emf-5').dataset.state,'default');
  api.applyJournal({schema:1,available:false});
  api.handleChatMessage('!e5'); assert.equal(evidence('emf-5').dataset.state,'found');
});
test('!re resets extras without writing or clearing journal state permanently', ({api,evidence,snapshot}) => {
  const sample=snapshot({'writing':'found'}); api.applyJournal(sample);
  api.handleChatMessage('!am'); api.handleChatMessage('!re'); api.applyJournal(sample);
  assert.equal(evidence('writing').dataset.state,'found'); assert.equal(evidence('mist').dataset.state,'default');
});
test('lost contract clears stale evidence and extra icons', ({api,evidence,snapshot}) => {
  api.applyJournal(snapshot({'writing':'found'})); api.handleChatMessage('!am');
  api.applyJournal({schema:1,available:false});
  assert.equal(evidence('writing').dataset.state,'default'); assert.equal(evidence('mist').dataset.state,'default');
});
test('non-broadcaster chat cannot operate icons', ({handlers,evidence}) => {
  const send = data => handlers.onEventReceived({detail:{listener:'message',event:{data}}});
  send({text:'!am',badges:[]}); assert.equal(evidence('mist').dataset.state,'default');
  send({text:'!am',badges:[{type:'broadcaster'}]}); assert.equal(evidence('mist').dataset.state,'found');
});
test('partial response cannot overwrite current selections', ({api,evidence,snapshot}) => {
  api.applyJournal(snapshot({'writing':'found'}));
  assert.throws(() => api.applyJournal({schema:1,available:true,session:'contract2',evidence:{dots:'found'}}));
  assert.equal(evidence('writing').dataset.state,'found');
});
test('demo samples stay visibly labelled', ({api,snapshot,subtitle}) => {
  const sample=snapshot();sample.demo=true;api.applyJournal(sample);assert.match(subtitle.textContent,/DEMO/);
});
test('difficulty follows the active snapshot and clears outside contracts', ({api,snapshot,difficulty}) => {
  const sample=snapshot();sample.difficulty='Nightmare';api.applyJournal(sample);
  assert.equal(difficulty.textContent,'Nightmare');
  sample.difficulty='Custom 2';api.applyJournal(sample);
  assert.equal(difficulty.textContent,'Custom 2');
  api.applyJournal({schema:1,available:false});
  assert.equal(difficulty.textContent,'—');
});
console.log(count + ' widget behavior tests passed.');

module.exports = {setup};
