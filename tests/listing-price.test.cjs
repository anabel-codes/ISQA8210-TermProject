const test = require('node:test');
const assert = require('node:assert/strict');
const {previewPrice} = require('../static/js/listing-price.js');
const bands = [
  {name: 'Lower', lower_value: '350000.00', upper_value: '400000.00'},
  {name: 'Upper', lower_value: '400000.00', upper_value: '450000.00'},
];

test('band boundaries use the rounded price and include only the lower bound', () => {
  assert.equal(previewPrice('399999', 400000, bands).band, 'Lower');
  assert.equal(previewPrice('$400,000', 400000, bands).band, 'Upper');
  assert.equal(previewPrice('399999.5', 400000, bands).band, 'Upper');
  assert.equal(previewPrice('450000', 400000, bands).band, 'Above the listed ranges');
});

test('whole-dollar ties round to even and percentages use the saved whole-dollar price', () => {
  assert.equal(previewPrice('400000.5', 400000, bands).price, 400000);
  assert.equal(previewPrice('400001.5', 400000, bands).price, 400002);
  assert.equal(previewPrice('440000', 400000, bands).percent, 10);
  assert.equal(previewPrice('360000', 400000, bands).percent, -10);
  assert.equal(previewPrice('400000.1', 400000, bands).percent, 0);
});

test('invalid prices clear the preview and bounds are checked before rounding', () => {
  for (const value of ['', 'abc', 'NaN', 'Infinity', '0x1000', '-1', '999.9', '50000000.1']) {
    assert.equal(previewPrice(value, 400000, bands), null, value);
  }
  assert.equal(previewPrice('1000', 400000, bands).price, 1000);
  assert.equal(previewPrice('50000000', 400000, bands).price, 50000000);
});
