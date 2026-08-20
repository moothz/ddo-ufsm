from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ObraViewSet, DocumentoObraViewSet
from .publico_views import PublicoObraListView, PublicoObraDetailView, PublicoObraFotosView

router = DefaultRouter()
router.register(r'obras', ObraViewSet, basename='obra')
router.register(r'documentos-obra', DocumentoObraViewSet, basename='documento-obra')

urlpatterns = [
    path('publico/obras/', PublicoObraListView.as_view(), name='publico-obras-list'),
    path('publico/obras/<int:id>/', PublicoObraDetailView.as_view(), name='publico-obras-detail'),
    path('publico/obras/<int:id>/fotos/', PublicoObraFotosView.as_view(), name='publico-obras-fotos'),
    path('', include(router.urls)),
]
