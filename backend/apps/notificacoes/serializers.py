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
