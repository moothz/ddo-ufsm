import json
from rest_framework import serializers
from .models import Vistoria, ParecerVistoria, FotoVistoria, ProblemaObra


class FotoVistoriaSerializer(serializers.ModelSerializer):
    arquivo_url = serializers.SerializerMethodField()

    class Meta:
        model = FotoVistoria
        fields = [
            'id',
            'vistoria',
            'parecer',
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


class ParecerVistoriaSerializer(serializers.ModelSerializer):
    engenheiro_nome = serializers.CharField(source='engenheiro.usuario.nome', read_only=True, default=None)
    engenheiro_siape = serializers.CharField(source='engenheiro.siape', read_only=True, default=None)
    engenheiro_cargo = serializers.CharField(source='engenheiro.cargo', read_only=True, default=None)
    fotos = FotoVistoriaSerializer(many=True, read_only=True)

    class Meta:
        model = ParecerVistoria
        fields = [
            'id',
            'vistoria',
            'engenheiro',
            'engenheiro_nome',
            'engenheiro_siape',
            'engenheiro_cargo',
            'descricao',
            'clima',
            'fotos',
            'criado_em',
            'atualizado_em',
        ]
        read_only_fields = ['id', 'engenheiro', 'criado_em', 'atualizado_em']


class VistoriaSerializer(serializers.ModelSerializer):
    obra_id_formatado = serializers.CharField(source='obra.id_obra', read_only=True)
    obra_nome = serializers.CharField(source='obra.nome', read_only=True)
    tipo_display = serializers.CharField(source='get_tipo_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    engenheiro_nome = serializers.CharField(source='engenheiro.usuario.nome', read_only=True, default=None)
    engenheiro_siape = serializers.CharField(source='engenheiro.siape', read_only=True, default=None)
    fotos = FotoVistoriaSerializer(many=True, read_only=True)
    total_fotos = serializers.IntegerField(source='fotos.count', read_only=True)
    pareceres = ParecerVistoriaSerializer(many=True, read_only=True)
    fiscais_pendentes = serializers.SerializerMethodField()
    fiscais_responsaveis = serializers.SerializerMethodField()
    medicoes_vinculadas = serializers.SerializerMethodField()
    tem_medicao_aprovada = serializers.SerializerMethodField()
    medicao_vinculada_id = serializers.SerializerMethodField()
    medicao_vinculada_numero = serializers.SerializerMethodField()
    medicao_vinculada_status = serializers.SerializerMethodField()
    medicao_vinculada_status_display = serializers.SerializerMethodField()
    medicao_id = serializers.IntegerField(write_only=True, required=False, allow_null=True)
    medicoes_ids = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False,
        allow_empty=True,
    )
    disponivel_para_medicao = serializers.SerializerMethodField()

    class Meta:
        model = Vistoria
        fields = [
            'id',
            'obra',
            'obra_id_formatado',
            'obra_nome',
            'tipo',
            'tipo_display',
            'status',
            'status_display',
            'engenheiro',
            'engenheiro_nome',
            'engenheiro_siape',
            'descricao',
            'clima',
            'data_vistoria',
            'atualizado_em',
            'fotos',
            'total_fotos',
            'pareceres',
            'fiscais_pendentes',
            'fiscais_responsaveis',
            'medicoes_vinculadas',
            'tem_medicao_aprovada',
            'medicao_vinculada_id',
            'medicao_vinculada_numero',
            'medicao_vinculada_status',
            'medicao_vinculada_status_display',
            'medicao_id',
            'medicoes_ids',
            'disponivel_para_medicao',
        ]
        read_only_fields = [
            'id',
            'status',
            'engenheiro',
            'data_vistoria',
            'atualizado_em',
        ]

    def to_internal_value(self, data):
        if hasattr(data, 'getlist'):
            data = data.copy()
            clima_list = data.getlist('clima')
            if len(clima_list) > 1:
                data['clima'] = json.dumps(clima_list)
            elif len(clima_list) == 1:
                val = clima_list[0]
                try:
                    parsed = json.loads(val)
                    data['clima'] = json.dumps(parsed if isinstance(parsed, list) else [parsed])
                except (ValueError, TypeError):
                    data['clima'] = json.dumps([val] if val.strip() else [])
            elif 'clima' in data:
                data['clima'] = json.dumps([])
            if data.get('medicao_id') == '':
                data['medicao_id'] = None
        return super().to_internal_value(data)

    def get_fiscais_pendentes(self, obj):
        if obj.tipo != Vistoria.TIPO_PRE_MEDICAO:
            return []
        fiscais_obra = obj.obra.engenheiros.select_related('usuario').all()
        engenheiros_com_parecer_ids = set(obj.pareceres.values_list('engenheiro_id', flat=True))
        pendentes = []
        for eng in fiscais_obra:
            if eng.id not in engenheiros_com_parecer_ids:
                pendentes.append({
                    'id': eng.id,
                    'nome': eng.usuario.nome if eng.usuario else '',
                    'siape': eng.siape,
                    'cargo': eng.cargo or 'Fiscal',
                })
        return pendentes

    def get_fiscais_responsaveis(self, obj):
        fiscais_obra = obj.obra.engenheiros.select_related('usuario').all()
        return [
            {
                'id': eng.id,
                'nome': eng.usuario.nome if eng.usuario else '',
                'siape': eng.siape,
                'cargo': eng.cargo or 'Fiscal',
            }
            for eng in fiscais_obra
        ]

    def _get_medicoes_vinculadas_ordered(self, obj):
        if not hasattr(obj, '_cached_medicoes_vinc'):
            obj._cached_medicoes_vinc = sorted(
                list(obj.medicoes_vinculadas.all()),
                key=lambda m: (m.numero, m.id),
            )
        return obj._cached_medicoes_vinc

    def get_medicoes_vinculadas(self, obj):
        meds = self._get_medicoes_vinculadas_ordered(obj)
        resultado = []
        for m in meds:
            if m.orcamento_id and m.orcamento:
                planilha_titulo = m.orcamento.titulo_exibicao
            elif m.tipo_medicao == 'reajuste':
                planilha_titulo = 'Reajuste Contratual'
            else:
                planilha_titulo = 'Contrato Original'
            resultado.append({
                'id': m.id,
                'numero': m.numero,
                'tipo_medicao': m.tipo_medicao,
                'tipo_medicao_display': m.get_tipo_medicao_display(),
                'orcamento_titulo': planilha_titulo,
                'status': m.status,
                'status_display': m.get_status_display(),
                'data_inicio': m.data_inicio,
                'data_fim': m.data_fim,
                'valor_total': str(m.valor_total),
            })
        return resultado

    def get_tem_medicao_aprovada(self, obj):
        return any(m.status == 'aprovada' for m in self._get_medicoes_vinculadas_ordered(obj))

    def get_medicao_vinculada_id(self, obj):
        meds = self._get_medicoes_vinculadas_ordered(obj)
        return meds[0].id if meds else None

    def get_medicao_vinculada_numero(self, obj):
        meds = self._get_medicoes_vinculadas_ordered(obj)
        return meds[0].numero if meds else None

    def get_medicao_vinculada_status(self, obj):
        meds = self._get_medicoes_vinculadas_ordered(obj)
        if not meds:
            return None
        if any(m.status == 'aprovada' for m in meds):
            return 'aprovada'
        return meds[0].status

    def get_medicao_vinculada_status_display(self, obj):
        meds = self._get_medicoes_vinculadas_ordered(obj)
        return meds[0].get_status_display() if meds else None

    def get_disponivel_para_medicao(self, obj):
        return (
            obj.tipo == Vistoria.TIPO_PRE_MEDICAO and
            obj.status == Vistoria.STATUS_CONCLUIDA
        )


class ProblemaObraSerializer(serializers.ModelSerializer):
    obra_id_formatado = serializers.CharField(source='obra.id_obra', read_only=True)
    reportado_por_nome = serializers.CharField(source='reportado_por.nome', read_only=True)
    reportado_por_tipo = serializers.CharField(source='reportado_por.tipo', read_only=True)

    class Meta:
        model = ProblemaObra
        fields = [
            'id',
            'obra',
            'obra_id_formatado',
            'reportado_por',
            'reportado_por_nome',
            'reportado_por_tipo',
            'descricao',
            'criado_em',
            'atualizado_em',
        ]
        read_only_fields = ['id', 'reportado_por', 'criado_em', 'atualizado_em']
