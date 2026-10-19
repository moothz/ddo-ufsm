<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <!-- Header -->
    <div class="row items-center justify-between q-mb-lg">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round icon="arrow_back" color="primary" @click="voltar" />
        <div>
          <h1 class="text-h5 text-weight-bold text-primary q-ma-none">Vistorias Técnicas</h1>
          <div class="text-caption text-grey-7" v-if="obra">
            [{{ obra.id_obra }}] {{ obra.nome || obra.objeto_contratado }}
          </div>
        </div>
      </div>

      <div class="row items-center q-gutter-sm">
        <q-btn
          v-if="podeCadastrarVistoria"
          color="primary"
          icon="add"
          label="Nova Vistoria"
          unelevated
          no-caps
          :to="getRotaNovaVistoria()"
        />
        <q-btn
          outline
          color="primary"
          icon="photo_library"
          label="Galeria da Obra"
          no-caps
          :to="getRotaGaleria()"
        />
      </div>
    </div>

    <ObraTabNav :obra-id="obraId" active-tab="vistorias" :obra-data="obra" />

    <!-- Lista / Timeline de Vistorias -->
    <div v-if="loading" class="text-center q-py-xl">
      <q-spinner-dots size="48px" color="primary" />
    </div>

    <div v-else-if="vistorias.length === 0" class="text-center q-py-xl">
      <q-icon name="assignment_turned_in" size="64px" color="grey-4" />
      <div class="text-h6 text-grey-6 q-mt-md">Nenhuma vistoria técnica registrada nesta obra</div>
      <div class="text-caption text-grey-5">
        As vistorias realizadas pela fiscalização da PROINFRA serão listadas aqui.
      </div>
    </div>

    <div v-else class="q-gutter-y-md">
      <q-card
        v-for="vistoria in vistorias"
        :key="vistoria.id"
        class="card-rounded shadow-1"
      >
        <q-card-section>
          <!-- Topo do Card -->
          <div class="row items-center justify-between q-mb-sm">
            <div class="row items-center q-gutter-xs">
              <q-icon name="engineering" size="20px" color="primary" />
              <span class="text-subtitle2 text-weight-bold text-grey-9">
                {{ vistoria.engenheiro_nome || 'Fiscal PROINFRA' }}
              </span>
              <span class="text-caption text-grey-6" v-if="vistoria.engenheiro_siape">
                (SIAPE: {{ vistoria.engenheiro_siape }})
              </span>
            </div>
            <div class="row items-center q-gutter-sm">
              <div class="text-caption text-grey-7">
                {{ formatDataHora(vistoria.data_vistoria) }}
              </div>
              <q-btn
                flat
                dense
                round
                color="secondary"
                icon="picture_as_pdf"
                @click="exportarPdfVistoria(vistoria)"
              >
                <q-tooltip>Exportar Relatório PDF da Vistoria</q-tooltip>
              </q-btn>
            </div>
          </div>

          <!-- Condições Climáticas -->
          <div v-if="vistoria.clima && vistoria.clima.length > 0" class="row items-center q-gutter-xs q-mb-md">
            <span class="text-caption text-grey-7 q-mr-xs">Clima:</span>
            <q-chip
              v-for="c in vistoria.clima"
              :key="c"
              dense
              size="sm"
              color="blue-1"
              text-color="primary"
              icon="wb_sunny"
            >
              {{ c }}
            </q-chip>
          </div>

          <!-- Descrição / Relatório -->
          <div class="text-body1 text-grey-9 q-mb-md" style="white-space: pre-wrap;">
            {{ vistoria.descricao }}
          </div>

          <!-- Galeria de Fotos Anexas -->
          <div v-if="vistoria.fotos && vistoria.fotos.length > 0" class="q-mt-md">
            <div class="text-caption text-weight-bold text-grey-8 q-mb-xs">
              Registros Fotográficos ({{ vistoria.fotos.length }} fotos):
            </div>
            <div class="row q-col-gutter-sm">
              <div
                v-for="(foto, index) in vistoria.fotos"
                :key="foto.id"
                class="col-6 col-sm-4 col-md-3 col-lg-2"
              >
                <q-img
                  :src="foto.arquivo_url || foto.arquivo"
                  :ratio="4/3"
                  class="rounded-borders cursor-pointer foto-thumb"
                  @click="abrirLightbox(vistoria.fotos, index)"
                >
                  <template v-slot:error>
                    <div class="absolute-full flex flex-center bg-negative text-white text-caption">
                      Erro na imagem
                    </div>
                  </template>
                  <div v-if="foto.legenda" class="absolute-bottom text-caption q-pa-xs text-center ellipsis">
                    {{ foto.legenda }}
                  </div>
                </q-img>
              </div>
            </div>
          </div>
        </q-card-section>
      </q-card>
    </div>

    <!-- Lightbox de Fotos -->
    <q-dialog v-model="lightboxAberto" maximized>
      <q-card class="bg-dark text-white flex flex-center full-height">
        <q-btn
          flat
          round
          dense
          icon="close"
          color="white"
          class="absolute-top-right q-ma-md z-top"
          v-close-popup
        />
        <div class="text-center full-width" v-if="fotosAtivas[fotoIndex]">
          <img
            :src="fotosAtivas[fotoIndex].arquivo_url || fotosAtivas[fotoIndex].arquivo"
            style="max-height: 80vh; max-width: 90vw; object-fit: contain;"
          />
          <div class="q-mt-sm text-subtitle1" v-if="fotosAtivas[fotoIndex].legenda">
            {{ fotosAtivas[fotoIndex].legenda }}
          </div>
          <div class="q-mt-xs text-caption text-grey-4">
            Foto {{ fotoIndex + 1 }} de {{ fotosAtivas.length }}
          </div>
          <div class="q-mt-sm row justify-center q-gutter-md">
            <q-btn
              flat
              round
              icon="chevron_left"
              color="white"
              size="lg"
              :disable="fotoIndex === 0"
              @click="fotoIndex--"
            />
            <q-btn
              flat
              round
              icon="chevron_right"
              color="white"
              size="lg"
              :disable="fotoIndex === fotosAtivas.length - 1"
              @click="fotoIndex++"
            />
          </div>
        </div>
      </q-card>
    </q-dialog>
  </q-page>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from 'src/stores/auth'
import apiService from 'src/services/api'
import ObraTabNav from 'src/components/ObraTabNav.vue'
import { useQuasar } from 'quasar'

const $q = useQuasar()
const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

const obraId = computed(() => route.params.id || route.params.obraId)
const obra = ref(null)
const vistorias = ref([])
const loading = ref(false)

const lightboxAberto = ref(false)
const fotosAtivas = ref([])
const fotoIndex = ref(0)

const podeCadastrarVistoria = computed(() => {
  return authStore.isEngenheiro || authStore.isProinfra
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

async function carregarVistorias() {
  if (!obraId.value) return
  loading.value = true
  try {
    const res = await apiService.getVistorias({ obra: obraId.value })
    vistorias.value = res.data.results || res.data || []
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar vistorias da obra.' })
  } finally {
    loading.value = false
  }
}

async function exportarPdfVistoria(vistoria) {
  try {
    $q.loading.show({ message: 'Gerando relatório PDF da vistoria...' })
    const res = await apiService.getRelatorioVistoria(vistoria.id, { download: true })
    const blob = new Blob([res.data], { type: 'application/pdf' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `vistoria_${vistoria.id}_${obra.value?.id_obra?.replace('/', '_') || 'obra'}.pdf`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)

    $q.notify({ type: 'positive', message: 'Relatório da vistoria exportado com sucesso!' })
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao gerar relatório em PDF da vistoria.' })
  } finally {
    $q.loading.hide()
  }
}

function abrirLightbox(fotos, index) {
  fotosAtivas.value = fotos
  fotoIndex.value = index
  lightboxAberto.value = true
}

function getRotaNovaVistoria() {
  if (authStore.isProinfra) return `/admin/obras/${obraId.value}/vistorias/nova`
  return `/engenheiro/obras/${obraId.value}/vistorias/nova`
}

function getRotaGaleria() {
  if (authStore.isProinfra) return `/admin/obras/${obraId.value}/galeria`
  if (authStore.isEngenheiro) return `/engenheiro/obras/${obraId.value}/galeria`
  return `/empresa/obras/${obraId.value}/galeria`
}

function voltar() {
  router.back()
}

function formatDataHora(dataStr) {
  if (!dataStr) return ''
  const d = new Date(dataStr)
  return d.toLocaleString('pt-BR')
}

onMounted(async () => {
  await carregarObra()
  await carregarVistorias()
})
</script>

<style scoped>
.foto-thumb:hover {
  transform: scale(1.02);
  transition: transform 0.2s ease;
}
</style>
