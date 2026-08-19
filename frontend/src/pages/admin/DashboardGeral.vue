<template>
  <q-page class="q-pa-lg">
    <div class="q-mb-lg">
      <div class="text-h5 text-weight-bold text-primary">Dashboard Geral — PROINFRA</div>
      <div class="text-subtitle2 text-grey-7">Visão geral de todas as obras fiscalizadas pela UFSM</div>
    </div>

    <div class="row q-col-gutter-md q-mb-lg">
      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="bg-primary text-white card-rounded">
          <q-card-section>
            <div class="text-caption text-blue-2">Obras Ativas</div>
            <div class="text-h4 text-weight-bold">0</div>
          </q-card-section>
        </q-card>
      </div>

      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="bg-warning text-dark card-rounded">
          <q-card-section>
            <div class="text-caption text-grey-9">Obras Paralisadas</div>
            <div class="text-h4 text-weight-bold">0</div>
          </q-card-section>
        </q-card>
      </div>

      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="bg-positive text-white card-rounded">
          <q-card-section>
            <div class="text-caption text-green-1">Obras Concluídas</div>
            <div class="text-h4 text-weight-bold">0</div>
          </q-card-section>
        </q-card>
      </div>

      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="bg-secondary text-white card-rounded">
          <q-card-section>
            <div class="text-caption text-blue-1">Medições Pendentes</div>
            <div class="text-h4 text-weight-bold">0</div>
          </q-card-section>
        </q-card>
      </div>
    </div>
  </q-page>
</template>

<script setup>
defineOptions({
  name: 'DashboardGeral'
})
</script>
