from django.contrib import admin
from .models import Medicao, ItemMedicao, DocumentoMedicao


class ItemMedicaoInline(admin.TabularInline):
    model = ItemMedicao
    extra = 0
    fields = ('item_orcamento', 'quantidade')
    readonly_fields = ()


class DocumentoMedicaoInline(admin.TabularInline):
    model = DocumentoMedicao
    extra = 0
    readonly_fields = ('criado_em',)
    fields = ('arquivo', 'descricao', 'criado_em')


@admin.register(Medicao)
class MedicaoAdmin(admin.ModelAdmin):
    list_display = (
        'numero',
        'get_obra',
        'get_empresa',
        'status',
        'flag_retorno',
        'data_criacao',
        'data_aprovacao',
        'get_aprovada_por',
    )
    list_filter = ('status', 'flag_retorno', 'obra__status')
    search_fields = ('obra__id_obra', 'obra__nome', 'empresa__usuario__nome', 'numero')
    readonly_fields = ('numero', 'data_criacao', 'atualizado_em')
    inlines = [ItemMedicaoInline, DocumentoMedicaoInline]
    date_hierarchy = 'data_criacao'

    @admin.display(description='Obra', ordering='obra__id_obra')
    def get_obra(self, obj):
        return str(obj.obra)

    @admin.display(description='Empresa', ordering='empresa__usuario__nome')
    def get_empresa(self, obj):
        return obj.empresa.razao_social or obj.empresa.usuario.nome

    @admin.display(description='Aprovada por', ordering='aprovada_por__usuario__nome')
    def get_aprovada_por(self, obj):
        if obj.aprovada_por:
            return obj.aprovada_por.usuario.nome
        return '—'

    def get_readonly_fields(self, request, obj=None):
        """Impede edição de medições aprovadas (somente leitura no admin)."""
        if obj and obj.status == Medicao.STATUS_APROVADA:
            return list(self.readonly_fields) + [
                'status', 'justificativa_retorno', 'flag_retorno',
                'aprovada_por', 'data_aprovacao', 'empresa', 'obra',
            ]
        return self.readonly_fields
