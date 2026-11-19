<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <!-- Header -->
    <div class="row items-center justify-between q-mb-lg">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round icon="arrow_back" color="primary" @click="voltar" />
        <div>
          <h1 class="text-h5 text-weight-bold text-primary q-ma-none">Diários de Obra</h1>
          <div class="text-caption text-grey-7" v-if="obra">
            [{{ obra.id_obra }}] {{ obra.nome || obra.objeto_contratado }}
          </div>
        </div>
      </div>

      <div class="row items-center q-gutter-sm">
        <q-btn
          color="secondary"
          icon="picture_as_pdf"
          label="Exportar PDF"
          unelevated
          no-caps
          @click="dialogExportarPdf = true"
        />
        <q-btn
          v-if="authStore.isEmpresa"
          color="primary"
          icon="add"
          label="Novo Diário"
          unelevated
          no-caps
          :to="obra ? `/empresa/obras/${obra.id}/diarios/publicar` : '/empresa/diarios/publicar'"
        />
        <q-btn
          outline
          color="primary"
          icon="photo_library"
          label="Galeria da Obra"
          no-caps
          :to="`/app/obras/${obraId}/galeria`"
        />
      </div>
    </div>

    <ObraTabNav :obra-id="obraId" active-tab="diarios" :obra-data="obra" />

    <!-- Modal Exportar PDF do Diário -->
    <q-dialog v-model="dialogExportarPdf">
      <q-card style="min-width: 380px;" class="card-rounded">
        <q-card-section class="row items-center q-pb-none">
          <div class="text-h6 text-primary text-weight-bold">Exportar Diário de Obra (PDF)</div>
          <q-space />
          <q-btn icon="close" flat round dense v-close-popup />
        </q-card-section>

        <q-card-section>
          <div class="text-caption text-grey-7 q-mb-md">
            Selecione o intervalo de datas para gerar o relatório oficial do Livro Diário de Obras ou deixe em branco para exportar o histórico completo.
          </div>

          <div class="row q-col-gutter-sm">
            <div class="col-6">
              <q-input
                v-model="filtroPdf.data_inicio"
                label="Data Inicial"
                type="date"
                dense
                outlined
                stack-label
              />
            </div>
            <div class="col-6">
              <q-input
                v-model="filtroPdf.data_fim"
                label="Data Final"
                type="date"
                dense
                outlined
                stack-label
              />
            </div>
          </div>
        </q-card-section>

        <q-card-actions align="right" class="q-pa-md">
          <q-btn flat label="Cancelar" color="grey-7" v-close-popup no-caps />
          <q-btn
            color="primary"
            icon="download"
            label="Gerar PDF"
            no-caps
            :loading="exportandoPdf"
            @click="exportarPdf"
          />
        </q-card-actions>
      </q-card>
    </q-dialog>

    <!-- Filtros -->
    <q-card class="card-rounded shadow-1 q-mb-lg">
      <q-card-section class="q-py-sm">
        <div class="row q-col-gutter-md items-center">
          <div class="col-12 col-sm-4 col-md-3">
            <q-input
              v-model="filtroBusca"
              dense
              outlined
              placeholder="Buscar na descrição..."
              debounce="300"
              @update:model-value="carregarDiarios"
            >
              <template v-slot:append>
                <q-icon name="search" />
              </template>
            </q-input>
          </div>

          <div class="col-6 col-sm-3 col-md-2">
            <q-select
              v-model="filtroVisto"
              dense
              outlined
              :options="[
                { label: 'Todos os Status', value: null },
                { label: 'Apenas Vistos', value: 'true' },
                { label: 'Não Vistos', value: 'false' },
              ]"
              emit-value
              map-options
              label="Visualização"
              @update:model-value="carregarDiarios"
            />
          </div>

          <div class="col-6 col-sm-3 col-md-2">
            <q-select
              v-model="filtroDiaTrabalhado"
              dense
              outlined
              :options="[
                { label: 'Todos os Dias', value: null },
                { label: 'Dia trabalhado', value: 'true' },
                { label: 'Dia não trabalhado', value: 'false' },
              ]"
              emit-value
              map-options
              label="Expediente"
              @update:model-value="carregarDiarios"
            />
          </div>

          <div class="col-6 col-sm-3 col-md-2">
            <q-input
              v-model="filtroDataInicio"
              type="date"
              dense
              outlined
              label="Data Início"
              @update:model-value="carregarDiarios"
            />
          </div>

          <div class="col-6 col-sm-3 col-md-2">
            <q-input
              v-model="filtroDataFim"
              type="date"
              dense
              outlined
              label="Data Fim"
              @update:model-value="carregarDiarios"
            />
          </div>

          <div class="col-12 col-sm-auto text-right">
            <q-btn
              flat
              dense
              color="grey-7"
              icon="clear"
              label="Limpar Filtros"
              no-caps
              @click="limparFiltros"
            />
          </div>
        </div>
      </q-card-section>
    </q-card>

    <!-- Lista de Diários (Timeline Feed) -->
    <div v-if="loading" class="text-center q-py-xl">
      <q-spinner-dots size="48px" color="primary" />
    </div>

    <div v-else-if="diarios.length === 0" class="text-center q-py-xl">
      <q-icon name="menu_book" size="64px" color="grey-4" />
      <div class="text-h6 text-grey-6 q-mt-md">Nenhum diário de obra encontrado</div>
      <div class="text-caption text-grey-5">
        {{ authStore.isEmpresa ? 'Clique no botão acima para publicar o primeiro diário.' : 'Nenhum lançamento registrado até o momento.' }}
      </div>
    </div>

    <div v-else class="q-gutter-y-md">
      <q-card
        v-for="diario in diarios"
        :key="diario.id"
        class="card-rounded shadow-1 hover-shadow transition"
      >
        <q-card-section>
          <!-- Topo do Card -->
          <div class="row items-center justify-between q-mb-sm">
            <div class="row items-center q-gutter-sm">
              <q-avatar size="36px" color="primary" text-color="white" icon="edit_note" />
              <div>
                <div class="text-subtitle1 text-weight-bold text-primary">
                  Diário #{{ diario.id }} — {{ formatDataHora(diario.data_publicacao) }}
                </div>
                <div class="text-caption text-grey-7">
                  Publicado por {{ diario.empresa_nome || 'Empresa Contratada' }}
                </div>
              </div>
            </div>

            <div class="row items-center q-gutter-xs">
              <!-- Badge de Dia Trabalhado -->
              <q-chip
                :color="diario.dia_trabalhado !== false ? 'positive' : 'negative'"
                text-color="white"
                dense
                :icon="diario.dia_trabalhado !== false ? 'check_circle' : 'event_busy'"
                class="text-weight-bold"
              >
                {{ diario.dia_trabalhado !== false ? 'Dia trabalhado' : 'Dia não trabalhado' }}
              </q-chip>
              <!-- Badge de Visto -->
              <q-chip
                v-if="diario.visto_por"
                color="accent"
                text-color="white"
                dense
                icon="verified"
                class="text-weight-bold"
              >
                Visto por {{ diario.visto_por_nome }} ({{ formatData(diario.data_visto) }})
              </q-chip>
              <q-chip
                v-else
                color="warning"
                text-color="dark"
                dense
                icon="schedule"
                class="text-weight-bold"
              >
                Pendente de Visto
              </q-chip>
            </div>
          </div>

          <!-- Condições Climáticas -->
          <div v-if="diario.clima && diario.clima.length > 0" class="row q-gutter-xs q-mb-xs">
            <q-chip
              v-for="cond in diario.clima"
              :key="cond"
              dense
              size="sm"
              color="blue-1"
              text-color="primary"
              class="text-weight-medium text-capitalize"
            >
              {{ cond }}
            </q-chip>
          </div>

          <!-- Descrição -->
          <div class="text-body1 text-grey-9 q-my-md text-pre-line">
            {{ diario.descricao }}
          </div>

          <!-- Colaboradores Presentes -->
          <div v-if="diario.colaboradores_detalhes && diario.colaboradores_detalhes.length > 0" class="q-mb-md">
            <div class="text-caption text-weight-bold text-grey-8 q-mb-xs">
              <q-icon name="groups" size="16px" class="q-mr-xs" />
              Colaboradores Presentes ({{ diario.colaboradores_detalhes.length }}):
            </div>
            <div class="row q-gutter-xs">
              <q-chip
                v-for="colab in diario.colaboradores_detalhes"
                :key="colab.id"
                dense
                color="blue-1"
                text-color="primary"
              >
                {{ colab.nome }} ({{ colab.cargo }})
              </q-chip>
            </div>
          </div>

          <!-- Thumbnails de Anexos -->
          <div v-if="diario.anexos && diario.anexos.length > 0" class="q-mb-md">
            <div class="text-caption text-weight-bold text-grey-8 q-mb-xs">
              <q-icon name="attach_file" size="16px" class="q-mr-xs" />
              Mídias e Anexos ({{ diario.anexos.length }}):
            </div>
            <div class="row q-col-gutter-sm">
              <div
                v-for="anexo in diario.anexos.slice(0, 6)"
                :key="anexo.id"
                class="col-4 col-sm-3 col-md-2"
              >
                <q-img
                  v-if="anexo.tipo === 'foto'"
                  :src="anexo.arquivo_url || anexo.arquivo"
                  ratio="1"
                  class="rounded-borders cursor-pointer"
                  @click="abrirLightbox(anexo)"
                >
                  <template v-slot:error>
                    <div class="absolute-full flex flex-center bg-grey-3 text-grey-7">
                      <q-icon name="broken_image" size="24px" />
                    </div>
                  </template>
                </q-img>
                <div
                  v-else
                  class="bg-grey-2 rounded-borders flex flex-center text-center q-pa-sm cursor-pointer"
                  style="height: 90px;"
                  @click="abrirLightbox(anexo)"
                >
                  <q-icon
                    :name="anexo.tipo === 'video' ? 'videocam' : 'audiotrack'"
                    size="32px"
                    color="primary"
                  />
                  <div class="text-caption ellipsis full-width">{{ anexo.legenda || anexo.tipo }}</div>
                </div>
              </div>
            </div>
          </div>
        </q-card-section>

        <q-separator />

        <!-- Rodapé do Card com Ações -->
        <q-card-actions align="between" class="q-px-md q-py-sm">
          <div class="row items-center q-gutter-md text-grey-7 text-caption">
            <span class="row items-center">
              <q-icon name="comment" size="16px" class="q-mr-xs" />
              {{ diario.total_comentarios || (diario.comentarios ? diario.comentarios.length : 0) }} comentários
            </span>
            <span class="row items-center">
              <q-icon name="attachment" size="16px" class="q-mr-xs" />
              {{ diario.total_anexos || (diario.anexos ? diario.anexos.length : 0) }} anexos
            </span>
          </div>

          <div class="row items-center q-gutter-xs">
            <template v-if="(authStore.isEmpresa || authStore.isProinfra) && !diario.visto_por">
              <q-btn
                flat
                dense
                round
                color="secondary"
                icon="edit"
                :to="`/empresa/obras/${obraId}/diarios/${diario.id}/editar`"
              >
                <q-tooltip>Editar Diário</q-tooltip>
              </q-btn>
              <q-btn
                flat
                dense
                round
                color="negative"
                icon="delete"
                @click="confirmarDescarteList(diario)"
              >
                <q-tooltip>Descartar Diário</q-tooltip>
              </q-btn>
            </template>

            <q-btn
              flat
              color="primary"
              label="Ver Detalhes e Comentários"
              icon-right="arrow_forward"
              no-caps
              :to="getRotaDetalhe(diario)"
            />
          </div>
        </q-card-actions>
      </q-card>
    </div>

    <!-- Lightbox Modal para Visualização de Imagem / Vídeo -->
    <q-dialog v-model="modalLightboxAberto">
      <q-card style="min-width: 320px; max-width: 90vw;" class="card-rounded">
        <q-card-section class="row items-center justify-between q-pb-none">
          <div class="text-subtitle1 text-weight-bold">
            {{ anexoSelecionado?.legenda || 'Visualização de Mídia' }}
          </div>
          <q-btn flat round dense icon="close" v-close-popup />
        </q-card-section>
        <q-card-section class="q-pa-md flex flex-center">
          <img
            v-if="anexoSelecionado?.tipo === 'foto'"
            :src="anexoSelecionado?.arquivo_url || anexoSelecionado?.arquivo"
            style="max-width: 100%; max-height: 75vh; border-radius: 4px;"
          />
          <video
            v-else-if="anexoSelecionado?.tipo === 'video'"
            controls
            style="max-width: 100%; max-height: 75vh;"
            :src="anexoSelecionado?.arquivo_url || anexoSelecionado?.arquivo"
          />
          <audio
            v-else-if="anexoSelecionado?.tipo === 'audio'"
            controls
            :src="anexoSelecionado?.arquivo_url || anexoSelecionado?.arquivo"
          />
        </q-card-section>
      </q-card>
    </q-dialog>
  </q-page>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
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
const diarios = ref([])
const loading = ref(false)

const filtroBusca = ref('')
const filtroVisto = ref(null)
const filtroDiaTrabalhado = ref(null)
const filtroDataInicio = ref('')
const filtroDataFim = ref('')

const modalLightboxAberto = ref(false)
const anexoSelecionado = ref(null)

const dialogExportarPdf = ref(false)
const exportandoPdf = ref(false)
const filtroPdf = ref({
  data_inicio: '',
  data_fim: '',
})

async function exportarPdf() {
  if (!obraId.value) return
  exportandoPdf.value = true
  try {
    const params = {}
    if (filtroPdf.value.data_inicio) params.data_inicio = filtroPdf.value.data_inicio
    if (filtroPdf.value.data_fim) params.data_fim = filtroPdf.value.data_fim
    params.download = true

    const res = await apiService.getRelatorioDiarioObra(obraId.value, params)
    const blob = new Blob([res.data], { type: 'application/pdf' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `diario_obras_${obra.value?.id_obra?.replace('/', '_') || obraId.value}.pdf`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)

    dialogExportarPdf.value = false
    $q.notify({ type: 'positive', message: 'Relatório PDF gerado com sucesso!' })
  } catch (err) {
    $q.notify({ type: 'negative', message: 'Erro ao gerar relatório em PDF do diário.' })
  } finally {
    exportandoPdf.value = false
  }
}

async function carregarObra() {
  if (!obraId.value) return
  try {
    const res = await apiService.getObra(obraId.value)
    obra.value = res.data
  } catch (err) {
    console.error(err)
  }
}

async function carregarDiarios() {
  loading.value = true
  try {
    const params = {}
    if (obraId.value) params.obra = obraId.value
    if (filtroBusca.value) params.q = filtroBusca.value
    if (filtroVisto.value !== null) params.visto = filtroVisto.value
    if (filtroDiaTrabalhado.value !== null) params.dia_trabalhado = filtroDiaTrabalhado.value
    if (filtroDataInicio.value) params.data_inicio = filtroDataInicio.value
    if (filtroDataFim.value) params.data_fim = filtroDataFim.value

    const res = await apiService.getDiarios(params)
    diarios.value = res.data.results || res.data || []
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar diários de obra.' })
  } finally {
    loading.value = false
  }
}

function limparFiltros() {
  filtroBusca.value = ''
  filtroVisto.value = null
  filtroDiaTrabalhado.value = null
  filtroDataInicio.value = ''
  filtroDataFim.value = ''
  carregarDiarios()
}

function abrirLightbox(anexo) {
  anexoSelecionado.value = anexo
  modalLightboxAberto.value = true
}

function getRotaDetalhe(diario) {
  if (authStore.isProinfra) return `/admin/obras/${diario.obra}/diarios/${diario.id}`
  if (authStore.isEngenheiro) return `/engenheiro/obras/${diario.obra}/diarios/${diario.id}`
  return `/empresa/obras/${diario.obra}/diarios/${diario.id}`
}

function confirmarDescarteList(diario) {
  $q.dialog({
    title: 'Descartar Diário de Obra',
    message: `Tem certeza que deseja descartar o Diário #${diario.id}? Todos os dados e anexos serão perdidos permanentemente.`,
    cancel: { label: 'Cancelar', flat: true },
    ok: { label: 'Descartar Diário', color: 'negative' },
    persistent: true,
  }).onOk(async () => {
    try {
      await apiService.deleteDiario(diario.id)
      $q.notify({ type: 'positive', message: 'Diário de obra descartado com sucesso.' })
      await carregarDiarios()
    } catch (e) {
      $q.notify({ type: 'negative', message: 'Erro ao descartar diário de obra.' })
    }
  })
}

function voltar() {
  if (obraId.value) {
    if (authStore.isProinfra) router.push(`/admin/obras/${obraId.value}`)
    else if (authStore.isEngenheiro) router.push('/engenheiro/obras')
    else router.push('/empresa/obras')
  } else {
    router.back()
  }
}

function formatData(dataStr) {
  if (!dataStr) return ''
  const d = new Date(dataStr)
  return d.toLocaleDateString('pt-BR')
}

function formatDataHora(dataStr) {
  if (!dataStr) return ''
  const d = new Date(dataStr)
  return `${d.toLocaleDateString('pt-BR')} às ${d.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })}`
}

onMounted(async () => {
  await carregarObra()
  await carregarDiarios()
})
</script>

<style scoped>
.text-pre-line {
  white-space: pre-line;
}
.hover-shadow:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1) !important;
}
</style>
