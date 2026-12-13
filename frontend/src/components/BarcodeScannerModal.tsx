import { CameraOutlined } from '@ant-design/icons';
import { Alert, Button, Input, Modal, Space, Typography } from 'antd';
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

export function BarcodeScannerModal({ open, onClose, onDetected }: BarcodeScannerModalProps) {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [manualCode, setManualCode] = useState('');
  const [cameraReady, setCameraReady] = useState(false);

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
    setCameraReady(false);
    setErrorMessage(null);
    setManualCode('');
    onClose();
  }, [onClose, stopCameraTracks]);

  const handleCodeFound = useCallback(
    (raw: string) => {
      const cleaned = raw.trim();
      if (!cleaned) return;
      stopCameraTracks();
      setCameraReady(false);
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

    const startCamera = async () => {
      if (!navigator.mediaDevices?.getUserMedia) {
        if (!cancelled) {
          setCameraReady(false);
          setErrorMessage(
            'Bu tarayıcıda kamera erişimi desteklenmiyor. SKU veya barkodu aşağıdan girebilir veya arama kutusunu kullanabilirsiniz.',
          );
        }
        return;
      }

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

        setCameraReady(true);
        setErrorMessage(null);

        const Detector = (window as unknown as { BarcodeDetector?: BarcodeDetectorConstructor }).BarcodeDetector;
        if (!Detector) {
          setErrorMessage(
            'Tarayıcı otomatik barkod algılamayı desteklemiyor; barkodu/SKU kodunu aşağıdan okutabilir veya yazabilirsiniz.',
          );
          return;
        }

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
      } catch {
        if (!cancelled) {
          setCameraReady(false);
          setErrorMessage(
            'Kamera başlatılamadı veya izin verilmedi. Arama kutusunu veya manuel SKU girişini kullanabilirsiniz.',
          );
        }
      }
    };

    void startCamera();

    return () => {
      cancelled = true;
      if (frameId) window.cancelAnimationFrame(frameId);
      stopCameraTracks();
    };
  }, [handleCodeFound, open, stopCameraTracks]);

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
        {errorMessage ? <Alert type="warning" showIcon message={errorMessage} /> : null}

        <div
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
            style={{ width: '100%', maxHeight: 280, objectFit: 'cover', display: cameraReady ? 'block' : 'none' }}
          />
          {!cameraReady ? (
            <Typography.Text style={{ color: '#fff', padding: 16 }}>
              <CameraOutlined style={{ marginRight: 8 }} />
              Kamera önizlemesi aktif değil
            </Typography.Text>
          ) : null}
        </div>

        <div>
          <Typography.Text type="secondary" style={{ display: 'block', marginBottom: 6 }}>
            Barkod / SKU Kodu (manuel veya okuyucu ile)
          </Typography.Text>
          <Space.Compact style={{ width: '100%' }}>
            <Input
              placeholder="Örn: ELK-0001"
              value={manualCode}
              onChange={(e) => setManualCode(e.target.value)}
              onPressEnter={() => handleCodeFound(manualCode)}
            />
            <Button type="primary" onClick={() => handleCodeFound(manualCode)}>
              Bul
            </Button>
          </Space.Compact>
        </div>
      </Space>
    </Modal>
  );
}
