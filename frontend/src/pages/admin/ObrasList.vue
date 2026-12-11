<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <div class="row justify-between items-center q-mb-lg">
      <div>
        <h1 class="text-h5 text-weight-bold text-primary q-ma-none">Gestão de Obras</h1>
        <div class="text-caption text-grey-7">Cadastro, fiscalização e vinculação de obras{{ identidadeStore.instituicao_sigla ? ` (${identidadeStore.instituicao_sigla})` : '' }}</div>
      </div>
      <q-btn
        color="primary"
        icon="add"
        label="Nova Obra"
        unelevated
        no-caps
        to="/admin/obras/nova"
      />
    </div>

    <!-- Filtros e Busca -->
    <q-card class="card-rounded shadow-1 q-mb-md">
      <q-card-section class="q-py-sm">
        <div class="row q-col-gutter-md items-center">
          <div class="col-12 col-md-5">
            <q-input
              v-model="filtroTexto"
              dense
              outlined
              placeholder="Buscar por ID, nome, contrato ou objeto..."
              clearable
            >
              <template v-slot:prepend><q-icon name="search" /></template>
            </q-input>
          </div>
          <div class="col-12 col-md-4">
            <q-select
              v-model="filtroStatus"
              :options="statusOptions"
              dense
              outlined
              emit-value
              map-options
              label="Status da Obra"
            />
          </div>
          <div class="col-12 col-md-3 text-right">
            <q-btn flat icon="refresh" label="Atualizar" color="primary" no-caps @click="carregarObras" :loading="loading" />
          </div>
        </div>
      </q-card-section>
    </q-card>

    <!-- Tabela de Obras -->
    <q-card class="card-rounded shadow-1">
      <q-table
        :rows="obrasFiltradas"
        :columns="columns"
        row-key="id"
        :loading="loading"
        no-data-label="Nenhuma obra encontrada."
        :pagination="{ rowsPerPage: 15 }"
        class="no-shadow"
      >
        <!-- Coluna ID -->
        <template v-slot:body-cell-id_obra="props">
          <q-td :props="props">
            <router-link :to="`/admin/obras/${props.row.id}`" class="text-weight-bold text-primary text-decoration-none">
              {{ props.row.id_obra }}
            </router-link>
          </q-td>
        </template>

        <!-- Coluna Obra / Objeto -->
        <template v-slot:body-cell-nome="props">
          <q-td :props="props">
            <div class="text-weight-bold text-dark">{{ props.row.nome || 'Sem título' }}</div>
            <div class="text-caption text-grey-7 ellipsis" style="max-width: 320px;">
              {{ props.row.objeto_contratado }}
            </div>
          </q-td>
        </template>

        <!-- Coluna Empresa -->
        <template v-slot:body-cell-empresa="props">
          <q-td :props="props">
            <div class="text-weight-medium">{{ props.row.empresa_nome || 'Não definida' }}</div>
            <div class="text-caption text-grey-6">{{ formatCnpj(props.row.empresa_cnpj) }}</div>
          </q-td>
        </template>

        <!-- Coluna Valor -->
        <template v-slot:body-cell-valor_contrato="props">
          <q-td :props="props">
            <div class="text-weight-medium">{{ formatMoeda(props.row.valor_contrato_atualizado ?? props.row.valor_contrato) }}</div>
            <div v-if="props.row.qtd_aditivos_valor > 0 || props.row.qtd_reajustes_contratuais > 0" class="text-caption text-grey-6" style="font-size: 11px;">
              Original: {{ formatMoeda(props.row.valor_contrato) }}
            </div>
          </q-td>
        </template>

        <!-- Coluna Status -->
        <template v-slot:body-cell-status="props">
          <q-td :props="props" class="text-center">
            <q-chip :color="getStatusColor(props.row.status)" text-color="white" dense size="sm" class="text-weight-bold">
              {{ getStatusLabel(props.row.status) }}
            </q-chip>
          </q-td>
        </template>

        <!-- Coluna Ações -->
        <template v-slot:body-cell-acoes="props">
          <q-td :props="props" class="text-center q-gutter-xs">
            <q-btn
              flat
              round
              dense
              color="primary"
              icon="visibility"
              :to="`/admin/obras/${props.row.id}`"
            >
              <q-tooltip>Visualizar Detalhes</q-tooltip>
            </q-btn>
            <q-btn
              flat
              round
              dense
              color="secondary"
              icon="edit"
              :to="`/admin/obras/${props.row.id}/editar`"
            >
              <q-tooltip>Editar Obra</q-tooltip>
            </q-btn>
            <q-btn
              flat
              round
              dense
              color="negative"
              icon="delete"
              @click="confirmarExclusao(props.row)"
            >
              <q-tooltip>Excluir Obra</q-tooltip>
            </q-btn>
          </q-td>
        </template>
      </q-table>
    </q-card>
  </q-page>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import apiService from 'src/services/api'
import { useQuasar } from 'quasar'
import { useIdentidadeStore } from 'src/stores/identidade'

const $q = useQuasar()
const identidadeStore = useIdentidadeStore()
const loading = ref(false)
const obras = ref([])
const filtroTexto = ref('')
const filtroStatus = ref('todos')

const statusOptions = [
  { label: 'Todos os Status', value: 'todos' },
  { label: 'Ativas', value: 'ativa' },
  { label: 'Paralisadas', value: 'paralisada' },
  { label: 'Concluídas', value: 'concluida' },
  { label: 'Canceladas', value: 'cancelada' },
]

const columns = [
  { name: 'id_obra', label: 'ID', field: 'id_obra', align: 'left', sortable: true },
  { name: 'nome', label: 'Obra / Objeto', field: 'nome', align: 'left', sortable: true },
  { name: 'empresa', label: 'Empresa Contratada', align: 'left', sortable: true },
  { name: 'valor_contrato', label: 'Valor Contrato', field: 'valor_contrato', align: 'right', sortable: true },
  { name: 'status', label: 'Status', field: 'status', align: 'center', sortable: true },
  { name: 'acoes', label: 'Ações', align: 'center' },
]

const obrasFiltradas = computed(() => {
  return obras.value.filter(o => {
    // Filtro por status
    if (filtroStatus.value !== 'todos' && o.status !== filtroStatus.value) {
      return false
    }
    // Filtro por texto
    if (!filtroTexto.value) return true
    const q = filtroTexto.value.toLowerCase()
    return (
      (o.id_obra && o.id_obra.toLowerCase().includes(q)) ||
      (o.nome && o.nome.toLowerCase().includes(q)) ||
      (o.numero_contrato && o.numero_contrato.toLowerCase().includes(q)) ||
      (o.objeto_contratado && o.objeto_contratado.toLowerCase().includes(q)) ||
      (o.empresa_nome && o.empresa_nome.toLowerCase().includes(q))
    )
  })
})

async function carregarObras() {
  loading.value = true
  try {
    const res = await apiService.getObras()
    obras.value = res.data.results || res.data
  } catch (err) {
    $q.notify({
      type: 'negative',
      message: 'Erro ao carregar lista de obras.',
    })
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

function formatCnpj(cnpj) {
  if (!cnpj || cnpj.length !== 14) return cnpj || ''
  return cnpj.replace(/^(\d{2})(\d{3})(\d{3})(\d{4})(\d{2})$/, '$1.$2.$3/$4-$5')
}

function confirmarExclusao(obra) {
  $q.dialog({
    title: 'Excluir Obra',
    message: `Tem certeza que deseja excluir a obra ${obra.id_obra} (${obra.nome || obra.objeto_contratado})?`,
    cancel: { label: 'Cancelar', flat: true },
    ok: { label: 'Excluir', color: 'negative' },
    persistent: true,
  }).onOk(async () => {
    try {
      await apiService.deleteObra(obra.id)
      $q.notify({ type: 'positive', message: 'Obra excluída com sucesso.' })
      carregarObras()
    } catch (e) {
      $q.notify({
        type: 'negative',
        message: e.response?.data?.detail || 'Erro ao excluir obra. Verifique se há registros vinculados.',
      })
    }
  })
}

onMounted(() => {
  carregarObras()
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
