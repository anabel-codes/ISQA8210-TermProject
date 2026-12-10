/* Restore the prototype's photo and description interactions using stored listing data. */
(() => {
  'use strict';
  document.querySelectorAll('[data-gallery]').forEach(gallery => {
    const slides = [...gallery.querySelectorAll('[data-gallery-slide]')];
    const thumbs = [...gallery.querySelectorAll('[data-gallery-thumb]')];
    const stage = gallery.querySelector('[data-gallery-stage]');
    const dialog = gallery.querySelector('[data-gallery-dialog]');
    const enlarged = gallery.querySelector('[data-lightbox-image]');
    const label = gallery.querySelector('[data-gallery-caption]');
    let current = 0, returnFocus;
    const show = index => {
      current = (index + slides.length) % slides.length;
      slides.forEach((slide, i) => { slide.hidden = i !== current; slide.classList.toggle('on', i === current); });
      thumbs.forEach((thumb, i) => { if (i === current) thumb.setAttribute('aria-current', 'true'); else thumb.removeAttribute('aria-current'); });
      gallery.querySelectorAll('[data-lightbox-thumb]').forEach((thumb, i) => thumb.setAttribute('aria-pressed', String(i === current)));
      const source = slides[current].querySelector('img');
      label.textContent = source.alt;
      gallery.querySelector('[data-gallery-count]').textContent = `${current + 1} / ${slides.length}`;
      enlarged.src = source.src; enlarged.alt = source.alt;
      gallery.querySelector('[data-lightbox-caption]').textContent = `Photo ${current + 1} of ${slides.length}: ${source.alt}`;
      gallery.querySelector('[data-gallery-original]').href = source.src;
    };
    const open = () => {
      returnFocus = document.activeElement;
      show(current); dialog.showModal();
      document.documentElement.classList.add('photo-open');
      gallery.querySelector('[data-gallery-close]').focus();
    };
    gallery.querySelectorAll('[data-gallery-prev], [data-gallery-next], [data-gallery-open]').forEach(button => { button.hidden = false; });
    gallery.querySelectorAll('[data-gallery-prev]').forEach(button => button.addEventListener('click', event => { event.stopPropagation(); show(current - 1); }));
    gallery.querySelectorAll('[data-gallery-next]').forEach(button => button.addEventListener('click', event => { event.stopPropagation(); show(current + 1); }));
    thumbs.forEach((thumb, i) => thumb.addEventListener('click', event => { event.preventDefault(); show(i); }));
    gallery.querySelectorAll('[data-lightbox-thumb]').forEach((thumb, i) => thumb.addEventListener('click', () => show(i)));
    gallery.querySelector('[data-gallery-open]').addEventListener('click', event => { event.stopPropagation(); open(); });
    stage.addEventListener('click', event => { if (!event.target.closest('button')) open(); });
    gallery.querySelector('[data-gallery-close]').addEventListener('click', () => dialog.close());
    dialog.addEventListener('close', () => { document.documentElement.classList.remove('photo-open'); returnFocus?.focus(); });
    dialog.addEventListener('click', event => { if (event.target === dialog) { const rect = dialog.getBoundingClientRect(); if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) dialog.close(); } });
    [stage, dialog].forEach(target => target.addEventListener('keydown', event => {
      if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') { event.preventDefault(); event.stopPropagation(); show(current + (event.key === 'ArrowRight' ? 1 : -1)); }
      if (target === stage && event.target === stage && (event.key === 'Enter' || event.key === ' ')) { event.preventDefault(); open(); }
    }));
    // Touch navigation does not intercept vertical scrolling down the page.
    [stage, gallery.querySelector('[data-lightbox-stage]')].forEach(target => {
      let start;
      target.addEventListener('touchstart', event => { start = [event.changedTouches[0].clientX, event.changedTouches[0].clientY]; }, {passive:true});
      target.addEventListener('touchend', event => { if (!start) return; const dx = event.changedTouches[0].clientX - start[0], dy = event.changedTouches[0].clientY - start[1]; if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy)) show(current + (dx < 0 ? 1 : -1)); start = null; }, {passive:true});
    });
    show(0);
  });
  document.querySelectorAll('[data-description-toggle]').forEach(button => {
    const description = document.getElementById(button.getAttribute('aria-controls'));
    if (description.scrollHeight <= 180) { button.hidden = true; return; }
    description.classList.add('description-collapsed');
    button.addEventListener('click', () => { const open = button.getAttribute('aria-expanded') !== 'true'; button.setAttribute('aria-expanded', String(open)); description.classList.toggle('description-collapsed', !open); button.textContent = open ? 'Show less' : 'Read the full description'; });
  });
})();

/* Dismiss the native account disclosure without trapping normal link navigation. */
(() => {
  const account = document.getElementById('publicAccount');
  if (!account) return;
  const trigger = account.querySelector('summary');
  document.addEventListener('click', event => {
    if (!account.contains(event.target)) account.open = false;
  });
  account.addEventListener('keydown', event => {
    if (event.key === 'Escape' && account.open) {
      event.preventDefault(); event.stopPropagation();
      account.open = false; trigger.focus();
    }
    if (event.key === 'ArrowDown' && event.target === trigger) {
      event.preventDefault(); account.open = true;
      account.querySelector('a').focus();
    }
  });
  account.addEventListener('focusout', event => {
    if (!account.contains(event.relatedTarget)) account.open = false;
  });
})();
