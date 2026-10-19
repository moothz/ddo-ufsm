import datetime
from decimal import Decimal
from rest_framework import serializers
from apps.accounts.models import Engenheiro, Empresa
from apps.accounts.serializers import UsuarioSerializer
from .models import Obra


class EngenheiroSimplesSerializer(serializers.ModelSerializer):
    nome = serializers.CharField(source='usuario.nome', read_only=True)
    email = serializers.EmailField(source='usuario.email', read_only=True)
    ativo = serializers.BooleanField(source='usuario.ativo', read_only=True)

    class Meta:
        model = Engenheiro
        fields = ['id', 'siape', 'nome', 'email', 'ativo']


class EmpresaSimplesSerializer(serializers.ModelSerializer):
    nome = serializers.CharField(source='usuario.nome', read_only=True)
    email = serializers.EmailField(source='usuario.email', read_only=True)
    ativo = serializers.BooleanField(source='usuario.ativo', read_only=True)

    class Meta:
        model = Empresa
        fields = ['id', 'cnpj', 'razao_social', 'nome', 'email', 'ativo']


class ObraListSerializer(serializers.ModelSerializer):
    empresa_nome = serializers.SerializerMethodField()
    empresa_cnpj = serializers.CharField(source='cnpj_empresa', read_only=True)
    empresa_detalhes = EmpresaSimplesSerializer(source='empresa', read_only=True)
    engenheiros_detalhes = EngenheiroSimplesSerializer(source='engenheiros', many=True, read_only=True)
    qtd_engenheiros = serializers.SerializerMethodField()
    percentual_executado = serializers.SerializerMethodField()
    valor_executado = serializers.SerializerMethodField()
    dias_de_obra = serializers.SerializerMethodField()
    dias_restantes = serializers.SerializerMethodField()
    is_vinculado = serializers.SerializerMethodField()
    visibilidade_tabs = serializers.SerializerMethodField()
    has_orcamento = serializers.SerializerMethodField()
    has_cronograma = serializers.SerializerMethodField()
    total_diarios = serializers.SerializerMethodField()
    diarios_pendentes = serializers.SerializerMethodField()
    total_medicoes = serializers.SerializerMethodField()
    medicoes_pendentes = serializers.SerializerMethodField()
    total_vistorias = serializers.SerializerMethodField()
    total_fotos = serializers.SerializerMethodField()
    total_documentos = serializers.SerializerMethodField()

    class Meta:
        model = Obra
        fields = [
            'id',
            'id_obra',
            'nome',
            'numero_contrato',
            'numero_processo',
            'objeto_contratado',
            'status',
            'valor_contrato',
            'area_total',
            'data_inicio',
            'previsao_termino',
            'empresa_id',
            'empresa_nome',
            'empresa_cnpj',
            'empresa_detalhes',
            'engenheiros_detalhes',
            'qtd_engenheiros',
            'percentual_executado',
            'valor_executado',
            'dias_de_obra',
            'dias_restantes',
            'is_vinculado',
            'visibilidade_tabs',
            'has_orcamento',
            'has_cronograma',
            'total_diarios',
            'diarios_pendentes',
            'total_medicoes',
            'medicoes_pendentes',
            'total_vistorias',
            'total_fotos',
            'total_documentos',
            'criado_em',
        ]

    def get_visibilidade_tabs(self, obj):
        return obj.get_visibilidade_tabs()

    def get_empresa_nome(self, obj):
        if obj.empresa:
            if hasattr(obj.empresa, 'razao_social') and obj.empresa.razao_social:
                return obj.empresa.razao_social
            if hasattr(obj.empresa, 'usuario') and obj.empresa.usuario:
                return obj.empresa.usuario.nome
        return ''

    def get_qtd_engenheiros(self, obj):
        return obj.engenheiros.count()

    def get_percentual_executado(self, obj):
        if hasattr(obj, 'medicoes'):
            medicoes_aprovadas = obj.medicoes.filter(status='aprovada')
            if medicoes_aprovadas.exists() and obj.valor_contrato > 0:
                total_aprovado = sum((m.valor_total for m in medicoes_aprovadas), Decimal('0'))
                return float(round((total_aprovado / obj.valor_contrato) * 100, 2))
        return 0.0

    def get_valor_executado(self, obj):
        if hasattr(obj, 'medicoes'):
            medicoes_aprovadas = obj.medicoes.filter(status='aprovada')
            if medicoes_aprovadas.exists():
                return float(sum((m.valor_total for m in medicoes_aprovadas), Decimal('0')))
        return 0.0

    def get_dias_de_obra(self, obj):
        if not obj.data_inicio:
            return 0
        hoje = datetime.date.today()
        if hoje >= obj.data_inicio:
            return (hoje - obj.data_inicio).days
        return 0

    def get_dias_restantes(self, obj):
        if not obj.previsao_termino:
            return 0
        hoje = datetime.date.today()
        if obj.previsao_termino >= hoje:
            return (obj.previsao_termino - hoje).days
        return 0

    def get_is_vinculado(self, obj):
        request = self.context.get('request')
        if not request or not request.user or not request.user.is_authenticated:
            return False
        if request.user.tipo == 'proinfra':
            return True
        if request.user.tipo == 'engenheiro' and hasattr(request.user, 'engenheiro'):
            return obj.engenheiros.filter(id=request.user.engenheiro.id).exists()
        if request.user.tipo == 'empresa' and hasattr(request.user, 'empresa'):
            return obj.empresa_id == request.user.empresa.id
        return False

    def get_has_orcamento(self, obj):
        try:
            return hasattr(obj, 'orcamento') and obj.orcamento is not None
        except Exception:
            return False

    def get_has_cronograma(self, obj):
        try:
            return hasattr(obj, 'cronograma') and obj.cronograma is not None
        except Exception:
            return False

    def get_total_diarios(self, obj):
        if hasattr(obj, 'diarios'):
            return obj.diarios.count()
        return 0

    def get_diarios_pendentes(self, obj):
        if hasattr(obj, 'diarios'):
            return obj.diarios.filter(visto_por__isnull=True).count()
        return 0

    def get_total_medicoes(self, obj):
        if hasattr(obj, 'medicoes'):
            return obj.medicoes.count()
        return 0

    def get_medicoes_pendentes(self, obj):
        if hasattr(obj, 'medicoes'):
            return obj.medicoes.filter(status='submetida').count()
        return 0

    def get_total_vistorias(self, obj):
        if hasattr(obj, 'vistorias'):
            return obj.vistorias.count()
        return 0

    def get_total_fotos(self, obj):
        total = 0
        try:
            from apps.diarios.models import AnexoDiario
            total += AnexoDiario.objects.filter(diario__obra=obj, tipo__in=['foto', 'video']).count()
        except Exception:
            pass
        try:
            from apps.vistorias.models import FotoVistoria
            total += FotoVistoria.objects.filter(vistoria__obra=obj).count()
        except Exception:
            pass
        return total

    def get_total_documentos(self, obj):
        if hasattr(obj, 'documentos'):
            return obj.documentos.count()
        return 0


class ObraSerializer(serializers.ModelSerializer):
    empresa_detalhes = EmpresaSimplesSerializer(source='empresa', read_only=True)
    engenheiros_detalhes = EngenheiroSimplesSerializer(source='engenheiros', many=True, read_only=True)
    percentual_executado = serializers.SerializerMethodField()
    valor_executado = serializers.SerializerMethodField()
    dias_de_obra = serializers.SerializerMethodField()
    dias_restantes = serializers.SerializerMethodField()
    is_vinculado = serializers.SerializerMethodField()
    visibilidade_tabs = serializers.SerializerMethodField()
    has_orcamento = serializers.SerializerMethodField()
    has_cronograma = serializers.SerializerMethodField()
    total_diarios = serializers.SerializerMethodField()
    diarios_pendentes = serializers.SerializerMethodField()
    total_medicoes = serializers.SerializerMethodField()
    medicoes_pendentes = serializers.SerializerMethodField()
    total_vistorias = serializers.SerializerMethodField()
    total_fotos = serializers.SerializerMethodField()
    total_documentos = serializers.SerializerMethodField()

    class Meta:
        model = Obra
        fields = [
            'id',
            'id_obra',
            'nome',
            'numero_contrato',
            'numero_processo',
            'objeto_contratado',
            'cnpj_empresa',
            'endereco',
            'area_total',
            'valor_contrato',
            'data_inicio',
            'previsao_termino',
            'numero_aditivos',
            'status',
            'empresa',
            'empresa_detalhes',
            'engenheiros',
            'engenheiros_detalhes',
            'limiar_alerta_dias',
            'visibilidade_tabs',
            'percentual_executado',
            'valor_executado',
            'dias_de_obra',
            'dias_restantes',
            'is_vinculado',
            'has_orcamento',
            'has_cronograma',
            'total_diarios',
            'diarios_pendentes',
            'total_medicoes',
            'medicoes_pendentes',
            'total_vistorias',
            'total_fotos',
            'total_documentos',
            'criado_em',
            'atualizado_em',
        ]
        read_only_fields = ['id', 'cnpj_empresa', 'criado_em', 'atualizado_em']

    def get_visibilidade_tabs(self, obj):
        return obj.get_visibilidade_tabs()

    def get_percentual_executado(self, obj):
        if hasattr(obj, 'medicoes'):
            medicoes_aprovadas = obj.medicoes.filter(status='aprovada')
            if medicoes_aprovadas.exists() and obj.valor_contrato > 0:
                total_aprovado = sum((m.valor_total for m in medicoes_aprovadas), Decimal('0'))
                return float(round((total_aprovado / obj.valor_contrato) * 100, 2))
        return 0.0

    def get_valor_executado(self, obj):
        if hasattr(obj, 'medicoes'):
            medicoes_aprovadas = obj.medicoes.filter(status='aprovada')
            if medicoes_aprovadas.exists():
                return float(sum((m.valor_total for m in medicoes_aprovadas), Decimal('0')))
        return 0.0

    def get_dias_de_obra(self, obj):
        if not obj.data_inicio:
            return 0
        hoje = datetime.date.today()
        if hoje >= obj.data_inicio:
            return (hoje - obj.data_inicio).days
        return 0

    def get_dias_restantes(self, obj):
        if not obj.previsao_termino:
            return 0
        hoje = datetime.date.today()
        if obj.previsao_termino >= hoje:
            return (obj.previsao_termino - hoje).days
        return 0

    def get_is_vinculado(self, obj):
        request = self.context.get('request')
        if not request or not request.user or not request.user.is_authenticated:
            return False
        if request.user.tipo == 'proinfra':
            return True
        if request.user.tipo == 'engenheiro' and hasattr(request.user, 'engenheiro'):
            return obj.engenheiros.filter(id=request.user.engenheiro.id).exists()
        if request.user.tipo == 'empresa' and hasattr(request.user, 'empresa'):
            return obj.empresa_id == request.user.empresa.id
        return False

    def get_has_orcamento(self, obj):
        try:
            return hasattr(obj, 'orcamento') and obj.orcamento is not None
        except Exception:
            return False

    def get_has_cronograma(self, obj):
        try:
            return hasattr(obj, 'cronograma') and obj.cronograma is not None
        except Exception:
            return False

    def get_total_diarios(self, obj):
        if hasattr(obj, 'diarios'):
            return obj.diarios.count()
        return 0

    def get_diarios_pendentes(self, obj):
        if hasattr(obj, 'diarios'):
            return obj.diarios.filter(visto_por__isnull=True).count()
        return 0

    def get_total_medicoes(self, obj):
        if hasattr(obj, 'medicoes'):
            return obj.medicoes.count()
        return 0

    def get_medicoes_pendentes(self, obj):
        if hasattr(obj, 'medicoes'):
            return obj.medicoes.filter(status='submetida').count()
        return 0

    def get_total_vistorias(self, obj):
        if hasattr(obj, 'vistorias'):
            return obj.vistorias.count()
        return 0

    def get_total_fotos(self, obj):
        total = 0
        try:
            from apps.diarios.models import AnexoDiario
            total += AnexoDiario.objects.filter(diario__obra=obj, tipo__in=['foto', 'video']).count()
        except Exception:
            pass
        try:
            from apps.vistorias.models import FotoVistoria
            total += FotoVistoria.objects.filter(vistoria__obra=obj).count()
        except Exception:
            pass
        return total

    def get_total_documentos(self, obj):
        if hasattr(obj, 'documentos'):
            return obj.documentos.count()
        return 0

    def get_is_vinculado(self, obj):
        request = self.context.get('request')
        if not request or not request.user or not request.user.is_authenticated:
            return False
        if request.user.tipo == 'proinfra':
            return True
        if request.user.tipo == 'engenheiro' and hasattr(request.user, 'engenheiro'):
            return obj.engenheiros.filter(id=request.user.engenheiro.id).exists()
        if request.user.tipo == 'empresa' and hasattr(request.user, 'empresa'):
            return obj.empresa_id == request.user.empresa.id
        return False


class ObraCreateUpdateSerializer(serializers.ModelSerializer):
    id_obra = serializers.CharField(required=False, allow_blank=True)
    empresa = serializers.PrimaryKeyRelatedField(queryset=Empresa.objects.all(), required=True)
    engenheiros = serializers.PrimaryKeyRelatedField(queryset=Engenheiro.objects.all(), many=True, required=False)

    class Meta:
        model = Obra
        fields = [
            'id',
            'id_obra',
            'nome',
            'numero_contrato',
            'numero_processo',
            'objeto_contratado',
            'endereco',
            'area_total',
            'valor_contrato',
            'data_inicio',
            'previsao_termino',
            'numero_aditivos',
            'status',
            'empresa',
            'engenheiros',
            'limiar_alerta_dias',
        ]
        read_only_fields = ['id']

    def validate_id_obra(self, value):
        if value:
            value = value.strip()
            qs = Obra.objects.filter(id_obra=value)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError('Já existe uma obra com este identificador (id_obra).')
        return value

    def to_representation(self, instance):
        return ObraSerializer(instance, context=self.context).data


class VincularEngenheiroSerializer(serializers.Serializer):
    engenheiro_id = serializers.IntegerField(required=True)

    def validate_engenheiro_id(self, value):
        if not Engenheiro.objects.filter(id=value).exists():
            raise serializers.ValidationError('Engenheiro não encontrado.')
        return value


class DocumentoObraSerializer(serializers.ModelSerializer):
    tipo_display = serializers.CharField(source='get_tipo_display', read_only=True)
    criado_por_nome = serializers.CharField(source='criado_por.nome', read_only=True)
    arquivo_url = serializers.SerializerMethodField()

    class Meta:
        from .models import DocumentoObra
        model = DocumentoObra
        fields = [
            'id',
            'obra',
            'titulo',
            'arquivo',
            'arquivo_url',
            'tipo',
            'tipo_display',
            'criado_por',
            'criado_por_nome',
            'criado_em',
            'atualizado_em',
        ]
        read_only_fields = ['id', 'criado_por', 'criado_em', 'atualizado_em']

    def get_arquivo_url(self, obj):
        if obj.arquivo:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.arquivo.url)
            return obj.arquivo.url
        return None
