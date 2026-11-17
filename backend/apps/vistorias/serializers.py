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
    medicao_vinculada_id = serializers.SerializerMethodField()
    medicao_vinculada_numero = serializers.SerializerMethodField()
    medicao_vinculada_status = serializers.SerializerMethodField()
    medicao_vinculada_status_display = serializers.SerializerMethodField()
    medicao_id = serializers.IntegerField(write_only=True, required=False, allow_null=True)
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
            'medicao_vinculada_id',
            'medicao_vinculada_numero',
            'medicao_vinculada_status',
            'medicao_vinculada_status_display',
            'medicao_id',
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

    def get_medicao_vinculada_id(self, obj):
        med = getattr(obj, 'medicao_vinculada', None)
        return med.id if med else None

    def get_medicao_vinculada_numero(self, obj):
        med = getattr(obj, 'medicao_vinculada', None)
        return med.numero if med else None

    def get_medicao_vinculada_status(self, obj):
        med = getattr(obj, 'medicao_vinculada', None)
        return med.status if med else None

    def get_medicao_vinculada_status_display(self, obj):
        med = getattr(obj, 'medicao_vinculada', None)
        return med.get_status_display() if med else None

    def get_disponivel_para_medicao(self, obj):
        return (
            obj.tipo == Vistoria.TIPO_PRE_MEDICAO and
            obj.status == Vistoria.STATUS_CONCLUIDA and
            getattr(obj, 'medicao_vinculada', None) is None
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
