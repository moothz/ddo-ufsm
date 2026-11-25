from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ObraViewSet, PastaDocumentoViewSet, DocumentoObraViewSet, MensagemObraViewSet
from .publico_views import (
    PublicoObraListView,
    PublicoObraDetailView,
    PublicoObraFotosView,
    PublicoObraDiariosView,
    PublicoDocumentoDownloadView,
    PublicoDocumentosZipDownloadView,
)

router = DefaultRouter()
router.register(r'obras', ObraViewSet, basename='obra')
router.register(r'pastas-documento', PastaDocumentoViewSet, basename='pasta-documento')
router.register(r'documentos-obra', DocumentoObraViewSet, basename='documento-obra')
router.register(r'mensagens-obra', MensagemObraViewSet, basename='mensagem-obra')

urlpatterns = [
    path('publico/obras/', PublicoObraListView.as_view(), name='publico-obras-list'),
    path('publico/obras/<int:id>/', PublicoObraDetailView.as_view(), name='publico-obras-detail'),
    path('publico/obras/<int:id>/fotos/', PublicoObraFotosView.as_view(), name='publico-obras-fotos'),
    path('publico/obras/<int:id>/diarios/', PublicoObraDiariosView.as_view(), name='publico-obras-diarios'),
    path('publico/obras/<int:id>/documentos/<int:doc_id>/download/', PublicoDocumentoDownloadView.as_view(), name='publico-documento-download'),
    path('publico/obras/<int:id>/documentos/download-zip/', PublicoDocumentosZipDownloadView.as_view(), name='publico-documentos-zip-download'),
    path('', include(router.urls)),
]

