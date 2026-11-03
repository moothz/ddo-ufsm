<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <!-- Banner de Apresentação -->
    <div class="q-mb-lg">
      <div class="row items-center justify-between">
        <div>
          <h1 class="text-h5 text-weight-bold text-primary q-ma-none">Portal de Transparência de Obras</h1>
          <div class="text-caption text-grey-7">
            Acompanhamento público, físico e fiscal das obras da Universidade Federal de Santa Maria
          </div>
        </div>
        <q-btn
          flat
          icon="refresh"
          label="Atualizar"
          color="primary"
          no-caps
          :loading="loading"
          @click="carregarObras"
        />
      </div>
    </div>

    <!-- Barra de Filtros / Busca -->
    <div class="row q-col-gutter-md q-mb-lg items-center">
      <div class="col-12 col-sm-8 col-md-6">
        <q-input
          v-model="searchQuery"
          outlined
          dense
          placeholder="Buscar por nome, objeto ou endereço..."
          clearable
          debounce="300"
          class="bg-white"
          @update:model-value="carregarObras"
        >
          <template v-slot:append>
            <q-icon name="search" color="primary" />
          </template>
        </q-input>
      </div>

      <div class="col-12 col-sm-4 col-md-3">
        <q-select
          v-model="filtroStatus"
          :options="['Todos', 'Ativa', 'Paralisada', 'Concluída']"
          outlined
          dense
          label="Status da Obra"
          class="bg-white"
          @update:model-value="carregarObras"
        />
      </div>
    </div>

    <!-- Loading / Feedback -->
    <div v-if="loading" class="text-center q-py-xl">
      <q-spinner-dots size="48px" color="primary" />
      <div class="text-grey-7 q-mt-md">Carregando obras públicas...</div>
    </div>

    <!-- Estado Vazio -->
    <div v-else-if="obras.length === 0" class="text-center q-py-xl">
      <q-icon name="search_off" size="64px" color="grey-4" />
      <div class="text-h6 text-grey-6 q-mt-md">Nenhuma obra encontrada</div>
      <div class="text-caption text-grey-5">Tente modificar os termos de busca ou filtros selecionados.</div>
    </div>

    <!-- Grid de Obras Públicas -->
    <div v-else class="row q-col-gutter-md">
      <div
        v-for="obra in obras"
        :key="obra.id"
        class="col-12 col-sm-6 col-md-4 col-lg-3"
      >
        <q-card
          class="shadow-1 card-rounded cursor-pointer full-height column justify-between hover-card bg-white"
          @click="$router.push(`/obras/${obra.id}`)"
        >
          <!-- Imagem Destaque ou Banner Padrão -->
          <q-img
            v-if="obra.foto_destaque"
            :src="obra.foto_destaque"
            :ratio="16/9"
            class="rounded-top-borders"
          >
            <div class="absolute-top-left text-caption q-pa-xs">
              <q-chip :color="getStatusColor(obra.status)" text-color="white" dense size="sm" class="text-weight-bold">
                {{ obra.status_display || obra.status }}
              </q-chip>
            </div>
            <div class="absolute-bottom text-caption q-pa-xs text-center text-weight-bold bg-dark-semi">
              Contrato: {{ obra.numero_contrato || obra.id_obra }}
            </div>
          </q-img>
          <div v-else class="bg-primary text-white text-center q-pa-md rounded-top-borders">
            <div class="row justify-between items-center q-mb-xs">
              <span class="text-caption text-weight-bold text-blue-2">DDO UFSM</span>
              <q-chip :color="getStatusColor(obra.status)" text-color="white" dense size="sm" class="text-weight-bold">
                {{ obra.status_display || obra.status }}
              </q-chip>
            </div>
            <div class="text-h6 text-weight-bold" style="word-break: break-word;">
              {{ obra.numero_contrato || obra.id_obra }}
            </div>
            <div v-if="obra.numero_contrato && obra.id_obra" class="text-caption text-blue-2">
              Ref: {{ obra.id_obra }}
            </div>
          </div>

          <!-- Corpo do Card -->
          <q-card-section class="q-pb-xs">
            <div
              class="text-subtitle2 text-weight-bold text-dark"
              style="min-height: 40px; max-height: 44px; overflow: hidden; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; word-break: break-word; line-height: 1.25;"
            >
              {{ obra.nome || obra.objeto_contratado }}
              <q-tooltip v-if="(obra.nome || obra.objeto_contratado)?.length > 50">
                {{ obra.nome || obra.objeto_contratado }}
              </q-tooltip>
            </div>
            <div
              class="text-caption text-grey-7 q-mt-xs"
              style="min-height: 36px; max-height: 52px; overflow: hidden; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; word-break: break-word; line-height: 1.3;"
            >
              {{ obra.objeto_contratado }}
              <q-tooltip v-if="obra.objeto_contratado?.length > 70">
                {{ obra.objeto_contratado }}
              </q-tooltip>
            </div>
            <div class="text-caption text-grey-6 q-mt-sm row items-center no-wrap">
              <q-icon name="place" size="14px" color="primary" class="q-mr-xs shrink-0" />
              <span class="ellipsis col" style="word-break: break-word;">{{ obra.endereco || 'Campus UFSM' }}</span>
              <q-tooltip v-if="obra.endereco">{{ obra.endereco }}</q-tooltip>
            </div>
          </q-card-section>

          <!-- Barra de Progresso Físico-Financeiro -->
          <q-card-section class="q-pt-none">
            <q-separator class="q-my-sm" />
            <div class="row justify-between text-caption q-mb-xs">
              <span class="text-grey-7">Progresso Executado:</span>
              <span class="text-weight-bold text-primary">{{ obra.percentual_executado }}%</span>
            </div>
            <q-linear-progress
              :value="obra.percentual_executado / 100"
              color="primary"
              track-color="grey-3"
              rounded
              size="8px"
            />
          </q-card-section>

          <!-- Ação / Rodapé -->
          <q-card-actions align="right" class="q-px-md q-pb-md q-pt-none">
            <q-btn flat dense color="primary" label="Ver Detalhes" icon-right="arrow_forward" no-caps />
          </q-card-actions>
        </q-card>
      </div>
    </div>
  </q-page>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import apiService from 'src/services/api'
import { useQuasar } from 'quasar'

const $q = useQuasar()
const searchQuery = ref('')
const filtroStatus = ref('Todos')
const obras = ref([])
const loading = ref(false)

async function carregarObras() {
  loading.value = true
  try {
    const params = {}
    if (searchQuery.value && searchQuery.value.trim()) {
      params.q = searchQuery.value.trim()
    }
    if (filtroStatus.value && filtroStatus.value !== 'Todos') {
      params.status = filtroStatus.value.toLowerCase()
    }
    const res = await apiService.getObrasPublicas(params)
    obras.value = res.data || []
  } catch (err) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar lista pública de obras.' })
  } finally {
    loading.value = false
  }
}

function getStatusColor(status) {
  const map = {
    ativa: 'positive',
    paralisada: 'warning',
    concluida: 'secondary',
    cancelada: 'negative',
  }
  return map[status] || 'grey'
}

onMounted(() => {
  carregarObras()
})
</script>

<style scoped>
.card-rounded {
  border-radius: 6px;
}
.rounded-top-borders {
  border-top-left-radius: 6px;
  border-top-right-radius: 6px;
}
.hover-card:hover {
  transform: translateY(-3px);
  box-shadow: 0 6px 16px rgba(0, 0, 0, 0.12) !important;
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}
</style>
