import { fireEvent, screen, waitFor } from '@testing-library/react';
import { Button, Form, Input } from 'antd';
import { useState } from 'react';
import { vi } from 'vitest';
import { ApiError } from '@/api/client';
import { renderRoutes } from '@/test/render';
import { useApiMutation, type ApiMutationOptions } from './useApiMutation';

type Options = Partial<ApiMutationOptions<string, string>>;

function Harness({ options, withForm = false }: { options: Options; withForm?: boolean }) {
  const [form] = Form.useForm();
  const [result, setResult] = useState('');
  const mutation = useApiMutation<string, string>({
    mutationFn: async () => 'ok',
    ...options,
    ...(withForm ? { form } : {}),
  });
  return (
    <Form form={form} initialValues={{ email: '' }}>
      <Form.Item name="email" label="E-posta">
        <Input />
      </Form.Item>
      <Button onClick={async () => setResult(String(await mutation.run('girdi')))}>Çalıştır</Button>
      <span data-testid="result">{result}</span>
    </Form>
  );
}

function renderHarness(options: Options, withForm = false) {
  renderRoutes([{ path: '/', element: <Harness options={options} withForm={withForm} /> }], '/');
  fireEvent.click(screen.getByRole('button', { name: 'Çalıştır' }));
}

const conflict = new ApiError(409, 'CONFLICT', 'Kayıt değişti.');

it('shows the success message and runs onSuccess with the data and variables', async () => {
  const onSuccess = vi.fn();
  renderHarness({ successMessage: (data, input) => `Kaydedildi: ${data}/${input}`, onSuccess });

  expect(await screen.findByText('Kaydedildi: ok/girdi')).toBeInTheDocument();
  expect(onSuccess).toHaveBeenCalledWith('ok', 'girdi');
  expect(screen.getByTestId('result')).toHaveTextContent('true');
});

it('shows the server message as an error notification and run resolves to false', async () => {
  const onSettled = vi.fn();
  renderHarness({ mutationFn: () => Promise.reject(conflict), onSettled });

  expect(await screen.findByText('Kayıt değişti.')).toBeInTheDocument();
  await waitFor(() => expect(screen.getByTestId('result')).toHaveTextContent('false'));
  expect(onSettled).toHaveBeenCalledOnce();
});

it('falls back to a generic message for non-API errors', async () => {
  renderHarness({ mutationFn: () => Promise.reject(new Error('network')) });

  expect(await screen.findByText('İşlem sırasında bir hata oluştu.')).toBeInTheDocument();
});

it('skips the shared error display when onError handles the error', async () => {
  const onError = vi.fn(() => true);
  renderHarness({ mutationFn: () => Promise.reject(conflict), onError });

  await waitFor(() => expect(screen.getByTestId('result')).toHaveTextContent('false'));
  expect(onError).toHaveBeenCalledWith(conflict, 'girdi');
  expect(screen.queryByText('Kayıt değişti.')).not.toBeInTheDocument();
});

it('writes field errors under the form fields and sends the rest to showError', async () => {
  const showError = vi.fn();
  const error = new ApiError(422, 'VALIDATION_ERROR', 'Bazı alanlar hatalı.', [
    { field: 'email', message: 'Bu e-posta kullanılıyor.' },
    { field: 'unknown', message: 'Formda olmayan alan' },
  ]);
  renderHarness({ mutationFn: () => Promise.reject(error), showError }, true);

  expect(await screen.findByText('Bu e-posta kullanılıyor.')).toBeInTheDocument();
  expect(showError).toHaveBeenCalledWith('Bazı alanlar hatalı.');
});

it('shows nothing extra when every error belongs to a form field', async () => {
  const showError = vi.fn();
  const error = new ApiError(422, 'VALIDATION_ERROR', 'Bazı alanlar hatalı.', [
    { field: 'email', message: 'Bu e-posta kullanılıyor.' },
  ]);
  renderHarness({ mutationFn: () => Promise.reject(error), showError }, true);

  expect(await screen.findByText('Bu e-posta kullanılıyor.')).toBeInTheDocument();
  expect(showError).not.toHaveBeenCalled();
});
