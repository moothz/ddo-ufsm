from django.contrib import admin
from .models import Orcamento, ItemOrcamento


class ItemOrcamentoInline(admin.TabularInline):
    model = ItemOrcamento
    extra = 0
    fields = ('codigo', 'codigo_composicao', 'descricao', 'unidade', 'quantidade_contratada', 'valor_unitario', 'eh_item_pai')
    ordering = ('ordem', 'id')


@admin.register(Orcamento)
class OrcamentoAdmin(admin.ModelAdmin):
    list_display = ('id', 'get_obra', 'reajuste_percentual', 'reajuste_data_base', 'importado_em')
    search_fields = ('obra__id_obra', 'obra__nome')
    inlines = [ItemOrcamentoInline]

    @admin.display(description='Obra')
    def get_obra(self, obj):
        return obj.obra.id_obra


@admin.register(ItemOrcamento)
class ItemOrcamentoAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'get_obra', 'descricao_curta', 'unidade', 'quantidade_contratada', 'valor_unitario', 'eh_item_pai')
    list_filter = ('eh_item_pai', 'orcamento__obra')
    search_fields = ('codigo', 'codigo_composicao', 'descricao', 'orcamento__obra__id_obra')
    ordering = ('orcamento', 'ordem', 'id')

    @admin.display(description='Obra')
    def get_obra(self, obj):
        return obj.orcamento.obra.id_obra

    @admin.display(description='Descrição')
    def descricao_curta(self, obj):
        return obj.descricao[:60]
