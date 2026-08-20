from rest_framework import serializers
from .models import Colaborador


class ColaboradorSerializer(serializers.ModelSerializer):
    empresa_nome = serializers.CharField(source='empresa.razao_social', read_only=True)

    class Meta:
        model = Colaborador
        fields = [
            'id',
            'empresa',
            'empresa_nome',
            'nome',
            'cargo',
            'ativo',
            'criado_em',
            'atualizado_em',
        ]
        read_only_fields = ['id', 'empresa', 'criado_em', 'atualizado_em']
