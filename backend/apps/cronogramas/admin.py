from django.contrib import admin
from .models import Cronograma, ItemCronograma


class ItemCronogramaInline(admin.TabularInline):
    model = ItemCronograma
    extra = 0
    fields = ('codigo', 'descricao', 'data_inicio', 'data_fim', 'percentual', 'valor_total', 'ordem')
    ordering = ('ordem', 'id')


@admin.register(Cronograma)
class CronogramaAdmin(admin.ModelAdmin):
    list_display = ('id', 'get_obra', 'total_itens', 'importado_em', 'atualizado_em')
    search_fields = ('obra__id_obra', 'obra__nome')
    readonly_fields = ('importado_em', 'atualizado_em')
    inlines = [ItemCronogramaInline]

    @admin.display(description='Obra', ordering='obra__id_obra')
    def get_obra(self, obj):
        return obj.obra.id_obra

    @admin.display(description='Total de Itens')
    def total_itens(self, obj):
        return obj.itens.count()
