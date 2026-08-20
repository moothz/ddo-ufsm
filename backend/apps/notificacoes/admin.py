from django.contrib import admin
from .models import Notificacao


@admin.register(Notificacao)
class NotificacaoAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'get_destinatario', 'tipo', 'lida', 'criado_em')
    list_filter = ('tipo', 'lida', 'criado_em')
    search_fields = ('titulo', 'mensagem', 'destinatario__nome')
    readonly_fields = ('criado_em', 'atualizado_em')
    actions = ['marcar_como_lidas', 'marcar_como_nao_lidas']
    date_hierarchy = 'criado_em'

    @admin.display(description='Destinatário', ordering='destinatario__nome')
    def get_destinatario(self, obj):
        return obj.destinatario.nome

    @admin.action(description='Marcar notificações selecionadas como lidas')
    def marcar_como_lidas(self, request, queryset):
        count = queryset.update(lida=True)
        self.message_user(request, f'{count} notificação(ões) marcada(s) como lida(s).')

    @admin.action(description='Marcar notificações selecionadas como não lidas')
    def marcar_como_nao_lidas(self, request, queryset):
        count = queryset.update(lida=False)
        self.message_user(request, f'{count} notificação(ões) marcada(s) como não lida(s).')
