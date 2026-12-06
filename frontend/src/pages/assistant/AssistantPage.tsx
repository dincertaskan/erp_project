import { RobotOutlined, SendOutlined, WarningOutlined } from '@ant-design/icons';
import {
  Alert,
  Button,
  Card,
  Col,
  Input,
  Row,
  Space,
  Statistic,
  Table,
  Tag,
  Typography,
} from 'antd';
import type { ColumnsType } from 'antd/es/table';
import { useState } from 'react';
import {
  confirmAssistantQuery,
  sendAssistantQuery,
  type AssistantQueryResponse,
} from '@/api/assistant';
import { ApiError } from '@/api/client';
import { usePageTitle } from '@/hooks/usePageTitle';

const SAMPLE_QUERIES = [
  'Genel stok ?zeti nedir?',
  'Kritik stoktaki ?r?nleri listele',
  'Hangi kategoride gelecek ay stoksuz kalabiliriz?',
  'Son 30 g?n?n sat?? raporu nedir?',
  'Kritik ?r?nler i?in sipari? tasla?? olu?tur',
];

function extractScalarMetrics(data: Record<string, unknown>): Array<[string, string | number]> {
  return Object.entries(data)
    .filter(([, v]) => typeof v === 'string' || typeof v === 'number')
    .map(([k, v]) => [k, v as string | number]);
}

function extractFirstRowArray(
  data: Record<string, unknown>,
): Array<Record<string, unknown>> | null {
  for (const val of Object.values(data)) {
    if (Array.isArray(val) && val.length > 0 && typeof val[0] === 'object' && val[0] !== null) {
      return val as Array<Record<string, unknown>>;
    }
  }
  return null;
}

function buildDynamicColumns(rows: Array<Record<string, unknown>>): ColumnsType<Record<string, unknown>> {
  const keys = Array.from(new Set(rows.flatMap((r) => Object.keys(r)))).slice(0, 6);
  return keys.map((key) => ({
    title: key,
    dataIndex: key,
    key,
    render: (val: unknown) =>
      val === null || val === undefined
        ? '-'
        : typeof val === 'object'
          ? JSON.stringify(val)
          : String(val),
  }));
}

export function AssistantPage() {
  usePageTitle('ERP Asistan?');

  const [query, setQuery] = useState('');
  const [lastQuery, setLastQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [result, setResult] = useState<AssistantQueryResponse | null>(null);

  async function handleAsk(promptText?: string) {
    const trimmed = (promptText ?? query).trim();
    if (!trimmed) return;

    setLoading(true);
    setErrorMsg(null);
    setLastQuery(trimmed);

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

  async function handleConfirm() {
    if (!result) return;
    setConfirming(true);
    setErrorMsg(null);
    try {
      const confirmed = await confirmAssistantQuery(result.tool, lastQuery || query || result.tool);
      setResult(confirmed);
    } catch (err) {
      if (err instanceof ApiError) {
        setErrorMsg(err.message);
      } else {
        setErrorMsg('Onay i?lemi s?ras?nda hata olu?tu.');
      }
    } finally {
      setConfirming(false);
    }
  }

  const dataObj = result?.data ?? null;
  const metrics = dataObj ? extractScalarMetrics(dataObj) : [];
  const tableRows = dataObj ? extractFirstRowArray(dataObj) : null;
  const tableColumns = tableRows ? buildDynamicColumns(tableRows) : [];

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
            Stok ?zeti, kritik stoklar, hareketler, tahminler ve sat?? raporlar? hakk?nda do?al T?rk?e soru
            sorabilirsiniz. Veri de?i?tiren i?lemler do?rudan ?al??t?r?lmaz ve onay ister.
          </Typography.Text>

          <Space.Compact style={{ width: '100%' }}>
            <Input
              placeholder="?rn: Gelecek ay hangi kategoride stoksuz kalabiliriz?"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onPressEnter={() => void handleAsk()}
              disabled={loading || confirming}
            />
            <Button
              type="primary"
              icon={<SendOutlined />}
              loading={loading}
              disabled={confirming}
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
                disabled={loading || confirming}
              >
                {sample}
              </Button>
            ))}
          </Space>
        </Space>
      </Card>

      {errorMsg && <Alert type="error" showIcon message={errorMsg} />}

      {result && (
        <Card
          title={
            <Space>
              <span>Yan?t</span>
              <Tag>{result.tool}</Tag>
              <Tag
                color={
                  result.requires_confirmation
                    ? 'gold'
                    : result.status === 'confirmed'
                      ? 'blue'
                      : 'green'
                }
              >
                {result.status}
              </Tag>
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
                message="Bu aksiyon onay gerektirir"
                description={
                  <Space direction="vertical" size="small">
                    <span>??lem onays?z ?al??t?r?lmad?. Onaylamak istiyor musunuz?</span>
                    <Button
                      type="primary"
                      size="small"
                      loading={confirming}
                      onClick={() => void handleConfirm()}
                    >
                      ??lemi Onayla
                    </Button>
                  </Space>
                }
              />
            )}

            {metrics.length > 0 && (
              <Row gutter={[16, 16]}>
                {metrics.map(([label, val]) => (
                  <Col xs={12} sm={8} md={6} key={label}>
                    <Card size="small">
                      <Statistic title={label} value={val} />
                    </Card>
                  </Col>
                ))}
              </Row>
            )}

            {tableRows && (
              <Table
                size="small"
                rowKey={(_, idx) => String(idx)}
                dataSource={tableRows}
                columns={tableColumns}
                pagination={{ pageSize: 8 }}
                scroll={{ x: true }}
              />
            )}
          </Space>
        </Card>
      )}
    </Space>
  );
}
