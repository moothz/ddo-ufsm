from rest_framework import serializers
from .models import Notificacao


class NotificacaoSerializer(serializers.ModelSerializer):
    tipo_display = serializers.CharField(source='get_tipo_display', read_only=True)

    class Meta:
        model = Notificacao
        fields = [
            'id',
            'tipo',
            'tipo_display',
            'titulo',
            'mensagem',
            'link',
            'lida',
            'criado_em',
        ]
        read_only_fields = ['id', 'tipo', 'titulo', 'mensagem', 'link', 'criado_em']


class ConfiguracaoSistemaSerializer(serializers.ModelSerializer):
    class Meta:
        from .models import ConfiguracaoSistema
        model = ConfiguracaoSistema
        fields = [
            'email_notificacoes_ativas',
            'email_cadastro_empresa_ativo',
            'email_alerta_diarios_ativo',
            'limiar_alerta_padrao_dias',
            'copa_email_remetente',
            'atualizado_em',
        ]
        read_only_fields = ['atualizado_em']
