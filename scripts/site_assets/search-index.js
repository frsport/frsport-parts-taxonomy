/* Match once per active record, including the names and IDs of retired records.
   The homepage and explorer use the same data, result order and permanent URLs. */
export function createIndex(nodes, root = '/') {
  const byId = new Map();
  const children = new Map();
  const entries = new Map();
  const collator = new Intl.Collator('en', { numeric: true, sensitivity: 'base' });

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
      const path = parents(node).map(parent => parent.name).join(' › ');
      entries.set(node.id, { node, name: normalize(node.name), path, words: new Map() });
    }
    for (const list of children.values()) list.sort((a, b) => collator.compare(a.name, b.name));
    for (const node of nodes) {
      const entry = entries.get(canonical(node.id)?.id);
      if (!entry) continue;
      const words = [node.id, ...(node.synonyms || []), ...(node.aliases || [])];
      if (node.merged_into) words.push(node.name);
      for (const word of words) {
        const key = normalize(word);
        if (key && key !== entry.name && !entry.words.has(key)) entry.words.set(key, word);
      }
    }
    for (const entry of entries.values()) {
      entry.allWords = [entry.name, ...entry.words.keys(), normalize(entry.path)].join(' | ');
    }
  }

  // Prefer exact names and aliases, then prefixes and phrases before scattered words.
  function rank(field, query, tokens) {
    if (field === query) return 0;
    if (field.startsWith(query)) return 2;
    if (field.includes(query)) return 4;
    if (tokens.every(token => field.includes(token))) return 6;
    return Infinity;
  }

  // A complete ID belongs to exactly one directory. Never match on the number alone.
  function parseId(query) {
    const match = query.match(/^frs ?([a-z]) ?(\d{4,})$/);
    return match && 'FRS-' + match[1].toUpperCase() + '-' + match[2];
  }

  function directoryFor(value) {
    const id = parseId(normalize(value));
    const directory = id && { B: 'brands', V: 'vehicles' }[id[4]];
    if (!directory) return null;
    return { href: `${root}${directory}/?q=${id}`, label: `Find ${id} in ${directory}` };
  }

  function findMatches(value) {
    const query = normalize(value);
    if (!query) return [];
    const requested = parseId(query);
    if (requested) {
      const entry = entries.get(canonical(requested)?.id);
      return entry ? [{ entry, score: 0, alias: requested }] : [];
    }
    const tokens = query.split(' ');
    const results = [];
    for (const entry of entries.values()) {
      let score = rank(entry.name, query, tokens);
      let alias = '';
      for (const [key, word] of entry.words) {
        const aliasScore = rank(key, query, tokens) + 1;
        if (aliasScore < score) {
          score = aliasScore;
          alias = word;
        }
      }
      if (score === Infinity && tokens.every(token => entry.allWords.includes(token))) score = 8;
      if (score !== Infinity) results.push({ entry, score, alias });
    }
    return results.sort((a, b) => a.score - b.score || collator.compare(a.entry.name, b.entry.name)
      || Number(kind(b.entry.node) === 'term') - Number(kind(a.entry.node) === 'term'));
  }

  prepare(nodes);
  return { byId, children, kind, urlFor, canonical, parents, findMatches, directoryFor };
}
