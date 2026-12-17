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
    tipo_medicao_display = serializers.CharField(source='get_tipo_medicao_display', read_only=True)
    orcamento_titulo = serializers.SerializerMethodField()
    orcamento_tipo = serializers.CharField(source='orcamento.tipo', read_only=True, default=None)
    orcamento_numero_aditivo = serializers.IntegerField(source='orcamento.numero_aditivo', read_only=True, default=None)
    medicao_referencia_numero = serializers.IntegerField(source='medicao_referencia.numero', read_only=True, default=None)
    medicao_referencia_tipo = serializers.CharField(source='medicao_referencia.tipo_medicao', read_only=True, default=None)
    valor_base_referencia = serializers.SerializerMethodField()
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
            'tipo_medicao',
            'tipo_medicao_display',
            'orcamento',
            'orcamento_titulo',
            'orcamento_tipo',
            'orcamento_numero_aditivo',
            'medicao_referencia',
            'medicao_referencia_numero',
            'medicao_referencia_tipo',
            'valor_base_referencia',
            'reajuste_percentual_aplicado',
            'valor_reajuste',
            'descricao_referencia',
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

    def _get_valor_total_referencia_cached(self, obj):
        if not hasattr(self, '_obra_totais'):
            self._obra_totais = {}
        if obj.tipo_medicao == Medicao.TIPO_REAJUSTE:
            orc_orig = getattr(obj.obra, 'orcamento', None)
            if orc_orig and orc_orig.reajuste_valor_previsto and orc_orig.reajuste_valor_previsto > Decimal('0.00'):
                return orc_orig.reajuste_valor_previsto
        key = (obj.obra_id, obj.orcamento_id if obj.tipo_medicao == Medicao.TIPO_ADITIVO else None)
        if key not in self._obra_totais:
            orc_alvo = obj.orcamento if obj.tipo_medicao == Medicao.TIPO_ADITIVO else None
            self._obra_totais[key] = obter_valor_total_obra(obj.obra, orcamento=orc_alvo)
        return self._obra_totais[key]

    def get_orcamento_titulo(self, obj):
        if obj.orcamento:
            return obj.orcamento.titulo_exibicao
        if obj.tipo_medicao == Medicao.TIPO_REAJUSTE:
            return 'Demonstrativo de Reajuste'
        return 'Orçamento Original'

    def get_valor_base_referencia(self, obj):
        if obj.tipo_medicao != Medicao.TIPO_REAJUSTE:
            return None
        if obj.medicao_referencia:
            return str(round(Decimal(str(obj.medicao_referencia.valor_total)), 2))
        pct = obj.reajuste_percentual_aplicado or Decimal('0.0000')
        if pct > Decimal('0.0000') and obj.valor_reajuste is not None:
            return str(round(Decimal(obj.valor_reajuste) / pct, 2))
        return '0.00'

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
        medicoes_vinc_list = [
            {
                'id': mv.id,
                'numero': mv.numero,
                'tipo_medicao': mv.tipo_medicao,
                'tipo_medicao_display': mv.get_tipo_medicao_display(),
                'orcamento_titulo': (
                    mv.orcamento.titulo_exibicao
                    if mv.orcamento
                    else ('Reajuste Contratual' if mv.tipo_medicao == Medicao.TIPO_REAJUSTE else 'Contrato Original')
                ),
                'status': mv.status,
                'status_display': mv.get_status_display(),
            }
            for mv in v.medicoes_vinculadas.select_related('orcamento').all().order_by('numero', 'id')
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
            'medicoes_vinculadas': medicoes_vinc_list,
        }

    def get_empresa_nome(self, obj):
        if obj.empresa:
            return obj.empresa.razao_social or obj.empresa.usuario.nome
        return ''

    def get_valor_total(self, obj):
        return str(obj.valor_total)

    def get_valor_total_obra(self, obj):
        return str(round(self._get_valor_total_referencia_cached(obj), 2))

    def get_percentual_obra(self, obj):
        total_ref = self._get_valor_total_referencia_cached(obj)
        if total_ref <= Decimal('0.00'):
            return 0.0
        total_medicao = Decimal(str(obj.valor_total))
        return float(round((total_medicao / total_ref) * Decimal('100.0'), 2))

    def validate(self, attrs):
        obra = attrs.get('obra') or (self.instance.obra if self.instance else None)
        tipo_medicao = attrs.get('tipo_medicao') or (
            self.instance.tipo_medicao if self.instance else Medicao.TIPO_CONTRATO
        )
        orcamento = attrs.get('orcamento') if 'orcamento' in attrs else (
            self.instance.orcamento if self.instance else None
        )
        medicao_referencia = attrs.get('medicao_referencia') if 'medicao_referencia' in attrs else (
            self.instance.medicao_referencia if self.instance else None
        )
        itens_dados = attrs.get('itens_dados')

        if tipo_medicao == Medicao.TIPO_ADITIVO:
            if not orcamento:
                raise serializers.ValidationError({
                    'orcamento': 'Selecione a planilha de termo aditivo correspondente a esta medição.'
                })
            if (obra and orcamento.obra_id != obra.id) or orcamento.tipo != 'aditivo':
                raise serializers.ValidationError({
                    'orcamento': 'A planilha selecionada deve ser um Termo Aditivo pertencente a esta obra.'
                })
        elif tipo_medicao == Medicao.TIPO_CONTRATO:
            if orcamento:
                if (obra and orcamento.obra_id != obra.id) or orcamento.tipo != 'original':
                    raise serializers.ValidationError({
                        'orcamento': 'A planilha selecionada deve ser o Orçamento Original desta obra.'
                    })
            elif obra:
                orc_orig = obra.orcamentos.filter(tipo='original').order_by('id').first()
                if orc_orig:
                    orcamento = orc_orig
                    attrs['orcamento'] = orc_orig
        elif tipo_medicao == Medicao.TIPO_REAJUSTE:
            if medicao_referencia:
                if obra and medicao_referencia.obra_id != obra.id:
                    raise serializers.ValidationError({
                        'medicao_referencia': 'A medição de referência não pertence a esta obra.'
                    })
                if medicao_referencia.tipo_medicao == Medicao.TIPO_REAJUSTE:
                    raise serializers.ValidationError({
                        'medicao_referencia': 'Não é possível calcular reajuste sobre outra medição de reajuste.'
                    })
                pct = attrs.get('reajuste_percentual_aplicado')
                if pct is None and self.instance:
                    pct = self.instance.reajuste_percentual_aplicado
                if pct is None and obra:
                    orc_orig = getattr(obra, 'orcamento', None)
                    pct = orc_orig.reajuste_percentual if orc_orig else Decimal('0.0000')
                pct = pct if pct is not None else Decimal('0.0000')
                attrs['reajuste_percentual_aplicado'] = pct

                if 'valor_reajuste' not in attrs or attrs.get('valor_reajuste') is None:
                    attrs['valor_reajuste'] = round(
                        Decimal(str(medicao_referencia.valor_total)) * Decimal(str(pct)),
                        2,
                    )
                if not attrs.get('data_inicio') and not (self.instance and self.instance.data_inicio):
                    attrs['data_inicio'] = medicao_referencia.data_inicio
                if not attrs.get('data_fim') and not (self.instance and self.instance.data_fim):
                    attrs['data_fim'] = medicao_referencia.data_fim
                if not attrs.get('descricao_referencia') and not (self.instance and self.instance.descricao_referencia):
                    plan_label = (
                        medicao_referencia.orcamento.titulo_exibicao
                        if medicao_referencia.orcamento
                        else 'Contrato'
                    )
                    attrs['descricao_referencia'] = f"MEDIÇÃO {medicao_referencia.numero:02d} ({plan_label})"
            else:
                val = attrs.get('valor_reajuste') if 'valor_reajuste' in attrs else (
                    self.instance.valor_reajuste if self.instance else None
                )
                if val is None or Decimal(str(val)) <= Decimal('0.00'):
                    raise serializers.ValidationError({
                        'erro': 'Selecione uma medição de referência ou informe o valor do reajuste.'
                    })

        if itens_dados is not None and tipo_medicao != Medicao.TIPO_REAJUSTE:
            for it_data in itens_dados:
                item_orc = it_data['item_orcamento']
                if obra and item_orc.orcamento.obra_id != obra.id:
                    raise serializers.ValidationError({
                        'itens_dados': f"O item '{item_orc.codigo}' não pertence a esta obra."
                    })
                if orcamento and item_orc.orcamento_id != orcamento.id:
                    raise serializers.ValidationError({
                        'itens_dados': f"O item '{item_orc.codigo}' não pertence à planilha '{orcamento.titulo_exibicao}'."
                    })

        return attrs

    def create(self, validated_data):
        itens_dados = validated_data.pop('itens_dados', [])
        medicao = Medicao.objects.create(**validated_data)

        if medicao.tipo_medicao != Medicao.TIPO_REAJUSTE:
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

        if itens_dados is not None and instance.tipo_medicao != Medicao.TIPO_REAJUSTE:
            # Atualiza itens da medição
            instance.itens.all().delete()
            for item_data in itens_dados:
                ItemMedicao.objects.create(
                    medicao=instance,
                    item_orcamento=item_data['item_orcamento'],
                    quantidade=item_data['quantidade']
                )

        return instance
