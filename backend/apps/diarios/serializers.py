import json
from rest_framework import serializers
from .models import Diario, AnexoDiario, ComentarioDiario
from apps.colaboradores.serializers import ColaboradorSerializer


class AnexoDiarioSerializer(serializers.ModelSerializer):
    tipo_display = serializers.CharField(source='get_tipo_display', read_only=True)
    arquivo_url = serializers.SerializerMethodField()

    class Meta:
        model = AnexoDiario
        fields = [
            'id',
            'diario',
            'arquivo',
            'arquivo_url',
            'tipo',
            'tipo_display',
            'publico',
            'legenda',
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


class ComentarioDiarioSerializer(serializers.ModelSerializer):
    engenheiro_nome = serializers.CharField(source='engenheiro.usuario.nome', read_only=True)
    engenheiro_siape = serializers.CharField(source='engenheiro.siape', read_only=True)

    class Meta:
        model = ComentarioDiario
        fields = [
            'id',
            'diario',
            'engenheiro',
            'engenheiro_nome',
            'engenheiro_siape',
            'texto',
            'criado_em',
        ]
        read_only_fields = ['id', 'criado_em', 'engenheiro', 'diario']


class DiarioSerializer(serializers.ModelSerializer):
    obra_id_formatado = serializers.CharField(source='obra.id_obra', read_only=True)
    obra_nome = serializers.CharField(source='obra.nome', read_only=True)
    empresa_nome = serializers.SerializerMethodField()
    visto_por_nome = serializers.CharField(source='visto_por.usuario.nome', read_only=True, default=None)
    visto_por_siape = serializers.CharField(source='visto_por.siape', read_only=True, default=None)
    anexos = AnexoDiarioSerializer(many=True, read_only=True)
    comentarios = ComentarioDiarioSerializer(many=True, read_only=True)
    colaboradores_detalhes = ColaboradorSerializer(source='colaboradores', many=True, read_only=True)
    total_anexos = serializers.IntegerField(source='anexos.count', read_only=True)
    total_comentarios = serializers.IntegerField(source='comentarios.count', read_only=True)
    pode_editar = serializers.SerializerMethodField()
    pode_descartar = serializers.SerializerMethodField()
    pode_comentar = serializers.SerializerMethodField()
    pode_marcar_visto = serializers.SerializerMethodField()

    class Meta:
        model = Diario
        fields = [
            'id',
            'obra',
            'obra_id_formatado',
            'obra_nome',
            'empresa',
            'empresa_nome',
            'descricao',
            'clima',
            'dia_trabalhado',
            'publico',
            'data_publicacao',
            'atualizado_em',
            'visto_por',
            'visto_por_nome',
            'visto_por_siape',
            'data_visto',
            'colaboradores',
            'colaboradores_detalhes',
            'anexos',
            'comentarios',
            'total_anexos',
            'total_comentarios',
            'pode_editar',
            'pode_descartar',
            'pode_comentar',
            'pode_marcar_visto',
        ]
        read_only_fields = [
            'id',
            'atualizado_em',
            'visto_por',
            'data_visto',
            'empresa',
        ]

    def to_internal_value(self, data):
        # Suporte a multipart/form-data e QueryDict
        if hasattr(data, 'getlist'):
            data = data.copy()
            clima_list = data.getlist('clima')
            if len(clima_list) > 1:
                data['clima'] = json.dumps(clima_list)
            elif len(clima_list) == 1:
                val = clima_list[0]
                try:
                    parsed = json.loads(val)
                    if isinstance(parsed, list):
                        data['clima'] = json.dumps(parsed)
                    else:
                        data['clima'] = json.dumps([parsed])
                except (ValueError, TypeError):
                    if val.strip():
                        data['clima'] = json.dumps([val])
                    else:
                        data['clima'] = json.dumps([])
            elif 'clima' in data:
                data['clima'] = json.dumps([])
        return super().to_internal_value(data)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        if attrs.get('clima') is None:
            attrs['clima'] = []
        return attrs

    def get_empresa_nome(self, obj):
        if obj.empresa:
            return obj.empresa.razao_social or obj.empresa.usuario.nome
        return ''

    def get_pode_editar(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        if obj.visto_por is not None:
            return False
        if request.user.tipo == 'empresa' and hasattr(request.user, 'empresa'):
            return obj.empresa_id == request.user.empresa.id
        return request.user.tipo == 'proinfra' or request.user.is_superuser

    def get_pode_descartar(self, obj):
        return self.get_pode_editar(obj)

    def _usuario_eh_fiscal_vinculado_ou_proinfra(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        user = request.user
        if user.tipo == 'proinfra' or user.is_superuser:
            return True
        if user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
            return any(eng.id == user.engenheiro.id for eng in obj.obra.engenheiros.all())
        return False

    def get_pode_comentar(self, obj):
        return self._usuario_eh_fiscal_vinculado_ou_proinfra(obj)

    def get_pode_marcar_visto(self, obj):
        return self._usuario_eh_fiscal_vinculado_ou_proinfra(obj)
