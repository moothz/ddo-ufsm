<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <!-- Header -->
    <div class="row items-center justify-between q-mb-lg">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round icon="arrow_back" color="primary" @click="voltar" />
        <div>
          <h1 class="text-h5 text-weight-bold text-primary q-ma-none">Galeria de Mídias</h1>
          <div class="text-caption text-grey-7" v-if="obra">
            [{{ obra.id_obra }}] {{ obra.nome || obra.objeto_contratado }}
          </div>
        </div>
      </div>

      <div class="row items-center q-gutter-sm">
        <q-btn-toggle
          v-model="filtroTipo"
          toggle-color="primary"
          dense
          no-caps
          unelevated
          :options="[
            { label: 'Todos', value: 'todos' },
            { label: 'Fotos', value: 'foto' },
            { label: 'Vídeos', value: 'video' },
          ]"
        />
      </div>
    </div>

    <ObraTabNav :obra-id="obraId" active-tab="galeria" :obra-data="obra" />

    <!-- Loading -->
    <div v-if="loading" class="text-center q-py-xl">
      <q-spinner-dots size="48px" color="primary" />
    </div>

    <!-- Empty state -->
    <div v-else-if="itensFiltrados.length === 0" class="text-center q-py-xl">
      <q-icon name="collections" size="64px" color="grey-4" />
      <div class="text-h6 text-grey-6 q-mt-md">Nenhuma mídia encontrada nesta galeria</div>
      <div class="text-caption text-grey-5">
        As fotos e vídeos públicos publicados nos Diários e Vistorias aparecerão aqui.
      </div>
    </div>

    <!-- Grid de Mídias -->
    <div v-else class="row q-col-gutter-md">
      <div
        v-for="item in itensFiltrados"
        :key="item.id"
        class="col-12 col-sm-6 col-md-4 col-lg-3"
      >
        <q-card class="card-rounded shadow-1 overflow-hidden hover-shadow transition">
          <q-img
            v-if="item.tipo === 'foto'"
            :src="item.arquivo_url"
            ratio="1.2"
            class="cursor-pointer"
            @click="abrirLightbox(item)"
          >
            <template v-slot:error>
              <div class="absolute-full flex flex-center bg-grey-3 text-grey-7">
                <q-icon name="broken_image" size="32px" />
              </div>
            </template>
            <div class="absolute-top-left q-pa-xs">
              <q-badge :color="item.origem_tipo === 'diario' ? 'primary' : 'secondary'">
                {{ item.origem }}
              </q-badge>
            </div>
            <div class="absolute-bottom text-caption ellipsis">
              {{ item.legenda || item.data }}
            </div>
          </q-img>

          <div
            v-else
            class="bg-grey-9 text-white flex flex-center relative-position cursor-pointer"
            style="height: 180px;"
            @click="abrirLightbox(item)"
          >
            <div class="absolute-top-left q-pa-xs" style="z-index: 2;">
              <q-badge color="negative">Vídeo</q-badge>
              <q-badge :color="item.origem_tipo === 'diario' ? 'primary' : 'secondary'" class="q-ml-xs">
                {{ item.origem }}
              </q-badge>
            </div>
            <q-icon name="play_circle_outline" size="56px" color="white" />
            <div class="absolute-bottom text-caption ellipsis q-pa-xs bg-black-50">
              {{ item.legenda || item.data }}
            </div>
          </div>

          <q-card-actions align="between" class="q-pa-xs bg-grey-1">
            <div class="text-caption text-grey-7 q-px-xs">
              {{ item.data }}
            </div>
            <q-btn
              flat
              dense
              round
              icon="open_in_new"
              size="sm"
              color="primary"
              @click="abrirLightbox(item)"
            >
              <q-tooltip>Ampliar Mídia</q-tooltip>
            </q-btn>
          </q-card-actions>
        </q-card>
      </div>
    </div>

    <!-- Lightbox Modal -->
    <q-dialog v-model="modalLightboxAberto">
      <q-card style="min-width: 320px; max-width: 90vw;" class="card-rounded">
        <q-card-section class="row items-center justify-between q-pb-none">
          <div>
            <div class="text-subtitle1 text-weight-bold">
              {{ itemSelecionado?.legenda || 'Galeria de Obras' }}
            </div>
            <div class="text-caption text-grey-7">
              {{ itemSelecionado?.origem }} — {{ itemSelecionado?.data }}
            </div>
          </div>
          <q-btn flat round dense icon="close" v-close-popup />
        </q-card-section>
        <q-card-section class="q-pa-md flex flex-center">
          <img
            v-if="itemSelecionado?.tipo === 'foto'"
            :src="itemSelecionado?.arquivo_url"
            style="max-width: 100%; max-height: 75vh; border-radius: 4px;"
          />
          <video
            v-else-if="itemSelecionado?.tipo === 'video'"
            controls
            autoplay
            style="max-width: 100%; max-height: 75vh;"
            :src="itemSelecionado?.arquivo_url"
          />
        </q-card-section>
      </q-card>
    </q-dialog>
  </q-page>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import apiService from 'src/services/api'
import ObraTabNav from 'src/components/ObraTabNav.vue'
import { useQuasar } from 'quasar'

const $q = useQuasar()
const route = useRoute()
const router = useRouter()

const obraId = computed(() => route.params.id || route.params.obraId)
const obra = ref(null)
const galeriaItens = ref([])
const loading = ref(false)
const filtroTipo = ref('todos')

const modalLightboxAberto = ref(false)
const itemSelecionado = ref(null)

const itensFiltrados = computed(() => {
  if (filtroTipo.value === 'todos') return galeriaItens.value
  return galeriaItens.value.filter(item => item.tipo === filtroTipo.value)
})

async function carregarObra() {
  if (!obraId.value) return
  try {
    const res = await apiService.getObra(obraId.value)
    obra.value = res.data
  } catch (e) {
    console.error(e)
  }
}

async function carregarGaleria() {
  if (!obraId.value) return
  loading.value = true
  try {
    const res = await apiService.getGaleriaObra(obraId.value)
    galeriaItens.value = res.data || []
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar galeria de fotos e vídeos.' })
  } finally {
    loading.value = false
  }
}

function abrirLightbox(item) {
  itemSelecionado.value = item
  modalLightboxAberto.value = true
}

function voltar() {
  router.back()
}

onMounted(async () => {
  await carregarObra()
  await carregarGaleria()
})
</script>

<style scoped>
.hover-shadow:hover {
  box-shadow: 0 6px 16px rgba(0, 0, 0, 0.12) !important;
}
.bg-black-50 {
  background: rgba(0, 0, 0, 0.5);
}
</style>
