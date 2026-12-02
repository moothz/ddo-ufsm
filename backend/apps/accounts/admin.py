from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import Usuario, Engenheiro, Empresa


@admin.register(Usuario)
class UsuarioAdmin(BaseUserAdmin):
    list_display = ('nome', 'username', 'email', 'tipo', 'ativo', 'is_staff', 'criado_em')
    list_filter = ('tipo', 'ativo', 'is_staff', 'is_superuser')
    search_fields = ('nome', 'username', 'email')
    ordering = ('-criado_em',)

    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Informações Pessoais', {'fields': ('nome', 'email', 'tipo')}),
        ('Status e Permissões', {'fields': ('ativo', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Preferências de Notificação', {
            'fields': (
                'notif_medicao_retornada',
                'notif_medicao_aprovada',
                'notif_nova_vistoria',
                'notif_diario_visto',
                'notif_diario_comentado',
                'notif_alerta_diario',
                'notif_nova_medicao',
                'notif_novo_diario',
                'notif_somente_obras_vinculadas',
            )
        }),
        ('Datas Importantes', {'fields': ('last_login', 'criado_em', 'atualizado_em')}),
    )
    readonly_fields = ('criado_em', 'atualizado_em', 'last_login')

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'nome', 'email', 'tipo', 'password', 'ativo', 'is_staff', 'is_superuser'),
        }),
    )


@admin.register(Engenheiro)
class EngenheiroAdmin(admin.ModelAdmin):
    list_display = ('get_nome', 'siape', 'get_email', 'get_ativo', 'criado_em')
    search_fields = ('usuario__nome', 'usuario__email', 'siape')
    list_filter = ('usuario__ativo',)
    readonly_fields = ('criado_em', 'atualizado_em')

    @admin.display(description='Nome', ordering='usuario__nome')
    def get_nome(self, obj):
        return obj.usuario.nome

    @admin.display(description='E-mail', ordering='usuario__email')
    def get_email(self, obj):
        return obj.usuario.email

    @admin.display(description='Ativo', boolean=True, ordering='usuario__ativo')
    def get_ativo(self, obj):
        return obj.usuario.ativo


@admin.register(Empresa)
class EmpresaAdmin(admin.ModelAdmin):
    list_display = ('get_nome', 'cnpj', 'razao_social', 'get_email', 'get_ativo', 'criado_em')
    search_fields = ('usuario__nome', 'usuario__email', 'cnpj', 'razao_social')
    list_filter = ('usuario__ativo',)
    readonly_fields = ('criado_em', 'atualizado_em')

    @admin.display(description='Nome', ordering='usuario__nome')
    def get_nome(self, obj):
        return obj.usuario.nome

    @admin.display(description='E-mail', ordering='usuario__email')
    def get_email(self, obj):
        return obj.usuario.email

    @admin.display(description='Ativo', boolean=True, ordering='usuario__ativo')
    def get_ativo(self, obj):
        return obj.usuario.ativo
