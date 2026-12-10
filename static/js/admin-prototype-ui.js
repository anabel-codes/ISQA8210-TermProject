/* Category filtering affects only the management list, never public visibility. */
(() => {
  'use strict';
  const filters = document.querySelector('[data-local-filters]');
  if (filters) {
    filters.addEventListener('click', event => {
      const button = event.target.closest('[data-category-filter]');
      if (!button) return;
      filters.querySelectorAll('button').forEach(item => item.setAttribute('aria-pressed', String(item === button)));
      const rows = [...document.querySelectorAll('[data-local-category]')];
      rows.forEach(row => { row.hidden = button.dataset.categoryFilter !== '' && row.dataset.localCategory !== button.dataset.categoryFilter; });
      document.querySelector('[data-local-empty]').hidden = rows.length === 0 || rows.some(row => !row.hidden);
    });
  }
})();
