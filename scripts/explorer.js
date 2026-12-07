/* The static pages are the source of truth. Enhance their links with a shared tree and search. */
(() => {
  'use strict';
  // The shared frame sets this in the head; the fallback frame relies on this line.
  document.documentElement.classList.add('js');

  const nav = document.getElementById('explorer-nav');
  const search = document.getElementById('explorer-search');
  const status = document.getElementById('explorer-status');
  const detail = document.getElementById('node-detail');
  const sidebar = document.getElementById('explorer-sidebar');
  const panel = nav.closest('.browser-panel');
  const panelHead = panel?.querySelector('.browser-head');
  const clear = document.getElementById('explorer-clear');
  const heading = document.getElementById('explorer-nav-label');
  const smallScreen = matchMedia('(max-width: 47.99em)');
  const root = location.pathname.replace(/(?:explorer|search|[ct]\/FRS-[CT]-\d+)\/?(?:index\.html)?$/, '');
  const pageSize = 40;
  const byId = new Map();
  const children = new Map();
  const expanded = new Set();
  const entries = new Map();
  const collator = new Intl.Collator('en', { numeric: true, sensitivity: 'base' });
  let displayedURL = new URL(location.href);
  let activeId = idFromPath(displayedURL.pathname);
  let pending;
  let resultLimit = pageSize;
  let matches = [];

  function el(tag, className, text) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text) element.textContent = text;
    return element;
  }

  // A name joined by slashes (Motor/Resistor/Connector) may wrap after a slash, not mid-word.
  function withBreaks(element, text) {
    text.split('/').forEach((part, index) => {
      if (index) element.append('/', document.createElement('wbr'));
      if (part) element.append(part);
    });
    return element;
  }

  // A result's place: each parent stays whole on a line, as in the breadcrumbs, and a
  // subcategory says it is one, so a list of part types does not read as a single part type.
  function pathLine(entry) {
    const nodeKind = kind(entry.node);
    if (nodeKind === 'category') return el('span', 'result-path', 'Top category');
    const line = el('span', 'result-path');
    if (nodeKind === 'subcategory') line.append('Subcategory · ');
    entry.trail.forEach((name, index) => {
      if (index) line.append(' ');
      const part = el('span', 'path-seg', name);
      if (index < entry.trail.length - 1) part.append('\u00a0›');
      line.append(part);
    });
    return line;
  }

  function idFromPath(path) {
    return path.match(/\/(?:t|c)\/(FRS-[TC]-\d+)\/?(?:index\.html)?$/)?.[1];
  }

  function kind(node) {
    if (node.id.startsWith('FRS-T-')) return 'term';
    return node.parent_id ? 'subcategory' : 'category';
  }

  function urlFor(node) {
    return `${root}${kind(node) === 'term' ? 't' : 'c'}/${node.id}/`;
  }

  function normalize(value) {
    return value.normalize('NFKD').toLowerCase().replace(/\p{M}/gu, '')
      .replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
  }

  function canonical(id) {
    let node = byId.get(id);
    const seen = new Set();
    while (node?.merged_into && !seen.has(node.id)) {
      seen.add(node.id);
      node = byId.get(node.merged_into);
    }
    return node?.merged_into ? undefined : node;
  }

  function parents(node) {
    const list = [];
    const seen = new Set([node.id]);
    let parent = canonical(node.parent_id);
    while (parent && !seen.has(parent.id)) {
      seen.add(parent.id);
      list.unshift(parent);
      parent = canonical(parent.parent_id);
    }
    return list;
  }

  function prepare(nodes) {
    for (const node of nodes) byId.set(node.id, node);
    for (const node of nodes) {
      if (node.merged_into) continue;
      const parentId = canonical(node.parent_id)?.id || null;
      if (!children.has(parentId)) children.set(parentId, []);
      children.get(parentId).push(node);
      const trail = parents(node).map(parent => parent.name);
      entries.set(node.id, { node, name: normalize(node.name), path: trail.join('\u00a0› '), trail, sources: [], words: new Map() });
    }
    for (const list of children.values()) list.sort((a, b) => collator.compare(a.name, b.name));
    for (const node of nodes) entries.get(canonical(node.id)?.id)?.sources.push(node);
    for (const entry of entries.values()) indexWords(entry);
  }

  // Every name an entry answers to, in the order the index lists its nodes: IDs, synonyms, former names.
  function indexWords(entry) {
    entry.words.clear();
    for (const node of entry.sources) {
      const words = [node.id, ...(node.synonyms || []), ...(node.aliases || [])];
      if (node.merged_into) words.push(node.name);
      for (const word of words) {
        const key = normalize(word);
        if (key && key !== entry.name && !entry.words.has(key)) entry.words.set(key, word);
      }
    }
    // IDs stay out of the spread-word fallback: every ID holds the word t, which would match any query with a lone t.
    const names = Array.from(entry.words.keys()).filter(key => !/^frs [tc] \d+$/.test(key));
    entry.allWords = ` ${[entry.name, ...names, normalize(entry.path)].join(' | ')} `;
  }

  // Synonyms load after the tree, as { id: [synonym, ...] }.
  function addWords(synonyms) {
    const changed = new Set();
    for (const [id, list] of Object.entries(synonyms || {})) {
      const node = byId.get(id);
      const entry = entries.get(canonical(id)?.id);
      if (!node || !entry || !Array.isArray(list)) continue;
      node.synonyms = list;
      changed.add(entry);
    }
    for (const entry of changed) indexWords(entry);
  }

  function revealActive() {
    const node = byId.get(activeId);
    if (!node) return;
    for (const parent of parents(node)) expanded.add(parent.id);
    if (children.has(node.id)) expanded.add(node.id);
  }

  function nodeLink(node, className) {
    const link = el('a', className);
    link.href = urlFor(node);
    link.dataset.id = node.id;
    if (node.id === activeId) link.setAttribute('aria-current', 'page');
    return link;
  }

  function treeList(parentId) {
    const list = el('ul', 'tree-list');
    for (const node of children.get(parentId) || []) {
      const item = el('li');
      const row = el('div', 'tree-row');
      row.dataset.kind = kind(node);
      const open = expanded.has(node.id);
      if (children.has(node.id)) {
        const toggle = el('button', 'tree-toggle');
        toggle.type = 'button';
        toggle.tabIndex = -1;
        toggle.dataset.toggle = node.id;
        toggle.setAttribute('aria-expanded', String(open));
        toggle.setAttribute('aria-label', `${open ? 'Collapse' : 'Expand'} ${node.name}`);
        row.append(toggle);
      } else {
        row.append(el('span', 'tree-spacer'));
      }
      const link = nodeLink(node, 'tree-link');
      link.tabIndex = -1;
      withBreaks(link, node.name);
      row.append(link);
      item.append(row);
      if (open && children.has(node.id)) item.append(treeList(node.id));
      list.append(item);
    }
    return list;
  }

  // How well one normalized field matches the query: 0 is the name itself, Infinity is no match.
  // Exact names come first, then prefixes, phrases from the start of a word, all words from their
  // starts, then the same inside words (light in Headlights). A one-letter word, such as the C in
  // A/C or the O in O-ring, stays with its neighbor and matches only a whole word, so 1/2 does not
  // match every name with a 1 and a 2. With loose set, a one-letter last word may start a word, as
  // when someone is still typing.
  function matcher(query, loose) {
    const tokens = query.split(' ');
    const last = tokens.length - 1;
    const units = [];
    for (let i = 0; i <= last; i++) {
      let unit = tokens[i];
      while (tokens[i].length === 1 && i < last) unit += ` ${tokens[++i]}`;
      if (unit.length === 1 && units.length) units[units.length - 1] += ` ${unit}`;
      else units.push(unit);
    }
    const end = tokens[last].length === 1 && !loose ? ' ' : '';
    const phrase = ` ${query}${end}`;
    const starts = units.map((unit, index) => ` ${unit}${index === units.length - 1 ? end : ''}`);
    // A unit whose first word has three letters or more may also match inside a word.
    const inside = starts.map(unit => (unit.slice(1).split(' ')[0].length >= 3 ? unit.slice(1) : unit));
    const within = tokens[0].length >= 3 ? phrase.slice(1) : '';
    const level = field => {
      const padded = ` ${field} `;
      if (field === query) return 0;
      if (padded.startsWith(phrase)) return 1;
      if (padded.includes(phrase)) return 2;
      if (starts.every(unit => padded.includes(unit))) return 3;
      if (within && padded.includes(within)) return 4;
      if (inside.every(unit => padded.includes(unit))) return 5;
      return Infinity;
    };
    level.spread = text => inside.every(unit => text.includes(unit));
    level.whole = field => ` ${field} `.includes(` ${query} `);
    return level;
  }

  // A name scores twice its level and a synonym, ID or former name one more. Words spread across
  // the names and the path score last.
  function collect(query, loose) {
    const level = matcher(query, loose);
    const results = [];
    for (const entry of entries.values()) {
      let score = 2 * level(entry.name);
      let field = entry.name;
      let alias = '';
      for (const [key, word] of entry.words) {
        const aliasScore = 2 * level(key) + 1;
        if (aliasScore < score) {
          score = aliasScore;
          field = key;
          alias = word;
        }
      }
      if (score === Infinity && level.spread(entry.allWords)) {
        score = 12;
        field = '';
      }
      if (score !== Infinity) results.push({ entry, score, alias, whole: Boolean(field) && level.whole(field) });
    }
    return results;
  }

  const kindOrder = { category: 0, subcategory: 1, term: 2 };

  function findMatches(text) {
    const query = normalize(text);
    if (!query) return [];
    let results = collect(query, false);
    // A letter typed after a space, with no close match, is probably the start of a word: brake p.
    // A letter after punctuation is part of shorthand, so A/T does not match every A… T… name.
    if (/(?:^|\s)[\p{L}\p{N}]$/u.test(text.trim()) && !results.some(result => result.score <= 5)) {
      const strict = new Map(results.map(result => [result.entry, result]));
      for (const result of collect(query, true)) {
        const kept = strict.get(result.entry);
        if (!kept || result.score < kept.score) strict.set(result.entry, result);
      }
      results = Array.from(strict.values());
    }
    // Ties: categories before part types, whole words before parts of words, then shorter, more general names.
    return results.sort((a, b) => a.score - b.score
      || kindOrder[kind(a.entry.node)] - kindOrder[kind(b.entry.node)]
      || Number(b.whole) - Number(a.whole)
      || a.entry.node.name.length - b.entry.node.name.length
      || collator.compare(a.entry.name, b.entry.name));
  }

  function emptyState(query, compact) {
    const box = el('div', 'search-empty');
    if (!compact) {
      const title = el('p', 'search-empty-title', 'No matches');
      title.setAttribute('role', 'status');
      box.append(title);
    }
    box.append(el('p', '', 'Try a shorter name, another spelling or a part ID.'));
    const actions = el('p', 'search-empty-actions');
    if (!compact) {
      const browse = el('a', 'btn', 'Browse all categories');
      browse.href = `${root}explorer/`;
      actions.append(browse);
    }
    const missing = el('a', 'btn', 'Suggest a missing term');
    missing.href = `${root}suggest/?kind=missing&name=${encodeURIComponent(query)}`;
    actions.append(missing);
    box.append(actions);
    return box;
  }

  // Show more, with how far through the matches the list is, as the A-Z filter's 'N of M'.
  function moreRow() {
    const row = el('div', 'show-more-row');
    const more = el('button', 'show-more', `Show ${Math.min(pageSize, matches.length - resultLimit)} more`);
    more.type = 'button';
    row.append(more, el('p', 'search-progress', `Showing ${resultLimit.toLocaleString()} of ${matches.length.toLocaleString()}`));
    return row;
  }

  function renderResults() {
    const list = el('ul', 'search-results');
    for (const { entry, alias } of matches.slice(0, resultLimit)) {
      const node = entry.node;
      const item = el('li');
      const link = nodeLink(node, 'search-result');
      link.tabIndex = -1;
      link.dataset.kind = kind(node);
      link.append(withBreaks(el('span', 'result-name'), node.name));
      link.append(pathLine(entry));
      if (alias) link.append(withBreaks(el('span', 'result-match'), `Matches “${alias}”`));
      item.append(link);
      list.append(item);
    }
    nav.replaceChildren(list);
    if (resultLimit < matches.length) nav.append(moreRow());
    if (!matches.length) nav.append(emptyState(search.value.trim(), true));
    // Tab enters the results at the best match, not at the current page further down.
    setRoving(list.querySelector('a[data-id]'));
  }

  // One row of the list takes Tab: the focused row, else the current page, else the first row.
  function setRoving(target) {
    const links = Array.from(nav.querySelectorAll('a[data-id]'));
    if (!links.length) return;
    const stop = links.includes(target) ? target
      : links.find(link => link.tabIndex === 0) || nav.querySelector('a[data-id][aria-current="page"]') || links[0];
    for (const link of links) link.tabIndex = link === stop ? 0 : -1;
  }

  // On the explorer and search landings, results fill the main pane; on a part page they stay in the sidebar.
  function mainResults() {
    return activeId ? null : detail.querySelector('#search-results');
  }

  // The results heading, built as the landing page's early script builds it, so it does not change on load.
  function queryTitle(title, query) {
    title.replaceChildren('Results for “');
    withBreaks(title, query);
    title.append('”');
    // A long word sizes the heading from the pane (see #node-detail h1[data-long]), so it stays on one line.
    // The browser breaks after a hyphen, so a hyphenated name counts in parts.
    const longest = Math.max(...query.replace(/[-\u2013]/g, '$& ').split(/[\s/]+/).map(word => word.length));
    title.toggleAttribute('data-long', longest > 12);
    if (longest > 12) title.style.setProperty('--word', longest + 2);
    else title.style.removeProperty('--word');
  }

  function renderMain(main, query) {
    document.documentElement.classList.remove('has-query');
    if (!main) return;
    const title = detail.querySelector('h1');
    const browse = detail.querySelector('#landing-browse');
    const pageTitle = title?.dataset.title || 'Browse parts';
    for (const intro of detail.querySelectorAll('.detail-heading .detail-meta, .detail-heading .detail-description')) {
      intro.hidden = Boolean(query);
    }
    if (!query) {
      main.hidden = true;
      if (browse) browse.hidden = false;
      if (title) {
        title.textContent = pageTitle;
        title.removeAttribute('data-long');
        title.style.removeProperty('--word');
      }
      document.title = `${pageTitle} | FR SPORT Parts Taxonomy`;
      return;
    }
    matches = findMatches(query);
    if (title) queryTitle(title, query);
    document.title = `Results for ${query} | FR SPORT Parts Taxonomy`;
    if (browse) browse.hidden = true;
    main.hidden = false;
    if (!matches.length) {
      main.replaceChildren(emptyState(query, false));
      return;
    }
    let count = main.querySelector('.search-count');
    if (!count) {
      count = el('p', 'search-count');
      count.setAttribute('role', 'status');
      main.append(count);
    }
    count.textContent = `${matches.length.toLocaleString()} ${matches.length === 1 ? 'match' : 'matches'}`;
    const list = el('ul', 'result-cards');
    for (const { entry, alias } of matches.slice(0, resultLimit)) {
      const item = el('li');
      const link = nodeLink(entry.node, 'result-card');
      link.append(withBreaks(el('span', 'result-name'), entry.node.name));
      link.append(pathLine(entry));
      if (alias) link.append(withBreaks(el('span', 'result-match'), `Matches “${alias}”`));
      item.append(link);
      list.append(item);
    }
    const extras = [list];
    if (resultLimit < matches.length) extras.push(moreRow());
    main.replaceChildren(count, ...extras);
  }

  function firstResult() {
    return (mainResults()?.querySelector('a') || nav.querySelector('a'));
  }

  function renderNav() {
    const main = mainResults();
    const query = search.value.trim();
    const searching = Boolean(query) && !main;
    if (clear) clear.hidden = !search.value;
    if (heading) heading.textContent = searching ? 'Search results' : 'Browse categories';
    if (searching) {
      matches = findMatches(search.value);
      status.textContent = `${matches.length.toLocaleString()} ${matches.length === 1 ? 'match' : 'matches'}`;
      renderResults();
    } else {
      const count = (children.get(null) || []).length;
      status.textContent = `${count} top ${count === 1 ? 'category' : 'categories'}`;
      nav.replaceChildren(treeList(null));
      setRoving();
    }
    renderMain(main, query);
  }

  function writeQuery(url) {
    if (search.value.trim()) url.searchParams.set('q', search.value);
    else url.searchParams.delete('q');
    return url;
  }

  function replaceQuery() {
    const url = writeQuery(new URL(location.href));
    history.replaceState(null, '', url);
    if (displayedURL.pathname === url.pathname) displayedURL.search = url.search;
  }

  function searchChanged() {
    if (pending?.mode === 'push') pending.controller.abort();
    replaceQuery();
    resultLimit = pageSize;
    renderNav();
    const viewport = smallScreen.matches ? nav : panel;
    if (viewport) viewport.scrollTop = 0;
    if (!search.value.trim()) showCurrentRow();
  }

  function setSidebarForPage() {
    document.body.classList.toggle('explorer-landing', !activeId);
    if (sidebar) sidebar.open = !smallScreen.matches || !activeId;
  }

  // The part of the scrolling list a row can sit in without being covered: below the head and its fade on
  // wide screens (on short screens the head scrolls away), and above the fade at the foot of the list.
  // The margins leave room for focus rings.
  function visibleBand(viewport) {
    const bounds = viewport.getBoundingClientRect();
    const wide = !smallScreen.matches;
    // The window's edges count too: on short screens the list runs past the fold until the page scrolls.
    const shownTop = Math.max(bounds.top, 0) + 6;
    const top = wide && panelHead ? Math.max(shownTop, panelHead.getBoundingClientRect().bottom + 18) : shownTop;
    return { top, bottom: Math.min(bounds.bottom, innerHeight) - (wide ? 38 : 30) };
  }

  function setScrollPadding() {
    if (!panel || !panelHead) return;
    const sticky = getComputedStyle(panelHead).position === 'sticky';
    panel.style.scrollPaddingTop = sticky ? `${panelHead.offsetHeight + 18}px` : '';
  }

  function showRow(row) {
    if (!row || (sidebar && !sidebar.open)) return;
    const viewport = smallScreen.matches ? nav : panel;
    if (!viewport) return;
    const { top, bottom } = visibleBand(viewport);
    const item = row.getBoundingClientRect();
    if (item.top < top) viewport.scrollTop += item.top - top;
    else if (item.bottom > bottom) viewport.scrollTop += item.bottom - bottom;
  }

  function showCurrentRow() {
    const row = nav.querySelector('a[aria-current="page"]');
    if (!row || (sidebar && !sidebar.open)) return;
    const viewport = smallScreen.matches ? nav : panel;
    if (!viewport) return;
    const { top, bottom } = visibleBand(viewport);
    const item = row.getBoundingClientRect();
    if (item.top >= top && item.bottom <= bottom) return;
    const parentRow = row.closest('li')?.parentElement?.closest('li')?.querySelector('.tree-row');
    const shift = parentRow ? parentRow.getBoundingClientRect().top - top - 4 : 0;
    if (parentRow && item.bottom - shift <= bottom) viewport.scrollTop += shift;
    else viewport.scrollTop += item.top - top - Math.max(0, (bottom - top - item.height) / 2);
    if (viewport === nav) snapToRow(viewport);
  }

  // Phones: the visible list starts on a whole row, so no clipped row shows under the list's top rule.
  function snapToRow(viewport) {
    const edge = viewport.getBoundingClientRect().top + viewport.clientTop;
    for (const row of nav.querySelectorAll('.tree-row')) {
      const box = row.getBoundingClientRect();
      if (box.bottom <= edge + 0.5) continue;
      if (box.top < edge - 0.5) viewport.scrollTop += Math.ceil(box.bottom - edge);
      return;
    }
  }

  function focusDetail() {
    const title = detail.querySelector('h1') || detail;
    title.tabIndex = -1;
    title.focus({ preventScroll: true });
    const headerBottom = document.querySelector('.site-header, .fr-header')?.getBoundingClientRect().bottom || 0;
    if (title.getBoundingClientRect().top < headerBottom || smallScreen.matches) detail.scrollIntoView({ block: 'start' });
  }

  function enableCopyActions() {
    const actions = detail.querySelector('.detail-actions');
    if (!actions) return;
    const feedback = actions.querySelector('.copy-status');
    const labels = { id: 'ID', path: 'Path', link: 'Link' };
    let latest = 0;
    let copied = null;
    function resetCopied() {
      if (!copied) return;
      clearTimeout(copied.timer);
      copied.button.textContent = copied.text;
      copied.button.style.minWidth = '';
      copied = null;
    }
    actions.addEventListener('click', async event => {
      const button = event.target.closest('button[data-copy]');
      if (!button) return;
      const action = ++latest;
      const label = labels[button.dataset.copy];
      const value = button.dataset.copy === 'link' ? new URL(button.value, location.href).href : button.value;
      resetCopied();
      detail.querySelector('.copy-fallback')?.remove();
      if (feedback.parentElement !== actions) actions.append(feedback);
      feedback.classList.remove('is-visible');
      feedback.textContent = '';
      try {
        await navigator.clipboard.writeText(value);
        if (latest !== action) return;
        // Keep the button's width, so nothing in the row moves.
        copied = { button, text: button.textContent };
        button.style.minWidth = `${button.getBoundingClientRect().width}px`;
        button.textContent = 'Copied';
        feedback.textContent = `${label} copied.`;
        copied.timer = setTimeout(() => {
          resetCopied();
          if (latest === action) feedback.textContent = '';
        }, 2000);
      } catch {
        if (latest !== action || !actions.isConnected) return;
        const field = el('input', 'copy-manual');
        field.readOnly = true;
        field.value = value;
        field.setAttribute('aria-label', `${label} to copy`);
        const fallback = el('div', 'copy-fallback');
        fallback.append(field, feedback);
        (actions.closest('.detail-toolbar') || actions).after(fallback);
        feedback.classList.add('is-visible');
        feedback.textContent = 'Use your device’s Copy command on the selected text.';
        field.focus();
        field.select();
      }
    });
    actions.hidden = false;
  }

  // Take the header's current-section marks from the fetched page.
  function syncHeader(page) {
    const selector = '.fr-header .site-menu a[href], .site-header nav a[href]';
    const marks = new Map(Array.from(page.querySelectorAll(selector),
      link => [link.getAttribute('href'), link.getAttribute('aria-current')]));
    for (const link of document.querySelectorAll(selector)) {
      const mark = marks.get(link.getAttribute('href'));
      if (mark) link.setAttribute('aria-current', mark);
      else link.removeAttribute('aria-current');
    }
  }

  async function navigate(url, mode, returnId) {
    pending?.controller.abort();
    const controller = new AbortController();
    pending = { controller, mode };
    detail.setAttribute('aria-busy', 'true');
    try {
      const response = await fetch(url.pathname, { signal: controller.signal });
      if (!response.ok) throw new Error('Page unavailable');
      const page = new DOMParser().parseFromString(await response.text(), 'text/html');
      const next = page.getElementById('node-detail');
      if (!next) throw new Error('Missing detail');
      if (controller.signal.aborted) return;
      if (mode === 'push') {
        history.replaceState(returnId ? { returnId, resultLimit } : null, '');
        history.pushState(null, '', writeQuery(url));
      }
      if (mode === 'replace') history.replaceState(null, '', url);
      displayedURL = new URL(location.href);
      activeId = idFromPath(url.pathname);
      document.title = page.title;
      const description = page.querySelector('meta[name="description"]');
      if (description) document.querySelector('meta[name="description"]').content = description.content;
      detail.replaceChildren(...next.childNodes);
      syncHeader(page);
      enableCopyActions();
      search.value = new URL(location.href).searchParams.get('q') || '';
      const restore = mode === 'pop' && history.state?.returnId;
      if (restore) resultLimit = history.state.resultLimit || pageSize;
      revealActive();
      renderNav();
      setSidebarForPage();
      if (restore) {
        if (sidebar) sidebar.open = true;
        const row = nav.querySelector(`a[data-id="${restore}"]`) || search;
        row.focus({ preventScroll: true });
        showRow(row);
        if (smallScreen.matches) sidebar?.scrollIntoView({ block: 'start' });
      } else {
        if (returnId) showRow(nav.querySelector('a[aria-current="page"]'));
        else showCurrentRow();
        focusDetail();
      }
    } catch (error) {
      if (controller.signal.aborted) return;
      // A fresh document also works when enhancement assets and pages span two releases.
      if (mode === 'push') location.assign(writeQuery(url));
      else location.replace(url);
    } finally {
      if (pending?.controller === controller) {
        pending = null;
        detail.removeAttribute('aria-busy');
      }
    }
  }

  function toggleBranch(id, focusSelector) {
    if (expanded.has(id)) expanded.delete(id);
    else expanded.add(id);
    nav.replaceChildren(treeList(null));
    setRoving(nav.querySelector(`a[data-id="${id}"]`));
    nav.querySelector(focusSelector)?.focus({ preventScroll: true });
  }

  // A long child list (a compact A-Z list) filters in place: names and IDs, letters follow the matches.
  function filterList(input) {
    const section = input.closest('.detail-section');
    if (!section) return;
    const query = normalize(input.value);
    const items = section.querySelectorAll('.compact-children li');
    let shown = 0;
    for (const item of items) {
      const match = !query || normalize(item.textContent).includes(query);
      item.hidden = !match;
      if (match) shown++;
    }
    for (const group of section.querySelectorAll('.letter-group')) {
      group.hidden = !group.querySelector('li:not([hidden])');
      const jump = section.querySelector(`.letter-index a[href="#${group.querySelector('h3')?.id}"]`);
      if (jump) jump.hidden = group.hidden;
    }
    const index = section.querySelector('.letter-index');
    if (index) index.hidden = !shown;
    // A filter searches the whole list, including entries a shortened list keeps behind Show all.
    section.querySelector('.letter-groups')?.classList.toggle('is-filtering', Boolean(query));
    const noun = input.dataset.noun || 'entries';
    const status = section.querySelector('.list-filter-status');
    if (status) status.textContent = query ? `${shown.toLocaleString()} of ${items.length.toLocaleString()} ${noun}` : '';
    const empty = section.querySelector('.list-filter-empty');
    if (empty) {
      empty.hidden = Boolean(shown);
      if (!shown) {
        const all = el('a', '', 'search the whole taxonomy');
        all.href = `${root}search/?q=${encodeURIComponent(input.value.trim())}`;
        empty.replaceChildren(`No ${noun} here match “${input.value.trim()}”. Try other words or `, all, '.');
      }
    }
  }

  // Long child lists work without the tree: filter, Show all, and letters that open a shortened list.
  function bindLists() {
    detail.addEventListener('input', event => {
      const input = event.target.closest('.list-filter-input');
      if (input) filterList(input);
    });
    detail.addEventListener('keydown', event => {
      const input = event.target.closest('.list-filter-input');
      if (input && event.key === 'Escape' && input.value) {
        event.preventDefault();
        input.value = '';
        filterList(input);
      }
    });
    detail.addEventListener('click', event => {
      const control = event.target.closest('.list-more, .letter-index a');
      const list = control?.closest('.detail-section')?.querySelector('.letter-groups');
      if (!list || list.classList.contains('is-open')) return;
      // A letter's own link then scrolls to its group, now shown.
      list.classList.add('is-open');
      if (control.matches('.list-more')) {
        control.setAttribute('aria-expanded', 'true');
        list.querySelector('li.more a')?.focus();
      }
    });
    document.documentElement.classList.add('list-ready');
  }

  function bind() {
    search.addEventListener('input', searchChanged);
    search.form?.addEventListener('submit', event => {
      event.preventDefault();
      firstResult()?.focus();
    });
    clear?.addEventListener('click', () => {
      search.value = '';
      searchChanged();
      // searchChanged() brings the current row back into view; a plain focus() would scroll it away again.
      search.focus({ preventScroll: true });
    });
    search.addEventListener('keydown', event => {
      if (event.key === 'ArrowDown') {
        event.preventDefault();
        firstResult()?.focus();
      } else if (event.key === 'Escape' && search.value) {
        event.preventDefault();
        search.value = '';
        searchChanged();
      }
    });
    nav.addEventListener('click', event => {
      const toggle = event.target.closest('[data-toggle]');
      if (toggle) toggleBranch(toggle.dataset.toggle, `[data-toggle="${toggle.dataset.toggle}"]`);
      if (event.target.closest('.show-more')) {
        const previous = resultLimit;
        resultLimit += pageSize;
        renderResults();
        nav.querySelectorAll('.search-result')[previous]?.focus();
      }
    });
    detail.addEventListener('click', event => {
      if (!event.target.closest('.search-results-main .show-more')) return;
      const previous = resultLimit;
      resultLimit += pageSize;
      renderMain(mainResults(), search.value.trim());
      detail.querySelectorAll('.result-card')[previous]?.focus();
    });
    nav.addEventListener('focusin', event => {
      const link = event.target.closest('a[data-id]');
      if (link) setRoving(link);
      showRow(event.target);
    });
    sidebar?.addEventListener('toggle', () => { if (sidebar.open) showCurrentRow(); });
    nav.addEventListener('keydown', event => {
      const link = event.target.closest('a[data-id]');
      if (!link || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
      const id = link.dataset.id;
      if (['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(event.key)) {
        event.preventDefault();
        const links = Array.from(nav.querySelectorAll('a[data-id]'));
        let next = links.indexOf(link);
        if (event.key === 'ArrowDown') next++;
        if (event.key === 'ArrowUp') next--;
        if (event.key === 'Home') next = 0;
        if (event.key === 'End') next = links.length - 1;
        links[next]?.focus();
      } else if (link.classList.contains('tree-link') && ['ArrowLeft', 'ArrowRight'].includes(event.key)) {
        event.preventDefault();
        const right = event.key === 'ArrowRight';
        if (children.has(id) && expanded.has(id) !== right) {
          toggleBranch(id, `a[data-id="${id}"]`);
        } else {
          const neighbor = right ? children.get(id)?.[0] : canonical(byId.get(id).parent_id);
          if (neighbor) nav.querySelector(`a[data-id="${neighbor.id}"]`)?.focus();
        }
      }
    });
    document.addEventListener('click', event => {
      if (event.defaultPrevented || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      const link = event.target.closest('a[href]');
      if (!link || link.target || link.hasAttribute('download')) return;
      const url = new URL(link.href);
      const node = canonical(idFromPath(url.pathname));
      if (!node || url.origin !== location.origin || !url.pathname.startsWith(root) || url.hash) return;
      event.preventDefault();
      const next = new URL(urlFor(node), location.href);
      if (next.pathname !== location.pathname || activeId !== node.id) {
        navigate(next, 'push', nav.contains(link) ? node.id : null);
      } else {
        pending?.controller.abort();
        setSidebarForPage();
        focusDetail();
      }
    });
    window.addEventListener('popstate', () => {
      const url = new URL(location.href);
      // Let the browser manage focus and scroll for same-document fragments.
      if (url.pathname === displayedURL.pathname && url.search === displayedURL.search) {
        pending?.controller.abort();
        return;
      }
      navigate(url, 'pop');
    });
    smallScreen.addEventListener('change', () => {
      if (!sidebar || (smallScreen.matches && sidebar.contains(document.activeElement))) return;
      const onSummary = document.activeElement === sidebar.querySelector('summary');
      setSidebarForPage();
      if (onSummary && !smallScreen.matches) search.focus({ preventScroll: true });
    });
  }

  async function load(name, retry) {
    const response = await fetch(`${root}explorer/${name}`, { cache: retry ? 'reload' : 'default' });
    if (!response.ok) throw new Error(`${name} unavailable`);
    return response.json();
  }

  // Synonyms that arrive after a search was typed update its results, unless a result has focus.
  async function loadWords(retry) {
    try {
      addWords(await load('words.json', retry));
    } catch {
      return;
    }
    const focus = document.activeElement;
    if (search.value.trim() && !nav.contains(focus) && !mainResults()?.contains(focus)) renderNav();
  }

  async function start(retry = false) {
    const params = new URL(location.href).searchParams;
    if (!retry) search.value = params.get('q') || search.value;
    setSidebarForPage();
    // The search page starts in its search box on wide screens; phones keep the keyboard closed.
    if (!retry && !activeId && !search.value && /\/search\/(?:index\.html)?$/.test(location.pathname) && !smallScreen.matches) {
      search.focus();
    }
    // The tree comes first. A search on load also needs the synonyms before it shows results.
    let words = null;
    try {
      const tree = load('tree.json', retry);
      if (search.value.trim()) {
        words = load('words.json', retry);
        words.catch(() => {});
      }
      prepare((await tree).nodes);
      if (words) addWords(await words);
    } catch {
      document.documentElement.classList.remove('has-query');
      nav.classList.add('is-ready');
      byId.clear();
      children.clear();
      entries.clear();
      status.textContent = 'Search could not load. You can still browse by category.';
      const button = el('button', 'show-more', 'Retry search');
      button.type = 'button';
      button.addEventListener('click', () => {
        button.remove();
        status.textContent = 'Loading search…';
        start(true);
      });
      nav.prepend(button);
      return;
    }
    bind();
    setScrollPadding();
    addEventListener('resize', setScrollPadding);
    revealActive();
    renderNav();
    if (search.value !== (params.get('q') || '')) replaceQuery();
    showCurrentRow();
    nav.classList.add('is-ready');
    if (!words) loadWords(retry);
    const requestedId = !activeId && params.get('node');
    if (requestedId) {
      const node = canonical(requestedId.toUpperCase());
      if (node) navigate(writeQuery(new URL(urlFor(node), location.href)), 'replace');
      else status.textContent = 'Unknown taxonomy ID. Search by name or browse below.';
    }
  }
  enableCopyActions();
  bindLists();
  start();
})();
