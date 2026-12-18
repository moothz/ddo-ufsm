<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <!-- Barra Superior de Seleção Múltipla de Medições -->
    <q-card class="card-rounded shadow-1 q-mb-lg">
      <q-card-section class="q-py-sm q-px-md">
        <div class="row items-center justify-between q-col-gutter-sm q-mb-xs">
          <div class="row items-center q-gutter-xs">
            <q-btn flat round dense icon="arrow_back" color="primary" @click="voltar">
              <q-tooltip>Voltar para lista de medições</q-tooltip>
            </q-btn>
            <q-icon name="receipt_long" color="primary" size="20px" />
            <span class="text-subtitle2 text-weight-bold text-primary">
              Medições da Obra
            </span>
            <q-badge
              v-if="selectedIdsOrdenados.length > 1"
              color="secondary"
              class="text-weight-bold q-ml-xs"
            >
              {{ selectedIdsOrdenados.length }} selecionadas em sequência
            </q-badge>
            <span v-else class="text-caption text-grey-7 q-ml-xs gt-xs">
              — Clique em outras medições para exibir juntas em sequência
            </span>
          </div>

          <div class="row items-center q-gutter-xs" v-if="medicoesObraOrdenadas.length > 1">
            <q-btn
              v-if="selectedMedicaoIds.length < medicoesObraOrdenadas.length"
              flat
              dense
              size="sm"
              color="primary"
              icon="done_all"
              label="Selecionar Todas"
              no-caps
              @click="selecionarTodas"
            />
            <q-btn
              v-if="selectedMedicaoIds.length > 1"
              flat
              dense
              size="sm"
              color="grey-7"
              icon="filter_1"
              label="Apenas Atual"
              no-caps
              @click="manterApenasAtual"
            />
            <q-btn
              v-if="selectedMedicaoIds.length > 1"
              color="secondary"
              dense
              size="sm"
              icon="picture_as_pdf"
              :label="`Exportar PDF (${selectedMedicaoIds.length})`"
              unelevated
              no-caps
              class="q-px-sm"
              :loading="exportandoMultiPdf"
              @click="exportarSelecionadasPdf"
            />
          </div>
        </div>

        <div v-if="loadingLista && medicoesObraOrdenadas.length === 0" class="row items-center q-gutter-xs q-py-xs">
          <q-spinner-dots size="20px" color="primary" />
          <span class="text-caption text-grey-6">Carregando medições...</span>
        </div>

        <div v-else-if="medicoesObraOrdenadas.length > 0" class="row items-center q-gutter-xs q-pt-xs">
          <q-btn
            v-for="m in medicoesObraOrdenadas"
            :key="m.id"
            dense
            no-caps
            size="sm"
            :unelevated="isMedicaoSelecionada(m.id)"
            :outline="!isMedicaoSelecionada(m.id)"
            color="primary"
            :icon="isMedicaoSelecionada(m.id) ? 'check_box' : 'check_box_outline_blank'"
            class="q-px-sm medicao-selector-btn"
            @click="toggleMedicao(m.id)"
          >
            <span class="text-weight-bold q-ml-xs">Medição {{ m.numero }}</span>
            <span v-if="getTipoSufixo(m)" class="q-ml-xs text-caption" style="opacity: 0.9;">
              ({{ getTipoSufixo(m) }})
            </span>
            <span
              class="status-dot q-ml-xs"
              :class="`bg-${getStatusColor(m.status)}`"
            />
            <q-tooltip>
              <div class="text-weight-bold">
                Medição #{{ String(m.numero).padStart(2, '0') }} — {{ getTipoLabel(m) }}
              </div>
              <div>
                Status: {{ m.status_display || m.status }} | Valor: {{ formatMoeda(m.valor_total) }}
              </div>
              <div v-if="m.data_inicio && m.data_fim">
                Período: {{ formatData(m.data_inicio) }} a {{ formatData(m.data_fim) }}
              </div>
              <div class="text-italic q-mt-xs">
                {{ isMedicaoSelecionada(m.id) ? (selectedMedicaoIds.length > 1 ? 'Clique para ocultar' : 'Medição selecionada') : 'Clique para exibir junto em sequência' }}
              </div>
            </q-tooltip>
          </q-btn>
        </div>
      </q-card-section>
    </q-card>

    <!-- Medições Selecionadas Renderizadas em Sequência -->
    <div v-if="selectedIdsOrdenados.length > 0">
      <MedicaoBoletimSection
        v-for="mId in selectedIdsOrdenados"
        :key="mId"
        :medicao-id="mId"
        :obra-id="resolvedObraId"
        :obra="obra"
        :vistorias-disponiveis="vistoriasDisponiveis"
        :is-multi-mode="selectedIdsOrdenados.length > 1"
        :show-back-button="false"
        @loaded="onMedicaoLoaded"
        @updated="onMedicaoUpdated"
        @select-medicao="onSelectMedicaoCompartilhada"
      />
    </div>
  </q-page>
</template>

<script setup>
import { ref, computed, watch, onMounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from 'src/stores/auth'
import apiService from 'src/services/api'
import MedicaoBoletimSection from 'src/components/MedicaoBoletimSection.vue'
import { useQuasar } from 'quasar'

const $q = useQuasar()
const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

const obraId = computed(() => route.params.id || route.params.obraId)
const medicaoId = computed(() => Number(route.params.medicaoId))

const obra = ref(null)
const resolvedObraId = ref(obraId.value || null)
const medicoesObra = ref([])
const vistoriasDisponiveis = ref([])
const loadingLista = ref(false)
const exportandoMultiPdf = ref(false)
const selectedMedicaoIds = ref(medicaoId.value ? [medicaoId.value] : [])

const TIPO_ORDER = { contrato: 0, aditivo: 1, reajuste: 2 }

const medicoesObraOrdenadas = computed(() => {
  return [...medicoesObra.value].sort((a, b) => {
    const numDiff = (Number(a.numero) || 0) - (Number(b.numero) || 0)
    if (numDiff !== 0) return numDiff
    const tipoDiff = (TIPO_ORDER[a.tipo_medicao] ?? 9) - (TIPO_ORDER[b.tipo_medicao] ?? 9)
    if (tipoDiff !== 0) return tipoDiff
    return (Number(a.id) || 0) - (Number(b.id) || 0)
  })
})

const selectedIdsOrdenados = computed(() => {
  if (medicoesObraOrdenadas.value.length === 0) {
    return selectedMedicaoIds.value
  }
  const selectedSet = new Set(selectedMedicaoIds.value.map(Number))
  const ordenados = medicoesObraOrdenadas.value
    .filter(m => selectedSet.has(Number(m.id)))
    .map(m => Number(m.id))

  // Garante que IDs ainda não presentes na lista (ex: durante carregamento inicial) não sejam perdidos
  selectedMedicaoIds.value.forEach(id => {
    const numId = Number(id)
    if (!ordenados.includes(numId)) ordenados.push(numId)
  })
  return ordenados
})

const podeGerenciarMedicao = computed(() => {
  if (authStore.isProinfra) return true
  if (authStore.isEngenheiro) return !!obra.value?.is_vinculado
  return false
})

function isMedicaoSelecionada(id) {
  return selectedMedicaoIds.value.includes(Number(id))
}

function toggleMedicao(id) {
  const numId = Number(id)
  const idx = selectedMedicaoIds.value.indexOf(numId)
  if (idx > -1) {
    if (selectedMedicaoIds.value.length <= 1) return
    selectedMedicaoIds.value.splice(idx, 1)
  } else {
    selectedMedicaoIds.value.push(numId)
  }
}

function selecionarTodas() {
  selectedMedicaoIds.value = medicoesObraOrdenadas.value.map(m => Number(m.id))
}

function manterApenasAtual() {
  if (medicaoId.value) {
    selectedMedicaoIds.value = [medicaoId.value]
  } else if (selectedIdsOrdenados.value.length > 0) {
    selectedMedicaoIds.value = [selectedIdsOrdenados.value[0]]
  }
}

function onSelectMedicaoCompartilhada(outroMedId) {
  const numId = Number(outroMedId)
  if (!selectedMedicaoIds.value.includes(numId)) {
    selectedMedicaoIds.value.push(numId)
  }
  nextTick(() => {
    const el = document.getElementById(`medicao-section-${numId}`)
    if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' })
  })
}

async function carregarContextoObra(targetObraId) {
  if (!targetObraId) return
  resolvedObraId.value = targetObraId
  loadingLista.value = true
  try {
    const [resObra, resMeds] = await Promise.allSettled([
      apiService.getObra(targetObraId),
      apiService.getMedicoes({ obra: targetObraId }),
    ])
    if (resObra.status === 'fulfilled') {
      obra.value = resObra.value.data
    }
    if (resMeds.status === 'fulfilled') {
      medicoesObra.value = resMeds.value.data.results || resMeds.value.data || []
    }
    await carregarVistoriasDisponiveis(targetObraId)
  } finally {
    loadingLista.value = false
  }
}

async function carregarVistoriasDisponiveis(targetObraId) {
  if (!podeGerenciarMedicao.value) {
    vistoriasDisponiveis.value = []
    return
  }
  try {
    const resV = await apiService.getVistorias({ obra: targetObraId, tipo: 'pre_medicao' })
    const lista = Array.isArray(resV.data) ? resV.data : (resV.data?.results || [])
    vistoriasDisponiveis.value = lista.sort((a, b) => b.id - a.id)
  } catch {
    vistoriasDisponiveis.value = []
  }
}

function onMedicaoLoaded(med) {
  if (!resolvedObraId.value && med?.obra) {
    carregarContextoObra(med.obra)
  }
}

async function onMedicaoUpdated() {
  if (resolvedObraId.value) {
    await carregarContextoObra(resolvedObraId.value)
  }
}

async function exportarSelecionadasPdf() {
  const targetObraId = resolvedObraId.value || obraId.value
  if (!targetObraId || selectedIdsOrdenados.value.length === 0) return
  exportandoMultiPdf.value = true
  try {
    const res = await apiService.getRelatorioMedicoes(targetObraId, {
      medicoes_ids: selectedIdsOrdenados.value.join(','),
      download: true,
    })
    const blob = new Blob([res.data], { type: 'application/pdf' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `medicoes_selecionadas_${obra.value?.id_obra?.replace('/', '_') || targetObraId}.pdf`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
    $q.notify({ type: 'positive', message: 'Relatório das medições selecionadas exportado com sucesso!' })
  } catch {
    $q.notify({ type: 'negative', message: 'Erro ao exportar PDF das medições selecionadas.' })
  } finally {
    exportandoMultiPdf.value = false
  }
}

function getTipoSufixo(m) {
  if (m.tipo_medicao === 'reajuste') return 'Reajuste'
  if (m.tipo_medicao === 'aditivo') return `Aditivo ${m.orcamento_numero_aditivo || ''}`.trim()
  return ''
}

function getTipoLabel(m) {
  if (m.tipo_medicao === 'aditivo') {
    return m.orcamento_titulo || `Aditivo ${String(m.orcamento_numero_aditivo || 1).padStart(2, '0')}`
  }
  if (m.tipo_medicao === 'reajuste') return 'Reajuste Contratual'
  return 'Contrato Original'
}

function getStatusColor(status) {
  const map = {
    rascunho: 'grey-5',
    submetida: 'secondary',
    aprovada: 'accent',
    retornada: 'negative',
  }
  return map[status] || 'grey'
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

watch(medicaoId, (newId, oldId) => {
  if (newId && newId !== oldId) {
    selectedMedicaoIds.value = [newId]
  }
})

watch(obraId, (newObraId, oldObraId) => {
  if (newObraId && newObraId !== oldObraId) {
    carregarContextoObra(newObraId)
  }
})

onMounted(() => {
  if (obraId.value) {
    carregarContextoObra(obraId.value)
  }
})
</script>

<style scoped>
.medicao-selector-btn {
  border-radius: 6px;
}
.status-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  border: 1px solid rgba(255, 255, 255, 0.7);
}
</style>
