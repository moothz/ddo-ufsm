<template>
  <q-page class="q-pa-md q-pa-md-lg" v-if="obra">
    <!-- Header -->
    <div class="row items-center justify-between q-mb-lg q-col-gutter-sm">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round icon="arrow_back" color="primary" @click="voltar" />
        <div>
          <h1 class="text-h5 text-weight-bold text-primary q-ma-none">
            {{ isEdicao ? `Editar Boletim de Medição #${String(medicaoExistente?.numero || '').padStart(2, '0')}` : 'Lançamento de Novo Boletim de Medição' }}
          </h1>
          <div class="text-caption text-grey-7">
            [{{ obra.id_obra }}] {{ obra.nome || obra.objeto_contratado }}
          </div>
        </div>
      </div>

      <div class="row items-center q-gutter-sm">
        <div class="text-right">
          <div class="text-caption text-grey-7">Valor Desta Medição:</div>
          <div class="text-h5 text-weight-bold text-primary">{{ formatMoeda(totalMedicaoCalculado) }}</div>
          <div v-if="valorTotalObraReferencia > 0" class="text-caption text-secondary text-weight-bold">
            {{ formatPercentual(percentualDaObra) }} {{ tipoMedicao === 'aditivo' ? 'do aditivo' : (tipoMedicao === 'reajuste' ? 'do previsto de reajuste' : 'do total do contrato') }}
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
          <q-icon name="trending_up" color="warning" size="28px" />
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

    <!-- Seção Itens Orçamentários — Boletim de Medição Padrão TCU (Contrato ou Aditivo) -->
    <template v-else>
      <q-banner class="bg-blue-1 text-primary card-rounded q-mb-md shadow-1">
        <template v-slot:avatar>
          <q-icon name="info" color="primary" size="28px" />
        </template>
        <div class="text-weight-bold">Boletim de Medição (Padrão TCU):</div>
        <div class="text-caption">
          No bloco <strong>Medição Atual</strong> (em destaque amarelo), você pode informar tanto a <strong>Quantidade</strong> executada no período quanto o <strong>Percentual (%)</strong> — os dois campos sincronizam automaticamente e atualizam em tempo real o <strong>Acumulado Total</strong>, os totais por grupo e o <strong>Saldo a Medir</strong>.
        </div>
      </q-banner>

      <!-- Resumo ao Vivo dos 4 Blocos do Boletim -->
      <div class="row q-col-gutter-sm q-mb-md">
        <div class="col-12 col-sm-6 col-md-3">
          <q-card class="card-rounded shadow-1 bg-grey-9 text-white">
            <q-card-section class="q-py-sm">
              <div class="text-caption text-grey-4">Acumulado Anterior</div>
              <div class="text-subtitle1 text-weight-bold">{{ formatMoeda(resumoGeral.valorAnterior) }}</div>
              <div class="text-caption text-grey-4">{{ formatPercentual(resumoGeral.pctAnterior) }}</div>
            </q-card-section>
          </q-card>
        </div>
        <div class="col-12 col-sm-6 col-md-3">
          <q-card class="card-rounded shadow-1 bg-primary text-white">
            <q-card-section class="q-py-sm">
              <div class="text-caption text-blue-2">Medição Atual (Mês)</div>
              <div class="text-subtitle1 text-weight-bold">{{ formatMoeda(resumoGeral.valorAtual) }}</div>
              <div class="text-caption text-blue-2">{{ formatPercentual(resumoGeral.pctAtual) }}</div>
            </q-card-section>
          </q-card>
        </div>
        <div class="col-12 col-sm-6 col-md-3">
          <q-card class="card-rounded shadow-1 bg-accent text-white">
            <q-card-section class="q-py-sm">
              <div class="text-caption text-green-1">Acumulado Total</div>
              <div class="text-subtitle1 text-weight-bold">{{ formatMoeda(resumoGeral.valorAcumulado) }}</div>
              <div class="text-caption text-green-1">{{ formatPercentual(resumoGeral.pctAcumulado) }}</div>
            </q-card-section>
          </q-card>
        </div>
        <div class="col-12 col-sm-6 col-md-3">
          <q-card
            class="card-rounded shadow-1 text-white"
            :class="resumoGeral.valorSaldo < 0 ? 'bg-negative' : 'bg-secondary'"
          >
            <q-card-section class="q-py-sm">
              <div class="text-caption text-blue-1">Saldo a Medir</div>
              <div class="text-subtitle1 text-weight-bold">{{ formatMoeda(resumoGeral.valorSaldo) }}</div>
              <div class="text-caption text-blue-1">{{ formatPercentual(resumoGeral.pctSaldo) }}</div>
            </q-card-section>
          </q-card>
        </div>
      </div>

      <!-- Card de Período da Medição -->
      <q-card class="card-rounded shadow-1 q-mb-md">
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
            <div class="col-12 col-md-4">
              <q-input
                v-model="filtroBusca"
                dense
                outlined
                clearable
                label="Buscar item na planilha"
                placeholder="Código ou descrição..."
              >
                <template v-slot:prepend><q-icon name="search" size="18px" /></template>
              </q-input>
            </div>
          </div>
        </q-card-section>
      </q-card>

      <!-- Alerta de itens acima do contratado -->
      <q-banner
        v-if="resumoGeral.acimaContratadoCount > 0"
        class="bg-red-1 text-negative card-rounded q-mb-md shadow-1"
        rounded
      >
        <template v-slot:avatar>
          <q-icon name="warning" color="negative" size="26px" />
        </template>
        <div class="text-weight-bold">
          Atenção: {{ resumoGeral.acimaContratadoCount }} item(ns) com quantidade acumulada acima da quantidade contratada (destacados em vermelho).
        </div>
      </q-banner>

      <!-- Tabela de Lançamento do Boletim de Medição -->
      <q-card class="card-rounded shadow-1 q-mb-lg">
        <q-card-section class="row items-center justify-between q-pb-sm">
          <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
            <q-icon name="list_alt" size="22px" />
            <span>
              Planilha de Boletim ({{ tipoMedicao === 'aditivo' ? (aditivosOptions.find(a => a.value === orcamentoSelecionadoId)?.label || 'Aditivo') : 'Orçamento Original' }})
            </span>
          </div>
          <q-toggle
            v-model="apenasComMedicao"
            color="primary"
            dense
            label="Exibir apenas itens preenchidos neste boletim"
            class="text-caption text-weight-medium"
          />
        </q-card-section>
        <q-separator />

        <q-card-section class="q-pa-none">
          <div v-if="loadingOrcamento" class="text-center q-py-xl">
            <q-spinner-dots size="48px" color="primary" />
          </div>

          <div v-else-if="itensPlanilha.length === 0" class="text-center text-grey-6 q-py-xl">
            Nenhum item orçamentário encontrado para a planilha selecionada. Importe a planilha primeiro na aba Orçamentos.
          </div>

          <div v-else class="q-pa-sm overflow-auto">
            <table class="tabela-boletim full-width">
              <thead>
                <tr>
                  <th rowspan="2" class="th-base" style="min-width: 56px;">Item</th>
                  <th rowspan="2" class="th-base text-center" style="min-width: 72px;">Código</th>
                  <th rowspan="2" class="th-base" style="min-width: 240px;">Descrição do Serviço</th>
                  <th rowspan="2" class="th-base text-center" style="min-width: 48px;">Und.</th>
                  <th rowspan="2" class="th-base text-right" style="min-width: 76px;">Quant.</th>
                  <th rowspan="2" class="th-base text-right" style="min-width: 98px;">V. Unit. c/ BDI</th>
                  <th rowspan="2" class="th-base text-right" style="min-width: 108px;">Valor Total (R$)</th>
                  <th colspan="3" class="th-ant text-center sep-bloco">Acumulado Anterior</th>
                  <th colspan="3" class="th-atu text-center sep-bloco">Medição Atual (Preencher)</th>
                  <th colspan="3" class="th-acu text-center sep-bloco">Acumulado Total</th>
                  <th colspan="3" class="th-sal text-center sep-bloco">Saldo a Medir</th>
                </tr>
                <tr>
                  <th class="th-ant text-right sep-bloco" style="min-width: 70px;">Quant.</th>
                  <th class="th-ant text-right" style="min-width: 64px;">%</th>
                  <th class="th-ant text-right" style="min-width: 100px;">Valor (R$)</th>

                  <th class="th-atu text-center sep-bloco" style="min-width: 102px;">Quant.</th>
                  <th class="th-atu text-center" style="min-width: 96px;">%</th>
                  <th class="th-atu text-right" style="min-width: 105px;">Valor (R$)</th>

                  <th class="th-acu text-right sep-bloco" style="min-width: 72px;">Quant.</th>
                  <th class="th-acu text-right" style="min-width: 66px;">%</th>
                  <th class="th-acu text-right" style="min-width: 102px;">Valor (R$)</th>

                  <th class="th-sal text-right sep-bloco" style="min-width: 72px;">Quant.</th>
                  <th class="th-sal text-right" style="min-width: 66px;">%</th>
                  <th class="th-sal text-right" style="min-width: 102px;">Valor (R$)</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="row in linhasCalculadasVisiveis"
                  :key="row.raw.id"
                  :class="{
                    'linha-grupo-n1 text-weight-bold': row.raw.eh_item_pai && row.nivel === 0,
                    'linha-grupo-sub text-weight-bold': row.raw.eh_item_pai && row.nivel > 0,
                    'linha-acima': !row.raw.eh_item_pai && row.acimaContratado,
                    'linha-alterada': !row.raw.eh_item_pai && row.foiMedido && !row.acimaContratado
                  }"
                >
                  <td class="text-weight-bold nowrap" :style="{ paddingLeft: getPaddingPorNivel(row.raw.codigo) }">
                    {{ row.raw.codigo }}
                  </td>
                  <td class="text-center text-caption">{{ row.raw.eh_item_pai ? '' : (row.raw.codigo_composicao || '') }}</td>
                  <td :style="{ paddingLeft: getPaddingPorNivel(row.raw.codigo) }">
                    {{ row.raw.descricao }}
                    <q-badge v-if="!row.raw.eh_item_pai && row.acimaContratado" color="negative" dense class="q-ml-xs">
                      Acima do contratado
                    </q-badge>
                  </td>
                  <td class="text-center">{{ row.raw.eh_item_pai ? '' : row.raw.unidade }}</td>
                  <td class="text-right nowrap">{{ row.raw.eh_item_pai ? '' : formatQtdLimpa(row.qtdContratada) }}</td>
                  <td class="text-right nowrap">{{ row.raw.eh_item_pai ? '' : formatMoeda(row.valorUnitario) }}</td>
                  <td class="text-right text-weight-bold nowrap">{{ formatMoeda(row.valorTotalContratado) }}</td>

                  <!-- Acumulado Anterior -->
                  <td class="text-right nowrap sep-bloco">{{ row.raw.eh_item_pai ? '' : formatQtdLimpa(row.qtdAnterior) }}</td>
                  <td class="text-right nowrap">{{ formatPercentual(row.pctAnterior) }}</td>
                  <td class="text-right nowrap">{{ formatMoeda(row.valorAnterior) }}</td>

                  <!-- Medição Atual (Campos Editáveis nas Folhas | Total Ponderado nos Grupos) -->
                  <td class="text-center sep-bloco cell-medicao-atual">
                    <q-input
                      v-if="!row.raw.eh_item_pai"
                      :model-value="row.raw.qtd_input"
                      @update:model-value="val => onQtdInputChange(row.raw, val)"
                      dense
                      outlined
                      placeholder="0"
                      class="bg-white input-compacto"
                      input-class="text-right text-weight-bold text-primary"
                      @focus="$event.target.select()"
                    />
                  </td>
                  <td class="text-center cell-medicao-atual">
                    <template v-if="!row.raw.eh_item_pai">
                      <q-input
                        :model-value="row.raw.pct_input"
                        @update:model-value="val => onPctInputChange(row.raw, val)"
                        dense
                        outlined
                        suffix="%"
                        placeholder="0"
                        class="bg-white input-compacto"
                        input-class="text-right"
                        @focus="$event.target.select()"
                      />
                    </template>
                    <span v-else class="nowrap">{{ formatPercentual(row.pctAtual) }}</span>
                  </td>
                  <td class="text-right text-weight-bold nowrap cell-medicao-atual" :class="row.foiMedido ? 'text-primary' : ''">
                    {{ formatMoeda(row.valorAtual) }}
                  </td>

                  <!-- Acumulado Total -->
                  <td class="text-right nowrap sep-bloco">{{ row.raw.eh_item_pai ? '' : formatQtdLimpa(row.qtdAcumulada) }}</td>
                  <td class="text-right nowrap">{{ formatPercentual(row.pctAcumulado) }}</td>
                  <td class="text-right text-weight-bold nowrap">{{ formatMoeda(row.valorAcumulado) }}</td>

                  <!-- Saldo a Medir -->
                  <td
                    class="text-right nowrap sep-bloco"
                    :class="row.acimaContratado ? 'text-negative text-weight-bold' : (row.qtdSaldo > 0 ? 'text-positive' : '')"
                  >
                    {{ row.raw.eh_item_pai ? '' : formatQtdLimpa(row.qtdSaldo) }}
                  </td>
                  <td
                    class="text-right nowrap"
                    :class="row.acimaContratado ? 'text-negative text-weight-bold' : ''"
                  >
                    {{ formatPercentual(row.pctSaldo) }}
                  </td>
                  <td
                    class="text-right nowrap"
                    :class="row.acimaContratado ? 'text-negative text-weight-bold' : ''"
                  >
                    {{ formatMoeda(row.valorSaldo) }}
                  </td>
                </tr>
              </tbody>
              <tfoot>
                <tr class="linha-total-geral text-weight-bold">
                  <td colspan="6" class="text-right">TOTAL GERAL DA OBRA:</td>
                  <td class="text-right nowrap">{{ formatMoeda(resumoGeral.valorTotalContratado) }}</td>

                  <td class="sep-bloco"></td>
                  <td class="text-right nowrap">{{ formatPercentual(resumoGeral.pctAnterior) }}</td>
                  <td class="text-right nowrap">{{ formatMoeda(resumoGeral.valorAnterior) }}</td>

                  <td class="sep-bloco"></td>
                  <td class="text-right nowrap text-amber-3">{{ formatPercentual(resumoGeral.pctAtual) }}</td>
                  <td class="text-right nowrap text-amber-3">{{ formatMoeda(resumoGeral.valorAtual) }}</td>

                  <td class="sep-bloco"></td>
                  <td class="text-right nowrap">{{ formatPercentual(resumoGeral.pctAcumulado) }}</td>
                  <td class="text-right nowrap">{{ formatMoeda(resumoGeral.valorAcumulado) }}</td>

                  <td class="sep-bloco"></td>
                  <td class="text-right nowrap">{{ formatPercentual(resumoGeral.pctSaldo) }}</td>
                  <td class="text-right nowrap">{{ formatMoeda(resumoGeral.valorSaldo) }}</td>
                </tr>
              </tfoot>
            </table>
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

const filtroBusca = ref('')
const apenasComMedicao = ref(false)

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

function parseNumeroDecimal(rawVal) {
  const s0 = String(rawVal ?? '').replace('%', '').trim()
  if (!s0) return 0
  let str = s0
  if (str.includes(',') && str.includes('.')) {
    str = str.replace(/\./g, '').replace(',', '.')
  } else {
    str = str.replace(',', '.')
  }
  const num = parseFloat(str)
  return isNaN(num) || num < 0 ? 0 : num
}

function formatInputNumber(num) {
  if (!num || num <= 0) return ''
  return String(Number(num.toFixed(4)))
}

function formatQtdLimpa(val) {
  const num = Number(val)
  if (!num || isNaN(num)) return '0'
  return Number(num.toFixed(4)).toLocaleString('pt-BR', { maximumFractionDigits: 4 })
}

function onQtdInputChange(item, novoVal) {
  item.qtd_input = novoVal
  const qtd = Number(parseNumeroDecimal(novoVal).toFixed(4))
  item.qtd_atual_num = qtd
  const qtdContratada = Number(item.quantidade_contratada) || 0
  if (qtd > 0 && qtdContratada > 0) {
    const pct = Number(((qtd / qtdContratada) * 100).toFixed(4))
    item.pct_input = String(pct)
  } else {
    item.pct_input = ''
  }
}

function onPctInputChange(item, novoVal) {
  item.pct_input = novoVal
  const pct = parseNumeroDecimal(novoVal)
  const qtdContratada = Number(item.quantidade_contratada) || 0
  if (pct > 0 && qtdContratada > 0) {
    const qtd = Number(((pct / 100) * qtdContratada).toFixed(4))
    item.qtd_atual_num = qtd
    item.qtd_input = formatInputNumber(qtd)
  } else {
    item.qtd_atual_num = 0
    item.qtd_input = ''
  }
}

function getPaddingPorNivel(codigo) {
  if (!codigo) return '8px'
  const dots = (String(codigo).match(/\./g) || []).length
  return `${8 + dots * 10}px`
}

// Calcula toda a hierarquia (folhas + grupos na própria linha do título) em tempo real sem arredondar por item
const linhasCalculadas = computed(() => {
  const folhasMap = []
  const tempRows = itensPlanilha.value.map(it => {
    const nivel = (String(it.codigo || '').match(/\./g) || []).length
    if (it.eh_item_pai) {
      return { raw: it, nivel, isPai: true }
    }
    const F = Number(it.quantidade_contratada) || 0
    const G = Number(it.valor_unitario_reajustado) || 0
    const H = F * G

    const I = Number(it.qtd_anterior) || 0
    const J = F > 0 ? (I / F) * 100 : 0
    const K = I * G

    const L = Number(it.qtd_atual_num) || 0
    const M = F > 0 ? (L / F) * 100 : 0
    const N = L * G

    const O = I + L
    const P = F > 0 ? (O / F) * 100 : 0
    const Q = O * G

    const R = F - O
    const S = F > 0 ? (R / F) * 100 : 0
    const T = H - Q

    const foiMedido = L > 0
    const acimaContratado = (F > 0 && O > F + 1e-7) || (F === 0 && O > 0)

    const folhaObj = {
      raw: it,
      nivel,
      isPai: false,
      qtdContratada: F,
      valorUnitario: G,
      valorTotalContratado: H,
      qtdAnterior: I,
      pctAnterior: J,
      valorAnterior: K,
      qtdAtual: L,
      pctAtual: M,
      valorAtual: N,
      qtdAcumulada: O,
      pctAcumulado: P,
      valorAcumulado: Q,
      qtdSaldo: R,
      pctSaldo: S,
      valorSaldo: T,
      foiMedido,
      acimaContratado,
    }
    folhasMap.push(folhaObj)
    return folhaObj
  })

  return tempRows.map(row => {
    if (!row.isPai) return row
    const prefix = `${row.raw.codigo}.`
    const desc = folhasMap.filter(f => String(f.raw.codigo).startsWith(prefix))
    const H = desc.reduce((a, f) => a + f.valorTotalContratado, 0)
    const K = desc.reduce((a, f) => a + f.valorAnterior, 0)
    const N = desc.reduce((a, f) => a + f.valorAtual, 0)
    const Q = desc.reduce((a, f) => a + f.valorAcumulado, 0)
    const T = H - Q

    return {
      ...row,
      qtdContratada: 0,
      valorUnitario: 0,
      valorTotalContratado: H,
      qtdAnterior: 0,
      pctAnterior: H > 0 ? (K / H) * 100 : 0,
      valorAnterior: K,
      qtdAtual: 0,
      pctAtual: H > 0 ? (N / H) * 100 : 0,
      valorAtual: N,
      qtdAcumulada: 0,
      pctAcumulado: H > 0 ? (Q / H) * 100 : 0,
      valorAcumulado: Q,
      qtdSaldo: 0,
      pctSaldo: H > 0 ? (T / H) * 100 : 0,
      valorSaldo: T,
      foiMedido: N > 0,
      acimaContratado: desc.some(f => f.acimaContratado),
    }
  })
})

const linhasCalculadasVisiveis = computed(() => {
  let lista = linhasCalculadas.value
  if (apenasComMedicao.value) {
    lista = lista.filter(r => r.foiMedido)
  }
  const termo = (filtroBusca.value || '').trim().toLowerCase()
  if (!termo) return lista

  const folhasMatch = lista.filter(r =>
    !r.isPai && (
      String(r.raw.codigo || '').toLowerCase().includes(termo) ||
      String(r.raw.codigo_composicao || '').toLowerCase().includes(termo) ||
      String(r.raw.descricao || '').toLowerCase().includes(termo)
    )
  )
  const ancestrais = new Set()
  folhasMatch.forEach(f => {
    const parts = String(f.raw.codigo || '').split('.')
    for (let i = 1; i < parts.length; i++) {
      ancestrais.add(parts.slice(0, i).join('.'))
    }
  })
  return lista.filter(r =>
    (r.isPai && (ancestrais.has(String(r.raw.codigo)) || String(r.raw.descricao || '').toLowerCase().includes(termo))) ||
    (!r.isPai && folhasMatch.includes(r))
  )
})

const resumoGeral = computed(() => {
  const folhas = linhasCalculadas.value.filter(r => !r.isPai)
  const H = folhas.reduce((a, f) => a + f.valorTotalContratado, 0)
  const K = folhas.reduce((a, f) => a + f.valorAnterior, 0)
  const N = folhas.reduce((a, f) => a + f.valorAtual, 0)
  const Q = folhas.reduce((a, f) => a + f.valorAcumulado, 0)
  const T = H - Q
  return {
    valorTotalContratado: H,
    valorAnterior: K,
    pctAnterior: H > 0 ? (K / H) * 100 : 0,
    valorAtual: N,
    pctAtual: H > 0 ? (N / H) * 100 : 0,
    valorAcumulado: Q,
    pctAcumulado: H > 0 ? (Q / H) * 100 : 0,
    valorSaldo: T,
    pctSaldo: H > 0 ? (T / H) * 100 : 0,
    acimaContratadoCount: folhas.filter(f => f.acimaContratado).length,
  }
})

const totalMedicaoCalculado = computed(() => {
  if (tipoMedicao.value === 'reajuste') {
    return Number(valorReajusteInput.value) || 0
  }
  return resumoGeral.value.valorAtual
})

const valorTotalObraReferencia = computed(() => {
  if (tipoMedicao.value === 'reajuste') {
    return Number(demonstrativo.value?.reajuste_valor_previsto) || 0
  }
  if (resumoGeral.value.valorTotalContratado > 0) {
    return resumoGeral.value.valorTotalContratado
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
  } catch {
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
    if (isEdicao.value && medicaoId.value) params.medicao_id = medicaoId.value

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
      const qtdAnt = it.qtd_anterior !== undefined ? Number(it.qtd_anterior) : (Number(it.quantidade_acumulada_medicoes) || 0)
      const qtdMedirVal = itensMedicaoMap[it.id] || 0
      let qtdInput = ''
      let pctInput = ''
      if (qtdMedirVal > 0) {
        qtdInput = formatInputNumber(qtdMedirVal)
        if (qtdContratada > 0) {
          pctInput = String(Number(((qtdMedirVal / qtdContratada) * 100).toFixed(4)))
        }
      }

      return {
        ...it,
        qtd_anterior: qtdAnt,
        qtd_atual_num: qtdMedirVal > 0 ? Number(qtdMedirVal.toFixed(4)) : 0,
        qtd_input: qtdInput,
        pct_input: pctInput,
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
      .filter(it => !it.eh_item_pai && Number(it.qtd_atual_num) > 0)
      .map(it => ({
        item_orcamento: it.id,
        quantidade: Number(Number(it.qtd_atual_num).toFixed(4)),
      }))

    if (itensParaSalvar.length === 0) {
      $q.notify({ type: 'warning', message: 'Informe a quantidade ou percentual de pelo menos um item para registrar a medição.' })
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
.tabela-boletim {
  border-collapse: collapse;
  font-size: 12px;
}
.tabela-boletim th,
.tabela-boletim td {
  border: 1px solid #d9e1ec;
  padding: 5px 7px;
}
.tabela-boletim thead th {
  color: #ffffff;
  font-weight: 700;
}
.th-base {
  background-color: var(--q-primary);
}
.th-ant {
  background-color: #364f78;
}
.th-atu {
  background-color: #9c6500;
}
.th-acu {
  background-color: var(--q-accent);
}
.th-sal {
  background-color: var(--q-secondary);
}
.sep-bloco {
  border-left: 2px solid #8a9bb2 !important;
}
.nowrap {
  white-space: nowrap;
}
.cell-medicao-atual {
  background-color: rgba(255, 193, 7, 0.10);
}
.input-compacto {
  max-width: 98px;
  margin: 0 auto;
}
.linha-grupo-n1 td {
  background-color: #dbe7f5;
  color: var(--q-primary);
}
.linha-grupo-sub td {
  background-color: #edf2f7;
  color: var(--q-dark);
}
.linha-alterada td {
  background-color: #fff9c4 !important;
  transition: background-color 0.15s ease;
}
.linha-acima td {
  background-color: #fee2e2 !important;
}
.linha-total-geral td {
  background-color: var(--q-primary);
  color: #ffffff;
  font-size: 13px;
  padding: 8px 7px;
}
</style>
