const routes = [
  // Rotas Públicas (sem login)
  {
    path: '/',
    component: () => import('layouts/PublicLayout.vue'),
    children: [
      { path: '', redirect: '/obras' },
      { path: 'obras', component: () => import('pages/publico/ObrasPublicasPage.vue') },
      { path: 'obras/:id', component: () => import('pages/publico/ObraPublicaDetalhe.vue') },
    ]
  },

  // Rota de Autenticação
  {
    path: '/login',
    component: () => import('layouts/AuthLayout.vue'),
    children: [
      { path: '', component: () => import('pages/LoginPage.vue') }
    ]
  },

  // Rotas Autenticadas (PROINFRA, Engenheiro, Empresa)
  {
    path: '/app',
    component: () => import('layouts/MainLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      { path: '', redirect: '/app/dashboard' },
      { path: 'dashboard', component: () => import('pages/admin/DashboardGeral.vue') },
    ]
  },

  // Perfil do Usuário (Comum a todos autenticados)
  {
    path: '/perfil',
    component: () => import('layouts/MainLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      { path: '', component: () => import('pages/PerfilPage.vue') }
    ]
  },

  // Páginas do Administrador PROINFRA
  {
    path: '/admin',
    component: () => import('layouts/MainLayout.vue'),
    meta: { requiresAuth: true, role: 'proinfra' },
    children: [
      { path: '', redirect: '/admin/dashboard' },
      { path: 'dashboard', component: () => import('pages/admin/DashboardGeral.vue') },
      { path: 'obras', component: () => import('pages/admin/ObrasList.vue') },
      { path: 'obras/nova', component: () => import('pages/admin/ObraForm.vue') },
      { path: 'obras/:id', component: () => import('pages/admin/ObraDetalhe.vue') },
      { path: 'obras/:id/dashboard', component: () => import('pages/ObraDashboard.vue') },
      { path: 'obras/:id/editar', component: () => import('pages/admin/ObraForm.vue') },
      { path: 'obras/:id/orcamento', component: () => import('pages/OrcamentoPage.vue') },
      { path: 'obras/:id/cronograma', component: () => import('pages/CronogramaPage.vue') },
      { path: 'obras/:id/diarios', component: () => import('pages/DiariosList.vue') },
      { path: 'obras/:id/diarios/:diarioId', component: () => import('pages/DiarioDetalhe.vue') },
      { path: 'obras/:id/galeria', component: () => import('pages/GaleriaPage.vue') },
      { path: 'obras/:id/medicoes', component: () => import('pages/MedicoesList.vue') },
      { path: 'obras/:id/medicoes/:medicaoId', component: () => import('pages/MedicaoDetalhe.vue') },
      { path: 'obras/:id/vistorias', component: () => import('pages/VistoriasList.vue') },
      { path: 'obras/:id/vistorias/nova', component: () => import('pages/VistoriaForm.vue') },
      { path: 'obras/:id/documentos', component: () => import('pages/DocumentosObra.vue') },
      { path: 'obras/:id/mensagens', component: () => import('pages/MensagensObraPage.vue') },
      { path: 'engenheiros', component: () => import('pages/admin/EngenheirosList.vue') },
      { path: 'engenheiros/novo', component: () => import('pages/admin/EngenheirosForm.vue') },
      { path: 'engenheiros/:id/editar', component: () => import('pages/admin/EngenheirosForm.vue') },
      { path: 'empresas', component: () => import('pages/admin/EmpresasList.vue') },
      { path: 'empresas/nova', component: () => import('pages/admin/EmpresasForm.vue') },
      { path: 'empresas/:id/editar', component: () => import('pages/admin/EmpresasForm.vue') },
      { path: 'configuracoes', component: () => import('pages/admin/ConfiguracoesPage.vue') },
      { path: 'auditoria', component: () => import('pages/AuditoriaPage.vue') },
    ]
  },

  // Páginas do Engenheiro
  {
    path: '/engenheiro',
    component: () => import('layouts/MainLayout.vue'),
    meta: { requiresAuth: true, role: 'engenheiro' },
    children: [
      { path: 'obras', component: () => import('pages/engenheiro/MinhasObras.vue') },
      { path: 'obras/:id/dashboard', component: () => import('pages/ObraDashboard.vue') },
      { path: 'obras/:id/orcamento', component: () => import('pages/OrcamentoPage.vue') },
      { path: 'obras/:id/cronograma', component: () => import('pages/CronogramaPage.vue') },
      { path: 'obras/:id/diarios', component: () => import('pages/DiariosList.vue') },
      { path: 'obras/:id/diarios/:diarioId', component: () => import('pages/DiarioDetalhe.vue') },
      { path: 'obras/:id/galeria', component: () => import('pages/GaleriaPage.vue') },
      { path: 'obras/:id/medicoes', component: () => import('pages/MedicoesList.vue') },
      { path: 'obras/:id/medicoes/:medicaoId', component: () => import('pages/MedicaoDetalhe.vue') },
      { path: 'obras/:id/vistorias', component: () => import('pages/VistoriasList.vue') },
      { path: 'obras/:id/vistorias/nova', component: () => import('pages/VistoriaForm.vue') },
      { path: 'obras/:id/documentos', component: () => import('pages/DocumentosObra.vue') },
      { path: 'obras/:id/mensagens', component: () => import('pages/MensagensObraPage.vue') },
      { path: 'auditoria', component: () => import('pages/AuditoriaPage.vue') },
    ]
  },

  // Páginas da Empresa
  {
    path: '/empresa',
    component: () => import('layouts/MainLayout.vue'),
    meta: { requiresAuth: true, role: 'empresa' },
    children: [
      { path: 'obras', component: () => import('pages/empresa/MinhasObras.vue') },
      { path: 'obras/:id/dashboard', component: () => import('pages/ObraDashboard.vue') },
      { path: 'obras/:id/orcamento', component: () => import('pages/OrcamentoPage.vue') },
      { path: 'obras/:id/cronograma', component: () => import('pages/CronogramaPage.vue') },
      { path: 'obras/:id/diarios', component: () => import('pages/DiariosList.vue') },
      { path: 'obras/:id/diarios/publicar', component: () => import('pages/empresa/DiarioPublicar.vue') },
      { path: 'obras/:id/diarios/:diarioId', component: () => import('pages/DiarioDetalhe.vue') },
      { path: 'obras/:id/diarios/:diarioId/editar', component: () => import('pages/empresa/DiarioPublicar.vue') },
      { path: 'obras/:id/galeria', component: () => import('pages/GaleriaPage.vue') },
      { path: 'obras/:id/medicoes', component: () => import('pages/MedicoesList.vue') },
      { path: 'obras/:id/medicoes/nova', component: () => import('pages/MedicaoForm.vue') },
      { path: 'obras/:id/medicoes/:medicaoId', component: () => import('pages/MedicaoDetalhe.vue') },
      { path: 'obras/:id/medicoes/:medicaoId/editar', component: () => import('pages/MedicaoForm.vue') },
      { path: 'obras/:id/vistorias', component: () => import('pages/VistoriasList.vue') },
      { path: 'obras/:id/documentos', component: () => import('pages/DocumentosObra.vue') },
      { path: 'obras/:id/mensagens', component: () => import('pages/MensagensObraPage.vue') },
      { path: 'diarios/publicar', component: () => import('pages/empresa/DiarioPublicar.vue') },
      { path: 'colaboradores', component: () => import('pages/ColaboradoresList.vue') },
      { path: 'equipe', component: () => import('pages/empresa/EquipePage.vue') },
    ]
  },

  // Notificações (todos os autenticados)
  {
    path: '/notificacoes',
    component: () => import('layouts/MainLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      { path: '', component: () => import('pages/NotificacoesPage.vue') }
    ]
  },

  // Atalho Geral
  {
    path: '/app/obras/:id/galeria',
    component: () => import('layouts/MainLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      { path: '', component: () => import('pages/GaleriaPage.vue') }
    ]
  },

  // 404 Not Found
  {
    path: '/:catchAll(.*)*',
    component: () => import('pages/ErrorNotFound.vue')
  }
]

export default routes
