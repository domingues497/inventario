import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  FileBarChart,
  Download,
  RefreshCw,
  Building2,
  ClipboardList,
  Package,
  Hash,
  AlertCircle,
  Filter,
} from 'lucide-react'
import {
  Alert,
  Button,
  Card,
  Empty,
  Select,
  Space,
  Spin,
  Table,
  Tag,
  message,
} from 'antd'
import type { ColumnsType } from 'antd/es/table'
import api from '../services/api'
import './Relatorios.css'

interface SetorOperacional {
  id: number
  codigo: string
  nome: string
}

interface InventarioOperacional {
  id: number
  codigo: string
  descricao: string
  status: string
  setores: SetorOperacional[]
}

interface ProdutoRelatorio {
  produto_id: number
  codigo_lido: string
  codigo_principal: string | null
  descricao: string
  unidade: string | null
  grupo: string | null
  descricao_grupo: string | null
  cadastrado_oracle: boolean
  quantidade: string
}

interface RelatorioResponse {
  success: boolean
  inventario: {
    id: number
    codigo: string
    descricao: string
    status: string
  }
  setor: SetorOperacional | null
  total_produtos: number
  total_unidades: string
  produtos: ProdutoRelatorio[]
  message?: string
}

interface ColetaResumo {
  id: number
  status: string
  operador_id: number
  operador: string | null
  total_itens: number
  ultimo_registro_em: string | null
  aberta_em: string | null
  finalizada_em: string | null
}

interface ColetasResponse {
  success: boolean
  total: number
  coletas: ColetaResumo[]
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

function formatarQuantidade(valor: string | number): string {
  const numero = Number(valor)
  if (Number.isNaN(numero)) return String(valor)

  return new Intl.NumberFormat('pt-BR', {
    maximumFractionDigits: 4,
  }).format(numero)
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

export default function Relatorios() {
  const [inventarios, setInventarios] = useState<InventarioOperacional[]>([])
  const [carregandoInventarios, setCarregandoInventarios] = useState(true)
  const [erroInventarios, setErroInventarios] = useState<string | null>(null)

  const [inventarioId, setInventarioId] = useState<number | null>(null)
  const [setorId, setSetorId] = useState<number | null>(null)

  const [relatorio, setRelatorio] = useState<RelatorioResponse | null>(null)
  const [carregandoRelatorio, setCarregandoRelatorio] = useState(false)
  const [erroRelatorio, setErroRelatorio] = useState<string | null>(null)
  const [exportando, setExportando] = useState(false)

  const [coletas, setColetas] = useState<ColetaResumo[]>([])
  const [carregandoColetas, setCarregandoColetas] = useState(true)
  const [erroColetas, setErroColetas] = useState<string | null>(null)
  const [exportandoColeta, setExportandoColeta] = useState<number | null>(null)

  const [mensagemApi, contextoMensagem] = message.useMessage()

  const inventarioSelecionado = useMemo(
    () => inventarios.find((item) => item.id === inventarioId) ?? null,
    [inventarios, inventarioId],
  )

  const setoresDisponiveis = inventarioSelecionado?.setores ?? []

  const carregarInventarios = useCallback(async () => {
    setCarregandoInventarios(true)
    setErroInventarios(null)

    try {
      const resposta = await api.get<{
        success: boolean
        inventarios: InventarioOperacional[]
        message?: string
      }>('/operacional/inventarios-setores')

      if (!resposta.data.success) {
        throw new Error(
          resposta.data.message ||
            'Não foi possível carregar os inventários autorizados.',
        )
      }

      setInventarios(resposta.data.inventarios ?? [])
    } catch (erro: unknown) {
      setErroInventarios(extrairMensagemErro(erro))
      setInventarios([])
    } finally {
      setCarregandoInventarios(false)
    }
  }, [])

  useEffect(() => {
    void carregarInventarios()
  }, [carregarInventarios])

  const carregarColetas = useCallback(async () => {
    setCarregandoColetas(true)
    setErroColetas(null)

    try {
      const resposta = await api.get<ColetasResponse>('/relatorios/coletas')

      if (!resposta.data.success) {
        throw new Error(
          resposta.data.message || 'Não foi possível carregar as coletas.',
        )
      }

      setColetas(resposta.data.coletas ?? [])
    } catch (erro: unknown) {
      setErroColetas(extrairMensagemErro(erro))
      setColetas([])
    } finally {
      setCarregandoColetas(false)
    }
  }, [])

  useEffect(() => {
    void carregarColetas()
  }, [carregarColetas])

  const exportarColetaTxt = async (coletaId: number) => {
    setExportandoColeta(coletaId)

    try {
      const resposta = await api.get(`/relatorios/coletas/${coletaId}/txt`, {
        responseType: 'blob',
      })

      const disposicao = (resposta.headers['content-disposition'] as string) || ''
      const encontrado = disposicao.match(/filename="?([^";]+)"?/)
      const nomeArquivo = encontrado?.[1] || `arq${coletaId}.txt`

      const endereco = URL.createObjectURL(
        new Blob([resposta.data as BlobPart], {
          type: 'text/plain;charset=utf-8',
        }),
      )

      const link = document.createElement('a')
      link.href = endereco
      link.download = nomeArquivo
      document.body.appendChild(link)
      link.click()
      link.remove()
      URL.revokeObjectURL(endereco)

      mensagemApi.success('Exportação concluída.')
    } catch (erro: unknown) {
      mensagemApi.error(extrairMensagemErro(erro))
    } finally {
      setExportandoColeta(null)
    }
  }

  const gerarRelatorio = async () => {
    if (!inventarioId) {
      mensagemApi.warning('Selecione um inventário.')
      return
    }

    setCarregandoRelatorio(true)
    setErroRelatorio(null)

    try {
      const parametros = setorId ? { setor_id: setorId } : {}

      const resposta = await api.get<RelatorioResponse>(
        `/relatorios/primeira-contagem/${inventarioId}`,
        { params: parametros },
      )

      if (!resposta.data.success) {
        throw new Error(
          resposta.data.message || 'Não foi possível gerar o relatório.',
        )
      }

      setRelatorio(resposta.data)
    } catch (erro: unknown) {
      setErroRelatorio(extrairMensagemErro(erro))
      setRelatorio(null)
    } finally {
      setCarregandoRelatorio(false)
    }
  }

  const exportarTxt = async () => {
    if (!inventarioId) {
      mensagemApi.warning('Selecione um inventário.')
      return
    }

    setExportando(true)

    try {
      const parametros = setorId ? { setor_id: setorId } : {}

      const resposta = await api.get(
        `/relatorios/primeira-contagem/${inventarioId}/txt`,
        { params: parametros, responseType: 'blob' },
      )

      const disposicao = (resposta.headers['content-disposition'] as string) || ''
      const encontrado = disposicao.match(/filename="?([^";]+)"?/)
      const nomeArquivo =
        encontrado?.[1] || `primeira_contagem_${inventarioId}.txt`

      const endereco = URL.createObjectURL(
        new Blob([resposta.data], { type: 'text/plain;charset=utf-8' }),
      )

      const link = document.createElement('a')
      link.href = endereco
      link.download = nomeArquivo
      document.body.appendChild(link)
      link.click()
      link.remove()
      URL.revokeObjectURL(endereco)

      mensagemApi.success('Exportação concluída.')
    } catch (erro: unknown) {
      mensagemApi.error(extrairMensagemErro(erro))
    } finally {
      setExportando(false)
    }
  }

  const colunas: ColumnsType<ProdutoRelatorio> = [
    {
      title: 'Código',
      key: 'codigo',
      width: 170,
      render: (_, produto) => (
        <div className="relatorios-codigo-cell">
          <strong>{produto.codigo_lido || '—'}</strong>
        </div>
      ),
    },
    {
      title: 'Descrição',
      dataIndex: 'descricao',
      key: 'descricao',
      render: (valor: string, produto) => (
        <div className="relatorios-descricao-cell">
          <span>{valor}</span>
          {!produto.cadastrado_oracle && (
            <Tag color="orange">Não cadastrado</Tag>
          )}
        </div>
      ),
    },
    {
      title: 'Unidade',
      dataIndex: 'unidade',
      key: 'unidade',
      width: 110,
      render: (valor: string | null) => valor || '—',
    },
    {
      title: 'Grupo',
      key: 'grupo',
      width: 200,
      render: (_, produto) =>
        produto.descricao_grupo || produto.grupo || '—',
    },
    {
      title: 'Quantidade',
      dataIndex: 'quantidade',
      key: 'quantidade',
      width: 130,
      align: 'right',
      render: (valor: string) => (
        <strong className="relatorios-quantidade">
          {formatarQuantidade(valor)}
        </strong>
      ),
    },
  ]

  const colunasColetas: ColumnsType<ColetaResumo> = [
    {
      title: 'Coleta',
      dataIndex: 'id',
      key: 'id',
      width: 90,
      render: (valor: number) => (
        <strong className="relatorios-coleta-id">#{valor}</strong>
      ),
    },
    {
      title: 'Operador',
      dataIndex: 'operador',
      key: 'operador',
      render: (valor: string | null) => valor || '—',
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      width: 130,
      render: (valor: string) => (
        <Tag color={valor === 'ABERTA' ? 'green' : 'blue'}>{valor}</Tag>
      ),
    },
    {
      title: 'Registros',
      dataIndex: 'total_itens',
      key: 'total_itens',
      width: 110,
      align: 'right',
    },
    {
      title: 'Último registro',
      dataIndex: 'ultimo_registro_em',
      key: 'ultimo_registro_em',
      width: 160,
      render: (valor: string | null) => formatarData(valor),
    },
    {
      title: 'Aberta em',
      dataIndex: 'aberta_em',
      key: 'aberta_em',
      width: 160,
      render: (valor: string | null) => formatarData(valor),
    },
    {
      title: 'Finalizada em',
      dataIndex: 'finalizada_em',
      key: 'finalizada_em',
      width: 160,
      render: (valor: string | null) => formatarData(valor),
    },
    {
      title: 'Arquivo',
      key: 'arquivo',
      width: 150,
      render: (_, coleta) => (
        <Button
          size="small"
          icon={<Download size={14} />}
          loading={exportandoColeta === coleta.id}
          onClick={() => void exportarColetaTxt(coleta.id)}
        >
          arq{coleta.id}.txt
        </Button>
      ),
    },
  ]

  const renderTotais = () => {
    if (!relatorio) return null

    return (
      <div className="relatorios-totais">
        <div className="relatorios-total-item">
          <div className="relatorios-total-icon blue">
            <Package size={19} />
          </div>
          <div>
            <span>Produtos com leitura</span>
            <strong>{formatarQuantidade(relatorio.total_produtos)}</strong>
          </div>
        </div>

        <div className="relatorios-total-item">
          <div className="relatorios-total-icon green">
            <Hash size={19} />
          </div>
          <div>
            <span>Total de unidades</span>
            <strong>{formatarQuantidade(relatorio.total_unidades)}</strong>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="relatorios-page">
      {contextoMensagem}

      <div className="relatorios-heading">
        <div>
          <span className="relatorios-eyebrow">ANÁLISE</span>
          <h1>Relatórios</h1>
          <p>Consulte o resultado da primeira contagem por inventário e setor.</p>
        </div>

        <Space>
          <Button
            icon={
              <RefreshCw
                size={15}
                className={carregandoInventarios ? 'relatorios-spinning' : ''}
              />
            }
            loading={carregandoInventarios}
            onClick={() => void carregarInventarios()}
          >
            Atualizar
          </Button>

          <Button
            type="primary"
            icon={<Download size={15} />}
            loading={exportando}
            disabled={!inventarioId}
            onClick={() => void exportarTxt()}
          >
            Exportar TXT
          </Button>
        </Space>
      </div>

      {erroInventarios ? (
        <Alert
          className="relatorios-erro"
          type="error"
          showIcon
          icon={<AlertCircle size={18} />}
          message="Não foi possível carregar os inventários autorizados"
          description={erroInventarios}
          action={
            <Button size="small" onClick={() => void carregarInventarios()}>
              Tentar novamente
            </Button>
          }
        />
      ) : (
        <Card className="relatorios-filtros-card" bordered={false}>
          <div className="relatorios-filtros">
            <div className="relatorios-campo">
              <label>
                <ClipboardList size={14} /> Inventário
              </label>
              <Select
                className="relatorios-select"
                placeholder="Selecione um inventário"
                loading={carregandoInventarios}
                value={inventarioId ?? undefined}
                onChange={(valor) => {
                  setInventarioId(valor)
                  setSetorId(null)
                  setRelatorio(null)
                  setErroRelatorio(null)
                }}
                options={inventarios.map((inventario) => ({
                  value: inventario.id,
                  label: `${inventario.codigo} — ${inventario.descricao}`,
                }))}
                notFoundContent={
                  carregandoInventarios ? (
                    <Spin size="small" />
                  ) : (
                    'Nenhum inventário disponível'
                  )
                }
              />
            </div>

            <div className="relatorios-campo">
              <label>
                <Building2 size={14} /> Setor
              </label>
              <Select
                className="relatorios-select"
                placeholder="Todos os setores"
                allowClear
                disabled={!inventarioId}
                value={setorId ?? undefined}
                onChange={(valor) => {
                  setSetorId(valor ?? null)
                  setRelatorio(null)
                  setErroRelatorio(null)
                }}
                options={setoresDisponiveis.map((setor) => ({
                  value: setor.id,
                  label: `${setor.codigo} — ${setor.nome}`,
                }))}
                notFoundContent="Nenhum setor disponível"
              />
            </div>

            <div className="relatorios-campo relatorios-campo-acao">
              <label>
                <Filter size={14} /> Consulta
              </label>
              <Button
                type="primary"
                icon={<FileBarChart size={15} />}
                loading={carregandoRelatorio}
                disabled={!inventarioId}
                onClick={() => void gerarRelatorio()}
              >
                Gerar relatório
              </Button>
            </div>
          </div>
        </Card>
      )}

      {erroRelatorio && (
        <Alert
          className="relatorios-erro"
          type="error"
          showIcon
          icon={<AlertCircle size={18} />}
          message="Não foi possível gerar o relatório"
          description={erroRelatorio}
        />
      )}

      {carregandoRelatorio && (
        <div className="relatorios-loading">
          <Spin />
          <span>Gerando relatório...</span>
        </div>
      )}

      {!carregandoRelatorio && relatorio && (
        <>
          {renderTotais()}

          <Card className="relatorios-lista-card" bordered={false}>
            <div className="relatorios-lista-heading">
              <div>
                <h3>Resultado da primeira contagem</h3>
                <p>
                  {relatorio.inventario.codigo}
                  {relatorio.setor
                    ? ` · ${relatorio.setor.codigo} — ${relatorio.setor.nome}`
                    : ' · todos os setores'}
                </p>
              </div>

              <Tag color="blue">{relatorio.total_produtos} produtos</Tag>
            </div>

            <Table<ProdutoRelatorio>
              rowKey="codigo_lido"
              columns={colunas}
              dataSource={relatorio.produtos}
              pagination={{ pageSize: 20, showSizeChanger: false }}
              size="middle"
              scroll={{ x: 820 }}
              locale={{
                emptyText: (
                  <Empty
                    image={Empty.PRESENTED_IMAGE_SIMPLE}
                    description="Nenhum produto com leitura ativa."
                  />
                ),
              }}
            />
          </Card>
        </>
      )}

      {!carregandoRelatorio && !relatorio && !erroRelatorio && (
        <Card className="relatorios-vazio-card" bordered={false}>
          <Empty
            image={Empty.PRESENTED_IMAGE_SIMPLE}
            description="Selecione um inventário e gere o relatório."
          />
        </Card>
      )}

      <Card className="relatorios-coletas-card" bordered={false}>
        <div className="relatorios-lista-heading">
          <div>
            <h3>Coletas avulsas</h3>
            <p>
              Registros do módulo de coleta. Cada coleta gera o arquivo
              arq{'<id>'}.txt.
            </p>
          </div>

          <Space>
            <Tag color="blue">{coletas.length} coletas</Tag>
            <Button
              size="small"
              icon={
                <RefreshCw
                  size={14}
                  className={carregandoColetas ? 'relatorios-spinning' : ''}
                />
              }
              loading={carregandoColetas}
              onClick={() => void carregarColetas()}
            >
              Atualizar
            </Button>
          </Space>
        </div>

        {erroColetas ? (
          <Alert
            type="error"
            showIcon
            icon={<AlertCircle size={18} />}
            message="Não foi possível carregar as coletas"
            description={erroColetas}
            action={
              <Button size="small" onClick={() => void carregarColetas()}>
                Tentar novamente
              </Button>
            }
          />
        ) : (
          <Table<ColetaResumo>
            rowKey="id"
            columns={colunasColetas}
            dataSource={coletas}
            loading={carregandoColetas}
            pagination={{ pageSize: 10, showSizeChanger: false }}
            size="middle"
            scroll={{ x: 1060 }}
            locale={{
              emptyText: (
                <Empty
                  image={Empty.PRESENTED_IMAGE_SIMPLE}
                  description="Nenhuma coleta registrada."
                />
              ),
            }}
          />
        )}
      </Card>
    </div>
  )
}
