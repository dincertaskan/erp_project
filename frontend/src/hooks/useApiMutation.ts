import { useMutation } from '@tanstack/react-query';
import { App, type FormInstance } from 'antd';
import type { RefObject } from 'react';
import { errorMessage } from '@/api/client';
import { applyServerErrors } from '@/utils/forms';

export interface ApiMutationOptions<TData, TVariables> {
  mutationFn: (variables: TVariables) => Promise<TData>;
  /** Başarıda gösterilecek bildirim; verilmezse gösterilmez (ör. başka sayfaya geçilirken). */
  successMessage?: string | ((data: TData, variables: TVariables) => string);
  onSuccess?: (data: TData, variables: TVariables) => void;
  /** Başarıda da hatada da çalışır (ör. sunucudaki güncel durumu yeniden çekmek). */
  onSettled?: () => void;
  /** Hatayı kendisi gösterirse true döner; o zaman ortak gösterim yapılmaz (ör. eksik stok penceresi). */
  onError?: (error: unknown, variables: TVariables) => boolean | void;
  /** Verilirse sunucunun alan hataları bu formun alanlarının altına yazılır. */
  form?: FormInstance | RefObject<FormInstance | null>;
  /** Alanlara yazılamayan genel hatanın gösterileceği yer; varsayılan sağ üstteki hata bildirimi. */
  showError?: (message: string) => void;
}

const formInstance = (form: ApiMutationOptions<unknown, unknown>['form']) =>
  form && 'current' in form ? form.current : form;

/**
 * Sunucuda veri değiştiren bütün istekler bu kancayla yapılır (PBI-17): başarı ve hata mesajları tek desende.
 *
 * - Başarı: successMessage bildirim olarak gösterilir, sonra onSuccess çalışır.
 * - Hata: önce onError'a sorulur; işlemediyse alan hataları forma yazılır, kalan genel mesaj showError ile
 *   (varsayılan: hata bildirimi) gösterilir.
 *
 * Geri çağrılar mutate düzeyinde verilir: isPending güncellendikten sonra, aynı çizimde çalışırlar; sonuç ekrana
 * gelirken düğmedeki bekleme göstergesi de kalkar. Aynı kanca art arda çağrılırsa yalnızca son çağrınınkiler çalışır.
 *
 * run() hatada reddetmez, başarıyı true/false döner; ModalForm onFinish ve onay penceresi onOk'u için uygundur.
 * Hatanın çağırana ulaşması gerekiyorsa (ör. ShipmentModal hatayı kendi formunda gösterir) mutateAsync kullanılır.
 */
export function useApiMutation<TData = unknown, TVariables = void>(options: ApiMutationOptions<TData, TVariables>) {
  const { message } = App.useApp();
  const { mutationFn, successMessage, onSuccess, onSettled, onError, form, showError } = options;
  const mutation = useMutation<TData, unknown, TVariables>({ mutationFn });

  const callbacks = {
    onSuccess: (data: TData, variables: TVariables) => {
      if (successMessage) {
        message.success(typeof successMessage === 'function' ? successMessage(data, variables) : successMessage);
      }
      onSuccess?.(data, variables);
    },
    onError: (error: unknown, variables: TVariables) => {
      if (onError?.(error, variables) === true) return;
      const target = formInstance(form);
      const general = target ? applyServerErrors(target, error) : errorMessage(error);
      if (!general) return;
      if (showError) showError(general);
      else message.error(general);
    },
    onSettled: () => onSettled?.(),
  };

  const mutate = (variables: TVariables) => mutation.mutate(variables, callbacks);
  const mutateAsync = (variables: TVariables) => mutation.mutateAsync(variables, callbacks);
  const run = (variables: TVariables) =>
    mutateAsync(variables).then(
      () => true,
      () => false,
    );

  return { ...mutation, mutate, mutateAsync, run };
}
