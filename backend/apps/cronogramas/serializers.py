from rest_framework import serializers
from .models import Cronograma, ItemCronograma


class ItemCronogramaSerializer(serializers.ModelSerializer):
    class Meta:
        model = ItemCronograma
        fields = [
            'id',
            'codigo',
            'descricao',
            'data_inicio',
            'data_fim',
            'percentual',
            'valor_total',
            'ordem',
            'dados_mensais',
        ]


class CronogramaSerializer(serializers.ModelSerializer):
    itens = ItemCronogramaSerializer(many=True, read_only=True)
    arquivo_original_url = serializers.SerializerMethodField()
    total_itens = serializers.ReadOnlyField()

    class Meta:
        model = Cronograma
        fields = [
            'id',
            'obra',
            'arquivo_original',
            'arquivo_original_url',
            'totais_etapas',
            'total_itens',
            'itens',
            'importado_em',
            'atualizado_em',
        ]
        read_only_fields = ['id', 'obra', 'importado_em', 'atualizado_em']

    def get_arquivo_original_url(self, obj):
        if obj.arquivo_original:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.arquivo_original.url)
            return obj.arquivo_original.url
        return None
