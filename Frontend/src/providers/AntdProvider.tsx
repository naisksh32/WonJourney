import { ConfigProvider } from 'antd';
import { antdTheme } from '@/config/antd-theme';
import { useMemo } from 'react';

interface AntdProviderProps {
  children: React.ReactNode;
  darkMode?: boolean;
}

export default function AntdProvider({ children, darkMode = false }: AntdProviderProps) {
  const theme = useMemo(() => {
    return darkMode ? antdTheme : antdTheme; // 다크 모드 테마는 나중에 추가
  }, [darkMode]);

  return (
    <ConfigProvider
      theme={theme}
      // 한국어 로케일 설정
      locale={undefined} // 필요시 antd/locale/ko_KR 추가
    >
      {children}
    </ConfigProvider>
  );
}

