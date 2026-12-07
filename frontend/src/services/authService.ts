import api, { limparTokenCSRF, renovarTokenCSRF } from './api'

export interface Usuario {
  id: number
  login: string
  nome: string
  email: string | null
  ativo?: boolean
  permissoes?: string[]
}

interface LoginResponse {
  success: boolean
  message: string
  usuario: Usuario
}

export interface EstadoSessao {
  expira_em_segundos: number
  limite_segundos: number
}

interface UsuarioResponse {
  success: boolean
  usuario: Usuario
  sessao: EstadoSessao | null
}

interface HeartbeatResponse {
  success: boolean
  sessao: EstadoSessao
}

export interface SessaoAtual {
  usuario: Usuario
  sessao: EstadoSessao | null
}

interface LogoutResponse {
  success: boolean
  message: string
}

export const authService = {
  async login(username: string, password: string): Promise<Usuario> {
    await renovarTokenCSRF()

    const response = await api.post<LoginResponse>('/auth/login', {
      username,
      password,
    })

    return response.data.usuario
  },

  async usuarioAtual(): Promise<SessaoAtual> {
    const response = await api.get<UsuarioResponse>('/auth/me')

    return {
      usuario: response.data.usuario,
      sessao: response.data.sessao,
    }
  },

  async logout(): Promise<void> {
    try {
      await api.post<LogoutResponse>('/auth/logout')
    } finally {
      limparTokenCSRF()
    }
  },

  async heartbeat(): Promise<EstadoSessao | null> {
    const response = await api.post<HeartbeatResponse>('/auth/heartbeat')

    return response.data.sessao ?? null
  },
}
