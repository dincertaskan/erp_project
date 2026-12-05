import { Alert, Button, Divider, Form, Input, Typography } from 'antd';
import { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useAuth } from '@/auth/useAuth';
import { AuthLayout } from './AuthLayout';
import { registeredEmailFrom } from './loginState';
import { useApiMutation } from '@/hooks/useApiMutation';
import { usePageTitle } from '@/hooks/usePageTitle';

interface LoginForm {
  email: string;
  password: string;
}

/** E-01 Giriş. Başarılı girişte yönlendirmeyi PublicOnly koruması yapar. */
export function LoginPage() {
  usePageTitle('Giriş Yap');
  const { login, sessionExpired } = useAuth();
  const location = useLocation();
  const registeredEmail = registeredEmailFrom(location.state);
  const [form] = Form.useForm<LoginForm>();
  const [error, setError] = useState<string | null>(null);

  const signIn = useApiMutation({
    mutationFn: (values: LoginForm) => login(values.email, values.password),
    form,
    showError: setError,
  });

  const onFinish = (values: LoginForm) => {
    setError(null);
    signIn.mutate(values);
  };

  let notice = null;
  if (sessionExpired) {
    notice = (
      <Alert
        type="warning"
        showIcon
        message="Oturumunuzun süresi doldu"
        description="Devam etmek için lütfen tekrar giriş yapın."
        style={{ marginBottom: 16 }}
      />
    );
  } else if (registeredEmail) {
    notice = (
      <Alert
        type="success"
        showIcon
        message="Hesabınız oluşturuldu"
        description="Şimdi giriş yapabilirsiniz."
        style={{ marginBottom: 16 }}
      />
    );
  }

  return (
    <AuthLayout title="Akıllı ERP'ye Giriş" subtitle="Hesabınıza giriş yapın" notice={notice}>
      {error ? <Alert type="error" showIcon message={error} style={{ marginBottom: 16 }} /> : null}
      <Form
        form={form}
        layout="vertical"
        requiredMark={false}
        initialValues={{ email: registeredEmail ?? '', password: '' }}
        onFinish={onFinish}
        onValuesChange={() => setError(null)}
      >
        <Form.Item
          label="E-posta"
          name="email"
          rules={[
            { required: true, message: 'E-posta zorunludur.' },
            { type: 'email', message: 'Geçerli bir e-posta adresi girin.' },
          ]}
        >
          <Input autoComplete="email" placeholder="ornek@firma.com" autoFocus={!registeredEmail} />
        </Form.Item>
        <Form.Item label="Şifre" name="password" rules={[{ required: true, message: 'Şifre zorunludur.' }]}>
          <Input.Password autoComplete="current-password" autoFocus={Boolean(registeredEmail)} />
        </Form.Item>
        <Button type="primary" htmlType="submit" block loading={signIn.isPending || signIn.isSuccess}>
          Giriş Yap
        </Button>
      </Form>
      <Divider style={{ margin: '24px 0 16px' }} />
      <Typography.Paragraph style={{ textAlign: 'center', margin: 0 }}>
        Hesabınız yok mu? <Link to="/register">Kayıt Ol</Link>
      </Typography.Paragraph>
    </AuthLayout>
  );
}
