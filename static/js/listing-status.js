(() => {
  'use strict';

  function initListingStatusForm(root) {
    const fields = root.querySelector('[data-listing-status]');
    if (!fields) return;
    const status = fields.querySelector('select[name="status"]');
    const sale = fields.querySelector('[data-listing-sale-date]');
    const date = sale.querySelector('input[name="date_sold"]');
    const label = sale.querySelector('label');
    const selects = window.initAdminSelects?.(fields) || [];
    const picker = window.flatpickr?.(date, {
      altInput: true, altFormat: 'F j, Y', dateFormat: 'Y-m-d',
      maxDate: date.max, disableMobile: true, static: true,
    });
    const visibleDate = picker?.altInput || date;
    if (picker) {
      date.closest('.status-date-input').classList.add('calendar-enhanced');
      visibleDate.id = `${date.id}_display`;
      visibleDate.placeholder = 'Choose a date';
      label.htmlFor = visibleDate.id;
      for (const attribute of ['aria-describedby', 'aria-invalid']) {
        if (date.hasAttribute(attribute)) visibleDate.setAttribute(attribute, date.getAttribute(attribute));
      }
    }

    function syncDateField() {
      const sold = status.selectedOptions[0]?.textContent.trim() === fields.dataset.listingStatus;
      sale.hidden = !sold;
      date.disabled = !sold;
      date.required = sold;
      visibleDate.disabled = !sold;
      visibleDate.setAttribute('aria-required', String(sold));
      if (!sold) picker?.close();
    }
    status.addEventListener('change', syncDateField);
    syncDateField();

    return {
      focusError() {
        if (visibleDate.getAttribute('aria-invalid') === 'true' && !sale.hidden) {
          visibleDate.focus();
        } else if (status.tomselect) {
          status.tomselect.focus();
        } else {
          status.focus();
        }
      },
      destroy() {
        status.removeEventListener('change', syncDateField);
        picker?.destroy();
        selects.forEach(control => control.destroy());
      },
    };
  }

  window.initListingStatusForm = initListingStatusForm;
  document.addEventListener('DOMContentLoaded', () => initListingStatusForm(document));
})();
