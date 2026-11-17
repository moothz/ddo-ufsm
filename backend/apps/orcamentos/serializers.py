from decimal import Decimal
import datetime
from rest_framework import serializers
from .models import Orcamento, ItemOrcamento


class ItemOrcamentoSerializer(serializers.ModelSerializer):
    valor_unitario_reajustado = serializers.SerializerMethodField()
    valor_total_base = serializers.SerializerMethodField()
    valor_total_reajustado = serializers.SerializerMethodField()
    item_pai_codigo = serializers.CharField(source='item_pai.codigo', read_only=True)

    class Meta:
        model = ItemOrcamento
        fields = [
            'id',
            'orcamento',
            'codigo',
            'codigo_composicao',
            'banco',
            'descricao',
            'unidade',
            'quantidade_contratada',
            'valor_unitario',
            'valor_unitario_reajustado',
            'valor_unitario_mo',
            'valor_unitario_mat',
            'bdi',
            'eh_item_pai',
            'item_pai',
            'item_pai_codigo',
            'ordem',
            'valor_total_base',
            'valor_total_reajustado',
        ]
        read_only_fields = ['id', 'orcamento', 'item_pai_codigo']

    def get_valor_unitario_reajustado(self, obj):
        return float(obj.valor_unitario_reajustado)

    def get_valor_total_base(self, obj):
        return float(obj.valor_total_base)

    def get_valor_total_reajustado(self, obj):
        return float(obj.valor_total_reajustado)


class ItemOrcamentoUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ItemOrcamento
        fields = [
            'codigo',
            'codigo_composicao',
            'banco',
            'descricao',
            'unidade',
            'quantidade_contratada',
            'valor_unitario',
            'valor_unitario_mo',
            'valor_unitario_mat',
            'bdi',
            'eh_item_pai',
            'ordem',
        ]


class OrcamentoSerializer(serializers.ModelSerializer):
    itens = ItemOrcamentoSerializer(many=True, read_only=True)
    obra_id_obra = serializers.CharField(source='obra.id_obra', read_only=True)
    obra_nome = serializers.CharField(source='obra.nome', read_only=True)
    tipo_display = serializers.CharField(source='get_tipo_display', read_only=True)
    titulo_exibicao = serializers.CharField(read_only=True)
    reajuste_ativo = serializers.BooleanField(read_only=True)
    valor_total_base = serializers.SerializerMethodField()
    valor_total_reajustado = serializers.SerializerMethodField()
    total_itens = serializers.SerializerMethodField()
    arquivo_original_url = serializers.SerializerMethodField()

    class Meta:
        model = Orcamento
        fields = [
            'id',
            'obra',
            'obra_id_obra',
            'obra_nome',
            'tipo',
            'tipo_display',
            'numero_aditivo',
            'titulo',
            'titulo_exibicao',
            'reajuste_percentual',
            'reajuste_data_base',
            'reajuste_valor_previsto',
            'reajuste_ativo',
            'arquivo_original',
            'arquivo_original_url',
            'importado_em',
            'atualizado_em',
            'valor_total_base',
            'valor_total_reajustado',
            'total_itens',
            'itens',
        ]
        read_only_fields = ['id', 'obra', 'importado_em', 'atualizado_em']

    def get_arquivo_original_url(self, obj):
        if obj.arquivo_original:
            try:
                return obj.arquivo_original.url
            except Exception:
                return None
        return None

    def get_total_itens(self, obj):
        return obj.itens.count()

    def get_valor_total_base(self, obj):
        # Soma exclusivamente os itens folha para evitar dupla contagem em hierarquias multinível (ex: 12 e 12.1)
        itens_folha = obj.itens.filter(eh_item_pai=False)
        if itens_folha.exists():
            return float(sum((f.valor_total_base for f in itens_folha), Decimal('0.0000')))
        itens_raiz = obj.itens.filter(item_pai__isnull=True)
        return float(sum((p.valor_total_base for p in itens_raiz), Decimal('0.0000')))

    def get_valor_total_reajustado(self, obj):
        itens_folha = obj.itens.filter(eh_item_pai=False)
        if itens_folha.exists():
            return float(sum((f.valor_total_reajustado for f in itens_folha), Decimal('0.0000')))
        itens_raiz = obj.itens.filter(item_pai__isnull=True)
        return float(sum((p.valor_total_reajustado for p in itens_raiz), Decimal('0.0000')))


class OrcamentoReajusteSerializer(serializers.Serializer):
    reajuste_percentual = serializers.DecimalField(max_digits=6, decimal_places=4, required=True)
    reajuste_data_base = serializers.DateField(required=False, allow_null=True)
    reajuste_valor_previsto = serializers.DecimalField(
        max_digits=15,
        decimal_places=2,
        required=False,
        min_value=Decimal('0.00')
    )

    def validate_reajuste_percentual(self, value):
        if value < 0:
            raise serializers.ValidationError("O percentual de reajuste não pode ser negativo.")
        return value


class OrcamentoResumoItemSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    codigo = serializers.CharField()
    descricao = serializers.CharField()
    unidade = serializers.CharField()
    quantidade_contratada = serializers.FloatField()
    valor_unitario_base = serializers.FloatField()
    valor_unitario_reajustado = serializers.FloatField()
    valor_total_contratado = serializers.FloatField()
    quantidade_acumulada_medicoes = serializers.FloatField()
    saldo_quantidade = serializers.FloatField()
    saldo_valor = serializers.FloatField()
