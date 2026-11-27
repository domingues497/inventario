import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from 'react'

import axios from 'axios'
import {
  authService,
  type Usuario,
} from '../services/authService'

interface AuthContextType {
  usuario: Usuario | null
  carregando: boolean
  autenticado: boolean
  login: (username: string, password: string) => Promise<void>
  logout: () => Promise<void>
  temPermissao: (codigo: string) => boolean
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

interface AuthProviderProps {
  children: ReactNode
}

export function AuthProvider({ children }: AuthProviderProps) {
  const [usuario, setUsuario] = useState<Usuario | null>(null)
  const [carregando, setCarregando] = useState(true)

  const verificarSessao = useCallback(async () => {
    try {
      const usuarioAtual = await authService.usuarioAtual()
      setUsuario(usuarioAtual)
    } catch {
      setUsuario(null)
    } finally {
      setCarregando(false)
    }
  }, [])

  useEffect(() => {
    void verificarSessao()
  }, [verificarSessao])

  const login = async (username: string, password: string) => {
    try {
      const usuarioAutenticado = await authService.login(
        username,
        password,
      )

      setUsuario(usuarioAutenticado)
    } catch (error) {
      if (axios.isAxiosError(error)) {
        throw new Error(
          error.response?.data?.message ||
          'Não foi possível realizar a autenticação.',
        )
      }

      throw error
    }
  }

  const logout = async () => {
    try {
      await authService.logout()
    } finally {
      setUsuario(null)
    }
  }

  const temPermissao = useCallback(
    (codigo: string) => usuario?.permissoes?.includes(codigo) ?? false,
    [usuario],
  )

  return (
    <AuthContext.Provider
      value={{
        usuario,
        carregando,
        autenticado: usuario !== null,
        login,
        logout,
        temPermissao,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)

  if (!context) {
    throw new Error(
      'useAuth deve ser utilizado dentro de AuthProvider.',
    )
  }

  return context
}
