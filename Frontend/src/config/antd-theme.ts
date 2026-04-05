import { ThemeConfig } from 'antd';

/**
 * Ant Design 테마 설정
 * WONJourney 디자인 시스템과 통합
 */
export const antdTheme: ThemeConfig = {
  token: {
    // Primary Color (기존 brand-main과 통일)
    colorPrimary: '#487AFF',
    colorSuccess: '#10b981',
    colorWarning: '#f59e0b',
    colorError: '#d4183d',
    colorInfo: '#487AFF',
    
    // Border Radius
    borderRadius: 10, // 0.625rem = 10px
    
    // Font
    fontFamily: '"Noto Sans KR", Wooridaum',
    
    // Background
    colorBgContainer: '#ffffff',
    colorBgElevated: '#f8fafc',
    colorBgLayout: '#E9ECF6',
    
    // Text
    colorText: '#0f172a',
    colorTextSecondary: '#717182',
    
    // Border
    colorBorder: 'rgba(0, 0, 0, 0.115)',
    colorBorderSecondary: 'rgba(0, 0, 0, 0.08)',
    
    // Shadow
    boxShadow: '0 6px 20px rgba(0, 0, 0, 0.06)',
    boxShadowSecondary: '0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -2px rgba(0, 0, 0, 0.1)',
  },
  
  components: {
    // Button
    Button: {
      borderRadius: 10,
      controlHeight: 40,
      fontWeight: 500,
    },
    
    // Card
    Card: {
      borderRadius: 10,
      paddingLG: 24,
    },
    
    // Input
    Input: {
      borderRadius: 10,
      controlHeight: 40,
    },
    
    // Select
    Select: {
      borderRadius: 10,
      controlHeight: 40,
      fontSize: 16,
      fontFamily: '"Noto Sans KR", Wooridaum',
      colorText: '#0f172a',
      colorTextPlaceholder: '#717182',
      colorBorder: 'rgba(0, 0, 0, 0.115)',
      colorPrimaryHover: '#6D95FF',
      colorPrimary: '#487AFF',
      colorBgContainer: '#ffffff',
      colorBgElevated: '#f8fafc',
      boxShadow: '0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -4px rgba(0, 0, 0, 0.1)',
      optionSelectedBg: '#eff6ff',
      optionActiveBg: '#f8fafc',
      optionPadding: '8px 12px',
    },
    
    // Modal
    Modal: {
      borderRadius: 10,
    },
    
    // Drawer
    Drawer: {
      borderRadius: 10,
    },
    
    // Table
    Table: {
      borderRadius: 10,
    },
    
    // Tabs
    Tabs: {
      borderRadius: 10,
    },
  },
};

// 다크 모드 테마
export const antdDarkTheme: ThemeConfig = {
  ...antdTheme,
  token: {
    ...antdTheme.token,
    colorBgContainer: '#1c1f26',
    colorBgElevated: '#23252b',
    colorBgLayout: '#0f1117',
    colorText: '#e5e7eb',
    colorTextSecondary: '#667084',
    colorBorder: 'rgba(255, 255, 255, 0.08)',
    colorBorderSecondary: 'rgba(255, 255, 255, 0.05)',
  },
};

