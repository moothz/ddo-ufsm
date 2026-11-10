<template>
  <q-page class="q-pa-md q-pa-md-lg" v-if="medicao">
    <!-- Header e Ações -->
    <div class="row items-center justify-between q-mb-lg">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round icon="arrow_back" color="primary" @click="voltar" />
        <div>
          <div class="row items-center q-gutter-sm">
            <h1 class="text-h5 text-weight-bold text-primary q-ma-none">
              Medição #{{ medicao.numero }}
            </h1>
            <q-chip
              :color="getStatusColor(medicao.status)"
              text-color="white"
              dense
              class="text-weight-bold"
            >
              {{ medicao.status_display || medicao.status }}
            </q-chip>
          </div>
          <div class="text-caption text-grey-7">
            Obra: [{{ medicao.obra_id_formatado }}] {{ medicao.obra_nome }} | Lançada em {{ formatData(medicao.data_criacao) }}
            <span v-if="medicao.data_inicio && medicao.data_fim" class="text-weight-bold text-primary q-ml-sm">
              | Período: {{ formatData(medicao.data_inicio) }} a {{ formatData(medicao.data_fim) }}
            </span>
          </div>
        </div>
      </div>

      <!-- Botões de Ação por Perfil e Status -->
      <div class="row items-center q-gutter-sm">
        <!-- Botão Exportar PDF da Medição Atual (à esquerda dos botões de ação) -->
        <q-btn
          color="secondary"
          icon="picture_as_pdf"
          label="Exportar PDF"
          unelevated
          no-caps
          :loading="exportandoPdf"
          @click="exportarPdfMedicao"
        />

        <!-- Ações do Engenheiro / PROINFRA -->
        <template v-if="podeAprovarRetornar">
          <q-btn
            v-if="medicao.status === 'submetida'"
            color="accent"
            icon="check_circle"
            label="Aprovar Medição"
            unelevated
            no-caps
            :loading="processando"
            @click="confirmarAprovacao"
          />
          <q-btn
            v-if="medicao.status === 'submetida'"
            color="negative"
            icon="assignment_return"
            label="Retornar Medição"
            unelevated
            no-caps
            @click="abrirModalRetorno"
          />
          <q-btn
            v-if="medicao.status === 'aprovada'"
            outline
            color="warning"
            icon="lock_open"
            label="Reabrir Medição"
            no-caps
            :loading="processando"
            @click="confirmarReabertura"
          />
        </template>

        <!-- Ações da Empresa -->
        <template v-if="authStore.isEmpresa && ['rascunho', 'retornada'].includes(medicao.status)">
          <q-btn
            color="primary"
            icon="send"
            label="Submeter para Aprovação"
            unelevated
            no-caps
            :loading="processando"
            @click="submeterMedicao"
          />
          <q-btn
            outline
            color="secondary"
            icon="edit"
            label="Editar Medição"
            no-caps
            :to="`/empresa/obras/${obraId}/medicoes/${medicao.id}/editar`"
          />
        </template>
      </div>
    </div>

    <!-- Banner de Justificativa de Retorno -->
    <q-banner
      v-if="medicao.status === 'retornada' && medicao.justificativa_retorno"
      class="bg-negative text-white card-rounded q-mb-lg shadow-1"
      rounded
    >
      <template v-slot:avatar>
        <q-icon name="report_problem" color="white" size="32px" />
      </template>
      <div class="text-weight-bold text-subtitle1">Justificativa da Devolução pelo Engenheiro Fiscal:</div>
      <div class="text-body2 q-mt-xs">{{ medicao.justificativa_retorno }}</div>
    </q-banner>

    <!-- Card de Vistoria Pré-Medição Vinculada -->
    <q-card v-if="medicao.vistoria_pre_medicao_data" class="card-rounded shadow-1 q-mb-lg bg-indigo-1">
      <q-card-section class="row items-center justify-between">
        <div class="row items-center q-gutter-sm">
          <q-icon name="verified" color="primary" size="24px" />
          <div>
            <div class="text-subtitle2 text-weight-bold text-primary">
              Vistoria Pré-Medição Vinculada: #{{ medicao.vistoria_pre_medicao_data.id }}
            </div>
            <div class="text-caption text-grey-8">
              Realizada em {{ formatData(medicao.vistoria_pre_medicao_data.data_vistoria) }} |
              Fiscal: {{ medicao.vistoria_pre_medicao_data.engenheiro_nome || 'Fiscal PROINFRA' }} |
              {{ medicao.vistoria_pre_medicao_data.total_pareceres }} parecer(es) técnico(s) registrados por fiscais da obra
            </div>
          </div>
        </div>
        <q-btn
          flat
          dense
          color="primary"
          icon="visibility"
          label="Ver Vistoria"
          no-caps
          :to="getRotaVistoria()"
        />
      </q-card-section>
    </q-card>

    <!-- KPIs Rápidos -->
    <div class="row q-col-gutter-md q-mb-lg">
      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 bg-primary text-white">
          <q-card-section>
            <div class="text-caption text-blue-2">Valor Desta Medição</div>
            <div class="text-h6 text-weight-bold">{{ formatMoeda(medicao.valor_total) }}</div>
          </q-card-section>
        </q-card>
      </div>

      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 bg-secondary text-white">
          <q-card-section>
            <div class="text-caption text-blue-1">Itens Medidos / Total</div>
            <div class="text-h6 text-weight-bold">
              {{ itensMedidosCount }} de {{ totalItensOrcamento }} itens
            </div>
          </q-card-section>
        </q-card>
      </div>

      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 bg-grey-9 text-white">
          <q-card-section>
            <div class="text-caption text-grey-4">Período de Referência</div>
            <div class="text-subtitle1 text-weight-bold ellipsis" v-if="medicao.data_inicio && medicao.data_fim">
              {{ formatData(medicao.data_inicio) }} a {{ formatData(medicao.data_fim) }}
            </div>
            <div class="text-subtitle1 text-weight-bold" v-else>Não especificado</div>
          </q-card-section>
        </q-card>
      </div>

      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 bg-accent text-white">
          <q-card-section>
            <div class="text-caption text-green-1">Aprovação Técnica</div>
            <div class="text-subtitle1 text-weight-bold" v-if="medicao.data_aprovacao">
              {{ formatData(medicao.data_aprovacao) }}
            </div>
            <div class="text-subtitle1 text-weight-bold" v-else>Pendente</div>
          </q-card-section>
        </q-card>
      </div>
    </div>

    <!-- Tabela com Todas as Linhas do Orçamento (Realçando as Medidas nesta Medição) -->
    <q-card class="card-rounded shadow-1 q-mb-lg">
      <q-card-section class="row items-center justify-between">
        <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
          <q-icon name="format_list_numbered" size="22px" />
          <span>Planilha Orçamentária Completa da Medição</span>
        </div>
        <div class="row items-center q-gutter-sm">
          <q-badge color="amber-3" text-color="dark" class="text-weight-bold q-pa-xs">
            Linhas destacadas: Medidas nesta medição
          </q-badge>
        </div>
      </q-card-section>
      <q-separator />

      <q-card-section class="q-pa-none">
        <div v-if="loadingOrcamento" class="text-center q-py-xl">
          <q-spinner-dots size="48px" color="primary" />
        </div>

        <div v-else class="q-pa-md overflow-auto">
          <table class="tabela-orcamento full-width">
            <thead>
              <tr class="bg-grey-2 text-grey-9 text-weight-bold">
                <th style="width: 80px;">Código</th>
                <th>Descrição do Serviço</th>
                <th style="width: 60px;" class="text-center">Un.</th>
                <th style="width: 100px;" class="text-right">Qtd Contratada</th>
                <th style="width: 120px;" class="text-right">V. Unitário (R$)</th>
                <th style="width: 120px;" class="text-right">Total Contratado (R$)</th>
                <th style="width: 110px;" class="text-right">Qtd Medida</th>
                <th style="width: 130px;" class="text-right">Total Medido (R$)</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="item in todasLinhasPlanilha"
                :key="item.id"
                :class="{
                  'linha-pai text-weight-bold bg-blue-1': item.eh_item_pai && !String(item.codigo).includes('.'),
                  'linha-subpai text-weight-bold bg-blue-grey-1': item.eh_item_pai && String(item.codigo).includes('.'),
                  'linha-alterada': !item.eh_item_pai && item.foi_medido
                }"
              >
                <td class="text-weight-bold" :style="{ paddingLeft: getPaddingPorNivel(item.codigo) }">
                  {{ item.codigo }}
                  <q-badge v-if="!item.eh_item_pai && item.foi_medido" color="positive" dense class="q-ml-xs">Medido</q-badge>
                </td>
                <td :style="{ paddingLeft: getPaddingPorNivel(item.codigo) }">
                  {{ item.descricao }}
                </td>
                <td class="text-center">{{ item.eh_item_pai ? '' : item.unidade }}</td>
                <td class="text-right">{{ item.eh_item_pai ? '' : formatQtdLimpa(item.quantidade_contratada) }}</td>
                <td class="text-right">{{ item.eh_item_pai ? '' : formatMoeda(item.valor_unitario_reajustado) }}</td>
                <td class="text-right text-weight-bold">
                  {{ formatMoeda(item.valor_total_reajustado) }}
                </td>
                <td class="text-right text-weight-bold" :class="item.foi_medido ? 'text-positive' : 'text-grey-6'">
                  {{ item.eh_item_pai ? '-' : (item.foi_medido ? item.qtd_medida_formatada : '0% (0)') }}
                </td>
                <td class="text-right text-weight-bold" :class="item.foi_medido ? 'text-positive' : 'text-grey-6'">
                  {{ formatMoeda(item.total_medido_nesta) }}
                </td>
              </tr>
            </tbody>
            <tfoot>
              <tr class="bg-grey-2 text-weight-bold">
                <td colspan="7" class="text-right">Total Medido Desta Medição:</td>
                <td class="text-right text-h6 text-primary">
                  {{ formatMoeda(medicao.valor_total) }}
                </td>
              </tr>
            </tfoot>
          </table>
        </div>
      </q-card-section>
    </q-card>

    <!-- Documentos e Anexos -->
    <q-card class="card-rounded shadow-1">
      <q-card-section class="row items-center justify-between">
        <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
          <q-icon name="attach_file" size="22px" />
          <span>Documentos e Comprovantes Anexos</span>
        </div>
        <div class="text-caption text-grey-7">
          {{ medicao.documentos ? medicao.documentos.length : 0 }} documento(s)
        </div>
      </q-card-section>
      <q-separator />
      <q-card-section>
        <div v-if="medicao.documentos && medicao.documentos.length > 0" class="row q-col-gutter-md">
          <div
            v-for="doc in medicao.documentos"
            :key="doc.id"
            class="col-12 col-sm-6 col-md-4"
          >
            <q-card class="card-rounded shadow-1 bg-grey-1">
              <q-card-section class="row items-center q-gutter-sm">
                <q-icon name="description" size="32px" color="primary" />
                <div class="col ellipsis">
                  <div class="text-weight-bold text-body2 ellipsis">{{ doc.descricao || 'Documento de Medição' }}</div>
                  <div class="text-caption text-grey-6">{{ formatData(doc.criado_em) }}</div>
                </div>
              </q-card-section>
              <q-separator />
              <q-card-actions align="right">
                <q-btn
                  flat
                  dense
                  color="primary"
                  icon="download"
                  label="Baixar"
                  no-caps
                  type="a"
                  :href="doc.arquivo_url || doc.arquivo"
                  target="_blank"
                />
              </q-card-actions>
            </q-card>
          </div>
        </div>
        <div v-else class="text-grey-6 text-center q-py-md">
          Nenhum documento ou nota fiscal anexada a esta medição.
        </div>
      </q-card-section>
    </q-card>

    <!-- Modal de Justificativa para Devolução / Retorno -->
    <q-dialog v-model="modalRetornoAberto">
      <q-card style="min-width: 400px; max-width: 550px;" class="card-rounded">
        <q-card-section class="row items-center justify-between">
          <div class="text-subtitle1 text-weight-bold text-negative">Retornar Medição para a Empresa</div>
          <q-btn flat round dense icon="close" v-close-popup />
        </q-card-section>
        <q-separator />
        <q-card-section class="q-gutter-md">
          <div class="text-body2 text-grey-8">
            Informe detalhadamente os motivos da devolução e as correções que a empresa executora deverá realizar:
          </div>
          <q-input
            v-model="justificativaRetornoTexto"
            type="textarea"
            rows="4"
            outlined
            placeholder="Justificativa técnica obrigatória..."
            :rules="[val => (val && val.trim().length > 5) || 'A justificativa é obrigatória']"
          />
        </q-card-section>
        <q-card-actions align="right" class="q-pa-md">
          <q-btn flat label="Cancelar" v-close-popup no-caps />
          <q-btn
            color="negative"
            label="Confirmar Devolução"
            unelevated
            no-caps
            :loading="processando"
            :disable="!justificativaRetornoTexto.trim()"
            @click="confirmarRetorno"
          />
        </q-card-actions>
      </q-card>
    </q-dialog>
  </q-page>

  <q-page v-else class="flex flex-center">
    <q-spinner-dots size="48px" color="primary" />
  </q-page>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from 'src/stores/auth'
import apiService from 'src/services/api'
import { useQuasar } from 'quasar'

const $q = useQuasar()
const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

const obraId = computed(() => route.params.id || route.params.obraId)
const medicaoId = computed(() => route.params.medicaoId)
const medicao = ref(null)
const todasLinhasPlanilha = ref([])
const loadingOrcamento = ref(false)
const processando = ref(false)
const exportandoPdf = ref(false)

const modalRetornoAberto = ref(false)
const justificativaRetornoTexto = ref('')

const podeAprovarRetornar = computed(() => {
  return authStore.isEngenheiro || authStore.isProinfra
})

const itensMedidosCount = computed(() => {
  return todasLinhasPlanilha.value.filter(it => !it.eh_item_pai && it.foi_medido).length
})

const totalItensOrcamento = computed(() => {
  return todasLinhasPlanilha.value.filter(it => !it.eh_item_pai).length
})

async function carregarMedicao() {
  try {
    const res = await apiService.getMedicao(medicaoId.value)
    medicao.value = res.data
    await carregarPlanilhaCompleta(res.data)
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar dados da medição.' })
  }
}

function getPaddingPorNivel(codigo) {
  if (!codigo) return '8px'
  const dots = (String(codigo).match(/\./g) || []).length
  return `${8 + dots * 10}px`
}

function formatQtdLimpa(val) {
  const num = Number(val)
  if (!num || isNaN(num)) return '0'
  return String(Number(num.toFixed(4)))
}

async function carregarPlanilhaCompleta(medicaoData) {
  loadingOrcamento.value = true
  try {
    const targetObraId = medicaoData.obra || obraId.value
    const res = await apiService.getOrcamentoResumo(targetObraId, { incluir_pais: true })
    const itensOrc = Array.isArray(res.data) ? res.data : (res.data?.itens || [])

    const itensMedicaoMap = {}
    if (medicaoData.itens) {
      medicaoData.itens.forEach(it => {
        itensMedicaoMap[it.item_orcamento] = {
          quantidade: Number(it.quantidade) || 0,
          valor_total: Number(it.valor_total) || 0,
        }
      })
    }

    const mapped = itensOrc.map(it => {
      const medidoInfo = itensMedicaoMap[it.id]
      const qtdContratada = Number(it.quantidade_contratada) || 0
      const qtdMedida = medidoInfo ? medidoInfo.quantidade : 0
      const totalMedido = medidoInfo ? medidoInfo.valor_total : 0
      const foiMedido = qtdMedida > 0
      const pctMedido = qtdContratada > 0 ? (qtdMedida / qtdContratada) * 100 : 0

      return {
        ...it,
        foi_medido: foiMedido,
        qtd_medida_nesta: formatQtdLimpa(qtdMedida),
        qtd_medida_formatada: `${formatQtdLimpa(pctMedido)}% (${formatQtdLimpa(qtdMedida)})`,
        total_medido_nesta: totalMedido,
        valor_unitario_reajustado: Number(it.valor_unitario_reajustado) || Number(it.valor_unitario) || 0,
        valor_total_reajustado: Number(it.valor_total_reajustado) !== undefined
          ? Number(it.valor_total_reajustado)
          : (Number(it.quantidade_contratada) * Number(it.valor_unitario)) || 0,
      }
    })

    // Calcula total_medido_nesta para itens pai e subtítulos somando suas folhas descendentes
    mapped.forEach(it => {
      if (it.eh_item_pai) {
        const prefix = `${it.codigo}.`
        const descLeaves = mapped.filter(f => !f.eh_item_pai && String(f.codigo).startsWith(prefix))
        const sumMedido = descLeaves.reduce((acc, f) => acc + (Number(f.total_medido_nesta) || 0), 0)
        it.total_medido_nesta = sumMedido
        it.foi_medido = sumMedido > 0
      }
    })

    todasLinhasPlanilha.value = mapped
  } catch (e) {
    console.error(e)
  } finally {
    loadingOrcamento.value = false
  }
}

async function exportarPdfMedicao() {
  if (!medicao.value) return
  exportandoPdf.value = true
  try {
    const targetObraId = medicao.value.obra || obraId.value
    const res = await apiService.getRelatorioMedicoes(targetObraId, {
      medicao_id: medicao.value.id,
      download: true,
    })
    const blob = new Blob([res.data], { type: 'application/pdf' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `medicao_${medicao.value.numero}_${medicao.value.obra_id_formatado?.replace('/', '_') || targetObraId}.pdf`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)

    $q.notify({ type: 'positive', message: `Relatório da Medição #${medicao.value.numero} exportado com sucesso!` })
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao exportar PDF da medição.' })
  } finally {
    exportandoPdf.value = false
  }
}

function getStatusColor(status) {
  const map = {
    rascunho: 'grey-7',
    submetida: 'secondary',
    aprovada: 'accent',
    retornada: 'negative',
  }
  return map[status] || 'grey'
}

async function submeterMedicao() {
  processando.value = true
  try {
    const res = await apiService.submeterMedicao(medicao.value.id)
    $q.notify({ type: 'positive', message: res.data?.mensagem || 'Medição submetida com sucesso!' })
    await carregarMedicao()
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao submeter medição.' })
  } finally {
    processando.value = false
  }
}

function confirmarAprovacao() {
  $q.dialog({
    title: 'Aprovar Medição',
    message: `Confirma a aprovação técnica da Medição #${medicao.value.numero} no valor total de ${formatMoeda(medicao.value.valor_total)}? Esta ação tornará a medição imutável.`,
    cancel: { label: 'Cancelar', flat: true },
    ok: { label: 'Aprovar', color: 'accent' },
    persistent: true,
  }).onOk(async () => {
    processando.value = true
    try {
      const res = await apiService.aprovarMedicao(medicao.value.id)
      $q.notify({ type: 'positive', message: res.data?.mensagem || 'Medição aprovada com sucesso!' })
      await carregarMedicao()
    } catch (e) {
      $q.notify({ type: 'negative', message: 'Erro ao aprovar medição.' })
    } finally {
      processando.value = false
    }
  })
}

function abrirModalRetorno() {
  justificativaRetornoTexto.value = ''
  modalRetornoAberto.value = true
}

async function confirmarRetorno() {
  if (!justificativaRetornoTexto.value.trim()) return
  processando.value = true
  try {
    const res = await apiService.retornarMedicao(medicao.value.id, justificativaRetornoTexto.value.trim())
    $q.notify({ type: 'positive', message: res.data?.mensagem || 'Medição retornada com sucesso.' })
    modalRetornoAberto.value = false
    await carregarMedicao()
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao retornar medição.' })
  } finally {
    processando.value = false
  }
}

function confirmarReabertura() {
  $q.dialog({
    title: 'Reabrir Medição Aprovada',
    message: `Deseja reabrir a Medição #${medicao.value.numero}? O status voltará para "Submetida" para nova análise técnica.`,
    cancel: { label: 'Cancelar', flat: true },
    ok: { label: 'Reabrir', color: 'warning' },
    persistent: true,
  }).onOk(async () => {
    processando.value = true
    try {
      const res = await apiService.reabrirMedicao(medicao.value.id)
      $q.notify({ type: 'positive', message: res.data?.mensagem || 'Medição reaberta com sucesso!' })
      await carregarMedicao()
    } catch (e) {
      $q.notify({ type: 'negative', message: 'Erro ao reabrir medição.' })
    } finally {
      processando.value = false
    }
  })
}

function getRotaVistoria() {
  if (authStore.isProinfra) return `/admin/obras/${obraId.value}/vistorias`
  if (authStore.isEngenheiro) return `/engenheiro/obras/${obraId.value}/vistorias`
  return `/empresa/obras/${obraId.value}/vistorias`
}

function voltar() {
  router.back()
}

function formatMoeda(val) {
  if (val === null || val === undefined) return 'R$ 0,00'
  return Number(val).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

function formatData(dataStr) {
  if (!dataStr) return ''
  const d = new Date(dataStr)
  return d.toLocaleDateString('pt-BR')
}

onMounted(() => {
  carregarMedicao()
})
</script>

<style scoped>
.tabela-orcamento {
  border-collapse: collapse;
  font-size: 13px;
}
.tabela-orcamento th,
.tabela-orcamento td {
  border: 1px solid #e0e0e0;
  padding: 6px 8px;
}
.linha-pai {
  color: #21376b;
}
.linha-alterada,
.linha-alterada td {
  background-color: #fff9c4 !important;
}
</style>
