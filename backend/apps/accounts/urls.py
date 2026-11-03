from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import EngenheiroViewSet, EmpresaViewSet, EmpresaMembroViewSet

router = DefaultRouter()
router.register(r'engenheiros', EngenheiroViewSet, basename='engenheiro')
router.register(r'empresas', EmpresaViewSet, basename='empresa')
router.register(r'empresa/membros', EmpresaMembroViewSet, basename='empresa-membros')

urlpatterns = [
    path('', include(router.urls)),
]
