import { Alert, Button, Checkbox, Col, Divider, Form, Input, Row, Typography } from 'antd';
import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api } from '@/api/client';
import { PasswordStrength } from '@/components/PasswordStrength';
import { fullNameMaxRule } from '@/utils/limits';
import { confirmRules, passwordRules } from '@/utils/password';
import { AuthLayout } from './AuthLayout';
import type { LoginLocationState } from './loginState';
import { useApiMutation } from '@/hooks/useApiMutation';
import { usePageTitle } from '@/hooks/usePageTitle';

interface RegisterForm {
  full_name: string;
  email: string;
  phone?: string;
  invite_code: string;
  password: string;
  password_confirm: string;
  consent: boolean;
}

/** E-02 Kayıt Ol. Yeni hesaplar her zaman müşteri rolüyle açılır; rol seçimi yoktur. */
export function RegisterPage() {
  usePageTitle('Kayıt Ol');
  const navigate = useNavigate();
  const [form] = Form.useForm<RegisterForm>();
  const password = Form.useWatch('password', form);
  const [error, setError] = useState<string | null>(null);
  // Şifre kurallarındaki kırmızı çarpılar yalnızca gönderme denemesinden sonra görünür.
  const [submitAttempted, setSubmitAttempted] = useState(false);

  const register = useApiMutation({
    mutationFn: ({ full_name, email, phone, invite_code, password }: RegisterForm) =>
      api.post('/auth/register', {
        full_name,
        email,
        password,
        phone: phone || null,
        invite_code: invite_code.trim() || null,
      }),
    onSuccess: (_, { email }) => {
      const state: LoginLocationState = { registeredEmail: email.trim().toLowerCase() };
      navigate('/login', { state });
    },
    form,
    showError: setError,
  });

  const onFinish = (values: RegisterForm) => {
    setError(null);
    register.mutate(values);
  };

  return (
    <AuthLayout title="Hesap Oluştur" subtitle="Sipariş vermek için ücretsiz hesap açın" wide>
      {error ? <Alert type="error" showIcon message={error} style={{ marginBottom: 16 }} /> : null}
      <Form
        form={form}
        layout="vertical"
        requiredMark={false}
        // Davet kodu alanı boşken de formda bulunsun; sunucunun bu alana ait hatası alanın altında gösterilir.
        initialValues={{ invite_code: '' }}
        onFinish={onFinish}
        onFinishFailed={() => setSubmitAttempted(true)}
        onValuesChange={() => setError(null)}
      >
        {/* Geniş ekranda iki sütun; isteğe bağlı alanlar en altta. Telefonda alanlar alt alta. */}
        <Row gutter={16}>
          <Col xs={24} sm={12}>
            <Form.Item
              label="Ad Soyad"
              name="full_name"
              rules={[
                { required: true, whitespace: true, message: 'Ad soyad zorunludur.' },
                { min: 2, message: 'Ad soyad en az 2 karakter olmalıdır.' },
                fullNameMaxRule,
              ]}
            >
              <Input autoComplete="name" placeholder="Örn: Ahmet Yılmaz" autoFocus />
            </Form.Item>
          </Col>
          <Col xs={24} sm={12}>
            <Form.Item
              label="E-posta"
              name="email"
              rules={[
                { required: true, message: 'E-posta zorunludur.' },
                { type: 'email', message: 'Geçerli bir e-posta adresi girin.' },
                { max: 255, message: 'E-posta en fazla 255 karakter olabilir.' },
              ]}
            >
              <Input autoComplete="email" placeholder="ornek@firma.com" />
            </Form.Item>
          </Col>
          <Col xs={24} sm={12}>
            <Form.Item
              label="Şifre"
              name="password"
              rules={passwordRules}
              // Kural hataları yazarken değil, ilk gönderme denemesinden sonra gösterilir.
              validateTrigger={submitAttempted ? ['onChange', 'onBlur'] : []}
            >
              <Input.Password autoComplete="new-password" />
            </Form.Item>
            <PasswordStrength value={password} showErrors={submitAttempted} />
          </Col>
          <Col xs={24} sm={12}>
            <Form.Item
              label="Şifre Tekrarı"
              name="password_confirm"
              dependencies={['password']}
              rules={confirmRules('password')}
            >
              <Input.Password autoComplete="new-password" placeholder="Şifrenizi tekrar giriniz" />
            </Form.Item>
          </Col>
        </Row>
        <Row gutter={16}>
          <Col xs={24} sm={12}>
            <Form.Item
              label="Telefon (isteğe bağlı)"
              name="phone"
              rules={[{ max: 30, message: 'Telefon en fazla 30 karakter olabilir.' }]}
            >
              <Input autoComplete="tel" placeholder="05xx xxx xx xx" />
            </Form.Item>
          </Col>
          <Col xs={24} sm={12}>
            <Form.Item
              label="Davet kodu (isteğe bağlı)"
              name="invite_code"
              extra="Mağaza size kod verdiyse girin; hesabınız müşteri kaydınıza bağlanır."
              rules={[{ max: 20, message: 'Davet kodu en fazla 20 karakter olabilir.' }]}
            >
              <Input autoComplete="off" placeholder="ABCDE-FGH23" />
            </Form.Item>
          </Col>
        </Row>
        <Form.Item
          name="consent"
          valuePropName="checked"
          rules={[
            {
              validator: (_, value: boolean) =>
                value
                  ? Promise.resolve()
                  : Promise.reject(new Error('Devam etmek için demo sistem olduğunu onaylayın.')),
            },
          ]}
          style={{ marginBottom: 12 }}
        >
          <Checkbox>Demo sistem olduğunu biliyorum, gerçek kişisel veri girmeyeceğim.</Checkbox>
        </Form.Item>
        <Button type="primary" htmlType="submit" block loading={register.isPending || register.isSuccess}>
          Hesap Oluştur
        </Button>
      </Form>
      <Divider style={{ margin: '20px 0 12px' }} />
      <Typography.Paragraph style={{ textAlign: 'center', margin: 0 }}>
        Zaten hesabınız var mı? <Link to="/login">Giriş Yap</Link>
      </Typography.Paragraph>
    </AuthLayout>
  );
}
