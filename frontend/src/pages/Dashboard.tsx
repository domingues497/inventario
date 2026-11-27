
import { useCallback, useEffect, useState } from 'react'
import {
  ClipboardList,
  Package,
  CheckCircle2,
  Clock3,
  ArrowUpRight,
  Activity,
  ScanBarcode,
  Building2,
  RefreshCw,
  CalendarDays,
  AlertCircle,
  BarChart3,
  PieChart,
} from 'lucide-react'
import { Alert, Button, Card, Empty, Spin, Tag } from 'antd'
import api from '../services/api'
import './Dashboard.css'

interface IndicadoresDashboard {
  total_inventarios: number
  total_produtos: number
  inventarios_finalizados: number
  inventarios_abertos: number
  contagens_abertas: number
  unidades_lidas: number
}

interface InventarioRecente {
  id: number
  codigo: string
  descricao: string
  status: string
  criado_em: string | null
  aberto_em: string | null
  finalizado_em: string | null
}

interface InventarioStatus {
  status: string
  quantidade: number
}

interface EvolucaoMensal {
  mes: string
  mes_nome: string
  quantidade: number
}

interface GraficosDashboard {
  inventarios_por_status: InventarioStatus[]
  evolucao_mensal: EvolucaoMensal[]
}

interface DashboardResponse {
  success: boolean
  indicadores: IndicadoresDashboard
  graficos: GraficosDashboard
  inventarios_recentes: InventarioRecente[]
  message?: string
}

const indicadoresIniciais: IndicadoresDashboard = {
  total_inventarios: 0,
  total_produtos: 0,
  inventarios_finalizados: 0,
  inventarios_abertos: 0,
  contagens_abertas: 0,
  unidades_lidas: 0,
}

const statusIniciais: InventarioStatus[] = [
  { status: 'RASCUNHO', quantidade: 0 },
  { status: 'ABERTO', quantidade: 0 },
  { status: 'FINALIZADO', quantidade: 0 },
  { status: 'CANCELADO', quantidade: 0 },
]

const mesesPtBr: Record<string, string> = {
  Jan: 'Jan',
  Feb: 'Fev',
  Mar: 'Mar',
  Apr: 'Abr',
  May: 'Mai',
  Jun: 'Jun',
  Jul: 'Jul',
  Aug: 'Ago',
  Sep: 'Set',
  Oct: 'Out',
  Nov: 'Nov',
  Dec: 'Dez',
}

const coresStatus: Record<string, string> = {
  RASCUNHO: '#94a3b8',
  ABERTO: '#3b82f6',
  FINALIZADO: '#16a34a',
  CANCELADO: '#ef4444',
}

const nomesStatus: Record<string, string> = {
  RASCUNHO: 'Rascunho',
  ABERTO: 'Em andamento',
  FINALIZADO: 'Finalizado',
  CANCELADO: 'Cancelado',
}

const definicoesIndicadores = [
  {
    titulo: 'Inventários',
    descricao: 'Inventários cadastrados',
    campo: 'total_inventarios' as const,
    icon: <ClipboardList size={21} />,
    cor: 'blue',
  },
  {
    titulo: 'Produtos',
    descricao: 'Produtos no inventário',
    campo: 'total_produtos' as const,
    icon: <Package size={21} />,
    cor: 'purple',
  },
  {
    titulo: 'Concluídos',
    descricao: 'Inventários finalizados',
    campo: 'inventarios_finalizados' as const,
    icon: <CheckCircle2 size={21} />,
    cor: 'green',
  },
  {
    titulo: 'Em andamento',
    descricao: 'Inventários em execução',
    campo: 'inventarios_abertos' as const,
    icon: <Clock3 size={21} />,
    cor: 'orange',
  },
]

function formatarNumero(valor: number): string {
  return new Intl.NumberFormat('pt-BR', {
    maximumFractionDigits: 2,
  }).format(valor ?? 0)
}

function formatarData(data: string | null): string {
  if (!data) return 'Não informado'

  const dataConvertida = new Date(data)
  if (Number.isNaN(dataConvertida.getTime())) return 'Data indisponível'

  return new Intl.DateTimeFormat('pt-BR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(dataConvertida)
}

function formatarMes(mes: string, mesNome: string): string {
  const nome = mesesPtBr[mesNome] ?? mesNome
  const ano = mes.split('-')[0]
  return `${nome}/${ano}`
}

function obterStatus(status: string) {
  const statusMapeados: Record<string, { texto: string; cor: string }> = {
    RASCUNHO: { texto: 'Rascunho', cor: 'default' },
    ABERTO: { texto: 'Aberto', cor: 'processing' },
    FINALIZADO: { texto: 'Finalizado', cor: 'success' },
    CANCELADO: { texto: 'Cancelado', cor: 'error' },
  }

  return statusMapeados[status] ?? { texto: status, cor: 'default' }
}

function GraficoRosca({ dados }: { dados: InventarioStatus[] }) {
  const total = dados.reduce((soma, item) => soma + item.quantidade, 0)
  const raio = 62
  const circunferencia = 2 * Math.PI * raio
  let deslocamento = 0

  return (
    <div className="dashboard-donut-layout">
      <div className="dashboard-donut-chart">
        <svg viewBox="0 0 180 180" role="img" aria-label="Inventários por status">
          <circle
            cx="90"
            cy="90"
            r={raio}
            fill="none"
            stroke="#eef2f7"
            strokeWidth="19"
          />

          {total > 0 && dados.map((item) => {
            const comprimento = (item.quantidade / total) * circunferencia
            const atual = deslocamento
            deslocamento += comprimento

            if (item.quantidade === 0) return null

            return (
              <circle
                key={item.status}
                cx="90"
                cy="90"
                r={raio}
                fill="none"
                stroke={coresStatus[item.status]}
                strokeWidth="19"
                strokeDasharray={`${comprimento} ${circunferencia - comprimento}`}
                strokeDashoffset={-atual}
                transform="rotate(-90 90 90)"
              />
            )
          })}

          <text x="90" y="85" textAnchor="middle" className="donut-total">
            {formatarNumero(total)}
          </text>
          <text x="90" y="105" textAnchor="middle" className="donut-caption">
            Inventários
          </text>
        </svg>
      </div>

      <div className="dashboard-chart-legend">
        {dados.map((item) => (
          <div className="dashboard-legend-item" key={item.status}>
            <span
              className="dashboard-legend-dot"
              style={{ backgroundColor: coresStatus[item.status] }}
            />
            <span className="dashboard-legend-name">
              {nomesStatus[item.status] ?? item.status}
            </span>
            <strong>{formatarNumero(item.quantidade)}</strong>
            <small>
              {total > 0
                ? `${((item.quantidade / total) * 100).toFixed(1).replace('.', ',')}%`
                : '0%'}
            </small>
          </div>
        ))}
      </div>
    </div>
  )
}

function GraficoBarras({ dados }: { dados: EvolucaoMensal[] }) {
  const maiorValor = Math.max(...dados.map((item) => item.quantidade), 1)

  return (
    <div className="dashboard-month-chart">
      <div className="dashboard-month-bars">
        {dados.map((item) => {
          const altura = item.quantidade > 0
            ? Math.max((item.quantidade / maiorValor) * 100, 5)
            : 0

          return (
            <div className="dashboard-month-column" key={item.mes}>
              <div className="dashboard-month-bar-area">
                {item.quantidade > 0 && (
                  <strong className="dashboard-month-value">
                    {formatarNumero(item.quantidade)}
                  </strong>
                )}
                <div
                  className={`dashboard-month-bar ${item.quantidade === 0 ? 'empty' : ''}`}
                  style={{ height: `${altura}%` }}
                  title={`${formatarMes(item.mes, item.mes_nome)}: ${item.quantidade} inventários`}
                />
              </div>
              <span className="dashboard-month-label">
                {formatarMes(item.mes, item.mes_nome)}
              </span>
            </div>
          )
        })}
      </div>
    </div>
  )
}

export default function Dashboard() {
  const [indicadores, setIndicadores] = useState(indicadoresIniciais)
  const [graficos, setGraficos] = useState<GraficosDashboard>({
    inventarios_por_status: statusIniciais,
    evolucao_mensal: [],
  })
  const [inventariosRecentes, setInventariosRecentes] = useState<InventarioRecente[]>([])
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState<string | null>(null)
  const [ultimaAtualizacao, setUltimaAtualizacao] = useState<Date | null>(null)

  const carregarDashboard = useCallback(async () => {
    setCarregando(true)
    setErro(null)

    try {
      const resposta = await api.get<DashboardResponse>('/dashboard')
      const dados = resposta.data

      if (!dados.success) {
        throw new Error(dados.message || 'Não foi possível carregar o Dashboard.')
      }

      setIndicadores({ ...indicadoresIniciais, ...dados.indicadores })

      setGraficos({
        inventarios_por_status: dados.graficos?.inventarios_por_status ?? statusIniciais,
        evolucao_mensal: dados.graficos?.evolucao_mensal ?? [],
      })

      setInventariosRecentes(dados.inventarios_recentes ?? [])
      setUltimaAtualizacao(new Date())
    } catch (error: any) {
      const mensagem =
        error.response?.data?.message ||
        error.message ||
        'Não foi possível carregar os dados do Dashboard.'

      setErro(mensagem)
    } finally {
      setCarregando(false)
    }
  }, [])

  useEffect(() => {
    void carregarDashboard()
  }, [carregarDashboard])

  return (
    <div className="dashboard-page">
      <div className="dashboard-heading">
        <div>
          <span className="dashboard-eyebrow">VISÃO GERAL</span>
          <h1>Dashboard</h1>
          <p>Acompanhe os indicadores e atividades do inventário.</p>
        </div>

        <div className="dashboard-heading-actions">
          <div className="dashboard-date">
            <Activity size={16} />
            <span>Painel de controle</span>
          </div>
          <Button
            icon={<RefreshCw size={15} className={carregando ? 'dashboard-spinning' : ''} />}
            onClick={() => void carregarDashboard()}
            loading={carregando}
          >
            Atualizar
          </Button>
        </div>
      </div>

      {erro ? (
        <Alert
          className="dashboard-error"
          type="error"
          showIcon
          icon={<AlertCircle size={18} />}
          message="Não foi possível carregar o Dashboard"
          description={erro}
          action={<Button size="small" onClick={() => void carregarDashboard()}>Tentar novamente</Button>}
        />
      ) : (
        <div className="dashboard-alert dashboard-alert-success">
          <div className="dashboard-alert-icon">
            <Activity size={20} />
          </div>
          <div>
            <strong>Dados atualizados do sistema</strong>
            <p>
              Indicadores e inventários carregados diretamente do banco de dados.
              {ultimaAtualizacao && ` Última atualização: ${ultimaAtualizacao.toLocaleTimeString('pt-BR')}.`}
            </p>
          </div>
        </div>
      )}

      <div className="dashboard-section-title">
        <div>
          <h2>Indicadores gerais</h2>
          <p>Resumo da operação</p>
        </div>
      </div>

      <Spin spinning={carregando && !ultimaAtualizacao}>
        <div className="dashboard-stats">
          {definicoesIndicadores.map((item) => (
            <Card key={item.titulo} className="stat-card" bordered={false}>
              <div className="stat-card-top">
                <div className={`stat-icon ${item.cor}`}>
                  {item.icon}
                </div>
                <ArrowUpRight size={17} className="stat-arrow" />
              </div>

              <div className="stat-value">
                {erro && !ultimaAtualizacao ? '—' : formatarNumero(indicadores[item.campo])}
              </div>
              <div className="stat-title">{item.titulo}</div>
              <div className="stat-description">{item.descricao}</div>
            </Card>
          ))}
        </div>
      </Spin>

      <div className="dashboard-extra-indicators">
        <div>
          <span>Contagens abertas</span>
          <strong>{formatarNumero(indicadores.contagens_abertas)}</strong>
        </div>
        <div>
          <span>Unidades lidas</span>
          <strong>{formatarNumero(indicadores.unidades_lidas)}</strong>
        </div>
      </div>

      <div className="dashboard-section-title dashboard-charts-title">
        <div>
          <h2>Análise dos inventários</h2>
          <p>Distribuição por situação e evolução das operações</p>
        </div>
      </div>

      <div className="dashboard-charts-grid">
        <Card className="dashboard-panel dashboard-chart-panel" bordered={false}>
          <div className="panel-heading">
            <div>
              <h3>Inventários por status</h3>
              <p>Distribuição das operações cadastradas</p>
            </div>
            <PieChart size={19} />
          </div>

          {carregando && !ultimaAtualizacao ? (
            <div className="dashboard-chart-loading"><Spin /></div>
          ) : (
            <GraficoRosca dados={graficos.inventarios_por_status} />
          )}
        </Card>

        <Card className="dashboard-panel dashboard-chart-panel" bordered={false}>
          <div className="panel-heading">
            <div>
              <h3>Evolução mensal</h3>
              <p>Inventários criados nos últimos seis meses</p>
            </div>
            <BarChart3 size={19} />
          </div>

          {carregando && !ultimaAtualizacao ? (
            <div className="dashboard-chart-loading"><Spin /></div>
          ) : graficos.evolucao_mensal.length === 0 ? (
            <Empty
              image={Empty.PRESENTED_IMAGE_SIMPLE}
              description="Sem dados para o período"
            />
          ) : (
            <GraficoBarras dados={graficos.evolucao_mensal} />
          )}
        </Card>
      </div>

      <div className="dashboard-bottom-grid">
        <Card className="dashboard-panel" bordered={false}>
          <div className="panel-heading">
            <div>
              <h3>Inventários recentes</h3>
              <p>Últimas operações cadastradas</p>
            </div>
            <ClipboardList size={19} />
          </div>

          {carregando && !ultimaAtualizacao ? (
            <div className="dashboard-loading">
              <Spin />
              <span>Carregando inventários...</span>
            </div>
          ) : inventariosRecentes.length === 0 ? (
            <Empty
              image={Empty.PRESENTED_IMAGE_SIMPLE}
              description={erro ? 'Não foi possível consultar os inventários' : 'Nenhum inventário encontrado'}
            />
          ) : (
            <div className="recent-inventory-list">
              {inventariosRecentes.map((inventario) => {
                const status = obterStatus(inventario.status)

                return (
                  <div className="recent-inventory-item" key={inventario.id}>
                    <div className="recent-inventory-main">
                      <div className="recent-inventory-icon">
                        <ClipboardList size={17} />
                      </div>

                      <div className="recent-inventory-info">
                        <strong>{inventario.codigo}</strong>
                        <span>{inventario.descricao}</span>

                        <small>
                          <CalendarDays size={12} />
                          Criado em: {formatarData(inventario.criado_em)}
                        </small>

                        {inventario.aberto_em && (
                          <small>
                            <CalendarDays size={12} />
                            Aberto em: {formatarData(inventario.aberto_em)}
                          </small>
                        )}

                        {inventario.finalizado_em && (
                          <small>
                            <CheckCircle2 size={12} />
                            Finalizado em: {formatarData(inventario.finalizado_em)}
                          </small>
                        )}
                      </div>
                    </div>

                    <Tag color={status.cor}>{status.texto}</Tag>
                  </div>
                )
              })}
            </div>
          )}
        </Card>

        <Card className="dashboard-panel" bordered={false}>
          <div className="panel-heading">
            <div>
              <h3>Acesso rápido</h3>
              <p>Principais funcionalidades</p>
            </div>
            <ScanBarcode size={19} />
          </div>

          <div className="quick-actions">
            <div className="quick-action">
              <div className="quick-action-icon blue">
                <ClipboardList size={19} />
              </div>
              <div>
                <strong>Inventários</strong>
                <span>Consultar operações</span>
              </div>
            </div>

            <div className="quick-action">
              <div className="quick-action-icon purple">
                <Building2 size={19} />
              </div>
              <div>
                <strong>Setores</strong>
                <span>Consultar setores</span>
              </div>
            </div>

            <div className="quick-action">
              <div className="quick-action-icon green">
                <ScanBarcode size={19} />
              </div>
              <div>
                <strong>Contagens</strong>
                <span>Operações de leitura</span>
              </div>
            </div>
          </div>
        </Card>
      </div>
    </div>
  )
}
