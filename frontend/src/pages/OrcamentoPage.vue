<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <!-- Header e Ações -->
    <div class="row items-center justify-between q-mb-lg q-col-gutter-sm">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round icon="arrow_back" color="primary" @click="$router.back()" />
        <div>
          <div class="row items-center q-gutter-sm">
            <h1 class="text-h5 text-weight-bold text-primary q-ma-none">
              Planilhas Orçamentárias, Aditivos e Reajuste
            </h1>
            <q-badge
              v-if="demonstrativo && Number(demonstrativo.reajuste_percentual) > 0"
              color="warning"
              text-color="dark"
              class="text-weight-bold"
            >
              Reajuste Contratual: {{ formatPercent(demonstrativo.reajuste_percentual) }} (em separado)
            </q-badge>
          </div>
          <div class="text-caption text-grey-7">
            {{ obra ? `[${obra.id_obra}] ${obra.nome || obra.objeto_contratado}` : 'Carregando obra...' }}
            <span v-if="obra && obra.numero_aditivos > 0" class="q-ml-sm text-primary text-weight-medium">
              • {{ obra.numero_aditivos }} aditivo(s) previsto(s)
            </span>
          </div>
        </div>
      </div>

      <!-- Botões Gerais -->
      <div class="row items-center q-gutter-sm">
        <q-btn
          color="secondary"
          icon="picture_as_pdf"
          label="PDF Reajuste"
          outline
          no-caps
          :loading="exportandoReajustePdf"
          @click="exportarPdfReajuste"
        />

        <template v-if="podeEditar">
          <q-btn
            color="primary"
            icon="tune"
            label="Parâmetros de Reajuste"
            outline
            no-caps
            @click="abrirModalReajuste"
          >
            <q-tooltip>Configurar percentual, data-base e saldo previsto do reajuste em separado</q-tooltip>
          </q-btn>

          <q-btn
            color="accent"
            icon="add_circle"
            label="Novo Aditivo"
            unelevated
            no-caps
            :loading="criandoAditivo"
            @click="adicionarAditivo"
          >
            <q-tooltip>Gerar nova planilha separada de Termo Aditivo</q-tooltip>
          </q-btn>

          <q-btn
            v-if="!orcamentoOriginal"
            color="primary"
            icon="upload_file"
            label="Importar Orçamento Original"
            unelevated
            no-caps
            @click="abrirModalImportar(null)"
          />
        </template>
      </div>
    </div>

    <ObraTabNav :obra-id="obraId" active-tab="orcamento" :obra-data="obra" />

    <!-- Resumo Geral (Original + Aditivos + Reajuste Previsto) -->
    <div class="row q-col-gutter-md q-mb-md" v-if="!loading">
      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 bg-primary text-white">
          <q-card-section>
            <div class="text-caption text-blue-2">Orçamento Original</div>
            <div class="text-h6 text-weight-bold">
              {{ formatMoeda(orcamentoOriginal ? orcamentoOriginal.valor_total_base : 0) }}
            </div>
            <div class="text-caption text-blue-2">
              {{ orcamentoOriginal ? `${orcamentoOriginal.total_itens || 0} itens` : 'Não importado' }}
            </div>
          </q-card-section>
        </q-card>
      </div>

      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 bg-secondary text-white">
          <q-card-section>
            <div class="text-caption text-blue-1">Aditivos ({{ aditivos.length }})</div>
            <div class="text-h6 text-weight-bold">{{ formatMoeda(totalAditivosValor) }}</div>
            <div class="text-caption text-blue-1">Planilhas em separado</div>
          </q-card-section>
        </q-card>
      </div>

      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 bg-grey-9 text-white">
          <q-card-section>
            <div class="text-caption text-grey-4">Reajuste (Planilha Separada)</div>
            <div class="text-subtitle1 text-weight-bold">
              {{ demonstrativo && Number(demonstrativo.reajuste_percentual) > 0 ? formatPercent(demonstrativo.reajuste_percentual) : '0,00%' }}
            </div>
            <div class="text-caption text-grey-4">
              Acumulado: {{ formatMoeda(demonstrativo?.total_reajustes_geral || 0) }}
            </div>
          </q-card-section>
        </q-card>
      </div>

      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 bg-accent text-white">
          <q-card-section>
            <div class="text-caption text-green-1">Total Contratual (Original + Aditivos)</div>
            <div class="text-h6 text-weight-bold">{{ formatMoeda(totalGeralContratual) }}</div>
            <div class="text-caption text-green-1">Sem incidência de reajuste nos preços base</div>
          </q-card-section>
        </q-card>
      </div>
    </div>

    <!-- Navegação Rápida e Busca -->
    <q-card class="card-rounded shadow-1 q-mb-md">
      <q-card-section class="q-py-xs">
        <q-tabs
          v-model="abaAtiva"
          dense
          align="left"
          active-color="primary"
          indicator-color="primary"
          mobile-arrows
          no-caps
        >
          <q-tab name="todas" icon="view_agenda" label="Todas as Planilhas" />
          <q-tab name="original" icon="description" label="Orçamento Original" />
          <q-tab
            v-for="ad in aditivos"
            :key="ad.id"
            :name="`planilha_${ad.id}`"
            icon="post_add"
            :label="ad.titulo_exibicao || `Aditivo ${String(ad.numero_aditivo).padStart(2, '0')}`"
          />
          <q-tab name="reajuste" icon="trending_up" label="Planilha de Reajuste" />
        </q-tabs>
      </q-card-section>
      <q-separator />
      <q-card-section class="q-py-sm">
        <div class="row q-col-gutter-md items-center justify-between">
          <div class="col-12 col-md-6">
            <q-input
              v-model="filtroTexto"
              dense
              outlined
              placeholder="Buscar item por código, descrição ou composição nas planilhas..."
              clearable
            >
              <template v-slot:prepend><q-icon name="search" /></template>
            </q-input>
          </div>
          <div class="col-12 col-md-6 text-right q-gutter-sm">
            <q-btn flat dense icon="refresh" label="Atualizar" color="primary" no-caps @click="carregarDados" :loading="loading" />
          </div>
        </div>
      </q-card-section>
    </q-card>

    <!-- Estado de Carregamento -->
    <div v-if="loading" class="text-center q-py-xl">
      <q-spinner-dots size="48px" color="primary" />
    </div>

    <!-- Planilhas Orçamentárias (Original + Cada Aditivo logo abaixo) -->
    <template v-else>
      <q-card
        v-for="planilha in planilhasExibidas"
        :key="planilha.id"
        class="card-rounded shadow-1 q-mb-lg"
      >
        <q-card-section class="row items-center justify-between bg-grey-1 q-py-sm">
          <div class="row items-center q-gutter-sm">
            <q-icon
              :name="planilha.tipo === 'aditivo' ? 'post_add' : 'request_quote'"
              :color="planilha.tipo === 'aditivo' ? 'secondary' : 'primary'"
              size="24px"
            />
            <div>
              <div class="row items-center q-gutter-sm">
                <span class="text-subtitle1 text-weight-bold text-primary">
                  {{ planilha.titulo_exibicao }}
                </span>
                <q-badge :color="planilha.tipo === 'aditivo' ? 'secondary' : 'primary'">
                  {{ planilha.tipo === 'aditivo' ? 'Termo Aditivo' : 'Original' }}
                </q-badge>
                <span class="text-subtitle2 text-weight-bold text-grey-8">
                  • {{ formatMoeda(planilha.valor_total_base) }}
                </span>
              </div>
              <div class="text-caption text-grey-7">
                {{ planilha.total_itens || 0 }} item(ns)
                <span v-if="planilha.importado_em && planilha.total_itens > 0">
                  • Importado em {{ formatDataHora(planilha.importado_em) }}
                </span>
              </div>
            </div>
          </div>

          <div class="row items-center q-gutter-xs">
            <q-btn
              v-if="planilha.total_itens > 0"
              color="secondary"
              icon="picture_as_pdf"
              label="PDF"
              dense
              unelevated
              no-caps
              class="q-px-sm"
              :loading="exportandoPdfId === planilha.id"
              @click="exportarPdfPlanilha(planilha)"
            />

            <template v-if="podeEditar">
              <q-btn
                color="primary"
                icon="upload_file"
                :label="planilha.total_itens > 0 ? 'Substituir Excel' : 'Importar Excel'"
                dense
                unelevated
                no-caps
                class="q-px-sm"
                @click="abrirModalImportar(planilha)"
              />
              <q-btn
                v-if="planilha.tipo === 'aditivo' || planilha.total_itens > 0"
                color="negative"
                icon="delete"
                label="Excluir"
                dense
                outline
                no-caps
                class="q-px-sm"
                :loading="excluindoId === planilha.id"
                @click="confirmarExclusaoPlanilha(planilha)"
              />
            </template>
          </div>
        </q-card-section>

        <q-separator />

        <!-- Tabela da Planilha -->
        <div class="table-responsive" v-if="filtrarItensPlanilha(planilha).length > 0">
          <q-markup-table flat dense separator="cell" class="orcamento-table">
            <thead>
              <tr class="bg-grey-2 text-primary text-weight-bold">
                <th class="text-left col-item">Item</th>
                <th class="text-left col-codigo">Código / Banco</th>
                <th class="text-left col-descricao">Descrição do Serviço / Insumo</th>
                <th class="text-center col-und">Und</th>
                <th class="text-right col-qtd">Qtd.</th>
                <th class="text-right col-unitario">V. Unit. (R$)</th>
                <th class="text-right col-total">Total (R$)</th>
                <th class="text-right col-mo">M.O. Unit.</th>
                <th class="text-right col-mat">MAT. Unit.</th>
                <th class="text-center col-acoes" v-if="podeEditar">Ações</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="item in filtrarItensPlanilha(planilha)"
                :key="item.id"
                :class="{
                  'linha-pai bg-blue-1 text-weight-bold': item.eh_item_pai && !String(item.codigo).includes('.'),
                  'linha-subpai bg-blue-grey-1 text-weight-bold': item.eh_item_pai && String(item.codigo).includes('.'),
                  'linha-filho': !item.eh_item_pai
                }"
              >
                <td class="text-left col-item" :style="{ paddingLeft: getPaddingPorNivel(item.codigo) }">
                  <span :class="{ 'text-primary text-weight-bolder': item.eh_item_pai }">
                    {{ item.codigo }}
                  </span>
                </td>

                <td class="text-left text-caption col-codigo">
                  <span v-if="item.codigo_composicao" class="text-weight-medium">{{ item.codigo_composicao }}</span>
                  <span v-if="item.banco" class="text-grey-6 block text-caption">({{ item.banco }})</span>
                </td>

                <td class="text-left col-descricao">
                  <div :class="{ 'text-weight-bold text-primary': item.eh_item_pai }" class="descricao-wrapper">
                    <span class="descricao-texto">{{ item.descricao }}</span>
                    <q-tooltip
                      v-if="item.descricao"
                      class="bg-primary text-white text-body2 shadow-4 q-pa-sm"
                      style="max-width: 500px; font-size: 12.5px; line-height: 1.45;"
                      anchor="top middle"
                      self="bottom middle"
                      :offset="[0, 8]"
                    >
                      <div class="text-weight-bold text-blue-2 q-mb-xs">
                        Item {{ item.codigo }} {{ item.codigo_composicao ? `— ${item.codigo_composicao}` : '' }}
                      </div>
                      <div>{{ item.descricao }}</div>
                    </q-tooltip>
                  </div>
                </td>

                <td class="text-center text-caption col-und">{{ item.eh_item_pai ? '' : (item.unidade || '-') }}</td>

                <td class="text-right col-qtd">
                  {{ item.eh_item_pai ? '' : formatNumero(item.quantidade_contratada) }}
                </td>

                <td class="text-right col-unitario">
                  <span v-if="!item.eh_item_pai">{{ formatMoeda(item.valor_unitario) }}</span>
                </td>

                <td class="text-right text-weight-bold col-total" :class="item.eh_item_pai ? 'text-primary' : ''">
                  {{ formatMoeda(item.valor_total_base) }}
                </td>

                <td class="text-right text-caption text-grey-8 col-mo">
                  {{ item.eh_item_pai || item.valor_unitario_mo == 0 ? '-' : formatMoeda(item.valor_unitario_mo) }}
                </td>

                <td class="text-right text-caption text-grey-8 col-mat">
                  {{ item.eh_item_pai || item.valor_unitario_mat == 0 ? '-' : formatMoeda(item.valor_unitario_mat) }}
                </td>

                <td class="text-center col-acoes q-gutter-xs" v-if="podeEditar">
                  <q-btn flat round dense color="secondary" icon="edit" size="sm" @click="abrirModalEditarItem(item)">
                    <q-tooltip>Editar Item</q-tooltip>
                  </q-btn>
                  <q-btn flat round dense color="negative" icon="delete" size="sm" @click="confirmarExclusaoItem(item)">
                    <q-tooltip>Excluir Item</q-tooltip>
                  </q-btn>
                </td>
              </tr>
            </tbody>
            <tfoot>
              <tr class="bg-grey-3 text-weight-bolder text-primary">
                <td colspan="6" class="text-right text-subtitle2">
                  TOTAL ({{ planilha.titulo_exibicao.toUpperCase() }}):
                </td>
                <td class="text-right text-subtitle2 text-primary">
                  {{ formatMoeda(planilha.valor_total_base) }}
                </td>
                <td :colspan="podeEditar ? 3 : 2"></td>
              </tr>
            </tfoot>
          </q-markup-table>
        </div>

        <q-card-section v-else class="text-center q-py-lg">
          <div class="text-body2 text-grey-7 q-mb-sm">
            Nenhum item importado para <strong>{{ planilha.titulo_exibicao }}</strong> ainda.
          </div>
          <q-btn
            v-if="podeEditar"
            color="primary"
            icon="upload_file"
            :label="`Importar Planilha Excel para ${planilha.titulo_exibicao}`"
            unelevated
            no-caps
            @click="abrirModalImportar(planilha)"
          />
        </q-card-section>
      </q-card>

      <!-- Estado Vazio quando nem Orçamento Original nem Aditivos existem ainda -->
      <q-card
        v-if="abaAtiva !== 'reajuste' && orcamentos.length === 0"
        class="card-rounded shadow-1 text-center q-pa-xl q-mb-lg"
      >
        <q-icon name="assignment_late" size="64px" color="grey-5" class="q-mb-md" />
        <div class="text-h6 text-grey-8">Nenhum orçamento cadastrado para esta obra</div>
        <div class="text-body2 text-grey-6 q-mb-lg">
          Importe a planilha orçamentária original em Excel (.xlsx) ou adicione termos aditivos.
        </div>
        <q-btn
          v-if="podeEditar"
          color="primary"
          icon="upload_file"
          label="Importar Orçamento Original Agora"
          unelevated
          no-caps
          @click="abrirModalImportar(null)"
        />
      </q-card>

      <!-- Seção Separada: Planilha de Reajuste Contratual (Demonstrativo de Reajustes) -->
      <q-card
        v-if="abaAtiva === 'todas' || abaAtiva === 'reajuste'"
        class="card-rounded shadow-1 q-mb-xl"
      >
        <q-card-section class="row items-center justify-between bg-amber-1 q-py-sm">
          <div class="row items-center q-gutter-sm">
            <q-icon name="trending_up" color="amber-10" size="26px" />
            <div>
              <div class="text-subtitle1 text-weight-bold text-primary">
                Planilha de Reajuste Contratual (Demonstrativo em Separado)
              </div>
              <div class="text-caption text-grey-8">
                O reajuste é calculado e medido nesta planilha separada, sem alterar os valores unitários do Orçamento Original nem dos Aditivos.
              </div>
            </div>
          </div>

          <div class="row items-center q-gutter-xs">
            <q-btn
              color="secondary"
              icon="picture_as_pdf"
              label="Exportar PDF"
              dense
              unelevated
              no-caps
              class="q-px-sm"
              :loading="exportandoReajustePdf"
              @click="exportarPdfReajuste"
            />
            <q-btn
              v-if="podeEditar"
              color="primary"
              icon="tune"
              label="Configurar Índice / Saldo"
              dense
              outline
              no-caps
              class="q-px-sm"
              @click="abrirModalReajuste"
            />
          </div>
        </q-card-section>

        <q-separator />

        <q-card-section v-if="demonstrativo">
          <div class="row q-col-gutter-md q-mb-md">
            <div class="col-6 col-md-3">
              <div class="text-caption text-grey-7">Percentual de Reajuste</div>
              <div class="text-subtitle1 text-weight-bold text-primary">
                {{ Number(demonstrativo.reajuste_percentual_exibicao || 0).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 4 }) }}%
              </div>
              <div class="text-caption text-grey-6">
                Data-base: {{ demonstrativo.reajuste_data_base ? formatData(demonstrativo.reajuste_data_base) : 'Não definida' }}
              </div>
            </div>
            <div class="col-6 col-md-3">
              <div class="text-caption text-grey-7">Valor Previsto de Reajuste</div>
              <div class="text-subtitle1 text-weight-bold text-grey-9">
                {{ formatMoeda(demonstrativo.reajuste_valor_previsto || 0) }}
              </div>
            </div>
            <div class="col-6 col-md-3">
              <div class="text-caption text-grey-7">Acumulado de Notas de Reajuste</div>
              <div class="text-subtitle1 text-weight-bold text-secondary">
                {{ formatMoeda(demonstrativo.total_reajustes_geral || 0) }}
              </div>
            </div>
            <div class="col-6 col-md-3">
              <div class="text-caption text-grey-7">Saldo de Reajuste Disponível</div>
              <div class="text-subtitle1 text-weight-bold text-accent">
                {{ formatMoeda(demonstrativo.saldo_reajuste || 0) }}
              </div>
            </div>
          </div>

          <div class="table-responsive" v-if="demonstrativo.linhas && demonstrativo.linhas.length > 0">
            <q-markup-table flat dense separator="cell" class="orcamento-table">
              <thead>
                <tr class="bg-grey-2 text-primary text-weight-bold">
                  <th class="text-center">Data</th>
                  <th class="text-center">Nº Reaj.</th>
                  <th class="text-left">Descrição / Referência</th>
                  <th class="text-right">Total Medição Base (R$)</th>
                  <th class="text-right">Reajuste (%)</th>
                  <th class="text-right">Total Nota Reajuste (R$)</th>
                  <th class="text-right">Medições Anteriores (R$)</th>
                  <th class="text-right">Acumulado Total (R$)</th>
                  <th class="text-right">Saldo (R$)</th>
                  <th class="text-center">Status</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="linha in demonstrativo.linhas" :key="linha.medicao_id">
                  <td class="text-center">{{ formatData(linha.data) }}</td>
                  <td class="text-center text-weight-bold">#{{ linha.numero }}</td>
                  <td class="text-left">{{ linha.descricao }}</td>
                  <td class="text-right">{{ formatMoeda(linha.total_medicao_base) }}</td>
                  <td class="text-right">{{ Number(linha.reajuste_percentual_exibicao || 0).toFixed(2) }}%</td>
                  <td class="text-right text-weight-bold text-accent">{{ formatMoeda(linha.valor_reajuste) }}</td>
                  <td class="text-right">{{ formatMoeda(linha.medicoes_anteriores) }}</td>
                  <td class="text-right text-weight-bold text-primary">{{ formatMoeda(linha.acumulado_total) }}</td>
                  <td class="text-right">{{ formatMoeda(linha.saldo) }}</td>
                  <td class="text-center">
                    <q-chip
                      dense
                      size="sm"
                      :color="linha.status === 'aprovada' ? 'accent' : (linha.status === 'submetida' ? 'secondary' : 'grey-7')"
                      text-color="white"
                    >
                      {{ linha.status_display }}
                    </q-chip>
                  </td>
                </tr>
              </tbody>
              <tfoot>
                <tr class="bg-grey-3 text-weight-bolder text-primary">
                  <td colspan="5" class="text-right text-subtitle2">TOTAIS DO DEMONSTRATIVO:</td>
                  <td class="text-right text-subtitle2 text-accent">{{ formatMoeda(demonstrativo.total_reajustes_geral) }}</td>
                  <td></td>
                  <td class="text-right text-subtitle2 text-primary">{{ formatMoeda(demonstrativo.total_reajustes_geral) }}</td>
                  <td class="text-right text-subtitle2">{{ formatMoeda(demonstrativo.saldo_reajuste) }}</td>
                  <td></td>
                </tr>
              </tfoot>
            </q-markup-table>
          </div>
          <div v-else class="text-center text-grey-6 q-py-md">
            Nenhuma medição de reajuste lançada até o momento. As notas podem ser criadas na aba <strong>Medições</strong> selecionando o tipo <strong>Reajuste Contratual</strong>.
          </div>
        </q-card-section>
      </q-card>
    </template>

    <!-- Modal de Importação Excel -->
    <q-dialog v-model="modalImportarAberto">
      <q-card style="min-width: 440px;" class="card-rounded">
        <q-card-section class="row items-center justify-between">
          <div class="text-subtitle1 text-weight-bold text-primary">
            {{
              alvoImportacao
                ? `${alvoImportacao.total_itens > 0 ? 'Substituir' : 'Importar'} — ${alvoImportacao.titulo_exibicao}`
                : 'Importar Orçamento Original (Excel)'
            }}
          </div>
          <q-btn flat round dense icon="close" v-close-popup />
        </q-card-section>
        <q-separator />

        <q-card-section class="q-gutter-md">
          <div class="text-caption text-grey-8">
            Selecione a planilha (.xlsx) gerada pelo OrcaFascio ou planilha de aditivo contendo códigos hierárquicos, quantidades e valores unitários.
          </div>

          <q-file
            v-model="arquivoExcel"
            label="Selecione o arquivo .xlsx *"
            outlined
            dense
            accept=".xlsx"
            clearable
          >
            <template v-slot:prepend><q-icon name="attach_file" /></template>
          </q-file>

          <q-banner v-if="alvoImportacao && alvoImportacao.total_itens > 0" class="bg-warning text-dark rounded-borders" dense>
            <template v-slot:avatar><q-icon name="warning" color="dark" /></template>
            Aviso: Esta planilha já possui itens. A nova importação substituirá os itens de <strong>{{ alvoImportacao.titulo_exibicao }}</strong>.
          </q-banner>
        </q-card-section>

        <q-card-actions align="right" class="q-pa-md">
          <q-btn flat label="Cancelar" v-close-popup no-caps />
          <q-btn
            color="primary"
            icon="upload"
            label="Processar Importação"
            unelevated
            no-caps
            :loading="importando"
            :disable="!arquivoExcel"
            @click="executarImportacao"
          />
        </q-card-actions>
      </q-card>
    </q-dialog>

    <!-- Modal de Parâmetros de Reajuste (Planilha Separada) -->
    <q-dialog v-model="modalReajusteAberto">
      <q-card style="min-width: 420px;" class="card-rounded">
        <q-card-section class="row items-center justify-between">
          <div class="text-subtitle1 text-weight-bold text-primary">Configurar Planilha de Reajuste</div>
          <q-btn flat round dense icon="close" v-close-popup />
        </q-card-section>
        <q-separator />

        <q-card-section class="q-gutter-md">
          <q-banner dense class="bg-blue-1 text-primary rounded-borders">
            Estes parâmetros alimentam apenas a planilha e as medições de Reajuste Contratual em separado, preservando os valores do orçamento base e aditivos.
          </q-banner>

          <q-input
            v-model="formReajuste.percentual"
            type="number"
            step="0.01"
            label="Percentual de Reajuste (%) *"
            outlined
            dense
            hint="Ex: 4.31 para 4,31%"
          >
            <template v-slot:append>%</template>
          </q-input>

          <q-input
            v-model="formReajuste.data_base"
            type="date"
            label="Data-Base do Reajuste"
            outlined
            dense
            stack-label
          />

          <q-input
            v-model="formReajuste.valor_previsto"
            type="number"
            step="0.01"
            label="Valor Previsto / Reservado para Reajustes (R$)"
            outlined
            dense
            hint="Saldo contratual disponível para acompanhar no demonstrativo"
          />
        </q-card-section>

        <q-card-actions align="right" class="q-pa-md">
          <q-btn flat label="Cancelar" v-close-popup no-caps />
          <q-btn
            color="primary"
            label="Salvar Parâmetros"
            unelevated
            no-caps
            :loading="salvandoReajuste"
            @click="executarReajuste"
          />
        </q-card-actions>
      </q-card>
    </q-dialog>

    <!-- Modal de Edição Manual de Item -->
    <q-dialog v-model="modalEditarItemAberto">
      <q-card style="min-width: 480px;" class="card-rounded" v-if="itemEdicao">
        <q-card-section class="row items-center justify-between">
          <div class="text-subtitle1 text-weight-bold text-primary">
            Editar Item {{ itemEdicao.codigo }}
          </div>
          <q-btn flat round dense icon="close" v-close-popup />
        </q-card-section>
        <q-separator />

        <q-card-section class="q-gutter-md">
          <div class="row q-col-gutter-sm">
            <div class="col-4">
              <q-input v-model="itemEdicao.codigo" label="Código *" outlined dense />
            </div>
            <div class="col-4">
              <q-input v-model="itemEdicao.codigo_composicao" label="Composição" outlined dense />
            </div>
            <div class="col-4">
              <q-input v-model="itemEdicao.unidade" label="Unidade" outlined dense />
            </div>
          </div>

          <q-input
            v-model="itemEdicao.descricao"
            type="textarea"
            rows="2"
            label="Descrição do Item *"
            outlined
            dense
          />

          <div class="row q-col-gutter-sm" v-if="!itemEdicao.eh_item_pai">
            <div class="col-6">
              <q-input
                v-model="itemEdicao.quantidade_contratada"
                type="number"
                step="0.0001"
                label="Qtd. Contratada *"
                outlined
                dense
              />
            </div>
            <div class="col-6">
              <q-input
                v-model="itemEdicao.valor_unitario"
                type="number"
                step="0.01"
                label="Valor Unitário Base (R$) *"
                outlined
                dense
              />
            </div>
          </div>
        </q-card-section>

        <q-card-actions align="right" class="q-pa-md">
          <q-btn flat label="Cancelar" v-close-popup no-caps />
          <q-btn
            color="primary"
            label="Salvar Alterações"
            unelevated
            no-caps
            :loading="salvandoItem"
            @click="salvarItemEdicao"
          />
        </q-card-actions>
      </q-card>
    </q-dialog>
  </q-page>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from 'src/stores/auth'
import apiService from 'src/services/api'
import ObraTabNav from 'src/components/ObraTabNav.vue'
import { useQuasar } from 'quasar'

const $q = useQuasar()
const route = useRoute()
const authStore = useAuthStore()

const obraId = computed(() => route.params.id)
const obra = ref(null)
const orcamentos = ref([])
const demonstrativo = ref(null)
const loading = ref(false)
const exportandoPdfId = ref(null)
const exportandoReajustePdf = ref(false)
const criandoAditivo = ref(false)
const excluindoId = ref(null)
const filtroTexto = ref('')
const abaAtiva = ref('todas')

const orcamentoOriginal = computed(() => orcamentos.value.find(o => o.tipo === 'original') || null)
const aditivos = computed(() => orcamentos.value.filter(o => o.tipo === 'aditivo'))

const totalAditivosValor = computed(() =>
  aditivos.value.reduce((acc, a) => acc + (Number(a.valor_total_base) || 0), 0)
)
const totalGeralContratual = computed(() =>
  orcamentos.value.reduce((acc, o) => acc + (Number(o.valor_total_base) || 0), 0)
)

const planilhasExibidas = computed(() => {
  if (abaAtiva.value === 'reajuste') return []
  if (abaAtiva.value === 'original') return orcamentoOriginal.value ? [orcamentoOriginal.value] : []
  if (abaAtiva.value.startsWith('planilha_')) {
    const idSel = Number(abaAtiva.value.replace('planilha_', ''))
    return orcamentos.value.filter(o => o.id === idSel)
  }
  return orcamentos.value
})

const podeEditar = computed(() => {
  if (authStore.isProinfra) return true
  if (authStore.isEngenheiro) {
    if (obra.value?.is_vinculado) return true
    const siape = authStore.user?.siape
    if (siape && Array.isArray(obra.value?.engenheiros_detalhes)) {
      return obra.value.engenheiros_detalhes.some(e => String(e.siape) === String(siape))
    }
  }
  return false
})

function filtrarItensPlanilha(planilha) {
  const itens = planilha?.itens || []
  if (!filtroTexto.value) return itens
  const q = filtroTexto.value.toLowerCase()
  return itens.filter(i =>
    (i.codigo && i.codigo.toLowerCase().includes(q)) ||
    (i.descricao && i.descricao.toLowerCase().includes(q)) ||
    (i.codigo_composicao && i.codigo_composicao.toLowerCase().includes(q))
  )
}

// Modais
const modalImportarAberto = ref(false)
const alvoImportacao = ref(null)
const arquivoExcel = ref(null)
const importando = ref(false)

const modalReajusteAberto = ref(false)
const formReajuste = reactive({
  percentual: '',
  data_base: '',
  valor_previsto: '',
})
const salvandoReajuste = ref(false)

const modalEditarItemAberto = ref(false)
const itemEdicao = ref(null)
const salvandoItem = ref(false)

async function carregarObra() {
  try {
    const res = await apiService.getObra(obraId.value)
    obra.value = res.data
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar dados da obra.' })
  }
}

async function carregarDados() {
  loading.value = true
  try {
    const [resOrcs, resDemo] = await Promise.all([
      apiService.getOrcamentos(obraId.value),
      apiService.getReajusteDemonstrativo(obraId.value).catch(() => ({ data: null })),
    ])
    orcamentos.value = Array.isArray(resOrcs.data) ? resOrcs.data : []
    demonstrativo.value = resDemo.data
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar planilhas orçamentárias.' })
  } finally {
    loading.value = false
  }
}

function getPaddingPorNivel(codigo) {
  if (!codigo) return '6px'
  const dots = (String(codigo).match(/\./g) || []).length
  return `${6 + dots * 6}px`
}

async function adicionarAditivo() {
  criandoAditivo.value = true
  try {
    const res = await apiService.createAditivoOrcamento(obraId.value, {})
    $q.notify({ type: 'positive', message: `${res.data.titulo_exibicao} adicionado com sucesso!` })
    await Promise.all([carregarObra(), carregarDados()])
  } catch (e) {
    $q.notify({ type: 'negative', message: e.response?.data?.detail || 'Erro ao adicionar aditivo.' })
  } finally {
    criandoAditivo.value = false
  }
}

function abrirModalImportar(planilha) {
  alvoImportacao.value = planilha
  arquivoExcel.value = null
  modalImportarAberto.value = true
}

function confirmarExclusaoPlanilha(planilha) {
  if (!planilha) return
  $q.dialog({
    title: `Excluir ${planilha.titulo_exibicao}`,
    message: `Tem certeza que deseja excluir a planilha "${planilha.titulo_exibicao}"? Todos os seus itens cadastrados serão removidos permanentemente.`,
    cancel: { label: 'Cancelar', flat: true },
    ok: { label: 'Sim, Excluir', color: 'negative' },
    persistent: true,
  }).onOk(async () => {
    excluindoId.value = planilha.id
    try {
      await apiService.deleteOrcamentoById(planilha.id)
      $q.notify({ type: 'positive', message: `${planilha.titulo_exibicao} excluído com sucesso.` })
      abaAtiva.value = 'todas'
      await Promise.all([carregarObra(), carregarDados()])
    } catch (e) {
      $q.notify({ type: 'negative', message: e.response?.data?.detail || 'Erro ao excluir planilha.' })
    } finally {
      excluindoId.value = null
    }
  })
}

async function processarEnvioImportacao(substituir = false) {
  importando.value = true
  try {
    const formData = new FormData()
    formData.append('arquivo', arquivoExcel.value)
    if (substituir) formData.append('substituir', 'true')
    if (alvoImportacao.value?.id) {
      formData.append('orcamento_id', alvoImportacao.value.id)
    } else {
      formData.append('tipo', 'original')
    }
    await apiService.importarOrcamento(obraId.value, formData, substituir ? { substituir: 'true' } : undefined)
    $q.notify({ type: 'positive', message: 'Planilha importada com sucesso!' })
    modalImportarAberto.value = false
    await Promise.all([carregarObra(), carregarDados()])
  } catch (e) {
    $q.notify({ type: 'negative', message: e.response?.data?.detail || e.response?.data?.error || 'Erro ao importar planilha.' })
  } finally {
    importando.value = false
  }
}

function executarImportacao() {
  if (!arquivoExcel.value) return
  const jaTemItens = (alvoImportacao.value && alvoImportacao.value.total_itens > 0)
  if (jaTemItens) {
    $q.dialog({
      title: 'Confirmar Substituição',
      message: `A reimportação substituirá os itens existentes em ${alvoImportacao.value.titulo_exibicao}. Deseja prosseguir?`,
      cancel: { label: 'Cancelar', flat: true },
      ok: { label: 'Substituir', color: 'warning', textColor: 'dark' },
      persistent: true,
    }).onOk(() => {
      processarEnvioImportacao(true)
    })
  } else {
    processarEnvioImportacao(false)
  }
}

async function exportarPdfPlanilha(planilha) {
  if (!obraId.value || !planilha) return
  exportandoPdfId.value = planilha.id
  try {
    const res = await apiService.getRelatorioOrcamento(obraId.value, {
      orcamento_id: planilha.id,
      download: true,
    })
    const blob = new Blob([res.data], { type: 'application/pdf' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    const slug = planilha.tipo === 'aditivo' ? `aditivo_${planilha.numero_aditivo}_` : ''
    link.setAttribute('download', `orcamento_${slug}${obra.value?.id_obra?.replace('/', '_') || obraId.value}.pdf`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
    $q.notify({ type: 'positive', message: `PDF de ${planilha.titulo_exibicao} exportado com sucesso!` })
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao gerar relatório em PDF.' })
  } finally {
    exportandoPdfId.value = null
  }
}

async function exportarPdfReajuste() {
  if (!obraId.value) return
  exportandoReajustePdf.value = true
  try {
    const res = await apiService.getRelatorioReajuste(obraId.value, { download: true })
    const blob = new Blob([res.data], { type: 'application/pdf' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `reajuste_${obra.value?.id_obra?.replace('/', '_') || obraId.value}.pdf`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
    $q.notify({ type: 'positive', message: 'PDF do Demonstrativo de Reajustes exportado!' })
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao gerar PDF do reajuste.' })
  } finally {
    exportandoReajustePdf.value = false
  }
}

function abrirModalReajuste() {
  const pct = demonstrativo.value?.reajuste_percentual || orcamentoOriginal.value?.reajuste_percentual || 0
  formReajuste.percentual = Number(pct) > 0 ? (Number(pct) * 100).toFixed(2) : ''
  formReajuste.data_base = demonstrativo.value?.reajuste_data_base || orcamentoOriginal.value?.reajuste_data_base || ''
  formReajuste.valor_previsto = demonstrativo.value?.reajuste_valor_previsto || orcamentoOriginal.value?.reajuste_valor_previsto || ''
  modalReajusteAberto.value = true
}

async function executarReajuste() {
  salvandoReajuste.value = true
  try {
    const percDecimal = (Number(formReajuste.percentual) || 0) / 100.0
    const payload = {
      reajuste_percentual: percDecimal.toFixed(4),
      reajuste_data_base: formReajuste.data_base || null,
      reajuste_valor_previsto: Number(formReajuste.valor_previsto || 0).toFixed(2),
    }
    await apiService.configurarReajusteOrcamento(obraId.value, payload)
    $q.notify({ type: 'positive', message: 'Parâmetros de reajuste salvos com sucesso!' })
    modalReajusteAberto.value = false
    await carregarDados()
  } catch (e) {
    $q.notify({ type: 'negative', message: e.response?.data?.detail || 'Erro ao salvar reajuste.' })
  } finally {
    salvandoReajuste.value = false
  }
}

function abrirModalEditarItem(item) {
  itemEdicao.value = { ...item }
  modalEditarItemAberto.value = true
}

async function salvarItemEdicao() {
  if (!itemEdicao.value) return
  salvandoItem.value = true
  try {
    await apiService.updateItemOrcamento(itemEdicao.value.id, {
      codigo: itemEdicao.value.codigo,
      codigo_composicao: itemEdicao.value.codigo_composicao,
      descricao: itemEdicao.value.descricao,
      unidade: itemEdicao.value.unidade,
      quantidade_contratada: itemEdicao.value.quantidade_contratada,
      valor_unitario: itemEdicao.value.valor_unitario,
    })
    $q.notify({ type: 'positive', message: 'Item atualizado com sucesso!' })
    modalEditarItemAberto.value = false
    await carregarDados()
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao atualizar item do orçamento.' })
  } finally {
    salvandoItem.value = false
  }
}

function confirmarExclusaoItem(item) {
  $q.dialog({
    title: 'Confirmar Exclusão',
    message: `Deseja realmente excluir o item ${item.codigo} - ${item.descricao}?`,
    cancel: true,
    persistent: true,
  }).onOk(async () => {
    try {
      await apiService.deleteItemOrcamento(item.id)
      $q.notify({ type: 'positive', message: 'Item excluído com sucesso.' })
      await carregarDados()
    } catch (e) {
      $q.notify({ type: 'negative', message: 'Erro ao excluir item do orçamento.' })
    }
  })
}

function formatMoeda(val) {
  if (val === null || val === undefined) return 'R$ 0,00'
  return Number(val).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

function formatNumero(val) {
  if (val === null || val === undefined) return '0'
  return Number(val).toLocaleString('pt-BR', { minimumFractionDigits: 0, maximumFractionDigits: 4 })
}

function formatPercent(val) {
  if (!val) return '0,00%'
  return `${(Number(val) * 100).toFixed(2)}%`
}

function formatData(dataStr) {
  if (!dataStr) return '-'
  const partes = String(dataStr).split('-')
  if (partes.length === 3) return `${partes[2]}/${partes[1]}/${partes[0]}`
  return dataStr
}

function formatDataHora(dtStr) {
  if (!dtStr) return '-'
  const d = new Date(dtStr)
  return d.toLocaleDateString('pt-BR')
}

onMounted(async () => {
  await Promise.all([carregarObra(), carregarDados()])
})
</script>

<style scoped>
.table-responsive {
  width: 100%;
  overflow-x: auto;
}

.orcamento-table {
  width: 100%;
  table-layout: auto;
}

.orcamento-table th {
  white-space: nowrap;
  font-size: 11.5px;
  padding: 8px 6px;
  background-color: #f1f5f9;
  letter-spacing: -0.2px;
}

.orcamento-table td {
  padding: 6px 6px;
  font-size: 12.5px;
  vertical-align: middle;
}

.col-item {
  width: 60px;
  min-width: 48px;
  max-width: 65px;
  white-space: nowrap;
}

.col-codigo {
  width: 90px;
  min-width: 80px;
  max-width: 105px;
  white-space: nowrap;
  line-height: 1.2;
}

.col-descricao {
  white-space: normal !important;
  word-break: break-word;
  min-width: 240px;
}

.descricao-wrapper {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  text-overflow: ellipsis;
  line-height: 1.35;
  cursor: pointer;
}

.col-und {
  width: 45px;
  min-width: 40px;
  max-width: 50px;
  white-space: nowrap;
}

.col-qtd {
  width: 75px;
  min-width: 65px;
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}

.col-unitario {
  width: 105px;
  min-width: 95px;
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}

.col-total {
  width: 115px;
  min-width: 105px;
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}

.col-mo, .col-mat {
  width: 80px;
  min-width: 70px;
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}

.col-acoes {
  width: 70px;
  min-width: 65px;
  white-space: nowrap;
}

.linha-pai {
  border-top: 2px solid var(--q-primary, #21376b);
  border-bottom: 2px solid var(--q-primary, #21376b);
}

.linha-subpai {
  border-top: 1px solid #607d8b;
  border-bottom: 1px solid #607d8b;
}
</style>
