import axios, {
  type InternalAxiosRequestConfig,
} from 'axios'

const api = axios.create({
  baseURL: '/api/v1',
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
    Accept: 'application/json',
  },
})

// Token CSRF mantido somente em memória.
let csrfToken: string | null = null
let csrfPromise: Promise<string> | null = null

async function obterTokenCSRF(): Promise<string> {
  if (csrfToken) {
    return csrfToken
  }

  if (!csrfPromise) {
    csrfPromise = api
      .get('/auth/csrf')
      .then((response) => {
        const token = response.data?.csrf_token

        if (!token) {
          throw new Error('O servidor não retornou o token CSRF.')
        }

        csrfToken = token
        return token
      })
      .finally(() => {
        csrfPromise = null
      })
  }

  return csrfPromise
}

// Adiciona o token CSRF automaticamente em operações de escrita.
api.interceptors.request.use(
  async (config: InternalAxiosRequestConfig) => {
    const metodo = config.method?.toLowerCase()

    const metodosProtegidos = [
      'post',
      'put',
      'patch',
      'delete',
    ]

    if (metodo && metodosProtegidos.includes(metodo)) {
      const token = await obterTokenCSRF()

      config.headers.set('X-CSRFToken', token)
    }

    return config
  },
)

// Permite renovar o token quando necessário.
export async function renovarTokenCSRF(): Promise<string> {
  csrfToken = null
  return obterTokenCSRF()
}

export function limparTokenCSRF(): void {
  csrfToken = null
}

export default api
