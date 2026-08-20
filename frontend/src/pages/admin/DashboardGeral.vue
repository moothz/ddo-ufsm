<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <div class="row justify-between items-center q-mb-lg">
      <div>
        <h1 class="text-h5 text-weight-bold text-primary q-ma-none">Dashboard Geral — PROINFRA</h1>
        <div class="text-caption text-grey-7">Visão geral e monitoramento de todas as obras da UFSM</div>
      </div>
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

    <!-- Cards de Resumo de Status -->
    <div class="row q-col-gutter-md q-mb-lg">
      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="bg-primary text-white card-rounded shadow-1">
          <q-card-section>
            <div class="text-caption text-blue-2">Obras Ativas</div>
            <div class="text-h4 text-weight-bold">{{ dados.ativas || 0 }}</div>
            <div class="text-caption text-blue-2 q-mt-xs">Total de obras: {{ dados.total_obras || 0 }}</div>
          </q-card-section>
        </q-card>
      </div>

      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="bg-warning text-dark card-rounded shadow-1">
          <q-card-section>
            <div class="text-caption text-grey-9">Obras Paralisadas</div>
            <div class="text-h4 text-weight-bold">{{ dados.paralisadas || 0 }}</div>
            <div class="text-caption text-grey-8 q-mt-xs">Aguardando retomada</div>
          </q-card-section>
        </q-card>
      </div>

      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="bg-positive text-white card-rounded shadow-1">
          <q-card-section>
            <div class="text-caption text-green-1">Obras Concluídas</div>
            <div class="text-h4 text-weight-bold">{{ dados.concluidas || 0 }}</div>
            <div class="text-caption text-green-1 q-mt-xs">Execução finalizada</div>
          </q-card-section>
        </q-card>
      </div>

      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="bg-secondary text-white card-rounded shadow-1">
          <q-card-section>
            <div class="text-caption text-blue-1">Medições Pendentes</div>
            <div class="text-h4 text-weight-bold">{{ dados.medicoes_pendentes || 0 }}</div>
            <div class="text-caption text-blue-1 q-mt-xs">Aguardando aprovação fiscal</div>
          </q-card-section>
        </q-card>
      </div>
    </div>

    <!-- Tabela de Obras Recentes -->
    <q-card class="card-rounded shadow-1">
      <q-card-section class="row justify-between items-center">
        <div>
          <div class="text-subtitle1 text-weight-bold text-primary">Obras Recentes</div>
          <div class="text-caption text-grey-6">Últimas obras cadastradas no sistema</div>
        </div>
        <q-btn flat color="primary" label="Ver Todas as Obras" to="/admin/obras" no-caps />
      </q-card-section>

      <q-separator />

      <q-table
        :rows="dados.obras_recentes || []"
        :columns="columns"
        row-key="id"
        :loading="loading"
        no-data-label="Nenhuma obra recente encontrada."
        hide-pagination
        :pagination="{ rowsPerPage: 10 }"
        class="no-shadow"
      >
        <template v-slot:body-cell-id_obra="props">
          <q-td :props="props">
            <router-link :to="`/admin/obras/${props.row.id}`" class="text-weight-bold text-primary text-decoration-none">
              {{ props.row.id_obra }}
            </router-link>
          </q-td>
        </template>

        <template v-slot:body-cell-nome="props">
          <q-td :props="props">
            <div class="text-weight-bold">{{ props.row.nome || 'Sem título' }}</div>
            <div class="text-caption text-grey-7 ellipsis" style="max-width: 300px;">
              {{ props.row.objeto_contratado }}
            </div>
          </q-td>
        </template>

        <template v-slot:body-cell-valor_contrato="props">
          <q-td :props="props">
            {{ formatMoeda(props.row.valor_contrato) }}
          </q-td>
        </template>

        <template v-slot:body-cell-status="props">
          <q-td :props="props" class="text-center">
            <q-chip :color="getStatusColor(props.row.status)" text-color="white" dense size="sm" class="text-weight-bold">
              {{ getStatusLabel(props.row.status) }}
            </q-chip>
          </q-td>
        </template>

        <template v-slot:body-cell-acoes="props">
          <q-td :props="props" class="text-center">
            <q-btn flat round dense color="primary" icon="visibility" :to="`/admin/obras/${props.row.id}`">
              <q-tooltip>Ver Detalhes</q-tooltip>
            </q-btn>
          </q-td>
        </template>
      </q-table>
    </q-card>
  </q-page>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import apiService from 'src/services/api'
import { useQuasar } from 'quasar'

const $q = useQuasar()
const loading = ref(false)

const dados = reactive({
  total_obras: 0,
  ativas: 0,
  paralisadas: 0,
  concluidas: 0,
  canceladas: 0,
  medicoes_pendentes: 0,
  obras_alerta_diario: 0,
  obras_recentes: [],
})

const columns = [
  { name: 'id_obra', label: 'ID', field: 'id_obra', align: 'left', sortable: true },
  { name: 'nome', label: 'Obra / Objeto', field: 'nome', align: 'left', sortable: true },
  { name: 'empresa_nome', label: 'Empresa', field: 'empresa_nome', align: 'left' },
  { name: 'valor_contrato', label: 'Valor', field: 'valor_contrato', align: 'right' },
  { name: 'status', label: 'Status', field: 'status', align: 'center' },
  { name: 'acoes', label: 'Ações', align: 'center' },
]

async function carregarDashboard() {
  loading.value = true
  try {
    const res = await apiService.getDashboardGeral()
    Object.assign(dados, res.data)
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar dados do dashboard.' })
  } finally {
    loading.value = false
  }
}

function getStatusLabel(status) {
  const map = {
    ativa: 'Ativa',
    paralisada: 'Paralisada',
    concluida: 'Concluída',
    cancelada: 'Cancelada',
  }
  return map[status] || status
}

function getStatusColor(status) {
  const map = {
    ativa: 'positive',
    paralisada: 'warning',
    concluida: 'secondary',
    cancelada: 'negative',
  }
  return map[status] || 'grey'
}

function formatMoeda(val) {
  if (val === null || val === undefined) return 'R$ 0,00'
  return Number(val).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

onMounted(() => {
  carregarDashboard()
})
</script>

<style scoped>
.text-decoration-none {
  text-decoration: none;
}
.text-decoration-none:hover {
  text-decoration: underline;
}
</style>
