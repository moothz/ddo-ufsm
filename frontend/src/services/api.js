import { api } from 'boot/axios'

export default {
  // Auth endpoints
  login(credentials) {
    return api.post('/api/auth/login/', credentials)
  },
  logout(refreshToken) {
    return api.post('/api/auth/logout/', { refresh: refreshToken })
  },
  getMe() {
    return api.get('/api/auth/me/')
  },
  updateMe(data) {
    return api.patch('/api/auth/me/', data)
  },

  // Obras endpoints
  getObras(params) {
    return api.get('/api/v1/obras/', { params })
  },
  getObra(id) {
    return api.get(`/api/v1/obras/${id}/`)
  },

  // Notificações
  getNotificacoesContador() {
    return api.get('/api/v1/notificacoes/contador/')
  },
  getNotificacoes(params) {
    return api.get('/api/v1/notificacoes/', { params })
  },
  marcarNotificacaoLida(id) {
    return api.post(`/api/v1/notificacoes/${id}/marcar-lida/`)
  },
  marcarTodasNotificacoesLidas() {
    return api.post('/api/v1/notificacoes/marcar-todas-lidas/')
  },

  // Painel Público
  getObrasPublicas(params) {
    return api.get('/api/v1/publico/obras/', { params })
  },
  getObraPublicaDetalhe(id) {
    return api.get(`/api/v1/publico/obras/${id}/`)
  },
}
