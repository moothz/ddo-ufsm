from django.contrib import admin
from .models import Vistoria, FotoVistoria


class FotoVistoriaInline(admin.TabularInline):
    model = FotoVistoria
    extra = 0
    fields = ('arquivo', 'legenda', 'publico', 'ordem')


@admin.register(Vistoria)
class VistoriaAdmin(admin.ModelAdmin):
    list_display = ('id', 'get_obra', 'get_engenheiro', 'data_vistoria', 'get_clima')
    list_filter = ('obra__status', 'data_vistoria')
    search_fields = ('obra__id_obra', 'obra__nome', 'engenheiro__usuario__nome', 'descricao')
    readonly_fields = ('data_vistoria',)
    inlines = [FotoVistoriaInline]
    date_hierarchy = 'data_vistoria'

    @admin.display(description='Obra', ordering='obra__id_obra')
    def get_obra(self, obj):
        return str(obj.obra)

    @admin.display(description='Engenheiro', ordering='engenheiro__usuario__nome')
    def get_engenheiro(self, obj):
        return obj.engenheiro.usuario.nome

    @admin.display(description='Clima')
    def get_clima(self, obj):
        if isinstance(obj.clima, list):
            return ', '.join(obj.clima) if obj.clima else '—'
        return str(obj.clima) if obj.clima else '—'
