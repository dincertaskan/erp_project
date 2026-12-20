import { availabilityColor, availabilityText, darkAvailabilityColor, type CatalogProduct } from '@/api/shop';
import { useCart } from '@/cart/useCart';
import { CategoryTag } from '@/components/CategoryTag';
import { useProductImage } from '@/components/useProductImage';
import { useTheme } from '@/hooks/useTheme';
import { formatCurrency } from '@/utils/format';
import { displayProductName } from '@/utils/productName';
import { ShoppingCartOutlined } from '@ant-design/icons';
import { Button, Card, Typography } from 'antd';
import { Link, useNavigate } from 'react-router-dom';
import { useAddToCart } from './useAddToCart';

/** Ürün görseli: kendi görseli, yoksa kategorisinin fotoğrafı, o da yoksa genel ürün fotoğrafı. */
export function ProductImage({
  src,
  alt,
  height,
  categoryName,
}: {
  src: string | null;
  alt: string;
  height: number;
  categoryName: string | null | undefined;
}) {
  const image = useProductImage({ name: alt, image_url: src, category_name: categoryName });
  return (
    <img
      src={image.src}
      alt={alt}
      height={height}
      loading="lazy"
      decoding="async"
      onError={image.onError}
      style={{ width: '100%', height, objectFit: 'cover', display: 'block' }}
    />
  );
}

export function AvailabilityText({ product }: { product: Pick<CatalogProduct, 'availability' | 'available_qty'> }) {
  const palette = useTheme().resolvedTheme === 'dark' ? darkAvailabilityColor : availabilityColor;
  return (
    <Typography.Text style={{ color: palette[product.availability], fontSize: 13 }}>
      {availabilityText(product)}
    </Typography.Text>
  );
}

/** E-30 ürün kartı: tıklanınca detay açılır (klavyede ürün adı bağlantısıyla); stok yoksa sepete eklenemez. */
export function ShopProductCard({ product }: { product: CatalogProduct }) {
  const navigate = useNavigate();
  const { lines } = useCart();
  const addToCart = useAddToCart();
  const inCart = lines.find((line) => line.productId === product.id)?.quantity ?? 0;
  const canAdd = product.availability !== 'out_of_stock' && inCart < product.available_qty;

  return (
    <Card
      hoverable
      styles={{ body: { padding: 16, display: 'flex', flexDirection: 'column', gap: 8, flex: 1 } }}
      style={{ height: '100%', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}
      cover={
        <ProductImage src={product.image_url} alt={product.name} height={180} categoryName={product.category.name} />
      }
      onClick={() => navigate(`/shop/products/${product.id}`)}
    >
      <div>
        <CategoryTag category={product.category} />
      </div>
      <Typography.Paragraph strong ellipsis={{ rows: 2 }} style={{ margin: 0, minHeight: 44 }}>
        <Link
          to={`/shop/products/${product.id}`}
          className="shop-product-link"
          style={{ color: 'inherit' }}
          // Kartın kendi tıklaması da aynı sayfayı açar; iki kez yönlendirme olmasın.
          onClick={(event) => event.stopPropagation()}
        >
          {displayProductName(product.name)}
        </Link>
      </Typography.Paragraph>
      <Typography.Text strong style={{ fontSize: 18 }}>
        {formatCurrency(product.sale_price)}
      </Typography.Text>
      <AvailabilityText product={product} />
      <Button
        type="primary"
        icon={<ShoppingCartOutlined />}
        disabled={!canAdd}
        style={{ marginTop: 'auto' }}
        onClick={(event) => {
          event.stopPropagation();
          addToCart(product, 1);
        }}
      >
        {product.availability === 'out_of_stock' || canAdd ? 'Sepete Ekle' : 'Stok Sınırında'}
      </Button>
    </Card>
  );
}
