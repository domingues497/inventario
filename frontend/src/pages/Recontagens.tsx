import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import {
  ScanBarcode,
  RefreshCw,
  ClipboardList,
  Building2,
  CheckCircle2,
  XCircle,
  AlertCircle,
  Package,
  Hash,
  Undo2,
  Search,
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
  Space,
  Spin,
  Table,
  Tag,
  Tooltip,
  message,
} from 'antd'
import type { ColumnsType } from 'antd/es/table'
import type { InputRef } from 'antd'
import api from '../services/api'
import { useAuth } from '../hooks/AuthContext'
import './Recontagens.css'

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

interface ProdutoSelecao {
  produto_id: number
  codigo_principal: string | null
  codigo_oracle: string | null
  codigo_coopera: string | null
  codigo_veloz: string | null
  codigos_barras: string[]
  descricao: string
  unidade: string | null
  grupo: string | null
  descricao_grupo: string | null
  cadastrado_oracle: boolean
  quantidade_primeira: string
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

const nomesStatus: Record<string, string> = {
  ABERTA: 'Aberta',
  FINALIZADA: 'Finalizada',
  CANCELADA: 'Cancelada',
}

const coresStatus: Record<string, string> = {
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

export default function Recontagens() {
  const { temPermissao } = useAuth()

  const [inventarios, setInventarios] = useState<InventarioOperacional[]>([])
  const [carregandoInventarios, setCarregandoInventarios] = useState(true)
  const [erroInventarios, setErroInventarios] = useState<string | null>(null)

  const [inventarioId, setInventarioId] = useState<number | null>(null)
  const [setorId, setSetorId] = useState<number | null>(null)

  const [carregandoContexto, setCarregandoContexto] = useState(false)
  const [erroContexto, setErroContexto] = useState<string | null>(null)
  const [primeira, setPrimeira] = useState<ContagemResumo | null>(null)
  const [recontagens, setRecontagens] = useState<ContagemResumo[]>([])

  const [produtos, setProdutos] = useState<ProdutoSelecao[]>([])
  const [carregandoProdutos, setCarregandoProdutos] = useState(false)
  const [erroProdutos, setErroProdutos] = useState<string | null>(null)
  const [pagina, setPagina] = useState(1)
  const [total, setTotal] = useState(0)
  const [busca, setBusca] = useState('')
  const [termoBusca, setTermoBusca] = useState('')
  const [selecionados, setSelecionados] = useState<number[]>([])
  const [iniciando, setIniciando] = useState(false)

  const [recontagemAberta, setRecontagemAberta] =
    useState<ContagemResumo | null>(null)
  const [detalhe, setDetalhe] = useState<ProdutoContagem[]>([])
  const [totalProdutos, setTotalProdutos] = useState(0)
  const [totalUnidades, setTotalUnidades] = useState('0')
  const [carregandoDetalhe, setCarregandoDetalhe] = useState(false)

  const [tipoCodigo, setTipoCodigo] = useState<TipoCodigo>('BARCODE')
  const [codigo, setCodigo] = useState('')
  const [enviandoLeitura, setEnviandoLeitura] = useState(false)
  const [desfazendo, setDesfazendo] = useState(false)

  const [candidatos, setCandidatos] = useState<CandidatoProduto[]>([])
  const [candidatoSelecionado, setCandidatoSelecionado] = useState<number | null>(
    null,
  )
  const [codigoPendenteSelecao, setCodigoPendenteSelecao] = useState<
    string | null
  >(null)

  const [pesoManualPendente, setPesoManualPendente] = useState<{
    codigo: string
    mensagem: string
  } | null>(null)
  const [pesoManual, setPesoManual] = useState('')
  const [pesoManualUsado, setPesoManualUsado] = useState<string | undefined>()

  const [finalizando, setFinalizando] = useState(false)
  const [cancelando, setCancelando] = useState(false)
  const [motivoCancelamento, setMotivoCancelamento] = useState('')
  const [modalCancelamento, setModalCancelamento] = useState(false)

  const inputLeituraRef = useRef<InputRef>(null)
  const [mensagemApi, contextoMensagem] = message.useMessage()

  const podeVisualizar = temPermissao('recontagem.visualizar')
  const podeExecutar = temPermissao('recontagem.executar')
  const podeFinalizar = temPermissao('recontagem.finalizar')
  const podeLer = temPermissao('contagem.executar')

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

  const carregarProdutos = useCallback(
    async (inv: number, set: number, paginaAtual: number, termo: string) => {
      setCarregandoProdutos(true)
      setErroProdutos(null)

      try {
        const parametros: Record<string, string | number> = {
          pagina: paginaAtual,
          por_pagina: 20,
        }

        if (termo.trim()) {
          parametros.busca = termo.trim()
        }

        const resposta = await api.get<{
          success: boolean
          total: number
          produtos: ProdutoSelecao[]
          message?: string
        }>(`/contagens/${inv}/setores/${set}/produtos`, {
          params: parametros,
        })

        if (!resposta.data.success) {
          throw new Error(
            resposta.data.message ||
              'Não foi possível carregar os produtos para recontagem.',
          )
        }

        setProdutos(resposta.data.produtos ?? [])
        setTotal(resposta.data.total ?? 0)
      } catch (erro: unknown) {
        setErroProdutos(extrairMensagemErro(erro))
        setProdutos([])
        setTotal(0)
      } finally {
        setCarregandoProdutos(false)
      }
    },
    [],
  )

  const carregarDetalhe = useCallback(
    async (inv: number, set: number, contagemId: number) => {
      setCarregandoDetalhe(true)

      try {
        const resposta = await api.get<{
          success: boolean
          total_produtos: number
          total_unidades: string
          produtos: ProdutoContagem[]
        }>(`/contagens/${inv}/setores/${set}/contagens/${contagemId}`)

        if (resposta.data.success) {
          setDetalhe(resposta.data.produtos ?? [])
          setTotalProdutos(resposta.data.total_produtos ?? 0)
          setTotalUnidades(resposta.data.total_unidades ?? '0')
        }
      } catch (erro: unknown) {
        mensagemApi.error(extrairMensagemErro(erro))
      } finally {
        setCarregandoDetalhe(false)
      }
    },
    [mensagemApi],
  )

  const carregarContexto = useCallback(
    async (inv: number, set: number) => {
      setCarregandoContexto(true)
      setErroContexto(null)
      setPrimeira(null)
      setRecontagens([])
      setRecontagemAberta(null)
      setDetalhe([])
      setSelecionados([])
      setBusca('')
      setTermoBusca('')
      setPagina(1)

      try {
        const respostaPrimeira = await api.get<{
          success: boolean
          contagem: ContagemResumo | null
        }>(`/contagens/${inv}/setores/${set}/contagens/primeira`)

        const contagemPrimeira = respostaPrimeira.data.contagem ?? null
        setPrimeira(contagemPrimeira)

        let abertas: ContagemResumo[] = []

        if (podeVisualizar) {
          const respostaRecontagens = await api.get<{
            success: boolean
            recontagens: ContagemResumo[]
          }>(`/contagens/${inv}/setores/${set}/contagens/recontagens`)

          abertas = respostaRecontagens.data.recontagens ?? []
          setRecontagens(abertas)
        }

        const aberta = abertas.find((item) => item.status === 'ABERTA') ?? null
        setRecontagemAberta(aberta)

        if (aberta) {
          await carregarDetalhe(inv, set, aberta.id)
        } else if (
          contagemPrimeira &&
          contagemPrimeira.status === 'FINALIZADA'
        ) {
          await carregarProdutos(inv, set, 1, '')
        }
      } catch (erro: unknown) {
        setErroContexto(extrairMensagemErro(erro))
      } finally {
        setCarregandoContexto(false)
      }
    },
    [carregarDetalhe, carregarProdutos, podeVisualizar],
  )

  useEffect(() => {
    if (inventarioId && setorId) {
      void carregarContexto(inventarioId, setorId)
    }
  }, [inventarioId, setorId, carregarContexto])

  useEffect(() => {
    if (recontagemAberta && podeLer) {
      inputLeituraRef.current?.focus()
    }
  }, [recontagemAberta?.id, podeLer])

  const iniciarRecontagem = async () => {
    if (!inventarioId || !setorId || !primeira) return

    if (selecionados.length === 0) {
      mensagemApi.warning('Selecione pelo menos um produto para recontar.')
      return
    }

    setIniciando(true)

    try {
      const resposta = await api.post<{ success: boolean; message: string }>(
        `/contagens/${inventarioId}/setores/${setorId}/contagens/${primeira.id}/recontagens`,
        { produto_ids: selecionados },
      )

      mensagemApi.success(
        resposta.data.message || 'Recontagem iniciada com sucesso.',
      )

      await carregarContexto(inventarioId, setorId)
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
    if (!recontagemAberta || !inventarioId || !setorId) return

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
        `/contagens/${inventarioId}/setores/${setorId}/contagens/${recontagemAberta.id}/leituras`,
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

      await carregarDetalhe(inventarioId, setorId, recontagemAberta.id)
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
    if (!recontagemAberta || !inventarioId || !setorId) return

    setDesfazendo(true)

    try {
      const resposta = await api.post<{ success: boolean; message: string }>(
        `/contagens/${inventarioId}/setores/${setorId}/contagens/${recontagemAberta.id}/leituras/desfazer-ultima`,
        {},
      )

      mensagemApi.success(
        resposta.data.message || 'Última leitura desfeita com sucesso.',
      )

      await carregarDetalhe(inventarioId, setorId, recontagemAberta.id)
      inputLeituraRef.current?.focus()
    } catch (erro: unknown) {
      mensagemApi.error(extrairMensagemErro(erro))
    } finally {
      setDesfazendo(false)
    }
  }

  const solicitarFinalizacao = () => {
    if (!recontagemAberta || !inventarioId || !setorId) return

    Modal.confirm({
      title: 'Finalizar recontagem',
      content:
        'Após a finalização, novas leituras serão bloqueadas. Deseja continuar?',
      okText: 'Finalizar',
      cancelText: 'Cancelar',
      okButtonProps: { danger: true },
      onOk: async () => {
        setFinalizando(true)

        try {
          const resposta = await api.post<{ message: string }>(
            `/contagens/${inventarioId}/setores/${setorId}/contagens/${recontagemAberta.id}/recontagem/finalizar`,
          )

          mensagemApi.success(
            resposta.data.message || 'Recontagem finalizada com sucesso.',
          )

          await carregarContexto(inventarioId, setorId)
        } catch (erro: unknown) {
          mensagemApi.error(extrairMensagemErro(erro))
        } finally {
          setFinalizando(false)
        }
      },
    })
  }

  const confirmarCancelamento = async () => {
    if (!recontagemAberta || !inventarioId || !setorId) return

    if (!motivoCancelamento.trim()) {
      mensagemApi.warning('Informe a justificativa do cancelamento.')
      return
    }

    setCancelando(true)

    try {
      const resposta = await api.post<{ message: string }>(
        `/contagens/${inventarioId}/setores/${setorId}/contagens/${recontagemAberta.id}/recontagem/cancelar`,
        { motivo: motivoCancelamento.trim() },
      )

      mensagemApi.success(
        resposta.data.message || 'Recontagem cancelada com sucesso.',
      )

      setModalCancelamento(false)
      setMotivoCancelamento('')
      await carregarContexto(inventarioId, setorId)
    } catch (erro: unknown) {
      mensagemApi.error(extrairMensagemErro(erro))
    } finally {
      setCancelando(false)
    }
  }

  const colunasSelecao: ColumnsType<ProdutoSelecao> = [
    {
      title: 'Código',
      key: 'codigo',
      width: 160,
      render: (_, produto) => (
        <div className="recontagens-codigo-cell">
          <strong>{produto.codigo_principal || '—'}</strong>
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
    },
    {
      title: 'Unidade',
      dataIndex: 'unidade',
      key: 'unidade',
      width: 100,
      render: (valor: string | null) => valor || '—',
    },
    {
      title: 'Qtd. 1ª contagem',
      dataIndex: 'quantidade_primeira',
      key: 'quantidade_primeira',
      width: 150,
      align: 'right',
      render: (valor: string) => (
        <strong className="recontagens-quantidade">
          {formatarQuantidade(valor)}
        </strong>
      ),
    },
  ]

  const colunasDetalhe: ColumnsType<ProdutoContagem> = [
    {
      title: 'Código',
      key: 'codigo',
      width: 160,
      render: (_, produto) => (
        <div className="recontagens-codigo-cell">
          <strong>
            {produto.codigo_oracle ||
              produto.codigo_coopera ||
              produto.codigo_veloz ||
              produto.codigos_barras[0] ||
              '—'}
          </strong>
        </div>
      ),
    },
    {
      title: 'Descrição',
      dataIndex: 'descricao',
      key: 'descricao',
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
        <strong className="recontagens-quantidade">
          {formatarQuantidade(valor)}
        </strong>
      ),
    },
  ]

  const renderSelecao = () => (
    <Card className="recontagens-card" bordered={false}>
      <div className="recontagens-card-heading">
        <div>
          <h3>Selecionar produtos para recontagem</h3>
          <p>
            Somente os produtos com leitura ativa na primeira contagem podem ser
            recontados.
          </p>
        </div>

        <Tag color="blue">{total} produtos</Tag>
      </div>

      <div className="recontagens-busca">
        <Input
          allowClear
          prefix={<Search size={15} />}
          placeholder="Buscar por descrição ou código"
          value={busca}
          onChange={(evento) => setBusca(evento.target.value)}
          onPressEnter={() => {
            setPagina(1)
            setTermoBusca(busca)
            if (inventarioId && setorId) {
              void carregarProdutos(inventarioId, setorId, 1, busca)
            }
          }}
        />

        <Button
          onClick={() => {
            setPagina(1)
            setTermoBusca(busca)
            if (inventarioId && setorId) {
              void carregarProdutos(inventarioId, setorId, 1, busca)
            }
          }}
        >
          Buscar
        </Button>
      </div>

      {erroProdutos && (
        <Alert
          type="error"
          showIcon
          className="recontagens-erro"
          icon={<AlertCircle size={18} />}
          message="Não foi possível carregar os produtos"
          description={erroProdutos}
        />
      )}

      <Table<ProdutoSelecao>
        rowKey="produto_id"
        loading={carregandoProdutos}
        columns={colunasSelecao}
        dataSource={produtos}
        rowSelection={{
          selectedRowKeys: selecionados,
          onChange: (chaves) => setSelecionados(chaves as number[]),
          preserveSelectedRowKeys: true,
        }}
        pagination={{
          current: pagina,
          pageSize: 20,
          total,
          showSizeChanger: false,
          onChange: (novaPagina) => {
            setPagina(novaPagina)
            if (inventarioId && setorId) {
              void carregarProdutos(
                inventarioId,
                setorId,
                novaPagina,
                termoBusca,
              )
            }
          },
        }}
        size="middle"
        scroll={{ x: 720 }}
        locale={{
          emptyText: (
            <Empty
              image={Empty.PRESENTED_IMAGE_SIMPLE}
              description="Nenhum produto disponível para recontagem."
            />
          ),
        }}
      />

      <div className="recontagens-selecao-rodape">
        <span>{selecionados.length} produto(s) selecionado(s)</span>

        <Button
          type="primary"
          icon={<ScanBarcode size={16} />}
          loading={iniciando}
          disabled={!podeExecutar}
          onClick={() => void iniciarRecontagem()}
        >
          Iniciar recontagem
        </Button>
      </div>
    </Card>
  )

  const renderRecontagemAberta = () => {
    if (!recontagemAberta) return null

    return (
      <>
        <div className="recontagens-totais">
          <div className="recontagens-total-item">
            <div className="recontagens-total-icon blue">
              <Package size={19} />
            </div>
            <div>
              <span>Produtos na etapa</span>
              <strong>{formatarQuantidade(totalProdutos)}</strong>
            </div>
          </div>

          <div className="recontagens-total-item">
            <div className="recontagens-total-icon green">
              <Hash size={19} />
            </div>
            <div>
              <span>Total de unidades</span>
              <strong>{formatarQuantidade(totalUnidades)}</strong>
            </div>
          </div>
        </div>

        <Card className="recontagens-card" bordered={false}>
          <div className="recontagens-card-heading">
            <div>
              <h3>Registrar leitura da recontagem</h3>
              <p>
                {!podeLer
                  ? 'Seu perfil não possui permissão para registrar leituras (contagem.executar).'
                  : tipoCodigo === 'VELOZ'
                    ? 'Leia o código Veloz. O peso será capturado automaticamente pela balança.'
                    : 'Leia o código ou digite manualmente. Somente produtos selecionados são aceitos.'}
              </p>
            </div>

            <Tag color="processing">Etapa {recontagemAberta.numero_etapa}</Tag>
          </div>

          <div className="recontagens-leitura-controls">
            <Segmented
              value={tipoCodigo}
              onChange={(valor) => setTipoCodigo(valor as TipoCodigo)}
              options={tiposCodigo}
              disabled={!podeLer}
            />

            <div className="recontagens-leitura-input">
              <Input
                ref={inputLeituraRef}
                size="large"
                autoFocus
                allowClear
                disabled={!podeLer}
                prefix={<ScanBarcode size={18} />}
                placeholder={
                  tipoCodigo === 'VELOZ'
                    ? 'Leia o código Veloz'
                    : 'Leia o código ou digite manualmente'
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
                disabled={!podeLer || enviandoLeitura}
                onClick={() => void registrarLeitura()}
              >
                Registrar
              </Button>
            </div>
          </div>

          <div className="recontagens-leitura-acoes">
            <Button
              icon={<Undo2 size={15} />}
              loading={desfazendo}
              disabled={!podeLer}
              onClick={() => void desfazerUltimaLeitura()}
            >
              Desfazer última leitura
            </Button>

            <Space>
              <Button
                danger
                icon={<XCircle size={15} />}
                disabled={!podeExecutar}
                loading={cancelando}
                onClick={() => {
                  setMotivoCancelamento('')
                  setModalCancelamento(true)
                }}
              >
                Cancelar recontagem
              </Button>

              <Button
                icon={<CheckCircle2 size={15} />}
                disabled={!podeFinalizar}
                loading={finalizando}
                onClick={solicitarFinalizacao}
              >
                Finalizar recontagem
              </Button>
            </Space>
          </div>
        </Card>

        <Card className="recontagens-card" bordered={false}>
          <div className="recontagens-card-heading">
            <div>
              <h3>Produtos da recontagem</h3>
              <p>Todos os produtos selecionados, contados ou não.</p>
            </div>
          </div>

          {carregandoDetalhe ? (
            <div className="recontagens-loading">
              <Spin />
            </div>
          ) : (
            <Table<ProdutoContagem>
              rowKey="produto_id"
              columns={colunasDetalhe}
              dataSource={detalhe}
              pagination={{ pageSize: 15, showSizeChanger: false }}
              size="middle"
              scroll={{ x: 720 }}
              locale={{
                emptyText: 'Nenhum produto selecionado.',
              }}
              expandable={{
                expandedRowRender: (produto) => (
                  <Table<LeituraContagem>
                    rowKey="id"
                    size="small"
                    pagination={false}
                    dataSource={produto.leituras}
                    locale={{ emptyText: 'Nenhuma leitura ativa.' }}
                    columns={[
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
                    ]}
                  />
                ),
                rowExpandable: (produto) => produto.leituras.length > 0,
              }}
            />
          )}
        </Card>
      </>
    )
  }

  const renderConteudo = () => {
    if (carregandoContexto) {
      return (
        <div className="recontagens-loading">
          <Spin />
          <span>Carregando recontagens...</span>
        </div>
      )
    }

    if (erroContexto) {
      return (
        <Alert
          type="error"
          showIcon
          icon={<AlertCircle size={18} />}
          message="Não foi possível carregar as recontagens"
          description={erroContexto}
          action={
            inventarioId && setorId ? (
              <Button
                size="small"
                onClick={() => void carregarContexto(inventarioId, setorId)}
              >
                Tentar novamente
              </Button>
            ) : undefined
          }
        />
      )
    }

    if (!primeira) {
      return (
        <Card className="recontagens-vazio-card" bordered={false}>
          <Empty
            image={Empty.PRESENTED_IMAGE_SIMPLE}
            description="Não existe primeira contagem para este setor."
          />
        </Card>
      )
    }

    if (primeira.status !== 'FINALIZADA') {
      return (
        <Card className="recontagens-vazio-card" bordered={false}>
          <Empty
            image={Empty.PRESENTED_IMAGE_SIMPLE}
            description="A primeira contagem deste setor precisa estar finalizada para iniciar a recontagem."
          />
          <Tag color="processing">
            Situação atual: {nomesStatus[primeira.status] ?? primeira.status}
          </Tag>
        </Card>
      )
    }

    if (recontagemAberta) {
      return renderRecontagemAberta()
    }

    return (
      <>
        {renderSelecao()}

        {recontagens.length > 0 && (
          <Card className="recontagens-card" bordered={false}>
            <div className="recontagens-card-heading">
              <div>
                <h3>Histórico de recontagens</h3>
                <p>Etapas anteriores deste setor.</p>
              </div>
            </div>

            <Table<ContagemResumo>
              rowKey="id"
              size="small"
              pagination={false}
              dataSource={recontagens}
              locale={{ emptyText: 'Nenhuma recontagem registrada.' }}
              columns={[
                {
                  title: 'Etapa',
                  dataIndex: 'numero_etapa',
                  key: 'numero_etapa',
                  width: 90,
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
                  title: 'Iniciada em',
                  dataIndex: 'iniciada_em',
                  key: 'iniciada_em',
                  render: (valor: string | null) => formatarData(valor),
                },
                {
                  title: 'Finalizada em',
                  dataIndex: 'finalizada_em',
                  key: 'finalizada_em',
                  render: (valor: string | null) => formatarData(valor),
                },
              ]}
            />
          </Card>
        )}
      </>
    )
  }

  return (
    <div className="recontagens-page">
      {contextoMensagem}

      <div className="recontagens-heading">
        <div>
          <span className="recontagens-eyebrow">OPERAÇÃO</span>
          <h1>Recontagens</h1>
          <p>
            Selecione produtos da primeira contagem e registre a recontagem por
            setor.
          </p>
        </div>

        <Button
          icon={
            <RefreshCw
              size={15}
              className={carregandoInventarios ? 'recontagens-spinning' : ''}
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
          className="recontagens-erro"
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
        <Card className="recontagens-selecao-card" bordered={false}>
          <div className="recontagens-selecao">
            <div className="recontagens-campo">
              <label>
                <ClipboardList size={14} /> Inventário
              </label>
              <Select
                className="recontagens-select"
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
                  carregandoInventarios ? (
                    <Spin size="small" />
                  ) : (
                    'Nenhum inventário disponível'
                  )
                }
              />
            </div>

            <div className="recontagens-campo">
              <label>
                <Building2 size={14} /> Setor
              </label>
              <Select
                className="recontagens-select"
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

      {inventarioId && setorId && renderConteudo()}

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
        <p className="recontagens-aviso">
          O código <strong>{codigoPendenteSelecao}</strong> está associado a mais
          de um produto. Selecione o produto correto.
        </p>

        <div className="recontagens-candidatos">
          {candidatos.map((candidato) => (
            <button
              type="button"
              key={candidato.produto_id}
              className={`recontagens-candidato ${
                candidatoSelecionado === candidato.produto_id ? 'selecionado' : ''
              }`}
              onClick={() => setCandidatoSelecionado(candidato.produto_id)}
            >
              <strong>{candidato.descricao}</strong>
              <span>
                Código:{' '}
                <Tooltip title={candidato.codigo}>{candidato.codigo}</Tooltip>
              </span>
              {candidato.item_oracle && (
                <span>Oracle: {candidato.item_oracle}</span>
              )}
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
        <p className="recontagens-aviso">{pesoManualPendente?.mensagem}</p>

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
        title="Cancelar recontagem"
        open={modalCancelamento}
        onCancel={() => {
          setModalCancelamento(false)
          setMotivoCancelamento('')
        }}
        onOk={() => void confirmarCancelamento()}
        okText="Cancelar recontagem"
        okButtonProps={{ danger: true }}
        cancelText="Voltar"
        confirmLoading={cancelando}
      >
        <p className="recontagens-aviso">
          Informe a justificativa para cancelar a recontagem da etapa{' '}
          <strong>{recontagemAberta?.numero_etapa}</strong>.
        </p>

        <Input.TextArea
          rows={3}
          maxLength={2000}
          value={motivoCancelamento}
          onChange={(evento) => setMotivoCancelamento(evento.target.value)}
          placeholder="Justificativa obrigatória"
        />
      </Modal>
    </div>
  )
}
