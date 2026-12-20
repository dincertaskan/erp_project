import { PageContainer } from '@ant-design/pro-components';
import { Alert, Button, Card, Form, Input, Space } from 'antd';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQueryClient } from '@tanstack/react-query';
import { api, tokenStorage } from '@/api/client';
import type { TokenResponse } from '@/api/types';
import { PasswordStrength } from '@/components/PasswordStrength';
import { confirmRules, passwordRules } from '@/utils/password';
import { useApiMutation } from '@/hooks/useApiMutation';
import { usePageTitle } from '@/hooks/usePageTitle';
import { queryKeys } from '@/api/queryKeys';

interface PasswordForm {
  current_password: string;
  new_password: string;
  new_password_confirm: string;
}

/** E-04 Şifre Değiştir */
export function ChangePasswordPage() {
  usePageTitle('Şifre Değiştir');
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [form] = Form.useForm<PasswordForm>();
  const newPassword = Form.useWatch('new_password', form);
  const [error, setError] = useState<string | null>(null);
  // Şifre kurallarındaki kırmızı çarpılar yalnızca gönderme denemesinden sonra görünür.
  const [submitAttempted, setSubmitAttempted] = useState(false);

  const change = useApiMutation({
    mutationFn: async ({ current_password, new_password }: PasswordForm) =>
      (await api.post<TokenResponse>('/auth/me/password', { current_password, new_password })).data,
    successMessage: 'Şifreniz güncellendi. Diğer cihazlardaki oturumlarınız kapatıldı.',
    onSuccess: (data) => {
      // Şifre değişince sunucu tüm eski token'ları geçersiz kılar; bu oturum yanıttaki yeni token'la sürer.
      tokenStorage.set(data.access_token);
      queryClient.setQueryData(queryKeys.auth.me, data.user);
      form.resetFields();
      setSubmitAttempted(false);
    },
    form,
    showError: setError,
  });

  const onFinish = (values: PasswordForm) => {
    setError(null);
    change.mutate(values);
  };

  return (
    <PageContainer title="Şifre Değiştir" onBack={() => navigate('/profile')}>
      <Card style={{ maxWidth: 520 }}>
        {error ? <Alert type="error" showIcon message={error} style={{ marginBottom: 16 }} /> : null}
        <Form
          form={form}
          layout="vertical"
          requiredMark={false}
          onFinish={onFinish}
          onFinishFailed={() => setSubmitAttempted(true)}
          onValuesChange={() => setError(null)}
        >
          <Form.Item
            label="Mevcut Şifre"
            name="current_password"
            rules={[{ required: true, message: 'Mevcut şifre zorunludur.' }]}
          >
            <Input.Password autoComplete="current-password" />
          </Form.Item>
          <Form.Item
            label="Yeni Şifre"
            name="new_password"
            dependencies={['current_password']}
            // Kural hataları yazarken değil, ilk gönderme denemesinden sonra gösterilir.
            validateTrigger={submitAttempted ? ['onChange', 'onBlur'] : []}
            rules={[
              ...passwordRules,
              ({ getFieldValue }) => ({
                validator: (_, value: string | undefined) =>
                  value && value === getFieldValue('current_password')
                    ? Promise.reject(new Error('Yeni şifre mevcut şifreyle aynı olamaz.'))
                    : Promise.resolve(),
              }),
            ]}
          >
            <Input.Password autoComplete="new-password" />
          </Form.Item>
          <PasswordStrength value={newPassword} showErrors={submitAttempted} />
          <Form.Item
            label="Yeni Şifre Tekrarı"
            name="new_password_confirm"
            dependencies={['new_password']}
            rules={confirmRules('new_password')}
          >
            <Input.Password autoComplete="new-password" />
          </Form.Item>
          <Space style={{ display: 'flex', justifyContent: 'flex-end' }}>
            <Button onClick={() => navigate('/profile')}>Vazgeç</Button>
            <Button type="primary" htmlType="submit" loading={change.isPending}>
              Şifreyi Güncelle
            </Button>
          </Space>
        </Form>
      </Card>
    </PageContainer>
  );
}
