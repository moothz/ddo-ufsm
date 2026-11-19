<template>
  <div class="q-mb-lg">
    <!-- Barra de Navegação entre Abas da Obra -->
    <div class="row items-center justify-between bg-grey-2 q-pa-sm top-tabs-bar">
      <div class="row q-gutter-xs items-center">
        <q-btn
          v-for="tab in tabsList"
          :key="tab.key"
          :flat="activeTab !== tab.key"
          :unelevated="activeTab === tab.key"
          dense
          no-caps
          :color="activeTab === tab.key ? 'primary' : 'grey-8'"
          :icon="tab.icon"
          :label="tab.label"
          class="q-px-sm"
          :class="{ 'text-weight-bold': activeTab === tab.key }"
          @click="navegarParaTab(tab)"
        >
          <q-icon
            v-if="visibilidade[tab.key]"
            name="public"
            size="13px"
            :color="activeTab === tab.key ? 'green-3' : 'positive'"
            class="q-ml-xs"
          >
            <q-tooltip>Aba pública no Portal de Transparência</q-tooltip>
          </q-icon>
        </q-btn>
      </div>
    </div>

    <!-- Barra Superior de Controle de Visibilidade da Aba Aberta -->
    <div
      v-if="abaEhPublicavel"
      class="row items-center justify-between q-px-md q-py-xs visibilidade-banner transition"
      :class="isTabPublica ? 'visibilidade-publica' : 'visibilidade-privada'"
    >
      <div class="row items-center q-gutter-sm">
        <q-icon
          :name="isTabPublica ? 'public' : 'lock'"
          :color="isTabPublica ? 'positive' : 'grey-7'"
          size="20px"
        />
        <span class="text-caption text-weight-medium" :class="isTabPublica ? 'text-positive' : 'text-grey-8'">
          Aba <strong>{{ activeTabLabel }}</strong>:
        </span>
        <q-badge
          :color="isTabPublica ? 'positive' : 'grey-7'"
          text-color="white"
          class="text-weight-bold q-px-sm"
        >
          {{
            activeTab === 'dashboard'
              ? (isTabPublica ? 'PÚBLICO (Obra visível no Portal Público)' : 'PRIVADO (Obra oculta no Portal Público)')
              : (isTabPublica ? 'PÚBLICO (Visível no Portal Público)' : 'PRIVADO (Acesso Interno)')
          }}
        </q-badge>
      </div>

      <div v-if="podeAlterarVisibilidade" class="row items-center q-gutter-xs">
        <q-toggle
          :model-value="isTabPublica"
          color="positive"
          keep-color
          dense
          :disable="salvando"
          :label="isTabPublica ? 'Público' : 'Privado'"
          class="text-caption text-weight-bold"
          :class="isTabPublica ? 'text-positive' : 'text-grey-8'"
          @update:model-value="confirmarToggleVisibilidade"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useQuasar } from 'quasar'
import { useAuthStore } from 'src/stores/auth'
import apiService from 'src/services/api'

const props = defineProps({
  obraId: {
    type: [String, Number],
    required: true,
  },
  activeTab: {
    type: String,
    default: 'dashboard',
  },
  obraData: {
    type: Object,
    default: null,
  },
})

const emit = defineEmits(['select-tab', 'visibilidade-updated'])

const router = useRouter()
const $q = useQuasar()
const authStore = useAuthStore()

const salvando = ref(false)
const localObra = ref(null)
const visibilidade = ref({
  dashboard: false,
  engenheiros: false,
  diarios: false,
  medicoes: false,
  orcamento: false,
  cronograma: false,
  vistorias: false,
  documentos: false,
  galeria: false,
})

const tabsList = [
  { key: 'dashboard', label: 'Dashboard', icon: 'dashboard', segment: 'dashboard', publicavel: true },
  { key: 'engenheiros', label: 'Fiscais', icon: 'engineering', segment: 'dashboard?tab=engenheiros', publicavel: true },
  { key: 'diarios', label: 'Diários', icon: 'menu_book', segment: 'diarios', publicavel: true },
  { key: 'medicoes', label: 'Medições', icon: 'straighten', segment: 'medicoes', publicavel: true },
  { key: 'orcamento', label: 'Orçamento', icon: 'request_quote', segment: 'orcamento', publicavel: true },
  { key: 'cronograma', label: 'Cronograma', icon: 'calendar_month', segment: 'cronograma', publicavel: true },
  { key: 'vistorias', label: 'Vistorias', icon: 'visibility', segment: 'vistorias', publicavel: true },
  { key: 'documentos', label: 'Documentos', icon: 'folder', segment: 'documentos', publicavel: true },
  { key: 'galeria', label: 'Galeria', icon: 'collections', segment: 'galeria', publicavel: true },
  { key: 'mensagens', label: 'Mensagens', icon: 'forum', segment: 'mensagens', publicavel: false },
]

const activeTabObj = computed(() => tabsList.find(t => t.key === props.activeTab))
const activeTabLabel = computed(() => activeTabObj.value ? activeTabObj.value.label : props.activeTab)
const abaEhPublicavel = computed(() => activeTabObj.value ? activeTabObj.value.publicavel !== false : true)

const isTabPublica = computed(() => {
  return !!visibilidade.value[props.activeTab]
})

const obraRef = computed(() => props.obraData || localObra.value)

const podeAlterarVisibilidade = computed(() => {
  if (authStore.isProinfra) return true
  if (authStore.isEngenheiro) {
    if (obraRef.value?.is_vinculado) return true
    const siape = authStore.user?.siape
    if (siape && Array.isArray(obraRef.value?.engenheiros_detalhes)) {
      return obraRef.value.engenheiros_detalhes.some(e => String(e.siape) === String(siape))
    }
  }
  return false
})

function sincronizarVisibilidade(dados) {
  if (dados && dados.visibilidade_tabs && typeof dados.visibilidade_tabs === 'object') {
    visibilidade.value = {
      ...visibilidade.value,
      ...dados.visibilidade_tabs,
    }
  }
}

watch(
  () => props.obraData,
  (newVal) => {
    if (newVal) {
      sincronizarVisibilidade(newVal)
    }
  },
  { immediate: true, deep: true }
)

async function carregarVisibilidadeObra() {
  if (!props.obraId) return
  if (props.obraData && props.obraData.visibilidade_tabs) {
    sincronizarVisibilidade(props.obraData)
    return
  }
  try {
    const res = await apiService.getObra(props.obraId)
    localObra.value = res.data
    sincronizarVisibilidade(res.data)
  } catch (e) {
    // silencia falha de carregamento auxiliar
  }
}

function getObraRoute(segment) {
  const tipo = authStore.user?.tipo
  const role = tipo === 'proinfra' ? 'admin' : (tipo || 'admin')
  return `/${role}/obras/${props.obraId}/${segment}`
}

function navegarParaTab(tab) {
  if ((tab.key === 'dashboard' || tab.key === 'engenheiros') && (props.activeTab === 'dashboard' || props.activeTab === 'engenheiros')) {
    emit('select-tab', tab.key)
    const tipo = authStore.user?.tipo
    const role = tipo === 'proinfra' ? 'admin' : (tipo || 'admin')
    const query = tab.key === 'engenheiros' ? { tab: 'engenheiros' } : {}
    router.replace({ path: `/${role}/obras/${props.obraId}/dashboard`, query })
    return
  }
  router.push(getObraRoute(tab.segment))
}

function confirmarToggleVisibilidade(novoValor) {
  const statusDestino = novoValor ? 'PÚBLICO' : 'PRIVADO'
  const descricaoDestino = props.activeTab === 'dashboard'
    ? (novoValor
      ? 'A obra passará a aparecer no Portal Público de Transparência. As demais abas (Fiscais, Galeria, Documentos etc.) continuam controladas individualmente.'
      : 'A obra será ocultada do Portal Público de Transparência e ficará restrita aos usuários internos autenticados.')
    : (novoValor
      ? 'Os dados desta aba passarão a ser marcados como públicos no Portal de Transparência.'
      : 'Esta aba voltará a ficar restrita apenas aos usuários internos autenticados.')

  $q.dialog({
    title: `Confirmar Alteração para ${statusDestino}`,
    message: `Deseja alterar a visibilidade da aba "${activeTabLabel.value}" para ${statusDestino}? ${descricaoDestino}`,
    cancel: { label: 'Cancelar', flat: true },
    ok: {
      label: novoValor ? 'Tornar Público' : 'Tornar Privado',
      color: novoValor ? 'positive' : 'grey-8',
    },
    persistent: true,
  }).onOk(async () => {
    salvando.value = true
    try {
      const res = await apiService.updateVisibilidadeTab(props.obraId, props.activeTab, novoValor)
      if (res.data?.visibilidade_tabs) {
        visibilidade.value = {
          ...visibilidade.value,
          ...res.data.visibilidade_tabs,
        }
      } else {
        visibilidade.value[props.activeTab] = novoValor
      }
      emit('visibilidade-updated', visibilidade.value)
      $q.notify({
        type: novoValor ? 'positive' : 'info',
        message: `Aba "${activeTabLabel.value}" definida como ${statusDestino}.`,
      })
    } catch (e) {
      $q.notify({
        type: 'negative',
        message: e.response?.data?.detail || 'Erro ao alterar visibilidade da aba.',
      })
    } finally {
      salvando.value = false
    }
  })
}

onMounted(() => {
  carregarVisibilidadeObra()
})
</script>

<style scoped>
.top-tabs-bar {
  border-top-left-radius: 6px;
  border-top-right-radius: 6px;
  border: 1px solid #e0e0e0;
  border-bottom: none;
}
.visibilidade-banner {
  border-bottom-left-radius: 6px;
  border-bottom-right-radius: 6px;
  min-height: 38px;
}
.visibilidade-publica {
  background-color: #e8f5e9;
  border: 1px solid #198754;
}
.visibilidade-privada {
  background-color: #f5f5f5;
  border: 1px solid #cfd8dc;
}
.transition {
  transition: all 0.2s ease;
}
</style>
