import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { ConfigProvider } from 'antd'
import ptBR from 'antd/locale/pt_BR'

import { AuthProvider } from './hooks/AuthContext'
import App from './App'
import './index.css'

const tema = {
  token: {
    colorPrimary: '#2878b8',
    colorSuccess: '#309b72',
    colorWarning: '#d38a37',
    colorError: '#d9534f',
    colorText: '#263c54',
    colorTextSecondary: '#8293a6',
    colorBgLayout: '#f5f7fb',
    colorBorder: '#e5eaf0',
    borderRadius: 8,
    fontFamily: 'Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
  },
  components: {
    Button: {
      controlHeight: 40,
      fontWeight: 600,
    },
    Input: {
      controlHeight: 42,
    },
    Card: {
      borderRadiusLG: 11,
    },
    Menu: {
      itemBorderRadius: 7,
    },
  },
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <ConfigProvider locale={ptBR} theme={tema}>
      <BrowserRouter>
        <AuthProvider>
          <App />
        </AuthProvider>
      </BrowserRouter>
    </ConfigProvider>
  </StrictMode>,
)
