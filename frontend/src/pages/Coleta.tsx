import { useCallback, useEffect, useRef, useState } from 'react'
import {
  ScanBarcode,
  Scale,
  Weight,
  Undo2,
  CheckCircle2,
  RefreshCw,
  AlertCircle,
  Boxes,
  Hash,
  Loader2,
} from 'lucide-react'
import {
  Alert,
  Button,
  Card,
  Empty,
  Input,
  InputNumber,
  Modal,
  Spin,
  Tag,
  message,
} from 'antd'
import type { InputRef } from 'antd'
import api from '../services/api'
import './Coleta.css'

interface ColetaResumo {
  id: number
  operador_id: number
  status: string
  aberta_em: string | null
  finalizada_em: string | null
}

interface ColetaItem {
  id: number
  coleta_id: number
  operador_id: number
  codigo_lido: string
  quantidade: string
  tipo_leitura: string
  status: string
  lida_em: string | null
}

interface ColetaResponse {
  success: boolean
  coleta: ColetaResumo
  total_distintos: number
  total_registros: number
  total_unidades: string
  itens: ColetaItem[]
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

function formatarHora(data: string | null): string {
  if (!data) return '—'

  const convertida = new Date(data)
  if (Number.isNaN(convertida.getTime())) return '—'

  return new Intl.DateTimeFormat('pt-BR', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  }).format(convertida)
}

export default function Coleta() {
  const [coleta, setColeta] = useState<ColetaResumo | null>(null)
  const [itens, setItens] = useState<ColetaItem[]>([])
  const [totalDistintos, setTotalDistintos] = useState(0)
  const [totalRegistros, setTotalRegistros] = useState(0)
  const [totalUnidades, setTotalUnidades] = useState('0')
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState<string | null>(null)

  const [codigo, setCodigo] = useState('')
  const [multiplicador, setMultiplicador] = useState(1)
  const [enviando, setEnviando] = useState(false)
  const [desfazendo, setDesfazendo] = useState(false)
  const [finalizando, setFinalizando] = useState(false)
  const [finalizacaoAberta, setFinalizacaoAberta] = useState(false)
  const [nomeArquivo, setNomeArquivo] = useState('')

  const [pesavelAberto, setPesavelAberto] = useState(false)
  const [codigoPesavel, setCodigoPesavel] = useState('')
  const [lendoPeso, setLendoPeso] = useState(false)
  const [pesoManualNecessario, setPesoManualNecessario] = useState(false)
  const [pesoManual, setPesoManual] = useState('')
  const [mensagemPeso, setMensagemPeso] = useState('')

  const [manualAberto, setManualAberto] = useState(false)
  const [codigoManual, setCodigoManual] = useState('')
  const [quantidadeManual, setQuantidadeManual] = useState('')
  const [enviandoManual, setEnviandoManual] = useState(false)

  const inputLeituraRef = useRef<InputRef>(null)
  const inputPesavelRef = useRef<InputRef>(null)
  const inputManualRef = useRef<InputRef>(null)
  const inputQuantidadeManualRef = useRef<InputRef>(null)
  const abrindoRef = useRef(false)

  const [mensagemApi, contextoMensagem] = message.useMessage()

  const coletaAberta = coleta?.status === 'ABERTA'

  const itensAtivos = itens.filter((item) => item.status === 'ATIVA')

  const aplicarResposta = (dados: ColetaResponse) => {
    setColeta(dados.coleta)
    setItens(dados.itens ?? [])
    setTotalDistintos(dados.total_distintos ?? 0)
    setTotalRegistros(dados.total_registros ?? 0)
    setTotalUnidades(dados.total_unidades ?? '0')
  }

  const abrirColeta = useCallback(async () => {
    // Evita requisições duplicadas (StrictMode / duplo clique),
    // que poderiam criar mais de uma coleta em paralelo.
    if (abrindoRef.current) return

    abrindoRef.current = true
    setCarregando(true)
    setErro(null)

    try {
      const resposta = await api.post<ColetaResponse>('/coletas/')

      if (!resposta.data.success) {
        throw new Error(
          resposta.data.message || 'Não foi possível abrir a coleta.',
        )
      }

      aplicarResposta(resposta.data)
    } catch (erroCapturado: unknown) {
      setErro(extrairMensagemErro(erroCapturado))
      setColeta(null)
      setItens([])
    } finally {
      abrindoRef.current = false
      setCarregando(false)
    }
  }, [])

  const recarregarColeta = useCallback(async (coletaId: number) => {
    const resposta = await api.get<ColetaResponse>(`/coletas/${coletaId}`)

    if (!resposta.data.success) {
      throw new Error(
        resposta.data.message || 'Não foi possível consultar a coleta.',
      )
    }

    aplicarResposta(resposta.data)
  }, [])

  useEffect(() => {
    void abrirColeta()
  }, [abrirColeta])

  useEffect(() => {
    if (!carregando && coletaAberta) {
      inputLeituraRef.current?.focus()
    }
  }, [carregando, coletaAberta, coleta?.id])

  const registrar = async () => {
    if (!coleta) return

    const codigoNormalizado = codigo.trim()

    if (!codigoNormalizado) {
      mensagemApi.warning('Bipe ou digite o código.')
      return
    }

    setEnviando(true)

    try {
      const resposta = await api.post<{ success: boolean; message: string }>(
        `/coletas/${coleta.id}/itens`,
        {
          codigo: codigoNormalizado,
          tipo_leitura: 'UNITARIA',
          quantidade: multiplicador,
        },
      )

      mensagemApi.success(resposta.data.message || 'Registro efetuado.')

      setCodigo('')
      setMultiplicador(1)
      await recarregarColeta(coleta.id)
      inputLeituraRef.current?.focus()
    } catch (erroCapturado: unknown) {
      mensagemApi.error(extrairMensagemErro(erroCapturado))
      inputLeituraRef.current?.focus()
    } finally {
      setEnviando(false)
    }
  }

  const abrirPesavel = () => {
    setPesavelAberto(true)
    setCodigoPesavel('')
    setPesoManualNecessario(false)
    setPesoManual('')
    setMensagemPeso('')
  }

  const fecharPesavel = () => {
    setPesavelAberto(false)
    setCodigoPesavel('')
    setPesoManualNecessario(false)
    setPesoManual('')
    setMensagemPeso('')
    inputLeituraRef.current?.focus()
  }

  const lerPeso = async (pesoInformado?: string) => {
    if (!coleta) return

    const codigoNormalizado = codigoPesavel.trim()

    if (!codigoNormalizado) {
      mensagemApi.warning('Informe o código do produto pesável.')
      return
    }

    setLendoPeso(true)

    try {
      const resposta = await api.post<{
        success: boolean
        status: string
        message: string
      }>(`/coletas/${coleta.id}/itens`, {
        codigo: codigoNormalizado,
        tipo_leitura: 'BALANCA',
        ...(pesoInformado ? { peso_manual: pesoInformado } : {}),
      })

      if (resposta.data.status === 'PESO_MANUAL_NECESSARIO') {
        setPesoManualNecessario(true)
        setMensagemPeso(
          resposta.data.message ||
            'Não foi possível ler a balança. Informe o peso manualmente.',
        )
        return
      }

      mensagemApi.success(resposta.data.message || 'Registro efetuado.')
      await recarregarColeta(coleta.id)
      fecharPesavel()
    } catch (erroCapturado: unknown) {
      mensagemApi.error(extrairMensagemErro(erroCapturado))
    } finally {
      setLendoPeso(false)
    }
  }

  const confirmarPesoManual = async () => {
    const valor = pesoManual.trim().replace(',', '.')

    if (!valor || Number.isNaN(Number(valor)) || Number(valor) <= 0) {
      mensagemApi.warning('Informe um peso válido maior que zero.')
      return
    }

    await lerPeso(valor)
  }

  const abrirPesagemManual = () => {
    setManualAberto(true)
    setCodigoManual('')
    setQuantidadeManual('')
  }

  const fecharPesagemManual = () => {
    setManualAberto(false)
    setCodigoManual('')
    setQuantidadeManual('')
    inputLeituraRef.current?.focus()
  }

  const registrarPesagemManual = async () => {
    if (!coleta) return

    const codigoNormalizado = codigoManual.trim()

    if (!codigoNormalizado) {
      mensagemApi.warning('Informe o código do produto.')
      inputManualRef.current?.focus()
      return
    }

    const valor = quantidadeManual.trim().replace(',', '.')

    if (!valor || Number.isNaN(Number(valor)) || Number(valor) <= 0) {
      mensagemApi.warning('Informe uma quantidade válida maior que zero.')
      return
    }

    setEnviandoManual(true)

    try {
      const resposta = await api.post<{ success: boolean; message: string }>(
        `/coletas/${coleta.id}/itens`,
        {
          codigo: codigoNormalizado,
          tipo_leitura: 'BALANCA',
          peso_manual: valor,
        },
      )

      mensagemApi.success(resposta.data.message || 'Registro efetuado.')

      await recarregarColeta(coleta.id)
      fecharPesagemManual()
    } catch (erroCapturado: unknown) {
      mensagemApi.error(extrairMensagemErro(erroCapturado))
    } finally {
      setEnviandoManual(false)
    }
  }

  const desfazerUltimo = async () => {
    if (!coleta) return

    setDesfazendo(true)

    try {
      const resposta = await api.post<{ success: boolean; message: string }>(
        `/coletas/${coleta.id}/itens/desfazer-ultimo`,
      )

      mensagemApi.success(resposta.data.message || 'Registro cancelado.')

      await recarregarColeta(coleta.id)
      inputLeituraRef.current?.focus()
    } catch (erroCapturado: unknown) {
      mensagemApi.error(extrairMensagemErro(erroCapturado))
    } finally {
      setDesfazendo(false)
    }
  }

  const solicitarFinalizacao = () => {
    if (!coleta) return
    setNomeArquivo(`coleta_${coleta.id}`)
    setFinalizacaoAberta(true)
  }

  const confirmarFinalizacao = async () => {
    if (!coleta) return

    const nomeInformado = nomeArquivo.trim()
    if (!nomeInformado) {
      mensagemApi.warning('Informe o nome do arquivo.')
      return
    }

    setFinalizando(true)

    try {
      const resposta = await api.post<{
        success: boolean
        message: string
        email_enviado?: boolean
        nome_arquivo?: string
      }>(`/coletas/${coleta.id}/finalizar`, {
        nome_arquivo: nomeInformado,
      })

      setFinalizacaoAberta(false)
      if (resposta.data.email_enviado) {
        mensagemApi.success(resposta.data.message || 'Coleta finalizada e e-mail enviado.')
      } else {
        mensagemApi.warning(resposta.data.message || 'Coleta finalizada, mas o e-mail não foi enviado.')
      }
      await abrirColeta()
      inputLeituraRef.current?.focus()
    } catch (erroCapturado: unknown) {
      mensagemApi.error(extrairMensagemErro(erroCapturado))
    } finally {
      setFinalizando(false)
    }
  }

  const renderConteudo = () => {
    if (carregando) {
      return (
        <div className="coleta-loading">
          <Spin />
          <span>Abrindo coleta...</span>
        </div>
      )
    }

    if (erro || !coleta) {
      return (
        <Alert
          className="coleta-erro"
          type="error"
          showIcon
          icon={<AlertCircle size={18} />}
          message="Não foi possível abrir a coleta"
          description={erro}
          action={
            <Button size="small" onClick={() => void abrirColeta()}>
              Tentar novamente
            </Button>
          }
        />
      )
    }

    return (
      <div className="coleta-workspace">
        <Card className="coleta-historico-card" bordered={false}>
          <div className="coleta-historico-heading">
            <h3>Últimos registros</h3>
            <Tag color="blue">{totalRegistros} registros</Tag>
          </div>

          <div className="coleta-historico-lista">
            {itensAtivos.length === 0 ? (
              <Empty
                image={Empty.PRESENTED_IMAGE_SIMPLE}
                description="Nenhum registro ainda."
              />
            ) : (
              itensAtivos.slice(0, 40).map((item) => (
                <div className="coleta-historico-item" key={item.id}>
                  <div className="coleta-historico-codigo">
                    <strong>{item.codigo_lido}</strong>
                    <span>
                      {item.tipo_leitura === 'BALANCA' ? (
                        <Tag color="purple">Peso</Tag>
                      ) : (
                        <Tag>Unitário</Tag>
                      )}
                      {formatarHora(item.lida_em)}
                    </span>
                  </div>
                  <div className="coleta-historico-qtd">
                    {formatarQuantidade(item.quantidade)}
                  </div>
                </div>
              ))
            )}
          </div>
        </Card>

        <div className="coleta-central">
          <Card className="coleta-registro-card" bordered={false}>
            <div className="coleta-registro-heading">
              <div>
                <span className="coleta-coleta-id">Coleta #{coleta.id}</span>
                <p>Bipe ou digite o código e pressione Enter.</p>
              </div>

              <Tag color={coletaAberta ? 'processing' : 'default'}>
                {coletaAberta ? 'Aberta' : 'Finalizada'}
              </Tag>
            </div>

            <Input
              ref={inputLeituraRef}
              className="coleta-input"
              size="large"
              autoFocus
              allowClear
              disabled={!coletaAberta}
              prefix={<ScanBarcode size={20} />}
              placeholder="Bipe ou digite o código"
              value={codigo}
              onChange={(evento) => setCodigo(evento.target.value)}
              onPressEnter={() => void registrar()}
            />

            <div className="coleta-multiplicador-linha">
              <label htmlFor="coleta-multiplicador">
                Multiplicar quantidade
              </label>

              <InputNumber
                id="coleta-multiplicador"
                className="coleta-multiplicador"
                min={1}
                max={9999}
                precision={0}
                addonAfter="x"
                disabled={!coletaAberta}
                value={multiplicador}
                onChange={(valor) =>
                  setMultiplicador(
                    typeof valor === 'number' && valor >= 1 ? valor : 1,
                  )
                }
              />

              {multiplicador > 1 && (
                <Tag color="orange">
                  Cada leitura registra {multiplicador}x
                </Tag>
              )}
            </div>

            <div className="coleta-acoes">
              <Button
                type="primary"
                size="large"
                icon={<ScanBarcode size={18} />}
                loading={enviando}
                disabled={!coletaAberta || enviando}
                onClick={() => void registrar()}
              >
                Registrar{multiplicador > 1 ? ` (${multiplicador}x)` : ''}
              </Button>

              <Button
                size="large"
                icon={<Scale size={18} />}
                disabled={!coletaAberta}
                onClick={abrirPesavel}
              >
                Produto pesável
              </Button>

              <Button
                size="large"
                icon={<Weight size={18} />}
                disabled={!coletaAberta}
                onClick={abrirPesagemManual}
              >
                Pesagem manual
              </Button>

              <Button
                size="large"
                icon={<Undo2 size={18} />}
                loading={desfazendo}
                disabled={!coletaAberta}
                onClick={() => void desfazerUltimo()}
              >
                Cancelar último registro
              </Button>
            </div>

            <div className="coleta-totais">
              <div className="coleta-total-item">
                <Boxes size={17} />
                <span>Itens distintos</span>
                <strong>{formatarQuantidade(totalDistintos)}</strong>
              </div>

              <div className="coleta-total-item">
                <ScanBarcode size={17} />
                <span>Registros</span>
                <strong>{formatarQuantidade(totalRegistros)}</strong>
              </div>

              <div className="coleta-total-item">
                <Hash size={17} />
                <span>Total</span>
                <strong>{formatarQuantidade(totalUnidades)}</strong>
              </div>
            </div>

            <Button
              className="coleta-finalizar"
              danger
              icon={<CheckCircle2 size={17} />}
              loading={finalizando}
              disabled={!coletaAberta}
              onClick={solicitarFinalizacao}
            >
              Finalizar coleta
            </Button>
          </Card>
        </div>
      </div>
    )
  }

  return (
    <div className="coleta-page">
      {contextoMensagem}

      <div className="coleta-heading">
        <div>
          <span className="coleta-eyebrow">OPERAÇÃO</span>
          <h1>Coleta</h1>
          <p>Registro avulso de códigos, sem inventário e sem consulta.</p>
        </div>

        <Button
          icon={<RefreshCw size={15} />}
          loading={carregando}
          onClick={() => void abrirColeta()}
        >
          Atualizar
        </Button>
      </div>

      {renderConteudo()}

      <Modal
        title="Finalizar coleta"
        open={finalizacaoAberta}
        onCancel={() => setFinalizacaoAberta(false)}
        destroyOnClose
        okText="Finalizar e enviar"
        cancelText="Cancelar"
        okButtonProps={{ danger: true, loading: finalizando }}
        onOk={() => void confirmarFinalizacao()}
        closable={!finalizando}
        maskClosable={!finalizando}
      >
        <p className="coleta-modal-aviso">
          Informe o nome do arquivo TXT. Após a finalização, o arquivo será
          enviado automaticamente aos destinatários configurados.
        </p>
        <Input
          size="large"
          autoFocus
          maxLength={120}
          disabled={finalizando}
          addonAfter=".txt"
          value={nomeArquivo.replace(/\.txt$/i, '')}
          onChange={(evento) => setNomeArquivo(evento.target.value.replace(/\.txt$/i, ''))}
          onPressEnter={() => void confirmarFinalizacao()}
          placeholder="Ex.: coleta_001"
        />
      </Modal>

      <Modal
        title="Produto pesável"
        open={pesavelAberto}
        onCancel={fecharPesavel}
        footer={null}
        destroyOnClose
      >
        <p className="coleta-modal-aviso">
          Informe o código e pressione Enter. O peso será capturado
          automaticamente pela balança.
        </p>

        <Input
          ref={inputPesavelRef}
          size="large"
          autoFocus
          disabled={lendoPeso || pesoManualNecessario}
          prefix={<ScanBarcode size={18} />}
          placeholder="Código do produto"
          value={codigoPesavel}
          onChange={(evento) => setCodigoPesavel(evento.target.value)}
          onPressEnter={() => void lerPeso()}
        />

        {!pesoManualNecessario && (
          <Button
            className="coleta-modal-botao"
            type="primary"
            block
            size="large"
            icon={
              lendoPeso ? (
                <Loader2 size={17} className="coleta-girando" />
              ) : (
                <Scale size={17} />
              )
            }
            loading={lendoPeso}
            onClick={() => void lerPeso()}
          >
            Aguardar peso da balança
          </Button>
        )}

        {pesoManualNecessario && (
          <div className="coleta-peso-manual">
            <Alert
              type="warning"
              showIcon
              icon={<AlertCircle size={16} />}
              message={mensagemPeso}
            />

            <Input
              className="coleta-modal-botao"
              size="large"
              addonAfter="kg"
              inputMode="decimal"
              autoFocus
              value={pesoManual}
              onChange={(evento) => setPesoManual(evento.target.value)}
              onPressEnter={() => void confirmarPesoManual()}
              placeholder="Peso em kg (ex.: 0.409)"
            />

            <Button
              type="primary"
              block
              size="large"
              loading={lendoPeso}
              onClick={() => void confirmarPesoManual()}
            >
              Registrar com peso manual
            </Button>
          </div>
        )}
      </Modal>

      <Modal
        title="Pesagem manual"
        open={manualAberto}
        onCancel={fecharPesagemManual}
        footer={null}
        destroyOnClose
      >
        <p className="coleta-modal-aviso">
          Informe o código do produto e a quantidade (peso) a registrar.
        </p>

        <Input
          ref={inputManualRef}
          size="large"
          autoFocus
          disabled={enviandoManual}
          prefix={<ScanBarcode size={18} />}
          placeholder="Código do produto"
          value={codigoManual}
          onChange={(evento) => setCodigoManual(evento.target.value)}
          onPressEnter={() => inputQuantidadeManualRef.current?.focus()}
        />

        <Input
          ref={inputQuantidadeManualRef}
          className="coleta-modal-botao"
          size="large"
          addonAfter="kg"
          inputMode="decimal"
          disabled={enviandoManual}
          placeholder="Quantidade / peso (ex.: 0.409)"
          value={quantidadeManual}
          onChange={(evento) => setQuantidadeManual(evento.target.value)}
          onPressEnter={() => void registrarPesagemManual()}
        />

        <Button
          className="coleta-modal-botao"
          type="primary"
          block
          size="large"
          icon={<Weight size={17} />}
          loading={enviandoManual}
          onClick={() => void registrarPesagemManual()}
        >
          Registrar
        </Button>
      </Modal>
    </div>
  )
}
