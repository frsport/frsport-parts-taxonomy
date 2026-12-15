// Filter the existing links in place. All names remain browsable without JavaScript.
(() => {
  const input = document.getElementById('brand-filter');
  const status = document.getElementById('brand-status');
  const normalize = value => value.toLowerCase().normalize('NFKD').replace(/\p{M}/gu, '')
    .replace(/[^\p{L}\p{N}]+/gu, '');
  const groups = [...document.querySelectorAll('.brand-group')].map(section => ({
    section,
    count: section.querySelector('h2 span'),
    cards: [...section.querySelectorAll('.card')].map(card => ({
      card,
      names: [...card.querySelectorAll('a, div, small')].map(node => normalize(node.textContent))
        .concat(JSON.parse(card.dataset.aliases).map(normalize)),
    })),
  }));

  function filter() {
    const query = normalize(input.value);
    let total = 0;
    for (const { section, count, cards } of groups) {
      let hits = 0;
      for (const { card, names } of cards) {
        card.hidden = !names.some(name => name.includes(query));
        if (!card.hidden) hits++;
      }
      section.hidden = !hits;
      count.textContent = '(' + hits.toLocaleString() + ')';
      total += hits;
    }
    status.textContent = !query ? '' : total ? total.toLocaleString() + (total === 1 ? ' match' : ' matches')
      : 'No matches. Try another name or a brand ID.';
  }

  input.parentElement.hidden = false;
  input.value = new URLSearchParams(location.search).get('q') || input.value;
  input.addEventListener('input', filter);
  filter();
})();
