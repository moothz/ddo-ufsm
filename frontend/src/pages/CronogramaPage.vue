<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <div class="row justify-between items-center q-mb-md">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round dense icon="arrow_back" color="primary" @click="$router.back()" />
        <h1 class="text-h5 text-weight-bold text-primary q-ma-none">Cronograma Físico-Financeiro</h1>
      </div>
    </div>
    <q-card class="card-rounded shadow-1 bg-white q-pa-lg text-center">
      <q-spinner color="primary" size="3em" />
      <div class="text-grey-7 q-mt-md">Carregando cronograma...</div>
    </q-card>
  </q-page>
</template>

<script setup>
</script>
