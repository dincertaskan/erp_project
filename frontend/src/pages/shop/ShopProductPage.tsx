import { api } from '@/api/client';
import type { AlsoBoughtProduct, CatalogProductDetail } from '@/api/shop';
import { useCart } from '@/cart/useCart';
import { CategoryTag } from '@/components/CategoryTag';
import { DetailState } from '@/components/DetailState';
import { usePageTitle } from '@/hooks/usePageTitle';
import { formatCurrency } from '@/utils/format';
import { displayProductName } from '@/utils/productName';
import { MinusOutlined, PlusOutlined, ShoppingCartOutlined } from '@ant-design/icons';
import { useQuery } from '@tanstack/react-query';
import { Breadcrumb, Button, Card, Col, InputNumber, Row, Space, Typography } from 'antd';
import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { AlsoBoughtSection } from './AlsoBoughtSection';
import { DemandRequestButton } from './DemandRequestButton';
import { AvailabilityText, ProductImage, ShopProductCard } from './ShopProductCard';
import { CartLinkButton } from './CartLinkButton';
import { useAddToCart } from './useAddToCart';
import { queryKeys } from '@/api/queryKeys';

/** E-31 Ürün Detayı (müşteri) */
export function ShopProductPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { lines } = useCart();
  const addToCart = useAddToCart();
  const [quantity, setQuantity] = useState(1);

  const {
    data: product,
    error,
    isPending,
    isFetching,
    refetch,
  } = useQuery({
    queryKey: queryKeys.catalog.product(id),
    queryFn: async () => (await api.get<CatalogProductDetail>(`/catalog/products/${id}`)).data,
  });
  // Öneriler ikincildir: yüklenemezse bölüm gösterilmez, sayfa çalışmaya devam eder.
  const { data: alsoBought = [], isPending: suggestionsPending } = useQuery({
    queryKey: queryKeys.catalog.alsoBought(id),
    queryFn: async () => (await api.get<AlsoBoughtProduct[]>(`/catalog/products/${id}/also-bought`)).data,
  });
  usePageTitle(product ? displayProductName(product.name) : 'Ürün');

  if (isPending || error) {
    return (
      <DetailState
        isPending={isPending}
        error={error}
        notFoundTitle="Bu ürün artık satışta değil."
        errorTitle="Ürün yüklenemedi"
        backLabel="Kataloğa Dön"
        onBack={() => navigate('/shop')}
        onRetry={() => void refetch()}
        isFetching={isFetching}
        compact
      />
    );
  }

  const inCart = lines.find((line) => line.productId === product.id)?.quantity ?? 0;
  const remaining = Math.max(product.available_qty - inCart, 0);
  const outOfStock = product.availability === 'out_of_stock';
  const cannotAdd = outOfStock || remaining === 0;
  // Aynı ürün iki listede birden görünmesin; öneri listesi önceliklidir. Öneriler gelene kadar liste
  // gösterilmez, yoksa önerilen ürünler bir an iki listede birden görünürdü.
  const suggested = new Set(alsoBought.map((item) => item.id));
  const related = product.related.filter((item) => !suggested.has(item.id));

  return (
    <Space direction="vertical" size={24} style={{ width: '100%' }}>
      <Breadcrumb
        items={[
          { title: <Link to="/shop">Ürünler</Link> },
          { title: product.category.name },
          { title: displayProductName(product.name) },
        ]}
      />
      <Card>
        <Row gutter={[32, 24]}>
          <Col xs={24} md={10}>
            <div style={{ borderRadius: 8, overflow: 'hidden' }}>
              <ProductImage
                src={product.image_url}
                alt={product.name}
                height={320}
                categoryName={product.category.name}
              />
            </div>
          </Col>
          <Col xs={24} md={14}>
            <Space direction="vertical" size={12} style={{ width: '100%' }}>
              <CategoryTag category={product.category} />
              <Typography.Title level={3} style={{ margin: 0 }}>
                {displayProductName(product.name)}
              </Typography.Title>
              <Typography.Text type="secondary">SKU: {product.sku}</Typography.Text>
              <Typography.Text strong style={{ fontSize: 26 }}>
                {formatCurrency(product.sale_price)}
              </Typography.Text>
              <AvailabilityText product={product} />
              {product.description ? <Typography.Paragraph>{product.description}</Typography.Paragraph> : null}
              <div>
                <Typography.Text strong style={{ display: 'block', marginBottom: 6 }}>
                  <label htmlFor="product-quantity">Adet</label>
                </Typography.Text>
                <Space wrap size={12}>
                  {/* Adet stoktan fazla seçilemez; - ve + düğmeleri de bu sınırlara uyar. */}
                  <Space.Compact size="large">
                    <Button
                      icon={<MinusOutlined />}
                      aria-label="Adedi azalt"
                      className="qty-step"
                      disabled={cannotAdd || quantity <= 1}
                      onClick={() => setQuantity((value) => Math.max(value - 1, 1))}
                    />
                    <InputNumber
                      id="product-quantity"
                      className="qty-input"
                      controls={false}
                      min={1}
                      max={Math.max(remaining, 1)}
                      precision={0}
                      value={quantity}
                      disabled={cannotAdd}
                      onChange={(value) => setQuantity(value ?? 1)}
                    />
                    <Button
                      icon={<PlusOutlined />}
                      aria-label="Adedi artır"
                      className="qty-step"
                      disabled={cannotAdd || quantity >= remaining}
                      onClick={() => setQuantity((value) => Math.min(value + 1, remaining))}
                    />
                  </Space.Compact>
                  <Button
                    type="primary"
                    size="large"
                    icon={<ShoppingCartOutlined />}
                    disabled={cannotAdd}
                    onClick={() => {
                      addToCart(product, Math.min(quantity, remaining));
                      setQuantity(1);
                    }}
                  >
                    {outOfStock ? 'Stokta Yok' : 'Sepete Ekle'}
                  </Button>
                  <CartLinkButton size="large" />
                </Space>
              </div>
              {inCart > 0 ? <Typography.Text type="secondary">Sepetinizde {inCart} adet var.</Typography.Text> : null}
              {outOfStock ? <DemandRequestButton product={product} /> : null}
            </Space>
          </Col>
        </Row>
      </Card>

      <AlsoBoughtSection items={alsoBought} />

      {!suggestionsPending && related.length > 0 ? (
        <div>
          <Typography.Title level={5}>Aynı kategoriden ürünler</Typography.Title>
          <Row gutter={[16, 16]}>
            {related.map((item) => (
              <Col key={item.id} xs={24} sm={12} lg={6}>
                <ShopProductCard product={item} />
              </Col>
            ))}
          </Row>
        </div>
      ) : null}
    </Space>
  );
}
