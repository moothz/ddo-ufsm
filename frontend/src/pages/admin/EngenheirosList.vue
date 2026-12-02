<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <div class="row justify-between items-center q-mb-lg">
      <div>
        <h1 class="text-h5 text-weight-bold text-primary q-ma-none">Fiscais</h1>
        <div class="text-caption text-grey-7">Gestão de profissionais fiscais ({{ identidadeStore.orgao_sigla || 'Administração' }})</div>
      </div>
      <q-btn
        color="primary"
        icon="add"
        label="+ Novo profissional"
        unelevated
        no-caps
        to="/admin/engenheiros/novo"
      />
    </div>

    <!-- Filtros e Busca -->
    <q-card class="card-rounded shadow-1 q-mb-md">
      <q-card-section class="q-py-sm">
        <div class="row q-col-gutter-md items-center">
          <div class="col-12 col-md-6">
            <q-input
              v-model="filtroTexto"
              dense
              outlined
              placeholder="Buscar por nome, cargo, matrícula ou e-mail..."
              clearable
            >
              <template v-slot:prepend><q-icon name="search" /></template>
            </q-input>
          </div>
          <div class="col-12 col-md-6 text-right">
            <q-btn flat icon="refresh" label="Atualizar" color="primary" no-caps @click="carregarEngenheiros" :loading="loading" />
          </div>
        </div>
      </q-card-section>
    </q-card>

    <!-- Tabela de Engenheiros -->
    <q-card class="card-rounded shadow-1">
      <q-table
        :rows="engenheirosFiltrados"
        :columns="columns"
        row-key="id"
        :loading="loading"
        no-data-label="Nenhum fiscal encontrado."
        :pagination="pagination"
        :rows-per-page-options="[20, 50, 100, 0]"
        class="no-shadow"
      >
        <!-- Status Ativo -->
        <template v-slot:body-cell-ativo="props">
          <q-td :props="props" class="text-center">
            <q-btn
              flat
              dense
              no-caps
              :color="props.row.ativo ? 'positive' : 'negative'"
              :label="props.row.ativo ? 'Ativo' : 'Inativo'"
              :icon="props.row.ativo ? 'check_circle' : 'block'"
              @click="toggleAtivo(props.row)"
            >
              <q-tooltip>Clique para {{ props.row.ativo ? 'desativar' : 'ativar' }}</q-tooltip>
            </q-btn>
          </q-td>
        </template>

        <!-- Ações -->
        <template v-slot:body-cell-acoes="props">
          <q-td :props="props" class="text-center q-gutter-xs">
            <q-btn
              v-if="exibirAcesso"
              flat
              round
              dense
              color="indigo"
              icon="login"
              :loading="acessandoId === props.row.id"
              @click="acessarComoEngenheiro(props.row)"
            >
              <q-tooltip>Acessar painel como este fiscal</q-tooltip>
            </q-btn>
            <q-btn
              flat
              round
              dense
              color="secondary"
              icon="edit"
              :to="`/admin/engenheiros/${props.row.id}/editar`"
            >
              <q-tooltip>Editar Engenheiro</q-tooltip>
            </q-btn>
            <q-btn
              flat
              round
              dense
              color="negative"
              icon="delete"
              @click="confirmarExclusao(props.row)"
            >
              <q-tooltip>Excluir Engenheiro</q-tooltip>
            </q-btn>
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
import { useIdentidadeStore } from 'src/stores/identidade'
import apiService from 'src/services/api'
import { useQuasar } from 'quasar'

const $q = useQuasar()
const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const identidadeStore = useIdentidadeStore()

const loading = ref(false)
const acessandoId = ref(null)
const engenheiros = ref([])
const filtroTexto = ref('')
const pagination = ref({ rowsPerPage: 20 })

// Exibe botão de acesso se o param 'acesso' estiver presente na URL (ex: ?acesso ou ?acesso=1 ou ?acesso=true)
const exibirAcesso = computed(() => {
  return route.query.acesso !== undefined
})

const columns = [
  { name: 'nome', label: 'Nome Completo', field: 'nome', align: 'left', sortable: true },
  { name: 'cargo', label: 'Cargo / Função', field: row => row.cargo || '-', align: 'left', sortable: true },
  { name: 'siape', label: 'Matrícula', field: 'siape', align: 'left', sortable: true },
  { name: 'email', label: 'E-mail', field: 'email', align: 'left', sortable: true },
  { name: 'ativo', label: 'Status', field: 'ativo', align: 'center', sortable: true },
  { name: 'acoes', label: 'Ações', align: 'center' },
]

const engenheirosFiltrados = computed(() => {
  if (!filtroTexto.value) return engenheiros.value
  const q = filtroTexto.value.toLowerCase()
  return engenheiros.value.filter(e =>
    (e.nome && e.nome.toLowerCase().includes(q)) ||
    (e.cargo && e.cargo.toLowerCase().includes(q)) ||
    (e.siape && e.siape.toLowerCase().includes(q)) ||
    (e.email && e.email.toLowerCase().includes(q))
  )
})

async function carregarEngenheiros() {
  loading.value = true
  try {
    const res = await apiService.getEngenheiros({ page_size: 500, todos: 'true' })
    engenheiros.value = res.data.results || res.data
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar lista de fiscais.' })
  } finally {
    loading.value = false
  }
}

async function toggleAtivo(eng) {
  try {
    const res = await apiService.toggleAtivoEngenheiro(eng.id)
    eng.ativo = res.data.ativo
    $q.notify({
      type: 'positive',
      message: res.data.mensagem || `Fiscal ${eng.ativo ? 'ativado' : 'desativado'} com sucesso.`,
    })
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao alterar status do fiscal.' })
  }
}

function confirmarExclusao(eng) {
  $q.dialog({
    title: 'Excluir Fiscal',
    message: `Tem certeza que deseja excluir o cadastro do profissional ${eng.nome} (Matrícula: ${eng.siape})?`,
    cancel: { label: 'Cancelar', flat: true },
    ok: { label: 'Excluir', color: 'negative' },
    persistent: true,
  }).onOk(async () => {
    try {
      await apiService.deleteEngenheiro(eng.id)
      $q.notify({ type: 'positive', message: 'Fiscal excluído com sucesso.' })
      carregarEngenheiros()
    } catch (e) {
      $q.notify({
        type: 'negative',
        message: e.response?.data?.detail || 'Erro ao excluir fiscal.',
      })
    }
  })
}

async function acessarComoEngenheiro(eng) {
  acessandoId.value = eng.id
  try {
    const res = await apiService.impersonateEngenheiro(eng.id)
    authStore.setImpersonation(res.data)
    $q.notify({
      type: 'positive',
      message: `Acesso realizado como ${eng.nome} (Matrícula: ${eng.siape}). Redirecionando...`,
    })
    router.push('/engenheiro/obras')
  } catch (e) {
    $q.notify({
      type: 'negative',
      message: e.response?.data?.detail || 'Erro ao assumir acesso do fiscal.',
    })
  } finally {
    acessandoId.value = null
  }
}

onMounted(() => {
  carregarEngenheiros()
})
</script>
