from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import EngenheiroViewSet, EmpresaViewSet

router = DefaultRouter()
router.register(r'engenheiros', EngenheiroViewSet, basename='engenheiro')
router.register(r'empresas', EmpresaViewSet, basename='empresa')

urlpatterns = [
    path('', include(router.urls)),
]
