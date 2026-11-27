import { Navigate, Outlet } from 'react-router-dom'
import type { ReactNode } from 'react'
import { useAuth } from '../../hooks/AuthContext'

interface GuardPermissaoProps {
  permissao: string | string[]
  children?: ReactNode
}

export default function GuardPermissao({
  permissao,
  children,
}: GuardPermissaoProps) {
  const { temPermissao } = useAuth()

  const permissoes = Array.isArray(permissao) ? permissao : [permissao]

  const autorizado = permissoes.some((codigo) => temPermissao(codigo))

  if (!autorizado) {
    return <Navigate to="/" replace />
  }

  return children ? <>{children}</> : <Outlet />
}
