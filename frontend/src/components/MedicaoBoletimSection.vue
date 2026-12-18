<template>
  <div
    :class="isMultiMode ? 'medicao-multi-wrapper q-mb-xl' : ''"
    :id="`medicao-section-${medicaoId}`"
  >
    <div v-if="loadingInicial" class="q-pa-xl text-center">
      <q-spinner-dots size="42px" color="primary" />
      <div class="text-caption text-grey-6 q-mt-sm">Carregando medição...</div>
    </div>

    <template v-else-if="medicao">
      <!-- Header e Ações -->
      <div class="row items-center justify-between q-mb-md q-col-gutter-sm">
        <div class="row items-center q-gutter-sm">
          <q-btn v-if="showBackButton" flat round icon="arrow_back" color="primary" @click="$emit('back')" />
          <div>
            <div class="row items-center q-gutter-sm">
              <h2 class="text-h5 text-weight-bold text-primary q-ma-none">
                Boletim de Medição #{{ String(medicao.numero).padStart(2, '0') }}
              </h2>
              <q-badge
                :color="medicao.tipo_medicao === 'aditivo' ? 'secondary' : (medicao.tipo_medicao === 'reajuste' ? 'warning' : 'primary')"
                :text-color="medicao.tipo_medicao === 'reajuste' ? 'dark' : 'white'"
                class="text-weight-bold"
              >
                {{ medicao.orcamento_titulo || (medicao.tipo_medicao === 'reajuste' ? 'Reajuste Contratual' : 'Orçamento Original') }}
              </q-badge>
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
              <span v-if="medicao.data_aprovacao" class="text-weight-bold text-accent q-ml-sm">
                | Aprovada em {{ formatData(medicao.data_aprovacao) }}<template v-if="medicao.aprovada_por_nome"> por {{ medicao.aprovada_por_nome }}</template>
              </span>
            </div>
          </div>
        </div>

        <!-- Botões de Ação por Perfil e Status -->
        <div class="row items-center q-gutter-sm">
          <q-btn
            color="secondary"
            icon="picture_as_pdf"
            label="Exportar Boletim PDF"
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
              :to="`/empresa/obras/${targetObraId}/medicoes/${medicao.id}/editar`"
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

      <!-- Card de Vistoria Pré-Medição Vinculada / Vínculo pelo Fiscal -->
      <q-card
        v-if="medicao.vistoria_pre_medicao_data"
        class="card-rounded shadow-1 q-mb-lg"
        :class="medicao.vistoria_pre_medicao_data.status === 'concluida' ? 'bg-indigo-1' : 'bg-amber-1'"
      >
        <q-card-section class="row items-start justify-between q-col-gutter-md">
          <div class="col-12 col-md">
            <div class="row items-center q-gutter-sm q-mb-xs">
              <q-icon
                :name="medicao.vistoria_pre_medicao_data.status === 'concluida' ? 'verified' : 'hourglass_top'"
                :color="medicao.vistoria_pre_medicao_data.status === 'concluida' ? 'primary' : 'warning'"
                size="24px"
              />
              <div class="text-subtitle2 text-weight-bold text-primary">
                Vistoria Pré-Medição Vinculada: #{{ medicao.vistoria_pre_medicao_data.id }}
              </div>
              <q-chip
                dense
                size="sm"
                :color="medicao.vistoria_pre_medicao_data.status === 'concluida' ? 'accent' : 'warning'"
                :text-color="medicao.vistoria_pre_medicao_data.status === 'concluida' ? 'white' : 'dark'"
                class="text-weight-bold"
              >
                {{ medicao.vistoria_pre_medicao_data.status_display || (medicao.vistoria_pre_medicao_data.status === 'concluida' ? 'Concluída' : 'Aguardando Pareceres') }}
              </q-chip>
            </div>

            <div class="text-caption text-grey-8">
              Realizada em {{ formatData(medicao.vistoria_pre_medicao_data.data_vistoria) }} |
              Fiscal: {{ medicao.vistoria_pre_medicao_data.engenheiro_nome || 'Fiscal Responsável' }} |
              {{ medicao.vistoria_pre_medicao_data.total_pareceres }} parecer(es) técnico(s) registrado(s)
            </div>

            <!-- Outros boletins que compartilham esta mesma Vistoria Pré-Medição -->
            <div
              v-if="outrosBoletinsCompartilhados.length > 0"
              class="row items-center q-gutter-xs q-mt-xs"
            >
              <span class="text-caption text-primary text-weight-medium">
                <q-icon name="share" size="14px" class="q-mr-xs" />Também vinculada a:
              </span>
              <q-chip
                v-for="mv in outrosBoletinsCompartilhados"
                :key="mv.id"
                clickable
                dense
                size="sm"
                color="white"
                text-color="primary"
                icon="receipt_long"
                class="text-weight-medium"
                @click="$emit('select-medicao', mv.id)"
              >
                Medição #{{ String(mv.numero).padStart(2, '0') }} ({{ mv.orcamento_titulo }} — {{ mv.status_display }})
              </q-chip>
            </div>

            <!-- Fiscais pendentes -->
            <div
              v-if="medicao.vistoria_pre_medicao_data.fiscais_pendentes?.length"
              class="row items-center q-gutter-xs q-mt-xs"
            >
              <span class="text-caption text-grey-8 text-weight-medium">Fiscais pendentes:</span>
              <q-chip
                v-for="fp in medicao.vistoria_pre_medicao_data.fiscais_pendentes"
                :key="fp.id"
                dense
                size="xs"
                color="orange-2"
                text-color="orange-10"
              >
                {{ fp.nome }}
              </q-chip>
            </div>

            <!-- Pareceres registrados -->
            <div
              v-if="medicao.vistoria_pre_medicao_data.pareceres?.length"
              class="q-mt-sm q-gutter-xs"
            >
              <div
                v-for="par in medicao.vistoria_pre_medicao_data.pareceres"
                :key="par.id"
                class="bg-white q-pa-xs rounded-borders text-caption"
              >
                <span class="text-weight-bold text-primary">{{ par.engenheiro_nome }}</span>:
                {{ par.descricao }}
              </div>
            </div>
          </div>

          <div class="col-12 col-md-auto row items-center q-gutter-xs">
            <q-btn
              v-if="podeRegistrarParecerVinculada"
              color="primary"
              size="sm"
              icon="edit_note"
              label="Registrar Meu Parecer"
              unelevated
              no-caps
              @click="abrirModalParecerVinculada"
            />
            <q-btn
              flat
              dense
              color="primary"
              icon="visibility"
              label="Ver Vistoria"
              no-caps
              :to="getRotaVistoria()"
            />
            <q-btn
              v-if="podeGerenciarMedicao && medicao.status !== 'aprovada'"
              flat
              dense
              color="negative"
              icon="link_off"
              label="Desvincular"
              no-caps
              :loading="vinculandoVistoria"
              @click="confirmarDesvincularVistoria"
            />
          </div>
        </q-card-section>
      </q-card>

      <!-- Painel do Fiscal para vincular/criar Vistoria Pré-Medição -->
      <q-card
        v-else-if="podeGerenciarMedicao && medicao.status !== 'aprovada'"
        class="card-rounded shadow-1 q-mb-lg bg-amber-1"
      >
        <q-card-section>
          <div class="row items-center q-gutter-sm q-mb-xs">
            <q-icon name="pending_actions" color="warning" size="24px" />
            <div class="text-subtitle2 text-weight-bold text-primary">
              Vistoria Pré-Medição não vinculada
            </div>
          </div>
          <div class="text-caption text-grey-8 q-mb-md">
            Crie uma nova Vistoria Pré-Medição ou selecione um relatório de vistoria já registrado nesta obra (você pode reutilizar o mesmo relatório em mais de um boletim, como Contrato + Reajuste ou Aditivo).
          </div>

          <div class="row q-col-gutter-sm items-center">
            <div class="col-12 col-md-6">
              <q-select
                v-model="vistoriaSelecionadaId"
                :options="vistoriasDisponiveisOptions"
                option-value="value"
                option-label="label"
                emit-value
                map-options
                clearable
                outlined
                dense
                bg-color="white"
                label="Selecionar Vistoria Pré-Medição existente"
              >
                <template v-slot:no-option>
                  <q-item>
                    <q-item-section class="text-grey text-caption">
                      Nenhuma vistoria pré-medição cadastrada nesta obra.
                    </q-item-section>
                  </q-item>
                </template>
              </q-select>
            </div>
            <div class="col-12 col-md-auto row q-gutter-sm">
              <q-btn
                color="primary"
                icon="link"
                label="Vincular Vistoria"
                unelevated
                no-caps
                :disable="!vistoriaSelecionadaId"
                :loading="vinculandoVistoria"
                @click="vincularVistoriaSelecionada"
              />
              <q-btn
                outline
                color="primary"
                icon="add_a_photo"
                label="Registrar Nova Vistoria Pré-Medição"
                no-caps
                :to="getRotaNovaVistoriaPreMedicao()"
              />
            </div>
          </div>
        </q-card-section>
      </q-card>

      <!-- Informação para Empresa quando ainda não há vistoria vinculada -->
      <q-banner
        v-else-if="authStore.isEmpresa"
        class="bg-blue-1 text-primary card-rounded q-mb-lg shadow-1"
        rounded
      >
        <template v-slot:avatar>
          <q-icon name="info" color="primary" size="24px" />
        </template>
        <div class="text-caption">
          <span v-if="medicao.status === 'submetida'">
            Aguardando realização e vínculo da Vistoria Pré-Medição pela equipe de fiscalização para análise e aprovação.
          </span>
          <span v-else>
            Após submeter esta pré-medição, os fiscais da obra realizarão a vistoria e o vínculo técnico do relatório.
          </span>
        </div>
      </q-banner>

      <!-- KPIs Rápidos (Padrão TCU para Contrato/Aditivo | Específico para Reajuste) -->
      <div v-if="medicao.tipo_medicao !== 'reajuste' && totaisBoletim" class="row q-col-gutter-md q-mb-lg">
        <div class="col-12 col-sm-6 col-md-3">
          <q-card class="card-rounded shadow-1 bg-grey-9 text-white full-height">
            <q-card-section>
              <div class="text-caption text-grey-4">Acumulado Anterior</div>
              <div class="text-h6 text-weight-bold">{{ formatMoeda(totaisBoletim.valor_anterior) }}</div>
              <div class="text-caption text-grey-3 q-mt-xs">
                {{ formatPercentual(totaisBoletim.pct_anterior) }} do contrato ({{ formatMoeda(totaisBoletim.valor_total_contratado) }})
              </div>
            </q-card-section>
          </q-card>
        </div>

        <div class="col-12 col-sm-6 col-md-3">
          <q-card class="card-rounded shadow-1 bg-primary text-white full-height">
            <q-card-section>
              <div class="text-caption text-blue-2">Medição Atual (#{{ String(medicao.numero).padStart(2, '0') }})</div>
              <div class="text-h6 text-weight-bold">{{ formatMoeda(totaisBoletim.valor_atual) }}</div>
              <div class="text-caption text-blue-2 q-mt-xs">
                {{ formatPercentual(totaisBoletim.pct_atual) }} • {{ totaisBoletim.itens_medidos_count }} de {{ totaisBoletim.total_itens_folha }} itens medidos
              </div>
            </q-card-section>
          </q-card>
        </div>

        <div class="col-12 col-sm-6 col-md-3">
          <q-card class="card-rounded shadow-1 bg-accent text-white full-height">
            <q-card-section>
              <div class="text-caption text-green-1">Acumulado Total</div>
              <div class="text-h6 text-weight-bold">{{ formatMoeda(totaisBoletim.valor_acumulado) }}</div>
              <div class="text-caption text-green-1 q-mt-xs">
                {{ formatPercentual(totaisBoletim.pct_acumulado) }} executado até este boletim
              </div>
            </q-card-section>
          </q-card>
        </div>

        <div class="col-12 col-sm-6 col-md-3">
          <q-card
            class="card-rounded shadow-1 text-white full-height"
            :class="totaisBoletim.valor_saldo < 0 ? 'bg-negative' : 'bg-secondary'"
          >
            <q-card-section>
              <div class="text-caption text-blue-1">Saldo a Medir</div>
              <div class="text-h6 text-weight-bold">{{ formatMoeda(totaisBoletim.valor_saldo) }}</div>
              <div class="text-caption text-blue-1 q-mt-xs">
                {{ formatPercentual(totaisBoletim.pct_saldo) }} restante na planilha
              </div>
            </q-card-section>
          </q-card>
        </div>
      </div>

      <div v-else class="row q-col-gutter-md q-mb-lg">
        <div class="col-12 col-sm-6 col-md-3">
          <q-card class="card-rounded shadow-1 bg-primary text-white">
            <q-card-section>
              <div class="text-caption text-blue-2">Valor Desta Medição</div>
              <div class="text-h6 text-weight-bold">{{ formatMoeda(medicao.valor_total) }}</div>
              <div v-if="valorTotalObraReferencia > 0" class="text-caption text-blue-2 q-mt-xs">
                {{ formatPercentual(percentualDaObra) }} do previsto
              </div>
            </q-card-section>
          </q-card>
        </div>

        <div class="col-12 col-sm-6 col-md-3">
          <q-card class="card-rounded shadow-1 bg-secondary text-white">
            <q-card-section>
              <div class="text-caption text-blue-1">Índice Aplicado</div>
              <div class="text-h6 text-weight-bold">
                {{ ((Number(medicao.reajuste_percentual_aplicado) || 0) * 100).toFixed(2) }}%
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

      <!-- Alerta de Quantidade Acima do Contratado -->
      <q-banner
        v-if="totaisBoletim && totaisBoletim.itens_acima_contratado_count > 0"
        class="bg-red-1 text-negative card-rounded q-mb-md shadow-1"
        rounded
      >
        <template v-slot:avatar>
          <q-icon name="warning" color="negative" size="26px" />
        </template>
        <div class="text-weight-bold">
          Alerta de Auditoria: {{ totaisBoletim.itens_acima_contratado_count }} item(ns) com quantidade acumulada acima do contratado (destacados em vermelho).
        </div>
      </q-banner>

      <!-- Detalhamento de Reajuste Contratual (quando tipo_medicao === 'reajuste') -->
      <q-card v-if="medicao.tipo_medicao === 'reajuste'" class="card-rounded shadow-1 q-mb-lg">
        <q-card-section class="bg-amber-1 row items-center justify-between">
          <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
            <q-icon name="trending_up" color="warning" size="22px" />
            <span>Detalhamento da Nota de Reajuste Contratual (Planilha Separada)</span>
          </div>
          <q-badge color="warning" text-color="dark" class="text-weight-bold">Reajuste Contratual</q-badge>
        </q-card-section>
        <q-separator />
        <q-card-section>
          <div class="row q-col-gutter-md">
            <div class="col-12 col-sm-6 col-md-3">
              <div class="text-caption text-grey-7">Referência / Descrição</div>
              <div class="text-subtitle2 text-weight-bold text-primary">
                {{ medicao.descricao_referencia || (medicao.medicao_referencia_numero ? `Medição #${medicao.medicao_referencia_numero}` : 'Reajuste avulso') }}
              </div>
            </div>
            <div class="col-12 col-sm-6 col-md-3">
              <div class="text-caption text-grey-7">Valor Base da Medição</div>
              <div class="text-subtitle2 text-weight-bold">{{ formatMoeda(medicao.valor_base_referencia) }}</div>
            </div>
            <div class="col-12 col-sm-6 col-md-3">
              <div class="text-caption text-grey-7">Percentual de Reajuste</div>
              <div class="text-subtitle2 text-weight-bold">
                {{ ((Number(medicao.reajuste_percentual_aplicado) || 0) * 100).toFixed(2) }}%
              </div>
            </div>
            <div class="col-12 col-sm-6 col-md-3">
              <div class="text-caption text-grey-7">Valor da Nota de Reajuste</div>
              <div class="text-subtitle2 text-weight-bold text-accent">{{ formatMoeda(medicao.valor_total) }}</div>
            </div>
          </div>
        </q-card-section>
      </q-card>

      <!-- Planilha Completa do Boletim de Medição (Padrão TCU) -->
      <q-card v-else class="card-rounded shadow-1 q-mb-lg">
        <q-card-section class="row items-center justify-between q-col-gutter-sm">
          <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
            <q-icon name="table_chart" size="22px" />
            <span>Boletim de Medição — {{ medicao.orcamento_titulo || 'Orçamento Original' }}</span>
          </div>

          <div class="row items-center q-gutter-sm">
            <q-input
              v-model="filtroBusca"
              dense
              outlined
              clearable
              placeholder="Filtrar item ou descrição..."
              style="min-width: 220px;"
            >
              <template v-slot:prepend><q-icon name="search" size="18px" /></template>
            </q-input>
            <q-toggle
              v-model="apenasMedidos"
              color="primary"
              dense
              label="Apenas medidos neste boletim"
              class="text-caption text-weight-medium"
            />
            <q-badge color="amber-3" text-color="dark" class="text-weight-bold q-pa-xs">
              Amarelo: Medidos neste mês
            </q-badge>
          </div>
        </q-card-section>
        <q-separator />

        <q-card-section class="q-pa-none">
          <div v-if="loadingOrcamento" class="text-center q-py-xl">
            <q-spinner-dots size="48px" color="primary" />
          </div>

          <div v-else class="q-pa-sm overflow-auto">
            <table class="tabela-boletim full-width">
              <thead>
                <tr>
                  <th rowspan="2" class="th-base" style="min-width: 58px;">Item</th>
                  <th rowspan="2" class="th-base text-center" style="min-width: 78px;">Código</th>
                  <th rowspan="2" class="th-base text-center" style="min-width: 66px;">Banco</th>
                  <th rowspan="2" class="th-base" style="min-width: 260px;">Descrição do Serviço</th>
                  <th rowspan="2" class="th-base text-center" style="min-width: 48px;">Und.</th>
                  <th rowspan="2" class="th-base text-right" style="min-width: 78px;">Quant.</th>
                  <th rowspan="2" class="th-base text-right" style="min-width: 102px;">V. Unit. c/ BDI</th>
                  <th rowspan="2" class="th-base text-right" style="min-width: 112px;">Valor Total (R$)</th>
                  <th colspan="3" class="th-ant text-center sep-bloco">Acumulado Anterior</th>
                  <th colspan="3" class="th-atu text-center sep-bloco">Medição Atual (#{{ String(medicao.numero).padStart(2, '0') }})</th>
                  <th colspan="3" class="th-acu text-center sep-bloco">Acumulado Total</th>
                  <th colspan="3" class="th-sal text-center sep-bloco">Saldo a Medir</th>
                </tr>
                <tr>
                  <th class="th-ant text-right sep-bloco" style="min-width: 74px;">Quant.</th>
                  <th class="th-ant text-right" style="min-width: 68px;">%</th>
                  <th class="th-ant text-right" style="min-width: 105px;">Valor (R$)</th>

                  <th class="th-atu text-right sep-bloco" style="min-width: 74px;">Quant.</th>
                  <th class="th-atu text-right" style="min-width: 68px;">%</th>
                  <th class="th-atu text-right" style="min-width: 105px;">Valor (R$)</th>

                  <th class="th-acu text-right sep-bloco" style="min-width: 74px;">Quant.</th>
                  <th class="th-acu text-right" style="min-width: 68px;">%</th>
                  <th class="th-acu text-right" style="min-width: 105px;">Valor (R$)</th>

                  <th class="th-sal text-right sep-bloco" style="min-width: 74px;">Quant.</th>
                  <th class="th-sal text-right" style="min-width: 68px;">%</th>
                  <th class="th-sal text-right" style="min-width: 105px;">Valor (R$)</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="item in linhasFiltradas"
                  :key="item.id"
                  :class="{
                    'linha-grupo-n1 text-weight-bold': item.eh_item_pai && item.nivel === 0,
                    'linha-grupo-sub text-weight-bold': item.eh_item_pai && item.nivel > 0,
                    'linha-acima': !item.eh_item_pai && item.acima_contratado,
                    'linha-medida': !item.eh_item_pai && item.foi_medido && !item.acima_contratado
                  }"
                >
                  <td class="text-weight-bold nowrap" :style="{ paddingLeft: getPaddingPorNivel(item.codigo) }">
                    {{ item.codigo }}
                  </td>
                  <td class="text-center text-caption">{{ item.eh_item_pai ? '' : item.codigo_composicao }}</td>
                  <td class="text-center text-caption">{{ item.eh_item_pai ? '' : item.banco }}</td>
                  <td :style="{ paddingLeft: getPaddingPorNivel(item.codigo) }">
                    {{ item.descricao }}
                    <q-badge v-if="!item.eh_item_pai && item.acima_contratado" color="negative" dense class="q-ml-xs">
                      Acima do contratado
                    </q-badge>
                  </td>
                  <td class="text-center">{{ item.eh_item_pai ? '' : item.unidade }}</td>
                  <td class="text-right nowrap">{{ item.eh_item_pai ? '' : formatQtdLimpa(item.quantidade_contratada) }}</td>
                  <td class="text-right nowrap">{{ item.eh_item_pai ? '' : formatMoeda(item.valor_unitario) }}</td>
                  <td class="text-right text-weight-bold nowrap">{{ formatMoeda(item.valor_total_contratado) }}</td>

                  <!-- Acumulado Anterior -->
                  <td class="text-right nowrap sep-bloco">{{ item.eh_item_pai ? '' : formatQtdLimpa(item.qtd_anterior) }}</td>
                  <td class="text-right nowrap">{{ formatPercentual(item.pct_anterior) }}</td>
                  <td class="text-right nowrap">{{ formatMoeda(item.valor_anterior) }}</td>

                  <!-- Medição Atual -->
                  <td
                    class="text-right nowrap sep-bloco"
                    :class="item.foi_medido ? 'text-primary text-weight-bold' : 'text-grey-6'"
                  >
                    {{ item.eh_item_pai ? '' : formatQtdLimpa(item.qtd_atual) }}
                  </td>
                  <td
                    class="text-right nowrap"
                    :class="item.foi_medido ? 'text-primary text-weight-bold' : 'text-grey-6'"
                  >
                    {{ formatPercentual(item.pct_atual) }}
                  </td>
                  <td
                    class="text-right nowrap"
                    :class="item.foi_medido ? 'text-primary text-weight-bold' : 'text-grey-6'"
                  >
                    {{ formatMoeda(item.valor_atual) }}
                  </td>

                  <!-- Acumulado Total -->
                  <td class="text-right nowrap sep-bloco">{{ item.eh_item_pai ? '' : formatQtdLimpa(item.qtd_acumulada) }}</td>
                  <td class="text-right nowrap">{{ formatPercentual(item.pct_acumulado) }}</td>
                  <td class="text-right text-weight-bold nowrap">{{ formatMoeda(item.valor_acumulado) }}</td>

                  <!-- Saldo a Medir -->
                  <td
                    class="text-right nowrap sep-bloco"
                    :class="item.acima_contratado ? 'text-negative text-weight-bold' : ''"
                  >
                    {{ item.eh_item_pai ? '' : formatQtdLimpa(item.qtd_saldo) }}
                  </td>
                  <td
                    class="text-right nowrap"
                    :class="item.acima_contratado ? 'text-negative text-weight-bold' : ''"
                  >
                    {{ formatPercentual(item.pct_saldo) }}
                  </td>
                  <td
                    class="text-right nowrap"
                    :class="item.acima_contratado ? 'text-negative text-weight-bold' : ''"
                  >
                    {{ formatMoeda(item.valor_saldo) }}
                  </td>
                </tr>
              </tbody>
              <tfoot v-if="totaisBoletim">
                <tr class="linha-total-geral text-weight-bold">
                  <td colspan="7" class="text-right">TOTAL GERAL DA OBRA:</td>
                  <td class="text-right nowrap">{{ formatMoeda(totaisBoletim.valor_total_contratado) }}</td>

                  <td class="sep-bloco"></td>
                  <td class="text-right nowrap">{{ formatPercentual(totaisBoletim.pct_anterior) }}</td>
                  <td class="text-right nowrap">{{ formatMoeda(totaisBoletim.valor_anterior) }}</td>

                  <td class="sep-bloco"></td>
                  <td class="text-right nowrap text-amber-3">{{ formatPercentual(totaisBoletim.pct_atual) }}</td>
                  <td class="text-right nowrap text-amber-3">{{ formatMoeda(totaisBoletim.valor_atual) }}</td>

                  <td class="sep-bloco"></td>
                  <td class="text-right nowrap">{{ formatPercentual(totaisBoletim.pct_acumulado) }}</td>
                  <td class="text-right nowrap">{{ formatMoeda(totaisBoletim.valor_acumulado) }}</td>

                  <td class="sep-bloco"></td>
                  <td class="text-right nowrap">{{ formatPercentual(totaisBoletim.pct_saldo) }}</td>
                  <td class="text-right nowrap">{{ formatMoeda(totaisBoletim.valor_saldo) }}</td>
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

      <!-- Modal para Registrar Parecer na Vistoria Pré-Medição Vinculada -->
      <q-dialog v-model="modalParecerAberto">
        <q-card style="min-width: 400px; max-width: 550px;" class="card-rounded">
          <q-card-section class="row items-center justify-between">
            <div class="text-subtitle1 text-weight-bold text-primary">Registrar Parecer de Vistoria Pré-Medição</div>
            <q-btn flat round dense icon="close" v-close-popup />
          </q-card-section>
          <q-separator />
          <q-card-section class="q-gutter-md">
            <div class="text-body2 text-grey-8">
              Registre seu parecer técnico referente à Vistoria #{{ medicao.vistoria_pre_medicao_data?.id }} vinculada a esta medição:
            </div>
            <q-input
              v-model="textoParecer"
              type="textarea"
              rows="4"
              outlined
              placeholder="Descreva seu parecer técnico..."
              autofocus
            />
          </q-card-section>
          <q-card-actions align="right" class="q-pa-md">
            <q-btn flat label="Cancelar" v-close-popup no-caps />
            <q-btn
              color="primary"
              label="Salvar Parecer"
              unelevated
              no-caps
              :loading="salvandoParecer"
              :disable="!textoParecer.trim()"
              @click="enviarParecerVinculada"
            />
          </q-card-actions>
        </q-card>
      </q-dialog>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useAuthStore } from 'src/stores/auth'
import apiService from 'src/services/api'
import { useQuasar } from 'quasar'

const props = defineProps({
  medicaoId: { type: [Number, String], required: true },
  obraId: { type: [Number, String], default: null },
  obra: { type: Object, default: null },
  vistoriasDisponiveis: { type: Array, default: () => [] },
  isMultiMode: { type: Boolean, default: false },
  showBackButton: { type: Boolean, default: false },
})

const emit = defineEmits(['updated', 'select-medicao', 'loaded', 'back'])

const $q = useQuasar()
const authStore = useAuthStore()

const medicao = ref(null)
const todasLinhasPlanilha = ref([])
const totaisBoletim = ref(null)
const vistoriaSelecionadaId = ref(null)
const vinculandoVistoria = ref(false)
const loadingInicial = ref(true)
const loadingOrcamento = ref(false)
const processando = ref(false)
const exportandoPdf = ref(false)

const filtroBusca = ref('')
const apenasMedidos = ref(false)

const modalRetornoAberto = ref(false)
const justificativaRetornoTexto = ref('')
const modalParecerAberto = ref(false)
const textoParecer = ref('')
const salvandoParecer = ref(false)

const targetObraId = computed(() => medicao.value?.obra || props.obraId)

const podeGerenciarMedicao = computed(() => {
  if (authStore.isProinfra) return true
  if (authStore.isEngenheiro) return !!props.obra?.is_vinculado
  return false
})

const podeAprovarRetornar = computed(() => podeGerenciarMedicao.value)

const outrosBoletinsCompartilhados = computed(() => {
  const lista = medicao.value?.vistoria_pre_medicao_data?.medicoes_vinculadas || []
  return lista.filter(mv => mv.id !== medicao.value?.id)
})

const podeRegistrarParecerVinculada = computed(() => {
  const vistoria = medicao.value?.vistoria_pre_medicao_data
  if (!vistoria || !medicao.value || medicao.value.status === 'aprovada') return false
  if (vistoria.medicoes_vinculadas?.some(mv => mv.status === 'aprovada')) return false
  if (authStore.isProinfra) return true
  if (!authStore.isEngenheiro || !props.obra?.is_vinculado) return false
  const meuSiape = authStore.user?.siape
  const meuEngId = authStore.user?.engenheiro_id
  const meuNome = authStore.user?.nome?.trim().toLowerCase()
  return !!vistoria.fiscais_pendentes?.some(f =>
    (meuSiape && f.siape === meuSiape) ||
    (meuEngId && f.id === meuEngId) ||
    (meuNome && f.nome?.trim().toLowerCase() === meuNome)
  )
})

const vistoriasDisponiveisOptions = computed(() => {
  return props.vistoriasDisponiveis.map(v => {
    const statusLabel = v.status === 'concluida' ? 'Concluída' : 'Aguardando Pareceres'
    const medsVinc = Array.isArray(v.medicoes_vinculadas) ? v.medicoes_vinculadas : []
    const vincInfo = medsVinc.length > 0
      ? ` [Vinculada: ${medsVinc.map(m => `#${m.numero} ${m.orcamento_titulo}`).join(', ')}]`
      : ''
    return {
      value: v.id,
      label: `#${v.id} — ${formatData(v.data_vistoria)} (${statusLabel}) — ${v.engenheiro_nome || 'Fiscal Responsável'}${vincInfo}`,
    }
  })
})

const linhasFiltradas = computed(() => {
  let linhas = todasLinhasPlanilha.value
  const termo = (filtroBusca.value || '').trim().toLowerCase()

  if (apenasMedidos.value) {
    linhas = linhas.filter(it => it.foi_medido)
  }

  if (!termo) return linhas

  const folhasMatch = linhas.filter(it =>
    !it.eh_item_pai && (
      String(it.codigo || '').toLowerCase().includes(termo) ||
      String(it.codigo_composicao || '').toLowerCase().includes(termo) ||
      String(it.descricao || '').toLowerCase().includes(termo)
    )
  )
  const codigosAncestrais = new Set()
  folhasMatch.forEach(f => {
    const partes = String(f.codigo || '').split('.')
    for (let i = 1; i < partes.length; i++) {
      codigosAncestrais.add(partes.slice(0, i).join('.'))
    }
  })
  return linhas.filter(it =>
    (it.eh_item_pai && (
      codigosAncestrais.has(String(it.codigo)) ||
      String(it.descricao || '').toLowerCase().includes(termo)
    )) ||
    (!it.eh_item_pai && folhasMatch.includes(it))
  )
})

const valorTotalObraReferencia = computed(() => {
  if (totaisBoletim.value?.valor_total_contratado > 0) {
    return Number(totaisBoletim.value.valor_total_contratado)
  }
  return Number(medicao.value?.valor_total_obra || props.obra?.valor_contrato || 0)
})

const percentualDaObra = computed(() => {
  if (medicao.value?.percentual_obra !== null && medicao.value?.percentual_obra !== undefined) {
    return Number(medicao.value.percentual_obra)
  }
  const refTotal = valorTotalObraReferencia.value
  if (refTotal <= 0) return 0
  return (Number(medicao.value?.valor_total || 0) / refTotal) * 100
})

async function carregarMedicao() {
  loadingInicial.value = !medicao.value
  try {
    const res = await apiService.getMedicao(props.medicaoId)
    const med = res.data
    medicao.value = med
    vistoriaSelecionadaId.value = null
    emit('loaded', med)
    await carregarBoletimCompleto(med)
  } catch {
    $q.notify({ type: 'negative', message: 'Erro ao carregar dados da medição.' })
  } finally {
    loadingInicial.value = false
  }
}

async function carregarBoletimCompleto(medicaoData) {
  if (medicaoData.tipo_medicao === 'reajuste') {
    todasLinhasPlanilha.value = []
    totaisBoletim.value = null
    loadingOrcamento.value = false
    return
  }
  loadingOrcamento.value = true
  try {
    const res = await apiService.getBoletimMedicao(medicaoData.id)
    todasLinhasPlanilha.value = Array.isArray(res.data?.itens) ? res.data.itens : []
    totaisBoletim.value = res.data?.totais || null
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
    const res = await apiService.getRelatorioMedicoes(targetObraId.value, {
      medicao_id: medicao.value.id,
      download: true,
    })
    const blob = new Blob([res.data], { type: 'application/pdf' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `medicao_${medicao.value.numero}_${medicao.value.obra_id_formatado?.replace('/', '_') || targetObraId.value}.pdf`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)

    $q.notify({ type: 'positive', message: `Boletim da Medição #${medicao.value.numero} exportado com sucesso!` })
  } catch {
    $q.notify({ type: 'negative', message: 'Erro ao exportar PDF da medição.' })
  } finally {
    exportandoPdf.value = false
  }
}

async function submeterMedicao() {
  processando.value = true
  try {
    const res = await apiService.submeterMedicao(medicao.value.id)
    $q.notify({ type: 'positive', message: res.data?.mensagem || 'Medição submetida com sucesso!' })
    await carregarMedicao()
    emit('updated', medicao.value)
  } catch (e) {
    const msg = e.response?.data?.erro || e.response?.data?.detail || 'Erro ao submeter medição.'
    $q.notify({ type: 'negative', message: msg })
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
      emit('updated', medicao.value)
    } catch (e) {
      const msg = e.response?.data?.erro || e.response?.data?.detail || 'Erro ao aprovar medição.'
      $q.notify({ type: 'negative', message: msg })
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
    emit('updated', medicao.value)
  } catch (e) {
    const msg = e.response?.data?.erro || e.response?.data?.detail || 'Erro ao retornar medição.'
    $q.notify({ type: 'negative', message: msg })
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
      emit('updated', medicao.value)
    } catch (e) {
      const msg = e.response?.data?.erro || e.response?.data?.detail || 'Erro ao reabrir medição.'
      $q.notify({ type: 'negative', message: msg })
    } finally {
      processando.value = false
    }
  })
}

async function vincularVistoriaSelecionada() {
  if (!vistoriaSelecionadaId.value) return
  vinculandoVistoria.value = true
  try {
    const res = await apiService.vincularVistoriaMedicao(medicao.value.id, vistoriaSelecionadaId.value)
    $q.notify({ type: 'positive', message: res.data?.mensagem || 'Vistoria Pré-Medição vinculada com sucesso!' })
    await carregarMedicao()
    emit('updated', medicao.value)
  } catch (e) {
    const msg = e.response?.data?.erro || e.response?.data?.detail || 'Erro ao vincular vistoria.'
    $q.notify({ type: 'negative', message: msg })
  } finally {
    vinculandoVistoria.value = false
  }
}

function confirmarDesvincularVistoria() {
  $q.dialog({
    title: 'Desvincular Vistoria Pré-Medição',
    message: 'Deseja remover o vínculo desta Vistoria Pré-Medição com a medição atual? (Os vínculos com outros boletins serão mantidos.)',
    cancel: { label: 'Cancelar', flat: true },
    ok: { label: 'Desvincular', color: 'negative' },
    persistent: true,
  }).onOk(async () => {
    vinculandoVistoria.value = true
    try {
      const res = await apiService.vincularVistoriaMedicao(medicao.value.id, null)
      $q.notify({ type: 'positive', message: res.data?.mensagem || 'Vínculo removido com sucesso!' })
      await carregarMedicao()
      emit('updated', medicao.value)
    } catch (e) {
      const msg = e.response?.data?.erro || e.response?.data?.detail || 'Erro ao desvincular vistoria.'
      $q.notify({ type: 'negative', message: msg })
    } finally {
      vinculandoVistoria.value = false
    }
  })
}

function abrirModalParecerVinculada() {
  textoParecer.value = ''
  modalParecerAberto.value = true
}

async function enviarParecerVinculada() {
  const vistoriaId = medicao.value?.vistoria_pre_medicao_data?.id
  if (!vistoriaId || !textoParecer.value.trim()) return
  salvandoParecer.value = true
  try {
    const res = await apiService.registrarParecerVistoria(vistoriaId, { descricao: textoParecer.value.trim() })
    $q.notify({ type: 'positive', message: res.data?.mensagem || 'Parecer técnico registrado com sucesso!' })
    modalParecerAberto.value = false
    await carregarMedicao()
    emit('updated', medicao.value)
  } catch (e) {
    const msg = e.response?.data?.erro || e.response?.data?.detail || 'Erro ao registrar parecer técnico.'
    $q.notify({ type: 'negative', message: msg })
  } finally {
    salvandoParecer.value = false
  }
}

function getRotaNovaVistoriaPreMedicao() {
  const base = authStore.isProinfra ? '/admin' : '/engenheiro'
  return `${base}/obras/${targetObraId.value}/vistorias/nova?tipo=pre_medicao&medicao_id=${medicao.value.id}`
}

function getRotaVistoria() {
  if (authStore.isProinfra) return `/admin/obras/${targetObraId.value}/vistorias`
  if (authStore.isEngenheiro) return `/engenheiro/obras/${targetObraId.value}/vistorias`
  return `/empresa/obras/${targetObraId.value}/vistorias`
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

function getPaddingPorNivel(codigo) {
  if (!codigo) return '8px'
  const dots = (String(codigo).match(/\./g) || []).length
  return `${8 + dots * 10}px`
}

function formatQtdLimpa(val) {
  const num = Number(val)
  if (!num || isNaN(num)) return '0'
  const fixed = Number(num.toFixed(4))
  return fixed.toLocaleString('pt-BR', { maximumFractionDigits: 4 })
}

function formatMoeda(val) {
  if (val === null || val === undefined) return 'R$ 0,00'
  return Number(val).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

function formatPercentual(val) {
  if (val === null || val === undefined || isNaN(Number(val))) return '0,00%'
  return `${Number(val).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}%`
}

function formatData(dataStr) {
  if (!dataStr) return ''
  const d = new Date(dataStr)
  return d.toLocaleDateString('pt-BR')
}

watch(() => props.medicaoId, (newId, oldId) => {
  if (newId && String(newId) !== String(oldId)) {
    medicao.value = null
    carregarMedicao()
  }
})

onMounted(() => {
  carregarMedicao()
})
</script>

<style scoped>
.medicao-multi-wrapper {
  border-top: 4px solid var(--q-primary);
  border-radius: 10px;
  padding: 18px 16px 12px;
  background-color: #ffffff;
  box-shadow: 0 2px 10px rgba(33, 55, 107, 0.08);
}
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
  position: sticky;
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
.linha-grupo-n1 td {
  background-color: #dbe7f5;
  color: var(--q-primary);
}
.linha-grupo-sub td {
  background-color: #edf2f7;
  color: var(--q-dark);
}
.linha-medida td {
  background-color: #fff9c4 !important;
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
