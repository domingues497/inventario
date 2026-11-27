import { useCallback, useEffect, useState } from 'react'
import {
  Plus,
  RefreshCw,
  AlertCircle,
  Pencil,
  Power,
} from 'lucide-react'
import {
  Alert,
  Button,
  Card,
  Empty,
  Form,
  Input,
  Modal,
  Space,
  Switch,
  Table,
  Tag,
  message,
} from 'antd'
import type { ColumnsType } from 'antd/es/table'
import api from '../services/api'
import { useAuth } from '../hooks/AuthContext'
import './Setores.css'

interface Setor {
  id: number
  codigo: string
  nome: string
  ativo: boolean
  criado_em: string | null
}

interface FormularioSetor {
  codigo: string
  nome: string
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

function formatarData(data: string | null): string {
  if (!data) return '—'

  const convertida = new Date(data)
  if (Number.isNaN(convertida.getTime())) return '—'

  return new Intl.DateTimeFormat('pt-BR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(convertida)
}

export default function Setores() {
  const { temPermissao } = useAuth()

  const [setores, setSetores] = useState<Setor[]>([])
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState<string | null>(null)
  const [apenasAtivos, setApenasAtivos] = useState(false)

  const [modalAberto, setModalAberto] = useState(false)
  const [setorEdicao, setSetorEdicao] = useState<Setor | null>(null)
  const [salvando, setSalvando] = useState(false)
  const [alterandoStatus, setAlterandoStatus] = useState<number | null>(null)
  const [form] = Form.useForm<FormularioSetor>()

  const [mensagemApi, contextoMensagem] = message.useMessage()

  const podeGerenciar = temPermissao('setores.gerenciar')

  const carregarSetores = useCallback(async () => {
    setCarregando(true)
    setErro(null)

    try {
      const resposta = await api.get<{
        success: boolean
        message?: string
        setores: Setor[]
      }>(
        '/setores',
        { params: { apenas_ativos: String(apenasAtivos) } },
      )

      if (!resposta.data.success) {
        throw new Error(
          resposta.data.message || 'Não foi possível carregar os setores.',
        )
      }

      setSetores(resposta.data.setores ?? [])
    } catch (erro: unknown) {
      setErro(extrairMensagemErro(erro))
      setSetores([])
    } finally {
      setCarregando(false)
    }
  }, [apenasAtivos])

  useEffect(() => {
    void carregarSetores()
  }, [carregarSetores])

  const abrirCriacao = () => {
    setSetorEdicao(null)
    form.resetFields()
    setModalAberto(true)
  }

  const abrirEdicao = (setor: Setor) => {
    setSetorEdicao(setor)
    form.setFieldsValue({ codigo: setor.codigo, nome: setor.nome })
    setModalAberto(true)
  }

  const salvar = async (valores: FormularioSetor) => {
    setSalvando(true)

    try {
      if (setorEdicao) {
        const resposta = await api.put<{ message: string }>(
          `/setores/${setorEdicao.id}`,
          valores,
        )

        mensagemApi.success(
          resposta.data.message || 'Setor atualizado com sucesso.',
        )
      } else {
        const resposta = await api.post<{ message: string }>('/setores', valores)

        mensagemApi.success(
          resposta.data.message || 'Setor criado com sucesso.',
        )
      }

      setModalAberto(false)
      setSetorEdicao(null)
      form.resetFields()
      await carregarSetores()
    } catch (erro: unknown) {
      mensagemApi.error(extrairMensagemErro(erro))
    } finally {
      setSalvando(false)
    }
  }

  const alterarStatus = async (setor: Setor, ativo: boolean) => {
    setAlterandoStatus(setor.id)

    try {
      const resposta = await api.patch<{ message: string }>(
        `/setores/${setor.id}/status`,
        { ativo },
      )

      mensagemApi.success(
        resposta.data.message ||
          (ativo ? 'Setor ativado.' : 'Setor desativado.'),
      )

      await carregarSetores()
    } catch (erro: unknown) {
      mensagemApi.error(extrairMensagemErro(erro))
    } finally {
      setAlterandoStatus(null)
    }
  }

  const colunas: ColumnsType<Setor> = [
    {
      title: 'Código',
      dataIndex: 'codigo',
      key: 'codigo',
      width: 160,
      render: (valor: string) => <strong>{valor}</strong>,
    },
    {
      title: 'Nome',
      dataIndex: 'nome',
      key: 'nome',
    },
    {
      title: 'Situação',
      dataIndex: 'ativo',
      key: 'ativo',
      width: 120,
      render: (ativo: boolean) => (
        <Tag color={ativo ? 'green' : 'default'}>
          {ativo ? 'Ativo' : 'Inativo'}
        </Tag>
      ),
    },
    {
      title: 'Criado em',
      dataIndex: 'criado_em',
      key: 'criado_em',
      width: 160,
      render: (valor: string | null) => formatarData(valor),
    },
    {
      title: 'Ações',
      key: 'acoes',
      width: 210,
      align: 'right',
      render: (_, setor) =>
        podeGerenciar ? (
          <Space size={4}>
            <Button
              type="text"
              size="small"
              icon={<Pencil size={14} />}
              onClick={() => abrirEdicao(setor)}
            >
              Editar
            </Button>

            <Button
              type="text"
              size="small"
              danger={setor.ativo}
              icon={<Power size={14} />}
              loading={alterandoStatus === setor.id}
              onClick={() => void alterarStatus(setor, !setor.ativo)}
            >
              {setor.ativo ? 'Desativar' : 'Ativar'}
            </Button>
          </Space>
        ) : null,
    },
  ]

  return (
    <div className="setores-page">
      {contextoMensagem}

      <div className="setores-heading">
        <div>
          <span className="setores-eyebrow">CADASTRO</span>
          <h1>Setores</h1>
          <p>Catálogo global de setores utilizados nos inventários.</p>
        </div>

        <Space>
          <Space size={8} className="setores-filtro-ativo">
            <span>Somente ativos</span>
            <Switch
              checked={apenasAtivos}
              onChange={(valor) => setApenasAtivos(valor)}
            />
          </Space>

          <Button
            icon={
              <RefreshCw
                size={15}
                className={carregando ? 'setores-spinning' : ''}
              />
            }
            loading={carregando}
            onClick={() => void carregarSetores()}
          >
            Atualizar
          </Button>

          {podeGerenciar && (
            <Button type="primary" icon={<Plus size={15} />} onClick={abrirCriacao}>
              Novo setor
            </Button>
          )}
        </Space>
      </div>

      {erro && (
        <Alert
          className="setores-erro"
          type="error"
          showIcon
          icon={<AlertCircle size={18} />}
          message="Não foi possível carregar os setores"
          description={erro}
          action={
            <Button size="small" onClick={() => void carregarSetores()}>
              Tentar novamente
            </Button>
          }
        />
      )}

      <Card className="setores-lista-card" bordered={false}>
        <Table<Setor>
          rowKey="id"
          loading={carregando}
          columns={colunas}
          dataSource={setores}
          pagination={{ pageSize: 20, showSizeChanger: false }}
          size="middle"
          scroll={{ x: 720 }}
          locale={{
            emptyText: (
              <Empty
                image={Empty.PRESENTED_IMAGE_SIMPLE}
                description="Nenhum setor cadastrado."
              />
            ),
          }}
        />
      </Card>

      <Modal
        title={setorEdicao ? 'Editar setor' : 'Novo setor'}
        open={modalAberto}
        onCancel={() => {
          setModalAberto(false)
          setSetorEdicao(null)
        }}
        onOk={() => form.submit()}
        okText="Salvar"
        cancelText="Cancelar"
        confirmLoading={salvando}
        destroyOnClose
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={(valores) => void salvar(valores)}
        >
          <Form.Item
            name="codigo"
            label="Código"
            rules={[
              { required: true, message: 'Informe o código do setor.' },
              { max: 30, message: 'No máximo 30 caracteres.' },
            ]}
          >
            <Input
              placeholder="Ex.: S01"
              disabled={setorEdicao?.codigo === 'GERAL'}
            />
          </Form.Item>

          <Form.Item
            name="nome"
            label="Nome"
            rules={[
              { required: true, message: 'Informe o nome do setor.' },
              { max: 100, message: 'No máximo 100 caracteres.' },
            ]}
          >
            <Input placeholder="Ex.: Mercearia" />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
