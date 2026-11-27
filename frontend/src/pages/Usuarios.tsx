import { useCallback, useEffect, useState } from 'react'
import { Users, RefreshCw, AlertCircle, ShieldCheck } from 'lucide-react'
import {
  Alert,
  Button,
  Card,
  Empty,
  Select,
  Space,
  Table,
  Tag,
  Tooltip,
  message,
} from 'antd'
import type { ColumnsType } from 'antd/es/table'
import api from '../services/api'
import { useAuth } from '../hooks/AuthContext'
import './Usuarios.css'

interface Perfil {
  id: number
  codigo: string
  nome: string
  descricao: string | null
  ativo: boolean
}

interface UsuarioAdmin {
  id: number
  login: string
  nome: string
  email: string | null
  ativo: boolean
  perfis: Perfil[]
}

interface UsuariosResponse {
  success: boolean
  usuarios: UsuarioAdmin[]
  perfis: Perfil[]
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

export default function Usuarios() {
  const { temPermissao } = useAuth()

  const [usuarios, setUsuarios] = useState<UsuarioAdmin[]>([])
  const [perfis, setPerfis] = useState<Perfil[]>([])
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState<string | null>(null)
  const [processando, setProcessando] = useState<number | null>(null)

  const [mensagemApi, contextoMensagem] = message.useMessage()

  const podeGerenciar = temPermissao('usuarios.gerenciar')

  const carregar = useCallback(async () => {
    setCarregando(true)
    setErro(null)

    try {
      const resposta = await api.get<UsuariosResponse>('/usuarios/')

      if (!resposta.data.success) {
        throw new Error(
          resposta.data.message ||
            'Não foi possível carregar os usuários.',
        )
      }

      setUsuarios(resposta.data.usuarios ?? [])
      setPerfis(resposta.data.perfis ?? [])
    } catch (erroCapturado: unknown) {
      setErro(extrairMensagemErro(erroCapturado))
      setUsuarios([])
      setPerfis([])
    } finally {
      setCarregando(false)
    }
  }, [])

  useEffect(() => {
    void carregar()
  }, [carregar])

  const atribuir = async (usuarioId: number, perfilId: number) => {
    setProcessando(usuarioId)

    try {
      const resposta = await api.post(`/usuarios/${usuarioId}/perfis`, {
        perfil_id: perfilId,
      })

      mensagemApi.success(
        resposta.data?.message || 'Perfil atribuído com sucesso.',
      )
      await carregar()
    } catch (erroCapturado: unknown) {
      mensagemApi.error(extrairMensagemErro(erroCapturado))
    } finally {
      setProcessando(null)
    }
  }

  const remover = async (usuarioId: number, perfil: Perfil) => {
    setProcessando(usuarioId)

    try {
      const resposta = await api.delete(
        `/usuarios/${usuarioId}/perfis/${perfil.id}`,
      )

      mensagemApi.success(
        resposta.data?.message || 'Perfil removido com sucesso.',
      )
      await carregar()
    } catch (erroCapturado: unknown) {
      mensagemApi.error(extrairMensagemErro(erroCapturado))
    } finally {
      setProcessando(null)
    }
  }

  const colunas: ColumnsType<UsuarioAdmin> = [
    {
      title: 'Nome',
      dataIndex: 'nome',
      key: 'nome',
      render: (valor: string, usuario) => (
        <div className="usuarios-nome-cell">
          <strong>{valor || usuario.login}</strong>
          <span>{usuario.login}</span>
        </div>
      ),
    },
    {
      title: 'E-mail',
      dataIndex: 'email',
      key: 'email',
      render: (valor: string | null) => valor || '—',
    },
    {
      title: 'Situação',
      dataIndex: 'ativo',
      key: 'ativo',
      width: 110,
      render: (valor: boolean) => (
        <Tag color={valor ? 'green' : 'red'}>
          {valor ? 'Ativo' : 'Inativo'}
        </Tag>
      ),
    },
    {
      title: 'Perfis',
      key: 'perfis',
      render: (_, usuario) =>
        usuario.perfis.length === 0 ? (
          <span className="usuarios-sem-perfil">Sem perfil atribuído</span>
        ) : (
          <Space size={[6, 6]} wrap>
            {usuario.perfis.map((perfil) => (
              <Tag
                key={perfil.id}
                color="blue"
                closable={podeGerenciar}
                onClose={(evento) => {
                  evento.preventDefault()
                  void remover(usuario.id, perfil)
                }}
              >
                {perfil.nome}
              </Tag>
            ))}
          </Space>
        ),
    },
  ]

  if (podeGerenciar) {
    colunas.push({
      title: 'Adicionar perfil',
      key: 'adicionar',
      width: 240,
      render: (_, usuario) => {
        const disponiveis = perfis.filter(
          (perfil) =>
            !usuario.perfis.some((atual) => atual.id === perfil.id),
        )

        return (
          <Select
            key={`${usuario.id}:${usuario.perfis
              .map((perfil) => perfil.id)
              .join(',')}`}
            size="small"
            className="usuarios-select"
            placeholder="Selecionar perfil"
            loading={processando === usuario.id}
            disabled={disponiveis.length === 0}
            showSearch
            optionFilterProp="label"
            notFoundContent="Nenhum perfil disponível"
            options={disponiveis.map((perfil) => ({
              value: perfil.id,
              label: perfil.nome,
            }))}
            onChange={(valor: number) => void atribuir(usuario.id, valor)}
          />
        )
      },
    })
  }

  return (
    <div className="usuarios-page">
      {contextoMensagem}

      <div className="usuarios-heading">
        <div>
          <span className="usuarios-eyebrow">ADMINISTRAÇÃO</span>
          <h1>Usuários</h1>
          <p>Gerencie os perfis de acesso dos usuários do sistema.</p>
        </div>

        <Button
          icon={
            <RefreshCw
              size={15}
              className={carregando ? 'usuarios-spinning' : ''}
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
          className="usuarios-erro"
          type="error"
          showIcon
          icon={<AlertCircle size={18} />}
          message="Não foi possível carregar os usuários"
          description={erro}
          action={
            <Button size="small" onClick={() => void carregar()}>
              Tentar novamente
            </Button>
          }
        />
      )}

      {!podeGerenciar && !carregando && !erro && (
        <Alert
          className="usuarios-aviso"
          type="info"
          showIcon
          icon={<ShieldCheck size={18} />}
          message="Modo somente leitura"
          description="Você pode consultar os usuários, mas não possui permissão para alterar perfis."
        />
      )}

      <Card className="usuarios-card" bordered={false}>
        <div className="usuarios-card-heading">
          <div>
            <h3>
              <Users size={16} /> Usuários cadastrados
            </h3>
            <p>{usuarios.length} usuário(s) no sistema.</p>
          </div>
        </div>

        <Table<UsuarioAdmin>
          rowKey="id"
          columns={colunas}
          dataSource={usuarios}
          loading={carregando}
          pagination={{ pageSize: 10, showSizeChanger: false }}
          size="middle"
          scroll={{ x: 860 }}
          locale={{
            emptyText: (
              <Empty
                image={Empty.PRESENTED_IMAGE_SIMPLE}
                description="Nenhum usuário encontrado."
              />
            ),
          }}
          rowClassName={(usuario) =>
            usuario.ativo ? '' : 'usuarios-linha-inativa'
          }
        />
      </Card>

      {!podeGerenciar && perfis.length > 0 && (
        <Tooltip title="Perfis disponíveis no sistema">
          <div className="usuarios-perfis-disponiveis">
            <span>Perfis disponíveis:</span>
            <Space size={[6, 6]} wrap>
              {perfis.map((perfil) => (
                <Tag key={perfil.id}>{perfil.nome}</Tag>
              ))}
            </Space>
          </div>
        </Tooltip>
      )}
    </div>
  )
}
