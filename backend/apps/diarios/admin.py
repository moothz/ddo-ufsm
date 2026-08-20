from django.contrib import admin
from .models import Diario, AnexoDiario, ComentarioDiario


class AnexoDiarioInline(admin.TabularInline):
    model = AnexoDiario
    extra = 0
    readonly_fields = ('criado_em',)
    fields = ('tipo', 'arquivo', 'legenda', 'publico', 'ordem', 'criado_em')


class ComentarioDiarioInline(admin.TabularInline):
    model = ComentarioDiario
    extra = 0
    readonly_fields = ('criado_em',)
    fields = ('engenheiro', 'texto', 'criado_em')


@admin.register(Diario)
class DiarioAdmin(admin.ModelAdmin):
    list_display = ('id', 'get_obra', 'get_empresa', 'data_publicacao', 'get_visto', 'data_visto')
    list_filter = ('obra__status', 'data_publicacao')
    search_fields = ('obra__id_obra', 'obra__nome', 'empresa__usuario__nome', 'descricao')
    readonly_fields = ('data_publicacao', 'atualizado_em')
    inlines = [AnexoDiarioInline, ComentarioDiarioInline]
    date_hierarchy = 'data_publicacao'

    @admin.display(description='Obra', ordering='obra__id_obra')
    def get_obra(self, obj):
        return str(obj.obra)

    @admin.display(description='Empresa', ordering='empresa__usuario__nome')
    def get_empresa(self, obj):
        return obj.empresa.razao_social or obj.empresa.usuario.nome

    @admin.display(description='Visto por', ordering='visto_por__usuario__nome')
    def get_visto(self, obj):
        if obj.visto_por:
            return obj.visto_por.usuario.nome
        return '—'


@admin.register(AnexoDiario)
class AnexoDiarioAdmin(admin.ModelAdmin):
    list_display = ('id', 'diario', 'tipo', 'legenda', 'publico', 'criado_em')
    list_filter = ('tipo', 'publico')
    search_fields = ('diario__obra__id_obra', 'legenda')
    readonly_fields = ('criado_em',)
