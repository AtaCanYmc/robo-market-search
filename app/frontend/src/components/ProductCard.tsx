import React, { useState, useEffect } from 'react';
import { Check, ShoppingBag } from 'lucide-react';
import { Product } from '../types';
import { useTheme } from '../context/ThemeContext';
import { WatchButton } from './WatchButton';
import { AlternativeButton } from './AlternativeButton';
import { confirmedInStock, priceCurrency } from '../search/prices';

interface ProductCardProps {
  product: Product;
  isBestPrice?: boolean;
  watchQuery?: string;
  onAddToCart?: (product: Product) => void;
}
const STORES: Record<string, { name: string; domain: string }> = {
  robotistan: { name: 'Robotistan', domain: 'https://www.robotistan.com' },
  robolink: { name: 'Robolink', domain: 'https://www.robolinkmarket.com' },
  robo90: { name: 'Robo90', domain: 'https://www.robo90.com' },
  direncnet: { name: 'Direnç.net', domain: 'https://www.direnc.net' },
  ozdisan: { name: 'Özdisan', domain: 'https://www.ozdisan.com' },
  motorobit: { name: 'Motorobit', domain: 'https://www.motorobit.com' },
};
function imageSource(product: Product): string | null {
  if (!product.image_url?.trim()) return null;
  try {
    const url = new URL(product.image_url.trim(), STORES[product.store.toLowerCase()]?.domain || product.url);
    if (!['http:', 'https:'].includes(url.protocol)) return null;
    url.protocol = 'https:';
    return url.href;
  } catch {
    return null;
  }
}
export const ProductCard: React.FC<ProductCardProps> = ({
  product,
  isBestPrice = false,
  watchQuery,
  onAddToCart,
}) => {
  const { t, lang } = useTheme();
  const [imageError, setImageError] = useState(false);
  const [added, setAdded] = useState(false);
  const imageUrl = imageSource(product);
  useEffect(() => setImageError(false), [imageUrl]);
  const title = (product.title || '').split('||')[0].trim();
  const available = confirmedInStock(product);
  const stock =
    product.stock_status === 'preorder'
      ? t('stockPreorder')
      : product.stock_status === 'unknown' || product.stock_confirmed === false
      ? t('stockUnknown')
      : available
      ? t('inStock')
      : t('outOfStock');
  const price = product.formatted_price || `${product.price.toFixed(2)} ${priceCurrency(product)}`;
  return (
    <article className="product-card">
      <div className="product-vendor">
        <span>{STORES[product.store.toLowerCase()]?.name || product.store}</span>
        <span className="product-stock">{stock}</span>
      </div>
      <div className="product-image">
        {imageUrl && !imageError ? (
          <img
            src={imageUrl}
            alt={title}
            width="240"
            height="150"
            loading="lazy"
            referrerPolicy="no-referrer"
            onError={() => setImageError(true)}
          />
        ) : (
          <span>{t('noImage')}</span>
        )}
      </div>
      <div>
        <h3 className="product-title">{title}</h3>
        {isBestPrice && available && (
          <p className="product-best">
            {lang === 'tr' ? 'Sonuçlardaki en düşük ürün fiyatı' : 'Lowest product price in these results'}
          </p>
        )}
      </div>
      {!available && <AlternativeButton part={product.title || product.sku || ''} />}
      <div className="product-footer">
        <div>
          <span className="section-caption">{t('thUnitPrice')}</span>
          <p className="product-price">{price}</p>
        </div>
        <div className="product-actions">
          {watchQuery && <WatchButton product={product} query={watchQuery} />}
          {onAddToCart && (
            <button
              className="icon-button"
              type="button"
              aria-label={
                added ? (lang === 'tr' ? 'Eklendi' : 'Added') : lang === 'tr' ? 'Sepete ekle' : 'Add to cart'
              }
              onClick={() => {
                onAddToCart(product);
                setAdded(true);
                setTimeout(() => setAdded(false), 1500);
              }}
            >
              {added ? <Check size={17} /> : <ShoppingBag size={17} />}
            </button>
          )}
          <a href={product.url} target="_blank" rel="noreferrer" className="product-source">
            {t('source')} <span aria-hidden="true">↗</span>
          </a>
        </div>
      </div>
    </article>
  );
};
