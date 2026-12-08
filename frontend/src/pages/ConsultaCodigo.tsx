import { useState } from 'react'
import {
  AlertCircle,
  Hash,
  ScanLine,
  Search,
} from 'lucide-react'
import {
  Alert,
  Button,
  Card,
  Empty,
  Input,
  Space,
  Table,
  Tag,
  message,
} from 'antd'
import type { ColumnsType } from 'antd/es/table'
import api from '../services/api'
import './ConsultaCodigo.css'

interface VizinhoCodigo {
  codigo_lido: string
  lida_em: string | null
}

interface RegistroCodigo {
  id: number
  coleta_id: number
  coleta_status: string
  operador_id: number
  operador: string | null
  codigo_lido: string
  quantidade: string
  tipo_leitura: string
  status: string
  lida_em: string | null
  anterior: VizinhoCodigo | null
  seguinte: VizinhoCodigo | null
}

interface ConsultaResponse {
  success: boolean
  termo: string
  total: number
  registros: RegistroCodigo[]
  message?: string
}

function extrairMensagemErro(erro: unknown): string {
  const dados = (erro as { response?: { data?: { message?: string } } })
    ?.response?.data

  return (
    dados?.message ||
    (erro as Error)?.message ||
    'Não foi possível concluir a busca.'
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

function descreverTipo(tipo: string): string {
  return tipo === 'BALANCA' ? 'Balança' : 'Unitária'
}

function CelulaVizinho({ vizinho }: { vizinho: VizinhoCodigo | null }) {
  if (!vizinho) {
    return <span className="consulta-codigo-vizinho-vazio">—</span>
  }

  return (
    <div className="consulta-codigo-vizinho">
      <strong>{vizinho.codigo_lido}</strong>
      <small>{formatarData(vizinho.lida_em)}</small>
    </div>
  )
}

export default function ConsultaCodigo() {
  const [termo, setTermo] = useState('')
  const [registros, setRegistros] = useState<RegistroCodigo[]>([])
  const [termoConsultado, setTermoConsultado] = useState('')
  const [carregando, setCarregando] = useState(false)
  const [erro, setErro] = useState<string | null>(null)
  const [jaBuscou, setJaBuscou] = useState(false)
  const [mensagemApi, contextoMensagem] = message.useMessage()

  const buscar = async () => {
    const codigo = termo.trim()

    if (!codigo) {
      mensagemApi.warning('Digite o código para a busca.')
      return
    }

    setCarregando(true)
    setErro(null)

    try {
      const resposta = await api.get<ConsultaResponse>(
        '/relatorios/coletas/por-codigo',
        { params: { codigo } },
      )

      if (!resposta.data.success) {
        throw new Error(
          resposta.data.message || 'Não foi possível concluir a busca.',
        )
      }

      setRegistros(resposta.data.registros ?? [])
      setTermoConsultado(resposta.data.termo ?? codigo)
      setJaBuscou(true)
    } catch (erro: unknown) {
      setErro(extrairMensagemErro(erro))
      setRegistros([])
      setJaBuscou(true)
    } finally {
      setCarregando(false)
    }
  }

  const colunas: ColumnsType<RegistroCodigo> = [
    {
      title: 'Código lido',
      dataIndex: 'codigo_lido',
      key: 'codigo_lido',
      width: 190,
      render: (valor: string) => (
        <strong className="consulta-codigo-valor">{valor}</strong>
      ),
    },
    {
      title: 'Coleta',
      key: 'coleta',
      width: 140,
      render: (_, registro) => (
        <Space size={6}>
          <strong className="consulta-codigo-coleta">#{registro.coleta_id}</strong>
          <Tag color={registro.coleta_status === 'ABERTA' ? 'green' : 'blue'}>
            {registro.coleta_status}
          </Tag>
        </Space>
      ),
    },
    {
      title: 'Operador',
      dataIndex: 'operador',
      key: 'operador',
      render: (valor: string | null) => valor || '—',
    },
    {
      title: 'Tipo',
      dataIndex: 'tipo_leitura',
      key: 'tipo_leitura',
      width: 110,
      render: (valor: string) => descreverTipo(valor),
    },
    {
      title: 'Quantidade',
      dataIndex: 'quantidade',
      key: 'quantidade',
      width: 120,
      align: 'right',
      render: (valor: string) => (
        <strong className="consulta-codigo-quantidade">
          {formatarQuantidade(valor)}
        </strong>
      ),
    },
    {
      title: 'Data/hora',
      dataIndex: 'lida_em',
      key: 'lida_em',
      width: 160,
      render: (valor: string | null) => formatarData(valor),
    },
    {
      title: 'Anterior',
      key: 'anterior',
      width: 180,
      render: (_, registro) => <CelulaVizinho vizinho={registro.anterior} />,
    },
    {
      title: 'Seguinte',
      key: 'seguinte',
      width: 180,
      render: (_, registro) => <CelulaVizinho vizinho={registro.seguinte} />,
    },
    {
      title: 'Situação',
      dataIndex: 'status',
      key: 'status',
      width: 110,
      render: (valor: string) => (
        <Tag color={valor === 'ATIVA' ? 'green' : 'red'}>{valor}</Tag>
      ),
    },
  ]

  return (
    <div className="consulta-codigo-page">
      {contextoMensagem}

      <div className="consulta-codigo-heading">
        <div>
          <span className="consulta-codigo-eyebrow">ANÁLISE</span>
          <h1>Consulta por código</h1>
          <p>
            Encontre os itens registrados nas coletas avulsas a partir do
            código lido.
          </p>
        </div>
      </div>

      <Card className="consulta-codigo-busca-card" bordered={false}>
        <div className="consulta-codigo-busca">
          <Input
            size="large"
            allowClear
            placeholder="Digite o código (ou parte dele) e pressione Enter"
            prefix={<Search size={16} />}
            value={termo}
            onChange={(evento) => setTermo(evento.target.value)}
            onPressEnter={() => void buscar()}
          />

          <Button
            type="primary"
            size="large"
            icon={<Search size={16} />}
            loading={carregando}
            onClick={() => void buscar()}
          >
            Buscar
          </Button>
        </div>
      </Card>

      {erro && (
        <Alert
          className="consulta-codigo-erro"
          type="error"
          showIcon
          icon={<AlertCircle size={18} />}
          message="Não foi possível concluir a busca"
          description={erro}
        />
      )}

      {!erro && jaBuscou && registros.length > 0 && (
        <div className="consulta-codigo-totais">
          <div className="consulta-codigo-total-item">
            <div className="consulta-codigo-total-icon blue">
              <ScanLine size={19} />
            </div>
            <div>
              <span>Registros encontrados</span>
              <strong>{formatarQuantidade(registros.length)}</strong>
            </div>
          </div>

          <div className="consulta-codigo-total-item">
            <div className="consulta-codigo-total-icon green">
              <Hash size={19} />
            </div>
            <div>
              <span>Total de unidades</span>
              <strong>
                {formatarQuantidade(
                  registros.reduce(
                    (soma, registro) => soma + Number(registro.quantidade || 0),
                    0,
                  ),
                )}
              </strong>
            </div>
          </div>
        </div>
      )}

      {!erro && jaBuscou && (
        <Card className="consulta-codigo-lista-card" bordered={false}>
          <div className="consulta-codigo-lista-heading">
            <div>
              <h3>Registros encontrados</h3>
              <p>Código pesquisado: {termoConsultado}</p>
            </div>

            <Tag color="blue">{registros.length} registros</Tag>
          </div>

          <Table<RegistroCodigo>
            rowKey="id"
            columns={colunas}
            dataSource={registros}
            loading={carregando}
            pagination={{ pageSize: 20, showSizeChanger: false }}
            size="middle"
            scroll={{ x: 1320 }}
            locale={{
              emptyText: (
                <Empty
                  image={Empty.PRESENTED_IMAGE_SIMPLE}
                  description="Nenhum registro encontrado para este código."
                />
              ),
            }}
          />
        </Card>
      )}

      {!jaBuscou && !carregando && (
        <Card className="consulta-codigo-vazio-card" bordered={false}>
          <Empty
            image={Empty.PRESENTED_IMAGE_SIMPLE}
            description="Digite um código para localizar os itens contados."
          />
        </Card>
      )}
    </div>
  )
}
