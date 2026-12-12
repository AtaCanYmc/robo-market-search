import assert from 'node:assert/strict';
import { test } from 'node:test';
import { compareOfferPrices, lowestComparablePrice, priceCurrency, confirmedInStock } from '../src/search/prices.ts';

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

test('unverified, unknown and preorder stock cannot win the available-price comparison', () => {
  const products = [
    { price: 1, in_stock: true, stock_confirmed: false },
    { price: 2, in_stock: true, stock_status: 'unknown' },
    { price: 3, in_stock: true, stock_status: 'preorder' },
    { price: 10, in_stock: true, stock_status: 'in_stock' },
  ];
  assert.deepEqual(products.filter(confirmedInStock).map(p => p.price), [10]);
  assert.equal(lowestComparablePrice(products), 10);
  assert.equal(lowestComparablePrice(products.slice(0, 3)), null);
});
