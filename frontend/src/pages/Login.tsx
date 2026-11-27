import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { Alert, Button, Input } from 'antd'
import {
  LockKeyhole,
  UserRound,
  Boxes,
  ShieldCheck,
  Eye,
  EyeOff,
} from 'lucide-react'

import { useAuth } from '../hooks/AuthContext'
import './Login.css'

export default function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()

  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [mostrarSenha, setMostrarSenha] = useState(false)
  const [carregando, setCarregando] = useState(false)
  const [erro, setErro] = useState('')

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setErro('')

    if (!username.trim() || !password) {
      setErro('Informe seu usuário e sua senha.')
      return
    }

    setCarregando(true)

    try {
      await login(username.trim(), password)
      navigate('/', { replace: true })
    } catch (error) {
      setErro(
        error instanceof Error
          ? error.message
          : 'Não foi possível realizar o login.',
      )
    } finally {
      setCarregando(false)
    }
  }

  return (
    <main className="login-page">
      <section className="login-brand">
        <div className="brand-content">
          <div className="brand-logo">
            <Boxes size={34} strokeWidth={1.7} />
          </div>

          <span className="brand-label">WITMARSUM</span>

          <h1>
            Controle inteligente
            <br />
            de inventário.
          </h1>

          <p>
            Gestão, rastreabilidade e precisão em cada etapa
            do processo de inventário.
          </p>

          <div className="brand-features">
            <div>
              <ShieldCheck size={19} />
              <span>Acesso seguro</span>
            </div>
            <div>
              <Boxes size={19} />
              <span>Controle centralizado</span>
            </div>
          </div>
        </div>

        <div className="brand-footer">
          INVENTÁRIO WITMARSUM
          <span> · </span>
          SISTEMA DE GESTÃO
        </div>
      </section>

      <section className="login-area">
        <div className="login-card">
          <div className="mobile-brand">
            <Boxes size={30} />
            <span>WITMARSUM</span>
          </div>

          <div className="login-heading">
            <span className="login-eyebrow">ACESSO AO SISTEMA</span>
            <h2>Bem-vindo!</h2>
            <p>Entre com suas credenciais corporativas.</p>
          </div>

          <form onSubmit={handleSubmit}>
            <div className="form-field">
              <label htmlFor="username">Usuário corporativo</label>

              <Input
                id="username"
                size="large"
                prefix={<UserRound size={18} />}
                placeholder="Digite seu usuário"
                value={username}
                onChange={(event) => setUsername(event.target.value)}
                autoComplete="username"
                disabled={carregando}
              />
            </div>

            <div className="form-field">
              <label htmlFor="password">Senha</label>

              <Input
                id="password"
                size="large"
                prefix={<LockKeyhole size={18} />}
                placeholder="Digite sua senha"
                type={mostrarSenha ? 'text' : 'password'}
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                autoComplete="current-password"
                disabled={carregando}
                suffix={
                  <button
                    type="button"
                    className="password-toggle"
                    onClick={() => setMostrarSenha(!mostrarSenha)}
                    aria-label={mostrarSenha ? 'Ocultar senha' : 'Mostrar senha'}
                  >
                    {mostrarSenha ? <EyeOff size={18} /> : <Eye size={18} />}
                  </button>
                }
              />
            </div>

            {erro && (
              <Alert
                message={erro}
                type="error"
                showIcon
                className="login-error"
              />
            )}

            <Button
              type="primary"
              htmlType="submit"
              size="large"
              block
              loading={carregando}
              className="login-button"
            >
              Entrar no sistema
            </Button>
          </form>

          <div className="login-security">
            <ShieldCheck size={17} />
            <span>Autenticação protegida pelo Active Directory</span>
          </div>
        </div>

        <footer className="login-copyright">
          © {new Date().getFullYear()} Witmarsum · Todos os direitos reservados
        </footer>
      </section>
    </main>
  )
}
