import { useCallback, useEffect, useState } from 'react'
import {
  AlertCircle,
  LogOut,
  MonitorSmartphone,
  RefreshCw,
  ShieldCheck,
} from 'lucide-react'
import {
  Alert,
  Button,
  Card,
  Empty,
  Popconfirm,
  Table,
  Tag,
  Tooltip,
  message,
} from 'antd'
import type { ColumnsType } from 'antd/es/table'
import api from '../services/api'
import { useAuth } from '../hooks/AuthContext'
import './XAdmin.css'

interface SessaoAtiva {
  usuario_id: number
  login: string
  nome: string
  ip: string | null
  user_agent: string | null
  criado_em: string | null
  ultimo_acesso_em: string | null
  ativa: boolean
}

interface SessoesResponse {
  success: boolean
  sessoes: SessaoAtiva[]
  message?: string
}

function extrairMensagemErro(erro: unknown): string {
  const dados = (erro as { response?: { data?: { message?: string } } })
    ?.response?.data

  return (
    dados?.message ||
    (erro as Error)?.message ||
    'Não foi possível concluir a operação.'
  )
}

function formatarData(valor: string | null): string {
  if (!valor) {
    return '—'
  }

  const data = new Date(valor)

  if (Number.isNaN(data.getTime())) {
    return '—'
  }

  return data.toLocaleString('pt-BR')
}

export default function XAdmin() {
  const { usuario } = useAuth()

  const [sessoes, setSessoes] = useState<SessaoAtiva[]>([])
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState<string | null>(null)
  const [processando, setProcessando] = useState<number | null>(null)

  const [mensagemApi, contextoMensagem] = message.useMessage()

  const carregar = useCallback(async () => {
    setCarregando(true)
    setErro(null)

    try {
      const resposta = await api.get<SessoesResponse>('/sessoes/')

      if (!resposta.data.success) {
        throw new Error(
          resposta.data.message || 'Não foi possível carregar as sessões.',
        )
      }

      setSessoes(resposta.data.sessoes ?? [])
    } catch (erroCapturado: unknown) {
      setErro(extrairMensagemErro(erroCapturado))
      setSessoes([])
    } finally {
      setCarregando(false)
    }
  }, [])

  useEffect(() => {
    void carregar()
  }, [carregar])

  const encerrar = async (sessao: SessaoAtiva) => {
    setProcessando(sessao.usuario_id)

    try {
      const resposta = await api.delete(`/sessoes/${sessao.usuario_id}`)

      mensagemApi.success(
        resposta.data?.message || 'Sessão encerrada com sucesso.',
      )
      await carregar()
    } catch (erroCapturado: unknown) {
      mensagemApi.error(extrairMensagemErro(erroCapturado))
    } finally {
      setProcessando(null)
    }
  }

  const colunas: ColumnsType<SessaoAtiva> = [
    {
      title: 'Usuário',
      key: 'usuario',
      render: (_, sessao) => (
        <div className="xadmin-usuario-cell">
          <strong>{sessao.nome || sessao.login}</strong>
          <span>{sessao.login}</span>
        </div>
      ),
    },
    {
      title: 'IP',
      dataIndex: 'ip',
      key: 'ip',
      width: 140,
      render: (valor: string | null) => valor || '—',
    },
    {
      title: 'Último acesso',
      dataIndex: 'ultimo_acesso_em',
      key: 'ultimo_acesso_em',
      width: 180,
      render: (valor: string | null) => formatarData(valor),
    },
    {
      title: 'Situação',
      dataIndex: 'ativa',
      key: 'ativa',
      width: 130,
      render: (valor: boolean) => (
        <Tag color={valor ? 'green' : 'orange'}>
          {valor ? 'Ativa' : 'Abandonada'}
        </Tag>
      ),
    },
    {
      title: 'Dispositivo',
      dataIndex: 'user_agent',
      key: 'user_agent',
      render: (valor: string | null) =>
        valor ? (
          <Tooltip title={valor}>
            <span className="xadmin-user-agent">{valor}</span>
          </Tooltip>
        ) : (
          '—'
        ),
    },
    {
      title: 'Ação',
      key: 'acao',
      width: 180,
      render: (_, sessao) => {
        if (sessao.usuario_id === usuario?.id) {
          return (
            <Tooltip title="Esta é a sua sessão atual.">
              <Button size="small" disabled>
                Encerrar sessão
              </Button>
            </Tooltip>
          )
        }

        return (
          <Popconfirm
            title="Encerrar sessão"
            description={`Derrubar a sessão de ${
              sessao.nome || sessao.login
            }?`}
            okText="Encerrar"
            cancelText="Cancelar"
            okButtonProps={{ danger: true }}
            onConfirm={() => void encerrar(sessao)}
          >
            <Button
              size="small"
              danger
              icon={<LogOut size={14} />}
              loading={processando === sessao.usuario_id}
            >
              Encerrar sessão
            </Button>
          </Popconfirm>
        )
      },
    },
  ]

  return (
    <div className="xadmin-page">
      {contextoMensagem}

      <div className="xadmin-heading">
        <div>
          <span className="xadmin-eyebrow">ADMINISTRAÇÃO</span>
          <h1>Sessões ativas</h1>
          <p>Usuários conectados e o dispositivo de origem de cada sessão.</p>
        </div>

        <Button
          icon={
            <RefreshCw
              size={15}
              className={carregando ? 'xadmin-spinning' : ''}
            />
          }
          loading={carregando}
          onClick={() => void carregar()}
        >
          Atualizar
        </Button>
      </div>

      {erro && (
        <Alert
          className="xadmin-erro"
          type="error"
          showIcon
          icon={<AlertCircle size={18} />}
          message="Não foi possível carregar as sessões"
          description={erro}
          action={
            <Button size="small" onClick={() => void carregar()}>
              Tentar novamente
            </Button>
          }
        />
      )}

      <Card className="xadmin-card" bordered={false}>
        <div className="xadmin-card-heading">
          <div>
            <h3>
              <MonitorSmartphone size={16} /> Sessões ({sessoes.length})
            </h3>
            <p>Uma sessão ativa por usuário.</p>
          </div>

          <ShieldCheck size={18} />
        </div>

        <Table<SessaoAtiva>
          rowKey="usuario_id"
          columns={colunas}
          dataSource={sessoes}
          loading={carregando}
          pagination={{ pageSize: 10, showSizeChanger: false }}
          size="middle"
          scroll={{ x: 960 }}
          locale={{
            emptyText: (
              <Empty
                image={Empty.PRESENTED_IMAGE_SIMPLE}
                description="Nenhuma sessão ativa no momento."
              />
            ),
          }}
        />
      </Card>
    </div>
  )
}
