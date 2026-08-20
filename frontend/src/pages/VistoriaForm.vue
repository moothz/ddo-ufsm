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
      <!-- Card Condições Climáticas e Data -->
      <q-card class="card-rounded shadow-1">
        <q-card-section>
          <div class="text-subtitle1 text-weight-bold text-primary q-mb-sm">
            1. Condições Climáticas no Momento da Vistoria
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
            2. Relatório Técnico da Fiscalização *
          </div>
          <div class="text-caption text-grey-7 q-mb-md">
            Descreva os serviços inspecionados, conformidades técnicas, eventuais não conformidades ou orientações fornecidas à contratada:
          </div>

          <q-input
            v-model="descricao"
            type="textarea"
            rows="6"
            outlined
            placeholder="Relatório circunstanciado da vistoria técnica realizada..."
            :rules="[val => (val && val.trim().length >= 10) || 'A descrição técnica da vistoria deve conter no mínimo 10 caracteres.']"
          />
        </q-card-section>
      </q-card>

      <!-- Card Registro Fotográfico -->
      <q-card class="card-rounded shadow-1">
        <q-card-section>
          <div class="text-subtitle1 text-weight-bold text-primary q-mb-sm">
            3. Registro Fotográfico (Câmera / Upload)
          </div>
          <div class="text-caption text-grey-7 q-mb-md">
            Anexe fotos de detalhes inspecionados. Você pode capturar diretamente com a câmera do celular.
          </div>

          <q-file
            v-model="arquivosFotos"
            label="Selecionar ou tirar fotos"
            outlined
            multiple
            append
            use-chips
            accept="image/*"
            capture="environment"
            @update:model-value="processarArquivosFotos"
          >
            <template v-slot:prepend>
              <q-icon name="photo_camera" />
            </template>
          </q-file>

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
                    label="Visível na galeria pública"
                    dense
                    color="accent"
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
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import apiService from 'src/services/api'
import { useQuasar } from 'quasar'

const $q = useQuasar()
const route = useRoute()
const router = useRouter()

const obraId = computed(() => route.params.id || route.params.obraId)
const obra = ref(null)
const descricao = ref('')
const climaSelecionado = ref(['seco', 'ensolarado'])
const arquivosFotos = ref([])
const listaFotos = ref([])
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

function processarArquivosFotos(arquivos) {
  if (!arquivos) return
  for (const arq of arquivos) {
    const preview = URL.createObjectURL(arq)
    listaFotos.value.push({
      file: arq,
      preview: preview,
      legenda: '',
      publico: true,
    })
  }
  arquivosFotos.value = []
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

async function salvarVistoria() {
  if (!descricao.value || descricao.value.trim().length < 10) {
    $q.notify({ type: 'warning', message: 'Informe a descrição técnica da vistoria.' })
    return
  }

  salvando.value = true
  try {
    const payload = {
      obra: obra.value.id,
      descricao: descricao.value.trim(),
      clima: climaSelecionado.value,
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

onMounted(() => {
  carregarObra()
})
</script>
