(() => {
  'use strict';
  const dialog = document.querySelector('#listingDialog');
  if (typeof dialog?.showModal !== 'function') return;

  const title = dialog.querySelector('#listingDialogTitle');
  const feedback = dialog.querySelector('[data-dialog-feedback]');
  const content = dialog.querySelector('[data-dialog-content]');
  let trigger, controller, statusForm, saving = false;

  function showFeedback(message) {
    feedback.textContent = message;
    feedback.hidden = !message;
  }

  async function showContent(response, signal) {
    const page = new DOMParser().parseFromString(await response.text(), 'text/html');
    if (signal.aborted) return;
    const fragment = page.querySelector('[data-listing-content]');
    if (!fragment) throw new Error('Listing content missing');
    statusForm?.destroy();
    content.replaceChildren(fragment);
    statusForm = window.initListingStatusForm?.(content);
    showFeedback('');
    window.initListingPricePreview?.(content);
    const invalid = response.status === 422;
    if (invalid) {
      showFeedback('Check the marked fields and try again.');
    }
    if (statusForm && invalid) {
      statusForm.focusError();
    } else if (statusForm) {
      dialog.querySelector('[data-dialog-close]').focus();
    } else if (invalid) {
      content.querySelector('[aria-invalid="true"]')?.focus();
    } else {
      content.querySelector('form input:not([type="hidden"]), form select')?.focus();
    }
  }

  document.addEventListener('click', async event => {
    const link = event.target.closest('a[data-listing-dialog]');
    if (!link || event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    trigger = link;
    controller = new AbortController();
    const {signal} = controller;
    title.textContent = link.dataset.listingDialog;
    dialog.classList.toggle('listing-dialog-wide', !['Change price', 'Change status'].includes(link.dataset.listingDialog));
    content.replaceChildren();
    showFeedback('Loading listing…');
    dialog.showModal();
    try {
      const response = await fetch(link.href, {signal, headers: {'X-Listing-Dialog': '1'}});
      if (response.redirected) { location.assign(response.url); return; }
      if (!response.ok) throw new Error('Listing unavailable');
      await showContent(response, signal);
    } catch (error) {
      if (!signal.aborted) showFeedback('Could not open this listing. Close this dialog and try again.');
    }
  });

  dialog.addEventListener('click', event => {
    if (!saving && event.target.closest('[data-dialog-close]')) dialog.close();
  });
  dialog.addEventListener('cancel', event => { if (saving) event.preventDefault(); });
  dialog.addEventListener('close', () => {
    controller?.abort();
    statusForm?.destroy();
    statusForm = undefined;
    if (trigger?.isConnected) trigger.focus();
    else document.querySelector('#lSearch')?.focus();
  });

  dialog.addEventListener('submit', async event => {
    const form = event.target.closest('[data-listing-edit]');
    if (!form) return;
    event.preventDefault();
    if (saving) return;
    saving = true;
    const {signal} = controller;
    const buttons = [...dialog.querySelectorAll('[data-dialog-close], button[type="submit"]')];
    buttons.forEach(button => { button.disabled = true; });
    showFeedback('Saving…');
    try {
      const response = await fetch(form.action, {
        method: 'POST', body: new FormData(form), signal, headers: {'X-Listing-Dialog': '1'},
      });
      if (response.redirected) { location.assign(response.url); return; }
      if (response.status === 204) { location.reload(); return; }
      if (response.status !== 422) throw new Error('Listing update unavailable');
      await showContent(response, signal);
    } catch (error) {
      if (!signal.aborted) showFeedback('Could not confirm the save. Check the listing before trying again.');
    } finally {
      saving = false;
      buttons.forEach(button => { button.disabled = false; });
    }
  });
})();
