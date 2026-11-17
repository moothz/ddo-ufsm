from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    ObraOrcamentosListCreateView,
    OrcamentoDetailView,
    ObraOrcamentoView,
    ObraOrcamentoImportarView,
    ObraOrcamentoReajusteView,
    ObraReajusteDemonstrativoView,
    ObraOrcamentoResumoView,
    ItemOrcamentoViewSet,
)

router = DefaultRouter()
router.register(r'orcamentos/itens', ItemOrcamentoViewSet, basename='item-orcamento')

urlpatterns = [
    path('obras/<int:obra_id>/orcamentos/', ObraOrcamentosListCreateView.as_view(), name='obra-orcamentos-list'),
    path('orcamentos/<int:orcamento_id>/', OrcamentoDetailView.as_view(), name='orcamento-detail'),
    path('obras/<int:obra_id>/orcamento/', ObraOrcamentoView.as_view(), name='obra-orcamento'),
    path('obras/<int:obra_id>/orcamento/importar/', ObraOrcamentoImportarView.as_view(), name='obra-orcamento-importar'),
    path('obras/<int:obra_id>/orcamento/reajuste/', ObraOrcamentoReajusteView.as_view(), name='obra-orcamento-reajuste'),
    path('obras/<int:obra_id>/orcamento/reajuste-demonstrativo/', ObraReajusteDemonstrativoView.as_view(), name='obra-orcamento-reajuste-demonstrativo'),
    path('obras/<int:obra_id>/orcamento/resumo/', ObraOrcamentoResumoView.as_view(), name='obra-orcamento-resumo'),
    path('', include(router.urls)),
]
