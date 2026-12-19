import { Avatar } from 'antd';
import { type ProductImageSource, useProductImage } from './useProductImage';

/** Ürün küçük görseli: kendi görseli, yoksa kategorisinin fotoğrafı, o da yoksa genel ürün fotoğrafı. */
export function ProductThumb({ product, size = 40 }: { product: ProductImageSource; size?: number }) {
  const { src, onError } = useProductImage(product);
  return (
    <Avatar
      shape="square"
      size={size}
      src={
        <img
          src={src}
          alt={product.name}
          loading="lazy"
          decoding="async"
          onError={onError}
          style={{ objectFit: 'cover', width: '100%', height: '100%' }}
        />
      }
      style={{ background: 'var(--c-page-bg)', flexShrink: 0 }}
    />
  );
}
