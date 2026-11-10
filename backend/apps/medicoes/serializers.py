from decimal import Decimal
from rest_framework import serializers
from .models import Medicao, ItemMedicao, DocumentoMedicao
from apps.orcamentos.models import ItemOrcamento


class ItemMedicaoSerializer(serializers.ModelSerializer):
    codigo_item = serializers.CharField(source='item_orcamento.codigo', read_only=True)
    descricao_item = serializers.CharField(source='item_orcamento.descricao', read_only=True)
    unidade_item = serializers.CharField(source='item_orcamento.unidade', read_only=True)
    quantidade_contratada = serializers.DecimalField(
        source='item_orcamento.quantidade_contratada',
        max_digits=15,
        decimal_places=4,
        read_only=True
    )
    valor_unitario_aplicado = serializers.DecimalField(
        max_digits=15,
        decimal_places=4,
        read_only=True
    )
    valor_total = serializers.DecimalField(
        max_digits=15,
        decimal_places=2,
        read_only=True
    )

    class Meta:
        model = ItemMedicao
        fields = [
            'id',
            'medicao',
            'item_orcamento',
            'codigo_item',
            'descricao_item',
            'unidade_item',
            'quantidade_contratada',
            'quantidade',
            'valor_unitario_aplicado',
            'valor_total',
        ]
        read_only_fields = ['id', 'medicao']


class DocumentoMedicaoSerializer(serializers.ModelSerializer):
    arquivo_url = serializers.SerializerMethodField()

    class Meta:
        model = DocumentoMedicao
        fields = [
            'id',
            'medicao',
            'arquivo',
            'arquivo_url',
            'descricao',
            'criado_em',
        ]
        read_only_fields = ['id', 'medicao', 'criado_em']

    def get_arquivo_url(self, obj):
        if obj.arquivo:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.arquivo.url)
            return obj.arquivo.url
        return None


class ItemMedicaoInputSerializer(serializers.Serializer):
    item_orcamento = serializers.PrimaryKeyRelatedField(queryset=ItemOrcamento.objects.all())
    quantidade = serializers.DecimalField(max_digits=15, decimal_places=4, min_value=Decimal('0.0000'))

    def validate_item_orcamento(self, value):
        if value.eh_item_pai:
            raise serializers.ValidationError(
                f"O item '{value.codigo} - {value.descricao}' é um título/subtítulo e não pode receber medição direta."
            )
        return value



class MedicaoSerializer(serializers.ModelSerializer):
    obra_id_formatado = serializers.CharField(source='obra.id_obra', read_only=True)
    obra_nome = serializers.CharField(source='obra.nome', read_only=True)
    empresa_nome = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    aprovada_por_nome = serializers.CharField(source='aprovada_por.usuario.nome', read_only=True, default=None)
    aprovada_por_siape = serializers.CharField(source='aprovada_por.siape', read_only=True, default=None)
    valor_total = serializers.SerializerMethodField()
    itens = ItemMedicaoSerializer(many=True, read_only=True)
    documentos = DocumentoMedicaoSerializer(many=True, read_only=True)
    total_itens = serializers.IntegerField(source='itens.count', read_only=True)
    vistoria_pre_medicao_data = serializers.SerializerMethodField()

    # Campo para recebimento de itens na criação/edição
    itens_dados = ItemMedicaoInputSerializer(many=True, write_only=True, required=False)

    class Meta:
        model = Medicao
        fields = [
            'id',
            'obra',
            'obra_id_formatado',
            'obra_nome',
            'empresa',
            'empresa_nome',
            'numero',
            'status',
            'status_display',
            'justificativa_retorno',
            'flag_retorno',
            'vistoria_pre_medicao',
            'vistoria_pre_medicao_data',
            'aprovada_por',
            'aprovada_por_nome',
            'aprovada_por_siape',
            'data_criacao',
            'atualizado_em',
            'data_aprovacao',
            'data_inicio',
            'data_fim',
            'valor_total',
            'itens',
            'documentos',
            'total_itens',
            'itens_dados',
        ]
        read_only_fields = [
            'id',
            'numero',
            'status',
            'justificativa_retorno',
            'flag_retorno',
            'aprovada_por',
            'data_criacao',
            'atualizado_em',
            'data_aprovacao',
            'empresa',
        ]

    def get_vistoria_pre_medicao_data(self, obj):
        if not obj.vistoria_pre_medicao:
            return None
        v = obj.vistoria_pre_medicao
        return {
            'id': v.id,
            'tipo': v.tipo,
            'status': v.status,
            'data_vistoria': v.data_vistoria,
            'engenheiro_nome': v.engenheiro.usuario.nome if v.engenheiro and v.engenheiro.usuario else '',
            'total_pareceres': v.pareceres.count(),
        }

    def get_empresa_nome(self, obj):
        if obj.empresa:
            return obj.empresa.razao_social or obj.empresa.usuario.nome
        return ''

    def get_valor_total(self, obj):
        return str(obj.valor_total)

    def create(self, validated_data):
        itens_dados = validated_data.pop('itens_dados', [])
        medicao = Medicao.objects.create(**validated_data)

        for item_data in itens_dados:
            ItemMedicao.objects.create(
                medicao=medicao,
                item_orcamento=item_data['item_orcamento'],
                quantidade=item_data['quantidade']
            )

        return medicao

    def update(self, instance, validated_data):
        itens_dados = validated_data.pop('itens_dados', None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if itens_dados is not None:
            # Atualiza itens da medição
            instance.itens.all().delete()
            for item_data in itens_dados:
                ItemMedicao.objects.create(
                    medicao=instance,
                    item_orcamento=item_data['item_orcamento'],
                    quantidade=item_data['quantidade']
                )

        return instance
