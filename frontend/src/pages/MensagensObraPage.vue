<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <!-- Header -->
    <div class="row items-center justify-between q-mb-lg">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round icon="arrow_back" color="primary" @click="voltar" />
        <div>
          <h1 class="text-h5 text-weight-bold text-primary q-ma-none">Mensagens e Avisos da Obra</h1>
          <div class="text-caption text-grey-7" v-if="obra">
            [{{ obra.id_obra }}] {{ obra.nome || obra.objeto_contratado }}
          </div>
        </div>
      </div>

      <q-btn
        flat
        icon="refresh"
        label="Atualizar Conversas"
        color="primary"
        no-caps
        :loading="loading"
        @click="carregarMensagens"
      />
    </div>

    <ObraTabNav :obra-id="obraId" active-tab="mensagens" :obra-data="obra" />

    <div class="row q-col-gutter-lg">
      <!-- Canal 1: Somente Fiscais (exclusivo Engenheiros / PROINFRA) -->
      <div v-if="podeVerCanalFiscais" class="col-12 col-lg-6">
        <q-card class="card-rounded shadow-1 full-height column">
          <q-card-section class="bg-primary text-white row items-center justify-between">
            <div class="row items-center q-gutter-sm">
              <q-icon name="lock" size="22px" />
              <div>
                <div class="text-subtitle1 text-weight-bold">Somente Fiscais</div>
                <div class="text-caption text-blue-2">Canal interno exclusivo da fiscalização e administração</div>
              </div>
            </div>
            <div class="row items-center q-gutter-xs">
              <q-badge color="blue-9" text-color="white" class="text-weight-bold">
                {{ mensagensFiscais.length }} msg(s)
              </q-badge>
              <q-btn
                flat
                dense
                size="sm"
                icon="picture_as_pdf"
                label="Exportar PDF"
                color="white"
                no-caps
                :loading="exportandoCanal === 'fiscais'"
                :disable="mensagensFiscais.length === 0"
                @click="exportarPdfMensagens('fiscais')"
              >
                <q-tooltip>Exportar transcrição em PDF</q-tooltip>
              </q-btn>
            </div>
          </q-card-section>

          <q-separator />

          <q-card-section ref="scrollFiscaisRef" class="col chat-scroll bg-grey-1 q-pa-md">
            <div v-if="loading && mensagensFiscais.length === 0" class="text-center q-py-xl">
              <q-spinner-dots size="36px" color="primary" />
            </div>
            <div v-else-if="mensagensFiscais.length === 0" class="text-center text-grey-6 q-py-xl">
              <q-icon name="forum" size="48px" color="grey-4" class="q-mb-sm" />
              <div>Nenhuma mensagem interna entre os fiscais ainda.</div>
            </div>
            <div v-else class="q-gutter-y-sm">
              <div
                v-for="msg in mensagensFiscais"
                :key="msg.id"
                class="row"
                :class="ehMinhaMensagem(msg) ? 'justify-end' : 'justify-start'"
              >
                <div
                  class="chat-bubble q-pa-sm rounded-borders shadow-1"
                  :class="ehMinhaMensagem(msg) ? 'bg-blue-1 text-dark' : 'bg-white text-dark'"
                >
                  <div class="row items-center justify-between q-gutter-sm q-mb-xs">
                    <div class="row items-center q-gutter-xs">
                      <span class="text-caption text-weight-bold text-primary">{{ msg.autor_nome }}</span>
                      <q-badge dense color="indigo-1" text-color="indigo-9" style="font-size: 10px;">
                        {{ msg.autor_cargo || msg.autor_tipo }}
                      </q-badge>
                    </div>
                    <q-btn
                      v-if="podeExcluirMensagem(msg)"
                      flat
                      dense
                      round
                      size="xs"
                      icon="delete"
                      color="grey-6"
                      @click="confirmarExcluirMensagem(msg)"
                    >
                      <q-tooltip>Excluir mensagem</q-tooltip>
                    </q-btn>
                  </div>
                  <div class="text-body2" style="white-space: pre-wrap;">{{ msg.texto }}</div>
                  <div class="text-right text-grey-6 q-mt-xs" style="font-size: 10px;">
                    {{ formatDataHora(msg.criado_em) }}
                  </div>
                </div>
              </div>
            </div>
          </q-card-section>

          <q-separator />

          <q-card-section class="bg-white">
            <div v-if="!podeEnviar" class="text-caption text-grey-6 text-center q-py-xs">
              Somente fiscais vinculados à obra ou administradores podem enviar mensagens aqui.
            </div>
            <div v-else class="row q-col-gutter-sm items-end">
              <div class="col">
                <q-input
                  v-model="textoFiscais"
                  type="textarea"
                  autogrow
                  outlined
                  dense
                  placeholder="Escreva um aviso ou mensagem interna para os fiscais..."
                  @keydown.enter.exact.prevent="enviarMensagem('fiscais')"
                />
              </div>
              <div class="col-auto">
                <q-btn
                  color="primary"
                  icon="send"
                  label="Enviar"
                  unelevated
                  no-caps
                  :loading="enviandoCanal === 'fiscais'"
                  :disable="!textoFiscais.trim()"
                  @click="enviarMensagem('fiscais')"
                />
              </div>
            </div>
          </q-card-section>
        </q-card>
      </div>

      <!-- Canal 2: Fiscais e Empresa -->
      <div :class="podeVerCanalFiscais ? 'col-12 col-lg-6' : 'col-12'">
        <q-card class="card-rounded shadow-1 full-height column">
          <q-card-section class="bg-secondary text-white row items-center justify-between">
            <div class="row items-center q-gutter-sm">
              <q-icon name="groups" size="22px" />
              <div>
                <div class="text-subtitle1 text-weight-bold">Fiscais e Empresa</div>
                <div class="text-caption text-blue-1">Comunicação direta entre a fiscalização e a contratada</div>
              </div>
            </div>
            <div class="row items-center q-gutter-xs">
              <q-badge color="light-blue-10" text-color="white" class="text-weight-bold">
                {{ mensagensEmpresa.length }} msg(s)
              </q-badge>
              <q-btn
                flat
                dense
                size="sm"
                icon="picture_as_pdf"
                label="Exportar PDF"
                color="white"
                no-caps
                :loading="exportandoCanal === 'empresa'"
                :disable="mensagensEmpresa.length === 0"
                @click="exportarPdfMensagens('empresa')"
              >
                <q-tooltip>Exportar transcrição em PDF</q-tooltip>
              </q-btn>
            </div>
          </q-card-section>

          <q-separator />

          <q-card-section ref="scrollEmpresaRef" class="col chat-scroll bg-grey-1 q-pa-md">
            <div v-if="loading && mensagensEmpresa.length === 0" class="text-center q-py-xl">
              <q-spinner-dots size="36px" color="secondary" />
            </div>
            <div v-else-if="mensagensEmpresa.length === 0" class="text-center text-grey-6 q-py-xl">
              <q-icon name="chat_bubble_outline" size="48px" color="grey-4" class="q-mb-sm" />
              <div>Nenhuma mensagem trocada entre fiscais e empresa ainda.</div>
            </div>
            <div v-else class="q-gutter-y-sm">
              <div
                v-for="msg in mensagensEmpresa"
                :key="msg.id"
                class="row"
                :class="ehMinhaMensagem(msg) ? 'justify-end' : 'justify-start'"
              >
                <div
                  class="chat-bubble q-pa-sm rounded-borders shadow-1"
                  :class="ehMinhaMensagem(msg) ? 'bg-teal-1 text-dark' : 'bg-white text-dark'"
                >
                  <div class="row items-center justify-between q-gutter-sm q-mb-xs">
                    <div class="row items-center q-gutter-xs">
                      <span class="text-caption text-weight-bold text-secondary">{{ msg.autor_nome }}</span>
                      <q-badge
                        dense
                        :color="msg.autor_tipo === 'empresa' ? 'amber-2' : 'blue-1'"
                        :text-color="msg.autor_tipo === 'empresa' ? 'brown-9' : 'primary'"
                        style="font-size: 10px;"
                      >
                        {{ msg.autor_cargo || msg.autor_tipo }}
                      </q-badge>
                    </div>
                    <q-btn
                      v-if="podeExcluirMensagem(msg)"
                      flat
                      dense
                      round
                      size="xs"
                      icon="delete"
                      color="grey-6"
                      @click="confirmarExcluirMensagem(msg)"
                    >
                      <q-tooltip>Excluir mensagem</q-tooltip>
                    </q-btn>
                  </div>
                  <div class="text-body2" style="white-space: pre-wrap;">{{ msg.texto }}</div>
                  <div class="text-right text-grey-6 q-mt-xs" style="font-size: 10px;">
                    {{ formatDataHora(msg.criado_em) }}
                  </div>
                </div>
              </div>
            </div>
          </q-card-section>

          <q-separator />

          <q-card-section class="bg-white">
            <div v-if="!podeEnviar" class="text-caption text-grey-6 text-center q-py-xs">
              Somente a empresa contratada, fiscais vinculados ou administradores podem enviar mensagens aqui.
            </div>
            <div v-else class="row q-col-gutter-sm items-end">
              <div class="col">
                <q-input
                  v-model="textoEmpresa"
                  type="textarea"
                  autogrow
                  outlined
                  dense
                  placeholder="Escreva uma mensagem para o canal Fiscais e Empresa..."
                  @keydown.enter.exact.prevent="enviarMensagem('empresa')"
                />
              </div>
              <div class="col-auto">
                <q-btn
                  color="secondary"
                  icon="send"
                  label="Enviar"
                  unelevated
                  no-caps
                  :loading="enviandoCanal === 'empresa'"
                  :disable="!textoEmpresa.trim()"
                  @click="enviarMensagem('empresa')"
                />
              </div>
            </div>
          </q-card-section>
        </q-card>
      </div>
    </div>
  </q-page>
</template>

<script setup>
import { ref, computed, nextTick, onMounted, onUnmounted } from 'vue'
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
const mensagens = ref([])
const loading = ref(false)
const enviandoCanal = ref(null)
const exportandoCanal = ref(null)
const textoFiscais = ref('')
const textoEmpresa = ref('')
const scrollFiscaisRef = ref(null)
const scrollEmpresaRef = ref(null)
let pollingTimer = null

const podeVerCanalFiscais = computed(() => authStore.isProinfra || authStore.isEngenheiro)

const podeEnviar = computed(() => {
  if (authStore.isProinfra) return true
  if (authStore.isEmpresa) return true
  if (authStore.isEngenheiro) return !!obra.value?.is_vinculado
  return false
})

const mensagensFiscais = computed(() => mensagens.value.filter(m => m.canal === 'fiscais'))
const mensagensEmpresa = computed(() => mensagens.value.filter(m => m.canal === 'empresa'))

function ehMinhaMensagem(msg) {
  return msg.autor === authStore.user?.id
}

function podeExcluirMensagem(msg) {
  return authStore.isProinfra || ehMinhaMensagem(msg)
}

function scrollParaFinal() {
  nextTick(() => {
    if (scrollFiscaisRef.value?.$el) {
      scrollFiscaisRef.value.$el.scrollTop = scrollFiscaisRef.value.$el.scrollHeight
    }
    if (scrollEmpresaRef.value?.$el) {
      scrollEmpresaRef.value.$el.scrollTop = scrollEmpresaRef.value.$el.scrollHeight
    }
  })
}

async function carregarObra() {
  if (!obraId.value) return
  try {
    const res = await apiService.getObra(obraId.value)
    obra.value = res.data
  } catch (e) {
    console.error(e)
  }
}

async function carregarMensagens(silencioso = false) {
  if (!obraId.value) return
  if (!silencioso) loading.value = true
  try {
    const res = await apiService.getMensagensObra({ obra: obraId.value })
    const lista = Array.isArray(res.data) ? res.data : (res.data?.results || [])
    const mudouQuantidade = lista.length !== mensagens.value.length
    mensagens.value = lista
    if (!silencioso || mudouQuantidade) {
      scrollParaFinal()
    }
  } catch (e) {
    if (!silencioso) {
      $q.notify({ type: 'negative', message: 'Erro ao carregar mensagens da obra.' })
    }
  } finally {
    if (!silencioso) loading.value = false
  }
}

async function enviarMensagem(canal) {
  const texto = (canal === 'fiscais' ? textoFiscais.value : textoEmpresa.value).trim()
  if (!texto || !obra.value?.id) return
  enviandoCanal.value = canal
  try {
    await apiService.createMensagemObra({
      obra: obra.value.id,
      canal,
      texto,
    })
    if (canal === 'fiscais') textoFiscais.value = ''
    else textoEmpresa.value = ''
    await carregarMensagens(true)
    scrollParaFinal()
  } catch (e) {
    $q.notify({
      type: 'negative',
      message: e.response?.data?.detail || e.response?.data?.texto?.[0] || 'Erro ao enviar mensagem.',
    })
  } finally {
    enviandoCanal.value = null
  }
}

function confirmarExcluirMensagem(msg) {
  $q.dialog({
    title: 'Excluir Mensagem',
    message: 'Deseja excluir esta mensagem permanentemente?',
    cancel: { label: 'Cancelar', flat: true },
    ok: { label: 'Excluir', color: 'negative' },
    persistent: true,
  }).onOk(async () => {
    try {
      await apiService.deleteMensagemObra(msg.id)
      mensagens.value = mensagens.value.filter(m => m.id !== msg.id)
      $q.notify({ type: 'positive', message: 'Mensagem excluída.' })
    } catch (e) {
      $q.notify({ type: 'negative', message: e.response?.data?.detail || 'Erro ao excluir mensagem.' })
    }
  })
}

async function exportarPdfMensagens(canal) {
  if (!obra.value?.id) return
  exportandoCanal.value = canal
  try {
    const res = await apiService.getRelatorioMensagensObra(obra.value.id, {
      canal,
      download: true,
    })
    const blob = new Blob([res.data], { type: 'application/pdf' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    const idLimpo = (obra.value.id_obra || String(obra.value.id)).replace(/\//g, '_')
    link.href = url
    link.setAttribute('download', `mensagens_${canal}_${idLimpo}.pdf`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  } catch (e) {
    $q.notify({
      type: 'negative',
      message: 'Erro ao exportar transcrição de mensagens em PDF.',
    })
  } finally {
    exportandoCanal.value = null
  }
}

function voltar() {
  router.back()
}

function formatDataHora(dataStr) {
  if (!dataStr) return ''
  return new Date(dataStr).toLocaleString('pt-BR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

onMounted(async () => {
  await carregarObra()
  await carregarMensagens()
  pollingTimer = setInterval(() => {
    carregarMensagens(true)
  }, 15000)
})

onUnmounted(() => {
  if (pollingTimer) clearInterval(pollingTimer)
})
</script>

<style scoped>
.card-rounded {
  border-radius: 6px;
}
.chat-scroll {
  min-height: 360px;
  max-height: 520px;
  overflow-y: auto;
}
.chat-bubble {
  max-width: 85%;
  min-width: 180px;
}
</style>
