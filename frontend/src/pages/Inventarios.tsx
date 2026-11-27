import { useCallback, useEffect, useState } from 'react'
import {
  Plus,
  RefreshCw,
  AlertCircle,
  Pencil,
  Building2,
  PlayCircle,
  CheckCircle2,
  XCircle,
  Trash2,
  Upload,
} from 'lucide-react'
import {
  Alert,
  Button,
  Card,
  Descriptions,
  Empty,
  Form,
  Input,
  Modal,
  Progress,
  Select,
  Space,
  Spin,
  Table,
  Tag,
  message,
} from 'antd'
import type { ColumnsType } from 'antd/es/table'
import api from '../services/api'
import { useAuth } from '../hooks/AuthContext'
import './Inventarios.css'

interface Inventario {
  id: number
  codigo: string
  descricao: string
  status: string
  criado_por: number
  criado_em: string | null
  aberto_em: string | null
  finalizado_em: string | null
  observacao: string | null
}

interface Setor {
  id: number
  codigo: string
  nome: string
  ativo: boolean
}

interface SetorInventario {
  id: number
  codigo: string
  nome: string
  ativo: boolean
  setor_ativo: boolean
  associado_em: string | null
}

interface FormularioInventario {
  codigo?: string
  descricao: string
  observacao?: string
  setor_ids?: number[]
}

interface Importacao {
  id: number
  inventario_id: number
  status: string
  usuario_id: number
  inicio_em: string | null
  finalizado_em: string | null
  total_oracle: number
  total_importado: number
  total_erros: number
  total_sem_codigo: number
  lote_atual: number
  ultimo_item_oracle: number | null
  mensagem_erro: string | null
  criado_em: string | null
  atualizado_em: string | null
}

const nomesStatusImportacao: Record<string, string> = {
  PENDENTE: 'Pendente',
  EXECUTANDO: 'Em execução',
  CONCLUIDA: 'Concluída',
  ERRO: 'Erro',
}

const coresStatusImportacao: Record<string, string> = {
  PENDENTE: 'default',
  EXECUTANDO: 'processing',
  CONCLUIDA: 'success',
  ERRO: 'error',
}

function houveErro404(erro: unknown): boolean {
  return (
    (erro as { response?: { status?: number } })?.response?.status === 404
  )
}

const nomesStatus: Record<string, string> = {
  RASCUNHO: 'Rascunho',
  ABERTO: 'Aberto',
  FINALIZADO: 'Finalizado',
  CANCELADO: 'Cancelado',
}

const coresStatus: Record<string, string> = {
  RASCUNHO: 'default',
  ABERTO: 'processing',
  FINALIZADO: 'success',
  CANCELADO: 'error',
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

function formatarNumero(valor: number | null | undefined): string {
  return new Intl.NumberFormat('pt-BR').format(valor ?? 0)
}

export default function Inventarios() {
  const { temPermissao } = useAuth()

  const [inventarios, setInventarios] = useState<Inventario[]>([])
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState<string | null>(null)

  const [setoresAtivos, setSetoresAtivos] = useState<Setor[]>([])

  const [modalCriacaoAberto, setModalCriacaoAberto] = useState(false)
  const [salvando, setSalvando] = useState(false)
  const [formCriacao] = Form.useForm<FormularioInventario>()

  const [inventarioEdicao, setInventarioEdicao] = useState<Inventario | null>(
    null,
  )
  const [formEdicao] = Form.useForm<FormularioInventario>()

  const [inventarioSetores, setInventarioSetores] = useState<Inventario | null>(
    null,
  )
  const [setoresVinculados, setSetoresVinculados] = useState<SetorInventario[]>(
    [],
  )
  const [carregandoSetores, setCarregandoSetores] = useState(false)
  const [setorParaAdicionar, setSetorParaAdicionar] = useState<number | null>(
    null,
  )
  const [processandoSetor, setProcessandoSetor] = useState(false)

  const [inventarioCancelamento, setInventarioCancelamento] =
    useState<Inventario | null>(null)
  const [justificativa, setJustificativa] = useState('')
  const [cancelando, setCancelando] = useState(false)

  const [inventarioImportacao, setInventarioImportacao] =
    useState<Inventario | null>(null)
  const [importacao, setImportacao] = useState<Importacao | null>(null)
  const [carregandoImportacao, setCarregandoImportacao] = useState(false)
  const [semImportacao, setSemImportacao] = useState(false)
  const [acionandoImportacao, setAcionandoImportacao] = useState(false)

  const [mensagemApi, contextoMensagem] = message.useMessage()

  const podeCriar = temPermissao('inventario.criar')
  const podeEditar = temPermissao('inventario.editar')
  const podeFinalizar = temPermissao('inventario.finalizar')
  const podeCancelar = temPermissao('inventario.cancelar')
  const podeImportar = temPermissao('importacao.iniciar')

  const carregarInventarios = useCallback(async () => {
    setCarregando(true)
    setErro(null)

    try {
      const resposta = await api.get<{
        success: boolean
        inventarios: Inventario[]
        message?: string
      }>('/inventarios')

      if (!resposta.data.success) {
        throw new Error(
          resposta.data.message ||
            'Não foi possível carregar os inventários.',
        )
      }

      setInventarios(resposta.data.inventarios ?? [])
    } catch (erro: unknown) {
      setErro(extrairMensagemErro(erro))
      setInventarios([])
    } finally {
      setCarregando(false)
    }
  }, [])

  const carregarSetoresAtivos = useCallback(async () => {
    try {
      const resposta = await api.get<{ success: boolean; setores: Setor[] }>(
        '/setores',
        { params: { apenas_ativos: 'true' } },
      )

      if (resposta.data.success) {
        setSetoresAtivos(resposta.data.setores ?? [])
      }
    } catch {
      setSetoresAtivos([])
    }
  }, [])

  useEffect(() => {
    void carregarInventarios()
  }, [carregarInventarios])

  useEffect(() => {
    void carregarSetoresAtivos()
  }, [carregarSetoresAtivos])

  const criarInventario = async (valores: FormularioInventario) => {
    setSalvando(true)

    try {
      const resposta = await api.post<{ success: boolean; message: string }>(
        '/inventarios',
        {
          codigo: valores.codigo,
          descricao: valores.descricao,
          observacao: valores.observacao,
          setor_ids: valores.setor_ids ?? [],
        },
      )

      mensagemApi.success(
        resposta.data.message || 'Inventário criado com sucesso.',
      )

      setModalCriacaoAberto(false)
      formCriacao.resetFields()
      await carregarInventarios()
    } catch (erro: unknown) {
      mensagemApi.error(extrairMensagemErro(erro))
    } finally {
      setSalvando(false)
    }
  }

  const abrirEdicao = (inventario: Inventario) => {
    setInventarioEdicao(inventario)
    formEdicao.setFieldsValue({
      descricao: inventario.descricao,
      observacao: inventario.observacao ?? undefined,
    })
  }

  const salvarEdicao = async (valores: FormularioInventario) => {
    if (!inventarioEdicao) return

    setSalvando(true)

    try {
      const resposta = await api.put<{ success: boolean; message: string }>(
        `/inventarios/${inventarioEdicao.id}`,
        {
          descricao: valores.descricao,
          observacao: valores.observacao ?? '',
        },
      )

      mensagemApi.success(
        resposta.data.message || 'Inventário atualizado com sucesso.',
      )

      setInventarioEdicao(null)
      await carregarInventarios()
    } catch (erro: unknown) {
      mensagemApi.error(extrairMensagemErro(erro))
    } finally {
      setSalvando(false)
    }
  }

  const abrirSetores = async (inventario: Inventario) => {
    setInventarioSetores(inventario)
    setSetorParaAdicionar(null)
    setCarregandoSetores(true)

    try {
      const resposta = await api.get<{
        success: boolean
        message?: string
        setores: SetorInventario[]
      }>(`/inventarios/${inventario.id}/setores`)

      if (!resposta.data.success) {
        throw new Error(
          resposta.data.message ||
            'Não foi possível carregar os setores do inventário.',
        )
      }

      setSetoresVinculados(resposta.data.setores ?? [])
    } catch (erro: unknown) {
      mensagemApi.error(extrairMensagemErro(erro))
      setSetoresVinculados([])
    } finally {
      setCarregandoSetores(false)
    }
  }

  const recarregarSetoresVinculados = async (inventarioId: number) => {
    const resposta = await api.get<{
      success: boolean
      setores: SetorInventario[]
    }>(`/inventarios/${inventarioId}/setores`)

    if (resposta.data.success) {
      setSetoresVinculados(resposta.data.setores ?? [])
    }
  }

  const adicionarSetor = async () => {
    if (!inventarioSetores || !setorParaAdicionar) {
      mensagemApi.warning('Selecione um setor para associar.')
      return
    }

    setProcessandoSetor(true)

    try {
      await api.post(`/inventarios/${inventarioSetores.id}/setores`, {
        setor_ids: [setorParaAdicionar],
      })

      mensagemApi.success('Setor associado com sucesso.')
      setSetorParaAdicionar(null)
      await recarregarSetoresVinculados(inventarioSetores.id)
    } catch (erro: unknown) {
      mensagemApi.error(extrairMensagemErro(erro))
    } finally {
      setProcessandoSetor(false)
    }
  }

  const removerSetor = (setor: SetorInventario) => {
    if (!inventarioSetores) return

    Modal.confirm({
      title: 'Desassociar setor',
      content: `Deseja desassociar o setor "${setor.codigo} — ${setor.nome}" deste inventário?`,
      okText: 'Desassociar',
      cancelText: 'Cancelar',
      okButtonProps: { danger: true },
      onOk: async () => {
        try {
          await api.delete(
            `/inventarios/${inventarioSetores.id}/setores/${setor.id}`,
          )

          mensagemApi.success('Setor desassociado com sucesso.')
          await recarregarSetoresVinculados(inventarioSetores.id)
        } catch (erro: unknown) {
          mensagemApi.error(extrairMensagemErro(erro))
        }
      },
    })
  }

  const abrirInventario = (inventario: Inventario) => {
    Modal.confirm({
      title: 'Abrir inventário',
      content:
        'Após abrir, o inventário ficará disponível para contagem e não poderá mais ser editado. Deseja continuar?',
      okText: 'Abrir',
      cancelText: 'Cancelar',
      onOk: async () => {
        try {
          const resposta = await api.post<{ message: string }>(
            `/inventarios/${inventario.id}/abrir`,
          )

          mensagemApi.success(
            resposta.data.message || 'Inventário aberto com sucesso.',
          )

          await carregarInventarios()
        } catch (erro: unknown) {
          mensagemApi.error(extrairMensagemErro(erro))
        }
      },
    })
  }

  const finalizarInventario = (inventario: Inventario) => {
    Modal.confirm({
      title: 'Finalizar inventário',
      content:
        'Após finalizar, o inventário não aceitará novas contagens. Deseja continuar?',
      okText: 'Finalizar',
      cancelText: 'Cancelar',
      okButtonProps: { danger: true },
      onOk: async () => {
        try {
          const resposta = await api.post<{ message: string }>(
            `/inventarios/${inventario.id}/finalizar`,
          )

          mensagemApi.success(
            resposta.data.message || 'Inventário finalizado com sucesso.',
          )

          await carregarInventarios()
        } catch (erro: unknown) {
          mensagemApi.error(extrairMensagemErro(erro))
        }
      },
    })
  }

  const confirmarCancelamento = async () => {
    if (!inventarioCancelamento) return

    if (!justificativa.trim()) {
      mensagemApi.warning('Informe a justificativa do cancelamento.')
      return
    }

    setCancelando(true)

    try {
      const resposta = await api.post<{ message: string }>(
        `/inventarios/${inventarioCancelamento.id}/cancelar`,
        { justificativa: justificativa.trim() },
      )

      mensagemApi.success(
        resposta.data.message || 'Inventário cancelado com sucesso.',
      )

      setInventarioCancelamento(null)
      setJustificativa('')
      await carregarInventarios()
    } catch (erro: unknown) {
      mensagemApi.error(extrairMensagemErro(erro))
    } finally {
      setCancelando(false)
    }
  }

  const carregarImportacao = useCallback(
    async (inventarioId: number) => {
      setCarregandoImportacao(true)

      try {
        const resposta = await api.get<{
          success: boolean
          importacao: Importacao
        }>(`/inventarios/${inventarioId}/importacao`)

        if (resposta.data.success) {
          setImportacao(resposta.data.importacao ?? null)
          setSemImportacao(false)
        }
      } catch (erro: unknown) {
        if (houveErro404(erro)) {
          setImportacao(null)
          setSemImportacao(true)
        } else {
          mensagemApi.error(extrairMensagemErro(erro))
          setImportacao(null)
        }
      } finally {
        setCarregandoImportacao(false)
      }
    },
    [mensagemApi],
  )

  useEffect(() => {
    if (!inventarioImportacao) return

    const status = importacao?.status

    if (status !== 'PENDENTE' && status !== 'EXECUTANDO') return

    const identificador = window.setInterval(() => {
      void carregarImportacao(inventarioImportacao.id)
    }, 3000)

    return () => window.clearInterval(identificador)
  }, [inventarioImportacao, importacao?.status, carregarImportacao])

  const abrirImportacao = (inventario: Inventario) => {
    setInventarioImportacao(inventario)
    setImportacao(null)
    setSemImportacao(false)
    void carregarImportacao(inventario.id)
  }

  const solicitarImportacao = async () => {
    if (!inventarioImportacao) return

    setAcionandoImportacao(true)

    try {
      const resposta = await api.post<{ message: string }>(
        `/inventarios/${inventarioImportacao.id}/importacao`,
      )

      mensagemApi.success(
        resposta.data.message || 'Importação solicitada com sucesso.',
      )

      await carregarImportacao(inventarioImportacao.id)
    } catch (erro: unknown) {
      mensagemApi.error(extrairMensagemErro(erro))
    } finally {
      setAcionandoImportacao(false)
    }
  }

  const processarImportacao = async () => {
    if (!inventarioImportacao) return

    setAcionandoImportacao(true)

    try {
      const resposta = await api.post<{ message: string }>(
        `/inventarios/${inventarioImportacao.id}/importacao/processar`,
      )

      mensagemApi.success(
        resposta.data.message || 'Processamento da importação iniciado.',
      )

      await carregarImportacao(inventarioImportacao.id)
    } catch (erro: unknown) {
      mensagemApi.error(extrairMensagemErro(erro))
    } finally {
      setAcionandoImportacao(false)
    }
  }

  const colunas: ColumnsType<Inventario> = [
    {
      title: 'Código',
      dataIndex: 'codigo',
      key: 'codigo',
      width: 150,
      render: (valor: string) => <strong>{valor}</strong>,
    },
    {
      title: 'Descrição',
      dataIndex: 'descricao',
      key: 'descricao',
      render: (valor: string, inventario) => (
        <div className="inventarios-descricao-cell">
          <span>{valor}</span>
          {inventario.observacao && <small>{inventario.observacao}</small>}
        </div>
      ),
    },
    {
      title: 'Situação',
      dataIndex: 'status',
      key: 'status',
      width: 130,
      render: (valor: string) => (
        <Tag color={coresStatus[valor] ?? 'default'}>
          {nomesStatus[valor] ?? valor}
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
      width: 260,
      align: 'right',
      render: (_, inventario) => {
        const rascunho = inventario.status === 'RASCUNHO'
        const aberto = inventario.status === 'ABERTO'
        const cancelavel = rascunho || aberto

        return (
          <Space size={4} wrap>
            {podeEditar && rascunho && (
              <>
                <Button
                  type="text"
                  size="small"
                  icon={<Pencil size={14} />}
                  onClick={() => abrirEdicao(inventario)}
                >
                  Editar
                </Button>
                <Button
                  type="text"
                  size="small"
                  icon={<Building2 size={14} />}
                  onClick={() => void abrirSetores(inventario)}
                >
                  Setores
                </Button>
                {podeImportar && (
                  <Button
                    type="text"
                    size="small"
                    icon={<Upload size={14} />}
                    onClick={() => abrirImportacao(inventario)}
                  >
                    Importar
                  </Button>
                )}
                <Button
                  type="text"
                  size="small"
                  icon={<PlayCircle size={14} />}
                  onClick={() => abrirInventario(inventario)}
                >
                  Abrir
                </Button>
              </>
            )}

            {podeFinalizar && aberto && (
              <Button
                type="text"
                size="small"
                icon={<CheckCircle2 size={14} />}
                onClick={() => finalizarInventario(inventario)}
              >
                Finalizar
              </Button>
            )}

            {podeCancelar && cancelavel && (
              <Button
                type="text"
                size="small"
                danger
                icon={<XCircle size={14} />}
                onClick={() => {
                  setInventarioCancelamento(inventario)
                  setJustificativa('')
                }}
              >
                Cancelar
              </Button>
            )}
          </Space>
        )
      },
    },
  ]

  const opcoesSetores = setoresAtivos.map((setor) => ({
    value: setor.id,
    label: `${setor.codigo} — ${setor.nome}`,
  }))

  const idsVinculados = new Set(setoresVinculados.map((setor) => setor.id))

  const opcoesAdicionar = setoresAtivos
    .filter((setor) => !idsVinculados.has(setor.id))
    .map((setor) => ({
      value: setor.id,
      label: `${setor.codigo} — ${setor.nome}`,
    }))

  return (
    <div className="inventarios-page">
      {contextoMensagem}

      <div className="inventarios-heading">
        <div>
          <span className="inventarios-eyebrow">GESTÃO</span>
          <h1>Inventários</h1>
          <p>Crie, prepare e acompanhe a situação dos inventários.</p>
        </div>

        <Space>
          <Button
            icon={
              <RefreshCw
                size={15}
                className={carregando ? 'inventarios-spinning' : ''}
              />
            }
            loading={carregando}
            onClick={() => void carregarInventarios()}
          >
            Atualizar
          </Button>

          {podeCriar && (
            <Button
              type="primary"
              icon={<Plus size={15} />}
              onClick={() => {
                formCriacao.resetFields()
                setModalCriacaoAberto(true)
              }}
            >
              Novo inventário
            </Button>
          )}
        </Space>
      </div>

      {erro && (
        <Alert
          className="inventarios-erro"
          type="error"
          showIcon
          icon={<AlertCircle size={18} />}
          message="Não foi possível carregar os inventários"
          description={erro}
          action={
            <Button size="small" onClick={() => void carregarInventarios()}>
              Tentar novamente
            </Button>
          }
        />
      )}

      <Card className="inventarios-lista-card" bordered={false}>
        <Table<Inventario>
          rowKey="id"
          loading={carregando}
          columns={colunas}
          dataSource={inventarios}
          pagination={{ pageSize: 20, showSizeChanger: false }}
          size="middle"
          scroll={{ x: 900 }}
          locale={{
            emptyText: (
              <Empty
                image={Empty.PRESENTED_IMAGE_SIMPLE}
                description="Nenhum inventário cadastrado."
              />
            ),
          }}
        />
      </Card>

      <Modal
        title="Novo inventário"
        open={modalCriacaoAberto}
        onCancel={() => setModalCriacaoAberto(false)}
        onOk={() => formCriacao.submit()}
        okText="Criar"
        cancelText="Cancelar"
        confirmLoading={salvando}
        destroyOnClose
      >
        <Form
          form={formCriacao}
          layout="vertical"
          onFinish={(valores) => void criarInventario(valores)}
        >
          <Form.Item
            name="codigo"
            label="Código"
            rules={[
              { required: true, message: 'Informe o código do inventário.' },
              { max: 30, message: 'No máximo 30 caracteres.' },
            ]}
          >
            <Input placeholder="Ex.: INV-2026-01" />
          </Form.Item>

          <Form.Item
            name="descricao"
            label="Descrição"
            rules={[
              { required: true, message: 'Informe a descrição.' },
              { max: 200, message: 'No máximo 200 caracteres.' },
            ]}
          >
            <Input placeholder="Ex.: Inventário anual 2026" />
          </Form.Item>

          <Form.Item name="setor_ids" label="Setores">
            <Select
              mode="multiple"
              allowClear
              placeholder="Selecione os setores (opcional)"
              options={opcoesSetores}
            />
          </Form.Item>

          <Form.Item name="observacao" label="Observação">
            <Input.TextArea rows={3} placeholder="Observação (opcional)" />
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title="Editar inventário"
        open={Boolean(inventarioEdicao)}
        onCancel={() => setInventarioEdicao(null)}
        onOk={() => formEdicao.submit()}
        okText="Salvar"
        cancelText="Cancelar"
        confirmLoading={salvando}
        destroyOnClose
      >
        <Form
          form={formEdicao}
          layout="vertical"
          onFinish={(valores) => void salvarEdicao(valores)}
        >
          <Form.Item
            name="descricao"
            label="Descrição"
            rules={[
              { required: true, message: 'Informe a descrição.' },
              { max: 200, message: 'No máximo 200 caracteres.' },
            ]}
          >
            <Input />
          </Form.Item>

          <Form.Item name="observacao" label="Observação">
            <Input.TextArea rows={3} />
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title={`Setores do inventário ${inventarioSetores?.codigo ?? ''}`}
        open={Boolean(inventarioSetores)}
        onCancel={() => setInventarioSetores(null)}
        footer={
          <Button onClick={() => setInventarioSetores(null)}>Fechar</Button>
        }
        width={640}
      >
        <div className="inventarios-setores-add">
          <Select
            placeholder="Selecione um setor para associar"
            value={setorParaAdicionar ?? undefined}
            onChange={(valor) => setSetorParaAdicionar(valor)}
            options={opcoesAdicionar}
            className="inventarios-setores-select"
            notFoundContent="Nenhum setor disponível"
          />
          <Button
            type="primary"
            icon={<Plus size={15} />}
            loading={processandoSetor}
            onClick={() => void adicionarSetor()}
          >
            Associar
          </Button>
        </div>

        {carregandoSetores ? (
          <div className="inventarios-setores-loading">
            <Spin />
          </div>
        ) : (
          <Table<SetorInventario>
            rowKey="id"
            size="small"
            pagination={false}
            dataSource={setoresVinculados}
            locale={{ emptyText: 'Nenhum setor associado.' }}
            columns={[
              {
                title: 'Código',
                dataIndex: 'codigo',
                key: 'codigo',
                width: 130,
              },
              {
                title: 'Nome',
                dataIndex: 'nome',
                key: 'nome',
              },
              {
                title: 'Associação',
                key: 'associacao',
                width: 130,
                render: (_, setor) => (
                  <Tag color={setor.ativo ? 'green' : 'default'}>
                    {setor.ativo ? 'Ativa' : 'Inativa'}
                  </Tag>
                ),
              },
              {
                title: '',
                key: 'acao',
                width: 60,
                align: 'right',
                render: (_, setor) =>
                  setor.ativo ? (
                    <Button
                      type="text"
                      danger
                      size="small"
                      icon={<Trash2 size={14} />}
                      onClick={() => removerSetor(setor)}
                    />
                  ) : null,
              },
            ]}
          />
        )}
      </Modal>

      <Modal
        title="Cancelar inventário"
        open={Boolean(inventarioCancelamento)}
        onCancel={() => {
          setInventarioCancelamento(null)
          setJustificativa('')
        }}
        onOk={() => void confirmarCancelamento()}
        okText="Cancelar inventário"
        okButtonProps={{ danger: true }}
        cancelText="Voltar"
        confirmLoading={cancelando}
      >
        <p className="inventarios-aviso">
          Informe a justificativa para cancelar{' '}
          <strong>{inventarioCancelamento?.codigo}</strong>.
        </p>

        <Input.TextArea
          rows={3}
          maxLength={2000}
          value={justificativa}
          onChange={(evento) => setJustificativa(evento.target.value)}
          placeholder="Justificativa obrigatória"
        />
      </Modal>

      <Modal
        title={`Importação do catálogo — ${inventarioImportacao?.codigo ?? ''}`}
        open={Boolean(inventarioImportacao)}
        onCancel={() => setInventarioImportacao(null)}
        footer={
          <Button onClick={() => setInventarioImportacao(null)}>Fechar</Button>
        }
        width={560}
      >
        {carregandoImportacao && !importacao && !semImportacao ? (
          <div className="inventarios-setores-loading">
            <Spin />
          </div>
        ) : semImportacao ? (
          <>
            <Alert
              type="info"
              showIcon
              message="Importação não solicitada"
              description="O catálogo Oracle precisa ser importado e concluído antes de abrir o inventário."
            />

            <Button
              type="primary"
              icon={<Upload size={15} />}
              loading={acionandoImportacao}
              className="inventarios-importacao-acao"
              onClick={() => void solicitarImportacao()}
            >
              Solicitar importação
            </Button>
          </>
        ) : importacao ? (
          <>
            <Descriptions column={1} size="small" bordered>
              <Descriptions.Item label="Situação">
                <Tag color={coresStatusImportacao[importacao.status] ?? 'default'}>
                  {nomesStatusImportacao[importacao.status] ?? importacao.status}
                </Tag>
              </Descriptions.Item>

              <Descriptions.Item label="Progresso">
                {importacao.total_oracle > 0
                  ? `${formatarNumero(importacao.total_importado)} de ${formatarNumero(importacao.total_oracle)}`
                  : 'Aguardando início'}
              </Descriptions.Item>

              <Descriptions.Item label="Registros com erro">
                {formatarNumero(importacao.total_erros)}
              </Descriptions.Item>

              <Descriptions.Item label="Sem código">
                {formatarNumero(importacao.total_sem_codigo)}
              </Descriptions.Item>

              <Descriptions.Item label="Início">
                {formatarData(importacao.inicio_em)}
              </Descriptions.Item>

              <Descriptions.Item label="Concluído em">
                {formatarData(importacao.finalizado_em)}
              </Descriptions.Item>
            </Descriptions>

            {importacao.status === 'EXECUTANDO' && (
              <Progress
                className="inventarios-importacao-progresso"
                status="active"
                percent={
                  importacao.total_oracle > 0
                    ? Math.min(
                        100,
                        Math.round(
                          (importacao.total_importado /
                            importacao.total_oracle) *
                            100,
                        ),
                      )
                    : 0
                }
              />
            )}

            {importacao.status === 'ERRO' && (
              <Alert
                className="inventarios-importacao-alerta"
                type="error"
                showIcon
                message="Falha na importação"
                description={
                  importacao.mensagem_erro || 'Erro não detalhado pelo servidor.'
                }
              />
            )}

            {importacao.status === 'CONCLUIDA' && (
              <Alert
                className="inventarios-importacao-alerta"
                type="success"
                showIcon
                message="Importação concluída"
                description="O catálogo foi importado e o inventário já pode ser aberto."
              />
            )}

            {(importacao.status === 'PENDENTE' ||
              importacao.status === 'ERRO') && (
              <Button
                type="primary"
                icon={<PlayCircle size={15} />}
                loading={acionandoImportacao}
                className="inventarios-importacao-acao"
                onClick={() => void processarImportacao()}
              >
                {importacao.status === 'ERRO'
                  ? 'Reiniciar importação'
                  : 'Processar agora'}
              </Button>
            )}
          </>
        ) : null}
      </Modal>
    </div>
  )
}
