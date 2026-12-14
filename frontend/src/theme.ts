import { theme as antdTheme, type ThemeConfig } from 'antd';

export const colors = {
  // Amberp logo paletinin amber tonu; beyaz yazıyla ve beyaz/gri zeminde yazı olarak AA (≥ 4,5:1).
  primary: '#9A5628',
  primaryHover: '#8C4A26',
  primaryActive: '#6E3A1C',
  primarySoft: '#FBF3EC',
  primarySoftBorder: '#EBCFB5',
  /** Logodaki koyu kahve */
  brand: '#562B1A',
  pageBg: '#F1F5F9',
  surface: '#FFFFFF',
  /** Menü ve tablo satırlarının üzerine gelindiğinde */
  surfaceHover: '#F8FAFC',
  border: '#E2E8F0',
  borderStrong: '#CBD5E1',
  tableHeaderBg: '#F8FAFC',
  text: '#0F172A',
  /** Koyu ikincil metin */
  textStrong: '#334155',
  textSecondary: '#475569',
  // Yalnızca süsleyici ikonlar için; metinde AA kontrastı (4,5:1) sağlamaz.
  textMuted: '#94A3B8',
  // Soluk metinler (ör. pasif işlem): beyaz zeminde AA kontrastında (4,8:1); gri sayfa zemininde textSecondary kullanılır.
  textSubtle: '#64748B',
} as const;

/** Koyu tema: birincil düğme zemini beyaz yazıyla, yazı tonu koyu yüzeylerde AA kontrastındadır */
export const darkColors = {
  primary: '#A8622F',
  primaryHover: '#9A5628',
  primaryActive: '#8C4A26',
  /** Bağlantı, seçili menü ve grafik gibi koyu zemindeki amber yazılar */
  primaryText: '#E0A870',
  primaryTextHover: '#ECC291',
  primaryTextActive: '#CC8A58',
  primarySoft: '#3B2A1F',
} as const;

export const fontFamily =
  "'Inter Variable', Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif";

export const theme: ThemeConfig = {
  token: {
    colorPrimary: colors.primary,
    colorPrimaryHover: colors.primaryHover,
    colorPrimaryActive: colors.primaryActive,
    colorSuccess: '#059669',
    colorError: '#DC2626',
    colorWarning: '#D97706',
    // Bilgi rengi durum anlamını korur (mavi); birincil renkten ayrıdır.
    colorInfo: '#2563EB',
    colorLink: colors.primary,
    colorLinkHover: colors.primaryHover,
    colorLinkActive: colors.primaryActive,
    colorText: colors.text,
    colorTextSecondary: colors.textSecondary,
    colorTextDescription: colors.textSubtle,
    colorBorder: colors.borderStrong,
    colorBorderSecondary: colors.border,
    colorBgLayout: colors.pageBg,
    colorBgContainer: colors.surface,
    borderRadius: 8,
    borderRadiusLG: 12,
    borderRadiusSM: 6,
    fontFamily,
    fontSize: 14,
    controlHeight: 36,
    boxShadowTertiary: 'none',
  },
  components: {
    // Typography type="success" / "warning" metin olarak kullanılır; etiket ve düğme renkleri değişmeden
    // yalnızca yazıda AA kontrastına (beyaz zeminde 4,5:1) uyan koyu tonlar.
    Typography: {
      colorSuccess: '#047857',
      colorWarning: '#B45309',
    },
    Table: {
      headerBg: colors.tableHeaderBg,
      headerColor: colors.textSubtle,
      rowHoverBg: colors.surfaceHover,
      rowSelectedBg: colors.primarySoft,
      borderColor: colors.border,
    },
    Layout: {
      headerBg: colors.surface,
      bodyBg: colors.pageBg,
      siderBg: colors.pageBg,
    },
    Card: {
      borderRadiusLG: 12,
      colorBorderSecondary: colors.border,
    },
    Button: {
      borderRadius: 8,
      primaryShadow: 'none',
      defaultShadow: 'none',
      dangerShadow: 'none',
      fontWeight: 500,
    },
    Input: { borderRadius: 8 },
    Select: { borderRadius: 8 },
    Tag: { borderRadiusSM: 6 },
    Statistic: {
      titleFontSize: 14,
    },
    Menu: {
      itemSelectedBg: colors.primarySoft,
      itemSelectedColor: colors.primary,
    },
    Modal: { borderRadiusLG: 16 },
  },
};
export const darkTheme: ThemeConfig = {
  ...theme,
  algorithm: antdTheme.darkAlgorithm,
  token: {
    ...theme.token,
    colorPrimary: darkColors.primary,
    colorPrimaryHover: darkColors.primaryHover,
    colorPrimaryActive: darkColors.primaryActive,
    colorPrimaryText: darkColors.primaryText,
    colorPrimaryTextHover: darkColors.primaryTextHover,
    colorPrimaryTextActive: darkColors.primaryTextActive,
    // Açık renkli durum zeminleri (ör. hata rozeti) üzerindeki yazı koyu kalır; birincil düğme Button'da beyaz yazılır.
    colorTextLightSolid: '#0F172A',
    colorTextTertiary: '#94A3B8',
    colorTextQuaternary: '#94A3B8',
    colorTextPlaceholder: '#94A3B8',
    colorError: '#FCA5A5',
    colorSuccess: '#6EE7B7',
    colorWarning: '#FCD34D',
    colorLink: darkColors.primaryText,
    colorLinkHover: darkColors.primaryTextHover,
    colorLinkActive: darkColors.primaryTextActive,
    colorText: '#F1F5F9',
    colorTextSecondary: '#CBD5E1',
    colorTextDescription: '#94A3B8',
    colorBgLayout: '#0F172A',
    colorBgContainer: '#1E293B',
    colorBgElevated: '#1E293B',
    colorBorder: '#475569',
    colorBorderSecondary: '#334155',
  },
  components: {
    ...theme.components,
    Typography: {
      colorSuccess: '#6EE7B7',
      colorWarning: '#FCD34D',
    },
    Table: {
      headerBg: '#253449',
      headerColor: '#CBD5E1',
      rowHoverBg: '#334155',
      rowSelectedBg: darkColors.primarySoft,
      borderColor: '#334155',
    },
    Layout: {
      headerBg: '#1E293B',
      bodyBg: '#0F172A',
      siderBg: '#0F172A',
    },
    Card: {
      borderRadiusLG: 12,
      colorBorderSecondary: '#334155',
    },
    Button: {
      ...theme.components?.Button,
      primaryColor: '#FFFFFF',
    },
    Menu: {
      itemSelectedBg: darkColors.primarySoft,
      itemSelectedColor: darkColors.primaryText,
    },
    Tabs: {
      itemSelectedColor: darkColors.primaryText,
      itemHoverColor: darkColors.primaryTextHover,
      itemActiveColor: darkColors.primaryTextActive,
      inkBarColor: darkColors.primaryText,
    },
    Pagination: {
      itemActiveColor: darkColors.primaryText,
      itemActiveColorHover: darkColors.primaryTextHover,
    },
  },
};
