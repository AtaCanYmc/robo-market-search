import assert from 'node:assert/strict';
import { test } from 'node:test';
import { compareOfferPrices, lowestComparablePrice, priceCurrency } from '../src/search/prices.ts';

test('foreign amounts never win a cross-currency lowest-price badge', () => {
  const products = [{ price: 100, currency: 'TL', in_stock: true }, { price: 3, currency: 'USD', in_stock: true }];
  assert.equal(lowestComparablePrice(products), null);
  assert.deepEqual(products.toSorted(compareOfferPrices).map(priceCurrency), ['TRY', 'USD']);
  assert.deepEqual(products.toSorted((a, b) => compareOfferPrices(a, b, true)).map(priceCurrency), ['TRY', 'USD']);
});

test('TL and TRY share a currency group and unavailable offers do not win', () => {
  assert.equal(lowestComparablePrice([{ price: 12, currency: 'TRY', in_stock: true }, { price: 10, currency: 'TL', in_stock: true }, { price: 1, currency: 'TL', in_stock: false }]), 10);
  assert.equal(lowestComparablePrice([]), null);
});
