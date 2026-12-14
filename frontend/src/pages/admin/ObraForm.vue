<template>
  <q-page class="q-pa-md q-pa-lg">
    <div class="row items-center justify-between q-mb-lg">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round icon="arrow_back" color="primary" to="/admin/obras" />
        <div>
          <h1 class="text-h5 text-weight-bold text-primary q-ma-none">
            {{ isEdit ? 'Editar Obra' : 'Cadastrar Nova Obra' }}
          </h1>
          <div class="text-caption text-grey-7">
            {{ isEdit ? `Atualização dos dados da obra ${form.id_obra || ''}` : 'Preencha as informações contratuais e técnicas da obra' }}
          </div>
        </div>
      </div>
    </div>

    <q-form @submit="salvarObra">
      <div class="row q-col-gutter-lg">
        <!-- Coluna Esquerda: Dados Principais e Contrato -->
        <div class="col-12 col-md-7">
          <q-card class="card-rounded shadow-1 q-mb-lg">
            <q-card-section>
              <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
                <q-icon name="description" size="22px" />
                <span>Dados Contratuais e Descrição</span>
              </div>
            </q-card-section>
            <q-separator />
            <q-card-section>
              <div class="row q-col-gutter-md">
                <div class="col-12 col-sm-8">
                  <q-input
                    v-model="form.nome"
                    label="Nome / Título da Obra *"
                    outlined
                    dense
                    lazy-rules
                    :rules="[val => !!val || 'Informe o nome ou título da obra']"
                    placeholder="Ex: Reforma do Prédio 10 - CE"
                  />
                </div>
                <div class="col-12 col-sm-4">
                  <q-input
                    v-model="form.id_obra"
                    label="ID da Obra (opcional)"
                    outlined
                    dense
                    placeholder="Ex: 001/2026 (auto)"
                    hint="Deixe vazio para gerar automaticamente"
                  />
                </div>

                <div class="col-12 col-sm-6">
                  <q-input
                    v-model="form.numero_contrato"
                    label="Número do Contrato *"
                    outlined
                    dense
                    lazy-rules
                    :rules="[val => !!val || 'Informe o número do contrato']"
                    placeholder="Ex: 079/2025"
                  />
                </div>
                <div class="col-12 col-sm-6">
                  <q-input
                    v-model="form.numero_processo"
                    label="Número do Processo *"
                    outlined
                    dense
                    lazy-rules
                    :rules="[val => !!val || 'Informe o número do processo']"
                    placeholder="Ex: 23081.012345/2025-10"
                  />
                </div>

                <div class="col-12">
                  <q-input
                    v-model="form.objeto_contratado"
                    type="textarea"
                    rows="3"
                    label="Objeto Contratado *"
                    outlined
                    dense
                    lazy-rules
                    :rules="[val => !!val || 'Descreva o objeto contratado']"
                    placeholder="Descrição detalhada do objeto da licitação/contrato..."
                  />
                </div>

                <div class="col-12">
                  <q-input
                    v-model="form.endereco"
                    type="textarea"
                    rows="2"
                    label="Endereço / Localização da Obra *"
                    outlined
                    dense
                    lazy-rules
                    :rules="[val => !!val || 'Informe o endereço da obra']"
                    placeholder="Ex: Campus Camobi - Av. Roraima nº 1000, Prédio 10"
                  />
                </div>
              </div>
            </q-card-section>
          </q-card>

          <q-card class="card-rounded shadow-1">
            <q-card-section>
              <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
                <q-icon name="payments" size="22px" />
                <span>Valores, Quantidade e Prazos</span>
              </div>
            </q-card-section>
            <q-separator />
            <q-card-section>
              <div class="row q-col-gutter-md">
                <div class="col-12 col-sm-4">
                  <q-input
                    v-model="form.valor_contrato"
                    type="number"
                    step="0.01"
                    label="Valor do Contrato (R$) *"
                    outlined
                    dense
                    lazy-rules
                    :rules="[val => val !== '' && val !== null && Number(val) >= 0 || 'Informe um valor válido']"
                  >
                    <template v-slot:prepend><span class="text-caption text-grey-7">R$</span></template>
                  </q-input>
                </div>
                <div class="col-12 col-sm-4">
                  <q-input
                    v-model="form.quantidade"
                    type="number"
                    step="0.01"
                    label="Quantidade *"
                    outlined
                    dense
                    lazy-rules
                    :rules="[val => val !== '' && val !== null && Number(val) >= 0 || 'Informe a quantidade']"
                  />
                </div>
                <div class="col-12 col-sm-4">
                  <q-select
                    v-model="form.unidade"
                    :options="unidadeOptions"
                    label="Unidade *"
                    outlined
                    dense
                    use-input
                    new-value-mode="add-unique"
                    emit-value
                    map-options
                    lazy-rules
                    :rules="[val => !!val || 'Selecione ou informe a unidade']"
                    hint="Digite para criar nova ou selecione"
                  >
                    <template v-slot:append>
                      <q-btn flat round dense icon="add" size="sm" color="primary" @click.stop="promptNovaUnidade">
                        <q-tooltip>Adicionar nova unidade</q-tooltip>
                      </q-btn>
                    </template>
                  </q-select>
                </div>

                <div class="col-12 col-sm-4">
                  <q-input
                    v-model="form.data_inicio"
                    type="date"
                    label="Data de Início"
                    outlined
                    dense
                    stack-label
                  />
                </div>
                <div class="col-12 col-sm-4">
                  <q-input
                    v-model.number="form.prazo_dias"
                    type="number"
                    min="0"
                    step="1"
                    label="Prazo (dias)"
                    outlined
                    dense
                    suffix="dias"
                    placeholder="Ex: 180"
                    :rules="[
                      val => val === '' || val === null || val === undefined || (Number.isInteger(Number(val)) && Number(val) >= 0) || 'Informe um número inteiro ≥ 0'
                    ]"
                  />
                </div>
                <div class="col-12 col-sm-4">
                  <div class="computed-box q-px-sm q-py-xs rounded-borders">
                    <div class="text-caption text-primary text-weight-medium" style="line-height: 1.1;">
                      Previsão de Término
                    </div>
                    <div class="row items-center q-gutter-xs q-mt-xs">
                      <q-icon name="event" size="18px" color="primary" />
                      <span class="text-body2 text-weight-bold text-dark">
                        {{ previsaoTerminoOriginalBr || 'Automática' }}
                      </span>
                    </div>
                  </div>
                </div>

                <!-- Seção: Aditivo de Prazo -->
                <div class="col-12">
                  <div class="aditivo-section rounded-borders overflow-hidden">
                    <div class="aditivo-header row items-center justify-between q-px-md q-py-sm">
                      <div class="row items-center q-gutter-sm">
                        <q-icon name="more_time" size="20px" color="primary" />
                        <span class="text-subtitle2 text-weight-bold text-primary">Aditivo de Prazo</span>
                        <q-badge
                          v-if="form.aditivos_prazo.length > 0"
                          color="primary"
                          text-color="white"
                          class="q-px-sm"
                        >
                          +{{ totalDiasAditivos }} dia(s)
                        </q-badge>
                      </div>
                      <q-btn
                        flat
                        round
                        dense
                        icon="add"
                        color="primary"
                        @click="adicionarAditivoPrazo"
                      >
                        <q-tooltip>Adicionar aditivo de prazo</q-tooltip>
                      </q-btn>
                    </div>

                    <div class="q-pa-md bg-white">
                      <div
                        v-if="form.aditivos_prazo.length === 0"
                        class="text-caption text-grey-6 text-italic"
                      >
                        Nenhum aditivo de prazo registrado. Clique em <strong>(+)</strong> para adicionar.
                      </div>

                      <div v-else class="q-gutter-y-sm">
                        <div
                          v-for="(item, idx) in aditivosPrazoCalculados"
                          :key="item._uid"
                          class="row q-col-gutter-sm items-start aditivo-row"
                        >
                          <div class="col-auto flex items-center" style="min-height: 40px;">
                            <q-badge color="blue-1" text-color="primary" class="text-weight-bold q-px-sm q-py-xs">
                              #{{ idx + 1 }}
                            </q-badge>
                          </div>
                          <div class="col-12 col-sm-5">
                            <q-input
                              v-model.number="form.aditivos_prazo[idx].dias"
                              type="number"
                              min="1"
                              step="1"
                              label="Dias Adicionados *"
                              outlined
                              dense
                              suffix="dias"
                              lazy-rules
                              :rules="[
                                val => (val !== '' && val !== null && val !== undefined && Number.isInteger(Number(val)) && Number(val) > 0) || 'Informe dias (> 0)'
                              ]"
                            />
                          </div>
                          <div class="col-10 col-sm">
                            <div class="computed-box q-px-sm q-py-xs rounded-borders">
                              <div class="text-caption text-primary text-weight-medium" style="line-height: 1.1;">
                                Nova Previsão de Término
                              </div>
                              <div class="row items-center q-gutter-xs q-mt-xs">
                                <q-icon name="event_available" size="18px" color="primary" />
                                <span class="text-body2 text-weight-bold text-dark">
                                  {{ item.novaPrevisaoBr || `+${item.diasAcumulados} dia(s)` }}
                                </span>
                              </div>
                            </div>
                          </div>
                          <div class="col-auto flex items-center" style="min-height: 40px;">
                            <q-btn
                              flat
                              round
                              dense
                              icon="delete_outline"
                              color="negative"
                              @click="removerAditivoPrazo(idx)"
                            >
                              <q-tooltip>Remover aditivo de prazo</q-tooltip>
                            </q-btn>
                          </div>
                        </div>

                        <q-separator class="q-my-sm" />
                        <div class="row items-center justify-between text-caption text-grey-8">
                          <span>
                            Prazo total atualizado:
                            <strong class="text-primary">{{ prazoTotalDias !== null ? `${prazoTotalDias} dias` : `+${totalDiasAditivos} dias` }}</strong>
                          </span>
                          <span v-if="previsaoTerminoAtualizadaBr">
                            Previsão de término atualizada:
                            <strong class="text-primary">{{ previsaoTerminoAtualizadaBr }}</strong>
                          </span>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>

                <!-- Seção: Aditivo de Valor -->
                <div class="col-12">
                  <div class="aditivo-section rounded-borders overflow-hidden">
                    <div class="aditivo-header row items-center justify-between q-px-md q-py-sm">
                      <div class="row items-center q-gutter-sm">
                        <q-icon name="add_card" size="20px" color="primary" />
                        <span class="text-subtitle2 text-weight-bold text-primary">Aditivo de Valor</span>
                        <q-badge
                          v-if="form.aditivos_valor.length > 0"
                          color="primary"
                          text-color="white"
                          class="q-px-sm"
                        >
                          {{ totalValorAditivos >= 0 ? '+' : '' }}{{ formatMoeda(totalValorAditivos) }}
                        </q-badge>
                        <q-badge
                          v-if="form.aditivos_valor.length > 0 && toCents(form.valor_contrato) > 0"
                          outline
                          color="primary"
                          class="q-px-sm text-weight-bold"
                        >
                          {{ formatPercentual(percentualTotalAditivosValor) }}
                        </q-badge>
                      </div>
                      <q-btn
                        flat
                        round
                        dense
                        icon="add"
                        color="primary"
                        @click="adicionarAditivoValor"
                      >
                        <q-tooltip>Adicionar aditivo de valor</q-tooltip>
                      </q-btn>
                    </div>

                    <div class="q-pa-md bg-white">
                      <div
                        v-if="form.aditivos_valor.length === 0"
                        class="text-caption text-grey-6 text-italic"
                      >
                        Nenhum aditivo de valor registrado. Clique em <strong>(+)</strong> para adicionar.
                      </div>

                      <div v-else class="q-gutter-y-sm">
                        <div
                          v-for="(item, idx) in aditivosValorCalculados"
                          :key="item._uid"
                          class="row q-col-gutter-sm items-start aditivo-row"
                        >
                          <div class="col-auto flex items-center" style="min-height: 40px;">
                            <q-badge color="blue-1" text-color="primary" class="text-weight-bold q-px-sm q-py-xs">
                              #{{ idx + 1 }}
                            </q-badge>
                          </div>
                          <div class="col-12 col-sm-5">
                            <q-input
                              v-model="form.aditivos_valor[idx].valor"
                              type="number"
                              step="0.01"
                              label="Valor do Aditivo (R$) *"
                              outlined
                              dense
                              lazy-rules
                              :rules="[
                                val => (val !== '' && val !== null && val !== undefined && !Number.isNaN(Number(val)) && Number(val) !== 0) || 'Informe um valor ≠ 0'
                              ]"
                            >
                              <template v-slot:prepend><span class="text-caption text-grey-7">R$</span></template>
                            </q-input>
                          </div>
                          <div class="col-10 col-sm">
                            <div class="computed-box q-px-sm q-py-xs rounded-borders">
                              <div class="row items-center justify-between">
                                <div class="text-caption text-primary text-weight-medium" style="line-height: 1.1;">
                                  Valor Atualizado do Contrato (R$)
                                </div>
                                <div class="row items-center q-gutter-xs">
                                  <span
                                    v-if="toCents(form.valor_contrato) > 0"
                                    class="text-caption text-primary text-weight-bold"
                                    style="font-size: 11px; line-height: 1.1;"
                                  >
                                    {{ formatPercentual(item.percentualContrato) }}
                                  </span>
                                  <span
                                    v-if="temEventosFinanceirosMistos"
                                    class="text-caption text-grey-7"
                                    style="font-size: 11px; line-height: 1.1;"
                                  >
                                    • Seq. #{{ item.ordemCronologica }}
                                  </span>
                                </div>
                              </div>
                              <div class="row items-center q-gutter-xs q-mt-xs">
                                <span
                                  class="text-body2 text-weight-bold"
                                  :class="item.valorAtualizado < 0 ? 'text-negative' : 'text-dark'"
                                >
                                  {{ formatMoeda(item.valorAtualizado) }}
                                </span>
                              </div>
                            </div>
                          </div>
                          <div class="col-auto flex items-center" style="min-height: 40px;">
                            <q-btn
                              flat
                              round
                              dense
                              icon="delete_outline"
                              color="negative"
                              @click="removerAditivoValor(idx)"
                            >
                              <q-tooltip>Remover aditivo de valor</q-tooltip>
                            </q-btn>
                          </div>
                        </div>

                        <q-separator class="q-my-sm" />
                        <div class="row items-center justify-between text-caption text-grey-8">
                          <span>
                            Total em aditivos de valor:
                            <strong class="text-primary">{{ formatMoeda(totalValorAditivos) }}</strong>
                            <q-badge
                              v-if="toCents(form.valor_contrato) > 0"
                              color="blue-1"
                              text-color="primary"
                              class="q-ml-xs text-weight-bold"
                            >
                              {{ formatPercentual(percentualTotalAditivosValor) }} do contrato
                            </q-badge>
                          </span>
                          <span>
                            Valor atualizado do contrato:
                            <strong :class="valorContratoAtualizado < 0 ? 'text-negative' : 'text-primary'">
                              {{ formatMoeda(valorContratoAtualizado) }}
                            </strong>
                          </span>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>

                <!-- Seção: Reajustes Contratuais -->
                <div class="col-12">
                  <div class="aditivo-section rounded-borders overflow-hidden">
                    <div class="aditivo-header row items-center justify-between q-px-md q-py-sm">
                      <div class="row items-center q-gutter-sm">
                        <q-icon name="trending_up" size="20px" color="primary" />
                        <span class="text-subtitle2 text-weight-bold text-primary">Reajustes Contratuais</span>
                        <q-badge
                          v-if="form.reajustes_contratuais.length > 0"
                          color="primary"
                          text-color="white"
                          class="q-px-sm"
                        >
                          {{ totalReajustesContratuais >= 0 ? '+' : '' }}{{ formatMoeda(totalReajustesContratuais) }}
                        </q-badge>
                        <q-badge
                          v-if="form.reajustes_contratuais.length > 0 && toCents(form.valor_contrato) > 0"
                          outline
                          color="primary"
                          class="q-px-sm text-weight-bold"
                        >
                          {{ formatPercentual(percentualTotalReajustesContratuais) }}
                        </q-badge>
                      </div>
                      <q-btn
                        flat
                        round
                        dense
                        icon="add"
                        color="primary"
                        @click="adicionarReajusteContratual"
                      >
                        <q-tooltip>Adicionar reajuste contratual</q-tooltip>
                      </q-btn>
                    </div>

                    <div class="q-pa-md bg-white">
                      <div
                        v-if="form.reajustes_contratuais.length === 0"
                        class="text-caption text-grey-6 text-italic"
                      >
                        Nenhum reajuste contratual registrado. Clique em <strong>(+)</strong> para adicionar.
                      </div>

                      <div v-else class="q-gutter-y-sm">
                        <div
                          v-for="(item, idx) in reajustesContratuaisCalculados"
                          :key="item._uid"
                          class="row q-col-gutter-sm items-start aditivo-row"
                        >
                          <div class="col-auto flex items-center" style="min-height: 40px;">
                            <q-badge color="blue-1" text-color="primary" class="text-weight-bold q-px-sm q-py-xs">
                              #{{ idx + 1 }}
                            </q-badge>
                          </div>
                          <div class="col-12 col-sm-5">
                            <q-input
                              v-model="form.reajustes_contratuais[idx].valor"
                              type="number"
                              step="0.01"
                              label="Valor do Reajuste (R$) *"
                              outlined
                              dense
                              lazy-rules
                              :rules="[
                                val => (val !== '' && val !== null && val !== undefined && !Number.isNaN(Number(val)) && Number(val) !== 0) || 'Informe um valor ≠ 0'
                              ]"
                            >
                              <template v-slot:prepend><span class="text-caption text-grey-7">R$</span></template>
                            </q-input>
                          </div>
                          <div class="col-10 col-sm">
                            <div class="computed-box q-px-sm q-py-xs rounded-borders">
                              <div class="row items-center justify-between">
                                <div class="text-caption text-primary text-weight-medium" style="line-height: 1.1;">
                                  Valor Atualizado do Contrato (R$)
                                </div>
                                <div class="row items-center q-gutter-xs">
                                  <span
                                    v-if="toCents(form.valor_contrato) > 0"
                                    class="text-caption text-primary text-weight-bold"
                                    style="font-size: 11px; line-height: 1.1;"
                                  >
                                    {{ formatPercentual(item.percentualContrato) }}
                                  </span>
                                  <span
                                    v-if="temEventosFinanceirosMistos"
                                    class="text-caption text-grey-7"
                                    style="font-size: 11px; line-height: 1.1;"
                                  >
                                    • Seq. #{{ item.ordemCronologica }}
                                  </span>
                                </div>
                              </div>
                              <div class="row items-center q-gutter-xs q-mt-xs">
                                <span
                                  class="text-body2 text-weight-bold"
                                  :class="item.valorAtualizado < 0 ? 'text-negative' : 'text-dark'"
                                >
                                  {{ formatMoeda(item.valorAtualizado) }}
                                </span>
                              </div>
                            </div>
                          </div>
                          <div class="col-auto flex items-center" style="min-height: 40px;">
                            <q-btn
                              flat
                              round
                              dense
                              icon="delete_outline"
                              color="negative"
                              @click="removerReajusteContratual(idx)"
                            >
                              <q-tooltip>Remover reajuste contratual</q-tooltip>
                            </q-btn>
                          </div>
                        </div>

                        <q-separator class="q-my-sm" />
                        <div class="row items-center justify-between text-caption text-grey-8">
                          <span>
                            Total em reajustes contratuais:
                            <strong class="text-primary">{{ formatMoeda(totalReajustesContratuais) }}</strong>
                            <q-badge
                              v-if="toCents(form.valor_contrato) > 0"
                              color="blue-1"
                              text-color="primary"
                              class="q-ml-xs text-weight-bold"
                            >
                              {{ formatPercentual(percentualTotalReajustesContratuais) }} do contrato
                            </q-badge>
                          </span>
                          <span>
                            Valor atualizado do contrato:
                            <strong :class="valorContratoAtualizado < 0 ? 'text-negative' : 'text-primary'">
                              {{ formatMoeda(valorContratoAtualizado) }}
                            </strong>
                          </span>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>

                <!-- Resumo Consolidado (Contrato Original + Aditivos de Valor + Reajustes Contratuais) -->
                <div
                  v-if="form.aditivos_valor.length > 0 || form.reajustes_contratuais.length > 0"
                  class="col-12"
                >
                  <div class="computed-box q-pa-md rounded-borders">
                    <div class="row items-center justify-between q-col-gutter-sm">
                      <div class="col-12 col-sm-auto">
                        <div class="text-caption text-grey-7">Contrato Original</div>
                        <div class="text-body2 text-weight-bold text-dark">{{ formatMoeda(form.valor_contrato || 0) }}</div>
                      </div>
                      <div class="col-6 col-sm-auto">
                        <div class="text-caption text-grey-7">Aditivos de Valor</div>
                        <div class="text-body2 text-weight-bold text-primary">
                          {{ totalValorAditivos >= 0 ? '+' : '' }}{{ formatMoeda(totalValorAditivos) }}
                          <span v-if="toCents(form.valor_contrato) > 0" class="text-caption text-grey-7 text-weight-medium">
                            ({{ formatPercentual(percentualTotalAditivosValor) }})
                          </span>
                        </div>
                      </div>
                      <div class="col-6 col-sm-auto">
                        <div class="text-caption text-grey-7">Reajustes Contratuais</div>
                        <div class="text-body2 text-weight-bold text-secondary">
                          {{ totalReajustesContratuais >= 0 ? '+' : '' }}{{ formatMoeda(totalReajustesContratuais) }}
                          <span v-if="toCents(form.valor_contrato) > 0" class="text-caption text-grey-7 text-weight-medium">
                            ({{ formatPercentual(percentualTotalReajustesContratuais) }})
                          </span>
                        </div>
                      </div>
                      <div class="col-12 col-sm-auto text-sm-right">
                        <div class="text-caption text-primary text-weight-medium">Valor Real Atualizado do Contrato</div>
                        <div
                          class="text-subtitle1 text-weight-bold"
                          :class="valorContratoAtualizado < 0 ? 'text-negative' : 'text-primary'"
                        >
                          {{ formatMoeda(valorContratoAtualizado) }}
                        </div>
                      </div>
                    </div>
                  </div>
                </div>

                <div class="col-12 col-sm-6">
                  <q-input
                    v-model.number="form.numero_aditivos"
                    type="number"
                    min="0"
                    label="Planilhas de Aditivo (Orçamento)"
                    outlined
                    dense
                    hint="Quantidade de planilhas de aditivo vinculadas ao orçamento"
                  />
                </div>
                <div class="col-12 col-sm-6">
                  <q-input
                    v-model.number="form.limiar_alerta_dias"
                    type="number"
                    min="1"
                    label="Limiar Alerta Sem Diário (dias)"
                    outlined
                    dense
                    hint="Dispara alerta após N dias sem publicação"
                  />
                </div>
              </div>
            </q-card-section>
          </q-card>
        </div>

        <!-- Coluna Direita: Vínculos e Status -->
        <div class="col-12 col-md-5">
          <q-card class="card-rounded shadow-1 q-mb-lg">
            <q-card-section>
              <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
                <q-icon name="toggle_on" size="22px" />
                <span>Status da Obra</span>
              </div>
            </q-card-section>
            <q-separator />
            <q-card-section>
              <q-select
                v-model="form.status"
                :options="statusOptions"
                label="Status da Obra *"
                outlined
                dense
                emit-value
                map-options
              />
            </q-card-section>
          </q-card>

          <q-card class="card-rounded shadow-1 q-mb-lg">
            <q-card-section>
              <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
                <q-icon name="business" size="22px" />
                <span>Empresa Contratada *</span>
              </div>
              <div class="text-caption text-grey-6">Empresa executora responsável pela obra</div>
            </q-card-section>
            <q-separator />
            <q-card-section class="q-gutter-y-md">
              <q-select
                v-model="form.empresa"
                :options="empresasOptions"
                label="Selecione a Empresa *"
                outlined
                dense
                emit-value
                map-options
                lazy-rules
                :rules="[val => !!val || 'Selecione a empresa executora']"
                :loading="loadingEmpresas"
              >
                <template v-slot:no-option>
                  <q-item>
                    <q-item-section class="text-grey">Nenhuma empresa cadastrada</q-item-section>
                  </q-item>
                </template>
              </q-select>

              <q-input
                v-model="form.preposto_nome"
                label="Nome do Preposto da Empresa"
                outlined
                dense
                placeholder="Nome do preposto / representante na obra"
              >
                <template v-slot:prepend><q-icon name="person_outline" /></template>
              </q-input>

              <q-input
                v-model="form.preposto_telefone"
                label="Telefone de Contato do Preposto"
                outlined
                dense
                placeholder="Ex: (55) 99999-9999"
              >
                <template v-slot:prepend><q-icon name="phone" /></template>
              </q-input>
            </q-card-section>
          </q-card>

          <!-- Card Gestor do Contrato -->
          <q-card class="card-rounded shadow-1 q-mb-lg">
            <q-card-section>
              <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
                <q-icon name="manage_accounts" size="22px" />
                <span>Gestor do Contrato</span>
              </div>
              <div class="text-caption text-grey-6">Profissional responsável pela gestão do contrato</div>
            </q-card-section>
            <q-separator />
            <q-card-section>
              <q-select
                v-model="form.gestor_contrato"
                :options="engenheirosOptions"
                label="Selecione o Gestor do Contrato"
                outlined
                dense
                clearable
                emit-value
                map-options
                popup-content-style="max-height: 280px;"
                :loading="loadingEngenheiros"
              >
                <template v-slot:no-option>
                  <q-item>
                    <q-item-section class="text-grey">Nenhum profissional cadastrado</q-item-section>
                  </q-item>
                </template>
              </q-select>
            </q-card-section>
          </q-card>

          <!-- Card Fiscais Vinculados -->
          <q-card class="card-rounded shadow-1">
            <q-card-section>
              <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
                <q-icon name="engineering" size="22px" />
                <span>Fiscais</span>
              </div>
              <div class="text-caption text-grey-6">Profissionais fiscais vinculados à fiscalização</div>
            </q-card-section>
            <q-separator />
            <q-card-section>
              <q-select
                v-model="form.engenheiros"
                :options="engenheirosOptions"
                label="Selecione os Fiscais"
                outlined
                dense
                multiple
                use-chips
                emit-value
                map-options
                popup-content-style="max-height: 280px;"
                :loading="loadingEngenheiros"
              >
                <template v-slot:no-option>
                  <q-item>
                    <q-item-section class="text-grey">Nenhum fiscal cadastrado</q-item-section>
                  </q-item>
                </template>
              </q-select>
            </q-card-section>
          </q-card>
        </div>
      </div>

      <!-- Botões de Ação -->
      <div class="row justify-end q-gutter-md q-mt-lg">
        <q-btn flat label="Cancelar" to="/admin/obras" no-caps />
        <q-btn
          type="submit"
          color="primary"
          icon="save"
          :label="isEdit ? 'Salvar Alterações' : 'Cadastrar Obra'"
          unelevated
          no-caps
          :loading="saving"
        />
      </div>
    </q-form>
  </q-page>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import apiService from 'src/services/api'
import { useQuasar } from 'quasar'
import { toTitleCase } from 'src/utils/formatters'

const $q = useQuasar()
const route = useRoute()
const router = useRouter()

const isEdit = computed(() => !!route.params.id)
const saving = ref(false)
const loadingEmpresas = ref(false)
const loadingEngenheiros = ref(false)

const empresasOptions = ref([])
const engenheirosOptions = ref([])

const statusOptions = [
  { label: 'Ativa', value: 'ativa' },
  { label: 'Paralisada', value: 'paralisada' },
  { label: 'Concluída', value: 'concluida' },
  { label: 'Cancelada', value: 'cancelada' },
]

const unidadeOptions = ref([
  'm²',
  'un',
  'hrs',
  'm³',
  'km',
  'vb',
  'cj',
  'kg',
])

function promptNovaUnidade() {
  $q.dialog({
    title: 'Nova Unidade de Medida',
    message: 'Informe a sigla da unidade (ex: sc, ton, mes):',
    prompt: {
      model: '',
      type: 'text',
      isValid: val => !!val && val.trim().length > 0,
    },
    cancel: true,
    persistent: true,
  }).onOk(val => {
    const limpo = val.trim()
    if (limpo && !unidadeOptions.value.includes(limpo)) {
      unidadeOptions.value.push(limpo)
    }
    form.unidade = limpo
  })
}

const form = reactive({
  nome: '',
  id_obra: '',
  numero_contrato: '',
  numero_processo: '',
  objeto_contratado: '',
  endereco: '',
  quantidade: '',
  unidade: 'm²',
  valor_contrato: '',
  data_inicio: '',
  prazo_dias: '',
  previsao_termino: '',
  aditivos_prazo: [],
  aditivos_valor: [],
  reajustes_contratuais: [],
  numero_aditivos: 0,
  limiar_alerta_dias: 5,
  status: 'ativa',
  empresa: null,
  preposto_nome: '',
  preposto_telefone: '',
  gestor_contrato: null,
  engenheiros: [],
})

let _uidSeq = 1
function nextUid() {
  _uidSeq += 1
  return `ad_${_uidSeq}`
}

function addDaysIso(isoDate, days) {
  if (!isoDate || typeof isoDate !== 'string') return ''
  const parts = isoDate.split('-').map(Number)
  if (parts.length !== 3 || parts.some(Number.isNaN)) return ''
  const dt = new Date(Date.UTC(parts[0], parts[1] - 1, parts[2]))
  dt.setUTCDate(dt.getUTCDate() + Number(days || 0))
  const y = dt.getUTCFullYear()
  const m = String(dt.getUTCMonth() + 1).padStart(2, '0')
  const d = String(dt.getUTCDate()).padStart(2, '0')
  return `${y}-${m}-${d}`
}

function formatDataBr(isoDate) {
  if (!isoDate || typeof isoDate !== 'string') return ''
  const parts = isoDate.split('-')
  if (parts.length !== 3) return isoDate
  return `${parts[2]}/${parts[1]}/${parts[0]}`
}

function formatMoeda(val) {
  const num = Number(val)
  if (Number.isNaN(num)) return 'R$ 0,00'
  return num.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

function formatPercentual(val) {
  const num = Number(val)
  if (Number.isNaN(num)) return '0,00%'
  return `${num.toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}%`
}

function calcularPercentualContrato(valorCents) {
  const baseCents = toCents(form.valor_contrato)
  if (baseCents <= 0) return 0
  return (valorCents / baseCents) * 100
}

function toCents(val) {
  if (val === '' || val === null || val === undefined) return 0
  const num = Number(val)
  if (Number.isNaN(num)) return 0
  return Math.round(num * 100)
}

const prazoDiasValido = computed(() => {
  if (form.prazo_dias === '' || form.prazo_dias === null || form.prazo_dias === undefined) return null
  const num = Number(form.prazo_dias)
  if (Number.isNaN(num) || num < 0) return null
  return Math.trunc(num)
})

const previsaoTerminoOriginalIso = computed(() => {
  if (form.data_inicio && prazoDiasValido.value !== null) {
    return addDaysIso(form.data_inicio, prazoDiasValido.value)
  }
  return ''
})

const previsaoTerminoOriginalBr = computed(() => formatDataBr(previsaoTerminoOriginalIso.value))

const totalDiasAditivos = computed(() => {
  return form.aditivos_prazo.reduce((acc, item) => {
    const d = Number(item.dias)
    return acc + (!Number.isNaN(d) && d > 0 ? Math.trunc(d) : 0)
  }, 0)
})

const prazoTotalDias = computed(() => {
  if (prazoDiasValido.value !== null) {
    return prazoDiasValido.value + totalDiasAditivos.value
  }
  return null
})

const aditivosPrazoCalculados = computed(() => {
  let diasAcum = 0
  const baseIso = previsaoTerminoOriginalIso.value
  return form.aditivos_prazo.map(item => {
    const d = Number(item.dias)
    const diasVal = !Number.isNaN(d) && d > 0 ? Math.trunc(d) : 0
    diasAcum += diasVal
    const novaIso = baseIso ? addDaysIso(baseIso, diasAcum) : ''
    return {
      ...item,
      diasAcumulados: diasAcum,
      novaPrevisaoIso: novaIso,
      novaPrevisaoBr: formatDataBr(novaIso),
    }
  })
})

const previsaoTerminoAtualizadaIso = computed(() => {
  if (!previsaoTerminoOriginalIso.value) return ''
  return addDaysIso(previsaoTerminoOriginalIso.value, totalDiasAditivos.value)
})

const previsaoTerminoAtualizadaBr = computed(() => formatDataBr(previsaoTerminoAtualizadaIso.value))

const temEventosFinanceirosMistos = computed(() => {
  return form.aditivos_valor.length > 0 && form.reajustes_contratuais.length > 0
})

function proximaSequenciaFinanceira() {
  let maxSeq = 0
  for (const item of form.aditivos_valor) {
    maxSeq = Math.max(maxSeq, Number(item.sequencia) || 0)
  }
  for (const item of form.reajustes_contratuais) {
    maxSeq = Math.max(maxSeq, Number(item.sequencia) || 0)
  }
  return maxSeq + 1
}

const mapaFinanceiroPorUid = computed(() => {
  const baseCents = toCents(form.valor_contrato)
  const eventos = [
    ...form.aditivos_valor.map((item, idx) => ({
      tipo: 'aditivo_valor',
      tipoOrd: 0,
      idx,
      _uid: item._uid,
      sequencia: Number(item.sequencia) || 0,
      cents: toCents(item.valor),
    })),
    ...form.reajustes_contratuais.map((item, idx) => ({
      tipo: 'reajuste_contratual',
      tipoOrd: 1,
      idx,
      _uid: item._uid,
      sequencia: Number(item.sequencia) || 0,
      cents: toCents(item.valor),
    })),
  ]

  eventos.sort((a, b) => {
    const aHas = a.sequencia > 0 ? 0 : 1
    const bHas = b.sequencia > 0 ? 0 : 1
    if (aHas !== bHas) return aHas - bHas
    if (a.sequencia !== b.sequencia) return a.sequencia - b.sequencia
    if (a.tipoOrd !== b.tipoOrd) return a.tipoOrd - b.tipoOrd
    return a.idx - b.idx
  })

  let acumCents = baseCents
  const mapa = {}
  eventos.forEach((ev, pos) => {
    acumCents += ev.cents
    mapa[ev._uid] = {
      valorAtualizado: acumCents / 100,
      ordemCronologica: pos + 1,
    }
  })
  return mapa
})

const aditivosValorCalculados = computed(() => {
  const mapa = mapaFinanceiroPorUid.value
  return form.aditivos_valor.map((item, idx) => {
    const info = mapa[item._uid] || { valorAtualizado: toCents(form.valor_contrato) / 100, ordemCronologica: idx + 1 }
    return {
      ...item,
      valorAtualizado: info.valorAtualizado,
      ordemCronologica: info.ordemCronologica,
      percentualContrato: calcularPercentualContrato(toCents(item.valor)),
    }
  })
})

const reajustesContratuaisCalculados = computed(() => {
  const mapa = mapaFinanceiroPorUid.value
  return form.reajustes_contratuais.map((item, idx) => {
    const info = mapa[item._uid] || { valorAtualizado: toCents(form.valor_contrato) / 100, ordemCronologica: idx + 1 }
    return {
      ...item,
      valorAtualizado: info.valorAtualizado,
      ordemCronologica: info.ordemCronologica,
      percentualContrato: calcularPercentualContrato(toCents(item.valor)),
    }
  })
})

const totalValorAditivos = computed(() => {
  const cents = form.aditivos_valor.reduce((acc, item) => acc + toCents(item.valor), 0)
  return cents / 100
})

const totalReajustesContratuais = computed(() => {
  const cents = form.reajustes_contratuais.reduce((acc, item) => acc + toCents(item.valor), 0)
  return cents / 100
})

const percentualTotalAditivosValor = computed(() => {
  const cents = form.aditivos_valor.reduce((acc, item) => acc + toCents(item.valor), 0)
  return calcularPercentualContrato(cents)
})

const percentualTotalReajustesContratuais = computed(() => {
  const cents = form.reajustes_contratuais.reduce((acc, item) => acc + toCents(item.valor), 0)
  return calcularPercentualContrato(cents)
})

const valorContratoAtualizado = computed(() => {
  return (
    toCents(form.valor_contrato)
    + toCents(totalValorAditivos.value)
    + toCents(totalReajustesContratuais.value)
  ) / 100
})

function adicionarAditivoPrazo() {
  form.aditivos_prazo.push({
    _uid: nextUid(),
    id: null,
    dias: '',
    descricao: '',
    data_aditivo: '',
  })
}

function removerAditivoPrazo(idx) {
  form.aditivos_prazo.splice(idx, 1)
}

function adicionarAditivoValor() {
  form.aditivos_valor.push({
    _uid: nextUid(),
    id: null,
    sequencia: proximaSequenciaFinanceira(),
    valor: '',
    descricao: '',
    data_aditivo: '',
  })
}

function removerAditivoValor(idx) {
  form.aditivos_valor.splice(idx, 1)
}

function adicionarReajusteContratual() {
  form.reajustes_contratuais.push({
    _uid: nextUid(),
    id: null,
    sequencia: proximaSequenciaFinanceira(),
    valor: '',
    descricao: '',
    data_reajuste: '',
  })
}

function removerReajusteContratual(idx) {
  form.reajustes_contratuais.splice(idx, 1)
}

async function carregarEmpresas() {
  loadingEmpresas.value = true
  try {
    const res = await apiService.getEmpresas()
    const lista = res.data.results || res.data
    empresasOptions.value = lista.map(emp => ({
      label: `${emp.razao_social || emp.nome} (${formatCnpj(emp.cnpj)})`,
      value: emp.id,
    }))
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar lista de empresas.' })
  } finally {
    loadingEmpresas.value = false
  }
}

async function carregarEngenheiros() {
  loadingEngenheiros.value = true
  try {
    const res = await apiService.getEngenheiros({ page_size: 500, todos: 'true' })
    const lista = res.data.results || res.data
    engenheirosOptions.value = lista.map(eng => {
      const nome = toTitleCase(eng.nome)
      const cargo = eng.cargo ? `(${eng.cargo}) ` : ''
      const siape = eng.siape ? `(${eng.siape})` : ''
      return {
        label: `${nome} ${cargo}${siape}`.trim(),
        value: eng.id,
      }
    })
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar lista de fiscais.' })
  } finally {
    loadingEngenheiros.value = false
  }
}

async function carregarDadosObra() {
  if (!isEdit.value) return
  try {
    const res = await apiService.getObra(route.params.id)
    const obra = res.data
    form.nome = obra.nome || ''
    form.id_obra = obra.id_obra || ''
    form.numero_contrato = obra.numero_contrato || ''
    form.numero_processo = obra.numero_processo || ''
    form.objeto_contratado = obra.objeto_contratado || ''
    form.endereco = obra.endereco || ''
    form.quantidade = obra.quantidade ?? obra.area_total ?? ''
    form.unidade = obra.unidade || 'm²'
    if (form.unidade && !unidadeOptions.value.includes(form.unidade)) {
      unidadeOptions.value.push(form.unidade)
    }
    form.valor_contrato = obra.valor_contrato || ''
    form.data_inicio = obra.data_inicio || ''
    form.prazo_dias = obra.prazo_dias !== null && obra.prazo_dias !== undefined ? obra.prazo_dias : ''
    form.previsao_termino = obra.previsao_termino || ''
    form.aditivos_prazo = (obra.aditivos_prazo || []).map(ad => ({
      _uid: nextUid(),
      id: ad.id || null,
      dias: ad.dias,
      descricao: ad.descricao || '',
      data_aditivo: ad.data_aditivo || '',
    }))
    form.aditivos_valor = (obra.aditivos_valor || []).map((ad, idx) => ({
      _uid: nextUid(),
      id: ad.id || null,
      sequencia: ad.sequencia || (idx + 1),
      valor: ad.valor,
      descricao: ad.descricao || '',
      data_aditivo: ad.data_aditivo || '',
    }))
    form.reajustes_contratuais = (obra.reajustes_contratuais || []).map((reaj, idx) => ({
      _uid: nextUid(),
      id: reaj.id || null,
      sequencia: reaj.sequencia || (form.aditivos_valor.length + idx + 1),
      valor: reaj.valor,
      descricao: reaj.descricao || '',
      data_reajuste: reaj.data_reajuste || '',
    }))
    form.numero_aditivos = obra.numero_aditivos || 0
    form.limiar_alerta_dias = obra.limiar_alerta_dias || 5
    form.status = obra.status || 'ativa'
    form.empresa = obra.empresa || obra.empresa_detalhes?.id || null
    form.preposto_nome = obra.preposto_nome || ''
    form.preposto_telefone = obra.preposto_telefone || ''
    form.gestor_contrato = obra.gestor_contrato || obra.gestor_contrato_detalhes?.id || null
    form.engenheiros = (obra.engenheiros || obra.engenheiros_detalhes || []).map(eng => typeof eng === 'object' ? eng.id : eng)
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar dados da obra para edição.' })
  }
}

function formatCnpj(cnpj) {
  if (!cnpj || cnpj.length !== 14) return cnpj || ''
  return cnpj.replace(/^(\d{2})(\d{3})(\d{3})(\d{4})(\d{2})$/, '$1.$2.$3/$4-$5')
}

async function salvarObra() {
  if (valorContratoAtualizado.value < 0) {
    $q.notify({
      type: 'negative',
      message: 'O valor atualizado do contrato (original + aditivos + reajustes) não pode ser negativo.',
    })
    return
  }

  saving.value = true
  try {
    const aditivosPrazoPayload = form.aditivos_prazo.map((item, idx) => {
      const obj = {
        ordem: idx + 1,
        dias: Number(item.dias),
        descricao: (item.descricao || '').trim(),
        data_aditivo: item.data_aditivo || null,
      }
      if (item.id) obj.id = item.id
      return obj
    })

    const aditivosValorPayload = form.aditivos_valor.map((item, idx) => {
      const obj = {
        ordem: idx + 1,
        sequencia: Number(item.sequencia) || (idx + 1),
        valor: Number(item.valor).toFixed(2),
        descricao: (item.descricao || '').trim(),
        data_aditivo: item.data_aditivo || null,
      }
      if (item.id) obj.id = item.id
      return obj
    })

    const reajustesContratuaisPayload = form.reajustes_contratuais.map((item, idx) => {
      const obj = {
        ordem: idx + 1,
        sequencia: Number(item.sequencia) || (aditivosValorPayload.length + idx + 1),
        valor: Number(item.valor).toFixed(2),
        descricao: (item.descricao || '').trim(),
        data_reajuste: item.data_reajuste || null,
      }
      if (item.id) obj.id = item.id
      return obj
    })

    const payload = {
      nome: form.nome,
      numero_contrato: form.numero_contrato,
      numero_processo: form.numero_processo,
      objeto_contratado: form.objeto_contratado,
      endereco: form.endereco,
      quantidade: form.quantidade,
      unidade: form.unidade,
      valor_contrato: form.valor_contrato,
      data_inicio: form.data_inicio || null,
      prazo_dias: prazoDiasValido.value,
      previsao_termino: previsaoTerminoAtualizadaIso.value || null,
      aditivos_prazo: aditivosPrazoPayload,
      aditivos_valor: aditivosValorPayload,
      reajustes_contratuais: reajustesContratuaisPayload,
      numero_aditivos: form.numero_aditivos,
      limiar_alerta_dias: form.limiar_alerta_dias,
      status: form.status,
      empresa: form.empresa,
      preposto_nome: (form.preposto_nome || '').trim(),
      preposto_telefone: (form.preposto_telefone || '').trim(),
      gestor_contrato: form.gestor_contrato || null,
      engenheiros: form.engenheiros,
    }

    if (form.id_obra) {
      payload.id_obra = form.id_obra
    }

    if (isEdit.value) {
      await apiService.updateObra(route.params.id, payload)
      $q.notify({ type: 'positive', message: 'Obra atualizada com sucesso!' })
    } else {
      await apiService.createObra(payload)
      $q.notify({ type: 'positive', message: 'Obra cadastrada com sucesso!' })
    }

    router.push('/admin/obras')
  } catch (error) {
    const errData = error.response?.data
    let msg = 'Erro ao salvar obra.'
    if (errData) {
      if (typeof errData === 'string') msg = errData
      else if (errData.detail) msg = errData.detail
      else if (errData.id_obra) msg = `ID da Obra: ${errData.id_obra[0]}`
      else if (errData.numero_contrato) msg = `Contrato: ${errData.numero_contrato[0]}`
      else if (errData.empresa) msg = `Empresa: ${errData.empresa[0]}`
      else if (errData.prazo_dias) msg = `Prazo: ${errData.prazo_dias[0]}`
      else if (errData.valor_contrato) msg = `Valor do Contrato: ${errData.valor_contrato[0]}`
      else if (errData.aditivos_prazo) {
        const first = Array.isArray(errData.aditivos_prazo) ? errData.aditivos_prazo[0] : errData.aditivos_prazo
        msg = typeof first === 'string' ? `Aditivo de Prazo: ${first}` : 'Verifique os valores informados em Aditivo de Prazo.'
      } else if (errData.aditivos_valor) {
        const first = Array.isArray(errData.aditivos_valor) ? errData.aditivos_valor[0] : errData.aditivos_valor
        msg = typeof first === 'string' ? `Aditivo de Valor: ${first}` : 'Verifique os valores informados em Aditivo de Valor.'
      } else if (errData.reajustes_contratuais) {
        const first = Array.isArray(errData.reajustes_contratuais) ? errData.reajustes_contratuais[0] : errData.reajustes_contratuais
        msg = typeof first === 'string' ? `Reajustes Contratuais: ${first}` : 'Verifique os valores informados em Reajustes Contratuais.'
      }
    }
    $q.notify({ type: 'negative', message: msg })
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  await Promise.all([carregarEmpresas(), carregarEngenheiros()])
  if (isEdit.value) {
    await carregarDadosObra()
  }
})
</script>

<style scoped>
.computed-box {
  background-color: color-mix(in srgb, var(--q-primary) 7%, white);
  border: 1px solid color-mix(in srgb, var(--q-primary) 22%, white);
  min-height: 40px;
}

.aditivo-section {
  border: 1px solid color-mix(in srgb, var(--q-primary) 20%, white);
}

.aditivo-header {
  background-color: color-mix(in srgb, var(--q-primary) 10%, white);
  border-bottom: 1px solid color-mix(in srgb, var(--q-primary) 16%, white);
}
</style>
