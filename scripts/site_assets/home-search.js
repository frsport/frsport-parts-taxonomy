import { createIndex } from './search-index.js';

// The ordinary GET form still opens the explorer without this enhancement.
const input = document.getElementById('part-query');
const form = input.form;
const panel = form.querySelector('.suggestions');
const list = document.getElementById('part-matches');
const note = form.querySelector('.search-note');
const limit = 5;
let loading;
let timer;
let selected = -1;

input.setAttribute('role', 'combobox');
input.setAttribute('aria-autocomplete', 'list');
input.setAttribute('aria-controls', list.id);
input.setAttribute('aria-expanded', 'false');
input.setAttribute('aria-keyshortcuts', '/');
form.querySelector('kbd').hidden = false;

function loadIndex() {
  // Don't download the full navigation index for people just browsing the page.
  loading ??= fetch('/explorer/index.json')
    .then(response => {
      if (!response.ok) throw new Error('Search unavailable');
      return response.json();
    })
    .then(data => createIndex(data.nodes))
    .catch(() => {
      loading = null; // Allow a retry on the next search.
      return null;
    });
  return loading;
}

function closePanel() {
  clearTimeout(timer);
  selected = -1;
  panel.hidden = true;
  input.setAttribute('aria-expanded', 'false');
  input.removeAttribute('aria-activedescendant');
}

function option({ entry, alias }, index, position) {
  const row = document.createElement('li');
  row.id = 'part-option-' + position;
  row.setAttribute('role', 'option');
  row.setAttribute('aria-selected', 'false');
  const title = document.createElement('strong');
  const hint = document.createElement('small');
  title.textContent = entry.node.name;
  const match = alias && alias !== entry.node.id ? 'Matches “' + alias + '” · ' : '';
  const id = document.createElement('span');
  id.textContent = entry.node.id;
  hint.append(match + (entry.path || 'Category') + ' · ', id);
  row.append(title, hint);
  row.addEventListener('click', () => location.assign(index.urlFor(entry.node)));
  return row;
}

async function suggest() {
  const query = input.value.trim();
  if (!query) return;
  const index = await loadIndex();
  if (document.activeElement !== input || query !== input.value.trim() || panel.hidden) return;
  if (!index) {
    note.textContent = 'Suggestions could not load. Press Search to try the explorer.';
    return;
  }
  const results = index.findMatches(query);
  const top = results.slice(0, limit).map((result, i) => option(result, index, i));
  list.replaceChildren(...top);
  input.setAttribute('aria-expanded', String(top.length > 0));
  const link = document.createElement('a');
  if (results.length) {
    link.href = form.action + '?' + new URLSearchParams({ q: query });
    link.textContent = results.length === 1 ? 'View 1 result' : 'View all ' + results.length.toLocaleString() + ' results';
    note.replaceChildren(link);
  } else {
    const directory = index.directoryFor(query);
    link.href = directory?.href || '/contribute/';
    link.textContent = directory?.label || 'Suggest a missing term';
    note.replaceChildren(directory ? '' : 'No matches. ', link, '.');
  }
}

function queueSuggestions() {
  closePanel();
  if (!input.value.trim()) return;
  panel.scrollTop = 0;
  list.replaceChildren();
  note.textContent = 'Searching…';
  panel.hidden = false;
  timer = setTimeout(suggest, 100);
}

input.addEventListener('focus', () => {
  loadIndex();
  queueSuggestions();
});
input.addEventListener('input', queueSuggestions);
input.addEventListener('keydown', event => {
  if (event.isComposing) return;
  if (event.key === 'Escape' && !panel.hidden) {
    event.preventDefault();
    closePanel();
    return;
  }
  if (!['ArrowDown', 'ArrowUp'].includes(event.key)) return;
  if (panel.hidden && input.value.trim()) {
    queueSuggestions();
    return;
  }
  const rows = list.children;
  if (panel.hidden || !rows.length) return;
  event.preventDefault();
  rows[selected]?.setAttribute('aria-selected', 'false');
  if (event.key === 'ArrowDown') selected = (selected + 1) % rows.length;
  else selected = selected <= 0 ? rows.length - 1 : selected - 1;
  const row = rows[selected];
  row.setAttribute('aria-selected', 'true');
  input.setAttribute('aria-activedescendant', row.id);
  row.scrollIntoView({ block: 'nearest' });
});
form.addEventListener('submit', event => {
  if (selected !== -1 && !panel.hidden && document.activeElement === input) {
    event.preventDefault();
    list.children[selected].click();
  }
});
list.addEventListener('mousedown', event => event.preventDefault());
form.addEventListener('focusout', event => {
  if (!form.contains(event.relatedTarget)) closePanel();
});
document.addEventListener('keydown', event => {
  if (event.key === '/' && !event.ctrlKey && !event.metaKey && !event.altKey &&
      !event.target.closest('input, textarea, select, [contenteditable]')) {
    event.preventDefault();
    input.focus();
  }
});
