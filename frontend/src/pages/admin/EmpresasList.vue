<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <div class="row justify-between items-center q-mb-lg">
      <div>
        <h1 class="text-h5 text-weight-bold text-primary q-ma-none">Empresas Contratadas</h1>
        <div class="text-caption text-grey-7">Gestão de construtoras e empresas executoras de obras</div>
      </div>
      <q-btn
        color="primary"
        icon="add"
        label="Nova Empresa"
        unelevated
        no-caps
        to="/admin/empresas/nova"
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
              placeholder="Buscar por razão social, nome fantasia, CNPJ ou e-mail..."
              clearable
            >
              <template v-slot:prepend><q-icon name="search" /></template>
            </q-input>
          </div>
          <div class="col-12 col-md-6 text-right">
            <q-btn flat icon="refresh" label="Atualizar" color="primary" no-caps @click="carregarEmpresas" :loading="loading" />
          </div>
        </div>
      </q-card-section>
    </q-card>

    <!-- Tabela de Empresas -->
    <q-card class="card-rounded shadow-1">
      <q-table
        :rows="empresasFiltradas"
        :columns="columns"
        row-key="id"
        :loading="loading"
        no-data-label="Nenhuma empresa encontrada."
        :pagination="{ rowsPerPage: 15 }"
        class="no-shadow"
      >
        <!-- Coluna CNPJ -->
        <template v-slot:body-cell-cnpj="props">
          <q-td :props="props">
            <span class="text-weight-bold">{{ formatCnpj(props.row.cnpj) }}</span>
          </q-td>
        </template>

        <!-- Coluna Email -->
        <template v-slot:body-cell-email="props">
          <q-td :props="props">
            <div>{{ props.row.email || '-' }}</div>
            <div v-if="props.row.emails_adicionais?.length" class="text-caption text-primary">
              +{{ props.row.emails_adicionais.length }} e-mail(s) adicional(is)
              <q-tooltip>{{ props.row.emails_adicionais.join(', ') }}</q-tooltip>
            </div>
          </q-td>
        </template>

        <!-- Status Ativo -->
        <template v-slot:body-cell-ativo="props">
          <q-td :props="props" class="text-center">
            <q-btn
              flat
              dense
              no-caps
              :color="props.row.ativo ? 'positive' : 'negative'"
              :label="props.row.ativo ? 'Ativa' : 'Inativa'"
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
              @click="acessarComoEmpresa(props.row)"
            >
              <q-tooltip>Acessar painel como esta empresa</q-tooltip>
            </q-btn>
            <q-btn
              flat
              round
              dense
              color="secondary"
              icon="edit"
              :to="`/admin/empresas/${props.row.id}/editar`"
            >
              <q-tooltip>Editar Empresa</q-tooltip>
            </q-btn>
            <q-btn
              flat
              round
              dense
              color="negative"
              icon="delete"
              @click="confirmarExclusao(props.row)"
            >
              <q-tooltip>Excluir Empresa</q-tooltip>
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
import apiService from 'src/services/api'
import { useQuasar } from 'quasar'

const $q = useQuasar()
const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

const loading = ref(false)
const acessandoId = ref(null)
const empresas = ref([])
const filtroTexto = ref('')

// Exibe botão de acesso se o param 'acesso' estiver presente na URL
const exibirAcesso = computed(() => {
  return route.query.acesso !== undefined
})

const columns = [
  { name: 'razao_social', label: 'Razão Social / Nome', field: row => row.razao_social || row.nome, align: 'left', sortable: true },
  { name: 'cnpj', label: 'CNPJ (Login)', field: 'cnpj', align: 'left', sortable: true },
  { name: 'email', label: 'E-mail', field: 'email', align: 'left', sortable: true },
  { name: 'ativo', label: 'Status', field: 'ativo', align: 'center', sortable: true },
  { name: 'acoes', label: 'Ações', align: 'center' },
]

const empresasFiltradas = computed(() => {
  if (!filtroTexto.value) return empresas.value
  const q = filtroTexto.value.toLowerCase().trim()
  const qClean = q.replace(/\D/g, '')
  return empresas.value.filter(e =>
    (e.nome && e.nome.toLowerCase().includes(q)) ||
    (e.razao_social && e.razao_social.toLowerCase().includes(q)) ||
    (e.cnpj && (e.cnpj.includes(q) || (qClean && e.cnpj.includes(qClean)))) ||
    (e.email && e.email.toLowerCase().includes(q))
  )
})

async function carregarEmpresas() {
  loading.value = true
  try {
    const res = await apiService.getEmpresas({ page_size: 500 })
    empresas.value = res.data.results || res.data
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar lista de empresas.' })
  } finally {
    loading.value = false
  }
}

function formatCnpj(cnpj) {
  if (!cnpj || cnpj.length !== 14) return cnpj || ''
  return cnpj.replace(/^(\d{2})(\d{3})(\d{3})(\d{4})(\d{2})$/, '$1.$2.$3/$4-$5')
}

async function toggleAtivo(emp) {
  try {
    const res = await apiService.toggleAtivoEmpresa(emp.id)
    emp.ativo = res.data.ativo
    $q.notify({
      type: 'positive',
      message: res.data.mensagem || `Empresa ${emp.ativo ? 'ativada' : 'desativada'} com sucesso.`,
    })
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao alterar status da empresa.' })
  }
}

function confirmarExclusao(emp) {
  $q.dialog({
    title: 'Excluir Empresa',
    message: `Tem certeza que deseja excluir o cadastro da empresa ${emp.razao_social || emp.nome} (CNPJ: ${formatCnpj(emp.cnpj)})?`,
    cancel: { label: 'Cancelar', flat: true },
    ok: { label: 'Excluir', color: 'negative' },
    persistent: true,
  }).onOk(async () => {
    try {
      await apiService.deleteEmpresa(emp.id)
      $q.notify({ type: 'positive', message: 'Empresa excluída com sucesso.' })
      carregarEmpresas()
    } catch (e) {
      $q.notify({
        type: 'negative',
        message: e.response?.data?.detail || 'Erro ao excluir empresa. Verifique se há obras vinculadas.',
      })
    }
  })
}

async function acessarComoEmpresa(emp) {
  acessandoId.value = emp.id
  try {
    const res = await apiService.impersonateEmpresa(emp.id)
    authStore.setImpersonation(res.data)
    $q.notify({
      type: 'positive',
      message: `Acesso realizado como ${emp.razao_social || emp.nome}. Redirecionando...`,
    })
    router.push('/empresa/obras')
  } catch (e) {
    $q.notify({
      type: 'negative',
      message: e.response?.data?.detail || 'Erro ao assumir acesso da empresa.',
    })
  } finally {
    acessandoId.value = null
  }
}

onMounted(() => {
  carregarEmpresas()
})
</script>
