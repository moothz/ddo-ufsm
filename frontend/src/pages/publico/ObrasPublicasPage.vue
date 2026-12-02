<template>
  <q-page class="q-pa-md q-pa-lg" style="max-width: 1440px; margin: 0 auto;">
    <!-- Banner de Apresentação -->
    <div class="q-mb-lg">
      <div class="row items-center justify-between">
        <div>
          <h1 class="text-h5 text-weight-bold text-primary q-ma-none">Portal de Transparência de Obras</h1>
          <div class="text-caption text-grey-7">
            Acompanhamento público, físico e fiscal das obras{{ identidadeStore.instituicao_nome ? ` — ${identidadeStore.instituicao_nome}` : '' }}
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
          style="overflow: hidden; width: 100%;"
          @click="$router.push(`/obras/${obra.id}`)"
        >
          <!-- Imagem Destaque ou Placeholder com Proporção Idêntica (16:9) -->
          <q-img
            v-if="obra.foto_destaque"
            :src="obra.foto_destaque"
            :ratio="16/9"
            class="card-media"
          >
            <div class="absolute-top-left text-caption q-pa-xs" style="background: transparent;">
              <q-chip :color="getStatusColor(obra.status)" text-color="white" dense size="sm" class="text-weight-bold shadow-1">
                {{ obra.status_display || obra.status }}
              </q-chip>
            </div>
            <div class="absolute-bottom text-caption q-pa-xs text-center text-weight-bold bg-dark-semi">
              Contrato: {{ obra.numero_contrato || obra.id_obra }}
            </div>
            <template v-slot:error>
              <div class="card-media-placeholder full-width full-height column justify-between q-pa-md bg-primary text-white">
                <div class="row justify-between items-center full-width">
                  <span class="text-caption text-weight-bold text-blue-2">{{ identidadeStore.siglaSistema }}</span>
                  <q-chip :color="getStatusColor(obra.status)" text-color="white" dense size="sm" class="text-weight-bold">
                    {{ obra.status_display || obra.status }}
                  </q-chip>
                </div>
                <div class="column items-center justify-center q-my-auto">
                  <q-icon name="apartment" size="36px" color="blue-2" class="opacity-70 q-mb-xs" />
                  <div class="text-subtitle1 text-weight-bold text-center ellipsis full-width">
                    {{ obra.numero_contrato || obra.id_obra }}
                  </div>
                  <div v-if="obra.numero_contrato && obra.id_obra" class="text-caption text-blue-2 text-center">
                    Ref: {{ obra.id_obra }}
                  </div>
                </div>
                <div class="text-caption text-blue-3 text-center text-weight-medium" style="font-size: 10px;">
                  {{ identidadeStore.siglaPontoOrgao }}
                </div>
              </div>
            </template>
          </q-img>

          <!-- Placeholder Uniforme quando Não Há Imagem (16:9) -->
          <div
            v-else
            class="card-media-placeholder column justify-between q-pa-md text-white"
          >
            <div class="row justify-between items-center full-width">
              <span class="text-caption text-weight-bold text-blue-2">{{ identidadeStore.siglaSistema }}</span>
              <q-chip :color="getStatusColor(obra.status)" text-color="white" dense size="sm" class="text-weight-bold">
                {{ obra.status_display || obra.status }}
              </q-chip>
            </div>
            <div class="column items-center justify-center q-my-auto">
              <q-icon name="apartment" size="36px" color="blue-2" class="opacity-70 q-mb-xs" />
              <div class="text-subtitle1 text-weight-bold text-center ellipsis full-width">
                {{ obra.numero_contrato || obra.id_obra }}
              </div>
              <div v-if="obra.numero_contrato && obra.id_obra" class="text-caption text-blue-2 text-center">
                Ref: {{ obra.id_obra }}
              </div>
            </div>
            <div class="text-caption text-blue-3 text-center text-weight-medium" style="font-size: 10px;">
              {{ identidadeStore.siglaPontoOrgao }}
            </div>
          </div>

          <!-- Corpo do Card -->
          <q-card-section class="q-pa-md q-pb-xs col-grow column justify-between" style="min-width: 0; width: 100%; overflow: hidden;">
            <div>
              <div
                class="text-subtitle2 text-weight-bold text-dark q-mb-xs"
                style="min-height: 2.6em; max-height: 2.8em; overflow: hidden; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; word-break: break-word; overflow-wrap: anywhere; line-height: 1.3;"
              >
                {{ obra.nome || obra.objeto_contratado }}
                <q-tooltip v-if="(obra.nome || obra.objeto_contratado)?.length > 40">
                  {{ obra.nome || obra.objeto_contratado }}
                </q-tooltip>
              </div>
              <div
                class="text-caption text-grey-7 q-mb-sm"
                style="min-height: 2.7em; max-height: 2.9em; overflow: hidden; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; word-break: break-word; overflow-wrap: anywhere; line-height: 1.35;"
              >
                {{ (obra.nome && obra.nome !== obra.objeto_contratado) ? obra.objeto_contratado : (obra.descricao || obra.objeto_contratado) }}
                <q-tooltip v-if="obra.objeto_contratado?.length > 60">
                  {{ obra.objeto_contratado }}
                </q-tooltip>
              </div>
            </div>

            <!-- Endereço com Truncate Seguro e Sem Estouro -->
            <div class="text-caption text-grey-6 row items-center no-wrap q-mt-auto" style="width: 100%; min-width: 0;">
              <q-icon name="place" size="14px" color="primary" class="q-mr-xs flex-shrink-0" />
              <span class="ellipsis col" style="min-width: 0;">{{ obra.endereco || identidadeStore.campus_padrao || 'Local não informado' }}</span>
              <q-tooltip v-if="obra.endereco">{{ obra.endereco }}</q-tooltip>
            </div>
          </q-card-section>

          <!-- Barra de Progresso Físico-Financeiro -->
          <q-card-section class="q-pt-none" style="width: 100%; min-width: 0;">
            <q-separator class="q-my-sm" />
            <div class="row justify-between items-center text-caption q-mb-xs" style="width: 100%; min-width: 0;">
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
import { useIdentidadeStore } from 'src/stores/identidade'

const $q = useQuasar()
const identidadeStore = useIdentidadeStore()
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
  border-radius: 8px;
  border: 1px solid #e2e8f0;
  overflow: hidden;
}
.card-media {
  width: 100%;
  aspect-ratio: 16 / 9;
}
.card-media-placeholder {
  width: 100%;
  aspect-ratio: 16 / 9;
  background: linear-gradient(145deg, var(--q-primary, #21376b) 0%, color-mix(in srgb, var(--q-primary, #21376b) 80%, #000000) 100%);
  position: relative;
  overflow: hidden;
}
.bg-dark-semi {
  background: rgba(0, 0, 0, 0.65);
}
.opacity-70 {
  opacity: 0.75;
}
.hover-card {
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}
.hover-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(33, 55, 107, 0.15) !important;
}
.flex-shrink-0 {
  flex-shrink: 0;
}
</style>
