<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <!-- Header -->
    <div class="row items-center justify-between q-mb-lg">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round icon="arrow_back" color="primary" @click="$router.back()" />
        <div>
          <h1 class="text-h5 text-weight-bold text-primary q-ma-none">
            Log de Auditoria
          </h1>
          <div class="text-caption text-grey-7">
            Histórico de ações e alterações no sistema
          </div>
        </div>
      </div>
    </div>

    <!-- Filtros -->
    <q-card class="card-rounded shadow-1 q-mb-lg">
      <q-card-section>
        <div class="row q-col-gutter-md items-end">
          <div class="col-12 col-sm-4">
            <q-select
              v-model="filtroModelo"
              :options="opcoesModelo"
              label="Filtrar por Módulo"
              clearable
              outlined
              dense
              emit-value
              map-options
              @update:model-value="buscar"
            />
          </div>

          <div class="col-12 col-sm-4">
            <q-select
              v-model="filtroObra"
              :options="opcoesObras"
              label="Filtrar por Obra"
              clearable
              outlined
              dense
              emit-value
              map-options
              option-value="id"
              option-label="label"
              @update:model-value="buscar"
            />
          </div>

          <div class="col-12 col-sm-4 row q-gutter-sm">
            <q-btn
              color="primary"
              icon="search"
              label="Buscar"
              unelevated
              no-caps
              @click="buscar"
            />
            <q-btn
              flat
              icon="clear"
              label="Limpar"
              color="grey-7"
              no-caps
              @click="limparFiltros"
            />
          </div>
        </div>
      </q-card-section>
    </q-card>

    <!-- Estado de carregamento -->
    <div v-if="carregando" class="row justify-center q-py-xl">
      <q-spinner-dots color="primary" size="40px" />
    </div>

    <!-- Sem resultados -->
    <q-card v-else-if="!carregando && registros.length === 0" class="card-rounded shadow-1">
      <q-card-section class="text-center q-py-xl">
        <q-icon name="history" size="64px" color="grey-4" />
        <div class="text-h6 text-grey-6 q-mt-md">Nenhum registro encontrado</div>
        <div class="text-body2 text-grey-5 q-mt-xs">
          Tente ajustar os filtros para ver mais resultados.
        </div>
      </q-card-section>
    </q-card>

    <!-- Timeline de auditoria -->
    <div v-else>
      <q-timeline color="primary" layout="comfortable">
        <q-timeline-entry
          v-for="registro in registros"
          :key="registro.id"
          :icon="getIcone(registro)"
          :color="getCor(registro)"
          :subtitle="formatarData(registro.timestamp)"
        >
          <template #title>
            <div class="row items-center q-gutter-xs">
              <q-badge :color="getCor(registro)" class="text-weight-medium">
                {{ getAcaoLabel(registro.action) }}
              </q-badge>
              <span class="text-weight-medium text-dark">
                {{ getModeloLabel(registro.content_type) }}
              </span>
            </div>
          </template>

          <q-card class="card-rounded shadow-1 q-mt-xs">
            <q-card-section class="q-pa-md">
              <!-- Ator -->
              <div class="row items-center q-gutter-sm q-mb-sm">
                <q-icon
                  :name="getIconeAtorTipo(registro.actor)"
                  size="20px"
                  :color="getCorAtorTipo(registro.actor)"
                />
                <span class="text-body2 text-weight-medium">
                  {{ registro.actor ? registro.actor.nome : 'Sistema' }}
                </span>
                <q-badge
                  v-if="registro.actor"
                  :color="getCorAtorTipo(registro.actor)"
                  outline
                  class="text-caption"
                >
                  {{ getTipoAtorLabel(registro.actor) }}
                </q-badge>
              </div>

              <!-- Objeto -->
              <div class="text-caption text-grey-7 q-mb-sm">
                Objeto: {{ registro.object_repr || `ID ${registro.object_id}` }}
              </div>

              <!-- Alterações -->
              <div v-if="registro.changes && Object.keys(registro.changes).length > 0">
                <div class="text-caption text-grey-6 q-mb-xs text-weight-medium">Alterações:</div>
                <div
                  v-for="(change, campo) in registro.changes"
                  :key="campo"
                  class="row q-gutter-xs items-start q-mb-xs"
                >
                  <q-chip
                    dense
                    square
                    color="grey-2"
                    text-color="dark"
                    class="text-caption"
                    style="font-weight: 600"
                  >
                    {{ formatarCampo(campo) }}
                  </q-chip>
                  <div class="text-caption column">
                    <span v-if="Array.isArray(change) && change.length === 2">
                      <span class="text-negative line-through">{{ formatarValor(change[0]) }}</span>
                      <q-icon name="arrow_forward" size="12px" color="grey-5" class="q-mx-xs" />
                      <span class="text-positive">{{ formatarValor(change[1]) }}</span>
                    </span>
                    <span v-else>{{ formatarValor(change) }}</span>
                  </div>
                </div>
              </div>

              <!-- IP -->
              <div v-if="registro.remote_addr" class="text-caption text-grey-4 q-mt-xs">
                IP: {{ registro.remote_addr }}
              </div>
            </q-card-section>
          </q-card>
        </q-timeline-entry>
      </q-timeline>

      <!-- Paginação -->
      <div class="row justify-center q-mt-lg" v-if="numPaginas > 1">
        <q-pagination
          v-model="paginaAtual"
          :max="numPaginas"
          :max-pages="7"
          boundary-links
          direction-links
          color="primary"
          @update:model-value="buscar"
        />
      </div>
    </div>
  </q-page>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useQuasar } from 'quasar'
import apiService from 'src/services/api'
import { useIdentidadeStore } from 'src/stores/identidade'

const $q = useQuasar()
const route = useRoute()
const identidadeStore = useIdentidadeStore()

const carregando = ref(false)
const registros = ref([])
const paginaAtual = ref(1)
const numPaginas = ref(1)
const totalRegistros = ref(0)

const filtroModelo = ref(null)
const filtroObra = ref(null)
const opcoesObras = ref([])

const opcoesModelo = [
  { label: 'Todos', value: null },
  { label: 'Medições', value: 'medicao' },
  { label: 'Diários', value: 'diario' },
  { label: 'Obras', value: 'obra' },
  { label: 'Engenheiros', value: 'engenheiro' },
  { label: 'Empresas', value: 'empresa' },
]

async function carregarObras() {
  try {
    const resp = await apiService.getObras()
    opcoesObras.value = (resp.data.results || resp.data).map(o => ({
      id: o.id,
      label: `[${o.id_obra}] ${o.nome || o.objeto_contratado?.substring(0, 40)}`,
    }))
  } catch (e) {
    console.error('Erro ao carregar obras:', e)
  }
}

async function buscar() {
  carregando.value = true
  try {
    const params = { page: paginaAtual.value }
    if (filtroModelo.value) params.modelo = filtroModelo.value
    if (filtroObra.value) params.obra = filtroObra.value

    const resp = await apiService.getAuditoria(params)
    const data = resp.data

    registros.value = data.results || []
    numPaginas.value = data.num_pages || 1
    totalRegistros.value = data.count || 0
  } catch (e) {
    $q.notify({
      type: 'negative',
      message: 'Erro ao carregar auditoria.',
    })
  } finally {
    carregando.value = false
  }
}

function limparFiltros() {
  filtroModelo.value = null
  filtroObra.value = null
  paginaAtual.value = 1
  buscar()
}

// Formatação
function formatarData(ts) {
  if (!ts) return ''
  const d = new Date(ts)
  return d.toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'medium' })
}

function formatarCampo(campo) {
  const mapa = {
    status: 'Status',
    justificativa_retorno: 'Justificativa de Retorno',
    flag_retorno: 'Flag de Retorno',
    aprovada_por: 'Aprovada por',
    data_aprovacao: 'Data de Aprovação',
    descricao: 'Descrição',
    visto_por: 'Visto por',
    data_visto: 'Data do Visto',
    id_obra: 'ID da Obra',
    nome: 'Nome',
    valor_contrato: 'Valor do Contrato',
    data_inicio: 'Data de Início',
    prazo_dias: 'Prazo Original (dias)',
    previsao_termino: 'Previsão de Término',
    numero_aditivos: 'Nº de Aditivos',
    dias: 'Dias Adicionados',
    valor: 'Valor',
    ordem: 'Ordem',
    sequencia: 'Sequência Financeira',
    data_aditivo: 'Data do Aditivo',
    data_reajuste: 'Data do Reajuste',
    limiar_alerta_dias: 'Limiar de Alerta',
    empresa: 'Empresa',
    siape: 'Matrícula',
    cnpj: 'CNPJ',
    razao_social: 'Razão Social',
  }
  return mapa[campo] || campo
}

function formatarValor(valor) {
  if (valor === null || valor === undefined || valor === '') return '(vazio)'
  if (typeof valor === 'boolean') return valor ? 'Sim' : 'Não'
  return String(valor)
}

function getAcaoLabel(acao) {
  const mapa = { criar: 'Criação', atualizar: 'Atualização', deletar: 'Exclusão' }
  return mapa[acao] || acao
}

function getModeloLabel(modelo) {
  const mapa = {
    medicao: 'Medição',
    diario: 'Diário',
    obra: 'Obra',
    aditivoprazo: 'Aditivo de Prazo',
    aditivovalor: 'Aditivo de Valor',
    reajustecontratual: 'Reajuste Contratual',
    engenheiro: 'Engenheiro',
    empresa: 'Empresa',
  }
  return mapa[modelo] || modelo
}

function getIcone(registro) {
  const mapa = {
    criar: 'add_circle',
    atualizar: 'edit',
    deletar: 'delete',
  }
  return mapa[registro.action] || 'history'
}

function getCor(registro) {
  const mapa = {
    criar: 'positive',
    atualizar: 'primary',
    deletar: 'negative',
  }
  return mapa[registro.action] || 'grey'
}

function getIconeAtorTipo(actor) {
  if (!actor) return 'computer'
  const mapa = {
    proinfra: 'admin_panel_settings',
    engenheiro: 'engineering',
    empresa: 'business',
  }
  return mapa[actor.tipo] || 'person'
}

function getCorAtorTipo(actor) {
  if (!actor) return 'grey'
  const mapa = {
    proinfra: 'primary',
    engenheiro: 'secondary',
    empresa: 'accent',
  }
  return mapa[actor.tipo] || 'grey'
}

function getTipoAtorLabel(actor) {
  if (!actor) return ''
  const mapa = {
    proinfra: identidadeStore.orgao_sigla || 'Administração',
    engenheiro: 'Engenheiro',
    empresa: 'Empresa',
  }
  return mapa[actor.tipo] || actor.tipo
}

onMounted(async () => {
  // Pré-selecionar obra se vier por querystring
  if (route.query.obra) {
    filtroObra.value = parseInt(route.query.obra)
  }
  await carregarObras()
  await buscar()
})
</script>

<style scoped>
.line-through {
  text-decoration: line-through;
}
</style>
