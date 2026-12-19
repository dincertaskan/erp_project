import { ShoppingOutlined } from '@ant-design/icons';
import { Button, type ButtonProps } from 'antd';
import { useNavigate } from 'react-router-dom';
import { CART_PATH } from './useAddToCart';

/** Sepet sayfasına giden, düğme görünümlü bağlantı */
export function CartLinkButton(props: ButtonProps) {
  const navigate = useNavigate();
  return (
    <Button
      icon={<ShoppingOutlined />}
      {...props}
      href={CART_PATH}
      onClick={(event) => {
        // Tam sayfa yenilemesi yerine uygulama içinde geçilir.
        event.preventDefault();
        navigate(CART_PATH);
      }}
    >
      Sepete Git
    </Button>
  );
}
