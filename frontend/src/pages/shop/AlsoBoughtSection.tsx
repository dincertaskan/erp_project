import type { AlsoBoughtProduct } from '@/api/shop';
import { Col, Row, Typography } from 'antd';
import { ShopProductCard } from './ShopProductCard';

const reasonText: Record<AlsoBoughtProduct['reason'], string> = {
  birlikte_alinan: 'Sık birlikte alınıyor',
  kategori: 'Benzer kategoriden',
};

/** "Bunu alanlar bunları da aldı" (PBI-55); öneri yoksa hiç gösterilmez. */
export function AlsoBoughtSection({ items }: { items: AlsoBoughtProduct[] }) {
  if (items.length === 0) return null;
  return (
    <section aria-labelledby="also-bought-title">
      <Typography.Title level={5} id="also-bought-title">
        Bunu alanlar bunları da aldı
      </Typography.Title>
      <Row gutter={[16, 16]}>
        {items.map((item) => (
          <Col key={item.id} xs={24} sm={12} lg={6}>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 4, height: '100%' }}>
              <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                {reasonText[item.reason]}
              </Typography.Text>
              <div style={{ flex: 1 }}>
                <ShopProductCard product={item} />
              </div>
            </div>
          </Col>
        ))}
      </Row>
    </section>
  );
}
