<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <!-- Header / Breadcrumbs -->
    <div class="row justify-between items-center q-mb-md">
      <div>
        <div class="row items-center q-gutter-sm">
          <q-btn flat round dense icon="arrow_back" color="primary" @click="voltar" />
          <h1 class="text-h5 text-weight-bold text-primary q-ma-none">
            {{ dashboard.id_obra || 'Carregando...' }} — Dashboard da Obra
          </h1>
        </div>
        <div class="text-caption text-grey-7 q-ml-xl">
          {{ dashboard.nome || dashboard.objeto_contratado }}
        </div>
      </div>

      <div class="row q-gutter-sm items-center">
        <q-chip
          :color="getStatusColor(dashboard.status)"
          text-color="white"
          class="text-weight-bold"
        >
          {{ dashboard.status_display || dashboard.status }}
        </q-chip>
        <q-btn
          flat
          icon="refresh"
          label="Atualizar"
          color="primary"
          no-caps
          :loading="loading"
          @click="carregarDashboard"
        />
      </div>
    </div>

    <!-- Barra de Abas e Controle de Visibilidade Pública -->
    <ObraTabNav
      :obra-id="obraId"
      :active-tab="abaAtiva"
      :obra-data="dashboard"
      @select-tab="abaAtiva = $event"
    />

    <!-- ABA: ENGENHEIROS VINCULADOS -->
    <div v-if="abaAtiva === 'engenheiros'">
      <q-card class="card-rounded shadow-1 bg-white q-mb-lg">
        <q-card-section class="row justify-between items-center">
          <div class="row items-center q-gutter-sm">
            <q-icon name="engineering" size="26px" color="primary" />
            <div>
              <div class="text-subtitle1 text-weight-bold text-primary">
                Fiscais Vinculados à Obra
              </div>
              <div class="text-caption text-grey-7">
                Servidores técnicos ({{ identidadeStore.orgaoBarraInstituicao }}) responsáveis pelo acompanhamento e fiscalização deste contrato
              </div>
            </div>
          </div>

          <q-btn
            v-if="authStore.isProinfra"
            color="primary"
            icon="manage_accounts"
            label="Gerenciar Vínculos"
            unelevated
            no-caps
            :to="`/admin/obras/${obraId}`"
          />
        </q-card-section>
        <q-separator />

        <q-card-section v-if="dashboard.engenheiros_detalhes && dashboard.engenheiros_detalhes.length > 0" class="q-pa-none">
          <q-list separator>
            <q-item v-for="eng in dashboard.engenheiros_detalhes" :key="eng.id" class="q-py-md">
              <q-item-section avatar>
                <q-avatar color="primary" text-color="white" icon="engineering" />
              </q-item-section>
              <q-item-section>
                <q-item-label class="text-subtitle1 text-weight-bold text-primary">{{ eng.nome }}</q-item-label>
                <q-item-label caption class="text-grey-8">
                  <strong>Matrícula:</strong> {{ eng.siape }}
                  <span v-if="eng.email" class="q-ml-md"><strong>E-mail:</strong> {{ eng.email }}</span>
                </q-item-label>
              </q-item-section>
              <q-item-section side>
                <q-badge :color="eng.ativo !== false ? 'positive' : 'grey'" class="q-px-sm py-xs">
                  {{ eng.ativo !== false ? 'Fiscal Ativo' : 'Inativo' }}
                </q-badge>
              </q-item-section>
            </q-item>
          </q-list>
        </q-card-section>

        <q-card-section v-else class="text-center text-grey-6 q-py-xl">
          <q-icon name="group_off" size="48px" color="grey-4" class="q-mb-sm" />
          <div class="text-subtitle1">Nenhum engenheiro fiscal vinculado a esta obra no momento.</div>
        </q-card-section>
      </q-card>
    </div>

    <!-- ABA: DASHBOARD GERAL -->
    <div v-else>
    <!-- Alertas Ativos da Obra -->
    <div v-if="dashboard.alerta_diario_ativo" class="q-mb-md">
      <q-banner rounded class="bg-warning text-dark shadow-1">
        <template v-slot:avatar>
          <q-icon name="warning" color="dark" size="md" />
        </template>
        <div class="text-weight-bold">Alerta de Diário de Obra Atrasado</div>
        <div>Esta obra está há <strong>{{ dashboard.dias_sem_diario }} dias</strong> sem publicações de diário (limiar configurado: {{ dashboard.limiar_alerta_dias }} dias).</div>
        <template v-slot:action>
          <q-btn v-if="authStore.user?.tipo === 'empresa'" flat color="dark" label="Publicar Diário Agora" :to="getObraRoute('diarios/publicar')" no-caps />
        </template>
      </q-banner>
    </div>

    <div v-if="dashboard.medicoes_resumo?.submetida > 0" class="q-mb-md">
      <q-banner rounded class="bg-secondary text-white shadow-1">
        <template v-slot:avatar>
          <q-icon name="pending_actions" color="white" size="md" />
        </template>
        <div class="text-weight-bold">Medição Aguardando Aprovação</div>
        <div>Existe(m) <strong>{{ dashboard.medicoes_resumo.submetida }}</strong> medição(ões) submetida(s) aguardando parecer do Engenheiro Fiscal.</div>
        <template v-slot:action>
          <q-btn flat color="white" label="Ver Medições" :to="getObraRoute('medicoes')" no-caps />
        </template>
      </q-banner>
    </div>

    <!-- Cards de KPIs -->
    <div class="row q-col-gutter-md q-mb-lg">
      <!-- Progresso Financeiro -->
      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 full-height bg-white">
          <q-card-section>
            <div class="text-caption text-grey-7">Execução Financeira</div>
            <div class="row items-center justify-between q-mt-sm">
              <div>
                <div class="text-h4 text-weight-bold text-primary">{{ dashboard.percentual_executado }}%</div>
                <div class="text-caption text-grey-8">Executado / Aprovado</div>
              </div>
              <q-circular-progress
                show-value
                :value="dashboard.percentual_executado"
                size="60px"
                :thickness="0.22"
                color="primary"
                track-color="grey-3"
                class="text-weight-bold text-caption text-primary"
              />
            </div>
            <q-separator class="q-my-sm" />
            <div class="text-caption">
              <strong>{{ formatMoeda(dashboard.valor_executado) }}</strong> de {{ formatMoeda(dashboard.valor_total_orcamento) }}
            </div>
          </q-card-section>
        </q-card>
      </div>

      <!-- Prazo e Dias -->
      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 full-height bg-white">
          <q-card-section>
            <div class="text-caption text-grey-7">Prazos e Cronograma</div>
            <div class="text-h4 text-weight-bold text-secondary q-mt-sm">
              {{ dashboard.dias_restantes }} <span class="text-caption text-grey-7 font-weight-normal">dias restantes</span>
            </div>
            <div class="text-caption text-grey-8 q-mt-xs">
              {{ dashboard.dias_de_obra }} dias transcorridos de obra
            </div>
            <q-separator class="q-my-sm" />
            <div class="text-caption text-grey-7">
              Último diário: <strong>{{ dashboard.dias_sem_diario }} dia(s) atrás</strong>
            </div>
          </q-card-section>
        </q-card>
      </div>

      <!-- Registros e Diários -->
      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 full-height bg-white">
          <q-card-section>
            <div class="text-caption text-grey-7">Fiscalização & Diários</div>
            <div class="row q-col-gutter-sm q-mt-xs text-center">
              <div class="col-4">
                <div class="text-h5 text-weight-bold text-primary">{{ dashboard.num_diarios }}</div>
                <div class="text-caption text-grey-7" style="font-size: 11px;">Diários</div>
              </div>
              <div class="col-4">
                <div class="text-h5 text-weight-bold text-secondary">{{ dashboard.num_vistorias }}</div>
                <div class="text-caption text-grey-7" style="font-size: 11px;">Vistorias</div>
              </div>
              <div class="col-4">
                <div class="text-h5 text-weight-bold text-accent">{{ dashboard.num_medicoes }}</div>
                <div class="text-caption text-grey-7" style="font-size: 11px;">Medições</div>
              </div>
            </div>
            <q-separator class="q-my-sm" />
            <div class="text-caption text-grey-7">
              Medições aprovadas: <strong>{{ dashboard.medicoes_resumo?.aprovada || 0 }}</strong>
            </div>
          </q-card-section>
        </q-card>
      </div>

      <!-- Última Atividade -->
      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 full-height bg-white">
          <q-card-section>
            <div class="text-caption text-grey-7">Última Publicação</div>
            <div v-if="dashboard.ultima_publicacao" class="q-mt-sm">
              <div class="row items-center q-gutter-xs">
                <q-chip
                  size="sm"
                  :color="dashboard.ultima_publicacao.tipo === 'diario' ? 'primary' : 'secondary'"
                  text-color="white"
                  dense
                >
                  {{ dashboard.ultima_publicacao.tipo === 'diario' ? 'Diário' : 'Vistoria' }}
                </q-chip>
                <span class="text-caption text-grey-8">{{ formatData(dashboard.ultima_publicacao.data) }}</span>
              </div>
              <div class="text-caption text-grey-9 q-mt-xs ellipsis-2-lines">
                {{ dashboard.ultima_publicacao.descricao }}
              </div>
            </div>
            <div v-else class="text-caption text-grey-5 q-mt-sm">
              Nenhuma atividade registrada ainda.
            </div>
          </q-card-section>
        </q-card>
      </div>
    </div>

    <!-- Card Empresa Contratada e Contatos -->
    <q-card v-if="dashboard.empresa_detalhes" class="card-rounded shadow-1 bg-white q-mb-lg">
      <q-card-section class="row justify-between items-center">
        <div class="row items-center q-gutter-sm">
          <div
            v-if="dashboard.empresa_detalhes.logo_url"
            class="flex flex-center bg-grey-1 card-rounded q-pa-xs"
            style="width: 64px; height: 42px; border: 1px solid #e0e0e0; overflow: hidden;"
          >
            <img
              :src="dashboard.empresa_detalhes.logo_url"
              alt="Logo da Empresa"
              style="max-width: 100%; max-height: 100%; object-fit: contain;"
            />
          </div>
          <q-avatar v-else color="primary" text-color="white" icon="business" size="38px" />
          <div>
            <div class="row items-center q-gutter-xs">
              <div class="text-subtitle1 text-weight-bold text-primary">
                Empresa Contratada
              </div>
              <q-badge :color="dashboard.empresa_detalhes.ativo ? 'positive' : 'negative'" dense>
                {{ dashboard.empresa_detalhes.ativo ? 'Ativa' : 'Inativa' }}
              </q-badge>
            </div>
            <div class="text-caption text-grey-7">
              Informações cadastrais, e-mails de contato e preposto responsável pela obra
            </div>
          </div>
        </div>

        <div v-if="authStore.isProinfra" class="row q-gutter-xs">
          <q-btn
            flat
            dense
            color="primary"
            icon="edit"
            label="Editar Obra / Preposto"
            no-caps
            :to="`/admin/obras/${obraId}/editar`"
          />
          <q-btn
            flat
            dense
            color="secondary"
            icon="business"
            label="Cadastro da Empresa"
            no-caps
            :to="`/admin/empresas/${dashboard.empresa_detalhes.id}/editar`"
          />
        </div>
      </q-card-section>
      <q-separator />
      <q-card-section>
        <div class="row q-col-gutter-md">
          <!-- Identificação da Empresa -->
          <div class="col-12 col-md-4">
            <div class="text-caption text-grey-7">Razão Social</div>
            <div class="text-body2 text-weight-bold text-dark">
              {{ dashboard.empresa_detalhes.razao_social || dashboard.empresa_detalhes.nome || '-' }}
            </div>

            <div
              v-if="dashboard.empresa_detalhes.nome && dashboard.empresa_detalhes.nome !== dashboard.empresa_detalhes.razao_social"
              class="q-mt-sm"
            >
              <div class="text-caption text-grey-7">Nome Fantasia</div>
              <div class="text-body2 text-grey-9">{{ dashboard.empresa_detalhes.nome }}</div>
            </div>

            <div class="q-mt-sm">
              <div class="text-caption text-grey-7">CNPJ</div>
              <div class="text-body2 text-weight-medium text-dark">
                {{ formatCnpj(dashboard.empresa_detalhes.cnpj) || '-' }}
              </div>
            </div>
          </div>

          <!-- Contatos Cadastrados da Empresa -->
          <div class="col-12 col-md-4">
            <div class="text-caption text-grey-7">E-mail Principal</div>
            <div class="text-body2 text-dark">
              <a
                v-if="dashboard.empresa_detalhes.email"
                :href="`mailto:${dashboard.empresa_detalhes.email}`"
                class="text-primary text-decoration-none row items-center no-wrap"
              >
                <q-icon name="mail" size="16px" class="q-mr-xs" />
                <span class="ellipsis">{{ dashboard.empresa_detalhes.email }}</span>
              </a>
              <span v-else class="text-grey-5">Não informado</span>
            </div>

            <div class="q-mt-sm">
              <div class="text-caption text-grey-7 q-mb-xs">E-mails Adicionais</div>
              <div
                v-if="dashboard.empresa_detalhes.emails_adicionais && dashboard.empresa_detalhes.emails_adicionais.length > 0"
                class="row q-gutter-xs"
              >
                <q-chip
                  v-for="em in dashboard.empresa_detalhes.emails_adicionais"
                  :key="em"
                  dense
                  size="sm"
                  color="blue-1"
                  text-color="primary"
                  icon="alternate_email"
                  clickable
                  tag="a"
                  :href="`mailto:${em}`"
                >
                  {{ em }}
                </q-chip>
              </div>
              <div v-else class="text-caption text-grey-5">Nenhum e-mail adicional cadastrado</div>
            </div>
          </div>

          <!-- Preposto da Obra -->
          <div class="col-12 col-md-4">
            <div class="bg-grey-1 card-rounded q-pa-sm full-height" style="border: 1px solid #e0e0e0;">
              <div class="row items-center q-gutter-xs q-mb-xs">
                <q-icon name="badge" color="primary" size="18px" />
                <span class="text-caption text-weight-bold text-primary">Preposto da Empresa na Obra</span>
              </div>
              <div class="q-mt-xs">
                <div class="text-caption text-grey-7">Nome do Preposto</div>
                <div class="text-body2 text-weight-bold text-dark">
                  {{ dashboard.preposto_nome || 'Não informado' }}
                </div>
              </div>
              <div class="q-mt-xs">
                <div class="text-caption text-grey-7">Telefone de Contato</div>
                <div class="text-body2 text-dark">
                  <a
                    v-if="dashboard.preposto_telefone"
                    :href="`tel:${dashboard.preposto_telefone.replace(/[^\d+]/g, '')}`"
                    class="text-primary text-decoration-none row items-center no-wrap"
                  >
                    <q-icon name="phone" size="15px" class="q-mr-xs" />
                    <span>{{ dashboard.preposto_telefone }}</span>
                  </a>
                  <span v-else class="text-grey-5">Não informado</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Membros / Equipe de Acesso da Empresa (se cadastrados) -->
        <div
          v-if="dashboard.empresa_detalhes.membros && dashboard.empresa_detalhes.membros.length > 0"
          class="q-mt-md"
        >
          <q-separator class="q-mb-sm" />
          <div class="text-caption text-weight-bold text-grey-8 q-mb-xs">
            Equipe / Usuários Cadastrados da Empresa ({{ dashboard.empresa_detalhes.membros.length }})
          </div>
          <div class="row q-col-gutter-sm">
            <div
              v-for="membro in dashboard.empresa_detalhes.membros"
              :key="membro.id"
              class="col-12 col-sm-6 col-md-4"
            >
              <div class="row items-center no-wrap q-pa-xs bg-grey-1 card-rounded" style="border: 1px solid #e0e0e0;">
                <q-avatar color="secondary" text-color="white" icon="person" size="30px" class="q-mr-sm" />
                <div class="ellipsis">
                  <div class="text-caption text-weight-bold text-dark ellipsis">{{ membro.nome }}</div>
                  <div v-if="membro.cargo" class="text-caption text-grey-7 ellipsis">{{ membro.cargo }}</div>
                  <div v-if="membro.email" class="text-caption text-primary ellipsis">{{ membro.email }}</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </q-card-section>
    </q-card>

    <!-- Estatísticas de Diários: Dias Trabalhados e Condições Climáticas -->
    <q-card class="card-rounded shadow-1 bg-white q-mb-lg">
      <q-card-section class="row justify-between items-center">
        <div class="row items-center q-gutter-sm">
          <q-icon name="event_note" size="22px" color="primary" />
          <div>
            <div class="text-subtitle1 text-weight-bold text-primary">
              Diários de Obra: Dias Trabalhados e Condições Climáticas
            </div>
            <div class="text-caption text-grey-7">
              Resumo dos dias lançados nos diários de obra para acompanhamento de prazos e justificativa de aditivos
            </div>
          </div>
        </div>
        <q-btn flat color="primary" label="Ver Diários" icon-right="arrow_forward" :to="getObraRoute('diarios')" no-caps />
      </q-card-section>
      <q-separator />
      <q-card-section v-if="(dashboard.estatisticas_diarios?.total_diarios || 0) > 0">
        <div class="row q-col-gutter-lg">
          <!-- Dias Trabalhados vs Não Trabalhados -->
          <div class="col-12 col-md-5">
            <div class="text-caption text-weight-bold text-grey-8 q-mb-sm">
              Expediente Registrado ({{ dashboard.estatisticas_diarios.total_diarios }} diário(s))
            </div>
            <div class="row q-col-gutter-sm q-mb-md">
              <div class="col-6">
                <div class="q-pa-md bg-green-1 card-rounded text-center" style="border: 1px solid #c8e6c9;">
                  <q-icon name="check_circle" color="positive" size="24px" />
                  <div class="text-h4 text-weight-bold text-positive q-mt-xs">
                    {{ dashboard.estatisticas_diarios.dias_trabalhados }}
                  </div>
                  <div class="text-caption text-weight-bold text-grey-9">Dias trabalhados</div>
                  <div class="text-caption text-grey-7">
                    {{ dashboard.estatisticas_diarios.percentual_trabalhados }}% dos diários
                  </div>
                </div>
              </div>
              <div class="col-6">
                <div class="q-pa-md bg-red-1 card-rounded text-center" style="border: 1px solid #ffcdd2;">
                  <q-icon name="event_busy" color="negative" size="24px" />
                  <div class="text-h4 text-weight-bold text-negative q-mt-xs">
                    {{ dashboard.estatisticas_diarios.dias_nao_trabalhados }}
                  </div>
                  <div class="text-caption text-weight-bold text-grey-9">Dias não trabalhados</div>
                  <div class="text-caption text-grey-7">
                    {{ dashboard.estatisticas_diarios.percentual_nao_trabalhados }}% dos diários
                  </div>
                </div>
              </div>
            </div>

            <div class="text-caption text-grey-7 q-mb-xs row justify-between">
              <span>Proporção de dias trabalhados</span>
              <span class="text-weight-bold text-positive">{{ dashboard.estatisticas_diarios.percentual_trabalhados }}%</span>
            </div>
            <q-linear-progress
              :value="(dashboard.estatisticas_diarios.percentual_trabalhados || 0) / 100"
              color="positive"
              track-color="red-2"
              rounded
              size="10px"
            />
          </div>

          <!-- Estatísticas por Condição Climática -->
          <div class="col-12 col-md-7">
            <div class="text-caption text-weight-bold text-grey-8 q-mb-sm">
              Dias por Condição Climática (um diário pode registrar mais de uma condição)
            </div>
            <div class="q-gutter-y-sm">
              <div
                v-for="item in dashboard.estatisticas_diarios.clima || []"
                :key="item.codigo"
                class="q-pa-xs"
              >
                <div class="row items-center justify-between q-mb-xs">
                  <div class="row items-center q-gutter-xs">
                    <q-icon :name="getClimaIcon(item.codigo)" :color="getClimaColor(item.codigo)" size="18px" />
                    <span class="text-body2 text-weight-medium text-dark">{{ item.label }}</span>
                    <q-badge
                      v-if="item.dias_nao_trabalhados > 0"
                      color="red-1"
                      text-color="negative"
                      dense
                      class="q-ml-xs"
                    >
                      {{ item.dias_nao_trabalhados }} não trabalhado(s)
                    </q-badge>
                  </div>
                  <div class="text-caption text-grey-8">
                    <strong class="text-dark">{{ item.quantidade }}</strong> dia(s) ({{ item.percentual }}%)
                  </div>
                </div>
                <q-linear-progress
                  :value="(item.percentual || 0) / 100"
                  :color="getClimaColor(item.codigo)"
                  track-color="grey-2"
                  rounded
                  size="8px"
                />
              </div>
            </div>
          </div>
        </div>
      </q-card-section>
      <q-card-section v-else class="text-center text-grey-6 q-py-lg">
        <q-icon name="menu_book" size="40px" color="grey-4" class="q-mb-xs" />
        <div>Nenhum diário de obra publicado ainda para compor as estatísticas de expediente e clima.</div>
      </q-card-section>
    </q-card>

    <!-- Gráficos -->
    <div class="row q-col-gutter-md q-mb-lg">
      <!-- Gráfico de Medições Acumuladas -->
      <div class="col-12 col-lg-6">
        <q-card class="card-rounded shadow-1 bg-white">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-primary">Evolução de Medições (R$)</div>
            <div class="text-caption text-grey-7">Valores medidos e acumulados por medição</div>
          </q-card-section>
          <q-separator />
          <q-card-section>
            <div v-if="temDadosGraficoMedicoes" style="height: 280px; position: relative;">
              <Bar :data="chartDataMedicoes" :options="chartOptionsMedicoes" />
            </div>
            <div v-else class="text-center text-grey-5 q-py-xl">
              <q-icon name="bar_chart" size="48px" class="q-mb-sm" />
              <div>Nenhuma medição registrada para exibir gráfico.</div>
            </div>
          </q-card-section>
        </q-card>
      </div>

      <!-- Gráfico Curva S: Previsto vs Executado -->
      <div class="col-12 col-lg-6">
        <q-card class="card-rounded shadow-1 bg-white">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-primary">Cronograma: Previsto vs Executado (%)</div>
            <div class="text-caption text-grey-7">Curva física prevista versus percentual real medido</div>
          </q-card-section>
          <q-separator />
          <q-card-section>
            <div v-if="temDadosCronograma" style="height: 280px; position: relative;">
              <Line :data="chartDataCronograma" :options="chartOptionsCronograma" />
            </div>
            <div v-else class="text-center text-grey-5 q-py-xl">
              <q-icon name="show_chart" size="48px" class="q-mb-sm" />
              <div>Cronograma não importado para esta obra.</div>
              <q-btn
                v-if="authStore.user?.tipo !== 'empresa'"
                flat
                dense
                color="primary"
                label="Importar Cronograma"
                :to="getObraRoute('cronograma')"
                class="q-mt-sm"
                no-caps
              />
            </div>
          </q-card-section>
        </q-card>
      </div>
    </div>

    <!-- Tabela de Histórico de Medições -->
    <q-card class="card-rounded shadow-1 bg-white q-mb-lg">
      <q-card-section class="row justify-between items-center">
        <div>
          <div class="text-subtitle1 text-weight-bold text-primary">Histórico de Medições</div>
          <div class="text-caption text-grey-7">Relação de todas as medições da obra</div>
        </div>
        <q-btn flat color="primary" label="Ver Detalhes das Medições" :to="getObraRoute('medicoes')" no-caps />
      </q-card-section>
      <q-separator />
      <q-table
        :rows="dashboard.medicoes_por_numero || []"
        :columns="colunasMedicoes"
        row-key="numero"
        hide-pagination
        :pagination="{ rowsPerPage: 10 }"
        no-data-label="Nenhuma medição cadastrada."
        class="no-shadow"
      >
        <template v-slot:body-cell-numero="props">
          <q-td :props="props" class="text-weight-bold">
            <router-link :to="getObraRoute(`medicoes/${props.row.id}`)" class="text-primary text-decoration-none">
              #{{ props.row.numero }}
            </router-link>
          </q-td>
        </template>
        <template v-slot:body-cell-valor="props">
          <q-td :props="props">
            {{ formatMoeda(props.row.valor) }}
          </q-td>
        </template>
        <template v-slot:body-cell-valor_acumulado="props">
          <q-td :props="props" class="text-weight-bold text-primary">
            {{ formatMoeda(props.row.valor_acumulado) }}
          </q-td>
        </template>
        <template v-slot:body-cell-status="props">
          <q-td :props="props" class="text-center">
            <q-chip :color="getMedicaoStatusColor(props.row.status)" text-color="white" dense size="sm" class="text-weight-bold">
              {{ getMedicaoStatusLabel(props.row.status) }}
            </q-chip>
          </q-td>
        </template>
        <template v-slot:body-cell-data_criacao="props">
          <q-td :props="props">
            {{ formatData(props.row.data_criacao) }}
          </q-td>
        </template>
        <template v-slot:body-cell-acoes="props">
          <q-td :props="props" class="text-center">
            <q-btn
              flat
              round
              dense
              color="primary"
              icon="visibility"
              :to="getObraRoute(`medicoes/${props.row.id}`)"
            >
              <q-tooltip>Visualizar Medição #{{ props.row.numero }}</q-tooltip>
            </q-btn>
          </q-td>
        </template>
      </q-table>
    </q-card>

    <!-- Card Resumo de Fiscais Vinculados -->
    <q-card class="card-rounded shadow-1 bg-white q-mb-lg">
      <q-card-section class="row justify-between items-center">
        <div class="row items-center q-gutter-sm">
          <q-icon name="engineering" size="22px" color="primary" />
          <div>
            <div class="text-subtitle1 text-weight-bold text-primary">Fiscais Vinculados</div>
            <div class="text-caption text-grey-7">Responsáveis técnicos pela fiscalização da obra</div>
          </div>
        </div>
        <q-btn
          flat
          color="primary"
          label="Ver Aba de Fiscais"
          icon-right="open_in_new"
          no-caps
          @click="abaAtiva = 'engenheiros'"
        />
      </q-card-section>
      <q-separator />
      <q-card-section v-if="dashboard.gestor_contrato_detalhes" class="bg-blue-1 q-py-sm">
        <div class="row items-center q-gutter-sm">
          <q-icon name="manage_accounts" color="primary" size="20px" />
          <span class="text-weight-bold text-primary">Gestor do Contrato:</span>
          <span>{{ dashboard.gestor_contrato_detalhes.nome }}</span>
          <span v-if="dashboard.gestor_contrato_detalhes.cargo" class="text-caption text-grey-7">({{ dashboard.gestor_contrato_detalhes.cargo }})</span>
          <span class="text-caption text-grey-7">• Matrícula: {{ dashboard.gestor_contrato_detalhes.siape }}</span>
        </div>
      </q-card-section>
      <q-separator v-if="dashboard.gestor_contrato_detalhes" />
      <q-card-section v-if="dashboard.engenheiros_detalhes && dashboard.engenheiros_detalhes.length > 0">
        <div class="row q-col-gutter-md">
          <div
            v-for="eng in dashboard.engenheiros_detalhes"
            :key="eng.id"
            class="col-12 col-sm-6 col-md-4"
          >
            <div class="row items-center no-wrap q-pa-sm bg-grey-1 card-rounded" style="border: 1px solid #e0e0e0;">
              <q-avatar color="primary" text-color="white" icon="engineering" size="38px" class="q-mr-sm" />
              <div class="ellipsis">
                <div class="text-weight-bold text-primary ellipsis">{{ eng.nome }}</div>
                <div class="text-caption text-grey-8">{{ eng.cargo ? `${eng.cargo} • ` : '' }}Matrícula: {{ eng.siape }}</div>
                <div v-if="eng.email" class="text-caption text-grey-6 ellipsis">{{ eng.email }}</div>
              </div>
            </div>
          </div>
        </div>
      </q-card-section>
      <q-card-section v-else class="text-caption text-grey-6">
        Nenhum fiscal vinculado no momento.
      </q-card-section>
    </q-card>
    </div>
  </q-page>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useQuasar } from 'quasar'
import { useAuthStore } from 'src/stores/auth'
import { useIdentidadeStore } from 'src/stores/identidade'
import apiService from 'src/services/api'
import ObraTabNav from 'src/components/ObraTabNav.vue'
import dayjs from 'dayjs'

import {
  Chart as ChartJS,
  Title,
  Tooltip,
  Legend,
  BarElement,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Filler,
} from 'chart.js'
import { Bar, Line } from 'vue-chartjs'

ChartJS.register(
  Title,
  Tooltip,
  Legend,
  BarElement,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Filler
)

const route = useRoute()
const router = useRouter()
const $q = useQuasar()
const authStore = useAuthStore()
const identidadeStore = useIdentidadeStore()
const obraId = route.params.id

const loading = ref(false)
const abaAtiva = ref(route.query.tab === 'engenheiros' ? 'engenheiros' : 'dashboard')

watch(
  () => route.query.tab,
  (val) => {
    abaAtiva.value = val === 'engenheiros' ? 'engenheiros' : 'dashboard'
  }
)

const dashboard = reactive({
  obra_id: null,
  id_obra: '',
  nome: '',
  objeto_contratado: '',
  status: 'ativa',
  status_display: 'Ativa',
  valor_contrato: 0,
  valor_total_orcamento: 0,
  valor_executado: 0,
  percentual_executado: 0,
  num_medicoes: 0,
  medicoes_resumo: {},
  num_diarios: 0,
  estatisticas_diarios: {
    total_diarios: 0,
    dias_trabalhados: 0,
    dias_nao_trabalhados: 0,
    percentual_trabalhados: 0,
    percentual_nao_trabalhados: 0,
    clima: [],
  },
  num_vistorias: 0,
  dias_de_obra: 0,
  dias_restantes: 0,
  dias_sem_diario: 0,
  limiar_alerta_dias: 5,
  alerta_diario_ativo: false,
  ultima_publicacao: null,
  medicoes_por_numero: [],
  cronograma_previsto_vs_executado: [],
  empresa_detalhes: null,
  preposto_nome: '',
  preposto_telefone: '',
  gestor_contrato_detalhes: null,
  engenheiros_detalhes: [],
  visibilidade_tabs: {},
  is_vinculado: false,
})

const colunasMedicoes = [
  { name: 'numero', label: 'Medição', field: 'numero', align: 'left' },
  { name: 'data_criacao', label: 'Data', field: 'data_criacao', align: 'left' },
  { name: 'valor', label: 'Valor da Medição', field: 'valor', align: 'right' },
  { name: 'valor_acumulado', label: 'Total Acumulado', field: 'valor_acumulado', align: 'right' },
  { name: 'status', label: 'Status', field: 'status', align: 'center' },
  { name: 'acoes', label: 'Ações', align: 'center' },
]

function voltar() {
  const tipo = authStore.user?.tipo
  if (window.history.length > 1) {
    router.back()
  } else {
    if (tipo === 'engenheiro') router.push('/engenheiro/obras')
    else if (tipo === 'empresa') router.push('/empresa/obras')
    else router.push('/admin/obras')
  }
}

function getObraRoute(segment) {
  const tipo = authStore.user?.tipo
  const role = tipo === 'proinfra' ? 'admin' : (tipo || 'admin')
  return `/${role}/obras/${obraId}/${segment}`
}

async function carregarDashboard() {
  loading.value = true
  try {
    const res = await apiService.getObraDashboard(obraId)
    Object.assign(dashboard, res.data)
  } catch (err) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar dados do dashboard da obra.' })
  } finally {
    loading.value = false
  }
}

// Gráficos de Medições
const temDadosGraficoMedicoes = computed(() => {
  return dashboard.medicoes_por_numero && dashboard.medicoes_por_numero.length > 0
})

const chartDataMedicoes = computed(() => {
  const labels = dashboard.medicoes_por_numero.map((m) => `Medição #${m.numero}`)
  const valores = dashboard.medicoes_por_numero.map((m) => m.valor)
  const acumulados = dashboard.medicoes_por_numero.map((m) => m.valor_acumulado)

  return {
    labels,
    datasets: [
      {
        label: 'Valor Medição (R$)',
        backgroundColor: '#007abb',
        data: valores,
      },
      {
        label: 'Total Acumulado (R$)',
        backgroundColor: identidadeStore.cor_primaria || '#21376b',
        data: acumulados,
      },
    ],
  }
})

const chartOptionsMedicoes = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: { position: 'bottom' },
    tooltip: {
      callbacks: {
        label: function (context) {
          return `${context.dataset.label}: ${formatMoeda(context.parsed.y)}`
        },
      },
    },
  },
}

// Gráficos de Cronograma Previsto vs Realizado
const temDadosCronograma = computed(() => {
  return dashboard.cronograma_previsto_vs_executado && dashboard.cronograma_previsto_vs_executado.length > 0
})

const chartDataCronograma = computed(() => {
  const labels = dashboard.cronograma_previsto_vs_executado.map((c) => c.etapa)
  const previsto = dashboard.cronograma_previsto_vs_executado.map((c) => Number(c.percentual_previsto_acumulado || 0))
  const executado = dashboard.cronograma_previsto_vs_executado.map((c) => Number(c.percentual_executado_acumulado ?? 0))

  const datasets = [
    {
      label: 'Previsto Acumulado (%)',
      borderColor: identidadeStore.cor_primaria || '#21376b',
      backgroundColor: 'rgba(33, 55, 107, 0.1)',
      borderWidth: 2.5,
      pointRadius: 3.5,
      fill: true,
      data: previsto,
      tension: 0.25,
    },
  ]

  const temExecutado = executado.some(v => v > 0)
  if (temExecutado) {
    datasets.push({
      label: 'Executado Real (%)',
      borderColor: '#198754',
      backgroundColor: 'rgba(25, 135, 84, 0.15)',
      borderWidth: 2.5,
      borderDash: [5, 4],
      pointRadius: 4,
      fill: false,
      data: executado,
      tension: 0.2,
    })
  } else {
    datasets.push({
      label: 'Executado Real (%)',
      borderColor: '#198754',
      backgroundColor: 'rgba(25, 135, 84, 0.1)',
      borderWidth: 2,
      pointRadius: 3,
      fill: false,
      data: executado,
      tension: 0.2,
    })
  }

  return {
    labels,
    datasets,
  }
})

const chartOptionsCronograma = {
  responsive: true,
  maintainAspectRatio: false,
  scales: {
    y: {
      min: 0,
      max: 100,
      ticks: {
        callback: (val) => `${val}%`,
      },
    },
  },
  plugins: {
    legend: { position: 'bottom' },
    tooltip: {
      callbacks: {
        label: function (context) {
          return `${context.dataset.label}: ${context.parsed.y}%`
        },
      },
    },
  },
}

function getStatusLabel(st) {
  const map = { ativa: 'Ativa', paralisada: 'Paralisada', concluida: 'Concluída', cancelada: 'Cancelada' }
  return map[st] || st
}

function getStatusColor(st) {
  const map = { ativa: 'positive', paralisada: 'warning', concluida: 'secondary', cancelada: 'negative' }
  return map[st] || 'grey'
}

function getMedicaoStatusLabel(st) {
  const map = { rascunho: 'Rascunho', submetida: 'Submetida', aprovada: 'Aprovada', retornada: 'Retornada' }
  return map[st] || st
}

function getMedicaoStatusColor(st) {
  const map = { rascunho: 'grey-7', submetida: 'warning', aprovada: 'positive', retornada: 'negative' }
  return map[st] || 'grey'
}

function formatMoeda(val) {
  if (val === null || val === undefined) return 'R$ 0,00'
  return Number(val).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

function formatData(dt) {
  if (!dt) return '-'
  return dayjs(dt).format('DD/MM/YYYY')
}

function formatCnpj(cnpj) {
  if (!cnpj || cnpj.length !== 14) return cnpj || ''
  return cnpj.replace(/^(\d{2})(\d{3})(\d{3})(\d{4})(\d{2})$/, '$1.$2.$3/$4-$5')
}

function getClimaIcon(codigo) {
  const map = {
    seco: 'wb_sunny',
    ensolarado: 'light_mode',
    nublado: 'cloud',
    chuvoso: 'water_drop',
    ventoso: 'air',
  }
  return map[codigo] || 'wb_sunny'
}

function getClimaColor(codigo) {
  const map = {
    seco: 'amber-8',
    ensolarado: 'orange-7',
    nublado: 'blue-grey-6',
    chuvoso: 'secondary',
    ventoso: 'teal-6',
  }
  return map[codigo] || 'primary'
}

onMounted(() => {
  carregarDashboard()
})
</script>

<style scoped>
.card-rounded {
  border-radius: 6px;
}
.text-decoration-none {
  text-decoration: none;
}
.text-decoration-none:hover {
  text-decoration: underline;
}
</style>
