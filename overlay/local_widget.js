// Local OBS overlay v2.05.00: browser-independent HTTP updates.
// Paste this whole file into the StreamElements custom widget's JS tab.
// Journal marks are read from a companion running on the OBS computer.
// The original broadcaster-only chat listener remains available.
var phasmoEvidence = ['emf-5', 'uv-handprint', 'writing', 'freezing', 'dots', 'orbs', 'spirit-box'];
var twoStateCommands = ['!aw', '!am'];
var specialExclusions = {
  '!aw': {found: ['Banshee', 'Dayan']},
  '!as': {
    found: ['Aswang','Banshee','Demon','Goryo','Mare','Myling','Obake','Oni','Onryo','Phantom','Poltergeist','Shade','Spirit','Wraith','Yokai','Yurei'],
    rejected: ['Banshee','Demon','Goryo','Mare','Myling','Obake','Oni','Onryo','Phantom','Poltergeist','Shade','Spirit','Wraith','Yokai','Yurei']
  },
  '!am': {found: ['Oni']}
};
var journalSync = {connected: false, session: null, lastOK: 0, seenBridge: false, note: 'Connecting to journal bridge'};
var bridgeURL = 'http://127.0.0.1:8765/state';
function refreshGhosts() {
  var found = Array.from(document.querySelectorAll('.evidence[data-state="found"]'))
    .map(function(item) {return item.dataset.evidence;})
    .filter(function(id) {return phasmoEvidence.indexOf(id) !== -1;});
  var rejected = Array.from(document.querySelectorAll('.evidence[data-state="rejected"]'))
    .map(function(item) {return item.dataset.evidence;})
    .filter(function(id) {return phasmoEvidence.indexOf(id) !== -1;});
  document.querySelectorAll('.ghost').forEach(function(ghost) {
    var available = ghost.dataset.evidenceList.split(',');
    var excludedGhosts = Object.keys(specialExclusions).some(function(command) {
      var icon = document.querySelector('.evidence[data-command="' + command + '"]');
      var stateExclusions = icon && specialExclusions[command][icon.dataset.state];
      return stateExclusions && stateExclusions.indexOf(ghost.dataset.ghost) !== -1;
    });
    var matches = !excludedGhosts &&
      found.every(function(id) {return available.indexOf(id) !== -1;}) &&
      rejected.every(function(id) {return available.indexOf(id) === -1;});
    ghost.classList.toggle('is-collapsed', !matches);
    ghost.setAttribute('aria-hidden', String(!matches));
  });
}
function setNote(note) {
  journalSync.note = note;
  var heading = document.querySelector('.overlay-heading');
  if (heading) heading.title = note;
  var status = document.getElementById('bridge-status');
  if (status) status.textContent = note;
}
function resetOverlay() {
  document.querySelectorAll('.evidence').forEach(function(item) {item.dataset.state = 'default';});
  refreshGhosts();
}
function applyJournal(snapshot) {
  if (!snapshot || snapshot.schema !== 1 || typeof snapshot.available !== 'boolean')
    throw new Error('Invalid journal response');
  if (snapshot.available && (typeof snapshot.session !== 'string' || !snapshot.session ||
      !snapshot.evidence || phasmoEvidence.some(function(id) {
        return ['default','found','rejected'].indexOf(snapshot.evidence[id]) === -1;
      }))) throw new Error('Incomplete journal response');
  var difficultyLabel = document.getElementById('difficulty-label');
  if (difficultyLabel) difficultyLabel.textContent =
    (snapshot.available && typeof snapshot.difficulty === 'string' && snapshot.difficulty.length <= 64 ? snapshot.difficulty : '—');
  journalSync.seenBridge = true;
  journalSync.lastOK = Date.now();
  var subtitle = document.querySelector('.overlay-heading-subtitle');
  if (subtitle) subtitle.textContent = snapshot.demo ? 'GHOST INDEX · DEMO' : 'GHOST INDEX';
  if (!snapshot.available) {
    if (journalSync.connected) resetOverlay();
    journalSync.connected = false;
    setNote(snapshot.note || 'Waiting for journal');
    return;
  }
  if (snapshot.session !== journalSync.session) {
    resetOverlay();
    journalSync.session = snapshot.session;
  }
  phasmoEvidence.forEach(function(id) {
    var item = document.querySelector('.evidence[data-evidence="' + id + '"]');
    if (item) item.dataset.state = snapshot.evidence[id];
  });
  journalSync.connected = true;
  setNote(snapshot.demo ? 'DEMO ONLY: simulated journal selections' : 'Journal connected');
  refreshGhosts();
}
function handleChatMessage(message) {
  var command = String(message || '').trim().toLowerCase().split(/\s+/, 1)[0];
  if (command === '!re') {
    resetOverlay();
    // Next journal snapshot restores the game's seven marks; this command
    // does not modify the game. Extra tracking icons remain reset.
    return true;
  }
  var item = Array.from(document.querySelectorAll('.evidence')).find(function(entry) {
    return entry.dataset.command === command;
  });
  if (!item) return false;
  // Automatic journal marks own the seven evidence icons while connected.
  if (journalSync.connected && phasmoEvidence.indexOf(item.dataset.evidence) !== -1) return true;
  if (twoStateCommands.indexOf(command) !== -1)
    item.dataset.state = item.dataset.state === 'default' ? 'found' : 'default';
  else item.dataset.state = ({default:'found',found:'rejected',rejected:'default'})[item.dataset.state];
  refreshGhosts();
  return true;
}
window.overlayState = {reset: resetOverlay, handleChatMessage: handleChatMessage,
                       applyJournal: applyJournal, journalSync: journalSync};
window.addEventListener('onEventReceived', function(event) {
  var detail = event && event.detail;
  if (!detail || detail.listener !== 'message') return;
  var chat = detail.event && detail.event.data;
  if (!chat || typeof chat.text !== 'string') return;
  var badges = chat.badges;
  var inBadgeList = Array.isArray(badges) && badges.some(function(badge) {return badge.type === 'broadcaster';});
  var inTagList = String((chat.tags && chat.tags.badges) || '').split(',').indexOf('broadcaster/1') !== -1;
  if (inBadgeList || inTagList) handleChatMessage(chat.text);
});

function localStatus(text) {
  var subtitle = document.querySelector('.overlay-heading-subtitle');
  if (subtitle) subtitle.textContent = text;
}
function applyLocalSnapshot(snapshot) {
  applyJournal(snapshot);
  var extra = snapshot.extra_states || {};
  ['male-symbol','footprints','mist'].forEach(function(id) {
    var item = document.querySelector('.evidence[data-evidence="' + id + '"]');
    if (item) item.dataset.state = ['default','found','rejected'].indexOf(extra[id]) >= 0 ? extra[id] : 'default';
  });
  refreshGhosts();
  localStatus(snapshot.demo ? 'DEMO ONLY · V2.05.00' : snapshot.available ? 'JOURNAL LIVE · V2.05.00' : 'WAITING FOR JOURNAL · V2.05.00');
}
function pollLocal() {
  var request = new XMLHttpRequest();
  var finished = false;
  function finish(error) {
    if (finished) return;
    finished = true;
    if (error) {
      if (journalSync.connected && Date.now() - journalSync.lastOK > 3000) {
        resetOverlay(); journalSync.connected = false;
        var difficultyLabel = document.getElementById('difficulty-label');
        if (difficultyLabel) difficultyLabel.textContent = '—';
      }
      setNote(error);
      localStatus('BRIDGE OFFLINE · V2.05.00');
    }
    setTimeout(pollLocal, 250);
  }
  request.open('GET', '/state?client=overlay&t=' + Date.now(), true);
  request.timeout = 1500;
  request.onload = function() {
    try {
      if (request.status !== 200) throw new Error('Bridge HTTP ' + request.status);
      applyLocalSnapshot(JSON.parse(request.responseText));
      finish();
    } catch (error) { finish('Overlay response error: ' + error.message); }
  };
  request.onerror = function() {finish('Cannot connect to journal bridge.');};
  request.ontimeout = function() {finish('Journal bridge timed out.');};
  try {request.send();} catch (error) {finish(error.message);}
}
window.overlayState.applyLocalSnapshot = applyLocalSnapshot;
refreshGhosts();
localStatus('CONNECTING · V2.05.00');
pollLocal();
