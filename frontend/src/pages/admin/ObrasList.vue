<template>
  <q-page class="q-pa-lg">
    <div class="row justify-between items-center q-mb-lg">
      <div>
        <div class="text-h5 text-weight-bold text-primary">Gestão de Obras</div>
        <div class="text-subtitle2 text-grey-7">Cadastro e vinculação de obras da UFSM</div>
      </div>
      <q-btn color="primary" icon="add" label="Nova Obra" unelevated no-caps />
    </div>

    <q-card class="card-rounded">
      <q-table
        title="Obras Cadastradas"
        :rows="[]"
        :columns="columns"
        row-key="id"
        no-data-label="Nenhuma obra cadastrada ainda."
      />
    </q-card>
  </q-page>
</template>

<script setup>
const columns = [
  { name: 'id_obra', label: 'ID', field: 'id_obra', align: 'left', sortable: true },
  { name: 'objeto_contratado', label: 'Objeto Contratado', field: 'objeto_contratado', align: 'left' },
  { name: 'status', label: 'Status', field: 'status', align: 'center' },
  { name: 'acoes', label: 'Ações', align: 'center' },
]
</script>
