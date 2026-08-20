<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <!-- Header -->
    <div class="row items-center justify-between q-mb-lg">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round icon="arrow_back" color="primary" @click="voltar" />
        <div>
          <h1 class="text-h5 text-weight-bold text-primary q-ma-none">Medições de Obra</h1>
          <div class="text-caption text-grey-7" v-if="obra">
            [{{ obra.id_obra }}] {{ obra.nome || obra.objeto_contratado }}
          </div>
        </div>
      </div>

      <div class="row items-center q-gutter-sm">
        <q-btn
          color="secondary"
          icon="picture_as_pdf"
          label="Exportar PDF"
          unelevated
          no-caps
          :loading="exportandoPdf"
          @click="exportarPdf"
        />
        <q-btn
          v-if="authStore.isEmpresa"
          color="primary"
          icon="add"
          label="Nova Medição"
          unelevated
          no-caps
          :to="`/empresa/obras/${obraId}/medicoes/nova`"
        />
        <q-btn
          outline
          color="primary"
          icon="request_quote"
          label="Ver Orçamento"
          no-caps
          :to="getRotaOrcamento()"
        />
      </div>
    </div>

    <!-- Banner de Alerta de Medição Retornada (Empresa) -->
    <q-banner
      v-if="temMedicaoRetornada && authStore.isEmpresa"
      class="bg-warning text-dark card-rounded q-mb-lg shadow-1"
      rounded
    >
      <template v-slot:avatar>
        <q-icon name="warning" color="dark" size="32px" />
      </template>
      <div class="text-weight-bold text-subtitle1">Atenção: Existem medições devolvidas pela fiscalização!</div>
      <div>
        Uma ou mais medições foram retornadas com apontamentos ou pendências técnicas. Verifique as justificativas e faça as correções necessárias para re-submissão.
      </div>
    </q-banner>

    <!-- Filtros e Busca -->
    <q-card class="card-rounded shadow-1 q-mb-lg">
      <q-card-section class="q-py-sm">
        <div class="row q-col-gutter-md items-center">
          <div class="col-12 col-sm-4 col-md-3">
            <q-select
              v-model="filtroStatus"
              dense
              outlined
              :options="[
                { label: 'Todos os Status', value: null },
                { label: 'Rascunho', value: 'rascunho' },
                { label: 'Submetida', value: 'submetida' },
                { label: 'Aprovada', value: 'aprovada' },
                { label: 'Retornada', value: 'retornada' },
              ]"
              emit-value
              map-options
              label="Filtrar por Status"
              @update:model-value="carregarMedicoes"
            />
          </div>

          <div class="col-12 col-sm-auto">
            <q-btn
              flat
              dense
              color="grey-7"
              icon="clear"
              label="Limpar Filtros"
              no-caps
              @click="limparFiltros"
            />
          </div>
        </div>
      </q-card-section>
    </q-card>

    <!-- Tabela de Medições -->
    <q-card class="card-rounded shadow-1">
      <q-table
        :rows="medicoes"
        :columns="colunas"
        row-key="id"
        :loading="loading"
        flat
        no-data-label="Nenhuma medição cadastrada nesta obra."
      >
        <!-- Custom Slot: Número -->
        <template v-slot:body-cell-numero="props">
          <q-td :props="props">
            <div class="row items-center q-gutter-xs">
              <span class="text-weight-bold text-primary">#{{ props.row.numero }}</span>
              <q-badge v-if="props.row.flag_retorno" color="negative" dense>
                Retornada
              </q-badge>
            </div>
          </q-td>
        </template>

        <!-- Custom Slot: Status -->
        <template v-slot:body-cell-status="props">
          <q-td :props="props">
            <q-chip
              :color="getStatusColor(props.row.status)"
              text-color="white"
              dense
              class="text-weight-bold"
            >
              {{ props.row.status_display || props.row.status }}
            </q-chip>
          </q-td>
        </template>

        <!-- Custom Slot: Valor Total -->
        <template v-slot:body-cell-valor_total="props">
          <q-td :props="props" class="text-right">
            <span class="text-weight-bold text-primary">
              {{ formatMoeda(props.row.valor_total) }}
            </span>
          </q-td>
        </template>

        <!-- Custom Slot: Datas -->
        <template v-slot:body-cell-data_criacao="props">
          <q-td :props="props">
            {{ formatData(props.row.data_criacao) }}
          </q-td>
        </template>

        <template v-slot:body-cell-data_aprovacao="props">
          <q-td :props="props">
            <span v-if="props.row.data_aprovacao">
              {{ formatData(props.row.data_aprovacao) }}
              <span class="text-caption text-grey-6" v-if="props.row.aprovada_por_nome">
                ({{ props.row.aprovada_por_nome }})
              </span>
            </span>
            <span v-else class="text-grey-5">—</span>
          </q-td>
        </template>

        <!-- Custom Slot: Ações -->
        <template v-slot:body-cell-acoes="props">
          <q-td :props="props" class="text-right">
            <div class="row items-center justify-end q-gutter-xs">
              <q-btn
                flat
                dense
                round
                color="primary"
                icon="visibility"
                :to="getRotaDetalhe(props.row)"
              >
                <q-tooltip>Ver Detalhes</q-tooltip>
              </q-btn>

              <q-btn
                v-if="authStore.isEmpresa && ['rascunho', 'retornada'].includes(props.row.status)"
                flat
                dense
                round
                color="secondary"
                icon="edit"
                :to="`/empresa/obras/${obraId}/medicoes/${props.row.id}/editar`"
              >
                <q-tooltip>Editar Medição</q-tooltip>
              </q-btn>
            </div>
          </q-td>
        </template>
      </q-table>
    </q-card>
  </q-page>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from 'src/stores/auth'
import apiService from 'src/services/api'
import { useQuasar } from 'quasar'

const $q = useQuasar()
const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

const obraId = computed(() => route.params.id || route.params.obraId)
const obra = ref(null)
const medicoes = ref([])
const loading = ref(false)
const exportandoPdf = ref(false)
const filtroStatus = ref(null)

async function exportarPdf() {
  if (!obraId.value) return
  exportandoPdf.value = true
  try {
    const res = await apiService.getRelatorioMedicoes(obraId.value, { download: true })
    const blob = new Blob([res.data], { type: 'application/pdf' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `resumo_medicoes_${obra.value?.id_obra?.replace('/', '_') || obraId.value}.pdf`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)

    $q.notify({ type: 'positive', message: 'Relatório de medições gerado com sucesso!' })
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao gerar relatório em PDF das medições.' })
  } finally {
    exportandoPdf.value = false
  }
}

const colunas = [
  { name: 'numero', label: 'Nº Medição', field: 'numero', align: 'left', sortable: true },
  { name: 'data_criacao', label: 'Data de Lançamento', field: 'data_criacao', align: 'left', sortable: true },
  { name: 'valor_total', label: 'Valor Total Medido', field: 'valor_total', align: 'right', sortable: true },
  { name: 'status', label: 'Status', field: 'status', align: 'center', sortable: true },
  { name: 'data_aprovacao', label: 'Data de Aprovação', field: 'data_aprovacao', align: 'left' },
  { name: 'acoes', label: 'Ações', align: 'right' },
]

const temMedicaoRetornada = computed(() => {
  return medicoes.value.some(m => m.flag_retorno || m.status === 'retornada')
})

async function carregarObra() {
  if (!obraId.value) return
  try {
    const res = await apiService.getObra(obraId.value)
    obra.value = res.data
  } catch (err) {
    console.error(err)
  }
}

async function carregarMedicoes() {
  if (!obraId.value) return
  loading.value = true
  try {
    const params = { obra: obraId.value }
    if (filtroStatus.value) params.status = filtroStatus.value

    const res = await apiService.getMedicoes(params)
    medicoes.value = res.data.results || res.data || []
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar lista de medições.' })
  } finally {
    loading.value = false
  }
}

function limparFiltros() {
  filtroStatus.value = null
  carregarMedicoes()
}

function getStatusColor(status) {
  const map = {
    rascunho: 'grey-7',
    submetida: 'secondary',
    aprovada: 'accent',
    retornada: 'negative',
  }
  return map[status] || 'grey'
}

function getRotaDetalhe(medicao) {
  if (authStore.isProinfra) return `/admin/obras/${obraId.value}/medicoes/${medicao.id}`
  if (authStore.isEngenheiro) return `/engenheiro/obras/${obraId.value}/medicoes/${medicao.id}`
  return `/empresa/obras/${obraId.value}/medicoes/${medicao.id}`
}

function getRotaOrcamento() {
  if (authStore.isProinfra) return `/admin/obras/${obraId.value}/orcamento`
  if (authStore.isEngenheiro) return `/engenheiro/obras/${obraId.value}/orcamento`
  return `/empresa/obras/${obraId.value}/orcamento`
}

function voltar() {
  if (authStore.isProinfra) router.push(`/admin/obras/${obraId.value}`)
  else if (authStore.isEngenheiro) router.push('/engenheiro/obras')
  else router.push('/empresa/obras')
}

function formatMoeda(val) {
  if (val === null || val === undefined) return 'R$ 0,00'
  return Number(val).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

function formatData(dataStr) {
  if (!dataStr) return ''
  const d = new Date(dataStr)
  return d.toLocaleDateString('pt-BR')
}

onMounted(async () => {
  await carregarObra()
  await carregarMedicoes()
})
</script>
