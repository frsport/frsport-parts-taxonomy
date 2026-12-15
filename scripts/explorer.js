/* The static pages are the source of truth. Enhance their links with a shared tree and search. */
(() => {
  'use strict';

  const nav = document.getElementById('explorer-nav');
  const search = document.getElementById('explorer-search');
  const status = document.getElementById('explorer-status');
  const detail = document.getElementById('node-detail');
  const searchPage = detail.classList.contains('search-page');
  const sidebar = document.getElementById('explorer-sidebar');
  const clear = document.getElementById('explorer-clear');
  const heading = document.getElementById('explorer-nav-label');
  const smallScreen = matchMedia('(max-width: 767px)');
  const root = location.pathname.replace(/(?:explorer|search|[ct]\/FRS-[CT]-\d+)\/?(?:index\.html)?$/, '');
  const pageSize = 40;
  const expanded = new Set();
  let index;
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

  function idFromPath(path) {
    return path.match(/\/(?:t|c)\/(FRS-[TC]-\d+)\/?(?:index\.html)?$/)?.[1];
  }

  function revealActive() {
    const node = index.byId.get(activeId);
    if (!node) return;
    for (const parent of index.parents(node)) expanded.add(parent.id);
    if (index.children.has(node.id)) expanded.add(node.id);
  }

  function nodeLink(node, className) {
    const link = el('a', className);
    const path = index.urlFor(node);
    link.href = searchPage ? writeQuery(new URL(path, location.href)) : path;
    link.dataset.id = node.id;
    if (node.id === activeId) link.setAttribute('aria-current', 'page');
    return link;
  }

  function treeList(parentId) {
    const list = el('ul', 'tree-list');
    for (const node of index.children.get(parentId) || []) {
      const item = el('li');
      const row = el('div', 'tree-row');
      row.dataset.kind = index.kind(node);
      const open = expanded.has(node.id);
      if (index.children.has(node.id)) {
        const toggle = el('button', 'tree-toggle');
        toggle.type = 'button';
        toggle.dataset.toggle = node.id;
        toggle.setAttribute('aria-expanded', String(open));
        toggle.setAttribute('aria-label', `${open ? 'Collapse' : 'Expand'} ${node.name}`);
        row.append(toggle);
      } else {
        row.append(el('span', 'tree-spacer'));
      }
      const link = nodeLink(node, 'tree-link');
      link.textContent = node.name;
      row.append(link);
      item.append(row);
      if (open && index.children.has(node.id)) item.append(treeList(node.id));
      list.append(item);
    }
    return list;
  }

  function renderResults() {
    const list = el('ul', 'search-results');
    for (const { entry, alias } of matches.slice(0, resultLimit)) {
      const node = entry.node;
      const item = el('li');
      const link = nodeLink(node, 'search-result');
      link.dataset.kind = index.kind(node);
      link.append(el('span', 'result-name', node.name));
      link.append(el('span', 'result-path', entry.path || 'Top category'));
      if (alias && alias !== node.id) link.append(el('span', 'result-match', `Matches “${alias}”`));
      if (searchPage) link.append(el('code', 'result-id', node.id));
      item.append(link);
      list.append(item);
    }
    nav.replaceChildren(list);
    if (resultLimit < matches.length) {
      const more = el('button', 'show-more', `Show ${Math.min(pageSize, matches.length - resultLimit)} more`);
      more.type = 'button';
      nav.append(more);
    }
    if (!matches.length) {
      const message = el('p', 'search-empty');
      nav.append(message);
      const directory = index.directoryFor(search.value);
      if (directory) {
        const link = el('a', '', directory.label);
        link.href = directory.href;
        message.append(link);
        return;
      }
      message.append('Try another name or a part ID. You can also search ');
      const vehicles = el('a', '', 'vehicles');
      const brands = el('a', '', 'brands');
      vehicles.href = writeQuery(new URL('/vehicles/', location.href));
      brands.href = writeQuery(new URL('/brands/', location.href));
      message.append(vehicles, ' or ', brands, '.');
    }
  }

  function renderNav() {
    const searching = Boolean(search.value.trim());
    if (clear) clear.hidden = !search.value;
    if (heading) heading.textContent = searching ? 'Search results' : 'Browse categories';
    if (searching) {
      matches = index.findMatches(search.value);
      status.textContent = `${matches.length.toLocaleString()} ${matches.length === 1 ? 'match' : 'matches'}`;
      renderResults();
    } else {
      const count = (index.children.get(null) || []).length;
      status.textContent = `${count} top ${count === 1 ? 'category' : 'categories'}`;
      nav.replaceChildren(treeList(null));
    }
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
    if (sidebar) nav.scrollTop = 0;
    if (!search.value.trim()) showCurrentRow();
  }

  function setSidebarForPage() {
    if (sidebar) sidebar.open = !smallScreen.matches || !activeId;
  }

  function showRow(row) {
    if (!row || !sidebar?.open) return;
    const bounds = nav.getBoundingClientRect();
    const treeRow = row.closest('.tree-row');
    const item = (treeRow || row).getBoundingClientRect();
    const margin = 6; // Include the keyboard focus outline.
    if (item.top < bounds.top + margin) {
      nav.scrollTop += item.top - bounds.top - margin;
    } else if (item.bottom > bounds.bottom - margin) {
      let offset = item.bottom - bounds.bottom + margin;
      if (treeRow) {
        // Start on a complete row so the new top edge never splits an expand button.
        for (const line of nav.querySelectorAll('.tree-row')) {
          const top = line.getBoundingClientRect().top - bounds.top;
          if (top >= offset) {
            offset = top;
            break;
          }
          if (line === treeRow) break;
        }
      }
      nav.scrollTop += offset;
    }
  }

  function showCurrentRow() {
    showRow(nav.querySelector('a[aria-current="page"]'));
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
    actions.addEventListener('click', async event => {
      const button = event.target.closest('button[data-copy]');
      if (!button) return;
      const action = ++latest;
      const label = labels[button.dataset.copy];
      const value = button.dataset.copy === 'link' ? new URL(button.value, location.href).href : button.value;
      actions.querySelector('.copy-manual')?.remove();
      feedback.textContent = '';
      try {
        await navigator.clipboard.writeText(value);
        if (latest === action) feedback.textContent = `${label} copied.`;
      } catch {
        if (latest !== action || !actions.isConnected) return;
        const field = el('input', 'copy-manual');
        field.readOnly = true;
        field.value = value;
        field.setAttribute('aria-label', `${label} to copy`);
        actions.append(field);
        feedback.textContent = 'Use your device’s Copy command on the selected text.';
        field.focus();
        field.select();
      }
    });
    actions.hidden = false;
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
      document.dispatchEvent(new Event('taxonomy:navigate'));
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
        showCurrentRow();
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
    nav.querySelector(focusSelector)?.focus({ preventScroll: true });
  }

  function bind() {
    search.addEventListener('input', searchChanged);
    search.form?.addEventListener('submit', event => {
      event.preventDefault();
      nav.querySelector('a')?.focus();
    });
    clear?.addEventListener('click', () => {
      search.value = '';
      searchChanged();
      search.focus();
    });
    search.addEventListener('keydown', event => {
      if (event.key === 'ArrowDown') {
        event.preventDefault();
        nav.querySelector('a')?.focus();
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
    nav.addEventListener('focusin', event => showRow(event.target));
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
        if (index.children.has(id) && expanded.has(id) !== right) {
          toggleBranch(id, `a[data-id="${id}"]`);
        } else {
          const neighbor = right ? index.children.get(id)?.[0] : index.canonical(index.byId.get(id).parent_id);
          if (neighbor) nav.querySelector(`a[data-id="${neighbor.id}"]`)?.focus();
        }
      }
    });
    // Full-page results use normal links so Back restores the query and scroll position.
    if (searchPage) return;
    document.addEventListener('click', event => {
      if (event.defaultPrevented || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      const link = event.target.closest('a[href]');
      if (!link || link.target || link.hasAttribute('download')) return;
      const url = new URL(link.href);
      const node = index.canonical(idFromPath(url.pathname));
      if (!node || url.origin !== location.origin || !url.pathname.startsWith(root) || url.hash) return;
      event.preventDefault();
      const next = new URL(index.urlFor(node), location.href);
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

  async function start(retry = false) {
    const params = new URL(location.href).searchParams;
    if (!retry) search.value = params.get('q') || search.value;
    setSidebarForPage();
    try {
      const [{ createIndex }, response] = await Promise.all([
        import('../assets/search-index.js'),
        fetch(`${root}explorer/index.json`, { cache: retry ? 'reload' : 'default' }),
      ]);
      if (!response.ok) throw new Error('Index unavailable');
      index = createIndex((await response.json()).nodes, root);
    } catch {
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
    revealActive();
    renderNav();
    if (search.value !== (params.get('q') || '')) replaceQuery();
    showCurrentRow();
    const requestedId = !activeId && params.get('node');
    if (requestedId) {
      const node = index.canonical(requestedId.toUpperCase());
      if (node) {
        const target = writeQuery(new URL(index.urlFor(node), location.href));
        if (searchPage) location.replace(target);
        else navigate(target, 'replace');
      }
      else status.textContent = 'Unknown taxonomy ID. Search by name or browse below.';
    }
  }
  enableCopyActions();
  start();
})();
