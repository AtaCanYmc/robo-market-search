type PricedOffer = { price: number; currency?: string; in_stock: boolean; stock_confirmed?: boolean; stock_status?: string };

export function confirmedInStock(product: Pick<PricedOffer, 'in_stock' | 'stock_confirmed' | 'stock_status'>): boolean {
  return product.in_stock && product.stock_confirmed !== false && (!product.stock_status || product.stock_status === 'in_stock');
}

export function priceCurrency(product: { currency?: string }): string {
  const code = (product.currency || 'TL').toUpperCase();
  return code === 'TL' ? 'TRY' : code;
}

export function compareOfferPrices(a: PricedOffer, b: PricedOffer, descending = false): number {
  return priceCurrency(a).localeCompare(priceCurrency(b)) || (descending ? b.price - a.price : a.price - b.price);
}

export function lowestComparablePrice(products: PricedOffer[]): number | null {
  const available = products.filter((p) => confirmedInStock(p) && p.price > 0 && Number.isFinite(p.price));
  if (!available.length || new Set(available.map(priceCurrency)).size !== 1) return null;
  return Math.min(...available.map((p) => p.price));
}
