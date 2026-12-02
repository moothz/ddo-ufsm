<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <!-- Header e Ações -->
    <div class="row items-center justify-between q-mb-lg">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round icon="arrow_back" color="primary" @click="$router.back()" />
        <div>
          <div class="row items-center q-gutter-sm">
            <h1 class="text-h5 text-weight-bold text-primary q-ma-none">
              Cronograma Físico-Financeiro
            </h1>
            <q-badge v-if="cronograma?.itens?.length" color="primary" class="text-weight-bold">
              {{ cronograma.itens.length }} itens / {{ etapas.length }} etapas
            </q-badge>
          </div>
          <div class="text-caption text-grey-7">
            {{ obra ? `[${obra.id_obra}] ${obra.nome || obra.objeto_contratado}` : 'Carregando obra...' }}
          </div>
        </div>
      </div>

      <!-- Botões de Ação -->
      <div class="row items-center q-gutter-sm">
        <q-btn
          v-if="cronograma?.itens?.length"
          color="secondary"
          icon="download"
          label="Baixar Planilha (.xlsx)"
          outline
          no-caps
          :loading="baixandoPlanilha"
          @click="baixarPlanilhaCronograma"
        />

        <q-btn
          v-if="podeEditar"
          color="primary"
          icon="upload_file"
          :label="cronograma?.itens?.length ? 'Reimportar Cronograma' : 'Importar Cronograma'"
          unelevated
          no-caps
          @click="modalImportarAberto = true"
        >
          <q-tooltip>Importar planilha Excel exportada do OrcaFascio</q-tooltip>
        </q-btn>
      </div>
    </div>

    <ObraTabNav :obra-id="obraId" active-tab="cronograma" :obra-data="obra" />

    <!-- Loading -->
    <div v-if="loading" class="text-center q-py-xl">
      <q-spinner-dots size="48px" color="primary" />
      <div class="text-grey-7 q-mt-md">Carregando cronograma físico-financeiro...</div>
    </div>

    <!-- Sem Cronograma Cadastrado -->
    <div v-else-if="!cronograma || !cronograma.itens || cronograma.itens.length === 0" class="text-center q-py-xl">
      <q-icon name="calendar_month" size="64px" color="grey-4" />
      <div class="text-h6 text-grey-6 q-mt-md">Nenhum cronograma físico-financeiro cadastrado</div>
      <div class="text-caption text-grey-5 q-mb-lg">
        Importe uma planilha Excel (.xlsx) exportada do OrcaFascio para visualizar a projeção física e financeira da obra.
      </div>
      <q-btn
        v-if="podeEditar"
        color="primary"
        icon="upload_file"
        label="Importar Planilha do Cronograma"
        unelevated
        no-caps
        @click="modalImportarAberto = true"
      />
    </div>

    <!-- Conteúdo do Cronograma -->
    <div v-else>
      <!-- Cards de Resumo -->
      <div class="row q-col-gutter-md q-mb-lg">
        <div class="col-12 col-sm-6 col-md-3">
          <q-card class="card-rounded shadow-1 bg-primary text-white">
            <q-card-section>
              <div class="text-caption text-blue-2">Valor Total Previsto</div>
              <div class="text-h6 text-weight-bold">{{ formatMoeda(totalCustoPrevisto) }}</div>
              <div class="text-caption text-blue-2">{{ etapas.length }} etapas temporais</div>
            </q-card-section>
          </q-card>
        </div>

        <div class="col-12 col-sm-6 col-md-3">
          <q-card class="card-rounded shadow-1 bg-secondary text-white">
            <q-card-section>
              <div class="text-caption text-blue-1">Execução Real Aprovada</div>
              <div class="text-h6 text-weight-bold">{{ cronograma.percentual_executado_real || 0 }}%</div>
              <div class="text-caption text-blue-1">{{ formatMoeda(cronograma.valor_executado_real || 0) }}</div>
            </q-card-section>
          </q-card>
        </div>

        <div class="col-12 col-sm-6 col-md-3">
          <q-card class="card-rounded shadow-1 bg-accent text-white">
            <q-card-section>
              <div class="text-caption text-green-1">Macroetapas Mapeadas</div>
              <div class="text-h6 text-weight-bold">{{ cronograma.itens.length }} itens</div>
              <div class="text-caption text-green-1">100% distribuído</div>
            </q-card-section>
          </q-card>
        </div>

        <div class="col-12 col-sm-6 col-md-3">
          <q-card class="card-rounded shadow-1 bg-grey-9 text-white">
            <q-card-section>
              <div class="text-caption text-grey-4">Última Atualização</div>
              <div class="text-subtitle1 text-weight-bold">{{ formatDataHora(cronograma.importado_em) }}</div>
              <div class="text-caption text-grey-4">Importado via OrcaFascio</div>
            </q-card-section>
          </q-card>
        </div>
      </div>

      <!-- Gráfico de Curva S (Previsto vs Executado) -->
      <q-card class="card-rounded shadow-1 q-mb-lg bg-white" v-if="chartData">
        <q-card-section class="row justify-between items-center">
          <div>
            <div class="text-subtitle1 text-weight-bold text-primary">
              Curva S — Projeção Física Acumulada
            </div>
            <div class="text-caption text-grey-7">
              Evolução percentual planejada ao longo das etapas da obra
            </div>
          </div>
          <div class="row items-center q-gutter-sm">
            <q-badge color="primary" label="Previsto Acumulado (%)" />
            <q-badge color="accent" label="Real Executado (%)" />
          </div>
        </q-card-section>
        <q-separator />
        <q-card-section style="height: 280px;">
          <Line :data="chartData" :options="chartOptions" />
        </q-card-section>
      </q-card>

      <!-- Barra de Ferramentas da Tabela -->
      <div class="row items-center justify-between q-mb-sm">
        <div class="row items-center q-gutter-sm">
          <q-input
            v-model="filtroTexto"
            dense
            outlined
            placeholder="Filtrar por código ou descrição..."
            clearable
            class="bg-white"
            style="min-width: 280px;"
          >
            <template v-slot:append><q-icon name="search" /></template>
          </q-input>

          <q-btn-toggle
            v-model="modoExibicao"
            toggle-color="primary"
            flat
            dense
            :options="[
              { label: '% e R$', value: 'ambos' },
              { label: 'Apenas %', value: 'perc' },
              { label: 'Apenas R$', value: 'valor' },
            ]"
          />
        </div>

        <div class="text-caption text-grey-7">
          Exibindo <strong>{{ itensFiltrados.length }}</strong> de {{ cronograma.itens.length }} itens
        </div>
      </div>

      <!-- Tabela Matriz do Cronograma -->
      <q-card class="card-rounded shadow-1 bg-white">
        <q-markup-table flat bordered dense class="tabela-cronograma">
          <thead>
            <tr class="bg-primary text-white">
              <th style="width: 70px;" class="text-center sticky-col">Item</th>
              <th style="min-width: 250px;" class="text-left sticky-col-2">Descrição dos Serviços</th>
              <th style="width: 110px;" class="text-right">Total (R$)</th>
              <th style="width: 70px;" class="text-right">Total (%)</th>
              <th
                v-for="etapa in etapas"
                :key="etapa"
                style="min-width: 110px;"
                class="text-center"
              >
                {{ etapa }}
              </th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="item in itensFiltrados"
              :key="item.id"
              class="linha-item"
            >
              <td class="text-center text-weight-bold sticky-col bg-grey-1">{{ item.codigo }}</td>
              <td class="text-left text-weight-medium sticky-col-2 bg-grey-1">{{ item.descricao }}</td>
              <td class="text-right text-weight-bold text-primary">{{ formatMoeda(item.valor_total) }}</td>
              <td class="text-right text-weight-bold">{{ item.percentual }}%</td>
              
              <!-- Colunas de Etapas -->
              <td
                v-for="etapa in etapas"
                :key="etapa"
                class="text-center"
                :class="{ 'bg-blue-1 text-primary text-weight-medium': item.dados_mensais?.[etapa] }"
              >
                <template v-if="item.dados_mensais?.[etapa]">
                  <div v-if="modoExibicao !== 'valor'" class="text-weight-bold">
                    {{ item.dados_mensais[etapa].percentual }}%
                  </div>
                  <div v-if="modoExibicao !== 'perc'" class="text-caption text-grey-8">
                    {{ formatMoeda(item.dados_mensais[etapa].valor) }}
                  </div>
                </template>
                <template v-else>
                  <span class="text-grey-4">-</span>
                </template>
              </td>
            </tr>
          </tbody>

          <!-- Rodapé de Totais Consolidados -->
          <tfoot>
            <!-- Linha: Porcentagem Simples -->
            <tr class="bg-grey-2 text-weight-bold">
              <td colspan="2" class="text-right sticky-col-full">Percentual por Etapa:</td>
              <td class="text-right">{{ formatMoeda(totalCustoPrevisto) }}</td>
              <td class="text-right">100,00%</td>
              <td
                v-for="etapa in etapas"
                :key="etapa"
                class="text-center text-primary"
              >
                {{ getTotaisEtapa(etapa, 'porcentagem') }}%
              </td>
            </tr>

            <!-- Linha: Custo por Etapa -->
            <tr class="bg-grey-2 text-weight-bold">
              <td colspan="2" class="text-right sticky-col-full">Custo por Etapa (R$):</td>
              <td class="text-right">-</td>
              <td class="text-right">-</td>
              <td
                v-for="etapa in etapas"
                :key="etapa"
                class="text-center"
              >
                {{ formatMoeda(getTotaisEtapa(etapa, 'custo')) }}
              </td>
            </tr>

            <!-- Linha: Porcentagem Acumulada -->
            <tr class="bg-primary text-white text-weight-bold">
              <td colspan="2" class="text-right sticky-col-full">Percentual Acumulado (%):</td>
              <td class="text-right">-</td>
              <td class="text-right">100,00%</td>
              <td
                v-for="etapa in etapas"
                :key="etapa"
                class="text-center text-accent-light"
              >
                {{ getTotaisEtapa(etapa, 'porcentagem_acumulada') }}%
              </td>
            </tr>

            <!-- Linha: Custo Acumulado -->
            <tr class="bg-blue-10 text-white text-weight-bold">
              <td colspan="2" class="text-right sticky-col-full">Custo Acumulado (R$):</td>
              <td class="text-right">{{ formatMoeda(totalCustoPrevisto) }}</td>
              <td class="text-right">-</td>
              <td
                v-for="etapa in etapas"
                :key="etapa"
                class="text-center"
              >
                {{ formatMoeda(getTotaisEtapa(etapa, 'custo_acumulado')) }}
              </td>
            </tr>
          </tfoot>
        </q-markup-table>
      </q-card>
    </div>

    <!-- Modal de Importação de Cronograma -->
    <q-dialog v-model="modalImportarAberto">
      <q-card style="min-width: 420px; max-width: 520px;" class="card-rounded">
        <q-card-section class="row items-center justify-between q-pb-none">
          <div class="text-h6 text-weight-bold text-primary">Importar Cronograma (OrcaFascio)</div>
          <q-btn flat round dense icon="close" v-close-popup />
        </q-card-section>

        <q-card-section>
          <div class="text-body2 text-grey-8 q-mb-md">
            Selecione o arquivo <strong>.xlsx</strong> exportado do OrcaFascio com as colunas de etapas/meses físico-financeiras.
          </div>

          <q-banner v-if="cronograma?.itens?.length" class="bg-warning text-dark card-rounded q-mb-md" dense>
            <template v-slot:avatar><q-icon name="warning" color="dark" /></template>
            A importação substituirá o cronograma existente para esta obra.
          </q-banner>

          <q-file
            v-model="arquivoExcel"
            label="Selecione o arquivo .xlsx *"
            outlined
            dense
            accept=".xlsx,.xls"
            clearable
          >
            <template v-slot:prepend><q-icon name="attach_file" color="primary" /></template>
          </q-file>
        </q-card-section>

        <q-card-actions align="right" class="q-pa-md">
          <q-btn flat label="Cancelar" color="grey-7" v-close-popup no-caps />
          <q-btn
            color="primary"
            icon="upload"
            label="Processar Importação"
            unelevated
            no-caps
            :loading="importando"
            :disable="!arquivoExcel"
            @click="executarImportacao"
          />
        </q-card-actions>
      </q-card>
    </q-dialog>
  </q-page>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from 'src/stores/auth'
import { useIdentidadeStore } from 'src/stores/identidade'
import apiService from 'src/services/api'
import ObraTabNav from 'src/components/ObraTabNav.vue'
import { useQuasar } from 'quasar'
import {
  Chart as ChartJS,
  Title,
  Tooltip,
  Legend,
  LineElement,
  PointElement,
  CategoryScale,
  LinearScale,
} from 'chart.js'
import { Line } from 'vue-chartjs'

ChartJS.register(Title, Tooltip, Legend, LineElement, PointElement, CategoryScale, LinearScale)

const route = useRoute()
const $q = useQuasar()
const authStore = useAuthStore()
const identidadeStore = useIdentidadeStore()

const obraId = computed(() => route.params.id)
const obra = ref(null)
const cronograma = ref(null)
const loading = ref(false)
const filtroTexto = ref('')
const modoExibicao = ref('ambos')

const modalImportarAberto = ref(false)
const arquivoExcel = ref(null)
const importando = ref(false)
const baixandoPlanilha = ref(false)

const podeEditar = computed(() => {
  if (authStore.isProinfra) return true
  if (authStore.isEngenheiro) {
    if (obra.value?.is_vinculado) return true
    const siape = authStore.user?.siape
    if (siape && Array.isArray(obra.value?.engenheiros_detalhes)) {
      return obra.value.engenheiros_detalhes.some(e => String(e.siape) === String(siape))
    }
  }
  return false
})

const etapas = computed(() => {
  if (!cronograma.value || !cronograma.value.totais_etapas) return []
  return cronograma.value.totais_etapas.etapas || []
})

const totalCustoPrevisto = computed(() => {
  if (!cronograma.value || !cronograma.value.itens) return 0
  return cronograma.value.itens.reduce((acc, it) => acc + Number(it.valor_total || 0), 0)
})

const itensFiltrados = computed(() => {
  if (!cronograma.value || !cronograma.value.itens) return []
  if (!filtroTexto.value) return cronograma.value.itens
  const q = filtroTexto.value.toLowerCase()
  return cronograma.value.itens.filter(i =>
    (i.codigo && i.codigo.toLowerCase().includes(q)) ||
    (i.descricao && i.descricao.toLowerCase().includes(q))
  )
})

function getTotaisEtapa(etapa, chave) {
  if (!cronograma.value?.totais_etapas?.[chave]) return 0
  return cronograma.value.totais_etapas[chave][etapa] || 0
}

const chartData = computed(() => {
  if (!etapas.value.length) return null

  const labels = etapas.value
  const previstoAcumulado = labels.map(etapa => getTotaisEtapa(etapa, 'porcentagem_acumulada'))

  const datasets = [
    {
      label: 'Previsto Acumulado (%)',
      backgroundColor: identidadeStore.cor_primaria || '#21376b',
      borderColor: identidadeStore.cor_primaria || '#21376b',
      borderWidth: 2,
      data: previstoAcumulado,
      tension: 0.2,
      fill: false,
    },
  ]

  const realExecutado = Number(cronograma.value?.percentual_executado_real || 0)
  if (realExecutado > 0) {
    const realData = labels.map((_, idx) => (idx === 0 ? realExecutado : null))
    datasets.push({
      label: 'Real Executado (%)',
      backgroundColor: '#198754',
      borderColor: '#198754',
      borderWidth: 3,
      pointRadius: 6,
      data: realData,
      tension: 0,
    })
  }

  return { labels, datasets }
})

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  scales: {
    y: {
      min: 0,
      max: 100,
      ticks: {
        callback: value => `${value}%`,
      },
    },
  },
}

async function carregarObra() {
  if (!obraId.value) return
  try {
    const res = await apiService.getObra(obraId.value)
    obra.value = res.data
  } catch (err) {
    console.error(err)
  }
}

async function carregarCronograma() {
  if (!obraId.value) return
  loading.value = true
  try {
    const res = await apiService.getCronograma(obraId.value)
    cronograma.value = res.data
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar cronograma físico-financeiro.' })
  } finally {
    loading.value = false
  }
}

async function baixarPlanilhaCronograma() {
  if (!obraId.value) return
  baixandoPlanilha.value = true
  try {
    const res = await apiService.downloadCronograma(obraId.value)
    const blob = new Blob([res.data], {
      type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    const safeId = obra.value?.id_obra?.replace('/', '_') || obraId.value
    link.setAttribute('download', `cronograma_${safeId}.xlsx`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
    $q.notify({ type: 'positive', message: 'Planilha do cronograma baixada com sucesso!' })
  } catch (err) {
    $q.notify({ type: 'negative', message: 'Erro ao baixar a planilha do cronograma.' })
  } finally {
    baixandoPlanilha.value = false
  }
}

async function processarEnvioCronograma() {
  importando.value = true
  try {
    const formData = new FormData()
    formData.append('arquivo', arquivoExcel.value)
    formData.append('substituir', 'true')

    const res = await apiService.importarCronograma(obraId.value, formData)
    cronograma.value = res.data.cronograma
    modalImportarAberto.value = false
    arquivoExcel.value = null

    $q.notify({
      type: 'positive',
      message: res.data.mensagem || 'Cronograma importado com sucesso!',
    })
  } catch (err) {
    const erroMsg = err.response?.data?.erros?.join(' ') || err.response?.data?.erro || 'Erro ao importar cronograma.'
    $q.notify({ type: 'negative', message: erroMsg })
  } finally {
    importando.value = false
  }
}

function executarImportacao() {
  if (!arquivoExcel.value) return
  if (cronograma.value?.itens?.length) {
    $q.dialog({
      title: 'Confirmar Substituição de Cronograma',
      message: 'A reimportação irá substituir integralmente todos os dados do cronograma físico-financeiro existente desta obra. Deseja prosseguir?',
      cancel: { label: 'Cancelar', flat: true },
      ok: { label: 'Substituir Cronograma', color: 'warning', textColor: 'dark' },
      persistent: true,
    }).onOk(() => {
      processarEnvioCronograma()
    })
  } else {
    processarEnvioCronograma()
  }
}

function formatMoeda(val) {
  if (val === null || val === undefined) return 'R$ 0,00'
  return Number(val).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

function formatDataHora(dt) {
  if (!dt) return '-'
  return new Date(dt).toLocaleString('pt-BR')
}

onMounted(async () => {
  await carregarObra()
  await carregarCronograma()
})
</script>

<style scoped>
.card-rounded {
  border-radius: 6px;
}
.tabela-cronograma {
  max-height: 70vh;
}
.sticky-col {
  position: sticky;
  left: 0;
  z-index: 2;
}
.sticky-col-2 {
  position: sticky;
  left: 70px;
  z-index: 2;
}
.sticky-col-full {
  position: sticky;
  left: 0;
  z-index: 2;
}
.text-accent-light {
  color: #98ff98 !important;
}
</style>
