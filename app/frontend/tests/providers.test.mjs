import assert from 'node:assert/strict';
import { test } from 'node:test';
import { activeShippingOverrides, productImageSource, providerLabel, readShippingOverrides, storeViews } from '../src/providers/catalog.ts';

const plugin = { name: 'examplecomponents', display_name: 'Example Components', base_url: 'https://plugin.example', status: 'active' };
const stores = storeViews([plugin]);

test('the API catalog replaces built-ins and preserves plugin names and URLs', () => {
  assert.equal(stores.length, 1);
  assert.equal(stores[0].id, plugin.name);
  assert.equal(providerLabel(stores, 'ExampleComponents'), 'Example Components');
  assert.equal(providerLabel(stores, 'removed'), 'removed');
  assert.deepEqual(storeViews([]), []);
  assert.equal(storeViews([{ ...plugin, display_name: '' }])[0].display_name, plugin.name);
});

test('plugin relative images use provider metadata and reject executable schemes', () => {
  const product = { store: 'ExampleComponents', url: 'https://plugin.example/catalog/part', image_url: 'images/part.jpg' };
  assert.equal(productImageSource(product, stores), 'https://plugin.example/images/part.jpg');
  assert.equal(productImageSource(product, []), 'https://plugin.example/catalog/images/part.jpg');
  for (const image_url of ['', 'javascript:alert(1)', 'data:image/svg+xml,test']) {
    assert.equal(productImageSource({ ...product, image_url }, stores), null);
  }
});

test('plugin shipping overrides survive reload while invalid values are discarded', () => {
  const rule = { flat_rate: 15, free_shipping_min: 150 };
  const saved = JSON.stringify({ examplecomponents: rule, invalid: { flat_rate: -1, free_shipping_min: 0 }, bad: null });
  assert.deepEqual(readShippingOverrides(saved, null), { examplecomponents: rule });
  for (const corrupt of ['null', '[]', 'broken', '{"bad":{"flat_rate":"10","free_shipping_min":20}}']) {
    assert.deepEqual(readShippingOverrides(corrupt, null), {});
  }
});

test('legacy per-store shipping settings migrate without a fixed store list', () => {
  assert.deepEqual(readShippingOverrides(null, '{"shippingFee":20,"robotistan":100,"examplecomponents":200}'), {
    robotistan: { flat_rate: 20, free_shipping_min: 100 }, examplecomponents: { flat_rate: 20, free_shipping_min: 200 },
  });
});

test('unloaded providers and providers without shipping rules are excluded from requests', () => {
  const overrides = { examplecomponents: { flat_rate: 1, free_shipping_min: 10 }, removed: { flat_rate: 0, free_shipping_min: 0 } };
  const defaults = { examplecomponents: { flat_rate: 20, free_shipping_min: 100 } };
  assert.deepEqual(activeShippingOverrides(overrides, defaults), { examplecomponents: overrides.examplecomponents });
  assert.deepEqual(activeShippingOverrides(overrides, null), {});
  assert.deepEqual(activeShippingOverrides(overrides, {}), {});
});
