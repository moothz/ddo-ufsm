from rest_framework import serializers
from .models import Colaborador


class ObraSimplesColabSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    id_obra = serializers.CharField(read_only=True)
    nome = serializers.CharField(read_only=True)


class ColaboradorSerializer(serializers.ModelSerializer):
    empresa_nome = serializers.CharField(source='empresa.razao_social', read_only=True)
    obras_detalhes = ObraSimplesColabSerializer(source='obras', many=True, read_only=True)

    class Meta:
        model = Colaborador
        fields = [
            'id',
            'empresa',
            'empresa_nome',
            'nome',
            'cargo',
            'obras',
            'obras_detalhes',
            'ativo',
            'criado_em',
            'atualizado_em',
        ]
        read_only_fields = ['id', 'empresa', 'criado_em', 'atualizado_em']
