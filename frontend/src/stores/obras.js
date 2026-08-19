import { defineStore } from 'pinia'
import apiService from 'src/services/api'

export const useObrasStore = defineStore('obras', {
  state: () => ({
    obras: [],
    obraAtual: null,
    loading: false,
  }),

  actions: {
    async fetchObras(params = {}) {
      this.loading = true
      try {
        const response = await apiService.getObras(params)
        this.obras = response.data?.results || response.data || []
      } finally {
        this.loading = false
      }
    },

    async fetchObra(id) {
      this.loading = true
      try {
        const response = await apiService.getObra(id)
        this.obraAtual = response.data
        return response.data
      } finally {
        this.loading = false
      }
    },
  },
})
