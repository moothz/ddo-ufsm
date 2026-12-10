<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <div class="row justify-between items-center q-mb-lg">
      <div>
        <h1 class="text-h5 text-weight-bold text-primary q-ma-none">Dashboard Geral — {{ identidadeStore.orgao_sigla || 'Administração' }}</h1>
        <div class="text-caption text-grey-7">Visão geral e monitoramento de todas as obras{{ identidadeStore.instituicao_sigla ? ` (${identidadeStore.instituicao_sigla})` : '' }}</div>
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

    <!-- Seção de Alertas -->
    <div v-if="(dados.lista_obras_alerta_diario?.length > 0) || (dados.obras_medicoes_pendentes?.length > 0)" class="row q-col-gutter-md q-mb-lg">
      <!-- Alerta de Diários Atrasados -->
      <div v-if="dados.lista_obras_alerta_diario?.length > 0" class="col-12 col-md-6">
        <q-card class="card-rounded shadow-1 bg-amber-1 border-warning">
          <q-card-section class="q-pb-none">
            <div class="row items-center q-gutter-sm">
              <q-icon name="warning" color="warning" size="sm" />
              <div class="text-subtitle1 text-weight-bold text-dark">
                Obras com Alerta de Diário ({{ dados.lista_obras_alerta_diario.length }})
              </div>
            </div>
            <div class="text-caption text-grey-8">
              Obras ativas sem novos diários além do limite tolerado
            </div>
          </q-card-section>
          <q-card-section>
            <q-list separator dense>
              <q-item v-for="item in dados.lista_obras_alerta_diario" :key="item.id" class="q-px-none">
                <q-item-section>
                  <q-item-label class="text-weight-bold">{{ item.id_obra }} — {{ item.nome }}</q-item-label>
                  <q-item-label caption class="text-negative text-weight-bold">
                    {{ item.dias_sem_diario }} dias sem publicação (limiar: {{ item.limiar_alerta_dias }}d)
                  </q-item-label>
                </q-item-section>
                <q-item-section side>
                  <q-btn flat dense size="sm" color="primary" label="Ver Obra" :to="`/admin/obras/${item.id}`" no-caps />
                </q-item-section>
              </q-item>
            </q-list>
          </q-card-section>
        </q-card>
      </div>

      <!-- Medições Aguardando Aprovação -->
      <div v-if="dados.obras_medicoes_pendentes?.length > 0" class="col-12 col-md-6">
        <q-card class="card-rounded shadow-1 bg-blue-1 border-secondary">
          <q-card-section class="q-pb-none">
            <div class="row items-center q-gutter-sm">
              <q-icon name="pending_actions" color="secondary" size="sm" />
              <div class="text-subtitle1 text-weight-bold text-dark">
                Medições Aguardando Parecer ({{ dados.medicoes_pendentes }})
              </div>
            </div>
            <div class="text-caption text-grey-8">
              Obras com medições submetidas pelas empresas
            </div>
          </q-card-section>
          <q-card-section>
            <q-list separator dense>
              <q-item v-for="item in dados.obras_medicoes_pendentes" :key="item.id" class="q-px-none">
                <q-item-section>
                  <q-item-label class="text-weight-bold">{{ item.id_obra }} — {{ item.nome }}</q-item-label>
                  <q-item-label caption class="text-secondary text-weight-bold">
                    {{ item.qtd_pendentes }} medição(ões) pendente(s)
                  </q-item-label>
                </q-item-section>
                <q-item-section side>
                  <q-btn flat dense size="sm" color="secondary" label="Ver Medições" :to="`/admin/obras/${item.id}/medicoes`" no-caps />
                </q-item-section>
              </q-item>
            </q-list>
          </q-card-section>
        </q-card>
      </div>
    </div>

    <!-- Tabela Geral de Obras com Progresso -->
    <q-card class="card-rounded shadow-1">
      <q-card-section class="row justify-between items-center">
        <div>
          <div class="text-subtitle1 text-weight-bold text-primary">Monitoramento Geral de Obras</div>
          <div class="text-caption text-grey-6">Acompanhamento consolidado com percentual físico-financeiro executado</div>
        </div>
        <div class="row q-gutter-sm">
          <q-input
            v-model="filtroBusca"
            dense
            outlined
            placeholder="Buscar obra..."
            class="bg-white"
          >
            <template v-slot:append>
              <q-icon name="search" />
            </template>
          </q-input>
          <q-btn color="primary" icon="add" label="Nova Obra" to="/admin/obras/nova" no-caps />
        </div>
      </q-card-section>

      <q-separator />

      <q-table
        :rows="obrasFiltradas"
        :columns="columns"
        row-key="id"
        :loading="loading"
        no-data-label="Nenhuma obra encontrada."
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
            <div class="text-caption text-grey-7 ellipsis" style="max-width: 280px;">
              {{ props.row.objeto_contratado }}
            </div>
          </q-td>
        </template>

        <template v-slot:body-cell-percentual_executado="props">
          <q-td :props="props" style="min-width: 180px;">
            <div class="row items-center justify-between text-caption q-mb-xs">
              <span class="text-weight-bold text-primary">{{ props.row.percentual_executado }}%</span>
              <span class="text-grey-7">{{ formatMoeda(props.row.valor_executado) }}</span>
            </div>
            <q-linear-progress
              :value="props.row.percentual_executado / 100"
              color="primary"
              track-color="grey-3"
              rounded
              size="8px"
            />
          </q-td>
        </template>

        <template v-slot:body-cell-valor_contrato="props">
          <q-td :props="props">
            {{ formatMoeda(props.row.valor_contrato_atualizado ?? props.row.valor_contrato) }}
          </q-td>
        </template>

        <template v-slot:body-cell-status="props">
          <q-td :props="props" class="text-center">
            <q-chip :color="getStatusColor(props.row.status)" text-color="white" dense size="sm" class="text-weight-bold">
              {{ getStatusLabel(props.row.status) }}
            </q-chip>
            <div v-if="props.row.tem_alerta_diario" class="text-caption text-negative text-weight-bold" style="font-size: 10px;">
              {{ props.row.dias_sem_diario }}d s/ diário
            </div>
          </q-td>
        </template>

        <template v-slot:body-cell-acoes="props">
          <q-td :props="props" class="text-center">
            <div class="row items-center justify-center q-gutter-xs">
              <q-btn flat round dense color="primary" icon="dashboard" :to="`/admin/obras/${props.row.id}/dashboard`">
                <q-tooltip>Dashboard da Obra</q-tooltip>
              </q-btn>
              <q-btn flat round dense color="secondary" icon="visibility" :to="`/admin/obras/${props.row.id}`">
                <q-tooltip>Ver Detalhes</q-tooltip>
              </q-btn>
            </div>
          </q-td>
        </template>
      </q-table>
    </q-card>
  </q-page>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import apiService from 'src/services/api'
import { useQuasar } from 'quasar'
import { useIdentidadeStore } from 'src/stores/identidade'

const $q = useQuasar()
const identidadeStore = useIdentidadeStore()
const loading = ref(false)
const filtroBusca = ref('')

const dados = reactive({
  total_obras: 0,
  ativas: 0,
  paralisadas: 0,
  concluidas: 0,
  canceladas: 0,
  medicoes_pendentes: 0,
  obras_medicoes_pendentes: [],
  obras_alerta_diario: 0,
  lista_obras_alerta_diario: [],
  obras_resumo: [],
  obras_recentes: [],
})

const columns = [
  { name: 'id_obra', label: 'ID', field: 'id_obra', align: 'left', sortable: true },
  { name: 'nome', label: 'Obra / Objeto', field: 'nome', align: 'left', sortable: true },
  { name: 'empresa_nome', label: 'Empresa Contratada', field: 'empresa_nome', align: 'left' },
  { name: 'percentual_executado', label: 'Execução Físico-Financeira', field: 'percentual_executado', align: 'left', sortable: true },
  { name: 'valor_contrato', label: 'Valor Total', field: 'valor_contrato', align: 'right', sortable: true },
  { name: 'status', label: 'Status', field: 'status', align: 'center' },
  { name: 'acoes', label: 'Ações', align: 'center' },
]

const obrasFiltradas = computed(() => {
  const lista = dados.obras_resumo?.length ? dados.obras_resumo : dados.obras_recentes
  if (!filtroBusca.value.trim()) return lista

  const termo = filtroBusca.value.toLowerCase().trim()
  return lista.filter((o) => {
    return (
      (o.id_obra && o.id_obra.toLowerCase().includes(termo)) ||
      (o.nome && o.nome.toLowerCase().includes(termo)) ||
      (o.objeto_contratado && o.objeto_contratado.toLowerCase().includes(termo)) ||
      (o.empresa_nome && o.empresa_nome.toLowerCase().includes(termo))
    )
  })
})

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
.card-rounded {
  border-radius: 6px;
}
.border-warning {
  border-left: 4px solid #ffc107;
}
.border-secondary {
  border-left: 4px solid #007abb;
}
</style>
