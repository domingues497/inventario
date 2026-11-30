import { useCallback, useEffect, useState } from 'react'
import {
  AlertCircle,
  Copy,
  Eye,
  EyeOff,
  KeyRound,
  Lock,
  Plus,
  RefreshCw,
  Server,
  ShieldCheck,
  Trash2,
  UserRound,
} from 'lucide-react'
import {
  Alert,
  Button,
  Empty,
  Input,
  Modal,
  Popconfirm,
  Spin,
  Tooltip,
  message,
} from 'antd'
import api from '../services/api'
import './Cofre.css'

interface Credencial {
  id: number
  titulo: string
  ip: string | null
  usuario_acesso: string | null
  observacao: string | null
  senha?: string | null
  criado_em: string | null
  atualizado_em: string | null
}

interface ListaResponse {
  success: boolean
  credenciais: Credencial[]
  message?: string
}

interface CredencialResponse {
  success: boolean
  credencial: Credencial
  message?: string
}

type Modo = 'criar' | 'editar'

function extrairMensagemErro(erro: unknown): string {
  const dados = (erro as { response?: { data?: { message?: string } } })
    ?.response?.data

  return (
    dados?.message ||
    (erro as Error)?.message ||
    'Não foi possível concluir a operação.'
  )
}

async function copiarTexto(texto: string): Promise<boolean> {
  // Em conexões HTTP (não seguras) navigator.clipboard fica
  // indisponível, então há um fallback com textarea.
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(texto)
      return true
    }
  } catch {
    // segue para o fallback
  }

  try {
    const area = document.createElement('textarea')
    area.value = texto
    area.setAttribute('readonly', '')
    area.style.position = 'fixed'
    area.style.top = '-1000px'
    area.style.opacity = '0'

    document.body.appendChild(area)
    area.select()

    const copiado = document.execCommand('copy')

    document.body.removeChild(area)

    return copiado
  } catch {
    return false
  }
}

export default function Cofre() {
  const [credenciais, setCredenciais] = useState<Credencial[]>([])
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState<string | null>(null)

  const [modalAberto, setModalAberto] = useState(false)
  const [modo, setModo] = useState<Modo>('criar')
  const [credencialId, setCredencialId] = useState<number | null>(null)
  const [carregandoDetalhe, setCarregandoDetalhe] = useState(false)
  const [salvando, setSalvando] = useState(false)
  const [excluindo, setExcluindo] = useState(false)

  const [titulo, setTitulo] = useState('')
  const [ip, setIp] = useState('')
  const [usuarioAcesso, setUsuarioAcesso] = useState('')
  const [senha, setSenha] = useState('')
  const [observacao, setObservacao] = useState('')
  const [mostrarSenha, setMostrarSenha] = useState(true)

  const [mensagemApi, contextoMensagem] = message.useMessage()

  const carregar = useCallback(async () => {
    setCarregando(true)
    setErro(null)

    try {
      const resposta = await api.get<ListaResponse>('/cofre/')

      if (!resposta.data.success) {
        throw new Error(
          resposta.data.message ||
            'Não foi possível carregar as credenciais.',
        )
      }

      setCredenciais(resposta.data.credenciais ?? [])
    } catch (erroCapturado: unknown) {
      setErro(extrairMensagemErro(erroCapturado))
      setCredenciais([])
    } finally {
      setCarregando(false)
    }
  }, [])

  useEffect(() => {
    void carregar()
  }, [carregar])

  const limparFormulario = () => {
    setTitulo('')
    setIp('')
    setUsuarioAcesso('')
    setSenha('')
    setObservacao('')
    setMostrarSenha(true)
    setCredencialId(null)
  }

  const abrirNova = () => {
    limparFormulario()
    setModo('criar')
    setMostrarSenha(false)
    setModalAberto(true)
  }

  const abrirCredencial = async (id: number) => {
    setModo('editar')
    setCredencialId(id)
    setModalAberto(true)
    setCarregandoDetalhe(true)

    try {
      const resposta = await api.get<CredencialResponse>(`/cofre/${id}`)

      if (!resposta.data.success) {
        throw new Error(
          resposta.data.message ||
            'Não foi possível abrir a credencial.',
        )
      }

      const credencial = resposta.data.credencial

      setTitulo(credencial.titulo ?? '')
      setIp(credencial.ip ?? '')
      setUsuarioAcesso(credencial.usuario_acesso ?? '')
      setSenha(credencial.senha ?? '')
      setObservacao(credencial.observacao ?? '')
      setMostrarSenha(true)
    } catch (erroCapturado: unknown) {
      mensagemApi.error(extrairMensagemErro(erroCapturado))
      setModalAberto(false)
    } finally {
      setCarregandoDetalhe(false)
    }
  }

  const fecharModal = () => {
    setModalAberto(false)
    // A senha decifrada não fica em memória depois de fechar.
    limparFormulario()
  }

  const salvar = async () => {
    if (!titulo.trim()) {
      mensagemApi.warning('Informe um título para a credencial.')
      return
    }

    if (modo === 'criar' && !senha.trim()) {
      mensagemApi.warning('Informe a senha da credencial.')
      return
    }

    setSalvando(true)

    const payload = {
      titulo: titulo.trim(),
      ip: ip.trim(),
      usuario_acesso: usuarioAcesso.trim(),
      senha: senha.trim(),
      observacao: observacao.trim(),
    }

    try {
      if (modo === 'criar') {
        const resposta = await api.post<CredencialResponse>(
          '/cofre/',
          payload,
        )

        mensagemApi.success(
          resposta.data.message || 'Credencial cadastrada com sucesso.',
        )
      } else if (credencialId !== null) {
        const resposta = await api.put<CredencialResponse>(
          `/cofre/${credencialId}`,
          payload,
        )

        mensagemApi.success(
          resposta.data.message || 'Credencial atualizada com sucesso.',
        )
      }

      fecharModal()
      await carregar()
    } catch (erroCapturado: unknown) {
      mensagemApi.error(extrairMensagemErro(erroCapturado))
    } finally {
      setSalvando(false)
    }
  }

  const excluir = async () => {
    if (credencialId === null) return

    setExcluindo(true)

    try {
      const resposta = await api.delete(`/cofre/${credencialId}`)

      mensagemApi.success(
        resposta.data?.message || 'Credencial removida com sucesso.',
      )
      fecharModal()
      await carregar()
    } catch (erroCapturado: unknown) {
      mensagemApi.error(extrairMensagemErro(erroCapturado))
    } finally {
      setExcluindo(false)
    }
  }

  const copiarSenha = async () => {
    if (!senha) return

    const ok = await copiarTexto(senha)

    if (ok) {
      mensagemApi.success('Senha copiada para a área de transferência.')
    } else {
      mensagemApi.warning('Não foi possível copiar automaticamente.')
    }
  }

  return (
    <div className="cofre-page">
      {contextoMensagem}

      <div className="cofre-heading">
        <div>
          <span className="cofre-eyebrow">SEGURANÇA</span>
          <h1>Cofre de senhas</h1>
          <p>
            Suas credenciais ficam cifradas e visíveis apenas para você.
          </p>
        </div>

        <div className="cofre-heading-acoes">
          <Button
            icon={
              <RefreshCw
                size={15}
                className={carregando ? 'cofre-spinning' : ''}
              />
            }
            loading={carregando}
            onClick={() => void carregar()}
          >
            Atualizar
          </Button>

          <Button
            type="primary"
            icon={<Plus size={16} />}
            onClick={abrirNova}
          >
            Nova credencial
          </Button>
        </div>
      </div>

      {erro && (
        <Alert
          className="cofre-erro"
          type="error"
          showIcon
          icon={<AlertCircle size={18} />}
          message="Não foi possível carregar as credenciais"
          description={erro}
          action={
            <Button size="small" onClick={() => void carregar()}>
              Tentar novamente
            </Button>
          }
        />
      )}

      <Alert
        className="cofre-aviso"
        type="info"
        showIcon
        icon={<ShieldCheck size={18} />}
        message="Acesso privado"
        description="Cada usuário vê apenas as próprias credenciais."
      />

      <Spin spinning={carregando}>
        {credenciais.length === 0 && !carregando ? (
          <div className="cofre-vazio">
            <Empty
              image={Empty.PRESENTED_IMAGE_SIMPLE}
              description="Nenhuma credencial cadastrada."
            />
          </div>
        ) : (
          <div className="cofre-grid">
            {credenciais.map((credencial) => (
              <button
                type="button"
                key={credencial.id}
                className="cofre-card"
                onClick={() => void abrirCredencial(credencial.id)}
              >
                <div className="cofre-card-topo">
                  <span className="cofre-card-icone">
                    <KeyRound size={17} />
                  </span>
                  <strong>{credencial.titulo}</strong>
                </div>

                <div className="cofre-card-linhas">
                  <div className="cofre-card-linha">
                    <Server size={14} />
                    <span>{credencial.ip || '—'}</span>
                  </div>

                  <div className="cofre-card-linha">
                    <UserRound size={14} />
                    <span>{credencial.usuario_acesso || '—'}</span>
                  </div>

                  <div className="cofre-card-linha cofre-card-linha-senha">
                    <Lock size={14} />
                    <span>••••••••••</span>
                  </div>
                </div>
              </button>
            ))}
          </div>
        )}
      </Spin>

      <Modal
        open={modalAberto}
        onCancel={fecharModal}
        footer={null}
        destroyOnClose
        maskClosable={!salvando && !excluindo}
        title={
          <span className="cofre-modal-titulo">
            <KeyRound size={17} />
            {modo === 'criar' ? 'Nova credencial' : titulo || 'Credencial'}
          </span>
        }
      >
        <Spin spinning={carregandoDetalhe}>
          <div className="cofre-form">
            <label className="cofre-campo-rotulo">Título</label>
            <Input
              size="large"
              placeholder="Ex.: Roteador 3º andar"
              value={titulo}
              onChange={(evento) => setTitulo(evento.target.value)}
            />

            <label className="cofre-campo-rotulo">IP / Host</label>
            <Input
              size="large"
              placeholder="Ex.: 172.25.200.19"
              value={ip}
              onChange={(evento) => setIp(evento.target.value)}
            />

            <label className="cofre-campo-rotulo">Usuário</label>
            <Input
              size="large"
              placeholder="Ex.: admin"
              value={usuarioAcesso}
              onChange={(evento) => setUsuarioAcesso(evento.target.value)}
            />

            <label className="cofre-campo-rotulo">Senha</label>
            <Input
              size="large"
              autoComplete="off"
              placeholder={
                modo === 'editar'
                  ? 'Deixe como está para manter a atual'
                  : 'Senha'
              }
              type={mostrarSenha ? 'text' : 'password'}
              value={senha}
              onChange={(evento) => setSenha(evento.target.value)}
              suffix={
                <span className="cofre-senha-acoes">
                  <Tooltip title={mostrarSenha ? 'Ocultar' : 'Mostrar'}>
                    <Button
                      type="text"
                      size="small"
                      icon={
                        mostrarSenha ? (
                          <EyeOff size={16} />
                        ) : (
                          <Eye size={16} />
                        )
                      }
                      onClick={() => setMostrarSenha((valor) => !valor)}
                    />
                  </Tooltip>

                  <Tooltip title="Copiar senha">
                    <Button
                      type="text"
                      size="small"
                      icon={<Copy size={16} />}
                      disabled={!senha}
                      onClick={() => void copiarSenha()}
                    />
                  </Tooltip>
                </span>
              }
            />

            <label className="cofre-campo-rotulo">Observação</label>
            <Input.TextArea
              rows={3}
              placeholder="Anotações sobre esta credencial"
              value={observacao}
              onChange={(evento) => setObservacao(evento.target.value)}
            />

            <div className="cofre-form-acoes">
              {modo === 'editar' && (
                <Popconfirm
                  title="Remover esta credencial?"
                  description="Esta ação não pode ser desfeita."
                  okText="Remover"
                  cancelText="Cancelar"
                  okButtonProps={{ danger: true, loading: excluindo }}
                  onConfirm={() => void excluir()}
                >
                  <Button danger icon={<Trash2 size={16} />}>
                    Excluir
                  </Button>
                </Popconfirm>
              )}

              <div className="cofre-form-acoes-direita">
                <Button onClick={fecharModal} disabled={salvando}>
                  Cancelar
                </Button>

                <Button
                  type="primary"
                  loading={salvando}
                  onClick={() => void salvar()}
                >
                  Salvar
                </Button>
              </div>
            </div>
          </div>
        </Spin>
      </Modal>
    </div>
  )
}
