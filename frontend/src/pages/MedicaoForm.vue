<template>
  <q-page class="q-pa-md q-pa-md-lg" v-if="obra">
    <!-- Header -->
    <div class="row items-center justify-between q-mb-lg">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round icon="arrow_back" color="primary" @click="voltar" />
        <div>
          <h1 class="text-h5 text-weight-bold text-primary q-ma-none">
            {{ isEdicao ? `Editar Medição #${medicaoExistente?.numero}` : 'Lançamento de Nova Medição' }}
          </h1>
          <div class="text-caption text-grey-7">
            [{{ obra.id_obra }}] {{ obra.nome || obra.objeto_contratado }}
          </div>
        </div>
      </div>

      <div class="row items-center q-gutter-sm">
        <div class="text-right">
          <div class="text-caption text-grey-7">Valor Total Desta Medição:</div>
          <div class="text-h5 text-weight-bold text-primary">{{ formatMoeda(totalMedicaoCalculado) }}</div>
          <div v-if="valorTotalObraReferencia > 0" class="text-caption text-secondary text-weight-bold">
            {{ formatPercentual(percentualDaObra) }} {{ tipoMedicao === 'aditivo' ? 'do aditivo' : (tipoMedicao === 'reajuste' ? 'do previsto de reajuste' : 'do total da obra') }}
          </div>
        </div>
      </div>
    </div>

    <!-- Seleção do Tipo de Medição (Contrato, Aditivo ou Reajuste) -->
    <q-card class="card-rounded shadow-1 q-mb-md">
      <q-card-section class="q-pb-none">
        <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
          <q-icon name="category" size="22px" />
          <span>Tipo de Medição e Planilha de Referência</span>
        </div>
      </q-card-section>
      <q-card-section class="q-gutter-md">
        <q-btn-toggle
          v-model="tipoMedicao"
          :disable="isEdicao"
          spread
          no-caps
          rounded
          unelevated
          toggle-color="primary"
          color="grey-2"
          text-color="primary"
          :options="[
            { label: 'Medição da Obra (Contrato)', value: 'contrato', icon: 'engineering' },
            { label: 'Medição de Aditivo', value: 'aditivo', icon: 'post_add' },
            { label: 'Medição de Reajuste Contratual', value: 'reajuste', icon: 'trending_up' },
          ]"
          @update:model-value="onTipoChange"
        />

        <!-- Seletor de Planilha de Aditivo -->
        <div v-if="tipoMedicao === 'aditivo'" class="row q-col-gutter-md">
          <div class="col-12 col-md-6">
            <q-select
              v-model="orcamentoSelecionadoId"
              :disable="isEdicao"
              :options="aditivosOptions"
              emit-value
              map-options
              outlined
              dense
              label="Planilha de Termo Aditivo *"
              hint="Selecione o Termo Aditivo cujos itens serão medidos"
              @update:model-value="carregarOrcamentoResumo"
            />
          </div>
        </div>
      </q-card-section>
    </q-card>

    <!-- Seção Reajuste Contratual (Planilha Separada) -->
    <template v-if="tipoMedicao === 'reajuste'">
      <q-banner class="bg-amber-1 text-dark card-rounded q-mb-md shadow-1">
        <template v-slot:avatar>
          <q-icon name="trending_up" color="amber-10" size="28px" />
        </template>
        <div class="text-weight-bold">Apuração em Planilha Separada de Reajuste Contratual:</div>
        <div class="text-caption">
          Selecione a medição base de referência para calcular automaticamente a Nota de Reajuste com base no percentual contratual.
        </div>
      </q-banner>

      <q-card class="card-rounded shadow-1 q-mb-lg">
        <q-card-section class="q-pb-none">
          <div class="text-subtitle1 text-weight-bold text-primary">Dados da Nota de Reajuste</div>
        </q-card-section>
        <q-card-section class="q-gutter-md">
          <div class="row q-col-gutter-md">
            <div class="col-12 col-md-6">
              <q-select
                v-model="medicaoReferenciaId"
                :options="medicoesElegiveisOptions"
                emit-value
                map-options
                outlined
                dense
                clearable
                label="Medição Base de Referência"
                hint="Ex: Medição #18 do Contrato Original ou Aditivo"
                @update:model-value="onMedicaoReferenciaChange"
              />
            </div>

            <div class="col-12 col-md-3">
              <q-input
                v-model="reajustePercentualInput"
                type="number"
                step="0.01"
                outlined
                dense
                label="Índice de Reajuste (%)"
                @update:model-value="recalcularValorReajuste"
              >
                <template v-slot:append>%</template>
              </q-input>
            </div>

            <div class="col-12 col-md-3">
              <q-input
                v-model="valorReajusteInput"
                type="number"
                step="0.01"
                outlined
                dense
                label="Valor da Nota de Reajuste (R$) *"
              />
            </div>
          </div>

          <div class="row q-col-gutter-md">
            <div class="col-12 col-md-4">
              <q-input
                v-model="descricaoReajuste"
                outlined
                dense
                label="Descrição / Referência"
                placeholder="Ex: MEDIÇÃO 18"
              />
            </div>
            <div class="col-12 col-sm-6 col-md-4">
              <q-input v-model="periodoInicio" type="date" outlined dense label="Data Inicial" />
            </div>
            <div class="col-12 col-sm-6 col-md-4">
              <q-input v-model="periodoFim" type="date" outlined dense label="Data Final" />
            </div>
          </div>
        </q-card-section>
      </q-card>
    </template>

    <!-- Seção Itens Orçamentários (Contrato ou Aditivo) -->
    <template v-else>
      <q-banner class="bg-blue-1 text-primary card-rounded q-mb-md shadow-1">
        <template v-slot:avatar>
          <q-icon name="info" color="primary" size="28px" />
        </template>
        <div class="text-weight-bold">Instruções de Lançamento:</div>
        <div class="text-caption">
          Insira a porcentagem executada em <strong>Qtd Nesta Medição</strong> (ex: digite <strong>25</strong> para <strong>25%</strong>) — o sistema completa com o <strong>%</strong> automaticamente e exibe logo abaixo a quantidade correspondente da Qtd Contratada.
        </div>
      </q-banner>

      <!-- Card de Período da Medição -->
      <q-card class="card-rounded shadow-1 q-mb-lg">
        <q-card-section class="q-pb-none">
          <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
            <q-icon name="date_range" size="22px" />
            <span>Período da Medição *</span>
          </div>
        </q-card-section>
        <q-card-section>
          <div class="row q-col-gutter-md">
            <div class="col-12 col-sm-6 col-md-4">
              <q-input
                v-model="periodoInicio"
                type="date"
                outlined
                dense
                label="Data Inicial do Período *"
                hint="Início dos serviços medidos"
                :rules="[val => !!val || 'Informe a data inicial.']"
              />
            </div>
            <div class="col-12 col-sm-6 col-md-4">
              <q-input
                v-model="periodoFim"
                type="date"
                outlined
                dense
                label="Data Final do Período *"
                hint="Término dos serviços medidos"
                :rules="[val => !!val || 'Informe a data final.']"
              />
            </div>
          </div>
        </q-card-section>
      </q-card>

      <!-- Tabela de Lançamento por Item do Orçamento -->
      <q-card class="card-rounded shadow-1 q-mb-lg">
        <q-card-section class="q-pb-none">
          <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
            <q-icon name="list_alt" size="22px" />
            <span>
              Itens da Planilha ({{ tipoMedicao === 'aditivo' ? (aditivosOptions.find(a => a.value === orcamentoSelecionadoId)?.label || 'Aditivo') : 'Orçamento Original' }})
            </span>
          </div>
        </q-card-section>

        <q-card-section class="q-pa-none">
          <div v-if="loadingOrcamento" class="text-center q-py-xl">
            <q-spinner-dots size="48px" color="primary" />
          </div>

          <div v-else-if="itensPlanilha.length === 0" class="text-center text-grey-6 q-py-xl">
            Nenhum item orçamentário encontrado para a planilha selecionada. Importe a planilha primeiro na aba Orçamentos.
          </div>

          <div v-else class="q-pa-md overflow-auto">
            <table class="tabela-orcamento full-width">
              <thead>
                <tr class="bg-grey-2 text-grey-9 text-weight-bold">
                  <th style="width: 80px;">Código</th>
                  <th>Descrição do Serviço</th>
                  <th style="width: 60px;">Un.</th>
                  <th style="width: 100px;" class="text-right">Qtd Contratada</th>
                  <th style="width: 100px;" class="text-right">Saldo Disp.</th>
                  <th style="width: 120px;" class="text-right">V. Unitário</th>
                  <th style="width: 150px;" class="text-center">Qtd Nesta Medição</th>
                  <th style="width: 130px;" class="text-right">Subtotal (R$)</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="item in itensPlanilha"
                  :key="item.id"
                  :class="{
                    'linha-pai text-weight-bold bg-blue-1': item.eh_item_pai && !String(item.codigo).includes('.'),
                    'linha-subpai text-weight-bold bg-blue-grey-1': item.eh_item_pai && String(item.codigo).includes('.'),
                    'linha-alterada': !item.eh_item_pai && isLinhaAlterada(item)
                  }"
                >
                  <td :style="{ paddingLeft: getPaddingPorNivel(item.codigo) }">{{ item.codigo }}</td>
                  <td :style="{ paddingLeft: getPaddingPorNivel(item.codigo) }">
                    {{ item.descricao }}
                  </td>
                  <td class="text-center">{{ item.eh_item_pai ? '' : item.unidade }}</td>
                  <td class="text-right">{{ item.eh_item_pai ? '' : formatQtdLimpa(item.quantidade_contratada) }}</td>
                  <td class="text-right">
                    <span v-if="!item.eh_item_pai" :class="item.saldo_disponivel <= 0 ? 'text-negative' : 'text-positive'">
                      {{ formatQtdLimpa(item.saldo_disponivel) }}
                    </span>
                  </td>
                  <td class="text-right">{{ item.eh_item_pai ? '' : formatMoeda(item.valor_unitario_reajustado) }}</td>
                  <td class="text-center" style="vertical-align: middle;">
                    <template v-if="!item.eh_item_pai">
                      <q-input
                        v-model="item.quantidade_medir"
                        dense
                        outlined
                        suffix="%"
                        placeholder="0"
                        style="max-width: 130px; margin: 0 auto;"
                        class="bg-white"
                        input-class="text-right"
                        @focus="$event.target.select()"
                      />
                      <div
                        v-if="calcularQtdEPercentual(item).textoAbaixo"
                        class="text-caption text-primary text-weight-bold q-mt-xs"
                        style="font-size: 11px;"
                      >
                        {{ calcularQtdEPercentual(item).textoAbaixo }}
                      </div>
                    </template>
                  </td>
                  <td class="text-right text-weight-bold">
                    {{ item.eh_item_pai ? formatMoeda(calcularSubtotalPai(item)) : formatMoeda(calcularQtdEPercentual(item).qtd * item.valor_unitario_reajustado) }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </q-card-section>

        <!-- Rodapé Totalizador -->
        <q-separator />
        <q-card-section class="bg-grey-1 row items-center justify-between q-pa-md">
          <div>
            <div class="text-subtitle1 text-weight-bold text-grey-8">
              Total Geral da Medição:
            </div>
            <div v-if="valorTotalObraReferencia > 0" class="text-caption text-grey-7">
              Total da planilha selecionada: {{ formatMoeda(valorTotalObraReferencia) }}
            </div>
          </div>
          <div class="text-right">
            <div class="text-h5 text-weight-bold text-primary">
              {{ formatMoeda(totalMedicaoCalculado) }}
            </div>
            <div v-if="valorTotalObraReferencia > 0" class="text-subtitle2 text-weight-bold text-secondary">
              {{ formatPercentual(percentualDaObra) }} da planilha
            </div>
          </div>
        </q-card-section>
      </q-card>
    </template>

    <!-- Card Anexos de Documentos (Notas Fiscais, Boletos, Relatórios) -->
    <q-card class="card-rounded shadow-1 q-mb-xl">
      <q-card-section>
        <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
          <q-icon name="attach_file" size="22px" />
          <span>Documentos Comprobatórios (Notas Fiscais, Boletos, etc.)</span>
        </div>
      </q-card-section>
      <q-separator />
      <q-card-section>
        <q-file
          v-model="documentosNovos"
          label="Adicionar Documentos (PDF, imagens, planilhas)"
          outlined
          multiple
          append
          use-chips
          accept=".pdf,.xlsx,.docx,image/*"
        >
          <template v-slot:prepend>
            <q-icon name="upload_file" />
          </template>
        </q-file>
      </q-card-section>
    </q-card>

    <!-- Barra de Ações Inferior -->
    <div class="row items-center justify-end q-gutter-md q-pb-xl">
      <q-btn flat label="Cancelar" color="grey-8" no-caps @click="voltar" />
      <q-btn
        outline
        color="primary"
        label="Salvar Rascunho"
        icon="save"
        no-caps
        :loading="salvando"
        @click="salvarMedicao(false)"
      />
      <q-btn
        color="primary"
        label="Submeter para Aprovação"
        icon="send"
        unelevated
        no-caps
        :loading="salvando"
        @click="salvarMedicao(true)"
      />
    </div>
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
const medicaoId = computed(() => route.params.medicaoId)
const isEdicao = computed(() => !!medicaoId.value)

const obra = ref(null)
const orcamentos = ref([])
const demonstrativo = ref(null)
const medicaoExistente = ref(null)
const itensPlanilha = ref([])
const documentosNovos = ref([])
const loadingOrcamento = ref(false)
const salvando = ref(false)

const tipoMedicao = ref(
  ['contrato', 'aditivo', 'reajuste'].includes(route.query.tipo) ? route.query.tipo : 'contrato'
)
const orcamentoSelecionadoId = ref(null)
const medicaoReferenciaId = ref(null)
const reajustePercentualInput = ref('')
const valorReajusteInput = ref('')
const descricaoReajuste = ref('')
const periodoInicio = ref('')
const periodoFim = ref('')

const aditivosOptions = computed(() =>
  orcamentos.value
    .filter(o => o.tipo === 'aditivo')
    .map(a => ({
      label: `${a.titulo_exibicao} (${formatMoeda(a.valor_total_base)})`,
      value: a.id,
    }))
)

const medicoesElegiveisOptions = computed(() => {
  const list = demonstrativo.value?.medicoes_elegiveis || []
  return list.map(m => ({
    label: `Medição #${m.numero} — ${m.planilha_titulo} (${formatMoeda(m.valor_total)}) [${m.status_display}]`,
    value: m.id,
    raw: m,
  }))
})

function formatQtdLimpa(val) {
  const num = Number(val)
  if (!num || isNaN(num)) return '0'
  return String(Number(num.toFixed(4)))
}

function calcularQtdEPercentual(item) {
  if (!item) return { qtd: 0, percentual: 0, textoAbaixo: '' }
  const valStr = String(item.quantidade_medir || '').replace('%', '').trim()
  const qtdContratada = Number(item.quantidade_contratada) || 0

  if (!valStr || valStr === '0') {
    return { qtd: 0, percentual: 0, textoAbaixo: '' }
  }

  let str = valStr
  if (str.includes(',') && str.includes('.')) {
    str = str.replace(/\./g, '').replace(',', '.')
  } else {
    str = str.replace(',', '.')
  }

  const perc = parseFloat(str) || 0
  if (perc <= 0) {
    return { qtd: 0, percentual: 0, textoAbaixo: '' }
  }

  const qtdCalc = Number(((perc / 100) * qtdContratada).toFixed(4))
  return {
    qtd: qtdCalc,
    percentual: perc,
    textoAbaixo: `${formatQtdLimpa(qtdCalc)}${item.unidade ? ' ' + item.unidade : ''}`,
  }
}

function isLinhaAlterada(item) {
  return calcularQtdEPercentual(item).qtd > 0
}

function getPaddingPorNivel(codigo) {
  if (!codigo) return '8px'
  const dots = (String(codigo).match(/\./g) || []).length
  return `${8 + dots * 10}px`
}

function calcularSubtotalPai(itemPai) {
  if (!itemPai || !itemPai.codigo) return 0
  const prefix = `${itemPai.codigo}.`
  return itensPlanilha.value.reduce((acc, it) => {
    if (!it.eh_item_pai && String(it.codigo).startsWith(prefix)) {
      const qtd = calcularQtdEPercentual(it).qtd
      const vunit = Number(it.valor_unitario_reajustado) || 0
      return acc + (qtd * vunit)
    }
    return acc
  }, 0)
}

const totalMedicaoCalculado = computed(() => {
  if (tipoMedicao.value === 'reajuste') {
    return Number(valorReajusteInput.value) || 0
  }
  return itensPlanilha.value.reduce((acc, item) => {
    if (item.eh_item_pai) return acc
    const qtd = calcularQtdEPercentual(item).qtd
    const vunit = Number(item.valor_unitario_reajustado) || 0
    return acc + (qtd * vunit)
  }, 0)
})

const valorTotalObraReferencia = computed(() => {
  if (tipoMedicao.value === 'reajuste') {
    return Number(demonstrativo.value?.reajuste_valor_previsto) || 0
  }
  const folhas = itensPlanilha.value.filter(it => !it.eh_item_pai)
  if (folhas.length > 0) {
    const somaOrc = folhas.reduce((acc, it) => {
      const qtd = Number(it.quantidade_contratada) || 0
      const vunit = Number(it.valor_unitario_reajustado) || 0
      return acc + (qtd * vunit)
    }, 0)
    if (somaOrc > 0) return somaOrc
  }
  return tipoMedicao.value === 'aditivo' ? 0 : (Number(obra.value?.valor_contrato) || 0)
})

const percentualDaObra = computed(() => {
  if (valorTotalObraReferencia.value <= 0) return 0
  return (totalMedicaoCalculado.value / valorTotalObraReferencia.value) * 100
})

function onMedicaoReferenciaChange(medRefId) {
  const opt = medicoesElegiveisOptions.value.find(o => o.value === medRefId)
  if (opt?.raw) {
    periodoInicio.value = opt.raw.data_inicio || periodoInicio.value
    periodoFim.value = opt.raw.data_fim || periodoFim.value
    if (!descricaoReajuste.value) {
      descricaoReajuste.value = `MEDIÇÃO ${String(opt.raw.numero).padStart(2, '0')} (${opt.raw.planilha_titulo})`
    }
    recalcularValorReajuste()
  }
}

function recalcularValorReajuste() {
  const opt = medicoesElegiveisOptions.value.find(o => o.value === medicaoReferenciaId.value)
  if (!opt?.raw) return
  const pct = Number(reajustePercentualInput.value) || 0
  const valCalc = (Number(opt.raw.valor_total) || 0) * (pct / 100.0)
  valorReajusteInput.value = valCalc.toFixed(2)
}

function onTipoChange(novoTipo) {
  if (novoTipo === 'aditivo') {
    const firstAd = orcamentos.value.find(o => o.tipo === 'aditivo')
    orcamentoSelecionadoId.value = firstAd ? firstAd.id : null
    carregarOrcamentoResumo()
  } else if (novoTipo === 'contrato') {
    const orig = orcamentos.value.find(o => o.tipo === 'original')
    orcamentoSelecionadoId.value = orig ? orig.id : null
    carregarOrcamentoResumo()
  } else if (novoTipo === 'reajuste') {
    if (!reajustePercentualInput.value && demonstrativo.value?.reajuste_percentual_exibicao) {
      reajustePercentualInput.value = String(Number(demonstrativo.value.reajuste_percentual_exibicao).toFixed(2))
    }
  }
}

async function carregarDadosIniciais() {
  if (!obraId.value) return
  loadingOrcamento.value = true
  try {
    const [resObra, resOrcs, resDemo] = await Promise.all([
      apiService.getObra(obraId.value),
      apiService.getOrcamentos(obraId.value),
      apiService.getReajusteDemonstrativo(obraId.value).catch(() => ({ data: null })),
    ])
    obra.value = resObra.data
    orcamentos.value = Array.isArray(resOrcs.data) ? resOrcs.data : []
    demonstrativo.value = resDemo.data

    if (isEdicao.value) {
      const resMed = await apiService.getMedicao(medicaoId.value)
      const med = resMed.data
      medicaoExistente.value = med
      tipoMedicao.value = med.tipo_medicao || 'contrato'
      orcamentoSelecionadoId.value = med.orcamento || null
      medicaoReferenciaId.value = med.medicao_referencia || null
      reajustePercentualInput.value = med.reajuste_percentual_aplicado !== null && med.reajuste_percentual_aplicado !== undefined
        ? (Number(med.reajuste_percentual_aplicado) * 100).toFixed(2)
        : ''
      valorReajusteInput.value = med.valor_reajuste || med.valor_total || ''
      descricaoReajuste.value = med.descricao_referencia || ''
      periodoInicio.value = med.data_inicio || ''
      periodoFim.value = med.data_fim || ''
    } else {
      if (tipoMedicao.value === 'aditivo') {
        const firstAd = orcamentos.value.find(o => o.tipo === 'aditivo')
        orcamentoSelecionadoId.value = firstAd ? firstAd.id : null
      } else if (tipoMedicao.value === 'contrato') {
        const orig = orcamentos.value.find(o => o.tipo === 'original')
        orcamentoSelecionadoId.value = orig ? orig.id : null
      }
      if (demonstrativo.value?.reajuste_percentual_exibicao) {
        reajustePercentualInput.value = String(Number(demonstrativo.value.reajuste_percentual_exibicao).toFixed(2))
      }
    }

    if (tipoMedicao.value !== 'reajuste') {
      await carregarOrcamentoResumo()
    }
  } catch (err) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar dados iniciais da medição.' })
  } finally {
    loadingOrcamento.value = false
  }
}

async function carregarOrcamentoResumo() {
  if (tipoMedicao.value === 'reajuste') return
  if (tipoMedicao.value === 'aditivo' && !orcamentoSelecionadoId.value) {
    itensPlanilha.value = []
    return
  }

  loadingOrcamento.value = true
  try {
    const params = { incluir_pais: true }
    if (orcamentoSelecionadoId.value) params.orcamento_id = orcamentoSelecionadoId.value

    const resResumo = await apiService.getOrcamentoResumo(obraId.value, params)
    const itens = Array.isArray(resResumo.data) ? resResumo.data : (resResumo.data?.itens || [])

    const itensMedicaoMap = {}
    if (isEdicao.value && medicaoExistente.value?.itens) {
      medicaoExistente.value.itens.forEach(it => {
        itensMedicaoMap[it.item_orcamento] = Number(it.quantidade)
      })
    }

    itensPlanilha.value = itens.map(it => {
      const qtdContratada = Number(it.quantidade_contratada) || 0
      const qtdJaAprovada = Number(it.total_medido_aprovado) || Number(it.quantidade_acumulada_medicoes) || 0
      const saldo = it.saldo_quantidade !== undefined ? Number(it.saldo_quantidade) : Math.max(0, qtdContratada - qtdJaAprovada)
      const qtdMedirVal = itensMedicaoMap[it.id]
      let qtdMedir = ''
      if (qtdMedirVal !== undefined && qtdMedirVal !== null && qtdMedirVal > 0 && qtdContratada > 0) {
        const percExistente = Number(((qtdMedirVal / qtdContratada) * 100).toFixed(4))
        qtdMedir = String(percExistente)
      }

      return {
        ...it,
        saldo_disponivel: saldo,
        quantidade_medir: qtdMedir,
        valor_unitario_reajustado: Number(it.valor_unitario_reajustado) || Number(it.valor_unitario) || 0,
      }
    })
  } catch (e) {
    if (e.response?.status === 404) {
      itensPlanilha.value = []
    } else {
      $q.notify({ type: 'negative', message: 'Erro ao carregar planilha orçamentária da obra.' })
    }
  } finally {
    loadingOrcamento.value = false
  }
}

async function salvarMedicao(submeterAposSalvar = false) {
  let payload
  if (tipoMedicao.value === 'reajuste') {
    const valReaj = Number(valorReajusteInput.value) || 0
    if (valReaj <= 0) {
      $q.notify({ type: 'warning', message: 'Informe um valor de reajuste maior que zero ou selecione uma medição base.' })
      return
    }
    payload = {
      obra: obra.value.id,
      tipo_medicao: 'reajuste',
      medicao_referencia: medicaoReferenciaId.value || null,
      reajuste_percentual_aplicado: ((Number(reajustePercentualInput.value) || 0) / 100.0).toFixed(4),
      valor_reajuste: valReaj.toFixed(2),
      descricao_referencia: descricaoReajuste.value || '',
      data_inicio: periodoInicio.value || null,
      data_fim: periodoFim.value || null,
    }
  } else {
    if (tipoMedicao.value === 'aditivo' && !orcamentoSelecionadoId.value) {
      $q.notify({ type: 'warning', message: 'Selecione a planilha de Termo Aditivo.' })
      return
    }
    const itensParaSalvar = itensPlanilha.value
      .filter(it => !it.eh_item_pai && calcularQtdEPercentual(it).qtd > 0)
      .map(it => ({
        item_orcamento: it.id,
        quantidade: calcularQtdEPercentual(it).qtd,
      }))

    if (itensParaSalvar.length === 0) {
      $q.notify({ type: 'warning', message: 'Informe a quantidade de pelo menos um item para registrar a medição.' })
      return
    }
    payload = {
      obra: obra.value.id,
      tipo_medicao: tipoMedicao.value,
      orcamento: orcamentoSelecionadoId.value || null,
      data_inicio: periodoInicio.value || null,
      data_fim: periodoFim.value || null,
      itens_dados: itensParaSalvar,
    }
  }

  salvando.value = true
  try {
    let medId = medicaoId.value
    if (isEdicao.value) {
      await apiService.updateMedicao(medId, payload)
    } else {
      const res = await apiService.createMedicao(payload)
      medId = res.data.id
    }

    if (documentosNovos.value && documentosNovos.value.length > 0) {
      for (const doc of documentosNovos.value) {
        const formDoc = new FormData()
        formDoc.append('arquivo', doc)
        formDoc.append('descricao', doc.name)
        await apiService.uploadDocumentoMedicao(medId, formDoc)
      }
    }

    if (submeterAposSalvar) {
      await apiService.submeterMedicao(medId)
      $q.notify({ type: 'positive', message: 'Medição submetida com sucesso para aprovação do Engenheiro!' })
    } else {
      $q.notify({ type: 'positive', message: 'Rascunho da medição salvo com sucesso!' })
    }

    router.push(`/empresa/obras/${obraId.value}/medicoes`)
  } catch (e) {
    const errData = e.response?.data
    const msg = errData?.erro || errData?.detail || errData?.orcamento?.[0] || errData?.itens_dados?.[0] || 'Erro ao salvar medição.'
    $q.notify({ type: 'negative', message: msg })
  } finally {
    salvando.value = false
  }
}

function voltar() {
  router.back()
}

function formatMoeda(val) {
  if (val === null || val === undefined) return 'R$ 0,00'
  return Number(val).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

function formatPercentual(val) {
  const num = Number(val) || 0
  return `${num.toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}%`
}

onMounted(async () => {
  await carregarDadosIniciais()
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
  color: var(--q-primary, #21376b);
}
.linha-alterada,
.linha-alterada td {
  background-color: #fff9c4 !important;
  transition: background-color 0.2s ease;
}
.linha-alterada:hover,
.linha-alterada:hover td {
  background-color: #fff59d !important;
}
</style>
