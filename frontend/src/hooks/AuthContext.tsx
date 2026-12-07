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
  type EstadoSessao,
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
  // Segundos restantes até a sessão expirar por inatividade.
  segundosRestantes: number | null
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
  const [segundosRestantes, setSegundosRestantes] = useState<number | null>(null)
  const usuarioRef = useRef<Usuario | null>(null)
  // Instante (epoch ms) em que a sessão expira por inatividade.
  const expiraEmRef = useRef<number | null>(null)

  const definirPrazo = useCallback((estado?: EstadoSessao | null) => {
    if (!estado) {
      expiraEmRef.current = null
      setSegundosRestantes(null)
      return
    }

    const restante = Math.max(0, estado.expira_em_segundos)
    expiraEmRef.current = Date.now() + restante * 1000
    setSegundosRestantes(restante)
  }, [])

  const verificarSessao = useCallback(async () => {
    try {
      const dados = await authService.usuarioAtual()
      setUsuario(dados.usuario)
      definirPrazo(dados.sessao)
    } catch {
      setUsuario(null)
      definirPrazo(null)
    } finally {
      setCarregando(false)
    }
  }, [definirPrazo])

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
      expiraEmRef.current = null
      setSegundosRestantes(null)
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

  // Mantém a sessão viva enquanto o navegador estiver aberto e
  // atualiza o tempo restante até a expiração por inatividade.
  useEffect(() => {
    if (!usuario) {
      return
    }

    const enviar = () => {
      void authService
        .heartbeat()
        .then((estado) => definirPrazo(estado))
        .catch(() => {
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
  }, [usuario, definirPrazo])

  // Contador regressivo local: a cada segundo recalcula o tempo
  // restante e encerra a sessão quando o prazo por inatividade acaba.
  useEffect(() => {
    if (!usuario) {
      return
    }

    const contador = window.setInterval(() => {
      if (expiraEmRef.current === null) {
        return
      }

      const restante = Math.max(
        0,
        Math.round((expiraEmRef.current - Date.now()) / 1000),
      )

      setSegundosRestantes(restante)

      if (restante <= 0) {
        window.dispatchEvent(
          new CustomEvent(EVENTO_SESSAO_ENCERRADA, {
            detail: {
              mensagem:
                'Sua sessão expirou por inatividade. Faça login novamente.',
            },
          }),
        )
      }
    }, 1000)

    return () => window.clearInterval(contador)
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
      expiraEmRef.current = null
      setSegundosRestantes(null)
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
        segundosRestantes,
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
