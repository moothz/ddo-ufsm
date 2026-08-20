from rest_framework import serializers
from .models import Vistoria, FotoVistoria


class FotoVistoriaSerializer(serializers.ModelSerializer):
    arquivo_url = serializers.SerializerMethodField()

    class Meta:
        model = FotoVistoria
        fields = [
            'id',
            'vistoria',
            'arquivo',
            'arquivo_url',
            'legenda',
            'publico',
            'ordem',
            'criado_em',
        ]
        read_only_fields = ['id', 'criado_em']

    def get_arquivo_url(self, obj):
        if obj.arquivo:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.arquivo.url)
            return obj.arquivo.url
        return None


class VistoriaSerializer(serializers.ModelSerializer):
    obra_id_formatado = serializers.CharField(source='obra.id_obra', read_only=True)
    obra_nome = serializers.CharField(source='obra.nome', read_only=True)
    engenheiro_nome = serializers.CharField(source='engenheiro.usuario.nome', read_only=True, default=None)
    engenheiro_siape = serializers.CharField(source='engenheiro.siape', read_only=True, default=None)
    fotos = FotoVistoriaSerializer(many=True, read_only=True)
    total_fotos = serializers.IntegerField(source='fotos.count', read_only=True)

    class Meta:
        model = Vistoria
        fields = [
            'id',
            'obra',
            'obra_id_formatado',
            'obra_nome',
            'engenheiro',
            'engenheiro_nome',
            'engenheiro_siape',
            'descricao',
            'clima',
            'data_vistoria',
            'atualizado_em',
            'fotos',
            'total_fotos',
        ]
        read_only_fields = [
            'id',
            'engenheiro',
            'data_vistoria',
            'atualizado_em',
        ]
