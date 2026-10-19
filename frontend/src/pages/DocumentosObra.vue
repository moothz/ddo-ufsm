<template>
  <q-page class="q-pa-md q-pa-md-lg bg-grey-1">
    <!-- Navegação de Abas da Obra + Toggle de Visibilidade -->
    <ObraTabNav :obra-id="obraId" active-tab="documentos" />

    <!-- Header -->
    <div class="row items-center justify-between q-mb-md q-col-gutter-sm">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round icon="arrow_back" color="primary" @click="voltar" />
        <div>
          <h1 class="text-h5 text-weight-bold text-primary q-ma-none">Documentos da Obra</h1>
          <div class="text-caption text-grey-7" v-if="obra">
            [{{ obra.id_obra }}] {{ obra.nome || obra.objeto_contratado }}
          </div>
        </div>
      </div>

      <div class="row items-center q-gutter-sm">
        <q-btn
          outline
          color="primary"
          icon="folder_zip"
          label="Baixar Tudo (.zip)"
          no-caps
          :loading="baixandoZip"
          :disable="todasPastas.length === 0 && todosDocumentos.length === 0"
          @click="baixarTudoZip"
        />

        <template v-if="podeGerenciar">
          <q-btn
            outline
            color="secondary"
            icon="create_new_folder"
            label="Nova Pasta"
            no-caps
            @click="abrirModalPasta(false)"
          />
          <q-btn
            outline
            color="accent"
            icon="add_to_drive"
            label="Pasta do Drive"
            no-caps
            @click="abrirModalPasta(true)"
          />
          <q-btn
            outline
            color="primary"
            icon="unarchive"
            label="Importar ZIP"
            no-caps
            @click="abrirModalImportarZip"
          />
          <q-btn
            color="primary"
            icon="upload_file"
            label="Enviar Arquivo"
            unelevated
            no-caps
            @click="abrirModalUpload"
          />
        </template>
      </div>
    </div>

    <!-- Barra de Breadcrumbs + Filtros -->
    <q-card class="card-rounded shadow-1 q-mb-md bg-white">
      <q-card-section class="q-py-sm">
        <div class="row items-center justify-between q-col-gutter-sm">
          <!-- Breadcrumbs de navegação de pastas -->
          <div class="col-12 col-md-6 row items-center">
            <q-breadcrumbs active-color="primary" class="text-body2 text-weight-medium">
              <q-breadcrumbs-el
                icon="home"
                label="Raiz (Documentos)"
                class="cursor-pointer"
                @click="navegarParaPasta(null)"
              />
              <q-breadcrumbs-el
                v-for="crumb in caminhoPastasAtual"
                :key="crumb.id"
                :label="crumb.nome"
                icon="folder"
                class="cursor-pointer"
                @click="navegarParaPasta(crumb.id)"
              />
            </q-breadcrumbs>
          </div>

          <!-- Busca e Filtro por Tipo -->
          <div class="col-12 col-md-6 row q-col-gutter-sm justify-end">
            <div class="col-12 col-sm-6">
              <q-input
                v-model="busca"
                dense
                outlined
                clearable
                placeholder="Buscar pasta ou documento..."
              >
                <template v-slot:prepend>
                  <q-icon name="search" />
                </template>
              </q-input>
            </div>
            <div class="col-12 col-sm-6">
              <q-select
                v-model="filtroTipo"
                dense
                outlined
                :options="opcoesFiltroTipo"
                emit-value
                map-options
                label="Filtrar por Tipo"
              />
            </div>
          </div>
        </div>
      </q-card-section>
    </q-card>

    <!-- Loading -->
    <div v-if="loading" class="text-center q-py-xl">
      <q-spinner-dots size="48px" color="primary" />
    </div>

    <div v-else>
      <!-- Botão subir nível quando dentro de subpasta -->
      <div v-if="pastaAtualObj" class="q-mb-md row items-center justify-between bg-white q-pa-sm rounded-borders shadow-1">
        <div class="row items-center q-gutter-sm">
          <q-btn
            flat
            dense
            color="primary"
            icon="arrow_upward"
            label="Voltar para pasta anterior"
            no-caps
            @click="navegarParaPasta(pastaAtualObj.pasta_pai || null)"
          />
          <q-separator vertical inset />
          <q-icon name="folder_open" color="primary" size="22px" />
          <span class="text-subtitle2 text-weight-bold text-primary">{{ pastaAtualObj.nome }}</span>
          <q-badge :color="pastaAtualObj.publico ? 'positive' : 'grey-7'" class="q-ml-xs">
            {{ pastaAtualObj.publico ? 'Público' : 'Privado' }}
          </q-badge>
        </div>
      </div>

      <!-- Seção de Pastas e Links do Google Drive -->
      <div v-if="pastasVisiveis.length > 0" class="q-mb-lg">
        <div class="text-subtitle2 text-weight-bold text-grey-8 q-mb-sm row items-center q-gutter-xs">
          <q-icon name="folder" color="primary" size="18px" />
          <span>Pastas ({{ pastasVisiveis.length }})</span>
        </div>

        <div class="row q-col-gutter-md">
          <div
            v-for="pasta in pastasVisiveis"
            :key="pasta.id"
            class="col-12 col-sm-6 col-md-4 col-lg-3"
          >
            <q-card
              class="card-rounded shadow-1 hover-shadow transition bg-white"
              :class="pasta.eh_drive ? 'pasta-drive-border' : 'pasta-normal-border'"
            >
              <q-card-section class="q-pb-xs">
                <div class="row items-center justify-between no-wrap q-mb-xs">
                  <q-badge
                    :color="pasta.eh_drive ? 'accent' : 'primary'"
                    outline
                    class="text-caption"
                  >
                    {{ pasta.eh_drive ? 'Google Drive' : 'Pasta' }}
                  </q-badge>

                  <div class="row items-center q-gutter-xs">
                    <q-badge
                      :color="pasta.publico ? 'positive' : 'grey-7'"
                      class="cursor-pointer"
                      @click.stop="podeGerenciar && confirmarTogglePublicoPasta(pasta)"
                    >
                      <q-icon :name="pasta.publico ? 'public' : 'lock'" size="12px" class="q-mr-xs" />
                      {{ pasta.publico ? 'Público' : 'Privado' }}
                      <q-tooltip v-if="podeGerenciar">Clique para alternar Público/Privado</q-tooltip>
                    </q-badge>
                  </div>
                </div>

                <!-- Corpo clicável da pasta -->
                <div
                  class="row items-center q-gutter-sm q-py-sm cursor-pointer"
                  @click="clicarPasta(pasta)"
                >
                  <q-icon
                    :name="pasta.eh_drive ? 'add_to_drive' : 'folder'"
                    size="38px"
                    :color="pasta.eh_drive ? 'accent' : 'amber-8'"
                  />
                  <div class="col overflow-hidden">
                    <div class="text-subtitle2 text-weight-bold text-dark ellipsis" :title="pasta.nome">
                      {{ pasta.nome }}
                    </div>
                    <div v-if="pasta.eh_drive" class="text-caption text-accent ellipsis">
                      Abrir link externo do Drive
                    </div>
                    <div v-else class="text-caption text-grey-6">
                      {{ contarSubpastas(pasta.id) }} pasta(s) • {{ contarDocsPasta(pasta.id) }} arquivo(s)
                    </div>
                  </div>
                </div>
              </q-card-section>

              <q-separator />

              <q-card-actions align="between" class="q-px-sm q-py-xs">
                <q-btn
                  v-if="pasta.eh_drive"
                  flat
                  dense
                  size="sm"
                  color="accent"
                  icon="open_in_new"
                  label="Abrir no Drive"
                  no-caps
                  type="a"
                  :href="pasta.link_drive"
                  target="_blank"
                  rel="noopener noreferrer"
                />
                <q-btn
                  v-else
                  flat
                  dense
                  size="sm"
                  color="primary"
                  icon="folder_open"
                  label="Abrir Pasta"
                  no-caps
                  @click="navegarParaPasta(pasta.id)"
                />

                <div v-if="podeGerenciar" class="row items-center no-wrap">
                  <q-btn
                    flat
                    dense
                    round
                    size="sm"
                    :color="pasta.publico ? 'positive' : 'grey-7'"
                    :icon="pasta.publico ? 'public' : 'lock'"
                    @click="confirmarTogglePublicoPasta(pasta)"
                  >
                    <q-tooltip>Alternar Público / Privado</q-tooltip>
                  </q-btn>
                  <q-btn
                    flat
                    dense
                    round
                    size="sm"
                    color="secondary"
                    icon="drive_file_move"
                    @click="abrirModalMover('pasta', pasta)"
                  >
                    <q-tooltip>Mover Pasta</q-tooltip>
                  </q-btn>
                  <q-btn
                    flat
                    dense
                    round
                    size="sm"
                    color="primary"
                    icon="edit"
                    @click="abrirModalEditarPasta(pasta)"
                  >
                    <q-tooltip>Editar Pasta</q-tooltip>
                  </q-btn>
                  <q-btn
                    flat
                    dense
                    round
                    size="sm"
                    color="negative"
                    icon="delete"
                    @click="removerPasta(pasta)"
                  >
                    <q-tooltip>Excluir Pasta</q-tooltip>
                  </q-btn>
                </div>
              </q-card-actions>
            </q-card>
          </div>
        </div>
      </div>

      <!-- Seção de Documentos (Arquivos) -->
      <div>
        <div class="text-subtitle2 text-weight-bold text-grey-8 q-mb-sm row items-center q-gutter-xs">
          <q-icon name="description" color="primary" size="18px" />
          <span>Arquivos {{ pastaAtualId ? 'nesta Pasta' : 'na Raiz' }} ({{ documentosVisiveis.length }})</span>
        </div>

        <div
          v-if="pastasVisiveis.length === 0 && documentosVisiveis.length === 0"
          class="text-center q-py-xl bg-white rounded-borders shadow-1"
        >
          <q-icon name="folder_open" size="64px" color="grey-4" />
          <div class="text-h6 text-grey-6 q-mt-md">Esta pasta está vazia</div>
          <div class="text-caption text-grey-5">
            Adicione arquivos, crie pastas, vincule pastas do Google Drive ou importe um arquivo ZIP.
          </div>
        </div>

        <div v-else-if="documentosVisiveis.length > 0" class="row q-col-gutter-md">
          <div
            v-for="doc in documentosVisiveis"
            :key="doc.id"
            class="col-12 col-sm-6 col-md-4"
          >
            <q-card class="card-rounded shadow-1 hover-shadow transition bg-white">
              <q-card-section>
                <div class="row items-center justify-between q-mb-sm">
                  <div class="row items-center q-gutter-xs">
                    <q-badge :color="getTipoColor(doc.tipo)" class="text-caption">
                      {{ doc.tipo_display || doc.tipo }}
                    </q-badge>
                    <q-badge v-if="doc.versao > 1" color="secondary" outline class="text-caption">
                      v{{ doc.versao }}
                    </q-badge>
                  </div>

                  <div class="row items-center q-gutter-xs">
                    <q-badge
                      :color="doc.publico ? 'positive' : 'grey-7'"
                      class="cursor-pointer"
                      @click="podeGerenciar && confirmarTogglePublicoDocumento(doc)"
                    >
                      <q-icon :name="doc.publico ? 'public' : 'lock'" size="12px" class="q-mr-xs" />
                      {{ doc.publico ? 'Público' : 'Privado' }}
                      <q-tooltip v-if="podeGerenciar">Clique para alternar Público/Privado</q-tooltip>
                    </q-badge>
                    <span class="text-caption text-grey-6">{{ formatData(doc.criado_em) }}</span>
                  </div>
                </div>

                <div class="row items-center q-gutter-sm q-mb-md">
                  <q-icon :name="getTipoIcon(doc.tipo)" size="36px" color="primary" />
                  <div class="col overflow-hidden">
                    <div class="text-subtitle2 text-weight-bold text-grey-9 ellipsis" :title="doc.titulo">
                      {{ doc.titulo }}
                    </div>
                    <div class="text-caption text-grey-7 ellipsis" :title="doc.nome_arquivo">
                      {{ doc.nome_arquivo }}
                      <span v-if="doc.tamanho_bytes">({{ formatBytes(doc.tamanho_bytes) }})</span>
                    </div>
                    <div class="text-caption text-grey-6" v-if="doc.criado_por_nome">
                      Por: {{ doc.criado_por_nome }}
                    </div>
                  </div>
                </div>

                <q-separator />

                <div class="row items-center justify-between q-pt-sm">
                  <q-btn
                    flat
                    dense
                    color="primary"
                    icon="download"
                    label="Baixar"
                    no-caps
                    :loading="baixandoDocId === doc.id"
                    @click="baixarDocumento(doc)"
                  />

                  <div v-if="podeGerenciar" class="row items-center no-wrap">
                    <q-btn
                      flat
                      dense
                      round
                      size="sm"
                      :color="doc.publico ? 'positive' : 'grey-7'"
                      :icon="doc.publico ? 'public' : 'lock'"
                      @click="confirmarTogglePublicoDocumento(doc)"
                    >
                      <q-tooltip>Alternar Público / Privado</q-tooltip>
                    </q-btn>
                    <q-btn
                      flat
                      dense
                      round
                      size="sm"
                      color="secondary"
                      icon="drive_file_move"
                      @click="abrirModalMover('documento', doc)"
                    >
                      <q-tooltip>Mover para outra Pasta</q-tooltip>
                    </q-btn>
                    <q-btn
                      flat
                      dense
                      round
                      size="sm"
                      color="primary"
                      icon="edit"
                      @click="abrirModalEditarDocumento(doc)"
                    >
                      <q-tooltip>Editar Documento</q-tooltip>
                    </q-btn>
                    <q-btn
                      flat
                      dense
                      round
                      color="negative"
                      icon="delete"
                      size="sm"
                      @click="removerDocumento(doc)"
                    >
                      <q-tooltip>Remover Documento</q-tooltip>
                    </q-btn>
                  </div>
                </div>
              </q-card-section>
            </q-card>
          </div>
        </div>
      </div>
    </div>

    <!-- Modal Criar / Editar Pasta (Normal ou Google Drive) -->
    <q-dialog v-model="modalPastaAberto">
      <q-card style="min-width: 400px; max-width: 520px; width: 100%;" class="card-rounded">
        <q-form @submit.prevent="salvarPasta">
          <q-card-section class="row items-center justify-between">
            <div class="text-subtitle1 text-weight-bold text-primary">
              {{ formPasta.id ? 'Editar' : 'Nova' }} {{ formPasta.eh_drive ? 'Pasta do Google Drive' : 'Pasta de Documentos' }}
            </div>
            <q-btn flat round dense icon="close" v-close-popup />
          </q-card-section>
          <q-separator />

          <q-card-section class="q-gutter-y-md">
            <q-input
              v-model="formPasta.nome"
              :label="formPasta.eh_drive ? 'Nome de Identificação da Pasta do Drive *' : 'Nome da Pasta *'"
              outlined
              dense
              :rules="[val => !!val || 'Informe o nome da pasta']"
            />

            <q-input
              v-if="formPasta.eh_drive"
              v-model="formPasta.link_drive"
              label="Link do Google Drive (URL) *"
              placeholder="https://drive.google.com/drive/folders/..."
              outlined
              dense
              :rules="[val => !!val || 'Informe o link para o Google Drive']"
            >
              <template v-slot:prepend>
                <q-icon name="add_to_drive" color="accent" />
              </template>
            </q-input>

            <q-select
              v-model="formPasta.pasta_pai"
              :options="opcoesPastasDestino(formPasta.id)"
              emit-value
              map-options
              outlined
              dense
              label="Localização (Pasta Pai)"
            />

            <div class="row items-center justify-between bg-grey-2 q-pa-sm rounded-borders">
              <div>
                <div class="text-body2 text-weight-medium">Visibilidade no Painel Público</div>
                <div class="text-caption text-grey-7">
                  {{ formPasta.publico ? 'Público — visível para visitantes sem login' : 'Privado — restrito à equipe interna (padrão)' }}
                </div>
              </div>
              <q-toggle
                v-model="formPasta.publico"
                color="positive"
                checked-icon="public"
                unchecked-icon="lock"
              />
            </div>
          </q-card-section>

          <q-card-actions align="right" class="q-pa-md">
            <q-btn flat label="Cancelar" v-close-popup no-caps />
            <q-btn
              type="submit"
              color="primary"
              :label="formPasta.id ? 'Salvar Alterações' : 'Criar Pasta'"
              unelevated
              no-caps
              :loading="salvando"
            />
          </q-card-actions>
        </q-form>
      </q-card>
    </q-dialog>

    <!-- Modal de Upload de Novo Documento -->
    <q-dialog v-model="modalUploadAberto">
      <q-card style="min-width: 400px; max-width: 520px; width: 100%;" class="card-rounded">
        <q-form @submit.prevent="iniciarEnvioDocumento">
          <q-card-section class="row items-center justify-between">
            <div class="text-subtitle1 text-weight-bold text-primary">Enviar Arquivo</div>
            <q-btn flat round dense icon="close" v-close-popup />
          </q-card-section>
          <q-separator />

          <q-card-section class="q-gutter-y-md">
            <q-file
              v-model="novoDoc.arquivo"
              label="Selecione o Arquivo *"
              outlined
              dense
              @update:model-value="aoSelecionarArquivoUpload"
              :rules="[val => !!val || 'O arquivo é obrigatório']"
            >
              <template v-slot:prepend>
                <q-icon name="attach_file" />
              </template>
            </q-file>

            <q-input
              v-model="novoDoc.titulo"
              label="Título do Documento *"
              outlined
              dense
              :rules="[val => !!val || 'O título é obrigatório']"
            />

            <q-select
              v-model="novoDoc.tipo"
              label="Tipo de Documento *"
              outlined
              dense
              :options="opcoesTipoDocumento"
              emit-value
              map-options
              :rules="[val => !!val || 'Selecione o tipo']"
            />

            <q-select
              v-model="novoDoc.pasta"
              :options="opcoesPastasDestino(null)"
              emit-value
              map-options
              outlined
              dense
              label="Pasta de Destino"
            />

            <div class="row items-center justify-between bg-grey-2 q-pa-sm rounded-borders">
              <div>
                <div class="text-body2 text-weight-medium">Visibilidade no Painel Público</div>
                <div class="text-caption text-grey-7">
                  {{ novoDoc.publico ? 'Público — visível no painel público' : 'Privado — restrito à equipe (padrão)' }}
                </div>
              </div>
              <q-toggle
                v-model="novoDoc.publico"
                color="positive"
                checked-icon="public"
                unchecked-icon="lock"
              />
            </div>
          </q-card-section>

          <q-card-actions align="right" class="q-pa-md">
            <q-btn flat label="Cancelar" v-close-popup no-caps />
            <q-btn
              type="submit"
              color="primary"
              label="Enviar Documento"
              unelevated
              no-caps
              :loading="salvando"
            />
          </q-card-actions>
        </q-form>
      </q-card>
    </q-dialog>

    <!-- Modal de Edição de Documento -->
    <q-dialog v-model="modalEditarDocAberto">
      <q-card style="min-width: 400px; max-width: 520px; width: 100%;" class="card-rounded">
        <q-form @submit.prevent="salvarEdicaoDocumento">
          <q-card-section class="row items-center justify-between">
            <div class="text-subtitle1 text-weight-bold text-primary">Editar Documento</div>
            <q-btn flat round dense icon="close" v-close-popup />
          </q-card-section>
          <q-separator />

          <q-card-section class="q-gutter-y-md">
            <q-input
              v-model="formEditarDoc.titulo"
              label="Título do Documento *"
              outlined
              dense
              :rules="[val => !!val || 'O título é obrigatório']"
            />

            <q-select
              v-model="formEditarDoc.tipo"
              label="Tipo de Documento *"
              outlined
              dense
              :options="opcoesTipoDocumento"
              emit-value
              map-options
            />

            <q-select
              v-model="formEditarDoc.pasta"
              :options="opcoesPastasDestino(null)"
              emit-value
              map-options
              outlined
              dense
              label="Pasta"
            />

            <div class="row items-center justify-between bg-grey-2 q-pa-sm rounded-borders">
              <div>
                <div class="text-body2 text-weight-medium">Visibilidade no Painel Público</div>
                <div class="text-caption text-grey-7">
                  {{ formEditarDoc.publico ? 'Público' : 'Privado' }}
                </div>
              </div>
              <q-toggle
                v-model="formEditarDoc.publico"
                color="positive"
                checked-icon="public"
                unchecked-icon="lock"
              />
            </div>
          </q-card-section>

          <q-card-actions align="right" class="q-pa-md">
            <q-btn flat label="Cancelar" v-close-popup no-caps />
            <q-btn
              type="submit"
              color="primary"
              label="Salvar Alterações"
              unelevated
              no-caps
              :loading="salvando"
            />
          </q-card-actions>
        </q-form>
      </q-card>
    </q-dialog>

    <!-- Modal Mover Pasta ou Arquivo -->
    <q-dialog v-model="modalMoverAberto">
      <q-card style="min-width: 380px; max-width: 480px; width: 100%;" class="card-rounded">
        <q-form @submit.prevent="confirmarMover">
          <q-card-section class="row items-center justify-between">
            <div class="text-subtitle1 text-weight-bold text-primary">
              Mover {{ formMover.tipo === 'pasta' ? 'Pasta' : 'Documento' }}
            </div>
            <q-btn flat round dense icon="close" v-close-popup />
          </q-card-section>
          <q-separator />

          <q-card-section class="q-gutter-y-md">
            <div class="text-body2 text-grey-8">
              Selecione a pasta de destino para <strong>{{ formMover.nome }}</strong>:
            </div>

            <q-select
              v-model="formMover.destinoId"
              :options="opcoesPastasDestino(formMover.tipo === 'pasta' ? formMover.id : null)"
              emit-value
              map-options
              outlined
              dense
              label="Pasta de Destino"
            />
          </q-card-section>

          <q-card-actions align="right" class="q-pa-md">
            <q-btn flat label="Cancelar" v-close-popup no-caps />
            <q-btn
              type="submit"
              color="primary"
              label="Mover Aqui"
              unelevated
              no-caps
              :loading="salvando"
            />
          </q-card-actions>
        </q-form>
      </q-card>
    </q-dialog>

    <!-- Modal Importar Arquivo ZIP -->
    <q-dialog v-model="modalZipAberto">
      <q-card style="min-width: 400px; max-width: 520px; width: 100%;" class="card-rounded">
        <q-form @submit.prevent="enviarZip">
          <q-card-section class="row items-center justify-between">
            <div class="text-subtitle1 text-weight-bold text-primary">Importar Arquivo ZIP</div>
            <q-btn flat round dense icon="close" v-close-popup />
          </q-card-section>
          <q-separator />

          <q-card-section class="q-gutter-y-md">
            <div class="text-caption text-grey-7">
              A estrutura de pastas e subpastas interna do arquivo <strong>.zip</strong> será recriada automaticamente.
            </div>

            <q-file
              v-model="formZip.arquivo"
              label="Selecione o arquivo .zip *"
              accept=".zip,application/zip"
              outlined
              dense
              :rules="[val => !!val || 'Selecione um arquivo .zip']"
            >
              <template v-slot:prepend>
                <q-icon name="folder_zip" color="primary" />
              </template>
            </q-file>

            <q-select
              v-model="formZip.pasta"
              :options="opcoesPastasDestino(null)"
              emit-value
              map-options
              outlined
              dense
              label="Extrair dentro da Pasta"
            />

            <div class="row items-center justify-between bg-grey-2 q-pa-sm rounded-borders">
              <div>
                <div class="text-body2 text-weight-medium">Marcar itens importados como Públicos?</div>
                <div class="text-caption text-grey-7">Padrão: Privado</div>
              </div>
              <q-toggle
                v-model="formZip.publico"
                color="positive"
                checked-icon="public"
                unchecked-icon="lock"
              />
            </div>
          </q-card-section>

          <q-card-actions align="right" class="q-pa-md">
            <q-btn flat label="Cancelar" v-close-popup no-caps />
            <q-btn
              type="submit"
              color="primary"
              label="Importar ZIP"
              unelevated
              no-caps
              :loading="salvando"
            />
          </q-card-actions>
        </q-form>
      </q-card>
    </q-dialog>
  </q-page>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from 'src/stores/auth'
import apiService from 'src/services/api'
import { useQuasar } from 'quasar'
import ObraTabNav from 'src/components/ObraTabNav.vue'

const $q = useQuasar()
const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

const obraId = computed(() => route.params.id || route.params.obraId)
const obra = ref(null)
const todasPastas = ref([])
const todosDocumentos = ref([])
const pastaAtualId = ref(null)

const loading = ref(false)
const salvando = ref(false)
const baixandoZip = ref(false)
const baixandoDocId = ref(null)

const filtroTipo = ref(null)
const busca = ref('')

const opcoesTipoDocumento = [
  { label: 'Contrato', value: 'contrato' },
  { label: 'Termo Aditivo', value: 'aditivo' },
  { label: 'Projeto / Desenho Técnico', value: 'projeto' },
  { label: 'Ordem de Serviço', value: 'ordem_servico' },
  { label: 'Portaria de Fiscalização', value: 'portaria' },
  { label: 'ART / RRT', value: 'art_rrt' },
  { label: 'Outro', value: 'outro' },
]

const opcoesFiltroTipo = [
  { label: 'Todos os Tipos', value: null },
  ...opcoesTipoDocumento,
]

// Modais
const modalPastaAberto = ref(false)
const formPasta = ref({
  id: null,
  nome: '',
  pasta_pai: null,
  eh_drive: false,
  link_drive: '',
  publico: false,
})

const modalUploadAberto = ref(false)
const novoDoc = ref({
  titulo: '',
  tipo: 'contrato',
  pasta: null,
  publico: false,
  arquivo: null,
})

const modalEditarDocAberto = ref(false)
const formEditarDoc = ref({
  id: null,
  titulo: '',
  tipo: 'outro',
  pasta: null,
  publico: false,
})

const modalMoverAberto = ref(false)
const formMover = ref({
  tipo: 'documento',
  id: null,
  nome: '',
  destinoId: null,
})

const modalZipAberto = ref(false)
const formZip = ref({
  arquivo: null,
  pasta: null,
  publico: false,
})

const podeGerenciar = computed(() => {
  if (authStore.isProinfra) return true
  if (authStore.isEngenheiro) {
    if (!obra.value) return false
    const engs = obra.value.engenheiros_detalhes || obra.value.engenheiros || []
    const meuEngId = authStore.user?.engenheiro_id || authStore.user?.engenheiro?.id
    const meuSiape = authStore.user?.siape || authStore.user?.engenheiro?.siape
    return engs.some(e => e.id === meuEngId || e === meuEngId || (meuSiape && e.siape === meuSiape))
  }
  return false
})

const pastasMap = computed(() => {
  const m = {}
  for (const p of todasPastas.value) {
    m[p.id] = p
  }
  return m
})

const pastaAtualObj = computed(() => {
  if (!pastaAtualId.value) return null
  return pastasMap.value[pastaAtualId.value] || null
})

const caminhoPastasAtual = computed(() => {
  const trilha = []
  let atual = pastaAtualObj.value
  const visitados = new Set()
  while (atual && !visitados.has(atual.id)) {
    visitados.add(atual.id)
    trilha.unshift(atual)
    atual = atual.pasta_pai ? pastasMap.value[atual.pasta_pai] : null
  }
  return trilha
})

const pastasVisiveis = computed(() => {
  const termo = (busca.value || '').trim().toLowerCase()
  return todasPastas.value.filter(p => {
    if (termo) {
      return p.nome.toLowerCase().includes(termo)
    }
    return (p.pasta_pai || null) === (pastaAtualId.value || null)
  })
})

const documentosVisiveis = computed(() => {
  const termo = (busca.value || '').trim().toLowerCase()
  return todosDocumentos.value.filter(d => {
    if (filtroTipo.value && d.tipo !== filtroTipo.value) {
      return false
    }
    if (termo) {
      return (
        (d.titulo || '').toLowerCase().includes(termo) ||
        (d.nome_arquivo || '').toLowerCase().includes(termo)
      )
    }
    return (d.pasta || null) === (pastaAtualId.value || null)
  })
})

function contarSubpastas(pastaId) {
  return todasPastas.value.filter(p => p.pasta_pai === pastaId).length
}

function contarDocsPasta(pastaId) {
  return todosDocumentos.value.filter(d => d.pasta === pastaId).length
}

function opcoesPastasDestino(excluirPastaId = null) {
  const opcoes = [{ label: '/ (Raiz de Documentos)', value: null }]
  const idsProibidos = new Set()
  if (excluirPastaId) {
    idsProibidos.add(excluirPastaId)
    // Adiciona descendentes da pasta para impedir ciclo
    let adicionou = true
    while (adicionou) {
      adicionou = false
      for (const p of todasPastas.value) {
        if (p.pasta_pai && idsProibidos.has(p.pasta_pai) && !idsProibidos.has(p.id)) {
          idsProibidos.add(p.id)
          adicionou = true
        }
      }
    }
  }

  for (const p of todasPastas.value) {
    if (p.eh_drive || idsProibidos.has(p.id)) continue
    opcoes.push({
      label: p.caminho_completo || p.nome,
      value: p.id,
    })
  }
  return opcoes
}

async function carregarObra() {
  if (!obraId.value) return
  try {
    const res = await apiService.getObra(obraId.value)
    obra.value = res.data
  } catch (e) {
    console.error(e)
  }
}

async function carregarTudo() {
  if (!obraId.value) return
  loading.value = true
  try {
    const [resPastas, resDocs] = await Promise.all([
      apiService.getPastasDocumento({ obra: obraId.value }),
      apiService.getDocumentosObra({ obra: obraId.value }),
    ])
    todasPastas.value = resPastas.data.results || resPastas.data || []
    todosDocumentos.value = resDocs.data.results || resDocs.data || []
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar pastas e documentos da obra.' })
  } finally {
    loading.value = false
  }
}

function navegarParaPasta(idPasta) {
  pastaAtualId.value = idPasta || null
}

function clicarPasta(pasta) {
  if (pasta.eh_drive && pasta.link_drive) {
    window.open(pasta.link_drive, '_blank', 'noopener,noreferrer')
  } else {
    navegarParaPasta(pasta.id)
  }
}

// CRUD Pastas
function abrirModalPasta(ehDrive = false) {
  formPasta.value = {
    id: null,
    nome: '',
    pasta_pai: pastaAtualId.value || null,
    eh_drive: ehDrive,
    link_drive: '',
    publico: false,
  }
  modalPastaAberto.value = true
}

function abrirModalEditarPasta(pasta) {
  formPasta.value = {
    id: pasta.id,
    nome: pasta.nome,
    pasta_pai: pasta.pasta_pai || null,
    eh_drive: !!pasta.eh_drive,
    link_drive: pasta.link_drive || '',
    publico: !!pasta.publico,
  }
  modalPastaAberto.value = true
}

async function salvarPasta() {
  if (!formPasta.value.nome) return
  salvando.value = true
  try {
    const payload = {
      obra: obra.value.id,
      nome: formPasta.value.nome,
      pasta_pai: formPasta.value.pasta_pai || null,
      eh_drive: formPasta.value.eh_drive,
      link_drive: formPasta.value.eh_drive ? formPasta.value.link_drive : '',
      publico: formPasta.value.publico,
    }
    if (formPasta.value.id) {
      await apiService.updatePastaDocumento(formPasta.value.id, payload)
      $q.notify({ type: 'positive', message: 'Pasta atualizada com sucesso!' })
    } else {
      await apiService.createPastaDocumento(payload)
      $q.notify({ type: 'positive', message: 'Pasta criada com sucesso!' })
    }
    modalPastaAberto.value = false
    await carregarTudo()
  } catch (e) {
    const msg = e.response?.data?.non_field_errors?.[0] || e.response?.data?.link_drive?.[0] || e.response?.data?.detail || 'Erro ao salvar pasta.'
    $q.notify({ type: 'negative', message: msg })
  } finally {
    salvando.value = false
  }
}

function confirmarTogglePublicoPasta(pasta) {
  const novoStatus = !pasta.publico
  $q.dialog({
    title: novoStatus ? 'Tornar Pasta Pública' : 'Tornar Pasta Privada',
    message: novoStatus
      ? `Deseja tornar a pasta "${pasta.nome}" e todo o seu conteúdo PÚBLICOS no painel de transparência?`
      : `Deseja tornar a pasta "${pasta.nome}" e todo o seu conteúdo PRIVADOS?`,
    cancel: { label: 'Cancelar', flat: true },
    ok: {
      label: novoStatus ? 'Tornar Pública' : 'Tornar Privada',
      color: novoStatus ? 'positive' : 'grey-8',
    },
    persistent: true,
  }).onOk(async () => {
    try {
      await apiService.updatePastaDocumento(pasta.id, {
        publico: novoStatus,
        propagar_publico: true,
      })
      $q.notify({
        type: 'positive',
        message: `Pasta marcada como ${novoStatus ? 'Pública' : 'Privada'}.`,
      })
      await carregarTudo()
    } catch (e) {
      $q.notify({ type: 'negative', message: 'Erro ao alterar visibilidade da pasta.' })
    }
  })
}

function removerPasta(pasta) {
  $q.dialog({
    title: 'Excluir Pasta',
    message: `Confirma a exclusão da pasta "${pasta.nome}"? Todos os documentos e subpastas dentro dela também serão removidos.`,
    cancel: { label: 'Cancelar', flat: true },
    ok: { label: 'Excluir', color: 'negative' },
    persistent: true,
  }).onOk(async () => {
    try {
      await apiService.deletePastaDocumento(pasta.id)
      if (pastaAtualId.value === pasta.id) {
        pastaAtualId.value = pasta.pasta_pai || null
      }
      $q.notify({ type: 'positive', message: 'Pasta excluída com sucesso.' })
      await carregarTudo()
    } catch (e) {
      $q.notify({ type: 'negative', message: 'Erro ao excluir pasta.' })
    }
  })
}

// Upload e Conflito de Mesmo Nome
function abrirModalUpload() {
  novoDoc.value = {
    titulo: '',
    tipo: 'contrato',
    pasta: pastaAtualId.value || null,
    publico: pastaAtualObj.value ? !!pastaAtualObj.value.publico : false,
    arquivo: null,
  }
  modalUploadAberto.value = true
}

function aoSelecionarArquivoUpload(file) {
  if (file && !novoDoc.value.titulo) {
    const idx = file.name.lastIndexOf('.')
    novoDoc.value.titulo = idx > 0 ? file.name.substring(0, idx) : file.name
  }
}

function iniciarEnvioDocumento() {
  if (!novoDoc.value.titulo || !novoDoc.value.arquivo) return

  const nomeArq = novoDoc.value.arquivo.name.trim().toLowerCase()
  const tituloNovo = novoDoc.value.titulo.trim().toLowerCase()
  const pastaAlvo = novoDoc.value.pasta || null

  // Verifica se já existe documento com mesmo nome de arquivo ou título na mesma pasta
  const docConflito = todosDocumentos.value.find(d => {
    const mesmaPasta = (d.pasta || null) === pastaAlvo
    if (!mesmaPasta) return false
    const nomeExistente = (d.nome_arquivo || '').trim().toLowerCase()
    const tituloExistente = (d.titulo || '').trim().toLowerCase()
    return nomeExistente === nomeArq || tituloExistente === tituloNovo
  })

  if (docConflito) {
    $q.dialog({
      title: 'Arquivo com Mesmo Nome Encontrado',
      message: `Já existe o documento "${docConflito.titulo}" (${docConflito.nome_arquivo}) nesta pasta. Deseja atualizar o documento existente (nova versão) ou salvar como um novo documento separado?`,
      options: {
        type: 'radio',
        model: 'atualizar',
        items: [
          { label: `Atualizar documento existente (v${(docConflito.versao || 1) + 1})`, value: 'atualizar', color: 'primary' },
          { label: 'Salvar como novo documento separado', value: 'novo', color: 'secondary' },
        ],
      },
      cancel: { label: 'Cancelar', flat: true },
      ok: { label: 'Confirmar Envio', color: 'primary' },
      persistent: true,
    }).onOk(modoEscolhido => {
      executarEnvioDocumento(modoEscolhido, docConflito.id)
    })
  } else {
    executarEnvioDocumento('novo', null)
  }
}

async function executarEnvioDocumento(modoConflito = 'novo', substituirId = null) {
  salvando.value = true
  try {
    const formData = new FormData()
    formData.append('obra', obra.value.id)
    formData.append('titulo', novoDoc.value.titulo)
    formData.append('tipo', novoDoc.value.tipo)
    formData.append('publico', novoDoc.value.publico)
    if (novoDoc.value.pasta) {
      formData.append('pasta', novoDoc.value.pasta)
    }
    formData.append('arquivo', novoDoc.value.arquivo)
    formData.append('modo_conflito', modoConflito)
    if (modoConflito === 'atualizar' && substituirId) {
      formData.append('substituir_id', substituirId)
    }

    await apiService.createDocumentoObra(formData)
    $q.notify({
      type: 'positive',
      message: modoConflito === 'atualizar' ? 'Documento atualizado com sucesso!' : 'Documento anexado com sucesso!',
    })
    modalUploadAberto.value = false
    await carregarTudo()
  } catch (e) {
    $q.notify({
      type: 'negative',
      message: e.response?.data?.erro || e.response?.data?.detail || 'Erro ao enviar documento.',
    })
  } finally {
    salvando.value = false
  }
}

function abrirModalEditarDocumento(doc) {
  formEditarDoc.value = {
    id: doc.id,
    titulo: doc.titulo,
    tipo: doc.tipo,
    pasta: doc.pasta || null,
    publico: !!doc.publico,
  }
  modalEditarDocAberto.value = true
}

async function salvarEdicaoDocumento() {
  if (!formEditarDoc.value.id || !formEditarDoc.value.titulo) return
  salvando.value = true
  try {
    await apiService.updateDocumentoObra(formEditarDoc.value.id, {
      titulo: formEditarDoc.value.titulo,
      tipo: formEditarDoc.value.tipo,
      pasta: formEditarDoc.value.pasta || null,
      publico: formEditarDoc.value.publico,
    })
    $q.notify({ type: 'positive', message: 'Documento atualizado!' })
    modalEditarDocAberto.value = false
    await carregarTudo()
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao atualizar documento.' })
  } finally {
    salvando.value = false
  }
}

function confirmarTogglePublicoDocumento(doc) {
  const novoStatus = !doc.publico
  $q.dialog({
    title: novoStatus ? 'Tornar Documento Público' : 'Tornar Documento Privado',
    message: novoStatus
      ? `Deseja tornar o documento "${doc.titulo}" PÚBLICO no painel de transparência da obra?`
      : `Deseja tornar o documento "${doc.titulo}" PRIVADO?`,
    cancel: { label: 'Cancelar', flat: true },
    ok: {
      label: novoStatus ? 'Tornar Público' : 'Tornar Privado',
      color: novoStatus ? 'positive' : 'grey-8',
    },
    persistent: true,
  }).onOk(async () => {
    try {
      await apiService.updateDocumentoObra(doc.id, { publico: novoStatus })
      $q.notify({
        type: 'positive',
        message: `Documento marcado como ${novoStatus ? 'Público' : 'Privado'}.`,
      })
      await carregarTudo()
    } catch (e) {
      $q.notify({ type: 'negative', message: 'Erro ao alterar visibilidade do documento.' })
    }
  })
}

function abrirModalMover(tipo, item) {
  formMover.value = {
    tipo,
    id: item.id,
    nome: item.nome || item.titulo,
    destinoId: tipo === 'pasta' ? (item.pasta_pai || null) : (item.pasta || null),
  }
  modalMoverAberto.value = true
}

async function confirmarMover() {
  salvando.value = true
  try {
    if (formMover.value.tipo === 'pasta') {
      await apiService.updatePastaDocumento(formMover.value.id, {
        pasta_pai: formMover.value.destinoId || null,
      })
    } else {
      await apiService.updateDocumentoObra(formMover.value.id, {
        pasta: formMover.value.destinoId || null,
      })
    }
    $q.notify({ type: 'positive', message: 'Item movido com sucesso!' })
    modalMoverAberto.value = false
    await carregarTudo()
  } catch (e) {
    const msg = e.response?.data?.non_field_errors?.[0] || e.response?.data?.detail || 'Erro ao mover item.'
    $q.notify({ type: 'negative', message: msg })
  } finally {
    salvando.value = false
  }
}

async function baixarDocumento(doc) {
  baixandoDocId.value = doc.id
  try {
    const res = await apiService.downloadDocumentoObra(doc.id)
    const blob = new Blob([res.data], { type: res.headers?.['content-type'] || 'application/octet-stream' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', doc.nome_arquivo || `${doc.titulo}`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao baixar documento.' })
  } finally {
    baixandoDocId.value = null
  }
}

function abrirModalImportarZip() {
  formZip.value = {
    arquivo: null,
    pasta: pastaAtualId.value || null,
    publico: false,
  }
  modalZipAberto.value = true
}

async function enviarZip() {
  if (!formZip.value.arquivo) return
  salvando.value = true
  try {
    const formData = new FormData()
    formData.append('obra', obra.value.id)
    formData.append('arquivo', formZip.value.arquivo)
    formData.append('publico', formZip.value.publico)
    if (formZip.value.pasta) {
      formData.append('pasta', formZip.value.pasta)
    }

    const res = await apiService.importarDocumentosZip(formData)
    const { pastas_criadas = 0, arquivos_importados = 0, arquivos_atualizados = 0 } = res.data || {}
    $q.notify({
      type: 'positive',
      message: `ZIP importado! ${pastas_criadas} pasta(s), ${arquivos_importados} novo(s) e ${arquivos_atualizados} atualizado(s).`,
    })
    modalZipAberto.value = false
    await carregarTudo()
  } catch (e) {
    $q.notify({
      type: 'negative',
      message: e.response?.data?.detail || 'Erro ao importar arquivo ZIP.',
    })
  } finally {
    salvando.value = false
  }
}

async function baixarTudoZip() {
  if (!obraId.value) return
  baixandoZip.value = true
  try {
    const res = await apiService.downloadDocumentosZip({ obra: obraId.value })
    const blob = new Blob([res.data], { type: 'application/zip' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    const codigo = (obra.value?.id_obra || obraId.value).toString().replace('/', '-')
    link.setAttribute('download', `documentos_obra_${codigo}.zip`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao gerar arquivo ZIP dos documentos.' })
  } finally {
    baixandoZip.value = false
  }
}

function removerDocumento(doc) {
  $q.dialog({
    title: 'Remover Documento',
    message: `Confirma a remoção do documento "${doc.titulo}"?`,
    cancel: { label: 'Cancelar', flat: true },
    ok: { label: 'Remover', color: 'negative' },
    persistent: true,
  }).onOk(async () => {
    try {
      await apiService.deleteDocumentoObra(doc.id)
      $q.notify({ type: 'positive', message: 'Documento removido com sucesso.' })
      await carregarTudo()
    } catch (e) {
      $q.notify({ type: 'negative', message: 'Erro ao remover documento.' })
    }
  })
}

function getTipoColor(tipo) {
  const map = {
    contrato: 'primary',
    aditivo: 'secondary',
    projeto: 'accent',
    ordem_servico: 'indigo',
    portaria: 'teal',
    art_rrt: 'deep-orange',
    outro: 'grey-8',
  }
  return map[tipo] || 'grey'
}

function getTipoIcon(tipo) {
  const map = {
    contrato: 'gavel',
    aditivo: 'post_add',
    projeto: 'architecture',
    ordem_servico: 'assignment',
    portaria: 'badge',
    art_rrt: 'verified',
    outro: 'description',
  }
  return map[tipo] || 'description'
}

function formatBytes(bytes) {
  if (!bytes || bytes <= 0) return ''
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

function voltar() {
  router.push(`/obras/${obraId.value}`)
}

function formatData(dataStr) {
  if (!dataStr) return ''
  const d = new Date(dataStr)
  return d.toLocaleDateString('pt-BR')
}

onMounted(async () => {
  await carregarObra()
  await carregarTudo()
})
</script>

<style scoped>
.hover-shadow:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1) !important;
}
.pasta-normal-border {
  border-left: 4px solid var(--q-primary);
}
.pasta-drive-border {
  border-left: 4px solid var(--q-accent);
}
</style>
