<template>
  <q-layout view="lHh Lpr lFf">
    <q-header elevated class="bg-primary text-white">
      <q-toolbar class="q-py-sm">
        <q-toolbar-title class="row items-center q-gutter-sm">
          <q-avatar size="36px" square>
            <q-icon name="apartment" size="32px" />
          </q-avatar>
          <div>
            <div class="text-weight-bold text-h6" style="line-height: 1.2;">Portal de Transparência de Obras</div>
            <div class="text-caption text-blue-2" style="font-size: 11px;">UFSM — Pró-Reitoria de Infraestrutura</div>
          </div>
        </q-toolbar-title>

        <q-btn flat no-caps label="Acessar Sistema" icon="login" to="/login" class="text-white" />
      </q-toolbar>
    </q-header>

    <q-page-container>
      <router-view />
    </q-page-container>

    <q-footer class="bg-grey-9 text-grey-4 text-center q-pa-md">
      <div class="text-caption">Universidade Federal de Santa Maria — PROINFRA © {{ new Date().getFullYear() }}</div>
    </q-footer>
  </q-layout>
</template>

<script setup>
defineOptions({
  name: 'PublicLayout'
})
</script>
