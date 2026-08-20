<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <!-- Header -->
    <div class="row items-center justify-between q-mb-lg">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round icon="arrow_back" color="primary" @click="voltar" />
        <div>
          <h1 class="text-h5 text-weight-bold text-primary q-ma-none">Publicar Diário de Obra</h1>
          <div class="text-caption text-grey-7">
            Registro diário de atividades executadas, mão de obra presente e registros fotográficos
          </div>
        </div>
      </div>
    </div>

    <!-- Formulário -->
    <q-form @submit.prevent="submeterDiario" class="q-gutter-y-lg">
      <!-- Card Seleção de Obra -->
      <q-card class="card-rounded shadow-1">
        <q-card-section>
          <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
            <q-icon name="construction" size="22px" />
            <span>Identificação da Obra</span>
          </div>
        </q-card-section>
        <q-separator />
        <q-card-section>
          <q-select
            v-model="obraSelecionada"
            :options="obrasDisponiveis"
            label="Selecione a Obra *"
            outlined
            dense
            emit-value
            map-options
            :rules="[val => !!val || 'A seleção da obra é obrigatória']"
          />
        </q-card-section>
      </q-card>

      <!-- Card Descrição das Atividades -->
      <q-card class="card-rounded shadow-1">
        <q-card-section>
          <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
            <q-icon name="edit_note" size="22px" />
            <span>Descrição dos Serviços Realizados *</span>
          </div>
        </q-card-section>
        <q-separator />
        <q-card-section>
          <q-input
            v-model="descricao"
            type="textarea"
            rows="6"
            outlined
            placeholder="Descreva detalhadamente os serviços executados no dia, frentes de trabalho, ocorrências, entregas de materiais..."
            :rules="[val => (val && val.trim().length > 10) || 'Informe uma descrição detalhada das atividades (mínimo 10 caracteres)']"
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
          <div v-if="colaboradoresEmpresa.length === 0" class="text-grey-6 text-center q-py-md">
            Nenhum colaborador cadastrado na empresa.
            <q-btn flat dense color="primary" label="Cadastrar agora" to="/empresa/colaboradores" />
          </div>

          <div v-else class="row q-col-gutter-sm">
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
            label="Clique ou arraste arquivos para anexar"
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

          <!-- Lista de Pré-visualização dos Anexos -->
          <div v-if="listaPrevia.length > 0" class="q-mt-md q-gutter-y-sm">
            <div class="text-caption text-weight-bold text-grey-8">Arquivos a serem enviados ({{ listaPrevia.length }}):</div>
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
          label="Publicar Diário de Obra"
          icon="send"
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

const obraSelecionada = ref(null)
const obrasDisponiveis = ref([])
const descricao = ref('')
const colaboradoresEmpresa = ref([])
const colaboradoresSelecionados = ref([])

const arquivosUpload = ref([])
const listaPrevia = ref([])
const salvando = ref(false)

async function carregarObras() {
  try {
    const res = await apiService.getObras()
    const lista = res.data.results || res.data || []
    obrasDisponiveis.value = lista.map(o => ({
      label: `[${o.id_obra}] ${o.nome || o.objeto_contratado.slice(0, 50)}`,
      value: o.id,
    }))

    // Se houver id na rota, pré-seleciona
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

async function carregarColaboradores() {
  try {
    const res = await apiService.getColaboradores({ ativo: true })
    colaboradoresEmpresa.value = res.data.results || res.data || []
  } catch (e) {
    console.error(e)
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

  salvando.value = true
  try {
    const formData = new FormData()
    formData.append('obra', obraSelecionada.value)
    formData.append('descricao', descricao.value)

    colaboradoresSelecionados.value.forEach(cid => {
      formData.append('colaboradores', cid)
    })

    // Cria o diário base
    const resDiario = await apiService.createDiario(formData)
    const diarioId = resDiario.data.id

    // Faz upload individual dos anexos com suas respectivas legendas e visibilidade
    if (listaPrevia.value.length > 0) {
      for (let i = 0; i < listaPrevia.value.length; i++) {
        const item = listaPrevia.value[i]
        const anexoForm = new FormData()
        anexoForm.append('arquivo', item.file)
        anexoForm.append('tipo', item.tipo)
        anexoForm.append('legenda', item.legenda || '')
        anexoForm.append('publico', item.publico ? 'true' : 'false')
        anexoForm.append('ordem', i)

        await apiService.uploadAnexoDiario(diarioId, anexoForm)
      }
    }

    $q.notify({ type: 'positive', message: 'Diário de Obra publicado com sucesso!' })
    router.push(`/empresa/obras/${obraSelecionada.value}/diarios`)
  } catch (e) {
    $q.notify({
      type: 'negative',
      message: e.response?.data?.erro || e.response?.data?.detail || 'Erro ao publicar diário de obra.',
    })
  } finally {
    salvando.value = false
  }
}

function voltar() {
  router.back()
}

onMounted(() => {
  carregarObras()
  carregarColaboradores()
})
</script>
