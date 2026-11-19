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
    respostas_rapidas_diario = serializers.ListField(
        child=serializers.CharField(max_length=300, allow_blank=False),
        required=False,
        allow_empty=True,
    )

    class Meta:
        from .models import ConfiguracaoSistema
        model = ConfiguracaoSistema
        fields = [
            'email_notificacoes_ativas',
            'email_cadastro_empresa_ativo',
            'email_alerta_diarios_ativo',
            'limiar_alerta_padrao_dias',
            'copa_email_remetente',
            'respostas_rapidas_diario',
            'atualizado_em',
        ]
        read_only_fields = ['atualizado_em']

    def validate_respostas_rapidas_diario(self, value):
        if len(value) > 20:
            raise serializers.ValidationError('Informe no máximo 20 botões de resposta rápida.')
        limpas = []
        vistas = set()
        for item in value:
            texto = str(item or '').strip()
            if not texto:
                continue
            if texto.lower() not in vistas:
                vistas.add(texto.lower())
                limpas.append(texto)
        return limpas
