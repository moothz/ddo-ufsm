<template>
  <q-page class="q-pa-md q-pa-md-lg" v-if="diario">
    <!-- Header e Ações -->
    <div class="row items-center justify-between q-mb-lg">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round icon="arrow_back" color="primary" @click="voltar" />
        <div>
          <div class="row items-center q-gutter-sm">
            <h1 class="text-h5 text-weight-bold text-primary q-ma-none">
              Diário de Obra #{{ diario.id }}
            </h1>
            <q-chip
              :color="diario.dia_trabalhado !== false ? 'positive' : 'negative'"
              text-color="white"
              dense
              :icon="diario.dia_trabalhado !== false ? 'check_circle' : 'event_busy'"
              class="text-weight-bold"
            >
              {{ diario.dia_trabalhado !== false ? 'Dia trabalhado' : 'Dia não trabalhado' }}
            </q-chip>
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
          <div class="text-caption text-grey-7">
            Obra: [{{ diario.obra_id_formatado }}] {{ diario.obra_nome }} | Publicado em {{ formatDataHora(diario.data_publicacao) }}
          </div>
        </div>
      </div>

      <div class="row items-center q-gutter-sm">
        <!-- Ações da Empresa quando pendente de visto -->
        <template v-if="podeEditarDescartar">
          <q-btn
            outline
            color="secondary"
            icon="edit"
            label="Editar Diário"
            no-caps
            :to="`/empresa/obras/${diario.obra}/diarios/${diario.id}/editar`"
          />
          <q-btn
            outline
            color="negative"
            icon="delete"
            label="Descartar"
            no-caps
            @click="confirmarDescarte"
          />
        </template>

        <!-- Ação Engenheiro/PROINFRA: Toggle Visibilidade Pública do Diário -->
        <q-btn
          v-if="podeMarcarVisto"
          :color="diario.publico !== false ? 'positive' : 'grey-7'"
          :outline="diario.publico === false"
          :unelevated="diario.publico !== false"
          :icon="diario.publico !== false ? 'visibility' : 'visibility_off'"
          :label="diario.publico !== false ? 'Diário Público' : 'Diário Privado'"
          no-caps
          :loading="alternandoVisibilidade"
          @click="alternarVisibilidadeDiario"
        >
          <q-tooltip>
            {{ diario.publico !== false ? 'Visível no portal público quando a aba Diários está pública (clique para ocultar)' : 'Oculto no portal público (clique para exibir)' }}
          </q-tooltip>
        </q-btn>

        <!-- Ação Engenheiro: Marcar como Visto -->
        <q-btn
          v-if="podeMarcarVisto"
          color="accent"
          icon="verified"
          :label="diario.visto_por ? 'Atualizar Visto' : 'Marcar como Visto'"
          unelevated
          no-caps
          :loading="marcandoVisto"
          @click="marcarVisto"
        />
        <q-btn
          outline
          color="primary"
          icon="menu_book"
          label="Todos os Diários"
          no-caps
          @click="voltar"
        />
      </div>
    </div>

    <!-- Conteúdo Principal -->
    <div class="row q-col-gutter-lg">
      <!-- Coluna Esquerda: Descrição, Colaboradores e Anexos -->
      <div class="col-12 col-lg-8">
        <!-- Card Condições Climáticas -->
        <q-card v-if="diario.clima && diario.clima.length > 0" class="card-rounded shadow-1 q-mb-lg">
          <q-card-section class="q-py-sm">
            <div class="row items-center justify-between">
              <div class="text-subtitle2 text-weight-bold text-primary row items-center q-gutter-xs">
                <q-icon name="wb_sunny" size="20px" />
                <span>Condições Climáticas Registradas</span>
              </div>
              <div class="row q-gutter-xs">
                <q-chip
                  v-for="cond in diario.clima"
                  :key="cond"
                  dense
                  color="blue-1"
                  text-color="primary"
                  class="text-weight-bold text-capitalize"
                >
                  <q-icon :name="getClimaIcon(cond)" size="14px" class="q-mr-xs" />
                  {{ cond }}
                </q-chip>
              </div>
            </div>
          </q-card-section>
        </q-card>

        <!-- Card Descrição das Atividades -->
        <q-card class="card-rounded shadow-1 q-mb-lg">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
              <q-icon name="description" size="22px" />
              <span>Descrição dos Serviços e Atividades do Dia</span>
            </div>
          </q-card-section>
          <q-separator />
          <q-card-section class="text-body1 text-grey-9 text-pre-line q-py-md">
            {{ diario.descricao }}
          </q-card-section>
        </q-card>

        <!-- Card Colaboradores Presentes -->
        <q-card class="card-rounded shadow-1 q-mb-lg">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
              <q-icon name="groups" size="22px" />
              <span>Mão de Obra e Colaboradores Presentes</span>
            </div>
          </q-card-section>
          <q-separator />
          <q-card-section>
            <div v-if="diario.colaboradores_detalhes && diario.colaboradores_detalhes.length > 0" class="row q-gutter-sm">
              <q-chip
                v-for="colab in diario.colaboradores_detalhes"
                :key="colab.id"
                color="blue-1"
                text-color="primary"
                icon="person"
              >
                <span class="text-weight-bold q-mr-xs">{{ colab.nome }}</span>
                <span class="text-caption text-grey-7">({{ colab.cargo }})</span>
              </q-chip>
            </div>
            <div v-else class="text-grey-6 text-center q-py-md">
              Nenhum colaborador registrado nominalmente neste lançamento.
            </div>
          </q-card-section>
        </q-card>

        <!-- Card Mídias e Anexos -->
        <q-card class="card-rounded shadow-1">
          <q-card-section class="row items-center justify-between">
            <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
              <q-icon name="photo_camera" size="22px" />
              <span>Fotos, Vídeos e Áudios</span>
            </div>
            <div class="text-caption text-grey-7">
              {{ diario.anexos ? diario.anexos.length : 0 }} anexo(s)
            </div>
          </q-card-section>
          <q-separator />
          <q-card-section>
            <div v-if="diario.anexos && diario.anexos.length > 0" class="row q-col-gutter-md">
              <div
                v-for="anexo in diario.anexos"
                :key="anexo.id"
                class="col-12 col-sm-6 col-md-4"
              >
                <q-card class="card-rounded shadow-1 overflow-hidden">
                  <q-img
                    v-if="anexo.tipo === 'foto'"
                    :src="anexo.arquivo_url || anexo.arquivo"
                    ratio="1.3"
                    class="cursor-pointer"
                    @click="abrirLightbox(anexo)"
                  >
                    <div class="absolute-bottom text-subtitle2 ellipsis">
                      {{ anexo.legenda || 'Foto do Diário' }}
                    </div>
                  </q-img>

                  <div v-else-if="anexo.tipo === 'video'" class="q-pa-sm bg-grey-2 text-center">
                    <video
                      controls
                      style="max-width: 100%; max-height: 180px; border-radius: 4px;"
                      :src="anexo.arquivo_url || anexo.arquivo"
                    />
                    <div class="text-caption text-grey-8 q-mt-xs ellipsis">{{ anexo.legenda || 'Vídeo' }}</div>
                  </div>

                  <div v-else-if="anexo.tipo === 'audio'" class="q-pa-md bg-grey-2 text-center">
                    <q-icon name="audiotrack" size="36px" color="primary" class="q-mb-xs" />
                    <audio
                      controls
                      style="width: 100%;"
                      :src="anexo.arquivo_url || anexo.arquivo"
                    />
                    <div class="text-caption text-grey-8 q-mt-xs">{{ anexo.legenda || 'Áudio explicativo' }}</div>
                  </div>

                  <q-card-actions align="between" class="q-pa-xs">
                    <q-badge :color="anexo.publico ? 'positive' : 'grey-7'" dense>
                      {{ anexo.publico ? 'Público' : 'Privado' }}
                    </q-badge>
                    <q-btn
                      flat
                      round
                      dense
                      size="sm"
                      icon="open_in_new"
                      color="primary"
                      @click="abrirLightbox(anexo)"
                    >
                      <q-tooltip>Visualizar em Tela Cheia</q-tooltip>
                    </q-btn>
                  </q-card-actions>
                </q-card>
              </div>
            </div>
            <div v-else class="text-grey-6 text-center q-py-md">
              Nenhuma mídia anexada a este diário.
            </div>
          </q-card-section>
        </q-card>
      </div>

      <!-- Coluna Direita: Fiscalização e Comentários -->
      <div class="col-12 col-lg-4">
        <!-- Card Dados da Empresa e Fiscalização -->
        <q-card class="card-rounded shadow-1 q-mb-lg">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
              <q-icon name="info" size="22px" />
              <span>Informações do Registro</span>
            </div>
          </q-card-section>
          <q-separator />
          <q-card-section class="q-gutter-xs text-body2">
            <div><span class="text-weight-bold text-grey-8">Empresa: </span>{{ diario.empresa_nome }}</div>
            <div><span class="text-weight-bold text-grey-8">Publicação: </span>{{ formatDataHora(diario.data_publicacao) }}</div>
            <div>
              <span class="text-weight-bold text-grey-8">Expediente: </span>
              <span :class="diario.dia_trabalhado !== false ? 'text-positive text-weight-bold' : 'text-negative text-weight-bold'">
                {{ diario.dia_trabalhado !== false ? 'Dia trabalhado' : 'Dia não trabalhado' }}
              </span>
            </div>
            <div>
              <span class="text-weight-bold text-grey-8">Status do Visto: </span>
              <span v-if="diario.visto_por" class="text-accent text-weight-bold">
                Visto por {{ diario.visto_por_nome }} em {{ formatDataHora(diario.data_visto) }}
              </span>
              <span v-else class="text-warning text-weight-bold">
                Aguardando visualização do Engenheiro Fiscal
              </span>
            </div>
          </q-card-section>
        </q-card>

        <!-- Card Comentários de Fiscalização -->
        <q-card class="card-rounded shadow-1">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
              <q-icon name="forum" size="22px" />
              <span>Comentários de Fiscalização</span>
            </div>
          </q-card-section>
          <q-separator />

          <!-- Lista de Comentários -->
          <q-card-section class="q-pa-md">
            <div v-if="diario.comentarios && diario.comentarios.length > 0" class="q-gutter-y-md">
              <div
                v-for="comentario in diario.comentarios"
                :key="comentario.id"
                class="bg-blue-1 rounded-borders q-pa-sm"
              >
                <div class="row items-center justify-between q-mb-xs">
                  <div class="text-weight-bold text-primary text-caption">
                    {{ comentario.engenheiro_nome }} (Matrícula: {{ comentario.engenheiro_siape }})
                  </div>
                  <div class="text-caption text-grey-6">
                    {{ formatDataHora(comentario.criado_em) }}
                  </div>
                </div>
                <div class="text-body2 text-grey-9 text-pre-line">
                  {{ comentario.texto }}
                </div>
              </div>
            </div>
            <div v-else class="text-grey-6 text-center q-py-md">
              Nenhum comentário registrado pela fiscalização.
            </div>

            <!-- Formulário para Adicionar Comentário (Fiscal vinculado ou PROINFRA) -->
            <div v-if="podeComentar" class="q-mt-lg">
              <q-separator class="q-mb-md" />
              <div class="text-caption text-weight-bold text-grey-8 q-mb-xs">Adicionar Comentário Técnico:</div>
              <q-input
                ref="comentarioInputRef"
                v-model="novoComentarioTexto"
                type="textarea"
                rows="3"
                outlined
                dense
                placeholder="Escreva observações ou orientações técnicas..."
              />
              <div class="row items-center justify-between q-gutter-sm q-mt-sm">
                <div class="row items-center q-gutter-xs col">
                  <q-btn
                    v-for="textoRapido in respostasRapidas"
                    :key="textoRapido"
                    outline
                    color="primary"
                    :label="textoRapido"
                    dense
                    no-caps
                    class="q-px-sm"
                    @click="aplicarRespostaRapida(textoRapido)"
                  >
                    <q-tooltip>Preencher comentário com "{{ textoRapido }}"</q-tooltip>
                  </q-btn>
                </div>
                <div class="col-auto">
                  <q-btn
                    color="primary"
                    label="Enviar Comentário"
                    icon="send"
                    unelevated
                    dense
                    no-caps
                    class="q-px-md"
                    :loading="enviandoComentario"
                    :disable="!novoComentarioTexto.trim()"
                    @click="enviarComentario"
                  />
                </div>
              </div>
            </div>
            <div v-else-if="authStore.isEngenheiro" class="q-mt-md">
              <q-separator class="q-mb-sm" />
              <div class="text-caption text-grey-7 row items-center no-wrap q-gutter-xs">
                <q-icon name="info_outline" size="16px" color="grey-6" />
                <span>Somente fiscais técnicos vinculados a esta obra podem comentar ou atestar este diário.</span>
              </div>
            </div>
          </q-card-section>
        </q-card>
      </div>
    </div>

    <!-- Lightbox Modal -->
    <q-dialog v-model="modalLightboxAberto">
      <q-card style="min-width: 320px; max-width: 90vw;" class="card-rounded">
        <q-card-section class="row items-center justify-between q-pb-none">
          <div class="text-subtitle1 text-weight-bold">
            {{ anexoSelecionado?.legenda || 'Mídia em Tela Cheia' }}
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

  <q-page v-else class="flex flex-center">
    <q-spinner-dots size="48px" color="primary" />
  </q-page>
</template>

<script setup>
import { ref, computed, nextTick, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from 'src/stores/auth'
import apiService from 'src/services/api'
import { useQuasar } from 'quasar'

const $q = useQuasar()
const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

const diarioId = computed(() => route.params.diarioId || route.params.id)
const diario = ref(null)

const modalLightboxAberto = ref(false)
const anexoSelecionado = ref(null)

const marcandoVisto = ref(false)
const alternandoVisibilidade = ref(false)
const enviandoComentario = ref(false)
const novoComentarioTexto = ref('')
const comentarioInputRef = ref(null)
const respostasRapidas = ref(['De Acordo'])

const podeMarcarVisto = computed(() => {
  if (!diario.value) return false
  if (typeof diario.value.pode_marcar_visto === 'boolean') {
    return diario.value.pode_marcar_visto
  }
  return authStore.isProinfra
})

const podeComentar = computed(() => {
  if (!diario.value) return false
  if (typeof diario.value.pode_comentar === 'boolean') {
    return diario.value.pode_comentar
  }
  return authStore.isProinfra
})

const podeEditarDescartar = computed(() => {
  if (!diario.value) return false
  if (diario.value.visto_por) return false
  if (authStore.isEmpresa) return true
  return authStore.isProinfra
})

function getClimaIcon(cond) {
  const map = {
    seco: 'wb_sunny',
    ensolarado: 'light_mode',
    nublado: 'cloud',
    chuvoso: 'water_drop',
    ventoso: 'air',
  }
  return map[cond] || 'wb_sunny'
}

function confirmarDescarte() {
  $q.dialog({
    title: 'Descartar Diário de Obra',
    message: `Tem certeza que deseja descartar o Diário #${diario.value.id}? Todos os dados, relatórios e anexos serão perdidos permanentemente.`,
    cancel: { label: 'Cancelar', flat: true },
    ok: { label: 'Descartar Diário', color: 'negative' },
    persistent: true,
  }).onOk(async () => {
    try {
      await apiService.deleteDiario(diario.value.id)
      $q.notify({ type: 'positive', message: 'Diário de obra descartado com sucesso.' })
      router.push(`/empresa/obras/${diario.value.obra}/diarios`)
    } catch (e) {
      $q.notify({ type: 'negative', message: 'Erro ao descartar diário de obra.' })
    }
  })
}

async function carregarDiario() {
  try {
    const res = await apiService.getDiario(diarioId.value)
    diario.value = res.data
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar detalhes do diário.' })
  }
}

async function marcarVisto() {
  marcandoVisto.value = true
  try {
    const res = await apiService.marcarDiarioVisto(diario.value.id)
    $q.notify({ type: 'positive', message: res.data?.mensagem || 'Diário marcado como visto com sucesso!' })
    await carregarDiario()
  } catch (e) {
    const msg = e.response?.data?.detail || e.response?.data?.erro || 'Erro ao marcar diário como visto.'
    $q.notify({ type: 'negative', message: msg })
  } finally {
    marcandoVisto.value = false
  }
}

async function alternarVisibilidadeDiario() {
  if (!diario.value) return
  alternandoVisibilidade.value = true
  const novoPublico = !(diario.value.publico !== false)
  try {
    const res = await apiService.updateVisibilidadeDiario(diario.value.id, novoPublico)
    if (res.data?.diario) {
      diario.value = res.data.diario
    } else {
      diario.value.publico = novoPublico
    }
    $q.notify({
      type: 'positive',
      message: res.data?.mensagem || (novoPublico ? 'Diário definido como público.' : 'Diário ocultado do portal público.'),
    })
  } catch (e) {
    const msg = e.response?.data?.detail || 'Erro ao alterar visibilidade do diário.'
    $q.notify({ type: 'negative', message: msg })
  } finally {
    alternandoVisibilidade.value = false
  }
}

async function carregarRespostasRapidas() {
  if (!podeComentar.value) return
  try {
    const res = await apiService.getRespostasRapidasDiario()
    if (Array.isArray(res.data?.respostas_rapidas)) {
      respostasRapidas.value = res.data.respostas_rapidas
    }
  } catch (e) {
    // Mantém fallback padrão "De Acordo" se houver falha auxiliar
  }
}

function aplicarRespostaRapida(texto) {
  novoComentarioTexto.value = texto
  nextTick(() => {
    comentarioInputRef.value?.focus()
  })
}

async function enviarComentario() {
  if (!novoComentarioTexto.value.trim()) return
  enviandoComentario.value = true
  try {
    await apiService.comentarDiario(diario.value.id, novoComentarioTexto.value.trim())
    $q.notify({ type: 'positive', message: 'Comentário técnico registrado com sucesso!' })
    novoComentarioTexto.value = ''
    await carregarDiario()
  } catch (e) {
    const msg = e.response?.data?.detail || e.response?.data?.erro || 'Erro ao registrar comentário.'
    $q.notify({ type: 'negative', message: msg })
  } finally {
    enviandoComentario.value = false
  }
}

function abrirLightbox(anexo) {
  anexoSelecionado.value = anexo
  modalLightboxAberto.value = true
}

function voltar() {
  router.back()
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
  await carregarDiario()
  if (podeComentar.value) {
    carregarRespostasRapidas()
  }
})
</script>

<style scoped>
.text-pre-line {
  white-space: pre-line;
}
</style>
