<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <!-- Voltar e Título -->
    <div class="q-mb-md">
      <q-btn flat icon="arrow_back" label="Voltar para a Lista de Obras" to="/obras" color="primary" class="q-pl-none" />
    </div>

    <!-- Loading -->
    <div v-if="loading" class="text-center q-py-xl">
      <q-spinner-dots size="48px" color="primary" />
      <div class="text-grey-7 q-mt-md">Carregando informações da obra...</div>
    </div>

    <div v-else-if="obra" class="row q-col-gutter-lg">
      <!-- Coluna Principal (Dados + Galeria) -->
      <div class="col-12 col-md-8">
        <!-- Card de Informações da Obra -->
        <q-card class="shadow-1 card-rounded q-mb-lg bg-white">
          <q-card-section>
            <div class="row justify-between items-center q-mb-sm">
              <div class="row items-center q-gutter-sm">
                <span class="text-h6 text-weight-bold text-primary">[{{ obra.id_obra }}] {{ obra.nome || 'Obra UFSM' }}</span>
              </div>
              <q-chip :color="getStatusColor(obra.status)" text-color="white" dense class="text-weight-bold">
                {{ obra.status_display || obra.status }}
              </q-chip>
            </div>

            <div class="text-body2 text-grey-9 q-mb-md">
              <strong>Objeto:</strong> {{ obra.objeto_contratado }}
            </div>

            <q-separator class="q-my-md" />

            <div class="row q-col-gutter-md text-caption">
              <div class="col-12 col-sm-6">
                <div class="text-grey-7">Local / Endereço:</div>
                <div class="text-weight-bold text-dark">{{ obra.endereco || '-' }}</div>
              </div>
              <div class="col-6 col-sm-3">
                <div class="text-grey-7">Área Total:</div>
                <div class="text-weight-bold text-dark">{{ obra.area_total }} m²</div>
              </div>
              <div class="col-6 col-sm-3">
                <div class="text-grey-7">Status Atual:</div>
                <div class="text-weight-bold text-primary">{{ obra.status_display || obra.status }}</div>
              </div>
              <div class="col-6 col-sm-3">
                <div class="text-grey-7">Data de Início:</div>
                <div class="text-weight-bold text-dark">{{ formatData(obra.data_inicio) }}</div>
              </div>
              <div class="col-6 col-sm-3">
                <div class="text-grey-7">Previsão de Término:</div>
                <div class="text-weight-bold text-dark">{{ formatData(obra.previsao_termino) }}</div>
              </div>
              <div class="col-6 col-sm-3">
                <div class="text-grey-7">Dias de Obra:</div>
                <div class="text-weight-bold text-dark">{{ obra.dias_de_obra }} dias</div>
              </div>
              <div class="col-6 col-sm-3">
                <div class="text-grey-7">Dias Restantes:</div>
                <div class="text-weight-bold text-secondary">{{ obra.dias_restantes }} dias</div>
              </div>
            </div>
          </q-card-section>
        </q-card>

        <!-- Galeria de Fotos Públicas -->
        <q-card class="shadow-1 card-rounded bg-white">
          <q-card-section class="row justify-between items-center">
            <div>
              <div class="text-subtitle1 text-weight-bold text-primary">Galeria de Fotos Públicas</div>
              <div class="text-caption text-grey-7">Registros visuais autorizados da evolução da obra</div>
            </div>
            <span class="text-caption text-grey-8">{{ fotos.length }} foto(s)</span>
          </q-card-section>

          <q-separator />

          <q-card-section>
            <div v-if="loadingFotos" class="text-center q-py-lg">
              <q-spinner size="32px" color="primary" />
            </div>
            <div v-else-if="fotos.length === 0" class="text-grey-6 text-center q-py-xl">
              <q-icon name="photo_library" size="48px" color="grey-4" class="q-mb-sm" />
              <div>Nenhuma fotografia pública cadastrada até o momento.</div>
            </div>
            <div v-else class="row q-col-gutter-sm">
              <div
                v-for="(foto, index) in fotos"
                :key="foto.id"
                class="col-6 col-sm-4 col-md-3"
              >
                <q-img
                  :src="foto.arquivo_url"
                  :ratio="4/3"
                  class="rounded-borders cursor-pointer foto-thumb"
                  @click="abrirLightbox(index)"
                >
                  <div class="absolute-top-left text-caption q-pa-xs">
                    <q-badge :color="foto.origem === 'Diário de Obra' ? 'primary' : 'secondary'" dense>
                      {{ foto.origem }}
                    </q-badge>
                  </div>
                  <div v-if="foto.legenda" class="absolute-bottom text-caption q-pa-xs text-center ellipsis">
                    {{ foto.legenda }}
                  </div>
                </q-img>
              </div>
            </div>
          </q-card-section>
        </q-card>
      </div>

      <!-- Coluna Lateral (Progresso e Resumo) -->
      <div class="col-12 col-md-4">
        <!-- Progresso Físico Executado -->
        <q-card class="shadow-1 card-rounded q-mb-md bg-white text-center">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-primary q-mb-md">Execução da Obra</div>
            <q-circular-progress
              show-value
              font-size="22px"
              :value="obra.percentual_executado"
              size="130px"
              :thickness="0.22"
              color="primary"
              track-color="grey-3"
              class="q-my-md text-weight-bold text-primary"
            >
              {{ obra.percentual_executado }}%
            </q-circular-progress>
            <div class="text-caption text-grey-7">Percentual físico-financeiro executado</div>
          </q-card-section>
        </q-card>

        <!-- Indicadores de Fiscalização -->
        <q-card class="shadow-1 card-rounded bg-white">
          <q-card-section>
            <div class="text-subtitle2 text-weight-bold text-primary q-mb-sm">Transparência e Registros</div>
            <q-list dense separator>
              <q-item class="q-px-none">
                <q-item-section avatar>
                  <q-icon name="menu_book" color="primary" />
                </q-item-section>
                <q-item-section>
                  <q-item-label>Diários de Obra</q-item-label>
                </q-item-section>
                <q-item-section side class="text-weight-bold text-primary">
                  {{ obra.num_diarios || 0 }}
                </q-item-section>
              </q-item>
              <q-item class="q-px-none">
                <q-item-section avatar>
                  <q-icon name="engineering" color="secondary" />
                </q-item-section>
                <q-item-section>
                  <q-item-label>Vistorias Técnicas</q-item-label>
                </q-item-section>
                <q-item-section side class="text-weight-bold text-secondary">
                  {{ obra.num_vistorias || 0 }}
                </q-item-section>
              </q-item>
            </q-list>
          </q-card-section>
        </q-card>
      </div>
    </div>

    <!-- Lightbox de Fotos Públicas -->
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
        <div v-if="fotos.length > 0" class="column items-center q-pa-md" style="max-width: 90vw; max-height: 90vh;">
          <img
            :src="fotos[fotoIndex]?.arquivo_url"
            style="max-width: 100%; max-height: 75vh; object-fit: contain; border-radius: 4px;"
          />
          <div class="text-subtitle1 text-center q-mt-sm text-white">
            {{ fotos[fotoIndex]?.legenda || 'Foto da Obra' }}
          </div>
          <div class="text-caption text-grey-4 text-center">
            {{ fotos[fotoIndex]?.origem }} | {{ formatData(fotos[fotoIndex]?.data) }} ({{ fotoIndex + 1 }} de {{ fotos.length }})
          </div>

          <!-- Controles Navegação -->
          <div class="row q-gutter-md q-mt-sm">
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
              :disable="fotoIndex === fotos.length - 1"
              @click="fotoIndex++"
            />
          </div>
        </div>
      </q-card>
    </q-dialog>
  </q-page>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import apiService from 'src/services/api'
import { useQuasar } from 'quasar'
import dayjs from 'dayjs'

const route = useRoute()
const $q = useQuasar()
const obraId = route.params.id

const obra = ref(null)
const fotos = ref([])
const loading = ref(false)
const loadingFotos = ref(false)

const lightboxAberto = ref(false)
const fotoIndex = ref(0)

async function carregarObra() {
  loading.value = true
  try {
    const res = await apiService.getObraPublicaDetalhe(obraId)
    obra.value = res.data
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar detalhes da obra pública.' })
  } finally {
    loading.value = false
  }
}

async function carregarFotos() {
  loadingFotos.value = true
  try {
    const res = await apiService.getFotosPublicas(obraId)
    fotos.value = res.data || []
  } catch (e) {
    console.error(e)
  } finally {
    loadingFotos.value = false
  }
}

function abrirLightbox(index) {
  fotoIndex.value = index
  lightboxAberto.value = true
}

function getStatusColor(st) {
  const map = { ativa: 'positive', paralisada: 'warning', concluida: 'secondary', cancelada: 'negative' }
  return map[st] || 'grey'
}

function formatData(dt) {
  if (!dt) return '-'
  return dayjs(dt).format('DD/MM/YYYY')
}

onMounted(async () => {
  await carregarObra()
  await carregarFotos()
})
</script>

<style scoped>
.card-rounded {
  border-radius: 6px;
}
.foto-thumb:hover {
  transform: scale(1.02);
  transition: transform 0.2s ease;
}
</style>
