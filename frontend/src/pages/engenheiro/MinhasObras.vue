<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <div class="q-mb-lg">
      <h1 class="text-h5 text-weight-bold text-primary q-ma-none">Minhas Obras</h1>
      <div class="text-subtitle2 text-grey-7">Obras sob sua fiscalização técnica e gerenciamento</div>
    </div>

    <div v-if="loading" class="text-center q-py-xl">
      <q-spinner-dots size="48px" color="primary" />
    </div>

    <div v-else-if="obras.length === 0" class="text-center q-py-xl">
      <q-icon name="domain_disabled" size="64px" color="grey-4" />
      <div class="text-h6 text-grey-6 q-mt-md">Nenhuma obra vinculada ao seu SIAPE</div>
      <div class="text-caption text-grey-5">O administrador do PROINFRA precisa vincular seu perfil às obras.</div>
    </div>

    <div v-else class="row q-col-gutter-lg">
      <div v-for="obra in obras" :key="obra.id" class="col-12 col-md-6">
        <q-card class="card-rounded shadow-1 hover-shadow transition">
          <q-card-section>
            <!-- Badges alinhados na direita superior -->
            <div class="row items-center justify-end q-gutter-xs q-mb-sm">
              <q-badge color="primary" class="text-subtitle2 q-px-sm">
                {{ obra.id_obra }} <span v-if="obra.numero_contrato" class="text-weight-regular q-ml-xs">· Contrato {{ obra.numero_contrato }}</span>
              </q-badge>
              <q-badge :color="getStatusColor(obra.status)" class="text-caption">
                {{ getStatusLabel(obra.status) }}
              </q-badge>
            </div>

            <div class="text-subtitle1 text-weight-bold text-grey-9 q-mb-xs">
              {{ obra.nome || obra.objeto_contratado }}
            </div>
            <div class="text-body2 text-grey-7 ellipsis-2-lines q-mb-md">
              {{ obra.objeto_contratado }}
            </div>

            <div class="row q-col-gutter-sm text-caption text-grey-8 bg-grey-1 q-pa-sm rounded-borders q-mb-sm">
              <div class="col-12 col-sm-6 ellipsis">
                <strong>Empresa: </strong>{{ obra.empresa_nome || obra.empresa_detalhes?.razao_social || obra.empresa_detalhes?.nome || 'Não definida' }}
              </div>
              <div class="col-12 col-sm-6 text-sm-right">
                <strong>Valor: </strong><span class="text-weight-bold text-primary">{{ formatMoeda(obra.valor_contrato) }}</span>
              </div>
            </div>

            <!-- Seção de KPIs da Obra -->
            <div class="q-pa-sm bg-grey-1 rounded-borders q-mb-md" style="border: 1px solid #e0e0e0;">
              <!-- Barra de Progresso Físico-Financeiro -->
              <div class="row items-center justify-between q-mb-xs text-caption">
                <div class="text-weight-medium text-grey-8 row items-center">
                  <q-icon name="trending_up" size="16px" color="primary" class="q-mr-xs" />
                  <span>Execução Físico-Financeira</span>
                </div>
                <div class="text-weight-bold text-primary">
                  {{ obra.percentual_executado || 0 }}%
                </div>
              </div>
              <q-linear-progress
                :value="(obra.percentual_executado || 0) / 100"
                color="primary"
                track-color="grey-3"
                rounded
                size="8px"
                class="q-mb-sm"
              />

              <!-- Métricas Rápidas -->
              <div class="row q-col-gutter-xs text-caption text-center">
                <div class="col-4">
                  <div class="text-grey-6" style="font-size: 11px;">EXECUTADO</div>
                  <div class="text-weight-bold text-grey-9 ellipsis">{{ formatMoeda(obra.valor_executado || 0) }}</div>
                </div>
                <div class="col-4" style="border-left: 1px solid #e0e0e0; border-right: 1px solid #e0e0e0;">
                  <div class="text-grey-6" style="font-size: 11px;">DIAS DE OBRA</div>
                  <div class="text-weight-bold text-grey-9">{{ obra.dias_de_obra || 0 }} dias</div>
                </div>
                <div class="col-4">
                  <div class="text-grey-6" style="font-size: 11px;">DIAS RESTANTES</div>
                  <div
                    class="text-weight-bold ellipsis"
                    :class="obra.dias_restantes !== undefined && obra.dias_restantes <= 30 && obra.dias_restantes > 0 ? 'text-warning' : (obra.dias_restantes === 0 && obra.status === 'ativa') ? 'text-negative' : 'text-grey-9'"
                  >
                    {{ obra.dias_restantes !== undefined && obra.dias_restantes !== null ? `${obra.dias_restantes} dias` : '-' }}
                  </div>
                </div>
              </div>
            </div>

            <!-- Botões de Ação por Módulo -->
            <div class="row q-col-gutter-sm">
              <!-- Linha 1: Dashboard - Orçamento - Cronograma (3 botões) -->
              <div class="col-4">
                <q-btn
                  outline
                  color="green-9"
                  icon="dashboard"
                  label="Dashboard"
                  no-caps
                  class="full-width btn-action"
                  :to="`/engenheiro/obras/${obra.id}/dashboard`"
                />
              </div>
              <div class="col-4">
                <q-btn
                  outline
                  :color="obra.has_orcamento ? 'primary' : 'negative'"
                  icon="request_quote"
                  label="Orçamento"
                  no-caps
                  class="full-width btn-action"
                  :to="`/engenheiro/obras/${obra.id}/orcamento`"
                >
                  <q-tooltip v-if="!obra.has_orcamento">Nenhum orçamento cadastrado ainda</q-tooltip>
                </q-btn>
              </div>
              <div class="col-4">
                <q-btn
                  outline
                  :color="obra.has_cronograma ? 'primary' : 'negative'"
                  icon="calendar_month"
                  label="Cronograma"
                  no-caps
                  class="full-width btn-action"
                  :to="`/engenheiro/obras/${obra.id}/cronograma`"
                >
                  <q-tooltip v-if="!obra.has_cronograma">Nenhum cronograma cadastrado ainda</q-tooltip>
                </q-btn>
              </div>

              <!-- Linha 2: Diários - Medições - Vistorias (3 botões) -->
              <div class="col-4">
                <q-btn
                  outline
                  :color="obra.diarios_pendentes > 0 ? 'warning' : 'primary'"
                  icon="menu_book"
                  :label="`Diários (${obra.total_diarios || 0})`"
                  no-caps
                  class="full-width btn-action"
                  :to="`/engenheiro/obras/${obra.id}/diarios`"
                >
                  <q-badge
                    v-if="obra.diarios_pendentes > 0"
                    color="warning"
                    text-color="dark"
                    floating
                    rounded
                    class="text-weight-bold"
                  >
                    {{ obra.diarios_pendentes }}
                  </q-badge>
                  <q-tooltip v-if="obra.diarios_pendentes > 0">{{ obra.diarios_pendentes }} diário(s) aguardando visto</q-tooltip>
                </q-btn>
              </div>
              <div class="col-4">
                <q-btn
                  outline
                  :color="obra.medicoes_pendentes > 0 ? 'warning' : 'primary'"
                  icon="payments"
                  :label="`Medições (${obra.total_medicoes || 0})`"
                  no-caps
                  class="full-width btn-action"
                  :to="`/engenheiro/obras/${obra.id}/medicoes`"
                >
                  <q-badge
                    v-if="obra.medicoes_pendentes > 0"
                    color="warning"
                    text-color="dark"
                    floating
                    rounded
                    class="text-weight-bold"
                  >
                    {{ obra.medicoes_pendentes }}
                  </q-badge>
                  <q-tooltip v-if="obra.medicoes_pendentes > 0">{{ obra.medicoes_pendentes }} medição(ões) aguardando análise</q-tooltip>
                </q-btn>
              </div>
              <div class="col-4">
                <q-btn
                  outline
                  color="secondary"
                  icon="engineering"
                  :label="`Vistorias (${obra.total_vistorias || 0})`"
                  no-caps
                  class="full-width btn-action"
                  :to="`/engenheiro/obras/${obra.id}/vistorias`"
                />
              </div>

              <!-- Linha 3: Galeria - Documentos (2 botões mais largos) -->
              <div class="col-6">
                <q-btn
                  outline
                  color="grey-8"
                  icon="photo_library"
                  :label="`Galeria (${obra.total_fotos || 0})`"
                  no-caps
                  class="full-width btn-action"
                  :to="`/engenheiro/obras/${obra.id}/galeria`"
                />
              </div>
              <div class="col-6">
                <q-btn
                  outline
                  color="grey-8"
                  icon="folder"
                  :label="`Documentos (${obra.total_documentos || 0})`"
                  no-caps
                  class="full-width btn-action"
                  :to="`/engenheiro/obras/${obra.id}/documentos`"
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
import { ref, onMounted } from 'vue'
import apiService from 'src/services/api'
import { useQuasar } from 'quasar'

const $q = useQuasar()
const obras = ref([])
const loading = ref(false)

async function carregarObras() {
  loading.value = true
  try {
    const res = await apiService.getObras()
    obras.value = res.data.results || res.data || []
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar obras do engenheiro.' })
  } finally {
    loading.value = false
  }
}

function getStatusLabel(status) {
  const map = { ativa: 'Ativa', paralisada: 'Paralisada', concluida: 'Concluída', cancelada: 'Cancelada' }
  return map[status] || status
}

function getStatusColor(status) {
  const map = { ativa: 'positive', paralisada: 'warning', concluida: 'secondary', cancelada: 'negative' }
  return map[status] || 'grey'
}

function formatMoeda(val) {
  if (val === null || val === undefined) return 'R$ 0,00'
  return Number(val).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

onMounted(() => {
  carregarObras()
})
</script>

<style scoped>
.hover-shadow:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1) !important;
}
.btn-action {
  height: 40px;
  font-weight: 500;
  font-size: 13px;
}
</style>
