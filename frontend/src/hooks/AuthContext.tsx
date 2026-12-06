import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from 'react'

import { message } from 'antd'
import axios from 'axios'
import {
  authService,
  type Usuario,
} from '../services/authService'
import {
  EVENTO_SESSAO_ENCERRADA,
  limparTokenCSRF,
} from '../services/api'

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
  const usuarioRef = useRef<Usuario | null>(null)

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

  useEffect(() => {
    usuarioRef.current = usuario
  }, [usuario])

  // Encerra a sessão local quando o backend a invalida (expiração ou
  // login em outro dispositivo) e avisa o usuário.
  useEffect(() => {
    const aoEncerrar = (evento: Event) => {
      if (!usuarioRef.current) {
        return
      }

      usuarioRef.current = null
      setUsuario(null)
      limparTokenCSRF()

      const detalhe = (evento as CustomEvent<{ mensagem?: string }>).detail

      message.warning(
        detalhe?.mensagem ||
          'Sua sessão foi encerrada. Faça login novamente.',
      )
    }

    window.addEventListener(EVENTO_SESSAO_ENCERRADA, aoEncerrar)

    return () => {
      window.removeEventListener(EVENTO_SESSAO_ENCERRADA, aoEncerrar)
    }
  }, [])

  // Mantém a sessão viva enquanto o navegador estiver aberto.
  useEffect(() => {
    if (!usuario) {
      return
    }

    const enviar = () => {
      void authService.heartbeat().catch(() => {
        // O interceptor da API trata a sessão encerrada.
      })
    }

    enviar()

    const intervalo = window.setInterval(enviar, 60000)

    const aoVoltar = () => enviar()

    window.addEventListener('focus', aoVoltar)
    document.addEventListener('visibilitychange', aoVoltar)

    return () => {
      window.clearInterval(intervalo)
      window.removeEventListener('focus', aoVoltar)
      document.removeEventListener('visibilitychange', aoVoltar)
    }
  }, [usuario])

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
