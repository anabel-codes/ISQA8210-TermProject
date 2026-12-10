(function () {
  'use strict';

  function previewPrice(raw, current, bands) {
    const text = raw.replace(/[$,]/g, '').trim();
    if (!/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?$/i.test(text)) return null;
    const amount = Number(text);
    if (!Number.isFinite(amount) || amount < 1000 || amount > 50000000) return null;
    // Decimal.quantize uses round-half-even for whole-dollar asking prices.
    const floor = Math.floor(amount);
    const fraction = amount - floor;
    const price = fraction === 0.5 ? floor + (floor % 2) : Math.round(amount);
    const band = bands.find(b => price >= Number(b.lower_value) && price < Number(b.upper_value));
    return {price, band: band ? band.name : 'Above the listed ranges', percent: (price - current) / current * 100};
  }

  if (typeof module !== 'undefined') module.exports = {previewPrice};
  if (typeof document === 'undefined') return;
  function initPricePreview(root) {
    const input = root.querySelector('#id_price');
    const output = root.querySelector('#pricePreview');
    const data = root.querySelector('#priceBands');
    if (!input || !output || !data) return;
    const bands = JSON.parse(data.textContent);
    const current = Number(output.dataset.currentPrice);
    const money = new Intl.NumberFormat('en-US', {style: 'currency', currency: 'USD', maximumFractionDigits: 0});
    input.setAttribute('aria-describedby', [input.getAttribute('aria-describedby'), output.id].filter(Boolean).join(' '));
    function update() {
      const result = previewPrice(input.value, current, bands);
      if (!result) {
        output.textContent = 'Enter a valid price from $1,000 to $50,000,000 to preview its range and percentage change.';
        return;
      }
      const percent = result.percent.toFixed(2);
      output.textContent = `Proposed price: ${money.format(result.price)}. Proposed range: ${result.band}. Change: ${result.percent > 0 ? '+' : ''}${percent}% (from the current price).`;
    }
    input.addEventListener('input', update);
    update();
  }

  window.initListingPricePreview = initPricePreview;
  initPricePreview(document);
}());
