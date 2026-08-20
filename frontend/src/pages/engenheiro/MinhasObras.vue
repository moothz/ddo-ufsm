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
            <div class="row items-center justify-between q-mb-sm">
              <div class="row items-center q-gutter-xs">
                <q-badge color="primary" class="text-subtitle2 q-px-sm">
                  {{ obra.id_obra }}
                </q-badge>
                <q-badge :color="getStatusColor(obra.status)" class="text-caption">
                  {{ getStatusLabel(obra.status) }}
                </q-badge>
              </div>
              <div class="text-caption text-grey-7">Contrato: {{ obra.numero_contrato }}</div>
            </div>

            <div class="text-subtitle1 text-weight-bold text-grey-9 q-mb-xs">
              {{ obra.nome || obra.objeto_contratado }}
            </div>
            <div class="text-body2 text-grey-7 ellipsis-2-lines q-mb-md">
              {{ obra.objeto_contratado }}
            </div>

            <div class="row q-col-gutter-sm text-caption text-grey-8 bg-grey-1 q-pa-sm rounded-borders q-mb-md">
              <div class="col-6">
                <strong>Empresa: </strong>{{ obra.empresa_detalhes?.razao_social || obra.empresa_detalhes?.nome || 'Não definida' }}
              </div>
              <div class="col-6">
                <strong>Valor: </strong>{{ formatMoeda(obra.valor_contrato) }}
              </div>
            </div>

            <!-- Botões de Navegação por Módulo -->
            <div class="row q-gutter-xs">
              <q-btn
                outline
                dense
                size="sm"
                color="primary"
                icon="menu_book"
                label="Diários"
                no-caps
                :to="`/engenheiro/obras/${obra.id}/diarios`"
              />
              <q-btn
                outline
                dense
                size="sm"
                color="primary"
                icon="payments"
                label="Medições"
                no-caps
                :to="`/engenheiro/obras/${obra.id}/medicoes`"
              />
              <q-btn
                outline
                dense
                size="sm"
                color="secondary"
                icon="engineering"
                label="Vistorias"
                no-caps
                :to="`/engenheiro/obras/${obra.id}/vistorias`"
              />
              <q-btn
                outline
                dense
                size="sm"
                color="primary"
                icon="request_quote"
                label="Orçamento"
                no-caps
                :to="`/engenheiro/obras/${obra.id}/orcamento`"
              />
              <q-btn
                outline
                dense
                size="sm"
                color="grey-8"
                icon="photo_library"
                label="Galeria"
                no-caps
                :to="`/engenheiro/obras/${obra.id}/galeria`"
              />
              <q-btn
                outline
                dense
                size="sm"
                color="grey-8"
                icon="folder"
                label="Documentos"
                no-caps
                :to="`/engenheiro/obras/${obra.id}/documentos`"
              />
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
</style>
