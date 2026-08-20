from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import DiarioViewSet, GaleriaObraViewSet

router = DefaultRouter()
router.register(r'diarios', DiarioViewSet, basename='diario')

urlpatterns = [
    path('obras/<int:obra_id>/galeria/', GaleriaObraViewSet.as_view({'get': 'list'}), name='obra-galeria'),
    path('obras/<str:obra_id>/galeria/', GaleriaObraViewSet.as_view({'get': 'list'}), name='obra-galeria-slug'),
    path('', include(router.urls)),
]
