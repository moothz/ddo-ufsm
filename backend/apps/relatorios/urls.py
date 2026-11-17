from django.urls import path
from .views import (
    RelatorioDiarioObraView,
    RelatorioMedicoesView,
    RelatorioOrcamentoAcumuladoView,
    RelatorioReajusteDemonstrativoView,
    RelatorioVistoriaView,
)

urlpatterns = [
    path('obras/<int:id>/relatorios/diario-obras/', RelatorioDiarioObraView.as_view(), name='relatorio-diario-obras'),
    path('obras/<int:id>/relatorios/medicoes/', RelatorioMedicoesView.as_view(), name='relatorio-medicoes'),
    path('obras/<int:id>/relatorios/orcamento/', RelatorioOrcamentoAcumuladoView.as_view(), name='relatorio-orcamento'),
    path('obras/<int:id>/relatorios/reajuste/', RelatorioReajusteDemonstrativoView.as_view(), name='relatorio-reajuste'),
    path('vistorias/<int:id>/relatorios/', RelatorioVistoriaView.as_view(), name='relatorio-vistoria'),
]
