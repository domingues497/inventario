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

interface UsuarioResponse {
  success: boolean
  usuario: Usuario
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

  async usuarioAtual(): Promise<Usuario> {
    const response = await api.get<UsuarioResponse>('/auth/me')

    return response.data.usuario
  },

  async logout(): Promise<void> {
    try {
      await api.post<LogoutResponse>('/auth/logout')
    } finally {
      limparTokenCSRF()
    }
  },

  async heartbeat(): Promise<void> {
    await api.post('/auth/heartbeat')
  },
}
