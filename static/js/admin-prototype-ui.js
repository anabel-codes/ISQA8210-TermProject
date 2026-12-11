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

/* Enhance management selects without changing the underlying GET/POST fields. */
(() => {
  'use strict';
  window.initAdminSelects = root => {
    const controls = [];
    root.querySelectorAll('[data-admin-controls] select').forEach(select => {
      if (!window.TomSelect || select.tomselect) return;
      const searchable = select.options.length > 7;
      const control = new TomSelect(select, {
        allowEmptyOption: true, create: false, maxOptions: null, closeAfterSelect: true,
        controlInput: searchable ? undefined : null,
        plugins: searchable ? ['dropdown_input'] : [],
        searchField: ['text'],
      });
      control.wrapper.classList.add('admin-select');
      const label = select.labels?.[0];
      if (label) control.control.setAttribute('aria-label', label.textContent.trim());
      controls.push(control);
    });
    return controls;
  };
  window.initAdminSelects(document);

  // Date bounds are relevant only to the explicitly selected custom range.
  const when = document.getElementById('id_when');
  const range = document.querySelector('[data-date-range]');
  if (when && range) {
    const sync = () => { range.hidden = when.value !== 'range'; };
    when.addEventListener('change', sync);
    sync();
  }

  // Sort the complete, unpaginated breakdown/category tables without changing data.
  document.querySelectorAll('[data-sort-table]').forEach(table => {
    table.querySelectorAll('[data-sort-column]').forEach(button => button.addEventListener('click', () => {
      const heading = button.closest('th');
      const descending = heading.getAttribute('aria-sort') === 'ascending';
      const column = Number(button.dataset.sortColumn);
      const rows = [...table.tBodies[0].rows].filter(row => row.cells.length === table.tHead.rows[0].cells.length);
      const value = row => row.cells[column].textContent.trim();
      rows.sort((a, b) => {
        const result = button.hasAttribute('data-sort-numeric') ? Number(value(a)) - Number(value(b)) : value(a).localeCompare(value(b), undefined, {numeric:true, sensitivity:'base'});
        return descending ? -result : result;
      });
      table.querySelectorAll('th[aria-sort]').forEach(th => th.removeAttribute('aria-sort'));
      heading.setAttribute('aria-sort', descending ? 'descending' : 'ascending');
      rows.forEach(row => table.tBodies[0].append(row));
    }));
  });

  // Match other destructive admin actions and retain a native fallback without JS libraries.
  document.querySelectorAll('[data-confirm-category]').forEach(button => {
    button.addEventListener('click', async event => {
      if (button.dataset.confirmed) return;
      event.preventDefault();
      const text = 'This permanently removes the category and every Local Area entry assigned to it. This cannot be undone.';
      const confirmed = window.CKFeedback ? await CKFeedback.confirm({title:'Remove this category?', text, ok:'Remove category', danger:true}) : window.confirm(text);
      if (confirmed) {
        button.dataset.confirmed = 'true';
        button.form.requestSubmit(button);
      }
    });
  });
})();
