<template>
  <q-layout view="lHh Lpr lFf">
    <q-header elevated class="bg-primary text-white">
      <q-toolbar class="q-py-sm">
        <q-toolbar-title class="row items-center q-gutter-sm">
          <div
            v-if="identidadeStore.logo_url"
            class="bg-white rounded-borders flex flex-center"
            style="width: 38px; height: 38px; padding: 3px;"
          >
            <img
              :src="identidadeStore.logo_url"
              :alt="identidadeStore.instituicao_sigla || 'Logo'"
              style="max-width: 100%; max-height: 100%; object-fit: contain;"
            />
          </div>
          <q-avatar v-else size="36px" square>
            <q-icon name="apartment" size="32px" />
          </q-avatar>
          <div>
            <div class="text-weight-bold text-h6" style="line-height: 1.2;">Portal de Transparência de Obras</div>
            <div class="text-caption text-blue-2" style="font-size: 11px;">{{ identidadeStore.subtituloPublico }}</div>
          </div>
        </q-toolbar-title>

        <q-btn flat no-caps label="Acessar Sistema" icon="login" to="/login" class="text-white" />
      </q-toolbar>
    </q-header>

    <q-page-container>
      <router-view />
    </q-page-container>

    <q-footer class="bg-grey-9 text-grey-4 text-center q-pa-md">
      <div class="text-caption">{{ identidadeStore.rodapeInstitucional }} © {{ new Date().getFullYear() }}</div>
      <div class="text-caption q-mt-xs" style="font-size: 11px; opacity: 0.72;">
        <a
          href="https://www.ufsm.br/pro-reitorias/proinfra"
          target="_blank"
          rel="noopener noreferrer"
          class="footer-credit-link"
        >Desenvolvido pela UFSM</a>
      </div>
    </q-footer>
  </q-layout>
</template>

<script setup>
import { useIdentidadeStore } from 'src/stores/identidade'

defineOptions({
  name: 'PublicLayout'
})

const identidadeStore = useIdentidadeStore()
</script>
