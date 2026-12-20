import type { CatalogProduct } from '@/api/shop';
import { useCart } from '@/cart/useCart';
import { displayProductName } from '@/utils/productName';
import { ShoppingOutlined } from '@ant-design/icons';
import { App, Button } from 'antd';
import { useNavigate } from 'react-router-dom';

const NOTICE_KEY = 'cart-added';
export const CART_PATH = '/shop/cart';

/** Ürünü sepete ekler ve "Sepete Git" bağlantılı bir bildirim gösterir */
export function useAddToCart() {
  const { add } = useCart();
  const { notification } = App.useApp();
  const navigate = useNavigate();

  return (product: CatalogProduct, quantity: number) => {
    add(product, quantity);
    // Bildirim yönlendirici dışında çizildiği için bağlantı, kancadaki navigate ile çalışır.
    notification.success({
      key: NOTICE_KEY,
      message: 'Sepete eklendi',
      description: `${displayProductName(product.name)} · ${quantity} adet`,
      placement: 'topRight',
      duration: 4,
      actions: (
        <Button
          type="primary"
          icon={<ShoppingOutlined />}
          href={CART_PATH}
          onClick={(event) => {
            event.preventDefault();
            notification.destroy(NOTICE_KEY);
            navigate(CART_PATH);
          }}
        >
          Sepete Git
        </Button>
      ),
    });
  };
}
