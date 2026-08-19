import { defineStore } from 'pinia'
import apiService from 'src/services/api'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    user: JSON.parse(localStorage.getItem('user') || 'null'),
    accessToken: localStorage.getItem('access_token') || null,
    refreshToken: localStorage.getItem('refresh_token') || null,
    loading: false,
  }),

  getters: {
    isAuthenticated: (state) => !!state.accessToken,
    userRole: (state) => state.user?.tipo || null,
    isProinfra: (state) => state.user?.tipo === 'proinfra',
    isEngenheiro: (state) => state.user?.tipo === 'engenheiro',
    isEmpresa: (state) => state.user?.tipo === 'empresa',
  },

  actions: {
    async login(credentials) {
      this.loading = true
      try {
        const response = await apiService.login(credentials)
        const { access, refresh, user } = response.data

        this.accessToken = access
        this.refreshToken = refresh
        this.user = user

        localStorage.setItem('access_token', access)
        localStorage.setItem('refresh_token', refresh)
        localStorage.setItem('user', JSON.stringify(user))

        return response.data
      } finally {
        this.loading = false
      }
    },

    async logout() {
      if (this.refreshToken) {
        try {
          await apiService.logout(this.refreshToken)
        } catch (e) {
          // ignora erro ao fazer logout no backend
        }
      }
      this.clearAuth()
    },

    clearAuth() {
      this.user = null
      this.accessToken = null
      this.refreshToken = null
      localStorage.removeItem('access_token')
      localStorage.removeItem('refresh_token')
      localStorage.removeItem('user')
    },

    async fetchMe() {
      if (!this.accessToken) return null
      try {
        const response = await apiService.getMe()
        this.user = response.data
        localStorage.setItem('user', JSON.stringify(response.data))
        return response.data
      } catch (error) {
        this.clearAuth()
        throw error
      }
    },
  },
})
