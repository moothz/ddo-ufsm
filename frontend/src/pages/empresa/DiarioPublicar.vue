<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <!-- Header -->
    <div class="row items-center justify-between q-mb-lg">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round icon="arrow_back" color="primary" @click="voltar" />
        <div>
          <h1 class="text-h5 text-weight-bold text-primary q-ma-none">
            {{ isEdicao ? `Editar Diário de Obra #${diarioId}` : 'Publicar Diário de Obra' }}
          </h1>
          <div class="text-caption text-grey-7">
            Registro diário de atividades executadas, condições climáticas, mão de obra e fotos
          </div>
        </div>
      </div>
    </div>

    <!-- Formulário -->
    <q-form @submit.prevent="submeterDiario" class="q-gutter-y-lg" style="max-width: 960px;">
      <!-- Card Identificação da Obra e Data -->
      <q-card class="card-rounded shadow-1">
        <q-card-section>
          <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
            <q-icon name="construction" size="22px" />
            <span>Identificação da Obra e Data do Diário</span>
          </div>
        </q-card-section>
        <q-separator />
        <q-card-section>
          <div class="row q-col-gutter-md">
            <div class="col-12 col-md-8">
              <q-select
                v-model="obraSelecionada"
                :options="obrasDisponiveis"
                label="Selecione a Obra *"
                outlined
                dense
                emit-value
                map-options
                :disable="isEdicao"
                :rules="[val => !!val || 'A seleção da obra é obrigatória']"
                @update:model-value="onObraAlterada"
              />
            </div>
            <div class="col-12 col-md-4">
              <q-input
                v-model="dataDiario"
                type="date"
                label="Data do Diário *"
                outlined
                dense
                stack-label
                :rules="[val => !!val || 'Informe a data do diário']"
              />
            </div>
            <div class="col-12">
              <div class="text-caption text-weight-bold text-grey-8 q-mb-xs">
                Situação do Expediente na Obra *
              </div>
              <q-btn-toggle
                v-model="diaTrabalhado"
                spread
                no-caps
                unelevated
                :toggle-color="diaTrabalhado ? 'positive' : 'negative'"
                color="grey-2"
                text-color="grey-9"
                :options="[
                  { label: 'Dia trabalhado', value: true, icon: 'check_circle' },
                  { label: 'Dia não trabalhado', value: false, icon: 'event_busy' },
                ]"
                class="card-rounded"
                style="border: 1px solid #d0d7de;"
              />
              <div class="text-caption text-grey-6 q-mt-xs">
                {{
                  diaTrabalhado
                    ? 'Houve execução normal ou parcial de serviços no canteiro de obras.'
                    : 'Sem expediente na obra (ex: chuva intensa, feriado, paralisação ou impedimento técnico).'
                }}
              </div>
            </div>
          </div>
        </q-card-section>
      </q-card>

      <!-- Card Condições Climáticas (Igual Vistoria) -->
      <q-card class="card-rounded shadow-1">
        <q-card-section>
          <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm q-mb-xs">
            <q-icon name="wb_sunny" size="22px" />
            <span>Condições Climáticas no Dia</span>
          </div>
          <div class="text-caption text-grey-7 q-mb-md">
            Selecione uma ou mais condições climáticas observadas no canteiro de obras:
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

      <!-- Card Descrição das Atividades -->
      <q-card class="card-rounded shadow-1">
        <q-card-section>
          <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
            <q-icon name="edit_note" size="22px" />
            <span>{{ diaTrabalhado ? 'Descrição dos Serviços Realizados *' : 'Motivo / Ocorrências do Dia Não Trabalhado *' }}</span>
          </div>
        </q-card-section>
        <q-separator />
        <q-card-section>
          <q-input
            v-model="descricao"
            type="textarea"
            rows="6"
            outlined
            :placeholder="diaTrabalhado ? 'Descreva detalhadamente os serviços executados no dia, frentes de trabalho, ocorrências, entregas de materiais...' : 'Descreva o motivo do dia não trabalhado (ex: chuva intensa, solo encharcado, feriado, paralisação)...'"
            :rules="[val => (val && val.trim().length >= (diaTrabalhado ? 10 : 3)) || (diaTrabalhado ? 'Informe uma descrição detalhada das atividades (mínimo 10 caracteres)' : 'Informe o motivo do dia não trabalhado (mínimo 3 caracteres)')]"
          />
        </q-card-section>
      </q-card>

      <!-- Card Mão de Obra e Colaboradores -->
      <q-card class="card-rounded shadow-1">
        <q-card-section class="row items-center justify-between">
          <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
            <q-icon name="groups" size="22px" />
            <span>Colaboradores Presentes no Dia</span>
          </div>
          <q-btn
            flat
            dense
            color="primary"
            icon="person_add"
            label="Gerenciar Colaboradores"
            no-caps
            to="/empresa/colaboradores"
          />
        </q-card-section>
        <q-separator />
        <q-card-section>
          <div v-if="loadingColaboradores" class="text-center q-py-md">
            <q-spinner-dots size="32px" color="primary" />
          </div>

          <div v-else-if="colaboradoresEmpresa.length === 0" class="text-grey-6 text-center q-py-md">
            Nenhum colaborador ativo encontrado para esta obra.
            <q-btn flat dense color="primary" label="Cadastrar agora" to="/empresa/colaboradores" />
          </div>

          <!-- Modo 1: Grid de checkboxes (quando <= 8 funcionários) -->
          <div v-else-if="colaboradoresEmpresa.length <= 8" class="row q-col-gutter-sm">
            <div
              v-for="colab in colaboradoresEmpresa"
              :key="colab.id"
              class="col-12 col-sm-6 col-md-4"
            >
              <q-checkbox
                v-model="colaboradoresSelecionados"
                :val="colab.id"
                :label="`${colab.nome} (${colab.cargo})`"
                color="primary"
                dense
              />
            </div>
          </div>

          <!-- Modo 2: Select com busca e checkboxes (quando > 8 funcionários) -->
          <div v-else class="q-gutter-y-sm">
            <div class="text-caption text-grey-7 q-mb-xs">
              Selecione os colaboradores presentes (total disponível: {{ colaboradoresEmpresa.length }}):
            </div>
            <q-select
              v-model="colaboradoresSelecionados"
              :options="colaboradoresSelectOptions"
              label="Clique para abrir a lista e marcar com checkbox *"
              outlined
              dense
              multiple
              use-chips
              emit-value
              map-options
              clearable
            >
              <template v-slot:option="{ itemProps, opt, selected, toggleOption }">
                <q-item v-bind="itemProps">
                  <q-item-section side>
                    <q-checkbox :model-value="selected" @update:model-value="toggleOption(opt)" />
                  </q-item-section>
                  <q-item-section>
                    <q-item-label class="text-weight-bold">{{ opt.label }}</q-item-label>
                    <q-item-label caption>{{ opt.cargo }}</q-item-label>
                  </q-item-section>
                </q-item>
              </template>
            </q-select>
          </div>
        </q-card-section>
      </q-card>

      <!-- Card Fotos, Vídeos e Áudios -->
      <q-card class="card-rounded shadow-1">
        <q-card-section>
          <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
            <q-icon name="add_a_photo" size="22px" />
            <span>Mídias e Anexos (Fotos, Vídeos, Áudios)</span>
          </div>
          <div class="text-caption text-grey-7">
            Selecione arquivos do dispositivo ou utilize a câmera. Tamanho máximo: 50MB por arquivo.
          </div>
        </q-card-section>
        <q-separator />
        <q-card-section>
          <q-file
            v-model="arquivosUpload"
            label="Clique ou arraste novos arquivos para anexar"
            outlined
            multiple
            append
            use-chips
            accept="image/*,video/*,audio/*"
            @update:model-value="processarArquivos"
          >
            <template v-slot:prepend>
              <q-icon name="attach_file" />
            </template>
          </q-file>

          <!-- Lista de Pré-visualização dos Novos Anexos -->
          <div v-if="listaPrevia.length > 0" class="q-mt-md q-gutter-y-sm">
            <div class="text-caption text-weight-bold text-grey-8">Novos arquivos a serem enviados ({{ listaPrevia.length }}):</div>
            <div
              v-for="(item, idx) in listaPrevia"
              :key="idx"
              class="row items-center justify-between bg-grey-1 q-pa-sm rounded-borders"
            >
              <div class="row items-center q-gutter-sm col">
                <q-icon
                  :name="item.tipo === 'foto' ? 'photo' : (item.tipo === 'video' ? 'videocam' : 'audiotrack')"
                  color="primary"
                  size="24px"
                />
                <div class="ellipsis text-body2 text-weight-medium" style="max-width: 200px;">
                  {{ item.file.name }}
                </div>
                <div class="text-caption text-grey-6">
                  ({{ (item.file.size / 1024 / 1024).toFixed(2) }} MB)
                </div>
              </div>

              <div class="row items-center q-gutter-md">
                <q-input
                  v-model="item.legenda"
                  dense
                  outlined
                  placeholder="Legenda da foto..."
                  style="width: 200px;"
                />
                <q-toggle
                  v-model="item.publico"
                  label="Público"
                  color="positive"
                  dense
                >
                  <q-tooltip>Exibir no painel público de transparência</q-tooltip>
                </q-toggle>
                <q-btn
                  flat
                  round
                  dense
                  color="negative"
                  icon="delete"
                  @click="removerArquivo(idx)"
                />
              </div>
            </div>
          </div>
        </q-card-section>
      </q-card>

      <!-- Botões de Ação -->
      <div class="row items-center justify-end q-gutter-md q-pb-xl">
        <q-btn
          flat
          label="Cancelar"
          color="grey-8"
          no-caps
          @click="voltar"
        />
        <q-btn
          type="submit"
          :label="isEdicao ? 'Salvar Alterações' : 'Publicar Diário de Obra'"
          :icon="isEdicao ? 'save' : 'send'"
          color="primary"
          unelevated
          no-caps
          size="md"
          class="q-px-lg"
          :loading="salvando"
        />
      </div>
    </q-form>
  </q-page>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import apiService from 'src/services/api'
import { useQuasar } from 'quasar'

const $q = useQuasar()
const route = useRoute()
const router = useRouter()

const diarioId = computed(() => route.params.diarioId)
const isEdicao = computed(() => !!diarioId.value)

const obraSelecionada = ref(null)
const obrasDisponiveis = ref([])
const dataDiario = ref(new Date().toISOString().split('T')[0])
const diaTrabalhado = ref(true)
const descricao = ref('')
const climaSelecionado = ref(['seco', 'ensolarado'])
const colaboradoresEmpresa = ref([])
const colaboradoresSelecionados = ref([])
const loadingColaboradores = ref(false)

const arquivosUpload = ref([])
const listaPrevia = ref([])
const salvando = ref(false)

const opcoesClima = [
  { label: 'Seco', value: 'seco', icon: 'wb_sunny' },
  { label: 'Ensolarado', value: 'ensolarado', icon: 'light_mode' },
  { label: 'Nublado', value: 'nublado', icon: 'cloud' },
  { label: 'Chuvoso', value: 'chuvoso', icon: 'water_drop' },
  { label: 'Ventoso', value: 'ventoso', icon: 'air' },
]

const colaboradoresSelectOptions = computed(() => {
  return colaboradoresEmpresa.value.map(c => ({
    label: c.nome,
    value: c.id,
    cargo: c.cargo,
  }))
})

function toggleClima(val) {
  const idx = climaSelecionado.value.indexOf(val)
  if (idx > -1) climaSelecionado.value.splice(idx, 1)
  else climaSelecionado.value.push(val)
}

async function onObraAlterada() {
  if (obraSelecionada.value) {
    await carregarColaboradores(obraSelecionada.value)
  }
}

async function carregarObras() {
  try {
    const res = await apiService.getObras()
    const lista = res.data.results || res.data || []
    obrasDisponiveis.value = lista.map(o => ({
      label: `[${o.id_obra}] ${o.nome || o.objeto_contratado?.slice(0, 50)}`,
      value: o.id,
    }))

    const paramId = route.params.id || route.params.obraId
    if (paramId) {
      const match = lista.find(o => o.id === Number(paramId) || o.id_obra === paramId)
      if (match) obraSelecionada.value = match.id
    } else if (lista.length === 1) {
      obraSelecionada.value = lista[0].id
    }
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar lista de obras.' })
  }
}

async function carregarColaboradores(obraId) {
  loadingColaboradores.value = true
  try {
    const params = { ativo: true }
    if (obraId) params.obra = obraId
    const res = await apiService.getColaboradores(params)
    colaboradoresEmpresa.value = res.data.results || res.data || []
  } catch (e) {
    console.error(e)
  } finally {
    loadingColaboradores.value = false
  }
}

async function carregarDiarioExistente() {
  if (!isEdicao.value) return
  try {
    const res = await apiService.getDiario(diarioId.value)
    const d = res.data

    if (d.visto_por) {
      $q.notify({ type: 'warning', message: 'Este diário já recebeu visto e não pode mais ser editado.' })
      router.push(`/empresa/obras/${d.obra}/diarios/${d.id}`)
      return
    }

    obraSelecionada.value = d.obra
    diaTrabalhado.value = d.dia_trabalhado !== false
    descricao.value = d.descricao
    climaSelecionado.value = Array.isArray(d.clima) ? d.clima : []
    if (d.data_publicacao) {
      dataDiario.value = d.data_publicacao.split('T')[0]
    }
    colaboradoresSelecionados.value = d.colaboradores || []

    await carregarColaboradores(d.obra)
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar diário existente.' })
  }
}

function processarArquivos(files) {
  if (!files || files.length === 0) return
  files.forEach(f => {
    let tipo = 'foto'
    if (f.type.startsWith('video')) tipo = 'video'
    else if (f.type.startsWith('audio')) tipo = 'audio'

    listaPrevia.value.push({
      file: f,
      tipo,
      legenda: '',
      publico: true,
    })
  })
  arquivosUpload.value = []
}

function removerArquivo(idx) {
  listaPrevia.value.splice(idx, 1)
}

async function submeterDiario() {
  if (!obraSelecionada.value) {
    $q.notify({ type: 'warning', message: 'Selecione uma obra.' })
    return
  }
  if (!dataDiario.value) {
    $q.notify({ type: 'warning', message: 'Informe a data do diário.' })
    return
  }

  salvando.value = true
  try {
    if (isEdicao.value) {
      // Atualização
      const payload = {
        obra: obraSelecionada.value,
        data_publicacao: `${dataDiario.value}T12:00:00`,
        dia_trabalhado: diaTrabalhado.value,
        clima: climaSelecionado.value,
        descricao: descricao.value,
        colaboradores: colaboradoresSelecionados.value,
      }
      await apiService.updateDiario(diarioId.value, payload)

      // Upload de eventuais novos anexos
      if (listaPrevia.value.length > 0) {
        for (let i = 0; i < listaPrevia.value.length; i++) {
          const item = listaPrevia.value[i]
          const anexoForm = new FormData()
          anexoForm.append('arquivo', item.file)
          anexoForm.append('tipo', item.tipo)
          anexoForm.append('legenda', item.legenda || '')
          anexoForm.append('publico', item.publico ? 'true' : 'false')
          anexoForm.append('ordem', i)
          await apiService.uploadAnexoDiario(diarioId.value, anexoForm)
        }
      }

      $q.notify({ type: 'positive', message: 'Diário de Obra atualizado com sucesso!' })
      router.push(`/empresa/obras/${obraSelecionada.value}/diarios/${diarioId.value}`)
    } else {
      // Criação nova
      const payload = {
        obra: obraSelecionada.value,
        data_publicacao: `${dataDiario.value}T12:00:00`,
        dia_trabalhado: diaTrabalhado.value,
        clima: climaSelecionado.value,
        descricao: descricao.value,
        colaboradores: colaboradoresSelecionados.value,
      }

      const resDiario = await apiService.createDiario(payload)
      const novoId = resDiario.data.id

      if (listaPrevia.value.length > 0) {
        for (let i = 0; i < listaPrevia.value.length; i++) {
          const item = listaPrevia.value[i]
          const anexoForm = new FormData()
          anexoForm.append('arquivo', item.file)
          anexoForm.append('tipo', item.tipo)
          anexoForm.append('legenda', item.legenda || '')
          anexoForm.append('publico', item.publico ? 'true' : 'false')
          anexoForm.append('ordem', i)
          await apiService.uploadAnexoDiario(novoId, anexoForm)
        }
      }

      $q.notify({ type: 'positive', message: 'Diário de Obra publicado com sucesso!' })
      router.push(`/empresa/obras/${obraSelecionada.value}/diarios`)
    }
  } catch (e) {
    let msg = 'Erro ao salvar diário de obra.'
    if (e.response?.data) {
      if (typeof e.response.data === 'string') {
        msg = e.response.data
      } else if (e.response.data.erro) {
        msg = e.response.data.erro
      } else if (e.response.data.detail) {
        msg = e.response.data.detail
      } else if (typeof e.response.data === 'object') {
        const erros = []
        for (const [campo, err] of Object.entries(e.response.data)) {
          const texto = Array.isArray(err) ? err.join(', ') : (typeof err === 'object' ? JSON.stringify(err) : String(err))
          erros.push(`${campo}: ${texto}`)
        }
        if (erros.length > 0) {
          msg = erros.join(' | ')
        }
      }
    }
    $q.notify({
      type: 'negative',
      message: msg,
    })
  } finally {
    salvando.value = false
  }
}

function voltar() {
  router.back()
}

onMounted(async () => {
  await carregarObras()
  if (isEdicao.value) {
    await carregarDiarioExistente()
  } else if (obraSelecionada.value) {
    await carregarColaboradores(obraSelecionada.value)
  }
})
</script>
