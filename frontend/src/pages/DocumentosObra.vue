<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <!-- Header -->
    <div class="row items-center justify-between q-mb-lg">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round icon="arrow_back" color="primary" @click="voltar" />
        <div>
          <h1 class="text-h5 text-weight-bold text-primary q-ma-none">Documentos da Obra</h1>
          <div class="text-caption text-grey-7" v-if="obra">
            [{{ obra.id_obra }}] {{ obra.nome || obra.objeto_contratado }}
          </div>
        </div>
      </div>

      <div class="row items-center q-gutter-sm" v-if="podeAdicionarDocumento">
        <q-btn
          color="primary"
          icon="upload_file"
          label="Adicionar Documento"
          unelevated
          no-caps
          @click="abrirModalUpload"
        />
      </div>
    </div>

    <!-- Filtros -->
    <q-card class="card-rounded shadow-1 q-mb-lg">
      <q-card-section class="q-py-sm">
        <div class="row q-col-gutter-md items-center">
          <div class="col-12 col-sm-4 col-md-3">
            <q-select
              v-model="filtroTipo"
              dense
              outlined
              :options="[
                { label: 'Todos os Tipos', value: null },
                { label: 'Contrato', value: 'contrato' },
                { label: 'Termo Aditivo', value: 'aditivo' },
                { label: 'Projeto / Desenho', value: 'projeto' },
                { label: 'Outro', value: 'outro' },
              ]"
              emit-value
              map-options
              label="Filtrar por Tipo"
              @update:model-value="carregarDocumentos"
            />
          </div>
        </div>
      </q-card-section>
    </q-card>

    <!-- Lista de Documentos -->
    <div v-if="loading" class="text-center q-py-xl">
      <q-spinner-dots size="48px" color="primary" />
    </div>

    <div v-else-if="documentos.length === 0" class="text-center q-py-xl">
      <q-icon name="folder_open" size="64px" color="grey-4" />
      <div class="text-h6 text-grey-6 q-mt-md">Nenhum documento cadastrado nesta obra</div>
      <div class="text-caption text-grey-5">
        Contratos, aditivos e projetos técnicos serão listados aqui.
      </div>
    </div>

    <div v-else class="row q-col-gutter-md">
      <div
        v-for="doc in documentos"
        :key="doc.id"
        class="col-12 col-sm-6 col-md-4"
      >
        <q-card class="card-rounded shadow-1 hover-shadow transition">
          <q-card-section>
            <div class="row items-center justify-between q-mb-sm">
              <q-badge :color="getTipoColor(doc.tipo)" class="text-caption">
                {{ doc.tipo_display || doc.tipo }}
              </q-badge>
              <div class="text-caption text-grey-6">{{ formatData(doc.criado_em) }}</div>
            </div>

            <div class="row items-center q-gutter-sm q-mb-md">
              <q-icon :name="getTipoIcon(doc.tipo)" size="36px" color="primary" />
              <div class="col ellipsis">
                <div class="text-subtitle2 text-weight-bold text-grey-9 ellipsis" :title="doc.titulo">
                  {{ doc.titulo }}
                </div>
                <div class="text-caption text-grey-6" v-if="doc.criado_por_nome">
                  Por: {{ doc.criado_por_nome }}
                </div>
              </div>
            </div>

            <q-separator />

            <div class="row items-center justify-between q-pt-sm">
              <q-btn
                flat
                dense
                color="primary"
                icon="download"
                label="Baixar Arquivo"
                no-caps
                type="a"
                :href="doc.arquivo_url || doc.arquivo"
                target="_blank"
              />

              <q-btn
                v-if="podeAdicionarDocumento"
                flat
                dense
                round
                color="negative"
                icon="delete"
                size="sm"
                @click="removerDocumento(doc)"
              >
                <q-tooltip>Remover Documento</q-tooltip>
              </q-btn>
            </div>
          </q-card-section>
        </q-card>
      </div>
    </div>

    <!-- Modal de Upload de Novo Documento -->
    <q-dialog v-model="modalUploadAberto">
      <q-card style="min-width: 400px; max-width: 500px;" class="card-rounded">
        <q-form @submit.prevent="enviarDocumento">
          <q-card-section class="row items-center justify-between">
            <div class="text-subtitle1 text-weight-bold text-primary">Adicionar Documento à Obra</div>
            <q-btn flat round dense icon="close" v-close-popup />
          </q-card-section>
          <q-separator />

          <q-card-section class="q-gutter-y-md">
            <q-input
              v-model="novoDoc.titulo"
              label="Título do Documento *"
              outlined
              dense
              :rules="[val => !!val || 'O título é obrigatório']"
            />

            <q-select
              v-model="novoDoc.tipo"
              label="Tipo de Documento *"
              outlined
              dense
              :options="[
                { label: 'Contrato', value: 'contrato' },
                { label: 'Termo Aditivo', value: 'aditivo' },
                { label: 'Projeto / Desenho Técnico', value: 'projeto' },
                { label: 'Outro', value: 'outro' },
              ]"
              emit-value
              map-options
              :rules="[val => !!val || 'Selecione o tipo']"
            />

            <q-file
              v-model="novoDoc.arquivo"
              label="Selecione o Arquivo (PDF, Imagem, etc.) *"
              outlined
              dense
              :rules="[val => !!val || 'O arquivo é obrigatório']"
            >
              <template v-slot:prepend>
                <q-icon name="attach_file" />
              </template>
            </q-file>
          </q-card-section>

          <q-card-actions align="right" class="q-pa-md">
            <q-btn flat label="Cancelar" v-close-popup no-caps />
            <q-btn
              type="submit"
              color="primary"
              label="Enviar Documento"
              unelevated
              no-caps
              :loading="salvando"
            />
          </q-card-actions>
        </q-form>
      </q-card>
    </q-dialog>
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
const obra = ref(null)
const documentos = ref([])
const loading = ref(false)
const filtroTipo = ref(null)

const modalUploadAberto = ref(false)
const salvando = ref(false)
const novoDoc = ref({
  titulo: '',
  tipo: 'contrato',
  arquivo: null,
})

const podeAdicionarDocumento = computed(() => {
  return authStore.isEngenheiro || authStore.isProinfra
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

async function carregarDocumentos() {
  if (!obraId.value) return
  loading.value = true
  try {
    const params = { obra: obraId.value }
    if (filtroTipo.value) params.tipo = filtroTipo.value

    const res = await apiService.getDocumentosObra(params)
    documentos.value = res.data.results || res.data || []
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar documentos da obra.' })
  } finally {
    loading.value = false
  }
}

function abrirModalUpload() {
  novoDoc.value = {
    titulo: '',
    tipo: 'contrato',
    arquivo: null,
  }
  modalUploadAberto.value = true
}

async function enviarDocumento() {
  if (!novoDoc.value.titulo || !novoDoc.value.arquivo) return

  salvando.value = true
  try {
    const formData = new FormData()
    formData.append('obra', obra.value.id)
    formData.append('titulo', novoDoc.value.titulo)
    formData.append('tipo', novoDoc.value.tipo)
    formData.append('arquivo', novoDoc.value.arquivo)

    await apiService.createDocumentoObra(formData)
    $q.notify({ type: 'positive', message: 'Documento anexado com sucesso!' })
    modalUploadAberto.value = false
    await carregarDocumentos()
  } catch (e) {
    $q.notify({
      type: 'negative',
      message: e.response?.data?.erro || e.response?.data?.detail || 'Erro ao enviar documento.',
    })
  } finally {
    salvando.value = false
  }
}

function removerDocumento(doc) {
  $q.dialog({
    title: 'Remover Documento',
    message: `Confirma a remoção do documento "${doc.titulo}"?`,
    cancel: { label: 'Cancelar', flat: true },
    ok: { label: 'Remover', color: 'negative' },
    persistent: true,
  }).onOk(async () => {
    try {
      await apiService.deleteDocumentoObra(doc.id)
      $q.notify({ type: 'positive', message: 'Documento removido com sucesso.' })
      await carregarDocumentos()
    } catch (e) {
      $q.notify({ type: 'negative', message: 'Erro ao remover documento.' })
    }
  })
}

function getTipoColor(tipo) {
  const map = { contrato: 'primary', aditivo: 'secondary', projeto: 'accent', outro: 'grey-8' }
  return map[tipo] || 'grey'
}

function getTipoIcon(tipo) {
  const map = {
    contrato: 'gavel',
    aditivo: 'post_add',
    projeto: 'architecture',
    outro: 'description',
  }
  return map[tipo] || 'description'
}

function voltar() {
  router.back()
}

function formatData(dataStr) {
  if (!dataStr) return ''
  const d = new Date(dataStr)
  return d.toLocaleDateString('pt-BR')
}

onMounted(async () => {
  await carregarObra()
  await carregarDocumentos()
})
</script>

<style scoped>
.hover-shadow:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1) !important;
}
</style>
