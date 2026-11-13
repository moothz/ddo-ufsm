from decimal import Decimal
from rest_framework import serializers
from .models import Medicao, ItemMedicao, DocumentoMedicao
from .services import obter_valor_total_obra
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
    valor_total_obra = serializers.SerializerMethodField()
    percentual_obra = serializers.SerializerMethodField()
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
            'valor_total_obra',
            'percentual_obra',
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
            'vistoria_pre_medicao',
            'aprovada_por',
            'data_criacao',
            'atualizado_em',
            'data_aprovacao',
            'empresa',
        ]

    def _get_valor_total_obra_cached(self, obra):
        if not hasattr(self, '_obra_totais'):
            self._obra_totais = {}
        if obra.id not in self._obra_totais:
            self._obra_totais[obra.id] = obter_valor_total_obra(obra)
        return self._obra_totais[obra.id]

    def get_vistoria_pre_medicao_data(self, obj):
        if not obj.vistoria_pre_medicao:
            return None
        v = obj.vistoria_pre_medicao
        fiscais_obra = v.obra.engenheiros.select_related('usuario').all()
        pareceres_qs = v.pareceres.select_related('engenheiro__usuario').all()
        parecer_eng_ids = {p.engenheiro_id for p in pareceres_qs}
        fiscais_pendentes = [
            {
                'id': eng.id,
                'nome': eng.usuario.nome if eng.usuario else '',
                'siape': eng.siape,
                'cargo': eng.cargo or 'Fiscal',
            }
            for eng in fiscais_obra if eng.id not in parecer_eng_ids
        ]
        pareceres_list = [
            {
                'id': p.id,
                'engenheiro': p.engenheiro_id,
                'engenheiro_nome': p.engenheiro.usuario.nome if p.engenheiro and p.engenheiro.usuario else '',
                'engenheiro_siape': p.engenheiro.siape if p.engenheiro else '',
                'engenheiro_cargo': p.engenheiro.cargo if p.engenheiro else 'Fiscal',
                'descricao': p.descricao,
                'criado_em': p.criado_em,
            }
            for p in pareceres_qs
        ]
        return {
            'id': v.id,
            'tipo': v.tipo,
            'status': v.status,
            'status_display': v.get_status_display(),
            'data_vistoria': v.data_vistoria,
            'engenheiro_nome': v.engenheiro.usuario.nome if v.engenheiro and v.engenheiro.usuario else '',
            'total_pareceres': len(pareceres_list),
            'fiscais_pendentes': fiscais_pendentes,
            'pareceres': pareceres_list,
        }

    def get_empresa_nome(self, obj):
        if obj.empresa:
            return obj.empresa.razao_social or obj.empresa.usuario.nome
        return ''

    def get_valor_total(self, obj):
        return str(obj.valor_total)

    def get_valor_total_obra(self, obj):
        return str(round(self._get_valor_total_obra_cached(obj.obra), 2))

    def get_percentual_obra(self, obj):
        total_obra = self._get_valor_total_obra_cached(obj.obra)
        if total_obra <= Decimal('0.00'):
            return 0.0
        total_medicao = Decimal(str(obj.valor_total))
        return float(round((total_medicao / total_obra) * Decimal('100.0'), 2))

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
