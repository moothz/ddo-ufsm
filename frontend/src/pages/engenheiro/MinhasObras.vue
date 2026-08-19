<template>
  <q-page class="q-pa-lg">
    <div class="q-mb-lg">
      <div class="text-h5 text-weight-bold text-primary">Minhas Obras</div>
      <div class="text-subtitle2 text-grey-7">Obras sob sua fiscalização técnica</div>
    </div>

    <q-card class="card-rounded">
      <q-card-section class="text-grey text-center q-py-xl">
        Nenhuma obra vinculada ao seu SIAPE no momento.
      </q-card-section>
    </q-card>
  </q-page>
</template>

<script setup>
defineOptions({
  name: 'EngenheiroMinhasObras'
})
</script>
