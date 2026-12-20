import { CameraOutlined } from '@ant-design/icons';
import { Alert, Button, Input, Modal, Space, Typography, type InputRef } from 'antd';
import { useCallback, useEffect, useRef, useState } from 'react';

interface BarcodeDetectorResult {
  rawValue?: string;
}

interface BarcodeDetectorInstance {
  detect: (source: HTMLVideoElement) => Promise<BarcodeDetectorResult[]>;
}

interface BarcodeDetectorConstructor {
  new (options?: { formats?: string[] }): BarcodeDetectorInstance;
}

interface BarcodeScannerModalProps {
  open: boolean;
  onClose: () => void;
  onDetected: (code: string) => void;
}

/** starting: izin bekleniyor; ready: görüntü geliyor; unavailable: kamera yok, izin yok ya da açılamadı */
type CameraState = 'starting' | 'ready' | 'unavailable';

const MANUAL_HINT = 'Barkodu elle yazıp Ara’ya basın.';

const cameraUnavailableMessages = {
  unsupported: `Kamera kullanılamıyor: bu tarayıcı ya da bağlantı kamerayı desteklemiyor. ${MANUAL_HINT}`,
  denied: `Kamera izni verilmedi. ${MANUAL_HINT}`,
  failed: `Kamera açılamadı. ${MANUAL_HINT}`,
  noDetector: `Bu tarayıcı kamerayla barkod okumayı desteklemiyor. ${MANUAL_HINT}`,
} as const;

/** Kamera yalnızca güvenli bağlamda (https ya da localhost) ve getUserMedia destekleniyorsa açılabilir. */
function cameraSupported(): boolean {
  return window.isSecureContext !== false && typeof navigator.mediaDevices?.getUserMedia === 'function';
}

function isPermissionError(err: unknown): boolean {
  const name = (err as { name?: string } | null)?.name;
  return name === 'NotAllowedError' || name === 'SecurityError' || name === 'PermissionDeniedError';
}

export function BarcodeScannerModal({ open, onClose, onDetected }: BarcodeScannerModalProps) {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const manualInputRef = useRef<InputRef | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [manualCode, setManualCode] = useState('');
  const [cameraState, setCameraState] = useState<CameraState>('starting');

  const stopCameraTracks = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
  }, []);

  const handleClose = useCallback(() => {
    stopCameraTracks();
    setCameraState('starting');
    setErrorMessage(null);
    setManualCode('');
    onClose();
  }, [onClose, stopCameraTracks]);

  const handleCodeFound = useCallback(
    (raw: string) => {
      const cleaned = raw.trim();
      if (!cleaned) return;
      stopCameraTracks();
      setCameraState('starting');
      setErrorMessage(null);
      setManualCode('');
      onDetected(cleaned);
    },
    [onDetected, stopCameraTracks],
  );

  useEffect(() => {
    if (!open) {
      stopCameraTracks();
      return;
    }

    let cancelled = false;
    let frameId = 0;

    const markUnavailable = (message: string) => {
      if (cancelled) return;
      stopCameraTracks();
      setCameraState('unavailable');
      setErrorMessage(message);
    };

    const startCamera = async () => {
      if (!cameraSupported()) {
        markUnavailable(cameraUnavailableMessages.unsupported);
        return;
      }
      // Barkod algılama yoksa kamera görüntüsü işe yaramaz; izin istemeden doğrudan elle girişe geçilir.
      const Detector = (window as unknown as { BarcodeDetector?: BarcodeDetectorConstructor }).BarcodeDetector;
      if (!Detector) {
        markUnavailable(cameraUnavailableMessages.noDetector);
        return;
      }
      setCameraState('starting');

      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: { ideal: 'environment' } },
          audio: false,
        });

        if (cancelled) {
          stream.getTracks().forEach((track) => track.stop());
          return;
        }

        streamRef.current = stream;
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          await videoRef.current.play?.();
        }
        if (cancelled) return;

        setCameraState('ready');
        setErrorMessage(null);

        const detector = new Detector({
          formats: ['code_128', 'code_39', 'ean_13', 'ean_8', 'upc_a', 'upc_e', 'qr_code'],
        });

        const tick = async () => {
          if (cancelled || !videoRef.current) return;
          try {
            if (videoRef.current.readyState >= 2) {
              const results = await detector.detect(videoRef.current);
              const first = results[0]?.rawValue?.trim();
              if (first) {
                handleCodeFound(first);
                return;
              }
            }
          } catch {
            // Kare okunamadığında döngüyü sürdür
          }
          frameId = window.requestAnimationFrame(tick);
        };

        frameId = window.requestAnimationFrame(tick);
      } catch (err) {
        markUnavailable(isPermissionError(err) ? cameraUnavailableMessages.denied : cameraUnavailableMessages.failed);
      }
    };

    void startCamera();

    return () => {
      cancelled = true;
      if (frameId) window.cancelAnimationFrame(frameId);
      stopCameraTracks();
    };
  }, [handleCodeFound, open, stopCameraTracks]);

  const cameraUnavailable = cameraState === 'unavailable';

  // Kamera kullanılamıyorsa elle giriş kutusu odaklı gelir.
  useEffect(() => {
    if (open && cameraUnavailable) manualInputRef.current?.focus();
  }, [open, cameraUnavailable]);

  return (
    <Modal
      open={open}
      title="Kamerayla Barkod / SKU Tara"
      onCancel={handleClose}
      footer={[
        <Button key="close" onClick={handleClose}>
          Kapat
        </Button>,
      ]}
      destroyOnHidden
    >
      <Space direction="vertical" size={12} style={{ width: '100%' }}>
        {errorMessage ? <Alert type={cameraUnavailable ? 'info' : 'warning'} showIcon message={errorMessage} /> : null}

        {cameraUnavailable ? null : (
          <div
            data-testid="camera-preview"
            style={{
              background: '#111',
              borderRadius: 8,
              overflow: 'hidden',
              minHeight: 200,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            <video
              ref={videoRef}
              playsInline
              muted
              style={{
                width: '100%',
                maxHeight: 280,
                objectFit: 'cover',
                display: cameraState === 'ready' ? 'block' : 'none',
              }}
            />
            {cameraState === 'ready' ? null : (
              <Typography.Text style={{ color: '#fff', padding: 16 }}>
                <CameraOutlined style={{ marginRight: 8 }} />
                Kamera açılıyor…
              </Typography.Text>
            )}
          </div>
        )}

        <div>
          <label
            htmlFor="barcode-manual-code"
            className={cameraUnavailable ? 'barcode-manual-label' : 'barcode-manual-label barcode-manual-label--muted'}
          >
            {cameraUnavailable ? 'Barkodu elle yazın' : 'Barkod / SKU Kodu (manuel veya okuyucu ile)'}
          </label>
          <Space.Compact style={{ width: '100%' }}>
            <Input
              id="barcode-manual-code"
              ref={manualInputRef}
              placeholder="Örn: ELK-0001"
              value={manualCode}
              onChange={(e) => setManualCode(e.target.value)}
              onPressEnter={() => handleCodeFound(manualCode)}
            />
            <Button type="primary" onClick={() => handleCodeFound(manualCode)}>
              Ara
            </Button>
          </Space.Compact>
        </div>
      </Space>
    </Modal>
  );
}
