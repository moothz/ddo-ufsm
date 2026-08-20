from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ObraViewSet, DocumentoObraViewSet

router = DefaultRouter()
router.register(r'obras', ObraViewSet, basename='obra')
router.register(r'documentos-obra', DocumentoObraViewSet, basename='documento-obra')

urlpatterns = [
    path('', include(router.urls)),
]
