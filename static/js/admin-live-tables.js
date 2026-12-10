/* Search the entire server-side dataset while retaining the focused table controls. */
(() => {
  'use strict';
  document.querySelectorAll('[data-live-table]').forEach(table => {
    const form = table.querySelector('[data-live-table-form]');
    const feedback = table.querySelector('[data-table-feedback]');
    let timer, controller, revision = 0;
    const parameters = () => {
      const params = new URLSearchParams(new FormData(form));
      for (const key of [...params.keys()]) if (!params.get(key)) params.delete(key);
      params.delete('page');
      return params;
    };
    const load = async url => {
      const current = ++revision;
      if (controller) controller.abort();
      controller = new AbortController();
      table.setAttribute('aria-busy', 'true');
      feedback.textContent = 'Updating results…';
      try {
        const response = await fetch(url, {signal:controller.signal, headers:{'X-Requested-With':'fetch'}});
        if (!response.ok) throw new Error('Table unavailable');
        const page = new DOMParser().parseFromString(await response.text(), 'text/html');
        const replacement = page.querySelector('[data-live-table]');
        if (!replacement) throw new Error('Table unavailable');
        if (current !== revision) return;
        for (const selector of ['[data-table-results]', '[data-table-pager]', '[data-table-errors]']) {
          const next = replacement.querySelector(selector), old = table.querySelector(selector);
          if (next && old) old.replaceWith(next);
        }
        const exported = replacement.querySelector('[data-table-export]');
        if (exported) table.querySelector('[data-table-export]').href = exported.getAttribute('href');
        history.replaceState(null, '', url);
        feedback.textContent = '';
      } catch (error) {
        if (error.name !== 'AbortError' && current === revision) window.location.assign(url);
      } finally {
        if (current === revision) table.removeAttribute('aria-busy');
      }
    };
    const update = () => {
      clearTimeout(timer);
      // Wait until both bounds exist before querying a custom date range.
      if (form.elements.when?.value === 'range' && (!form.elements.start.value || !form.elements.end.value)) return;
      load(`${location.pathname}?${parameters()}`);
    };
    form.addEventListener('submit', event => { event.preventDefault(); update(); });
    form.addEventListener('input', event => {
      if (event.target.name !== 'q' || event.isComposing) return;
      clearTimeout(timer);
      timer = setTimeout(update, 250);
    });
    form.addEventListener('change', event => { if (event.target.name !== 'q') update(); });
    table.addEventListener('click', event => {
      const sort = event.target.closest('[data-table-sort]');
      if (sort) {
        const order = form.elements.order;
        if (order.tomselect) order.tomselect.setValue(sort.dataset.tableSort, true);
        else order.value = sort.dataset.tableSort;
        update(); return;
      }
      const link = event.target.closest('[data-table-pager] a');
      if (link && !event.ctrlKey && !event.metaKey && !event.shiftKey && event.button === 0) {
        event.preventDefault(); clearTimeout(timer); load(link.href); return;
      }
      const row = event.target.closest('[data-row-url]');
      if (row && !event.target.closest('a,button,input,select,textarea,label') && !window.getSelection().toString()) {
        window.location.assign(row.dataset.rowUrl);
      }
    });
    table.addEventListener('keydown', event => {
      if (event.key === 'Enter' && event.target.matches('[data-row-url]')) {
        event.preventDefault(); window.location.assign(event.target.dataset.rowUrl);
      }
    });
  });

  // Delegation keeps the confirmation working after a table refresh.
  document.addEventListener('submit', async event => {
    const form = event.target.closest('[data-confirm-entry]');
    if (!form || form.dataset.confirmed) return;
    event.preventDefault();
    const text = 'This permanently removes this Local Area entry. This cannot be undone.';
    const confirmed = window.CKFeedback
      ? await CKFeedback.confirm({title:'Remove this entry?', text, ok:'Remove entry', danger:true})
      : window.confirm(text);
    if (confirmed) { form.dataset.confirmed = 'true'; form.requestSubmit(); }
  });
})();
