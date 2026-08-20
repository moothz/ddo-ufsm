<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <!-- Header / Breadcrumbs -->
    <div class="row justify-between items-center q-mb-md">
      <div>
        <div class="row items-center q-gutter-sm">
          <q-btn flat round dense icon="arrow_back" color="primary" @click="voltar" />
          <h1 class="text-h5 text-weight-bold text-primary q-ma-none">
            {{ dashboard.id_obra || 'Carregando...' }} — Dashboard da Obra
          </h1>
        </div>
        <div class="text-caption text-grey-7 q-ml-xl">
          {{ dashboard.nome || dashboard.objeto_contratado }}
        </div>
      </div>

      <div class="row q-gutter-sm items-center">
        <q-chip
          :color="getStatusColor(dashboard.status)"
          text-color="white"
          class="text-weight-bold"
        >
          {{ dashboard.status_display || dashboard.status }}
        </q-chip>
        <q-btn
          flat
          icon="refresh"
          label="Atualizar"
          color="primary"
          no-caps
          :loading="loading"
          @click="carregarDashboard"
        />
      </div>
    </div>

    <!-- Barra de Navegação Rápida da Obra -->
    <div class="row q-gutter-xs q-mb-lg bg-grey-2 q-pa-sm card-rounded">
      <q-btn flat dense no-caps color="primary" icon="dashboard" label="Dashboard" class="text-weight-bold" />
      <q-btn flat dense no-caps color="grey-8" icon="menu_book" label="Diários" :to="getObraRoute('diarios')" />
      <q-btn flat dense no-caps color="grey-8" icon="straighten" label="Medições" :to="getObraRoute('medicoes')" />
      <q-btn flat dense no-caps color="grey-8" icon="request_quote" label="Orçamento" :to="getObraRoute('orcamento')" />
      <q-btn flat dense no-caps color="grey-8" icon="calendar_month" label="Cronograma" :to="getObraRoute('cronograma')" />
      <q-btn flat dense no-caps color="grey-8" icon="visibility" label="Vistorias" :to="getObraRoute('vistorias')" />
      <q-btn flat dense no-caps color="grey-8" icon="folder" label="Documentos" :to="getObraRoute('documentos')" />
      <q-btn flat dense no-caps color="grey-8" icon="collections" label="Galeria" :to="getObraRoute('galeria')" />
    </div>

    <!-- Alertas Ativos da Obra -->
    <div v-if="dashboard.alerta_diario_ativo" class="q-mb-md">
      <q-banner rounded class="bg-warning text-dark shadow-1">
        <template v-slot:avatar>
          <q-icon name="warning" color="dark" size="md" />
        </template>
        <div class="text-weight-bold">Alerta de Diário de Obra Atrasado</div>
        <div>Esta obra está há <strong>{{ dashboard.dias_sem_diario }} dias</strong> sem publicações de diário (limiar configurado: {{ dashboard.limiar_alerta_dias }} dias).</div>
        <template v-slot:action>
          <q-btn v-if="authStore.user?.tipo === 'empresa'" flat color="dark" label="Publicar Diário Agora" :to="getObraRoute('diarios/publicar')" no-caps />
        </template>
      </q-banner>
    </div>

    <div v-if="dashboard.medicoes_resumo?.submetida > 0" class="q-mb-md">
      <q-banner rounded class="bg-secondary text-white shadow-1">
        <template v-slot:avatar>
          <q-icon name="pending_actions" color="white" size="md" />
        </template>
        <div class="text-weight-bold">Medição Aguardando Aprovação</div>
        <div>Existe(m) <strong>{{ dashboard.medicoes_resumo.submetida }}</strong> medição(ões) submetida(s) aguardando parecer do Engenheiro Fiscal.</div>
        <template v-slot:action>
          <q-btn flat color="white" label="Ver Medições" :to="getObraRoute('medicoes')" no-caps />
        </template>
      </q-banner>
    </div>

    <!-- Cards de KPIs -->
    <div class="row q-col-gutter-md q-mb-lg">
      <!-- Progresso Financeiro -->
      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 full-height bg-white">
          <q-card-section>
            <div class="text-caption text-grey-7">Execução Financeira</div>
            <div class="row items-center justify-between q-mt-sm">
              <div>
                <div class="text-h4 text-weight-bold text-primary">{{ dashboard.percentual_executado }}%</div>
                <div class="text-caption text-grey-8">Executado / Aprovado</div>
              </div>
              <q-circular-progress
                show-value
                :value="dashboard.percentual_executado"
                size="60px"
                :thickness="0.22"
                color="primary"
                track-color="grey-3"
                class="text-weight-bold text-caption text-primary"
              />
            </div>
            <q-separator class="q-my-sm" />
            <div class="text-caption">
              <strong>{{ formatMoeda(dashboard.valor_executado) }}</strong> de {{ formatMoeda(dashboard.valor_total_orcamento) }}
            </div>
          </q-card-section>
        </q-card>
      </div>

      <!-- Prazo e Dias -->
      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 full-height bg-white">
          <q-card-section>
            <div class="text-caption text-grey-7">Prazos e Cronograma</div>
            <div class="text-h4 text-weight-bold text-secondary q-mt-sm">
              {{ dashboard.dias_restantes }} <span class="text-caption text-grey-7 font-weight-normal">dias restantes</span>
            </div>
            <div class="text-caption text-grey-8 q-mt-xs">
              {{ dashboard.dias_de_obra }} dias transcorridos de obra
            </div>
            <q-separator class="q-my-sm" />
            <div class="text-caption text-grey-7">
              Último diário: <strong>{{ dashboard.dias_sem_diario }} dia(s) atrás</strong>
            </div>
          </q-card-section>
        </q-card>
      </div>

      <!-- Registros e Diários -->
      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 full-height bg-white">
          <q-card-section>
            <div class="text-caption text-grey-7">Fiscalização & Diários</div>
            <div class="row q-col-gutter-sm q-mt-xs text-center">
              <div class="col-4">
                <div class="text-h5 text-weight-bold text-primary">{{ dashboard.num_diarios }}</div>
                <div class="text-caption text-grey-7" style="font-size: 11px;">Diários</div>
              </div>
              <div class="col-4">
                <div class="text-h5 text-weight-bold text-secondary">{{ dashboard.num_vistorias }}</div>
                <div class="text-caption text-grey-7" style="font-size: 11px;">Vistorias</div>
              </div>
              <div class="col-4">
                <div class="text-h5 text-weight-bold text-accent">{{ dashboard.num_medicoes }}</div>
                <div class="text-caption text-grey-7" style="font-size: 11px;">Medições</div>
              </div>
            </div>
            <q-separator class="q-my-sm" />
            <div class="text-caption text-grey-7">
              Medições aprovadas: <strong>{{ dashboard.medicoes_resumo?.aprovada || 0 }}</strong>
            </div>
          </q-card-section>
        </q-card>
      </div>

      <!-- Última Atividade -->
      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 full-height bg-white">
          <q-card-section>
            <div class="text-caption text-grey-7">Última Publicação</div>
            <div v-if="dashboard.ultima_publicacao" class="q-mt-sm">
              <div class="row items-center q-gutter-xs">
                <q-chip
                  size="sm"
                  :color="dashboard.ultima_publicacao.tipo === 'diario' ? 'primary' : 'secondary'"
                  text-color="white"
                  dense
                >
                  {{ dashboard.ultima_publicacao.tipo === 'diario' ? 'Diário' : 'Vistoria' }}
                </q-chip>
                <span class="text-caption text-grey-8">{{ formatData(dashboard.ultima_publicacao.data) }}</span>
              </div>
              <div class="text-caption text-grey-9 q-mt-xs ellipsis-2-lines">
                {{ dashboard.ultima_publicacao.descricao }}
              </div>
            </div>
            <div v-else class="text-caption text-grey-5 q-mt-sm">
              Nenhuma atividade registrada ainda.
            </div>
          </q-card-section>
        </q-card>
      </div>
    </div>

    <!-- Gráficos -->
    <div class="row q-col-gutter-md q-mb-lg">
      <!-- Gráfico de Medições Acumuladas -->
      <div class="col-12 col-lg-6">
        <q-card class="card-rounded shadow-1 bg-white">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-primary">Evolução de Medições (R$)</div>
            <div class="text-caption text-grey-7">Valores medidos e acumulados por medição</div>
          </q-card-section>
          <q-separator />
          <q-card-section>
            <div v-if="temDadosGraficoMedicoes" style="height: 280px; position: relative;">
              <Bar :data="chartDataMedicoes" :options="chartOptionsMedicoes" />
            </div>
            <div v-else class="text-center text-grey-5 q-py-xl">
              <q-icon name="bar_chart" size="48px" class="q-mb-sm" />
              <div>Nenhuma medição registrada para exibir gráfico.</div>
            </div>
          </q-card-section>
        </q-card>
      </div>

      <!-- Gráfico Curva S: Previsto vs Executado -->
      <div class="col-12 col-lg-6">
        <q-card class="card-rounded shadow-1 bg-white">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-primary">Cronograma: Previsto vs Executado (%)</div>
            <div class="text-caption text-grey-7">Curva física prevista versus percentual real medido</div>
          </q-card-section>
          <q-separator />
          <q-card-section>
            <div v-if="temDadosCronograma" style="height: 280px; position: relative;">
              <Line :data="chartDataCronograma" :options="chartOptionsCronograma" />
            </div>
            <div v-else class="text-center text-grey-5 q-py-xl">
              <q-icon name="show_chart" size="48px" class="q-mb-sm" />
              <div>Cronograma não importado para esta obra.</div>
              <q-btn
                v-if="authStore.user?.tipo !== 'empresa'"
                flat
                dense
                color="primary"
                label="Importar Cronograma"
                :to="getObraRoute('cronograma')"
                class="q-mt-sm"
                no-caps
              />
            </div>
          </q-card-section>
        </q-card>
      </div>
    </div>

    <!-- Tabela de Histórico de Medições -->
    <q-card class="card-rounded shadow-1 bg-white q-mb-lg">
      <q-card-section class="row justify-between items-center">
        <div>
          <div class="text-subtitle1 text-weight-bold text-primary">Histórico de Medições</div>
          <div class="text-caption text-grey-7">Relação de todas as medições da obra</div>
        </div>
        <q-btn flat color="primary" label="Ver Detalhes das Medições" :to="getObraRoute('medicoes')" no-caps />
      </q-card-section>
      <q-separator />
      <q-table
        :rows="dashboard.medicoes_por_numero || []"
        :columns="colunasMedicoes"
        row-key="numero"
        hide-pagination
        :pagination="{ rowsPerPage: 10 }"
        no-data-label="Nenhuma medição cadastrada."
        class="no-shadow"
      >
        <template v-slot:body-cell-numero="props">
          <q-td :props="props" class="text-weight-bold">
            <router-link :to="getObraRoute(`medicoes/${props.row.id}`)" class="text-primary text-decoration-none">
              #{{ props.row.numero }}
            </router-link>
          </q-td>
        </template>
        <template v-slot:body-cell-valor="props">
          <q-td :props="props">
            {{ formatMoeda(props.row.valor) }}
          </q-td>
        </template>
        <template v-slot:body-cell-valor_acumulado="props">
          <q-td :props="props" class="text-weight-bold text-primary">
            {{ formatMoeda(props.row.valor_acumulado) }}
          </q-td>
        </template>
        <template v-slot:body-cell-status="props">
          <q-td :props="props" class="text-center">
            <q-chip :color="getMedicaoStatusColor(props.row.status)" text-color="white" dense size="sm" class="text-weight-bold">
              {{ getMedicaoStatusLabel(props.row.status) }}
            </q-chip>
          </q-td>
        </template>
        <template v-slot:body-cell-data_criacao="props">
          <q-td :props="props">
            {{ formatData(props.row.data_criacao) }}
          </q-td>
        </template>
        <template v-slot:body-cell-acoes="props">
          <q-td :props="props" class="text-center">
            <q-btn
              flat
              round
              dense
              color="primary"
              icon="visibility"
              :to="getObraRoute(`medicoes/${props.row.id}`)"
            >
              <q-tooltip>Visualizar Medição #{{ props.row.numero }}</q-tooltip>
            </q-btn>
          </q-td>
        </template>
      </q-table>
    </q-card>
  </q-page>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useQuasar } from 'quasar'
import { useAuthStore } from 'src/stores/auth'
import apiService from 'src/services/api'
import dayjs from 'dayjs'

import {
  Chart as ChartJS,
  Title,
  Tooltip,
  Legend,
  BarElement,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Filler,
} from 'chart.js'
import { Bar, Line } from 'vue-chartjs'

ChartJS.register(
  Title,
  Tooltip,
  Legend,
  BarElement,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Filler
)

const route = useRoute()
const router = useRouter()
const $q = useQuasar()
const authStore = useAuthStore()
const obraId = route.params.id

const loading = ref(false)

const dashboard = reactive({
  obra_id: null,
  id_obra: '',
  nome: '',
  objeto_contratado: '',
  status: 'ativa',
  status_display: 'Ativa',
  valor_contrato: 0,
  valor_total_orcamento: 0,
  valor_executado: 0,
  percentual_executado: 0,
  num_medicoes: 0,
  medicoes_resumo: {},
  num_diarios: 0,
  num_vistorias: 0,
  dias_de_obra: 0,
  dias_restantes: 0,
  dias_sem_diario: 0,
  limiar_alerta_dias: 5,
  alerta_diario_ativo: false,
  ultima_publicacao: null,
  medicoes_por_numero: [],
  cronograma_previsto_vs_executado: [],
})

const colunasMedicoes = [
  { name: 'numero', label: 'Medição', field: 'numero', align: 'left' },
  { name: 'data_criacao', label: 'Data', field: 'data_criacao', align: 'left' },
  { name: 'valor', label: 'Valor da Medição', field: 'valor', align: 'right' },
  { name: 'valor_acumulado', label: 'Total Acumulado', field: 'valor_acumulado', align: 'right' },
  { name: 'status', label: 'Status', field: 'status', align: 'center' },
  { name: 'acoes', label: 'Ações', align: 'center' },
]

function voltar() {
  const tipo = authStore.user?.tipo
  if (window.history.length > 1) {
    router.back()
  } else {
    if (tipo === 'engenheiro') router.push('/engenheiro/obras')
    else if (tipo === 'empresa') router.push('/empresa/obras')
    else router.push('/admin/obras')
  }
}

function getObraRoute(segment) {
  const tipo = authStore.user?.tipo
  const role = tipo === 'proinfra' ? 'admin' : (tipo || 'admin')
  return `/${role}/obras/${obraId}/${segment}`
}

async function carregarDashboard() {
  loading.value = true
  try {
    const res = await apiService.getObraDashboard(obraId)
    Object.assign(dashboard, res.data)
  } catch (err) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar dados do dashboard da obra.' })
  } finally {
    loading.value = false
  }
}

// Gráficos de Medições
const temDadosGraficoMedicoes = computed(() => {
  return dashboard.medicoes_por_numero && dashboard.medicoes_por_numero.length > 0
})

const chartDataMedicoes = computed(() => {
  const labels = dashboard.medicoes_por_numero.map((m) => `Medição #${m.numero}`)
  const valores = dashboard.medicoes_por_numero.map((m) => m.valor)
  const acumulados = dashboard.medicoes_por_numero.map((m) => m.valor_acumulado)

  return {
    labels,
    datasets: [
      {
        label: 'Valor Medição (R$)',
        backgroundColor: '#007abb',
        data: valores,
      },
      {
        label: 'Total Acumulado (R$)',
        backgroundColor: '#21376b',
        data: acumulados,
      },
    ],
  }
})

const chartOptionsMedicoes = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: { position: 'bottom' },
    tooltip: {
      callbacks: {
        label: function (context) {
          return `${context.dataset.label}: ${formatMoeda(context.parsed.y)}`
        },
      },
    },
  },
}

// Gráficos de Cronograma Previsto vs Realizado
const temDadosCronograma = computed(() => {
  return dashboard.cronograma_previsto_vs_executado && dashboard.cronograma_previsto_vs_executado.length > 0
})

const chartDataCronograma = computed(() => {
  const labels = dashboard.cronograma_previsto_vs_executado.map((c) => c.etapa)
  const previsto = dashboard.cronograma_previsto_vs_executado.map((c) => c.percentual_previsto_acumulado)
  const executado = dashboard.cronograma_previsto_vs_executado.map((c) => c.percentual_executado_acumulado)

  return {
    labels,
    datasets: [
      {
        label: 'Previsto Acumulado (%)',
        borderColor: '#21376b',
        backgroundColor: 'rgba(33, 55, 107, 0.1)',
        fill: true,
        data: previsto,
        tension: 0.3,
      },
      {
        label: 'Executado Real (%)',
        borderColor: '#198754',
        backgroundColor: 'rgba(25, 135, 84, 0.1)',
        fill: false,
        data: executado,
        tension: 0.3,
      },
    ],
  }
})

const chartOptionsCronograma = {
  responsive: true,
  maintainAspectRatio: false,
  scales: {
    y: {
      min: 0,
      max: 100,
      ticks: {
        callback: (val) => `${val}%`,
      },
    },
  },
  plugins: {
    legend: { position: 'bottom' },
    tooltip: {
      callbacks: {
        label: function (context) {
          return `${context.dataset.label}: ${context.parsed.y}%`
        },
      },
    },
  },
}

function getStatusLabel(st) {
  const map = { ativa: 'Ativa', paralisada: 'Paralisada', concluida: 'Concluída', cancelada: 'Cancelada' }
  return map[st] || st
}

function getStatusColor(st) {
  const map = { ativa: 'positive', paralisada: 'warning', concluida: 'secondary', cancelada: 'negative' }
  return map[st] || 'grey'
}

function getMedicaoStatusLabel(st) {
  const map = { rascunho: 'Rascunho', submetida: 'Submetida', aprovada: 'Aprovada', retornada: 'Retornada' }
  return map[st] || st
}

function getMedicaoStatusColor(st) {
  const map = { rascunho: 'grey-7', submetida: 'warning', aprovada: 'positive', retornada: 'negative' }
  return map[st] || 'grey'
}

function formatMoeda(val) {
  if (val === null || val === undefined) return 'R$ 0,00'
  return Number(val).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

function formatData(dt) {
  if (!dt) return '-'
  return dayjs(dt).format('DD/MM/YYYY')
}

onMounted(() => {
  carregarDashboard()
})
</script>

<style scoped>
.card-rounded {
  border-radius: 6px;
}
.text-decoration-none {
  text-decoration: none;
}
.text-decoration-none:hover {
  text-decoration: underline;
}
</style>
