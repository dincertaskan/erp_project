import { RobotOutlined, SendOutlined, WarningOutlined } from '@ant-design/icons';
import { Alert, Button, Card, Input, Space, Tag, Typography } from 'antd';
import { useState } from 'react';
import { sendAssistantQuery, type AssistantQueryResponse } from '@/api/assistant';
import { ApiError } from '@/api/client';
import { usePageTitle } from '@/hooks/usePageTitle';

const SAMPLE_QUERIES = [
  'Genel stok ?zeti nedir?',
  'Kritik stoktaki ?r?nleri listele',
  'Hangi kategoride gelecek ay stoksuz kalabiliriz?',
  'Son 30 g?n?n sat?? raporu nedir?',
  'Kritik ?r?nler i?in sipari? tasla?? olu?tur',
];

export function AssistantPage() {
  usePageTitle('ERP Asistan?');

  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [result, setResult] = useState<AssistantQueryResponse | null>(null);
  const [confirmedNote, setConfirmedNote] = useState<string | null>(null);

  async function handleAsk(promptText?: string) {
    const trimmed = (promptText ?? query).trim();
    if (!trimmed) return;

    setLoading(true);
    setErrorMsg(null);
    setConfirmedNote(null);

    try {
      const res = await sendAssistantQuery(trimmed);
      setResult(res);
    } catch (err) {
      setResult(null);
      if (err instanceof ApiError) {
        setErrorMsg(err.message);
      } else {
        setErrorMsg('Asistan sorgusu s?ras?nda beklenmeyen bir hata olu?tu.');
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <Space direction="vertical" size="large" style={{ width: '100%' }}>
      <Card>
        <Space direction="vertical" size="middle" style={{ width: '100%' }}>
          <Space align="center">
            <RobotOutlined style={{ fontSize: 22 }} />
            <Typography.Title level={4} style={{ margin: 0 }}>
              Do?al Dil ERP Asistan?
            </Typography.Title>
            <Tag color="blue">Salt Okunur Sorgu + Onay Korumas?</Tag>
          </Space>

          <Typography.Text type="secondary">
            Stok ?zeti, kritik stoklar, hareketler, tahminler ve sat?? raporlar? hakk?nda plain T?rk?e soru
            sorabilirsiniz. Veri de?i?tiren i?lemler do?rudan ?al??t?r?lmaz ve onay ister.
          </Typography.Text>

          <Space.Compact style={{ width: '100%' }}>
            <Input
              placeholder="?rn: Gelecek ay hangi kategoride stoksuz kalabiliriz?"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onPressEnter={() => void handleAsk()}
              disabled={loading}
            />
            <Button
              type="primary"
              icon={<SendOutlined />}
              loading={loading}
              onClick={() => void handleAsk()}
            >
              Sor
            </Button>
          </Space.Compact>

          <Space wrap size={[8, 8]}>
            {SAMPLE_QUERIES.map((sample) => (
              <Button
                key={sample}
                size="small"
                onClick={() => {
                  setQuery(sample);
                  void handleAsk(sample);
                }}
                disabled={loading}
              >
                {sample}
              </Button>
            ))}
          </Space>
        </Space>
      </Card>

      {errorMsg && <Alert type="error" showIcon message={errorMsg} />}

      {confirmedNote && <Alert type="success" showIcon message={confirmedNote} />}

      {result && (
        <Card
          title={
            <Space>
              <span>Yan?t</span>
              <Tag>{result.tool}</Tag>
              <Tag color={result.requires_confirmation ? 'gold' : 'green'}>{result.status}</Tag>
            </Space>
          }
        >
          <Space direction="vertical" size="middle" style={{ width: '100%' }}>
            <Typography.Paragraph style={{ margin: 0 }}>{result.message}</Typography.Paragraph>

            {result.requires_confirmation && (
              <Alert
                type="warning"
                showIcon
                icon={<WarningOutlined />}
                message="Bu aksiyon sistem verisini etkileyebilir"
                description={
                  <Space direction="vertical" size="small">
                    <span>??lem onays?z ?al??t?r?lmad?. Devam etmek istiyor musunuz?</span>
                    <Button
                      type="primary"
                      size="small"
                      onClick={() =>
                        setConfirmedNote(
                          `Onay kayd? al?nd? (${result.tool}). Aksiyon y?r?tme ad?m? i?in ilgili mod?l? kullanabilirsiniz.`
                        )
                      }
                    >
                      ??lemi Onayla
                    </Button>
                  </Space>
                }
              />
            )}

            {result.data !== null && (
              <pre
                style={{
                  margin: 0,
                  padding: 12,
                  borderRadius: 6,
                  overflowX: 'auto',
                  fontSize: 12,
                }}
              >
                {JSON.stringify(result.data, null, 2)}
              </pre>
            )}
          </Space>
        </Card>
      )}
    </Space>
  );
}
