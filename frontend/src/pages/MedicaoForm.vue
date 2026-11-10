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
        </div>
      </div>
    </div>

    <!-- Banner informativo -->
    <q-banner class="bg-blue-1 text-primary card-rounded q-mb-md shadow-1">
      <template v-slot:avatar>
        <q-icon name="info" color="primary" size="28px" />
      </template>
      <div class="text-weight-bold">Instruções de Lançamento:</div>
      <div class="text-caption">
        Insira a porcentagem executada em <strong>Qtd Nesta Medição</strong> (ex: digite <strong>25</strong> para <strong>25%</strong>) — o sistema completa com o <strong>%</strong> automaticamente e exibe logo abaixo a quantidade correspondente da Qtd Contratada.
      </div>
    </q-banner>

    <!-- Card de Vistoria Pré-Medição Vinculada e Período -->
    <q-card class="card-rounded shadow-1 q-mb-lg">
      <q-card-section class="q-pb-none">
        <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
          <q-icon name="verified" size="22px" />
          <span>Vistoria Pré-Medição e Período *</span>
        </div>
      </q-card-section>
      <q-card-section>
        <div class="row q-col-gutter-md">
          <!-- Seleção Obrigatória da Vistoria Pré-Medição -->
          <div class="col-12 col-md-6">
            <q-select
              v-model="vistoriaSelecionadaId"
              :options="opcoesVistoriasDisponiveis"
              option-value="id"
              option-label="label"
              emit-value
              map-options
              outlined
              dense
              label="Vistoria Pré-Medição Vinculada *"
              :loading="loadingVistorias"
              :disable="isEdicao && medicaoExistente?.status === 'aprovada'"
              hint="Selecione a vistoria pré-medição realizada e concluída por todos os fiscais da obra"
              :rules="[val => !!val || 'A vinculação de uma vistoria pré-medição concluída é obrigatória.']"
            >
              <template v-slot:no-option>
                <q-item>
                  <q-item-section class="text-grey-7">
                    Nenhuma vistoria pré-medição concluída disponível para vincular nesta obra.
                  </q-item-section>
                </q-item>
              </template>
            </q-select>

            <div v-if="opcoesVistoriasDisponiveis.length === 0 && !loadingVistorias" class="q-mt-xs">
              <q-banner dense class="bg-red-1 text-negative rounded-borders">
                <template v-slot:avatar>
                  <q-icon name="warning" color="negative" />
                </template>
                <div class="text-caption text-weight-bold">
                  Não há Vistoria Pré-Medição concluída disponível.
                </div>
                <div class="text-caption" style="font-size: 11px;">
                  Os fiscais da PROINFRA vinculados à obra precisam concluir todos os seus pareceres na vistoria pré-medição antes do lançamento.
                </div>
              </q-banner>
            </div>
          </div>

          <div class="col-12 col-sm-6 col-md-3">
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
          <div class="col-12 col-sm-6 col-md-3">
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
          <span>Itens do Orçamento Contratado</span>
        </div>
      </q-card-section>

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
        <div class="text-subtitle1 text-weight-bold text-grey-8">
          Total Geral da Medição:
        </div>
        <div class="text-h5 text-weight-bold text-primary">
          {{ formatMoeda(totalMedicaoCalculado) }}
        </div>
      </q-card-section>
    </q-card>

    <!-- Card Anexos de Documentos (Notas Fiscais, Boletos, Relatórios) -->
    <q-card class="card-rounded shadow-1 q-mb-xl">
      <q-card-section>
        <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
          <q-icon name="attach_file" size="22px" />
          <span>Documentos Comprobatórios (Notas Fiscais, Relatórios, etc.)</span>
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
      <q-btn
        flat
        label="Cancelar"
        color="grey-8"
        no-caps
        @click="voltar"
      />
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
const medicaoExistente = ref(null)
const itensPlanilha = ref([])
const documentosNovos = ref([])
const loadingOrcamento = ref(false)
const loadingVistorias = ref(false)
const salvando = ref(false)
const periodoInicio = ref('')
const periodoFim = ref('')
const vistoriaSelecionadaId = ref(null)
const vistoriasDisponiveis = ref([])

const opcoesVistoriasDisponiveis = computed(() => {
  return vistoriasDisponiveis.value.map(v => {
    const dataFmt = v.data_vistoria ? new Date(v.data_vistoria).toLocaleDateString('pt-BR') : ''
    const fiscal = v.engenheiro_nome || 'Fiscal'
    const totalP = v.pareceres ? v.pareceres.length : 0
    return {
      id: v.id,
      label: `Vistoria Pré-Medição #${v.id} de ${dataFmt} (${totalP} pareceres)`,
    }
  })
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
  return itensPlanilha.value.reduce((acc, item) => {
    if (item.eh_item_pai) return acc
    const qtd = calcularQtdEPercentual(item).qtd
    const vunit = Number(item.valor_unitario_reajustado) || 0
    return acc + (qtd * vunit)
  }, 0)
})

async function carregarVistoriasPreMedicao() {
  if (!obraId.value) return
  loadingVistorias.value = true
  try {
    const res = await apiService.getVistorias({
      obra: obraId.value,
      tipo: 'pre_medicao',
      status: 'concluida',
    })
    const todas = res.data.results || res.data || []
    // Filtra vistorias não vinculadas OU a vistoria que já pertence a esta medição em caso de edição
    vistoriasDisponiveis.value = todas.filter(v => {
      if (!v.medicao_vinculada_id) return true
      if (isEdicao.value && Number(v.medicao_vinculada_id) === Number(medicaoId.value)) return true
      return false
    })
  } catch (e) {
    console.error('Erro ao carregar vistorias pré-medição', e)
  } finally {
    loadingVistorias.value = false
  }
}

async function carregarObra() {
  if (!obraId.value) return
  try {
    const res = await apiService.getObra(obraId.value)
    obra.value = res.data
  } catch (err) {
    console.error(err)
  }
}

async function carregarOrcamentoResumo() {
  loadingOrcamento.value = true
  try {
    const resResumo = await apiService.getOrcamentoResumo(obraId.value, { incluir_pais: true })
    const itens = Array.isArray(resResumo.data) ? resResumo.data : (resResumo.data?.itens || [])

    let itensMedicaoMap = {}
    if (isEdicao.value) {
      const resMed = await apiService.getMedicao(medicaoId.value)
      medicaoExistente.value = resMed.data
      periodoInicio.value = resMed.data.data_inicio || ''
      periodoFim.value = resMed.data.data_fim || ''
      vistoriaSelecionadaId.value = resMed.data.vistoria_pre_medicao || null

      if (resMed.data.itens) {
        resMed.data.itens.forEach(it => {
          itensMedicaoMap[it.item_orcamento] = Number(it.quantidade)
        })
      }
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
    $q.notify({ type: 'negative', message: 'Erro ao carregar planilha orçamentária da obra.' })
  } finally {
    loadingOrcamento.value = false
  }
}

async function salvarMedicao(submeterAposSalvar = false) {
  const itensParaSalvar = itensPlanilha.value
    .filter(it => !it.eh_item_pai && calcularQtdEPercentual(it).qtd > 0)
    .map(it => ({
      item_orcamento: it.id,
      quantidade: calcularQtdEPercentual(it).qtd,
    }))

  if (!vistoriaSelecionadaId.value) {
    $q.notify({ type: 'warning', message: 'Selecione uma Vistoria Pré-Medição concluída para vincular à medição.' })
    return
  }

  if (itensParaSalvar.length === 0) {
    $q.notify({ type: 'warning', message: 'Informe a quantidade de pelo menos um item para registrar a medição.' })
    return
  }

  salvando.value = true
  try {
    const payload = {
      obra: obra.value.id,
      vistoria_pre_medicao: vistoriaSelecionadaId.value,
      data_inicio: periodoInicio.value || null,
      data_fim: periodoFim.value || null,
      itens_dados: itensParaSalvar,
    }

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
    $q.notify({
      type: 'negative',
      message: e.response?.data?.erro || e.response?.data?.detail || 'Erro ao salvar medição.',
    })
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

onMounted(async () => {
  await carregarObra()
  await carregarVistoriasPreMedicao()
  await carregarOrcamentoResumo()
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
  transition: background-color 0.2s ease;
}
.linha-alterada:hover,
.linha-alterada:hover td {
  background-color: #fff59d !important;
}
</style>
