<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <!-- Cabeçalho Principal -->
    <div class="q-mb-lg">
      <h1 class="text-h5 text-weight-bold text-primary q-ma-none">Obras</h1>
      <div class="text-subtitle2 text-grey-7">Acompanhamento geral e fiscalização técnica de contratos</div>
    </div>

    <div v-if="loading" class="text-center q-py-xl">
      <q-spinner-dots size="48px" color="primary" />
    </div>

    <div v-else-if="obras.length === 0" class="text-center q-py-xl">
      <q-icon name="domain_disabled" size="64px" color="grey-4" />
      <div class="text-h6 text-grey-6 q-mt-md">Nenhuma obra cadastrada no sistema</div>
      <div class="text-caption text-grey-5">Nenhum contrato ativo foi localizado no momento.</div>
    </div>

    <div v-else>
      <!-- SEÇÃO 1: Suas Obras Vinculadas -->
      <section class="q-mb-xl">
        <div class="row items-center justify-between q-mb-md">
          <div class="row items-center q-gutter-sm">
            <q-icon name="verified_user" size="26px" color="accent" />
            <div>
              <div class="text-h6 text-weight-bold text-primary row items-center q-gutter-xs">
                <span>Suas Obras Vinculadas</span>
                <q-badge color="accent" text-color="white" class="text-weight-bold q-ml-sm">
                  {{ obrasVinculadas.length }}
                </q-badge>
              </div>
              <div class="text-caption text-grey-7">
                Obras sob sua fiscalização técnica direta. Acesso completo para aprovar medições, validar diários e gerenciar vistorias.
              </div>
            </div>
          </div>
        </div>

        <div v-if="obrasVinculadas.length === 0" class="card-rounded bg-grey-1 q-pa-lg text-center text-grey-7">
          <q-icon name="assignment_late" size="40px" color="grey-5" class="q-mb-xs" />
          <div class="text-weight-medium">Nenhuma obra vinculada diretamente à sua matrícula</div>
          <div class="text-caption text-grey-5">O administrador pode vincular seu perfil às obras de sua responsabilidade técnica.</div>
        </div>

        <div v-else class="row q-col-gutter-lg">
          <div v-for="obra in obrasVinculadas" :key="obra.id" class="col-12 col-md-6">
            <q-card class="card-rounded shadow-1 hover-shadow transition">
              <q-card-section>
                <!-- Badges alinhados na direita superior -->
                <div class="row items-center justify-end q-gutter-xs q-mb-sm">
                  <q-badge color="accent" class="text-caption">
                    <q-icon name="verified" size="12px" class="q-mr-xs" /> Fiscal Vinculado
                  </q-badge>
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
                    <strong>Valor: </strong><span class="text-weight-bold text-primary">{{ formatMoeda(obra.valor_contrato_atualizado ?? obra.valor_contrato) }}</span>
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

                <!-- Botões de Ação por Módulo (Vinculada: Ação Completa) -->
                <div class="row q-col-gutter-sm">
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
                    />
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
                    />
                  </div>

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
      </section>

      <!-- DIVISOR HORIZONTAL ENTRE AS SEÇÕES -->
      <div class="q-my-xl">
        <q-separator style="height: 2px; background-color: #cfd8dc;" />
      </div>

      <!-- SEÇÃO 2: Demais Obras Cadastradas (Apenas Consulta) -->
      <section class="q-pb-xl">
        <div class="row items-center justify-between q-mb-md">
          <div class="row items-center q-gutter-sm">
            <q-icon name="visibility" size="26px" color="blue-grey-7" />
            <div>
              <div class="text-h6 text-weight-bold text-grey-8 row items-center q-gutter-xs">
                <span>Demais Obras Cadastradas</span>
                <q-badge color="blue-grey-6" text-color="white" class="text-weight-bold q-ml-sm">
                  {{ outrasObras.length }}
                </q-badge>
              </div>
              <div class="text-caption text-grey-7">
                Obras institucionais disponíveis para consulta de dados, orçamentos e relatórios. Ações de fiscalização restritas aos engenheiros vinculados.
              </div>
            </div>
          </div>
        </div>

        <div v-if="outrasObras.length === 0" class="card-rounded bg-grey-1 q-pa-lg text-center text-grey-7">
          <div class="text-caption text-grey-5">Nenhuma outra obra cadastrada na instituição.</div>
        </div>

        <div v-else class="row q-col-gutter-lg">
          <div v-for="obra in outrasObras" :key="obra.id" class="col-12 col-md-6">
            <q-card class="card-rounded shadow-1 bg-grey-1 hover-shadow transition">
              <q-card-section>
                <!-- Badges alinhados na direita superior -->
                <div class="row items-center justify-end q-gutter-xs q-mb-sm">
                  <q-badge color="blue-grey-6" class="text-caption">
                    <q-icon name="visibility" size="12px" class="q-mr-xs" /> Apenas Consulta
                  </q-badge>
                  <q-badge color="grey-8" class="text-subtitle2 q-px-sm">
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

                <div class="row q-col-gutter-sm text-caption text-grey-8 bg-white q-pa-sm rounded-borders q-mb-sm" style="border: 1px solid #e0e0e0;">
                  <div class="col-12 col-sm-6 ellipsis">
                    <strong>Empresa: </strong>{{ obra.empresa_nome || obra.empresa_detalhes?.razao_social || obra.empresa_detalhes?.nome || 'Não definida' }}
                  </div>
                  <div class="col-12 col-sm-6 text-sm-right">
                    <strong>Valor: </strong><span class="text-weight-bold text-grey-9">{{ formatMoeda(obra.valor_contrato_atualizado ?? obra.valor_contrato) }}</span>
                  </div>
                </div>

                <!-- Seção de KPIs da Obra -->
                <div class="q-pa-sm bg-white rounded-borders q-mb-md" style="border: 1px solid #e0e0e0;">
                  <div class="row items-center justify-between q-mb-xs text-caption">
                    <div class="text-weight-medium text-grey-8 row items-center">
                      <q-icon name="trending_up" size="16px" color="blue-grey" class="q-mr-xs" />
                      <span>Execução Físico-Financeira</span>
                    </div>
                    <div class="text-weight-bold text-grey-8">
                      {{ obra.percentual_executado || 0 }}%
                    </div>
                  </div>
                  <q-linear-progress
                    :value="(obra.percentual_executado || 0) / 100"
                    color="blue-grey-6"
                    track-color="grey-3"
                    rounded
                    size="8px"
                    class="q-mb-sm"
                  />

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
                      <div class="text-weight-bold text-grey-9 ellipsis">
                        {{ obra.dias_restantes !== undefined && obra.dias_restantes !== null ? `${obra.dias_restantes} dias` : '-' }}
                      </div>
                    </div>
                  </div>
                </div>

                <!-- Botões de Ação por Módulo (Demais Obras: Consulta) -->
                <div class="row q-col-gutter-sm">
                  <div class="col-4">
                    <q-btn
                      outline
                      color="blue-grey-8"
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
                      color="blue-grey-8"
                      icon="request_quote"
                      label="Orçamento"
                      no-caps
                      class="full-width btn-action"
                      :to="`/engenheiro/obras/${obra.id}/orcamento`"
                    />
                  </div>
                  <div class="col-4">
                    <q-btn
                      outline
                      color="blue-grey-8"
                      icon="calendar_month"
                      label="Cronograma"
                      no-caps
                      class="full-width btn-action"
                      :to="`/engenheiro/obras/${obra.id}/cronograma`"
                    />
                  </div>

                  <div class="col-4">
                    <q-btn
                      outline
                      color="blue-grey-8"
                      icon="menu_book"
                      :label="`Diários (${obra.total_diarios || 0})`"
                      no-caps
                      class="full-width btn-action"
                      :to="`/engenheiro/obras/${obra.id}/diarios`"
                    />
                  </div>
                  <div class="col-4">
                    <q-btn
                      outline
                      color="blue-grey-8"
                      icon="payments"
                      :label="`Medições (${obra.total_medicoes || 0})`"
                      no-caps
                      class="full-width btn-action"
                      :to="`/engenheiro/obras/${obra.id}/medicoes`"
                    />
                  </div>
                  <div class="col-4">
                    <q-btn
                      outline
                      color="blue-grey-8"
                      icon="engineering"
                      :label="`Vistorias (${obra.total_vistorias || 0})`"
                      no-caps
                      class="full-width btn-action"
                      :to="`/engenheiro/obras/${obra.id}/vistorias`"
                    />
                  </div>

                  <div class="col-6">
                    <q-btn
                      outline
                      color="grey-7"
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
                      color="grey-7"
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
      </section>
    </div>
  </q-page>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import apiService from 'src/services/api'
import { useQuasar } from 'quasar'

const $q = useQuasar()
const obras = ref([])
const loading = ref(false)

const obrasVinculadas = computed(() => {
  return obras.value.filter(o => o.is_vinculado)
})

const outrasObras = computed(() => {
  return obras.value.filter(o => !o.is_vinculado)
})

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
