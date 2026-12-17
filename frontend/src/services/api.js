import { api } from 'boot/axios'

export default {
  // Auth endpoints
  login(credentials) {
    return api.post('/api/auth/login/', credentials)
  },
  refreshToken(token) {
    return api.post('/api/auth/token/refresh/', { refresh: token })
  },
  logout(refreshToken) {
    return api.post('/api/auth/logout/', { refresh: refreshToken })
  },
  getMe() {
    return api.get('/api/auth/me/')
  },
  updateMe(data) {
    if (data instanceof FormData) {
      return api.patch('/api/auth/me/', data, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
    }
    return api.patch('/api/auth/me/', data)
  },

  // Usuários (PROINFRA)
  getEngenheiros(params) {
    return api.get('/api/v1/engenheiros/', { params })
  },
  getEngenheiro(id) {
    return api.get(`/api/v1/engenheiros/${id}/`)
  },
  createEngenheiro(data) {
    return api.post('/api/v1/engenheiros/', data)
  },
  updateEngenheiro(id, data) {
    return api.patch(`/api/v1/engenheiros/${id}/`, data)
  },
  deleteEngenheiro(id) {
    return api.delete(`/api/v1/engenheiros/${id}/`)
  },
  toggleAtivoEngenheiro(id) {
    return api.post(`/api/v1/engenheiros/${id}/toggle-ativo/`)
  },
  impersonateEngenheiro(id) {
    return api.post(`/api/v1/engenheiros/${id}/impersonate/`)
  },
  getEmpresas(params) {
    return api.get('/api/v1/empresas/', { params })
  },
  getEmpresa(id) {
    return api.get(`/api/v1/empresas/${id}/`)
  },
  createEmpresa(data) {
    if (data instanceof FormData) {
      return api.post('/api/v1/empresas/', data, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
    }
    return api.post('/api/v1/empresas/', data)
  },
  updateEmpresa(id, data) {
    if (data instanceof FormData) {
      return api.patch(`/api/v1/empresas/${id}/`, data, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
    }
    return api.patch(`/api/v1/empresas/${id}/`, data)
  },
  deleteEmpresa(id) {
    return api.delete(`/api/v1/empresas/${id}/`)
  },
  toggleAtivoEmpresa(id) {
    return api.post(`/api/v1/empresas/${id}/toggle-ativo/`)
  },
  impersonateEmpresa(id) {
    return api.post(`/api/v1/empresas/${id}/impersonate/`)
  },

  // Obras endpoints
  getObras(params) {
    return api.get('/api/v1/obras/', { params })
  },
  getObra(id) {
    return api.get(`/api/v1/obras/${id}/`)
  },
  createObra(data) {
    return api.post('/api/v1/obras/', data)
  },
  updateObra(id, data) {
    return api.patch(`/api/v1/obras/${id}/`, data)
  },
  deleteObra(id) {
    return api.delete(`/api/v1/obras/${id}/`)
  },
  vincularEngenheiro(obraId, engenheiroId) {
    return api.post(`/api/v1/obras/${obraId}/vincular-engenheiro/`, { engenheiro_id: engenheiroId })
  },
  desvincularEngenheiro(obraId, engenheiroId) {
    return api.post(`/api/v1/obras/${obraId}/desvincular-engenheiro/`, { engenheiro_id: engenheiroId })
  },
  getObraDashboard(id) {
    return api.get(`/api/v1/obras/${id}/dashboard/`)
  },
  updateVisibilidadeTab(obraId, tab, publico) {
    return api.patch(`/api/v1/obras/${obraId}/visibilidade-tabs/`, { tab, publico })
  },
  definirFotoPrincipalObra(obraId, origemTipo, anexoId) {
    return api.post(`/api/v1/obras/${obraId}/foto-principal/`, {
      origem_tipo: origemTipo,
      anexo_id: anexoId,
    })
  },
  getDashboardGeral() {
    return api.get('/api/v1/obras/dashboard-geral/')
  },

  // Orçamentos, Aditivos e Reajustes
  getOrcamentos(obraId) {
    return api.get(`/api/v1/obras/${obraId}/orcamentos/`)
  },
  createAditivoOrcamento(obraId, data) {
    return api.post(`/api/v1/obras/${obraId}/orcamentos/`, data)
  },
  updateOrcamentoById(orcamentoId, data) {
    return api.patch(`/api/v1/orcamentos/${orcamentoId}/`, data)
  },
  deleteOrcamentoById(orcamentoId) {
    return api.delete(`/api/v1/orcamentos/${orcamentoId}/`)
  },
  getOrcamento(obraId, params) {
    return api.get(`/api/v1/obras/${obraId}/orcamento/`, { params })
  },
  deleteOrcamento(obraId, params) {
    return api.delete(`/api/v1/obras/${obraId}/orcamento/`, { params })
  },
  importarOrcamento(obraId, formData, params) {
    return api.post(`/api/v1/obras/${obraId}/orcamento/importar/`, formData, {
      params,
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  configurarReajusteOrcamento(obraId, data) {
    return api.patch(`/api/v1/obras/${obraId}/orcamento/reajuste/`, data)
  },
  getReajusteDemonstrativo(obraId) {
    return api.get(`/api/v1/obras/${obraId}/orcamento/reajuste-demonstrativo/`)
  },
  getOrcamentoResumo(obraId, params) {
    return api.get(`/api/v1/obras/${obraId}/orcamento/resumo/`, { params })
  },
  updateItemOrcamento(itemId, data) {
    return api.patch(`/api/v1/orcamentos/itens/${itemId}/`, data)
  },
  deleteItemOrcamento(itemId) {
    return api.delete(`/api/v1/orcamentos/itens/${itemId}/`)
  },

  // Cronogramas
  getCronograma(obraId) {
    return api.get(`/api/v1/obras/${obraId}/cronograma/`)
  },
  downloadCronograma(obraId) {
    return api.get(`/api/v1/obras/${obraId}/cronograma/download/`, {
      responseType: 'blob',
    })
  },
  importarCronograma(obraId, formData) {
    return api.post(`/api/v1/obras/${obraId}/cronograma/importar/`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  updateItemCronograma(itemId, data) {
    return api.patch(`/api/v1/itens-cronograma/${itemId}/`, data)
  },
  deleteItemCronograma(itemId) {
    return api.delete(`/api/v1/itens-cronograma/${itemId}/`)
  },

  // Diários
  getDiarios(params) {
    return api.get('/api/v1/diarios/', { params })
  },
  getDiario(id) {
    return api.get(`/api/v1/diarios/${id}/`)
  },
  createDiario(data) {
    if (data instanceof FormData) {
      return api.post('/api/v1/diarios/', data, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
    }
    return api.post('/api/v1/diarios/', data)
  },
  updateDiario(id, data) {
    return api.patch(`/api/v1/diarios/${id}/`, data)
  },
  deleteDiario(id) {
    return api.delete(`/api/v1/diarios/${id}/`)
  },
  marcarDiarioVisto(id) {
    return api.post(`/api/v1/diarios/${id}/marcar-visto/`)
  },
  updateVisibilidadeDiario(id, publico) {
    return api.patch(`/api/v1/diarios/${id}/visibilidade/`, { publico })
  },
  comentarDiario(id, texto) {
    return api.post(`/api/v1/diarios/${id}/comentar/`, { texto })
  },
  getRespostasRapidasDiario() {
    return api.get('/api/v1/diarios/respostas-rapidas/')
  },
  uploadAnexoDiario(diarioId, formData) {
    return api.post(`/api/v1/diarios/${diarioId}/anexos/`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  updateAnexoDiario(anexoId, data) {
    return api.patch(`/api/v1/diarios/anexos/${anexoId}/`, data)
  },
  deleteAnexoDiario(anexoId) {
    return api.delete(`/api/v1/diarios/anexos/${anexoId}/`)
  },
  getGaleriaObra(obraId) {
    return api.get(`/api/v1/obras/${obraId}/galeria/`)
  },

  // Colaboradores
  getColaboradores(params) {
    return api.get('/api/v1/colaboradores/', { params })
  },
  getColaborador(id) {
    return api.get(`/api/v1/colaboradores/${id}/`)
  },
  createColaborador(data) {
    return api.post('/api/v1/colaboradores/', data)
  },
  updateColaborador(id, data) {
    return api.patch(`/api/v1/colaboradores/${id}/`, data)
  },
  deleteColaborador(id) {
    return api.delete(`/api/v1/colaboradores/${id}/`)
  },
  toggleAtivoColaborador(id) {
    return api.post(`/api/v1/colaboradores/${id}/toggle-ativo/`)
  },

  // Medições
  getMedicoes(params) {
    return api.get('/api/v1/medicoes/', { params })
  },
  getMedicao(id) {
    return api.get(`/api/v1/medicoes/${id}/`)
  },
  getBoletimMedicao(id) {
    return api.get(`/api/v1/medicoes/${id}/boletim/`)
  },
  getResumoQuantidadesMedicoes(params) {
    return api.get('/api/v1/medicoes/resumo-quantidades/', { params })
  },
  createMedicao(data) {
    return api.post('/api/v1/medicoes/', data)
  },
  updateMedicao(id, data) {
    return api.patch(`/api/v1/medicoes/${id}/`, data)
  },
  deleteMedicao(id) {
    return api.delete(`/api/v1/medicoes/${id}/`)
  },
  submeterMedicao(id) {
    return api.post(`/api/v1/medicoes/${id}/submeter/`)
  },
  aprovarMedicao(id) {
    return api.post(`/api/v1/medicoes/${id}/aprovar/`)
  },
  retornarMedicao(id, justificativa) {
    return api.post(`/api/v1/medicoes/${id}/retornar/`, { justificativa })
  },
  reabrirMedicao(id) {
    return api.post(`/api/v1/medicoes/${id}/reabrir/`)
  },
  vincularVistoriaMedicao(medicaoId, vistoriaId) {
    return api.post(`/api/v1/medicoes/${medicaoId}/vincular-vistoria/`, { vistoria_id: vistoriaId })
  },
  uploadDocumentoMedicao(medicaoId, formData) {
    return api.post(`/api/v1/medicoes/${medicaoId}/documentos/`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  deleteDocumentoMedicao(docId) {
    return api.delete(`/api/v1/medicoes/documentos/${docId}/`)
  },

  // Vistorias
  getVistorias(params) {
    return api.get('/api/v1/vistorias/', { params })
  },
  getVistoria(id) {
    return api.get(`/api/v1/vistorias/${id}/`)
  },
  createVistoria(data) {
    if (data instanceof FormData) {
      return api.post('/api/v1/vistorias/', data, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
    }
    return api.post('/api/v1/vistorias/', data)
  },
  updateVistoria(id, data) {
    return api.patch(`/api/v1/vistorias/${id}/`, data)
  },
  deleteVistoria(id) {
    return api.delete(`/api/v1/vistorias/${id}/`)
  },
  uploadFotoVistoria(vistoriaId, formData) {
    return api.post(`/api/v1/vistorias/${vistoriaId}/fotos/`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  updateFotoVistoria(fotoId, data) {
    return api.patch(`/api/v1/vistorias/fotos/${fotoId}/`, data)
  },
  deleteFotoVistoria(fotoId) {
    return api.delete(`/api/v1/vistorias/fotos/${fotoId}/`)
  },
  registrarParecerVistoria(vistoriaId, data) {
    return api.post(`/api/v1/vistorias/${vistoriaId}/registrar-parecer/`, data)
  },
  vincularMedicaoVistoria(vistoriaId, medicaoId, extra = {}) {
    return api.post(`/api/v1/vistorias/${vistoriaId}/vincular-medicao/`, { medicao_id: medicaoId, ...extra })
  },
  getProblemasObra(params) {
    return api.get('/api/v1/vistorias/problemas/', { params })
  },
  reportarProblemaObra(data) {
    return api.post('/api/v1/vistorias/reportar-problema/', data)
  },

  // Pastas e Documentos da Obra
  getPastasDocumento(params) {
    return api.get('/api/v1/pastas-documento/', { params })
  },
  createPastaDocumento(data) {
    return api.post('/api/v1/pastas-documento/', data)
  },
  updatePastaDocumento(id, data) {
    return api.patch(`/api/v1/pastas-documento/${id}/`, data)
  },
  deletePastaDocumento(id) {
    return api.delete(`/api/v1/pastas-documento/${id}/`)
  },
  getDocumentosObra(params) {
    return api.get('/api/v1/documentos-obra/', { params })
  },
  createDocumentoObra(formData) {
    return api.post('/api/v1/documentos-obra/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  uploadDocumentoObra(formData) {
    return api.post('/api/v1/documentos-obra/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  updateDocumentoObra(id, data) {
    return api.patch(`/api/v1/documentos-obra/${id}/`, data)
  },
  deleteDocumentoObra(id) {
    return api.delete(`/api/v1/documentos-obra/${id}/`)
  },
  downloadDocumentoObra(id) {
    return api.get(`/api/v1/documentos-obra/${id}/download/`, {
      responseType: 'blob',
    })
  },
  importarDocumentosZip(formData) {
    return api.post('/api/v1/documentos-obra/importar-zip/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  downloadDocumentosZip(params) {
    return api.get('/api/v1/documentos-obra/download-zip/', {
      params,
      responseType: 'blob',
    })
  },

  // Mensagens / Avisos da Obra
  getMensagensObra(params) {
    return api.get('/api/v1/mensagens-obra/', { params })
  },
  createMensagemObra(data) {
    return api.post('/api/v1/mensagens-obra/', data)
  },
  deleteMensagemObra(id) {
    return api.delete(`/api/v1/mensagens-obra/${id}/`)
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

  // Relatórios / PDF (WeasyPrint)
  getRelatorioDiarioObra(obraId, params) {
    return api.get(`/api/v1/obras/${obraId}/relatorios/diario-obras/`, {
      params,
      responseType: 'blob',
    })
  },
  getRelatorioMedicoes(obraId, params) {
    return api.get(`/api/v1/obras/${obraId}/relatorios/medicoes/`, {
      params,
      responseType: 'blob',
    })
  },
  getRelatorioOrcamento(obraId, params) {
    return api.get(`/api/v1/obras/${obraId}/relatorios/orcamento/`, {
      params,
      responseType: 'blob',
    })
  },
  getRelatorioReajuste(obraId, params) {
    return api.get(`/api/v1/obras/${obraId}/relatorios/reajuste/`, {
      params,
      responseType: 'blob',
    })
  },
  getRelatorioMensagensObra(obraId, params) {
    return api.get(`/api/v1/obras/${obraId}/relatorios/mensagens/`, {
      params,
      responseType: 'blob',
    })
  },
  getRelatorioVistoria(vistoriaId, params) {
    return api.get(`/api/v1/vistorias/${vistoriaId}/relatorios/`, {
      params,
      responseType: 'blob',
    })
  },

  // Painel Público e Identidade Institucional
  getIdentidadePublica() {
    return api.get('/api/v1/publico/identidade/')
  },
  getObrasPublicas(params) {
    return api.get('/api/v1/publico/obras/', { params })
  },
  getObraPublicaDetalhe(id) {
    return api.get(`/api/v1/publico/obras/${id}/`)
  },
  getFotosPublicas(obraId) {
    return api.get(`/api/v1/publico/obras/${obraId}/fotos/`)
  },
  getDiariosPublicos(obraId) {
    return api.get(`/api/v1/publico/obras/${obraId}/diarios/`)
  },
  downloadDocumentoPublico(obraId, docId) {
    return api.get(`/api/v1/publico/obras/${obraId}/documentos/${docId}/download/`, {
      responseType: 'blob',
    })
  },
  downloadDocumentosPublicosZip(obraId) {
    return api.get(`/api/v1/publico/obras/${obraId}/documentos/download-zip/`, {
      responseType: 'blob',
    })
  },

  // Auditoria
  getAuditoria(params) {
    return api.get('/api/v1/auditoria/', { params })
  },

  // Configurações do Sistema (Admin)
  getConfiguracoes() {
    return api.get('/api/v1/configuracoes/')
  },
  updateConfiguracoes(data) {
    if (data instanceof FormData) {
      return api.patch('/api/v1/configuracoes/', data, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
    }
    return api.patch('/api/v1/configuracoes/', data)
  },
  testarEmailConfiguracoes(email) {
    return api.post('/api/v1/configuracoes/testar-email/', { email })
  },

  // Equipe / Membros da Empresa (CPF)
  getEmpresaMembros(params) {
    return api.get('/api/v1/empresa/membros/', { params })
  },
  createEmpresaMembro(data) {
    return api.post('/api/v1/empresa/membros/', data)
  },
  updateEmpresaMembro(id, data) {
    return api.patch(`/api/v1/empresa/membros/${id}/`, data)
  },
  deleteEmpresaMembro(id) {
    return api.delete(`/api/v1/empresa/membros/${id}/`)
  },
}
