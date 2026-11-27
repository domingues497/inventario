import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import {
  ScanBarcode,
  RefreshCw,
  ClipboardList,
  Building2,
  Undo2,
  Trash2,
  CheckCircle2,
  AlertCircle,
  Package,
  Hash,
  ListChecks,
} from 'lucide-react'
import {
  Alert,
  Button,
  Card,
  Empty,
  Input,
  Modal,
  Segmented,
  Select,
  Spin,
  Table,
  Tag,
  Tooltip,
  message,
} from 'antd'
import type { ColumnsType } from 'antd/es/table'
import type { InputRef } from 'antd'
import api from '../services/api'
import './Contagens.css'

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

interface OperacionalResponse {
  success: boolean
  total: number
  inventarios: InventarioOperacional[]
  message?: string
}

interface LeituraContagem {
  id: number
  codigo_lido: string
  quantidade: string
  lida_em: string | null
  operador_id: number
}

interface ProdutoContagem {
  contagem_item_id: number | null
  produto_id: number
  codigo_oracle: string | null
  codigo_coopera: string | null
  codigo_veloz: string | null
  descricao: string
  codigos_barras: string[]
  unidade: string | null
  grupo: string | null
  descricao_grupo: string | null
  cadastrado_oracle: boolean
  quantidade: string
  leituras: LeituraContagem[]
}

interface ContagemResumo {
  id: number
  inventario_id: number
  setor_id: number
  tipo: string
  numero_etapa: number
  status: string
  observacao: string | null
  iniciada_em: string | null
  finalizada_em: string | null
}

interface ConsultaContagemResponse {
  success: boolean
  contagem: ContagemResumo
  total_produtos: number
  total_unidades: string
  produtos: ProdutoContagem[]
  message?: string
}

interface CandidatoProduto {
  produto_id: number
  item_oracle: string | null
  codigo_coopera: string | null
  codigo_veloz: string | null
  descricao: string
  codigo: string
  tipo_codigo: string
  unidade: string | null
  grupo: string | null
  descricao_grupo: string | null
}

type TipoCodigo = 'BARCODE' | 'COOPERA' | 'VELOZ'

const tiposCodigo = [
  { label: 'Código de barras', value: 'BARCODE' },
  { label: 'Coopera', value: 'COOPERA' },
  { label: 'Veloz', value: 'VELOZ' },
]

const nomesStatusContagem: Record<string, string> = {
  ABERTA: 'Aberta',
  FINALIZADA: 'Finalizada',
  CANCELADA: 'Cancelada',
}

const coresStatusContagem: Record<string, string> = {
  ABERTA: 'processing',
  FINALIZADA: 'success',
  CANCELADA: 'error',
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

function formatarQuantidade(valor: string | number): string {
  const numero = Number(valor)
  if (Number.isNaN(numero)) return String(valor)

  return new Intl.NumberFormat('pt-BR', {
    maximumFractionDigits: 4,
  }).format(numero)
}

function codigoPrincipal(produto: ProdutoContagem): string {
  return (
    produto.codigo_oracle ||
    produto.codigo_coopera ||
    produto.codigo_veloz ||
    produto.codigos_barras[0] ||
    '—'
  )
}

export default function Contagens() {
  const [inventarios, setInventarios] = useState<InventarioOperacional[]>([])
  const [carregandoInventarios, setCarregandoInventarios] = useState(true)
  const [erroInventarios, setErroInventarios] = useState<string | null>(null)

  const [inventarioId, setInventarioId] = useState<number | null>(null)
  const [setorId, setSetorId] = useState<number | null>(null)

  const [carregandoContagem, setCarregandoContagem] = useState(false)
  const [erroContagem, setErroContagem] = useState<string | null>(null)
  const [contagem, setContagem] = useState<ContagemResumo | null>(null)
  const [produtos, setProdutos] = useState<ProdutoContagem[]>([])
  const [totalProdutos, setTotalProdutos] = useState(0)
  const [totalUnidades, setTotalUnidades] = useState('0')
  const [iniciando, setIniciando] = useState(false)

  const [tipoCodigo, setTipoCodigo] = useState<TipoCodigo>('BARCODE')
  const [codigo, setCodigo] = useState('')
  const [enviandoLeitura, setEnviandoLeitura] = useState(false)

  const [candidatos, setCandidatos] = useState<CandidatoProduto[]>([])
  const [candidatoSelecionado, setCandidatoSelecionado] = useState<number | null>(null)
  const [codigoPendenteSelecao, setCodigoPendenteSelecao] = useState<string | null>(null)

  const [pesoManualPendente, setPesoManualPendente] = useState<{
    codigo: string
    mensagem: string
  } | null>(null)
  const [pesoManual, setPesoManual] = useState('')
  const [pesoManualUsado, setPesoManualUsado] = useState<string | undefined>()

  const [leituraPendenteRemocao, setLeituraPendenteRemocao] = useState<LeituraContagem | null>(null)
  const [motivoRemocao, setMotivoRemocao] = useState('')
  const [removendo, setRemovendo] = useState(false)

  const [desfazendo, setDesfazendo] = useState(false)
  const [finalizando, setFinalizando] = useState(false)

  const inputLeituraRef = useRef<InputRef>(null)
  const [mensagemApi, contextoMensagem] = message.useMessage()

  const inventarioSelecionado = useMemo(
    () => inventarios.find((item) => item.id === inventarioId) ?? null,
    [inventarios, inventarioId],
  )

  const setoresDisponiveis = inventarioSelecionado?.setores ?? []

  const contagemAberta = contagem?.status === 'ABERTA'

  const carregarInventarios = useCallback(async () => {
    setCarregandoInventarios(true)
    setErroInventarios(null)

    try {
      const resposta = await api.get<OperacionalResponse>(
        '/operacional/inventarios-setores',
      )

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

  const carregarContagem = useCallback(
    async (idContagem: number, inv: number, set: number) => {
      const resposta = await api.get<ConsultaContagemResponse>(
        `/contagens/${inv}/setores/${set}/contagens/${idContagem}`,
      )

      if (!resposta.data.success) {
        throw new Error(
          resposta.data.message || 'Não foi possível consultar a contagem.',
        )
      }

      setContagem(resposta.data.contagem)
      setProdutos(resposta.data.produtos ?? [])
      setTotalProdutos(resposta.data.total_produtos ?? 0)
      setTotalUnidades(resposta.data.total_unidades ?? '0')
    },
    [],
  )

  const selecionarInventarioESetor = useCallback(
    async (inv: number, set: number) => {
      setCarregandoContagem(true)
      setErroContagem(null)
      setContagem(null)
      setProdutos([])
      setTotalProdutos(0)
      setTotalUnidades('0')

      try {
        const resposta = await api.get<{
          success: boolean
          contagem: ContagemResumo | null
          message?: string
        }>(`/contagens/${inv}/setores/${set}/contagens/primeira`)

        if (!resposta.data.success) {
          throw new Error(
            resposta.data.message ||
              'Não foi possível consultar a primeira contagem.',
          )
        }

        if (resposta.data.contagem) {
          await carregarContagem(resposta.data.contagem.id, inv, set)
        }
      } catch (erro: unknown) {
        setErroContagem(extrairMensagemErro(erro))
      } finally {
        setCarregandoContagem(false)
      }
    },
    [carregarContagem],
  )

  useEffect(() => {
    void carregarInventarios()
  }, [carregarInventarios])

  useEffect(() => {
    if (inventarioId && setorId) {
      void selecionarInventarioESetor(inventarioId, setorId)
    }
  }, [inventarioId, setorId, selecionarInventarioESetor])

  useEffect(() => {
    if (contagemAberta) {
      inputLeituraRef.current?.focus()
    }
  }, [contagem?.id, contagemAberta])

  const iniciarContagem = async () => {
    if (!inventarioId || !setorId) return

    setIniciando(true)

    try {
      const resposta = await api.post<{
        success: boolean
        message: string
        contagem: ContagemResumo
      }>(`/contagens/${inventarioId}/setores/${setorId}/contagens/primeira`, {})

      mensagemApi.success(
        resposta.data.message || 'Primeira contagem iniciada.',
      )

      await selecionarInventarioESetor(inventarioId, setorId)
      inputLeituraRef.current?.focus()
    } catch (erro: unknown) {
      mensagemApi.error(extrairMensagemErro(erro))
    } finally {
      setIniciando(false)
    }
  }

  const registrarLeitura = async (
    produtoId?: number,
    codigoOverride?: string,
    pesoManualEnviado?: string,
  ) => {
    if (!contagem || !inventarioId || !setorId) return

    const codigoNormalizado = (codigoOverride ?? codigo).trim()

    if (!codigoNormalizado) {
      mensagemApi.warning('Informe o código do produto.')
      return
    }

    const ehVeloz = tipoCodigo === 'VELOZ'

    setEnviandoLeitura(true)

    try {
      const resposta = await api.post<{
        success: boolean
        status: string
        message: string
        codigo?: string
        produtos?: CandidatoProduto[]
      }>(
        `/contagens/${inventarioId}/setores/${setorId}/contagens/${contagem.id}/leituras`,
        {
          codigo: codigoNormalizado,
          tipo_codigo: tipoCodigo,
          tipo_leitura: ehVeloz ? 'BALANCA' : 'UNITARIA',
          ...(pesoManualEnviado ? { peso_manual: pesoManualEnviado } : {}),
          ...(produtoId ? { produto_id: produtoId } : {}),
        },
      )

      if (resposta.data.status === 'PESO_MANUAL_NECESSARIO') {
        setPesoManualPendente({
          codigo: resposta.data.codigo ?? codigoNormalizado,
          mensagem:
            resposta.data.message ||
            'Não foi possível ler a balança. Informe o peso manualmente.',
        })
        setPesoManual('')
        mensagemApi.warning(
          resposta.data.message ||
            'Informe o peso manualmente para concluir a leitura.',
        )
        return
      }

      if (resposta.data.status === 'SELECAO_NECESSARIA') {
        setCandidatos(resposta.data.produtos ?? [])
        setCandidatoSelecionado(null)
        setCodigoPendenteSelecao(resposta.data.codigo ?? codigoNormalizado)
        setPesoManualUsado(pesoManualEnviado)
        setPesoManualPendente(null)
        mensagemApi.warning(
          resposta.data.message ||
            'Selecione o produto correspondente ao código lido.',
        )
        return
      }

      mensagemApi.success(
        resposta.data.message || 'Leitura registrada com sucesso.',
      )

      setCodigo('')
      setCandidatos([])
      setCodigoPendenteSelecao(null)
      setPesoManualUsado(undefined)
      setPesoManualPendente(null)
      setPesoManual('')

      await carregarContagem(contagem.id, inventarioId, setorId)
      inputLeituraRef.current?.focus()
    } catch (erro: unknown) {
      mensagemApi.error(extrairMensagemErro(erro))
      inputLeituraRef.current?.focus()
    } finally {
      setEnviandoLeitura(false)
    }
  }

  const confirmarPesoManual = async () => {
    if (!pesoManualPendente) return

    const valor = pesoManual.trim().replace(',', '.')

    if (!valor || Number.isNaN(Number(valor)) || Number(valor) <= 0) {
      mensagemApi.warning('Informe um peso válido maior que zero.')
      return
    }

    await registrarLeitura(undefined, pesoManualPendente.codigo, valor)
  }

  const confirmarSelecao = async () => {
    if (!candidatoSelecionado) {
      mensagemApi.warning('Selecione um produto.')
      return
    }

    await registrarLeitura(
      candidatoSelecionado,
      codigoPendenteSelecao ?? codigo,
      pesoManualUsado,
    )
  }

  const desfazerUltimaLeitura = async () => {
    if (!contagem || !inventarioId || !setorId) return

    setDesfazendo(true)

    try {
      const resposta = await api.post<{ success: boolean; message: string }>(
        `/contagens/${inventarioId}/setores/${setorId}/contagens/${contagem.id}/leituras/desfazer-ultima`,
        {},
      )

      mensagemApi.success(
        resposta.data.message || 'Última leitura desfeita com sucesso.',
      )

      await carregarContagem(contagem.id, inventarioId, setorId)
      inputLeituraRef.current?.focus()
    } catch (erro: unknown) {
      mensagemApi.error(extrairMensagemErro(erro))
    } finally {
      setDesfazendo(false)
    }
  }

  const abrirRemocaoLeitura = (leitura: LeituraContagem) => {
    setLeituraPendenteRemocao(leitura)
    setMotivoRemocao('')
  }

  const confirmarRemocaoLeitura = async () => {
    if (!contagem || !inventarioId || !setorId || !leituraPendenteRemocao) return

    if (!motivoRemocao.trim()) {
      mensagemApi.warning('Informe a justificativa para remover a leitura.')
      return
    }

    setRemovendo(true)

    try {
      const resposta = await api.post<{ success: boolean; message: string }>(
        `/contagens/${inventarioId}/setores/${setorId}/contagens/${contagem.id}/leituras/${leituraPendenteRemocao.id}/remover`,
        { motivo: motivoRemocao.trim() },
      )

      mensagemApi.success(
        resposta.data.message || 'Leitura removida com sucesso.',
      )

      setLeituraPendenteRemocao(null)
      setMotivoRemocao('')

      await carregarContagem(contagem.id, inventarioId, setorId)
      inputLeituraRef.current?.focus()
    } catch (erro: unknown) {
      mensagemApi.error(extrairMensagemErro(erro))
    } finally {
      setRemovendo(false)
    }
  }

  const solicitarFinalizacao = () => {
    if (!contagem || !inventarioId || !setorId) return

    Modal.confirm({
      title: 'Finalizar primeira contagem',
      content:
        'Após a finalização, novas leituras serão bloqueadas. Deseja continuar?',
      okText: 'Finalizar',
      cancelText: 'Cancelar',
      okButtonProps: { danger: true },
      onOk: async () => {
        setFinalizando(true)

        try {
          const resposta = await api.post<{ success: boolean; message: string }>(
            `/contagens/${inventarioId}/setores/${setorId}/contagens/${contagem.id}/finalizar`,
            {},
          )

          mensagemApi.success(
            resposta.data.message || 'Primeira contagem finalizada.',
          )

          await carregarContagem(contagem.id, inventarioId, setorId)
        } catch (erro: unknown) {
          mensagemApi.error(extrairMensagemErro(erro))
        } finally {
          setFinalizando(false)
        }
      },
    })
  }

  const colunasProdutos: ColumnsType<ProdutoContagem> = [
    {
      title: 'Código',
      dataIndex: 'codigo_oracle',
      key: 'codigo',
      width: 160,
      render: (_, produto) => (
        <div className="contagens-codigo-cell">
          <strong>{codigoPrincipal(produto)}</strong>
          {produto.codigos_barras.length > 0 && (
            <small>{produto.codigos_barras[0]}</small>
          )}
        </div>
      ),
    },
    {
      title: 'Descrição',
      dataIndex: 'descricao',
      key: 'descricao',
      render: (valor: string, produto) => (
        <div className="contagens-descricao-cell">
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
      title: 'Leituras',
      key: 'leituras',
      width: 100,
      align: 'center',
      render: (_, produto) => (
        <Tag icon={<ListChecks size={13} />}>{produto.leituras.length}</Tag>
      ),
    },
    {
      title: 'Quantidade',
      dataIndex: 'quantidade',
      key: 'quantidade',
      width: 130,
      align: 'right',
      render: (valor: string) => (
        <strong className="contagens-quantidade">
          {formatarQuantidade(valor)}
        </strong>
      ),
    },
  ]

  const colunasLeituras: ColumnsType<LeituraContagem> = [
    {
      title: 'Código lido',
      dataIndex: 'codigo_lido',
      key: 'codigo_lido',
    },
    {
      title: 'Data',
      dataIndex: 'lida_em',
      key: 'lida_em',
      render: (valor: string | null) => formatarData(valor),
    },
    {
      title: '',
      key: 'acao',
      width: 120,
      align: 'right',
      render: (_, leitura) => (
        <Button
          type="text"
          danger
          size="small"
          icon={<Trash2 size={14} />}
          disabled={!contagemAberta}
          onClick={() => abrirRemocaoLeitura(leitura)}
        >
          Remover
        </Button>
      ),
    },
  ]

  const renderFormularioLeitura = () => {
    if (!contagem) return null

    return (
      <Card className="contagens-leitura-card" bordered={false}>
        <div className="contagens-leitura-heading">
          <div>
            <h3>Registrar leitura</h3>
            <p>
              {!contagemAberta
                ? 'Esta contagem está finalizada e não aceita novas leituras.'
                : tipoCodigo === 'VELOZ'
                  ? 'Leia o código Veloz. O peso será capturado automaticamente pela balança.'
                  : 'Leia o código de barras ou digite manualmente.'}
            </p>
          </div>

          <Tag color={coresStatusContagem[contagem.status] ?? 'default'}>
            {nomesStatusContagem[contagem.status] ?? contagem.status}
          </Tag>
        </div>

        <div className="contagens-leitura-controls">
          <Segmented
            value={tipoCodigo}
            onChange={(valor) => setTipoCodigo(valor as TipoCodigo)}
            options={tiposCodigo}
            disabled={!contagemAberta}
          />

          <div className="contagens-leitura-input">
            <Input
              ref={inputLeituraRef}
              size="large"
              autoFocus
              allowClear
              disabled={!contagemAberta}
              prefix={<ScanBarcode size={18} />}
              placeholder={
                tipoCodigo === 'VELOZ'
                  ? 'Leia o código Veloz'
                  : 'Leia o código de barras ou digite manualmente'
              }
              value={codigo}
              onChange={(evento) => setCodigo(evento.target.value)}
              onPressEnter={() => void registrarLeitura()}
            />

            <Button
              type="primary"
              size="large"
              icon={<ScanBarcode size={17} />}
              loading={enviandoLeitura}
              disabled={!contagemAberta || enviandoLeitura}
              onClick={() => void registrarLeitura()}
            >
              Registrar
            </Button>
          </div>
        </div>

        <div className="contagens-leitura-acoes">
          <Button
            icon={<Undo2 size={15} />}
            loading={desfazendo}
            disabled={!contagemAberta}
            onClick={() => void desfazerUltimaLeitura()}
          >
            Desfazer última leitura
          </Button>

          <Button
            icon={<CheckCircle2 size={15} />}
            danger
            disabled={!contagemAberta}
            loading={finalizando}
            onClick={solicitarFinalizacao}
          >
            Finalizar contagem
          </Button>
        </div>
      </Card>
    )
  }

  const renderTotais = () => (
    <div className="contagens-totais">
      <div className="contagens-total-item">
        <div className="contagens-total-icon blue">
          <Package size={19} />
        </div>
        <div>
          <span>Produtos contados</span>
          <strong>{formatarQuantidade(totalProdutos)}</strong>
        </div>
      </div>

      <div className="contagens-total-item">
        <div className="contagens-total-icon green">
          <Hash size={19} />
        </div>
        <div>
          <span>Total de unidades</span>
          <strong>{formatarQuantidade(totalUnidades)}</strong>
        </div>
      </div>
    </div>
  )

  const renderConteudoContagem = () => {
    if (carregandoContagem) {
      return (
        <div className="contagens-loading">
          <Spin />
          <span>Carregando contagem...</span>
        </div>
      )
    }

    if (erroContagem) {
      return (
        <Alert
          type="error"
          showIcon
          icon={<AlertCircle size={18} />}
          message="Não foi possível carregar a contagem"
          description={erroContagem}
          action={
            inventarioId && setorId ? (
              <Button
                size="small"
                onClick={() =>
                  void selecionarInventarioESetor(inventarioId, setorId)
                }
              >
                Tentar novamente
              </Button>
            ) : undefined
          }
        />
      )
    }

    if (!contagem) {
      return (
        <Card className="contagens-vazio-card" bordered={false}>
          <Empty
            image={Empty.PRESENTED_IMAGE_SIMPLE}
            description="Não existe primeira contagem para este setor."
          />
          <Button
            type="primary"
            icon={<ScanBarcode size={16} />}
            loading={iniciando}
            onClick={() => void iniciarContagem()}
          >
            Iniciar primeira contagem
          </Button>
        </Card>
      )
    }

    return (
      <div className="contagens-workspace">
        {renderTotais()}

        {renderFormularioLeitura()}

        <Card className="contagens-lista-card" bordered={false}>
          <div className="contagens-lista-heading">
            <div>
              <h3>Produtos contados</h3>
              <p>Somente produtos com ao menos uma leitura ativa.</p>
            </div>

            <Tag color="blue">
              Etapa {contagem.numero_etapa} ·{' '}
              {contagem.tipo === 'PRIMEIRA' ? 'Primeira' : 'Recontagem'}
            </Tag>
          </div>

          <Table<ProdutoContagem>
            rowKey="produto_id"
            columns={colunasProdutos}
            dataSource={produtos}
            pagination={{ pageSize: 15, showSizeChanger: false }}
            size="middle"
            scroll={{ x: 720 }}
            locale={{
              emptyText: (
                <Empty
                  image={Empty.PRESENTED_IMAGE_SIMPLE}
                  description="Nenhuma leitura registrada ainda."
                />
              ),
            }}
            expandable={{
              expandedRowRender: (produto) => (
                <Table<LeituraContagem>
                  rowKey="id"
                  columns={colunasLeituras}
                  dataSource={produto.leituras}
                  pagination={false}
                  size="small"
                  locale={{
                    emptyText: 'Nenhuma leitura ativa para este produto.',
                  }}
                />
              ),
              rowExpandable: (produto) => produto.leituras.length > 0,
            }}
          />
        </Card>
      </div>
    )
  }

  return (
    <div className="contagens-page">
      {contextoMensagem}

      <div className="contagens-heading">
        <div>
          <span className="contagens-eyebrow">OPERAÇÃO</span>
          <h1>Contagens</h1>
          <p>Registre as leituras da primeira contagem por inventário e setor.</p>
        </div>

        <Button
          icon={
            <RefreshCw
              size={15}
              className={carregandoInventarios ? 'contagens-spinning' : ''}
            />
          }
          loading={carregandoInventarios}
          onClick={() => void carregarInventarios()}
        >
          Atualizar
        </Button>
      </div>

      {erroInventarios ? (
        <Alert
          className="contagens-erro"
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
        <Card className="contagens-selecao-card" bordered={false}>
          <div className="contagens-selecao">
            <div className="contagens-campo">
              <label>
                <ClipboardList size={14} /> Inventário
              </label>
              <Select
                className="contagens-select"
                placeholder="Selecione um inventário"
                loading={carregandoInventarios}
                value={inventarioId ?? undefined}
                onChange={(valor) => {
                  setInventarioId(valor)
                  setSetorId(null)
                }}
                options={inventarios.map((inventario) => ({
                  value: inventario.id,
                  label: `${inventario.codigo} — ${inventario.descricao}`,
                }))}
                notFoundContent={
                  carregandoInventarios ? <Spin size="small" /> : 'Nenhum inventário disponível'
                }
              />
            </div>

            <div className="contagens-campo">
              <label>
                <Building2 size={14} /> Setor
              </label>
              <Select
                className="contagens-select"
                placeholder={
                  inventarioId
                    ? 'Selecione um setor'
                    : 'Selecione primeiro o inventário'
                }
                disabled={!inventarioId}
                value={setorId ?? undefined}
                onChange={(valor) => setSetorId(valor)}
                options={setoresDisponiveis.map((setor) => ({
                  value: setor.id,
                  label: `${setor.codigo} — ${setor.nome}`,
                }))}
                notFoundContent="Nenhum setor disponível"
              />
            </div>
          </div>
        </Card>
      )}

      {!erroInventarios && inventarios.length === 0 && !carregandoInventarios && (
        <Card className="contagens-vazio-card" bordered={false}>
          <Empty
            image={Empty.PRESENTED_IMAGE_SIMPLE}
            description="Você não possui inventários abertos autorizados para contagem."
          />
        </Card>
      )}

      {inventarioId && setorId && renderConteudoContagem()}

      <Modal
        title="Selecione o produto"
        open={candidatos.length > 0}
        onCancel={() => {
          setCandidatos([])
          setCodigoPendenteSelecao(null)
        }}
        onOk={() => void confirmarSelecao()}
        okText="Confirmar leitura"
        cancelText="Cancelar"
        confirmLoading={enviandoLeitura}
      >
        <p className="contagens-selecao-aviso">
          O código <strong>{codigoPendenteSelecao}</strong> está associado a mais
          de um produto. Selecione o produto correto.
        </p>

        <div className="contagens-candidatos">
          {candidatos.map((candidato) => (
            <button
              type="button"
              key={candidato.produto_id}
              className={`contagens-candidato ${
                candidatoSelecionado === candidato.produto_id ? 'selecionado' : ''
              }`}
              onClick={() => setCandidatoSelecionado(candidato.produto_id)}
            >
              <strong>{candidato.descricao}</strong>
              <span>
                Código: <Tooltip title={candidato.codigo}>{candidato.codigo}</Tooltip>
              </span>
              {candidato.item_oracle && <span>Oracle: {candidato.item_oracle}</span>}
            </button>
          ))}
        </div>
      </Modal>

      <Modal
        title="Informar peso manualmente"
        open={Boolean(pesoManualPendente)}
        onCancel={() => {
          setPesoManualPendente(null)
          setPesoManual('')
          inputLeituraRef.current?.focus()
        }}
        onOk={() => void confirmarPesoManual()}
        okText="Registrar leitura"
        cancelText="Cancelar"
        confirmLoading={enviandoLeitura}
      >
        <p className="contagens-selecao-aviso">
          {pesoManualPendente?.mensagem}
        </p>

        <Input
          size="large"
          addonAfter="kg"
          inputMode="decimal"
          value={pesoManual}
          onChange={(evento) => setPesoManual(evento.target.value)}
          onPressEnter={() => void confirmarPesoManual()}
          placeholder="Peso em kg (ex.: 0.409)"
        />
      </Modal>

      <Modal
        title="Remover leitura"
        open={Boolean(leituraPendenteRemocao)}
        onCancel={() => {
          setLeituraPendenteRemocao(null)
          setMotivoRemocao('')
        }}
        onOk={() => void confirmarRemocaoLeitura()}
        okText="Remover"
        okButtonProps={{ danger: true }}
        cancelText="Cancelar"
        confirmLoading={removendo}
      >
        <p className="contagens-selecao-aviso">
          Informe a justificativa para remover a leitura{' '}
          <strong>{leituraPendenteRemocao?.codigo_lido}</strong>.
        </p>

        <Input.TextArea
          rows={3}
          maxLength={2000}
          value={motivoRemocao}
          onChange={(evento) => setMotivoRemocao(evento.target.value)}
          placeholder="Justificativa obrigatória"
        />
      </Modal>
    </div>
  )
}
