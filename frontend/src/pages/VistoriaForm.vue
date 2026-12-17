<template>
  <q-page class="q-pa-md q-pa-md-lg" v-if="obra">
    <!-- Header -->
    <div class="row items-center justify-between q-mb-lg">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round icon="arrow_back" color="primary" @click="voltar" />
        <div>
          <h1 class="text-h5 text-weight-bold text-primary q-ma-none">Registrar Vistoria Técnica</h1>
          <div class="text-caption text-grey-7">
            [{{ obra.id_obra }}] {{ obra.nome || obra.objeto_contratado }}
          </div>
        </div>
      </div>
    </div>

    <!-- Form de Vistoria -->
    <q-form @submit.prevent="salvarVistoria" class="q-gutter-y-lg" style="max-width: 900px;">
      <!-- Card Tipo de Vistoria -->
      <q-card class="card-rounded shadow-1">
        <q-card-section>
          <div class="text-subtitle1 text-weight-bold text-primary q-mb-xs">
            1. Tipo de Vistoria *
          </div>
          <div class="text-caption text-grey-7 q-mb-md">
            Selecione a finalidade desta vistoria:
          </div>

          <div class="row q-col-gutter-md">
            <div class="col-12 col-sm-6">
              <q-card
                bordered
                flat
                class="cursor-pointer q-pa-md transition-all"
                :class="tipoVistoria === 'ordinaria' ? 'bg-blue-1 border-primary' : 'bg-white'"
                @click="tipoVistoria = 'ordinaria'"
              >
                <div class="row items-center q-gutter-sm">
                  <q-radio v-model="tipoVistoria" val="ordinaria" color="primary" />
                  <div>
                    <div class="text-subtitle2 text-weight-bold text-grey-9">Vistoria Ordinária</div>
                    <div class="text-caption text-grey-7">Vistoria rotineira ou semanal. Finalizada individualmente.</div>
                  </div>
                </div>
              </q-card>
            </div>

            <div class="col-12 col-sm-6">
              <q-card
                bordered
                flat
                class="cursor-pointer q-pa-md transition-all"
                :class="tipoVistoria === 'pre_medicao' ? 'bg-indigo-1 border-primary' : 'bg-white'"
                @click="tipoVistoria = 'pre_medicao'"
              >
                <div class="row items-center q-gutter-sm">
                  <q-radio v-model="tipoVistoria" val="pre_medicao" color="primary" />
                  <div>
                    <div class="text-subtitle2 text-weight-bold text-grey-9">Vistoria Pré-Medição</div>
                    <div class="text-caption text-grey-7">Obrigatória para liberar medição. Requer parecer de todos os fiscais.</div>
                  </div>
                </div>
              </q-card>
            </div>
          </div>

          <!-- Alerta Informativo Pré-Medição e Vínculo com Medição -->
          <div v-if="tipoVistoria === 'pre_medicao'" class="q-mt-md q-gutter-y-md">
            <q-banner class="bg-indigo-1 text-primary card-rounded shadow-1">
              <template v-slot:avatar>
                <q-icon name="groups" color="primary" size="28px" />
              </template>
              <div class="text-weight-bold">Fluxo Conjunto de Pré-Medição:</div>
              <div class="text-caption">
                Todos os fiscais vinculados à obra (atualmente <strong>{{ obra.engenheiros_detalhes?.length || obra.engenheiros?.length || 1 }} fiscal(is)</strong>) deverão registrar seus pareceres para que a vistoria seja dada como <strong>Concluída</strong> e libere a aprovação da medição.
              </div>
            </q-banner>

            <q-select
              v-model="medicoesVinculadasIds"
              :options="medicoesSemVistoriaOptions"
              option-value="value"
              option-label="label"
              emit-value
              map-options
              multiple
              use-chips
              clearable
              outlined
              :loading="carregandoMedicoes"
              label="Vincular a Boletim(ns) de Medição (Opcional — permite mais de um)"
              hint="Você pode vincular este mesmo relatório a mais de um boletim (ex: Medição do Mês + Medição de Reajuste/Aditivo)."
            >
              <template v-slot:prepend>
                <q-icon name="link" color="primary" />
              </template>
              <template v-slot:no-option>
                <q-item>
                  <q-item-section class="text-grey text-caption">
                    Nenhuma medição em aberto sem vistoria disponível nesta obra.
                  </q-item-section>
                </q-item>
              </template>
            </q-select>
          </div>
        </q-card-section>
      </q-card>

      <!-- Card Condições Climáticas e Data -->
      <q-card class="card-rounded shadow-1">
        <q-card-section>
          <div class="text-subtitle1 text-weight-bold text-primary q-mb-sm">
            2. Condições Climáticas no Momento da Vistoria
          </div>
          <div class="text-caption text-grey-7 q-mb-md">
            Selecione uma ou mais condições observadas no canteiro de obras:
          </div>

          <div class="row q-gutter-sm">
            <q-chip
              v-for="cond in opcoesClima"
              :key="cond.value"
              clickable
              :selected="climaSelecionado.includes(cond.value)"
              @click="toggleClima(cond.value)"
              :color="climaSelecionado.includes(cond.value) ? 'primary' : 'grey-2'"
              :text-color="climaSelecionado.includes(cond.value) ? 'white' : 'grey-9'"
              :icon="cond.icon"
              class="text-weight-medium"
            >
              {{ cond.label }}
            </q-chip>
          </div>
        </q-card-section>
      </q-card>

      <!-- Card Relatório da Vistoria -->
      <q-card class="card-rounded shadow-1">
        <q-card-section>
          <div class="text-subtitle1 text-weight-bold text-primary q-mb-sm">
            3. {{ tipoVistoria === 'pre_medicao' ? 'Seu Parecer Técnico da Pré-Medição *' : 'Relatório Técnico da Fiscalização *' }}
          </div>
          <div class="text-caption text-grey-7 q-mb-md">
            {{ tipoVistoria === 'pre_medicao'
                ? 'Insira as observações da sua disciplina para o período da medição (mesmo que não tenha havido serviços executados da sua área):'
                : 'Descreva os serviços inspecionados, conformidades técnicas, eventuais não conformidades ou orientações fornecidas à contratada:'
            }}
          </div>

          <q-input
            v-model="descricao"
            type="textarea"
            rows="6"
            outlined
            :placeholder="tipoVistoria === 'pre_medicao' ? 'Ex: Parte estrutural em conformidade... ou: Por enquanto não houve serviços executados da parte elétrica...' : 'Relatório circunstanciado da vistoria técnica realizada...'"
            :rules="[val => (val && val.trim().length >= 10) || 'A descrição técnica da vistoria deve conter no mínimo 10 caracteres.']"
          />
        </q-card-section>
      </q-card>

      <!-- Card Registro Fotográfico -->
      <q-card class="card-rounded shadow-1">
        <q-card-section>
          <div class="text-subtitle1 text-weight-bold text-primary q-mb-sm">
            4. Registro Fotográfico (Câmera / Upload)
          </div>
          <div class="text-caption text-grey-7 q-mb-md">
            Anexe fotos da galeria/arquivos ou capture diretamente com a câmera do celular.
          </div>

          <!-- Inputs ocultos visivelmente (evita bloqueio de gesto no iOS Safari) -->
          <input
            ref="inputArquivoRef"
            type="file"
            accept="image/*"
            multiple
            style="position: absolute; width: 1px; height: 1px; opacity: 0; pointer-events: none;"
            @change="onInputFotosChange"
          />
          <input
            ref="inputCameraRef"
            type="file"
            accept="image/*"
            capture="environment"
            style="position: absolute; width: 1px; height: 1px; opacity: 0; pointer-events: none;"
            @change="onInputFotosChange"
          />

          <div
            class="upload-dropzone q-pa-md text-center rounded-borders"
            :class="{ 'upload-dropzone--active': arrastandoFoto }"
            @dragover.prevent="arrastandoFoto = true"
            @dragleave.prevent="arrastandoFoto = false"
            @drop.prevent="onDropFotos"
          >
            <q-btn
              color="primary"
              icon="add_a_photo"
              label="Selecionar ou tirar fotos"
              unelevated
              no-caps
              class="full-width"
            >
              <q-menu v-model="menuFotosAberto" fit>
                <q-list style="min-width: 240px">
                  <q-item clickable @click="abrirSeletorArquivo">
                    <q-item-section avatar>
                      <q-icon name="photo_library" color="primary" />
                    </q-item-section>
                    <q-item-section>
                      <q-item-label class="text-weight-medium">Enviar arquivo / Galeria</q-item-label>
                      <q-item-label caption>Selecionar uma ou mais imagens</q-item-label>
                    </q-item-section>
                  </q-item>
                  <q-separator />
                  <q-item clickable @click="abrirCamera">
                    <q-item-section avatar>
                      <q-icon name="photo_camera" color="primary" />
                    </q-item-section>
                    <q-item-section>
                      <q-item-label class="text-weight-medium">Abrir câmera</q-item-label>
                      <q-item-label caption>Tirar foto agora pelo dispositivo</q-item-label>
                    </q-item-section>
                  </q-item>
                </q-list>
              </q-menu>
            </q-btn>
            <div class="text-caption text-grey-6 q-mt-sm">
              Toque para escolher entre galeria/arquivo ou câmera (ou arraste imagens aqui no computador)
            </div>
          </div>

          <!-- Previews com Legenda e Toggle Público -->
          <div v-if="listaFotos.length > 0" class="row q-col-gutter-md q-mt-md">
            <div
              v-for="(foto, index) in listaFotos"
              :key="index"
              class="col-12 col-sm-6"
            >
              <q-card class="card-rounded shadow-1 bg-grey-1">
                <q-img :src="foto.preview" :ratio="16/9" class="rounded-borders">
                  <div class="absolute-top-right bg-transparent">
                    <q-btn
                      round
                      dense
                      color="negative"
                      icon="close"
                      size="sm"
                      @click="removerFoto(index)"
                    />
                  </div>
                </q-img>
                <q-card-section class="q-pa-sm q-gutter-y-xs">
                  <q-input
                    v-model="foto.legenda"
                    label="Legenda descritiva da foto"
                    dense
                    outlined
                    class="bg-white"
                  />
                  <q-toggle
                    v-model="foto.publico"
                    :label="foto.publico ? 'Pública (visível no Portal Público)' : 'Privada (acesso interno)'"
                    dense
                    :color="foto.publico ? 'positive' : 'grey-7'"
                  />
                </q-card-section>
              </q-card>
            </div>
          </div>
        </q-card-section>
      </q-card>

      <!-- Botões de Ação -->
      <div class="row items-center justify-end q-gutter-md q-pb-xl">
        <q-btn flat label="Cancelar" color="grey-8" no-caps @click="voltar" />
        <q-btn
          type="submit"
          color="primary"
          icon="save"
          label="Salvar Vistoria Técnica"
          unelevated
          no-caps
          :loading="salvando"
        />
      </div>
    </q-form>
  </q-page>

  <q-page v-else class="flex flex-center">
    <q-spinner-dots size="48px" color="primary" />
  </q-page>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import apiService from 'src/services/api'
import { useQuasar } from 'quasar'

const $q = useQuasar()
const route = useRoute()
const router = useRouter()

const obraId = computed(() => route.params.id || route.params.obraId)
const obra = ref(null)
const tipoVistoria = ref(route.query.tipo === 'pre_medicao' ? 'pre_medicao' : 'ordinaria')
const medicoesVinculadasIds = ref([])
const medicoesSemVistoria = ref([])
const carregandoMedicoes = ref(false)
const descricao = ref('')
const climaSelecionado = ref(['seco', 'ensolarado'])
const listaFotos = ref([])
const inputArquivoRef = ref(null)
const inputCameraRef = ref(null)
const menuFotosAberto = ref(false)
const arrastandoFoto = ref(false)
const salvando = ref(false)

const opcoesClima = [
  { label: 'Seco', value: 'seco', icon: 'wb_sunny' },
  { label: 'Ensolarado', value: 'ensolarado', icon: 'light_mode' },
  { label: 'Nublado', value: 'nublado', icon: 'cloud' },
  { label: 'Chuvoso', value: 'chuvoso', icon: 'water_drop' },
  { label: 'Ventoso', value: 'ventoso', icon: 'air' },
]

function toggleClima(val) {
  const idx = climaSelecionado.value.indexOf(val)
  if (idx > -1) climaSelecionado.value.splice(idx, 1)
  else climaSelecionado.value.push(val)
}

const medicoesSemVistoriaOptions = computed(() => {
  return medicoesSemVistoria.value.map(m => {
    const tipoPlanilha = m.orcamento_titulo || (m.tipo_medicao === 'reajuste' ? 'Reajuste Contratual' : 'Contrato Original')
    const periodo = m.data_inicio && m.data_fim
      ? `${formatData(m.data_inicio)} a ${formatData(m.data_fim)} — `
      : ''
    const valor = Number(m.valor_total || 0).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
    const pct = m.percentual_obra !== null && m.percentual_obra !== undefined
      ? ` (${Number(m.percentual_obra).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}%)`
      : ''
    const statusLabel = m.status_display || m.status
    return {
      value: m.id,
      label: `#${m.numero} [${tipoPlanilha}] (${statusLabel}) — ${periodo}${valor}${pct}`,
    }
  })
})

function formatData(dataStr) {
  if (!dataStr) return ''
  return new Date(dataStr).toLocaleDateString('pt-BR')
}

function abrirSeletorArquivo() {
  // Dispara sincronamente antes de fechar o menu (compatibilidade iOS Safari / Android)
  inputArquivoRef.value?.click()
  menuFotosAberto.value = false
}

function abrirCamera() {
  inputCameraRef.value?.click()
  menuFotosAberto.value = false
}

function onInputFotosChange(event) {
  const files = Array.from(event.target?.files || [])
  if (files.length > 0) {
    processarArquivosFotos(files)
  }
  if (event.target) {
    event.target.value = ''
  }
}

function onDropFotos(event) {
  arrastandoFoto.value = false
  const files = Array.from(event.dataTransfer?.files || []).filter(f => f.type?.startsWith('image/'))
  if (files.length > 0) {
    processarArquivosFotos(files)
  }
}

function processarArquivosFotos(arquivos) {
  if (!arquivos) return
  for (const arq of arquivos) {
    if (arq.type && !arq.type.startsWith('image/')) continue
    const preview = URL.createObjectURL(arq)
    listaFotos.value.push({
      file: arq,
      preview: preview,
      legenda: '',
      publico: false,
    })
  }
}

function removerFoto(index) {
  URL.revokeObjectURL(listaFotos.value[index].preview)
  listaFotos.value.splice(index, 1)
}

async function carregarObra() {
  if (!obraId.value) return
  try {
    const res = await apiService.getObra(obraId.value)
    obra.value = res.data
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar dados da obra.' })
  }
}

async function carregarMedicoesSemVistoria() {
  if (!obraId.value) return
  carregandoMedicoes.value = true
  try {
    const res = await apiService.getMedicoes({ obra: obraId.value, sem_vistoria: true })
    const lista = Array.isArray(res.data) ? res.data : (res.data?.results || [])
    medicoesSemVistoria.value = lista
      .filter(m => m.status !== 'aprovada')
      .sort((a, b) => b.numero - a.numero)
    if (medicoesVinculadasIds.value.length > 0) {
      const validIds = new Set(medicoesSemVistoria.value.map(m => m.id))
      medicoesVinculadasIds.value = medicoesVinculadasIds.value.filter(id => validIds.has(Number(id)))
    }
  } catch {
    medicoesSemVistoria.value = []
  } finally {
    carregandoMedicoes.value = false
  }
}

watch(tipoVistoria, (novoTipo) => {
  if (novoTipo === 'pre_medicao') {
    carregarMedicoesSemVistoria()
  } else {
    medicoesVinculadasIds.value = []
  }
})

async function salvarVistoria() {
  if (!descricao.value || descricao.value.trim().length < 10) {
    $q.notify({ type: 'warning', message: 'Informe a descrição técnica da vistoria.' })
    return
  }

  salvando.value = true
  try {
    const payload = {
      obra: obra.value.id,
      tipo: tipoVistoria.value,
      descricao: descricao.value.trim(),
      clima: climaSelecionado.value,
    }
    if (tipoVistoria.value === 'pre_medicao' && medicoesVinculadasIds.value.length > 0) {
      payload.medicoes_ids = medicoesVinculadasIds.value
    }

    const resVistoria = await apiService.createVistoria(payload)
    const vistoriaId = resVistoria.data.id

    // Upload de cada foto
    if (listaFotos.value.length > 0) {
      for (let i = 0; i < listaFotos.value.length; i++) {
        const item = listaFotos.value[i]
        const formData = new FormData()
        formData.append('arquivo', item.file)
        formData.append('legenda', item.legenda || '')
        formData.append('publico', item.publico)
        formData.append('ordem', i)
        await apiService.uploadFotoVistoria(vistoriaId, formData)
      }
    }

    $q.notify({ type: 'positive', message: 'Vistoria técnica registrada com sucesso!' })
    voltar()
  } catch (e) {
    $q.notify({
      type: 'negative',
      message: e.response?.data?.erro || e.response?.data?.detail || 'Erro ao registrar vistoria.',
    })
  } finally {
    salvando.value = false
  }
}

function voltar() {
  router.back()
}

onMounted(async () => {
  if (route.query.medicao_id) {
    const parsedId = Number(route.query.medicao_id)
    if (!Number.isNaN(parsedId) && parsedId > 0) {
      medicoesVinculadasIds.value = [parsedId]
    }
  }
  await carregarObra()
  if (tipoVistoria.value === 'pre_medicao') {
    await carregarMedicoesSemVistoria()
  }
})
</script>

<style scoped>
.upload-dropzone {
  border: 2px dashed #c5cae9;
  background-color: #f8f9fa;
  transition: border-color 0.2s, background-color 0.2s;
}
.upload-dropzone--active {
  border-color: var(--q-primary);
  background-color: #e8eaf6;
}
</style>
