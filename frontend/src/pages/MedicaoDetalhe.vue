<template>
  <q-page class="q-pa-md q-pa-md-lg" v-if="medicao">
    <!-- Header e Ações -->
    <div class="row items-center justify-between q-mb-lg">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round icon="arrow_back" color="primary" @click="voltar" />
        <div>
          <div class="row items-center q-gutter-sm">
            <h1 class="text-h5 text-weight-bold text-primary q-ma-none">
              Medição #{{ medicao.numero }}
            </h1>
            <q-chip
              :color="getStatusColor(medicao.status)"
              text-color="white"
              dense
              class="text-weight-bold"
            >
              {{ medicao.status_display || medicao.status }}
            </q-chip>
          </div>
          <div class="text-caption text-grey-7">
            Obra: [{{ medicao.obra_id_formatado }}] {{ medicao.obra_nome }} | Lançada em {{ formatData(medicao.data_criacao) }}
          </div>
        </div>
      </div>

      <!-- Botões de Ação por Perfil e Status -->
      <div class="row items-center q-gutter-sm">
        <!-- Ações do Engenheiro / PROINFRA -->
        <template v-if="podeAprovarRetornar">
          <q-btn
            v-if="medicao.status === 'submetida'"
            color="accent"
            icon="check_circle"
            label="Aprovar Medição"
            unelevated
            no-caps
            :loading="processando"
            @click="confirmarAprovacao"
          />
          <q-btn
            v-if="medicao.status === 'submetida'"
            color="negative"
            icon="assignment_return"
            label="Retornar Medição"
            unelevated
            no-caps
            @click="abrirModalRetorno"
          />
          <q-btn
            v-if="medicao.status === 'aprovada'"
            outline
            color="warning"
            icon="lock_open"
            label="Reabrir Medição"
            no-caps
            :loading="processando"
            @click="confirmarReabertura"
          />
        </template>

        <!-- Ações da Empresa -->
        <template v-if="authStore.isEmpresa && ['rascunho', 'retornada'].includes(medicao.status)">
          <q-btn
            color="primary"
            icon="send"
            label="Submeter para Aprovação"
            unelevated
            no-caps
            :loading="processando"
            @click="submeterMedicao"
          />
          <q-btn
            outline
            color="secondary"
            icon="edit"
            label="Editar Medição"
            no-caps
            :to="`/empresa/obras/${obraId}/medicoes/${medicao.id}/editar`"
          />
        </template>
      </div>
    </div>

    <!-- Banner de Justificativa de Retorno -->
    <q-banner
      v-if="medicao.status === 'retornada' && medicao.justificativa_retorno"
      class="bg-negative text-white card-rounded q-mb-lg shadow-1"
      rounded
    >
      <template v-slot:avatar>
        <q-icon name="report_problem" color="white" size="32px" />
      </template>
      <div class="text-weight-bold text-subtitle1">Justificativa da Devolução pelo Engenheiro Fiscal:</div>
      <div class="text-body2 q-mt-xs">{{ medicao.justificativa_retorno }}</div>
    </q-banner>

    <!-- KPIs Rápidos -->
    <div class="row q-col-gutter-md q-mb-lg">
      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 bg-primary text-white">
          <q-card-section>
            <div class="text-caption text-blue-2">Valor Desta Medição</div>
            <div class="text-h6 text-weight-bold">{{ formatMoeda(medicao.valor_total) }}</div>
          </q-card-section>
        </q-card>
      </div>

      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 bg-secondary text-white">
          <q-card-section>
            <div class="text-caption text-blue-1">Total de Itens Medidos</div>
            <div class="text-h6 text-weight-bold">{{ medicao.itens ? medicao.itens.length : 0 }} itens</div>
          </q-card-section>
        </q-card>
      </div>

      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 bg-grey-9 text-white">
          <q-card-section>
            <div class="text-caption text-grey-4">Empresa Contratada</div>
            <div class="text-subtitle1 text-weight-bold ellipsis">{{ medicao.empresa_nome }}</div>
          </q-card-section>
        </q-card>
      </div>

      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 bg-accent text-white">
          <q-card-section>
            <div class="text-caption text-green-1">Aprovação Técnica</div>
            <div class="text-subtitle1 text-weight-bold" v-if="medicao.data_aprovacao">
              {{ formatData(medicao.data_aprovacao) }}
            </div>
            <div class="text-subtitle1 text-weight-bold" v-else>Pendente</div>
          </q-card-section>
        </q-card>
      </div>
    </div>

    <!-- Tabela de Itens Medidos -->
    <q-card class="card-rounded shadow-1 q-mb-lg">
      <q-card-section>
        <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
          <q-icon name="format_list_numbered" size="22px" />
          <span>Itens e Quantidades Medidas</span>
        </div>
      </q-card-section>
      <q-separator />

      <q-card-section class="q-pa-none">
        <q-table
          :rows="medicao.itens || []"
          :columns="colunasItens"
          row-key="id"
          flat
          hide-pagination
          :pagination="{ rowsPerPage: 0 }"
        >
          <template v-slot:body-cell-valor_unitario_aplicado="props">
            <q-td :props="props" class="text-right">
              {{ formatMoeda(props.row.valor_unitario_aplicado) }}
            </q-td>
          </template>

          <template v-slot:body-cell-valor_total="props">
            <q-td :props="props" class="text-right text-weight-bold text-primary">
              {{ formatMoeda(props.row.valor_total) }}
            </q-td>
          </template>
        </q-table>
      </q-card-section>
    </q-card>

    <!-- Documentos e Anexos -->
    <q-card class="card-rounded shadow-1">
      <q-card-section class="row items-center justify-between">
        <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
          <q-icon name="attach_file" size="22px" />
          <span>Documentos e Comprovantes Anexos</span>
        </div>
        <div class="text-caption text-grey-7">
          {{ medicao.documentos ? medicao.documentos.length : 0 }} documento(s)
        </div>
      </q-card-section>
      <q-separator />
      <q-card-section>
        <div v-if="medicao.documentos && medicao.documentos.length > 0" class="row q-col-gutter-md">
          <div
            v-for="doc in medicao.documentos"
            :key="doc.id"
            class="col-12 col-sm-6 col-md-4"
          >
            <q-card class="card-rounded shadow-1 bg-grey-1">
              <q-card-section class="row items-center q-gutter-sm">
                <q-icon name="description" size="32px" color="primary" />
                <div class="col ellipsis">
                  <div class="text-weight-bold text-body2 ellipsis">{{ doc.descricao || 'Documento de Medição' }}</div>
                  <div class="text-caption text-grey-6">{{ formatData(doc.criado_em) }}</div>
                </div>
              </q-card-section>
              <q-separator />
              <q-card-actions align="right">
                <q-btn
                  flat
                  dense
                  color="primary"
                  icon="download"
                  label="Baixar"
                  no-caps
                  type="a"
                  :href="doc.arquivo_url || doc.arquivo"
                  target="_blank"
                />
              </q-card-actions>
            </q-card>
          </div>
        </div>
        <div v-else class="text-grey-6 text-center q-py-md">
          Nenhum documento ou nota fiscal anexada a esta medição.
        </div>
      </q-card-section>
    </q-card>

    <!-- Modal de Justificativa para Devolução / Retorno -->
    <q-dialog v-model="modalRetornoAberto">
      <q-card style="min-width: 400px; max-width: 550px;" class="card-rounded">
        <q-card-section class="row items-center justify-between">
          <div class="text-subtitle1 text-weight-bold text-negative">Retornar Medição para a Empresa</div>
          <q-btn flat round dense icon="close" v-close-popup />
        </q-card-section>
        <q-separator />
        <q-card-section class="q-gutter-md">
          <div class="text-body2 text-grey-8">
            Informe detalhadamente os motivos da devolução e as correções que a empresa executora deverá realizar:
          </div>
          <q-input
            v-model="justificativaRetornoTexto"
            type="textarea"
            rows="4"
            outlined
            placeholder="Justificativa técnica obrigatória..."
            :rules="[val => (val && val.trim().length > 5) || 'A justificativa é obrigatória']"
          />
        </q-card-section>
        <q-card-actions align="right" class="q-pa-md">
          <q-btn flat label="Cancelar" v-close-popup no-caps />
          <q-btn
            color="negative"
            label="Confirmar Devolução"
            unelevated
            no-caps
            :loading="processando"
            :disable="!justificativaRetornoTexto.trim()"
            @click="confirmarRetorno"
          />
        </q-card-actions>
      </q-card>
    </q-dialog>
  </q-page>

  <q-page v-else class="flex flex-center">
    <q-spinner-dots size="48px" color="primary" />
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
const medicaoId = computed(() => route.params.medicaoId)
const medicao = ref(null)
const processando = ref(false)

const modalRetornoAberto = ref(false)
const justificativaRetornoTexto = ref('')

const podeAprovarRetornar = computed(() => {
  return authStore.isEngenheiro || authStore.isProinfra
})

const colunasItens = [
  { name: 'codigo_item', label: 'Código', field: 'codigo_item', align: 'left', sortable: true },
  { name: 'descricao_item', label: 'Descrição do Serviço', field: 'descricao_item', align: 'left' },
  { name: 'unidade_item', label: 'Un.', field: 'unidade_item', align: 'center' },
  { name: 'quantidade_contratada', label: 'Qtd Contratada', field: 'quantidade_contratada', align: 'right' },
  { name: 'quantidade', label: 'Qtd Medida', field: 'quantidade', align: 'right', sortable: true },
  { name: 'valor_unitario_aplicado', label: 'V. Unitário (R$)', field: 'valor_unitario_aplicado', align: 'right' },
  { name: 'valor_total', label: 'Total Medido (R$)', field: 'valor_total', align: 'right' },
]

async function carregarMedicao() {
  try {
    const res = await apiService.getMedicao(medicaoId.value)
    medicao.value = res.data
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar dados da medição.' })
  }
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

async function submeterMedicao() {
  processando.value = true
  try {
    const res = await apiService.submeterMedicao(medicao.value.id)
    $q.notify({ type: 'positive', message: res.data?.mensagem || 'Medição submetida com sucesso!' })
    await carregarMedicao()
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao submeter medição.' })
  } finally {
    processando.value = false
  }
}

function confirmarAprovacao() {
  $q.dialog({
    title: 'Aprovar Medição',
    message: `Confirma a aprovação técnica da Medição #${medicao.value.numero} no valor total de ${formatMoeda(medicao.value.valor_total)}? Esta ação tornará a medição imutável.`,
    cancel: { label: 'Cancelar', flat: true },
    ok: { label: 'Aprovar', color: 'accent' },
    persistent: true,
  }).onOk(async () => {
    processando.value = true
    try {
      const res = await apiService.aprovarMedicao(medicao.value.id)
      $q.notify({ type: 'positive', message: res.data?.mensagem || 'Medição aprovada com sucesso!' })
      await carregarMedicao()
    } catch (e) {
      $q.notify({ type: 'negative', message: 'Erro ao aprovar medição.' })
    } finally {
      processando.value = false
    }
  })
}

function abrirModalRetorno() {
  justificativaRetornoTexto.value = ''
  modalRetornoAberto.value = true
}

async function confirmarRetorno() {
  if (!justificativaRetornoTexto.value.trim()) return
  processando.value = true
  try {
    const res = await apiService.retornarMedicao(medicao.value.id, justificativaRetornoTexto.value.trim())
    $q.notify({ type: 'positive', message: res.data?.mensagem || 'Medição retornada com sucesso.' })
    modalRetornoAberto.value = false
    await carregarMedicao()
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao retornar medição.' })
  } finally {
    processando.value = false
  }
}

function confirmarReabertura() {
  $q.dialog({
    title: 'Reabrir Medição Aprovada',
    message: `Deseja reabrir a Medição #${medicao.value.numero}? O status voltará para "Submetida" para nova análise técnica.`,
    cancel: { label: 'Cancelar', flat: true },
    ok: { label: 'Reabrir', color: 'warning' },
    persistent: true,
  }).onOk(async () => {
    processando.value = true
    try {
      const res = await apiService.reabrirMedicao(medicao.value.id)
      $q.notify({ type: 'positive', message: res.data?.mensagem || 'Medição reaberta com sucesso!' })
      await carregarMedicao()
    } catch (e) {
      $q.notify({ type: 'negative', message: 'Erro ao reabrir medição.' })
    } finally {
      processando.value = false
    }
  })
}

function voltar() {
  router.back()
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

onMounted(() => {
  carregarMedicao()
})
</script>
