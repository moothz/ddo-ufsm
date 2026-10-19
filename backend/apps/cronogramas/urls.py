from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    CronogramaObraView,
    DownloadCronogramaView,
    ImportarCronogramaView,
    ItemCronogramaViewSet,
)

router = DefaultRouter()
router.register(r'itens-cronograma', ItemCronogramaViewSet, basename='item-cronograma')

urlpatterns = [
    path('obras/<int:id>/cronograma/', CronogramaObraView.as_view(), name='cronograma-obra'),
    path('obras/<int:id>/cronograma/download/', DownloadCronogramaView.as_view(), name='cronograma-download'),
    path('obras/<int:id>/cronograma/importar/', ImportarCronogramaView.as_view(), name='cronograma-importar'),
    path('', include(router.urls)),
]

