import { Navigate, Route, Routes } from 'react-router-dom'

import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import Inventarios from './pages/Inventarios'
import Setores from './pages/Setores'
import Contagens from './pages/Contagens'
import Recontagens from './pages/Recontagens'
import Relatorios from './pages/Relatorios'
import ConsultaCodigo from './pages/ConsultaCodigo'
import Coleta from './pages/Coleta'
import Usuarios from './pages/Usuarios'
import Cofre from './pages/Cofre'
import XAdmin from './pages/XAdmin'
import MainLayout from './components/layout/MainLayout'
import ProtectedRoute from './components/layout/ProtectedRoute'
import GuardPermissao from './components/layout/GuardPermissao'
import { useAuth } from './hooks/AuthContext'

function PaginaInicial() {
  const { temPermissao } = useAuth()

  if (temPermissao('inventario.visualizar')) {
    return <Dashboard />
  }

  return <Navigate to="/coleta" replace />
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />

      <Route element={<ProtectedRoute />}>
        <Route element={<MainLayout />}>
          <Route path="/" element={<PaginaInicial />} />

          <Route
            path="/inventarios"
            element={
              <GuardPermissao permissao="inventario.visualizar">
                <Inventarios />
              </GuardPermissao>
            }
          />

          <Route
            path="/setores"
            element={
              <GuardPermissao permissao="setores.visualizar">
                <Setores />
              </GuardPermissao>
            }
          />

          <Route
            path="/contagens"
            element={
              <GuardPermissao permissao="contagem.visualizar">
                <Contagens />
              </GuardPermissao>
            }
          />

          <Route
            path="/recontagens"
            element={
              <GuardPermissao permissao="recontagem.visualizar">
                <Recontagens />
              </GuardPermissao>
            }
          />

          <Route path="/coleta" element={<Coleta />} />

          <Route
            path="/relatorios"
            element={
              <GuardPermissao permissao="relatorios.visualizar">
                <Relatorios />
              </GuardPermissao>
            }
          />

          <Route
            path="/consulta-codigo"
            element={
              <GuardPermissao permissao="relatorios.visualizar">
                <ConsultaCodigo />
              </GuardPermissao>
            }
          />

          <Route
            path="/usuarios"
            element={
              <GuardPermissao permissao="usuarios.visualizar">
                <Usuarios />
              </GuardPermissao>
            }
          />

          <Route path="/cofre" element={<Cofre />} />

          <Route
            path="/xadmin"
            element={
              <GuardPermissao permissao="usuarios.gerenciar">
                <XAdmin />
              </GuardPermissao>
            }
          />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
