from django.contrib import admin
from .models import Obra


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
        'previsao_termino',
        'criado_em'
    )
    list_filter = ('status', 'data_inicio', 'previsao_termino')
    search_fields = ('id_obra', 'nome', 'numero_contrato', 'numero_processo', 'objeto_contratado', 'empresa__usuario__nome', 'cnpj_empresa')
    filter_horizontal = ('engenheiros',)
    readonly_fields = ('criado_em', 'atualizado_em')

    @admin.display(description='Empresa', ordering='empresa__usuario__nome')
    def get_empresa(self, obj):
        return obj.empresa.usuario.nome
