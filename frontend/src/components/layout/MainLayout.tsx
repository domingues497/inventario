import { useMemo, useState, type ReactNode } from 'react'
import { Outlet, useLocation, useNavigate } from 'react-router-dom'
import {
  LayoutDashboard,
  ClipboardList,
  Building2,
  ScanBarcode,
  RefreshCcw,
  FileBarChart,
  ScanLine,
  Menu,
  LogOut,
  Boxes,
  ChevronRight,
  UserRound,
  Users,
  KeyRound,
  MonitorSmartphone,
  Clock,
  Search,
} from 'lucide-react'
import { Avatar, Dropdown, Layout, Menu as AntMenu, Button, Grid, message } from 'antd'
import type { MenuProps } from 'antd'
import { useAuth } from '../../hooks/AuthContext'
import './MainLayout.css'

const { Sider, Header, Content } = Layout

// Abaixo deste tempo restante o contador da sessão entra em alerta.
const SEGUNDOS_ALERTA = 120

function formatarTempo(totalSegundos: number): string {
  const segundos = Math.max(0, totalSegundos)
  const horas = Math.floor(segundos / 3600)
  const minutos = Math.floor((segundos % 3600) / 60)
  const restantes = segundos % 60

  const doisDigitos = (valor: number) => String(valor).padStart(2, '0')

  return `${doisDigitos(horas)}:${doisDigitos(minutos)}:${doisDigitos(restantes)}`
}

interface ItemMenu {
  key: string
  icon: ReactNode
  label: string
  permissao: string | null
  // Quando true, o item não aparece no sidebar (a rota continua ativa).
  oculto?: boolean
}

const menuItems: ItemMenu[] = [
  {
    key: '/',
    icon: <LayoutDashboard size={18} />,
    label: 'Dashboard',
    permissao: 'inventario.visualizar',
    oculto: true,
  },
  {
    key: '/inventarios',
    icon: <ClipboardList size={18} />,
    label: 'Inventários',
    permissao: 'inventario.visualizar',
    oculto: true,
  },
  {
    key: '/setores',
    icon: <Building2 size={18} />,
    label: 'Setores',
    permissao: 'setores.visualizar',
    oculto: true,
  },
  {
    key: '/contagens',
    icon: <ScanBarcode size={18} />,
    label: 'Contagens',
    permissao: 'contagem.visualizar',
    oculto: true,
  },
  {
    key: '/recontagens',
    icon: <RefreshCcw size={18} />,
    label: 'Recontagens',
    permissao: 'recontagem.visualizar',
    oculto: true,
  },
  {
    key: '/coleta',
    icon: <ScanLine size={18} />,
    label: 'Coleta',
    permissao: null,
  },
  {
    key: '/relatorios',
    icon: <FileBarChart size={18} />,
    label: 'Relatórios',
    permissao: 'relatorios.visualizar',
  },
  {
    key: '/consulta-codigo',
    icon: <Search size={18} />,
    label: 'Consulta por código',
    permissao: 'relatorios.visualizar',
  },
  {
    key: '/usuarios',
    icon: <Users size={18} />,
    label: 'Usuários',
    permissao: 'usuarios.visualizar',
  },
  {
    key: '/cofre',
    icon: <KeyRound size={18} />,
    label: 'Cofre de senhas',
    permissao: null,
  },
  {
    key: '/xadmin',
    icon: <MonitorSmartphone size={18} />,
    label: 'Sessões ativas',
    permissao: 'usuarios.gerenciar',
    oculto: true,
  },
]

export default function MainLayout() {
  const [collapsed, setCollapsed] = useState(false)
  const [mobileOpen, setMobileOpen] = useState(false)

  const { usuario, logout, temPermissao, segundosRestantes } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()
  const screens = Grid.useBreakpoint()

  const itensMenu = useMemo(
    () =>
      menuItems
        .filter((item) => !item.oculto)
        .filter(
          (item) => !item.permissao || temPermissao(item.permissao),
        )
        .map(
          ({ permissao: _permissao, oculto: _oculto, ...item }) => item,
        ),
    [temPermissao],
  )

  const paginaAtual =
    menuItems.find((item) => item.key === location.pathname)?.label ||
    'Inventário'

  const handleLogout = async () => {
    try {
      await logout()
      message.success('Sessão encerrada com sucesso.')
      navigate('/login', { replace: true })
    } catch {
      message.error('Não foi possível encerrar a sessão no servidor.')
    }
  }

  const userMenu: MenuProps['items'] = [
    {
      key: 'user',
      label: (
        <div className="user-menu-info">
          <strong>{usuario?.nome || usuario?.login}</strong>
          <span>{usuario?.email || usuario?.login}</span>
        </div>
      ),
      disabled: true,
    },
    { type: 'divider' },
    {
      key: 'logout',
      icon: <LogOut size={16} />,
      label: 'Sair do sistema',
      danger: true,
    },
  ]

  const handleUserMenu: MenuProps['onClick'] = ({ key }) => {
    if (key === 'logout') {
      void handleLogout()
    }
  }

  const sider = (
    <Sider
      width={250}
      collapsedWidth={screens.md ? 76 : 0}
      collapsed={collapsed}
      trigger={null}
      className={`app-sider ${mobileOpen ? 'mobile-open' : ''}`}
    >
      <div className="sidebar-brand">
        <div className="sidebar-logo">
          <Boxes size={25} />
        </div>

        {!collapsed && (
          <div className="sidebar-brand-text">
            <strong>WITMARSUM</strong>
            <span>INVENTÁRIO</span>
          </div>
        )}
      </div>

      <div className="sidebar-section-label">
        {!collapsed && 'MENU PRINCIPAL'}
      </div>

      <AntMenu
        mode="inline"
        selectedKeys={[location.pathname]}
        items={itensMenu}
        onClick={({ key }) => {
          navigate(key)
          setMobileOpen(false)
        }}
        className="main-menu"
      />

      <div className="sidebar-bottom">
        {!collapsed && (
          <>
            <div className="sidebar-status">
              <span className="status-dot" />
              Sistema operacional
            </div>
            <div className="sidebar-version">Inventário Witmarsum · v1.0</div>
          </>
        )}

        {screens.md && (
          <Button
            type="text"
            className="collapse-button"
            icon={<ChevronRight size={17} />}
            onClick={() => setCollapsed(!collapsed)}
          />
        )}
      </div>
    </Sider>
  )

  return (
    <Layout className="app-layout">
      {screens.md ? (
        sider
      ) : (
        <>
          {mobileOpen && (
            <div
              className="mobile-backdrop"
              onClick={() => setMobileOpen(false)}
            />
          )}
          {sider}
        </>
      )}

      <Layout className="app-main">
        <Header className="app-header">
          <div className="header-left">
            {!screens.md && (
              <Button
                type="text"
                icon={<Menu size={21} />}
                onClick={() => setMobileOpen(!mobileOpen)}
              />
            )}

            <div className="header-breadcrumb">
              <span>Inventário</span>
              <ChevronRight size={15} />
              <strong>{paginaAtual}</strong>
            </div>
          </div>

          <div className="header-right">
            {segundosRestantes !== null && (
              <div
                className={`header-session ${
                  segundosRestantes <= SEGUNDOS_ALERTA
                    ? 'header-session--alerta'
                    : ''
                }`}
                title="Tempo restante até a sessão expirar por inatividade"
              >
                <Clock size={15} />
                <span>{formatarTempo(segundosRestantes)}</span>
              </div>
            )}

            <Dropdown
              menu={{
                items: userMenu,
                onClick: handleUserMenu,
              }}
              trigger={['click']}
              placement="bottomRight"
            >
              <button type="button" className="header-user">
                <Avatar
                  size={36}
                  icon={<UserRound size={18} />}
                  className="header-avatar"
                />
                {screens.md && (
                  <div className="header-user-info">
                    <strong>{usuario?.nome || usuario?.login}</strong>
                    <span>Usuário</span>
                  </div>
                )}
              </button>
            </Dropdown>
          </div>
        </Header>

        <Content className="app-content">
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  )
}
