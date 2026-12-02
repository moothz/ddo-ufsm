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

    <!-- Obra Privada ou Não Encontrada -->
    <div v-else-if="naoEncontrada" class="text-center q-py-xl">
      <q-icon name="lock" size="56px" color="grey-5" />
      <div class="text-h6 text-grey-7 q-mt-md">Obra não disponível no painel público</div>
      <div class="text-caption text-grey-6 q-mb-md">
        Esta obra pode estar definida como privada ou não existir.
      </div>
      <q-btn color="primary" icon="arrow_back" label="Voltar ao Portal Público" to="/obras" unelevated no-caps />
    </div>

    <div v-else-if="obra" class="row q-col-gutter-lg">
      <!-- Coluna Principal (Dados + Galeria) -->
      <div class="col-12 col-md-8">
        <!-- Card de Informações da Obra -->
        <q-card class="shadow-1 card-rounded q-mb-lg bg-white">
          <q-card-section>
            <div class="row justify-between items-center q-mb-sm">
              <div class="row items-center q-gutter-sm">
                <q-badge color="primary" class="text-subtitle2 q-px-sm q-py-xs">
                  {{ obra.numero_contrato ? `Contrato nº ${obra.numero_contrato}` : `Obra ${obra.id_obra}` }}
                </q-badge>
                <span class="text-h6 text-weight-bold text-primary">{{ obra.nome || 'Obra Pública' }}</span>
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
                <div class="text-grey-7">Quantidade:</div>
                <div class="text-weight-bold text-dark">{{ obra.quantidade ?? obra.area_total }} {{ obra.unidade || 'm²' }}</div>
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
        <q-card v-if="visibilidadeTabs.galeria" class="shadow-1 card-rounded bg-white q-mb-lg">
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

        <!-- Diários de Obra Públicos -->
        <q-card v-if="visibilidadeTabs.diarios" class="shadow-1 card-rounded bg-white">
          <q-card-section class="row justify-between items-center">
            <div>
              <div class="text-subtitle1 text-weight-bold text-primary">Diários de Obra</div>
              <div class="text-caption text-grey-7">Registros públicos das atividades executadas na obra</div>
            </div>
            <span class="text-caption text-grey-8">{{ diarios.length }} registro(s)</span>
          </q-card-section>

          <q-separator />

          <q-card-section>
            <div v-if="loadingDiarios" class="text-center q-py-lg">
              <q-spinner size="32px" color="primary" />
            </div>
            <div v-else-if="diarios.length === 0" class="text-grey-6 text-center q-py-xl">
              <q-icon name="menu_book" size="48px" color="grey-4" class="q-mb-sm" />
              <div>Nenhum diário de obra público registrado até o momento.</div>
            </div>
            <div v-else class="q-gutter-y-md">
              <div
                v-for="diario in diariosVisiveis"
                :key="diario.id"
                class="diario-item q-pa-md rounded-borders bg-grey-1"
              >
                <div class="row items-center justify-between q-gutter-sm q-mb-xs">
                  <div class="row items-center q-gutter-xs">
                    <span class="text-subtitle2 text-weight-bold text-primary">
                      Diário #{{ diario.id }}
                    </span>
                    <span class="text-caption text-grey-7">
                      — {{ formatDataHora(diario.data_publicacao) }}
                    </span>
                  </div>
                  <div class="row items-center q-gutter-xs">
                    <q-chip
                      :color="diario.dia_trabalhado !== false ? 'positive' : 'negative'"
                      text-color="white"
                      dense
                      size="sm"
                      :icon="diario.dia_trabalhado !== false ? 'check_circle' : 'event_busy'"
                      class="text-weight-bold"
                    >
                      {{ diario.dia_trabalhado !== false ? 'Dia trabalhado' : 'Dia não trabalhado' }}
                    </q-chip>
                    <q-chip
                      v-for="cond in (diario.clima || [])"
                      :key="cond"
                      dense
                      size="sm"
                      color="blue-1"
                      text-color="primary"
                      class="text-capitalize text-weight-medium"
                    >
                      {{ cond }}
                    </q-chip>
                  </div>
                </div>

                <div class="text-body2 text-grey-9 text-pre-line q-mt-xs">
                  {{ diario.descricao }}
                </div>

                <div v-if="diario.fotos && diario.fotos.length > 0" class="row q-col-gutter-xs q-mt-sm">
                  <div
                    v-for="(foto, idx) in diario.fotos"
                    :key="foto.id"
                    class="col-4 col-sm-3 col-md-2"
                  >
                    <q-img
                      :src="foto.arquivo_url"
                      :ratio="4/3"
                      class="rounded-borders cursor-pointer foto-thumb"
                      @click="abrirLightboxDiario(diario, idx)"
                    />
                  </div>
                </div>
              </div>

              <div v-if="diarios.length > limiteDiarios" class="text-center q-pt-sm">
                <q-btn
                  outline
                  color="primary"
                  no-caps
                  icon="expand_more"
                  :label="`Carregar mais diários (${diarios.length - limiteDiarios} restante(s))`"
                  @click="limiteDiarios += 10"
                />
              </div>
            </div>
          </q-card-section>
        </q-card>
      </div>

      <!-- Coluna Lateral (Progresso, Engenheiros Fiscais e Documentos Públicos) -->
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

        <!-- Card do Gestor do Contrato -->
        <q-card v-if="visibilidadeTabs.engenheiros && obra.gestor_contrato_detalhes" class="shadow-1 card-rounded q-mb-md bg-white">
          <q-card-section>
            <div class="row items-center q-gutter-sm q-mb-sm">
              <q-icon name="supervisor_account" size="22px" color="primary" />
              <div class="text-subtitle2 text-weight-bold text-primary">Gestor do Contrato</div>
            </div>
            <div class="q-pl-xs">
              <div class="text-weight-bold text-dark">{{ obra.gestor_contrato_detalhes.nome }}</div>
              <div class="text-caption text-grey-7">
                <span v-if="obra.gestor_contrato_detalhes.cargo" class="text-primary text-weight-medium">{{ obra.gestor_contrato_detalhes.cargo }} • </span>
                Matrícula: {{ obra.gestor_contrato_detalhes.siape }}
              </div>
            </div>
          </q-card-section>
        </q-card>

        <!-- Card de Fiscais Vinculados -->
        <q-card v-if="visibilidadeTabs.engenheiros" class="shadow-1 card-rounded q-mb-md bg-white">
          <q-card-section>
            <div class="row items-center justify-between q-mb-sm">
              <div class="text-subtitle2 text-weight-bold text-primary">Fiscais Vinculados</div>
              <q-badge color="primary" outline>{{ (obra.engenheiros_vinculados || []).length }}</q-badge>
            </div>

            <div
              v-if="!obra.engenheiros_vinculados || obra.engenheiros_vinculados.length === 0"
              class="text-caption text-grey-6 q-py-sm"
            >
              Nenhum fiscal vinculado informado.
            </div>
            <q-list v-else dense separator>
              <q-item
                v-for="eng in obra.engenheiros_vinculados"
                :key="eng.id"
                class="q-px-none"
              >
                <q-item-section avatar>
                  <q-avatar color="primary" text-color="white" size="30px" icon="engineering" />
                </q-item-section>
                <q-item-section>
                  <q-item-label class="text-weight-bold text-dark">{{ eng.nome }}</q-item-label>
                  <q-item-label caption>
                    <span v-if="eng.cargo" class="text-primary text-weight-medium">{{ eng.cargo }} • </span>
                    Matrícula: {{ eng.siape }}
                  </q-item-label>
                </q-item-section>
              </q-item>
            </q-list>
          </q-card-section>
        </q-card>

        <!-- Card de Documentos Públicos da Obra -->
        <q-card v-if="visibilidadeTabs.documentos" class="shadow-1 card-rounded bg-white">
          <q-card-section>
            <div class="row items-center justify-between q-mb-xs">
              <div>
                <div class="text-subtitle2 text-weight-bold text-primary">Documentos Públicos</div>
                <div class="text-caption text-grey-7">Arquivos e pastas de transparência da obra</div>
              </div>
              <q-btn
                v-if="temDocumentosPublicos"
                flat
                dense
                size="sm"
                color="primary"
                icon="folder_zip"
                label="Baixar .zip"
                no-caps
                :loading="baixandoZip"
                @click="baixarZipPublico"
              />
            </div>

            <!-- Breadcrumb de pastas públicas -->
            <div v-if="pastaPublicaAtualId" class="row items-center q-gutter-xs q-my-xs bg-grey-2 q-pa-xs rounded-borders">
              <q-btn
                flat
                dense
                size="sm"
                icon="arrow_back"
                color="primary"
                label="Voltar"
                no-caps
                @click="voltarPastaPublica"
              />
              <q-separator vertical inset />
              <q-icon name="folder_open" color="primary" size="16px" />
              <span class="text-caption text-weight-bold text-primary ellipsis">{{ pastaPublicaAtualObj?.nome }}</span>
            </div>

            <q-separator class="q-my-sm" />

            <div
              v-if="pastasPublicasVisiveis.length === 0 && documentosPublicosVisiveis.length === 0"
              class="text-caption text-grey-6 text-center q-py-md"
            >
              <q-icon name="folder_open" size="36px" color="grey-4" class="q-mb-xs" />
              <div>Nenhum documento público disponível nesta seção.</div>
            </div>

            <q-list v-else dense separator>
              <!-- Pastas Públicas e Pastas do Google Drive -->
              <q-item
                v-for="pasta in pastasPublicasVisiveis"
                :key="`pasta_${pasta.id}`"
                clickable
                class="q-px-xs rounded-borders"
                @click="clicarPastaPublica(pasta)"
              >
                <q-item-section avatar>
                  <q-icon
                    :name="pasta.eh_drive ? 'add_to_drive' : 'folder'"
                    :color="pasta.eh_drive ? 'accent' : 'amber-8'"
                    size="24px"
                  />
                </q-item-section>
                <q-item-section>
                  <q-item-label class="text-weight-bold text-dark ellipsis">{{ pasta.nome }}</q-item-label>
                  <q-item-label caption>
                    {{ pasta.eh_drive ? 'Pasta Externa (Google Drive)' : 'Pasta de Documentos' }}
                  </q-item-label>
                </q-item-section>
                <q-item-section side>
                  <q-icon :name="pasta.eh_drive ? 'open_in_new' : 'chevron_right'" color="grey-7" size="18px" />
                </q-item-section>
              </q-item>

              <!-- Documentos Públicos -->
              <q-item
                v-for="doc in documentosPublicosVisiveis"
                :key="`doc_${doc.id}`"
                class="q-px-xs"
              >
                <q-item-section avatar>
                  <q-icon name="description" color="primary" size="22px" />
                </q-item-section>
                <q-item-section>
                  <q-item-label class="text-weight-medium text-dark ellipsis" :title="doc.titulo">
                    {{ doc.titulo }}
                  </q-item-label>
                  <q-item-label caption class="ellipsis">
                    {{ doc.tipo_display || doc.tipo }} • {{ formatData(doc.criado_em) }}
                  </q-item-label>
                </q-item-section>
                <q-item-section side>
                  <q-btn
                    flat
                    round
                    dense
                    color="primary"
                    icon="download"
                    size="sm"
                    :loading="baixandoDocId === doc.id"
                    @click="baixarDocumentoPublico(doc)"
                  >
                    <q-tooltip>Baixar Documento</q-tooltip>
                  </q-btn>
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
        <div v-if="lightboxFotos.length > 0" class="column items-center q-pa-md" style="max-width: 90vw; max-height: 90vh;">
          <img
            :src="lightboxFotos[fotoIndex]?.arquivo_url"
            style="max-width: 100%; max-height: 75vh; object-fit: contain; border-radius: 4px;"
          />
          <div class="text-subtitle1 text-center q-mt-sm text-white">
            {{ lightboxFotos[fotoIndex]?.legenda || 'Foto da Obra' }}
          </div>
          <div class="text-caption text-grey-4 text-center">
            {{ lightboxFotos[fotoIndex]?.origem || 'Diário de Obra' }} | {{ formatData(lightboxFotos[fotoIndex]?.data) }} ({{ fotoIndex + 1 }} de {{ lightboxFotos.length }})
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
              :disable="fotoIndex === lightboxFotos.length - 1"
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
import { useRoute } from 'vue-router'
import apiService from 'src/services/api'
import { useQuasar } from 'quasar'
import dayjs from 'dayjs'

const route = useRoute()
const $q = useQuasar()
const obraId = route.params.id

const obra = ref(null)
const fotos = ref([])
const diarios = ref([])
const limiteDiarios = ref(5)
const loading = ref(false)
const loadingFotos = ref(false)
const loadingDiarios = ref(false)
const naoEncontrada = ref(false)

const pastaPublicaAtualId = ref(null)
const baixandoDocId = ref(null)
const baixandoZip = ref(false)

const lightboxAberto = ref(false)
const lightboxFotos = ref([])
const fotoIndex = ref(0)

const visibilidadeTabs = computed(() => obra.value?.visibilidade_tabs || {})
const diariosVisiveis = computed(() => diarios.value.slice(0, limiteDiarios.value))
const pastasPublicas = computed(() => obra.value?.pastas_publicas || [])
const documentosPublicos = computed(() => obra.value?.documentos_publicos || [])

const temDocumentosPublicos = computed(() => {
  return pastasPublicas.value.length > 0 || documentosPublicos.value.length > 0
})

const pastaPublicaAtualObj = computed(() => {
  if (!pastaPublicaAtualId.value) return null
  return pastasPublicas.value.find(p => p.id === pastaPublicaAtualId.value) || null
})

const pastasPublicasVisiveis = computed(() => {
  return pastasPublicas.value.filter(p => (p.pasta_pai || null) === (pastaPublicaAtualId.value || null))
})

const documentosPublicosVisiveis = computed(() => {
  return documentosPublicos.value.filter(d => (d.pasta || null) === (pastaPublicaAtualId.value || null))
})

function clicarPastaPublica(pasta) {
  if (pasta.eh_drive && pasta.link_drive) {
    window.open(pasta.link_drive, '_blank', 'noopener,noreferrer')
  } else {
    pastaPublicaAtualId.value = pasta.id
  }
}

function voltarPastaPublica() {
  if (!pastaPublicaAtualObj.value) {
    pastaPublicaAtualId.value = null
    return
  }
  pastaPublicaAtualId.value = pastaPublicaAtualObj.value.pasta_pai || null
}

async function baixarDocumentoPublico(doc) {
  baixandoDocId.value = doc.id
  try {
    const res = await apiService.downloadDocumentoPublico(obraId, doc.id)
    const blob = new Blob([res.data], { type: res.headers?.['content-type'] || 'application/octet-stream' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', doc.nome_arquivo || doc.titulo || 'documento')
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao baixar documento público.' })
  } finally {
    baixandoDocId.value = null
  }
}

async function baixarZipPublico() {
  baixandoZip.value = true
  try {
    const res = await apiService.downloadDocumentosPublicosZip(obraId)
    const blob = new Blob([res.data], { type: 'application/zip' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    const codigo = (obra.value?.id_obra || obraId).toString().replace('/', '-')
    link.setAttribute('download', `documentos_publicos_obra_${codigo}.zip`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao baixar pacote ZIP de documentos públicos.' })
  } finally {
    baixandoZip.value = false
  }
}

async function carregarObra() {
  loading.value = true
  naoEncontrada.value = false
  try {
    const res = await apiService.getObraPublicaDetalhe(obraId)
    obra.value = res.data
  } catch (e) {
    obra.value = null
    if (e.response?.status === 404) {
      naoEncontrada.value = true
    } else {
      $q.notify({ type: 'negative', message: 'Erro ao carregar detalhes da obra pública.' })
    }
  } finally {
    loading.value = false
  }
}

async function carregarFotos() {
  if (!obra.value || !visibilidadeTabs.value.galeria) {
    fotos.value = []
    return
  }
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

async function carregarDiarios() {
  if (!obra.value || !visibilidadeTabs.value.diarios) {
    diarios.value = []
    return
  }
  loadingDiarios.value = true
  try {
    const res = await apiService.getDiariosPublicos(obraId)
    diarios.value = res.data || []
  } catch (e) {
    console.error(e)
  } finally {
    loadingDiarios.value = false
  }
}

function abrirLightbox(index) {
  lightboxFotos.value = fotos.value
  fotoIndex.value = index
  lightboxAberto.value = true
}

function abrirLightboxDiario(diario, index) {
  lightboxFotos.value = (diario.fotos || []).map(f => ({
    ...f,
    origem: `Diário #${diario.id}`,
    data: diario.data_publicacao,
  }))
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

function formatDataHora(dt) {
  if (!dt) return '-'
  return dayjs(dt).format('DD/MM/YYYY [às] HH:mm')
}

onMounted(async () => {
  await carregarObra()
  await Promise.all([carregarFotos(), carregarDiarios()])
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
.diario-item {
  border: 1px solid #e0e0e0;
}
.text-pre-line {
  white-space: pre-line;
}
</style>
