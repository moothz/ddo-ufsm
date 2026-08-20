import { defineStore } from 'pinia'
import apiService from 'src/services/api'

export const useNotificacoesStore = defineStore('notificacoes', {
  state: () => ({
    contador: 0,
    lista: [],
    loading: false,
  }),

  actions: {
    async fetchContador() {
      try {
        const response = await apiService.getNotificacoesContador()
        this.contador = response.data?.total_nao_lidas ?? response.data?.nao_lidas ?? 0
      } catch (error) {
        // silencioso no polling
      }
    },

    async fetchLista(params = {}) {
      this.loading = true
      try {
        const response = await apiService.getNotificacoes(params)
        this.lista = response.data?.results || response.data || []
      } finally {
        this.loading = false
      }
    },

    async marcarLida(id) {
      try {
        await apiService.marcarNotificacaoLida(id)
        if (this.contador > 0) this.contador -= 1
        const item = this.lista.find((n) => n.id === id)
        if (item) item.lida = true
      } catch (error) {
        throw error
      }
    },

    async marcarTodasLidas() {
      try {
        await apiService.marcarTodasNotificacoesLidas()
        this.contador = 0
        this.lista.forEach((n) => {
          n.lida = true
        })
      } catch (error) {
        throw error
      }
    },
  },
})
