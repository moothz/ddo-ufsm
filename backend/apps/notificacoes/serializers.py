import json
import os
import re
from django.conf import settings
from rest_framework import serializers
from .models import Notificacao, ConfiguracaoSistema


def _validate_logo_instituicao(file_obj):
    if not file_obj:
        return file_obj
    max_mb = getattr(settings, 'MAX_UPLOAD_SIZE_MB', 50)
    if file_obj.size > max_mb * 1024 * 1024:
        raise serializers.ValidationError(f'A logo excede o tamanho máximo de {max_mb}MB.')
    ext = os.path.splitext(getattr(file_obj, 'name', '') or '')[1].lower()
    allowed_exts = {'.png', '.jpg', '.jpeg', '.webp', '.gif', '.svg'}
    content_type = getattr(file_obj, 'content_type', '') or ''
    if ext not in allowed_exts and not content_type.startswith('image/'):
        raise serializers.ValidationError('Envie uma imagem válida para a logo (PNG, JPG, WEBP, GIF ou SVG).')
    return file_obj


class NotificacaoSerializer(serializers.ModelSerializer):
    tipo_display = serializers.CharField(source='get_tipo_display', read_only=True)

    class Meta:
        model = Notificacao
        fields = [
            'id',
            'obra',
            'tipo',
            'tipo_display',
            'titulo',
            'mensagem',
            'link',
            'lida',
            'criado_em',
        ]
        read_only_fields = ['id', 'obra', 'tipo', 'titulo', 'mensagem', 'link', 'criado_em']


class ConfiguracaoSistemaSerializer(serializers.ModelSerializer):
    respostas_rapidas_diario = serializers.JSONField(required=False)
    copa_email_remetente = serializers.EmailField(required=False, allow_blank=True)
    logo = serializers.FileField(write_only=True, required=False, allow_null=True)
    logo_url = serializers.SerializerMethodField()
    remover_logo = serializers.BooleanField(write_only=True, required=False, default=False)

    class Meta:
        model = ConfiguracaoSistema
        fields = [
            'instituicao_nome',
            'instituicao_sigla',
            'orgao_nome',
            'orgao_sigla',
            'setor_nome',
            'campus_padrao',
            'cor_primaria',
            'logo',
            'logo_url',
            'remover_logo',
            'email_notificacoes_ativas',
            'email_cadastro_empresa_ativo',
            'email_alerta_diarios_ativo',
            'limiar_alerta_padrao_dias',
            'copa_email_remetente',
            'respostas_rapidas_diario',
            'atualizado_em',
        ]
        read_only_fields = ['logo_url', 'atualizado_em']

    def get_logo_url(self, obj):
        return obj.get_logo_url(request=self.context.get('request'))

    def validate_logo(self, value):
        return _validate_logo_instituicao(value)

    def validate_cor_primaria(self, value):
        cor = str(value or '').strip()
        if not cor:
            return '#21376b'
        if not re.match(r'^#[0-9a-fA-F]{6}$', cor):
            raise serializers.ValidationError('Informe uma cor hexadecimal válida no formato #RRGGBB (ex: #21376b).')
        return cor.lower()

    def validate_respostas_rapidas_diario(self, value):
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            try:
                value = json.loads(stripped)
            except (ValueError, TypeError):
                raise serializers.ValidationError('Formato inválido para lista de respostas rápidas.')
        if not isinstance(value, list):
            raise serializers.ValidationError('Respostas rápidas devem ser enviadas como lista.')
        if len(value) > 20:
            raise serializers.ValidationError('Informe no máximo 20 botões de resposta rápida.')
        limpas = []
        vistas = set()
        for item in value:
            texto = str(item or '').strip()
            if not texto:
                continue
            if len(texto) > 300:
                raise serializers.ValidationError('Cada resposta rápida deve ter no máximo 300 caracteres.')
            if texto.lower() not in vistas:
                vistas.add(texto.lower())
                limpas.append(texto)
        return limpas

    def update(self, instance, validated_data):
        remover_logo = validated_data.pop('remover_logo', False)
        logo = validated_data.pop('logo', serializers.empty)

        for attr, val in validated_data.items():
            setattr(instance, attr, val)

        if remover_logo:
            instance.logo = None
        elif logo is not serializers.empty and logo is not None:
            instance.logo = logo

        instance.save()
        return instance
