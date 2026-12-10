from django.contrib import admin
from .models import Obra, AditivoPrazo, AditivoValor


class AditivoPrazoInline(admin.TabularInline):
    model = AditivoPrazo
    extra = 0
    fields = ('ordem', 'dias', 'data_aditivo', 'descricao')


class AditivoValorInline(admin.TabularInline):
    model = AditivoValor
    extra = 0
    fields = ('ordem', 'valor', 'data_aditivo', 'descricao')


@admin.register(Obra)
class ObraAdmin(admin.ModelAdmin):
    list_display = (
        'id_obra',
        'nome',
        'numero_contrato',
        'get_empresa',
        'status',
        'quantidade',
        'unidade',
        'valor_contrato',
        'data_inicio',
        'prazo_dias',
        'previsao_termino',
        'criado_em'
    )
    list_filter = ('status', 'data_inicio', 'previsao_termino')
    search_fields = ('id_obra', 'nome', 'numero_contrato', 'numero_processo', 'objeto_contratado', 'empresa__usuario__nome', 'cnpj_empresa')
    filter_horizontal = ('engenheiros',)
    readonly_fields = ('criado_em', 'atualizado_em')
    inlines = (AditivoPrazoInline, AditivoValorInline)

    @admin.display(description='Empresa', ordering='empresa__usuario__nome')
    def get_empresa(self, obj):
        return obj.empresa.usuario.nome
