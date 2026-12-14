import datetime
from decimal import Decimal
from django.db import transaction
from rest_framework import serializers
from apps.accounts.models import Engenheiro, Empresa
from apps.accounts.serializers import UsuarioSerializer, to_title_case
from .models import Obra, AditivoPrazo, AditivoValor, ReajusteContratual

_UNSET = object()


class AditivoPrazoInputSerializer(serializers.Serializer):
    id = serializers.IntegerField(required=False, allow_null=True)
    ordem = serializers.IntegerField(min_value=1, required=False)
    dias = serializers.IntegerField(min_value=1)
    descricao = serializers.CharField(max_length=255, required=False, allow_blank=True, default='')
    data_aditivo = serializers.DateField(required=False, allow_null=True)


class AditivoValorInputSerializer(serializers.Serializer):
    id = serializers.IntegerField(required=False, allow_null=True)
    ordem = serializers.IntegerField(min_value=1, required=False)
    sequencia = serializers.IntegerField(min_value=0, required=False, default=0)
    valor = serializers.DecimalField(max_digits=15, decimal_places=2)
    descricao = serializers.CharField(max_length=255, required=False, allow_blank=True, default='')
    data_aditivo = serializers.DateField(required=False, allow_null=True)

    def validate_valor(self, value):
        if value == Decimal('0'):
            raise serializers.ValidationError('O valor do aditivo deve ser diferente de zero.')
        return value


class ReajusteContratualInputSerializer(serializers.Serializer):
    id = serializers.IntegerField(required=False, allow_null=True)
    ordem = serializers.IntegerField(min_value=1, required=False)
    sequencia = serializers.IntegerField(min_value=0, required=False, default=0)
    valor = serializers.DecimalField(max_digits=15, decimal_places=2)
    descricao = serializers.CharField(max_length=255, required=False, allow_blank=True, default='')
    data_reajuste = serializers.DateField(required=False, allow_null=True)

    def validate_valor(self, value):
        if value == Decimal('0'):
            raise serializers.ValidationError('O valor do reajuste deve ser diferente de zero.')
        return value


class EngenheiroSimplesSerializer(serializers.ModelSerializer):
    nome = serializers.CharField(source='usuario.nome', read_only=True)
    email = serializers.EmailField(source='usuario.email', read_only=True)
    ativo = serializers.BooleanField(source='usuario.ativo', read_only=True)

    class Meta:
        model = Engenheiro
        fields = ['id', 'siape', 'cargo', 'nome', 'email', 'ativo']

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if data.get('nome'):
            data['nome'] = to_title_case(data['nome'])
        return data


class EmpresaSimplesSerializer(serializers.ModelSerializer):
    nome = serializers.CharField(source='usuario.nome', read_only=True)
    email = serializers.EmailField(source='usuario.email', read_only=True)
    ativo = serializers.BooleanField(source='usuario.ativo', read_only=True)
    logo_url = serializers.SerializerMethodField()

    class Meta:
        model = Empresa
        fields = ['id', 'cnpj', 'razao_social', 'nome', 'email', 'emails_adicionais', 'logo_url', 'ativo']

    def get_logo_url(self, obj):
        if obj.logo:
            try:
                request = self.context.get('request')
                if request:
                    return request.build_absolute_uri(obj.logo.url)
                return obj.logo.url
            except Exception:
                return None
        return None


class EmpresaDashboardSerializer(EmpresaSimplesSerializer):
    membros = serializers.SerializerMethodField()

    class Meta(EmpresaSimplesSerializer.Meta):
        fields = EmpresaSimplesSerializer.Meta.fields + ['membros']

    def get_membros(self, obj):
        return [
            {
                'id': m.id,
                'nome': m.nome,
                'cargo': m.cargo or '',
                'email': m.email or '',
            }
            for m in obj.membros.all()
            if m.ativo
        ]


class ObraListSerializer(serializers.ModelSerializer):
    empresa_nome = serializers.SerializerMethodField()
    empresa_cnpj = serializers.CharField(source='cnpj_empresa', read_only=True)
    empresa_detalhes = EmpresaSimplesSerializer(source='empresa', read_only=True)
    gestor_contrato_detalhes = EngenheiroSimplesSerializer(source='gestor_contrato', read_only=True)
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
    area_total = serializers.DecimalField(source='quantidade', max_digits=12, decimal_places=2, read_only=True)
    total_valor_aditivos = serializers.SerializerMethodField()
    total_reajustes_contratuais = serializers.SerializerMethodField()
    percentual_aditivos_valor = serializers.SerializerMethodField()
    percentual_reajustes_contratuais = serializers.SerializerMethodField()
    valor_contrato_atualizado = serializers.SerializerMethodField()
    total_dias_aditivos = serializers.SerializerMethodField()
    prazo_total_dias = serializers.SerializerMethodField()
    previsao_termino_original = serializers.SerializerMethodField()
    qtd_aditivos_prazo = serializers.SerializerMethodField()
    qtd_aditivos_valor = serializers.SerializerMethodField()
    qtd_reajustes_contratuais = serializers.SerializerMethodField()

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
            'total_valor_aditivos',
            'total_reajustes_contratuais',
            'percentual_aditivos_valor',
            'percentual_reajustes_contratuais',
            'valor_contrato_atualizado',
            'quantidade',
            'unidade',
            'area_total',
            'data_inicio',
            'prazo_dias',
            'total_dias_aditivos',
            'prazo_total_dias',
            'previsao_termino_original',
            'previsao_termino',
            'qtd_aditivos_prazo',
            'qtd_aditivos_valor',
            'qtd_reajustes_contratuais',
            'empresa_id',
            'empresa_nome',
            'empresa_cnpj',
            'empresa_detalhes',
            'preposto_nome',
            'preposto_telefone',
            'gestor_contrato',
            'gestor_contrato_detalhes',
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

    def get_total_valor_aditivos(self, obj):
        return f"{obj.total_valor_aditivos:.2f}"

    def get_total_reajustes_contratuais(self, obj):
        return f"{obj.total_reajustes_contratuais:.2f}"

    def get_percentual_aditivos_valor(self, obj):
        return obj.percentual_aditivos_valor

    def get_percentual_reajustes_contratuais(self, obj):
        return obj.percentual_reajustes_contratuais

    def get_valor_contrato_atualizado(self, obj):
        return f"{obj.valor_contrato_atualizado:.2f}"

    def get_total_dias_aditivos(self, obj):
        return obj.total_dias_aditivos

    def get_prazo_total_dias(self, obj):
        return obj.prazo_total_dias

    def get_previsao_termino_original(self, obj):
        prev = obj.previsao_termino_original
        return prev.isoformat() if prev else None

    def get_qtd_aditivos_prazo(self, obj):
        return len(list(obj.aditivos_prazo.all()))

    def get_qtd_aditivos_valor(self, obj):
        return len(list(obj.aditivos_valor.all()))

    def get_qtd_reajustes_contratuais(self, obj):
        return len(list(obj.reajustes_contratuais.all()))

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
            valor_ref = obj.valor_contrato_atualizado
            if medicoes_aprovadas.exists() and valor_ref > 0:
                total_aprovado = sum((m.valor_total for m in medicoes_aprovadas), Decimal('0'))
                return float(round((total_aprovado / valor_ref) * 100, 2))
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
    gestor_contrato_detalhes = EngenheiroSimplesSerializer(source='gestor_contrato', read_only=True)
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
    area_total = serializers.DecimalField(source='quantidade', max_digits=12, decimal_places=2, read_only=True)
    total_valor_aditivos = serializers.SerializerMethodField()
    total_reajustes_contratuais = serializers.SerializerMethodField()
    percentual_aditivos_valor = serializers.SerializerMethodField()
    percentual_reajustes_contratuais = serializers.SerializerMethodField()
    valor_contrato_atualizado = serializers.SerializerMethodField()
    total_dias_aditivos = serializers.SerializerMethodField()
    prazo_total_dias = serializers.SerializerMethodField()
    previsao_termino_original = serializers.SerializerMethodField()
    qtd_aditivos_prazo = serializers.SerializerMethodField()
    qtd_aditivos_valor = serializers.SerializerMethodField()
    qtd_reajustes_contratuais = serializers.SerializerMethodField()
    aditivos_prazo = serializers.SerializerMethodField()
    aditivos_valor = serializers.SerializerMethodField()
    reajustes_contratuais = serializers.SerializerMethodField()
    historico_financeiro = serializers.SerializerMethodField()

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
            'quantidade',
            'unidade',
            'area_total',
            'valor_contrato',
            'total_valor_aditivos',
            'total_reajustes_contratuais',
            'percentual_aditivos_valor',
            'percentual_reajustes_contratuais',
            'valor_contrato_atualizado',
            'data_inicio',
            'prazo_dias',
            'total_dias_aditivos',
            'prazo_total_dias',
            'previsao_termino_original',
            'previsao_termino',
            'qtd_aditivos_prazo',
            'qtd_aditivos_valor',
            'qtd_reajustes_contratuais',
            'aditivos_prazo',
            'aditivos_valor',
            'reajustes_contratuais',
            'historico_financeiro',
            'numero_aditivos',
            'status',
            'empresa',
            'empresa_detalhes',
            'preposto_nome',
            'preposto_telefone',
            'gestor_contrato',
            'gestor_contrato_detalhes',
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

    def get_total_valor_aditivos(self, obj):
        return f"{obj.total_valor_aditivos:.2f}"

    def get_total_reajustes_contratuais(self, obj):
        return f"{obj.total_reajustes_contratuais:.2f}"

    def get_percentual_aditivos_valor(self, obj):
        return obj.percentual_aditivos_valor

    def get_percentual_reajustes_contratuais(self, obj):
        return obj.percentual_reajustes_contratuais

    def get_valor_contrato_atualizado(self, obj):
        return f"{obj.valor_contrato_atualizado:.2f}"

    def get_total_dias_aditivos(self, obj):
        return obj.total_dias_aditivos

    def get_prazo_total_dias(self, obj):
        return obj.prazo_total_dias

    def get_previsao_termino_original(self, obj):
        prev = obj.previsao_termino_original
        return prev.isoformat() if prev else None

    def get_qtd_aditivos_prazo(self, obj):
        return len(list(obj.aditivos_prazo.all()))

    def get_qtd_aditivos_valor(self, obj):
        return len(list(obj.aditivos_valor.all()))

    def get_qtd_reajustes_contratuais(self, obj):
        return len(list(obj.reajustes_contratuais.all()))

    def get_aditivos_prazo(self, obj):
        return obj.get_aditivos_prazo_detalhados()

    def get_aditivos_valor(self, obj):
        return obj.get_aditivos_valor_detalhados()

    def get_reajustes_contratuais(self, obj):
        return obj.get_reajustes_contratuais_detalhados()

    def get_historico_financeiro(self, obj):
        return obj.get_historico_financeiro_detalhado()

    def get_visibilidade_tabs(self, obj):
        return obj.get_visibilidade_tabs()

    def get_percentual_executado(self, obj):
        if hasattr(obj, 'medicoes'):
            medicoes_aprovadas = obj.medicoes.filter(status='aprovada')
            valor_ref = obj.valor_contrato_atualizado
            if medicoes_aprovadas.exists() and valor_ref > 0:
                total_aprovado = sum((m.valor_total for m in medicoes_aprovadas), Decimal('0'))
                return float(round((total_aprovado / valor_ref) * 100, 2))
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
    prazo_dias = serializers.IntegerField(min_value=0, required=False, allow_null=True)
    aditivos_prazo = AditivoPrazoInputSerializer(many=True, required=False)
    aditivos_valor = AditivoValorInputSerializer(many=True, required=False)
    reajustes_contratuais = ReajusteContratualInputSerializer(many=True, required=False)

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
            'quantidade',
            'unidade',
            'valor_contrato',
            'data_inicio',
            'prazo_dias',
            'previsao_termino',
            'aditivos_prazo',
            'aditivos_valor',
            'reajustes_contratuais',
            'numero_aditivos',
            'status',
            'empresa',
            'preposto_nome',
            'preposto_telefone',
            'gestor_contrato',
            'engenheiros',
            'limiar_alerta_dias',
        ]
        read_only_fields = ['id']

    def to_internal_value(self, data):
        if hasattr(data, 'copy'):
            data = data.copy()
        elif isinstance(data, dict):
            data = dict(data)
        if isinstance(data, dict) and 'quantidade' not in data and 'area_total' in data:
            data['quantidade'] = data['area_total']
        return super().to_internal_value(data)

    def validate_id_obra(self, value):
        if value:
            value = value.strip()
            qs = Obra.objects.filter(id_obra=value)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError('Já existe uma obra com este identificador (id_obra).')
        return value

    def validate(self, attrs):
        valor_base = attrs.get(
            'valor_contrato',
            self.instance.valor_contrato if self.instance else Decimal('0.00'),
        )
        if 'aditivos_valor' in attrs:
            soma_aditivos = sum(
                (Decimal(str(item['valor'])) for item in attrs['aditivos_valor']),
                Decimal('0.00'),
            )
        elif self.instance:
            soma_aditivos = self.instance.total_valor_aditivos
        else:
            soma_aditivos = Decimal('0.00')

        if 'reajustes_contratuais' in attrs:
            soma_reajustes = sum(
                (Decimal(str(item['valor'])) for item in attrs['reajustes_contratuais']),
                Decimal('0.00'),
            )
        elif self.instance:
            soma_reajustes = self.instance.total_reajustes_contratuais
        else:
            soma_reajustes = Decimal('0.00')

        if valor_base is not None and (Decimal(str(valor_base)) + soma_aditivos + soma_reajustes) < Decimal('0.00'):
            raise serializers.ValidationError({
                'valor_contrato': 'O valor atualizado do contrato (valor original + aditivos + reajustes) não pode ser negativo.'
            })
        return attrs

    def _sync_aditivos_prazo(self, obra, items):
        existentes = {ad.id: ad for ad in AditivoPrazo.objects.filter(obra=obra)}
        mantidos_ids = set()
        for idx, item in enumerate(items, start=1):
            ad_id = item.get('id')
            ordem = item.get('ordem') or idx
            dias = int(item['dias'])
            descricao = (item.get('descricao') or '').strip()
            data_aditivo = item.get('data_aditivo', None)
            if ad_id and ad_id in existentes:
                ad = existentes[ad_id]
                mantidos_ids.add(ad.id)
                if (
                    ad.ordem != ordem
                    or ad.dias != dias
                    or ad.descricao != descricao
                    or ad.data_aditivo != data_aditivo
                ):
                    ad.ordem = ordem
                    ad.dias = dias
                    ad.descricao = descricao
                    ad.data_aditivo = data_aditivo
                    ad.save()
            else:
                novo = AditivoPrazo.objects.create(
                    obra=obra,
                    ordem=ordem,
                    dias=dias,
                    descricao=descricao,
                    data_aditivo=data_aditivo,
                )
                mantidos_ids.add(novo.id)

        for ad_id, ad in existentes.items():
            if ad_id not in mantidos_ids:
                ad.delete()

    def _get_max_sequencia_financeira(self, obra, aditivos_items=_UNSET, reajustes_items=_UNSET):
        max_seq = 0
        for seq in AditivoValor.objects.filter(obra=obra).values_list('sequencia', flat=True):
            max_seq = max(max_seq, int(seq or 0))
        for seq in ReajusteContratual.objects.filter(obra=obra).values_list('sequencia', flat=True):
            max_seq = max(max_seq, int(seq or 0))
        if aditivos_items is not _UNSET:
            for item in aditivos_items:
                max_seq = max(max_seq, int(item.get('sequencia') or 0))
        if reajustes_items is not _UNSET:
            for item in reajustes_items:
                max_seq = max(max_seq, int(item.get('sequencia') or 0))
        return max_seq

    def _sync_aditivos_valor(self, obra, items, next_seq_ref):
        existentes = {ad.id: ad for ad in AditivoValor.objects.filter(obra=obra)}
        mantidos_ids = set()
        for idx, item in enumerate(items, start=1):
            ad_id = item.get('id')
            ordem = item.get('ordem') or idx
            seq_in = int(item.get('sequencia') or 0)
            valor = Decimal(str(item['valor']))
            descricao = (item.get('descricao') or '').strip()
            data_aditivo = item.get('data_aditivo', None)
            if ad_id and ad_id in existentes:
                ad = existentes[ad_id]
                mantidos_ids.add(ad.id)
                sequencia = seq_in if seq_in > 0 else (ad.sequencia or next_seq_ref[0])
                if sequencia == next_seq_ref[0] and not (seq_in > 0 or ad.sequencia):
                    next_seq_ref[0] += 1
                if (
                    ad.ordem != ordem
                    or ad.sequencia != sequencia
                    or ad.valor != valor
                    or ad.descricao != descricao
                    or ad.data_aditivo != data_aditivo
                ):
                    ad.ordem = ordem
                    ad.sequencia = sequencia
                    ad.valor = valor
                    ad.descricao = descricao
                    ad.data_aditivo = data_aditivo
                    ad.save()
            else:
                if seq_in > 0:
                    sequencia = seq_in
                else:
                    sequencia = next_seq_ref[0]
                    next_seq_ref[0] += 1
                novo = AditivoValor.objects.create(
                    obra=obra,
                    ordem=ordem,
                    sequencia=sequencia,
                    valor=valor,
                    descricao=descricao,
                    data_aditivo=data_aditivo,
                )
                mantidos_ids.add(novo.id)

        for ad_id, ad in existentes.items():
            if ad_id not in mantidos_ids:
                ad.delete()

    def _sync_reajustes_contratuais(self, obra, items, next_seq_ref):
        existentes = {r.id: r for r in ReajusteContratual.objects.filter(obra=obra)}
        mantidos_ids = set()
        for idx, item in enumerate(items, start=1):
            r_id = item.get('id')
            ordem = item.get('ordem') or idx
            seq_in = int(item.get('sequencia') or 0)
            valor = Decimal(str(item['valor']))
            descricao = (item.get('descricao') or '').strip()
            data_reajuste = item.get('data_reajuste', None)
            if r_id and r_id in existentes:
                reaj = existentes[r_id]
                mantidos_ids.add(reaj.id)
                sequencia = seq_in if seq_in > 0 else (reaj.sequencia or next_seq_ref[0])
                if sequencia == next_seq_ref[0] and not (seq_in > 0 or reaj.sequencia):
                    next_seq_ref[0] += 1
                if (
                    reaj.ordem != ordem
                    or reaj.sequencia != sequencia
                    or reaj.valor != valor
                    or reaj.descricao != descricao
                    or reaj.data_reajuste != data_reajuste
                ):
                    reaj.ordem = ordem
                    reaj.sequencia = sequencia
                    reaj.valor = valor
                    reaj.descricao = descricao
                    reaj.data_reajuste = data_reajuste
                    reaj.save()
            else:
                if seq_in > 0:
                    sequencia = seq_in
                else:
                    sequencia = next_seq_ref[0]
                    next_seq_ref[0] += 1
                novo = ReajusteContratual.objects.create(
                    obra=obra,
                    ordem=ordem,
                    sequencia=sequencia,
                    valor=valor,
                    descricao=descricao,
                    data_reajuste=data_reajuste,
                )
                mantidos_ids.add(novo.id)

        for r_id, reaj in existentes.items():
            if r_id not in mantidos_ids:
                reaj.delete()

    def _clear_aditivos_prefetch(self, obra):
        if hasattr(obra, '_prefetched_objects_cache') and isinstance(obra._prefetched_objects_cache, dict):
            obra._prefetched_objects_cache.pop('aditivos_prazo', None)
            obra._prefetched_objects_cache.pop('aditivos_valor', None)
            obra._prefetched_objects_cache.pop('reajustes_contratuais', None)

    @transaction.atomic
    def create(self, validated_data):
        aditivos_prazo = validated_data.pop('aditivos_prazo', _UNSET)
        aditivos_valor = validated_data.pop('aditivos_valor', _UNSET)
        reajustes_contratuais = validated_data.pop('reajustes_contratuais', _UNSET)
        obra = super().create(validated_data)
        if aditivos_prazo is not _UNSET:
            self._sync_aditivos_prazo(obra, aditivos_prazo)
        next_seq_ref = [self._get_max_sequencia_financeira(obra, aditivos_valor, reajustes_contratuais) + 1]
        if aditivos_valor is not _UNSET:
            self._sync_aditivos_valor(obra, aditivos_valor, next_seq_ref)
        if reajustes_contratuais is not _UNSET:
            self._sync_reajustes_contratuais(obra, reajustes_contratuais, next_seq_ref)
        obra.recalcular_previsao_termino(save=True)
        self._clear_aditivos_prefetch(obra)
        return obra

    @transaction.atomic
    def update(self, instance, validated_data):
        aditivos_prazo = validated_data.pop('aditivos_prazo', _UNSET)
        aditivos_valor = validated_data.pop('aditivos_valor', _UNSET)
        reajustes_contratuais = validated_data.pop('reajustes_contratuais', _UNSET)
        obra = super().update(instance, validated_data)
        if aditivos_prazo is not _UNSET:
            self._sync_aditivos_prazo(obra, aditivos_prazo)
        next_seq_ref = [self._get_max_sequencia_financeira(obra, aditivos_valor, reajustes_contratuais) + 1]
        if aditivos_valor is not _UNSET:
            self._sync_aditivos_valor(obra, aditivos_valor, next_seq_ref)
        if reajustes_contratuais is not _UNSET:
            self._sync_reajustes_contratuais(obra, reajustes_contratuais, next_seq_ref)
        obra.recalcular_previsao_termino(save=True)
        self._clear_aditivos_prefetch(obra)
        return obra

    def to_representation(self, instance):
        self._clear_aditivos_prefetch(instance)
        return ObraSerializer(instance, context=self.context).data


class VincularEngenheiroSerializer(serializers.Serializer):
    engenheiro_id = serializers.IntegerField(required=True)

    def validate_engenheiro_id(self, value):
        if not Engenheiro.objects.filter(id=value).exists():
            raise serializers.ValidationError('Engenheiro não encontrado.')
        return value


class PastaDocumentoSerializer(serializers.ModelSerializer):
    criado_por_nome = serializers.CharField(source='criado_por.nome', read_only=True)
    caminho_completo = serializers.SerializerMethodField()
    total_subpastas = serializers.SerializerMethodField()
    total_documentos = serializers.SerializerMethodField()

    class Meta:
        from .models import PastaDocumento
        model = PastaDocumento
        fields = [
            'id',
            'obra',
            'nome',
            'pasta_pai',
            'eh_drive',
            'link_drive',
            'publico',
            'caminho_completo',
            'total_subpastas',
            'total_documentos',
            'criado_por',
            'criado_por_nome',
            'criado_em',
            'atualizado_em',
        ]
        read_only_fields = ['id', 'criado_por', 'criado_em', 'atualizado_em']

    def get_caminho_completo(self, obj):
        return obj.get_caminho_completo()

    def get_total_subpastas(self, obj):
        return obj.subpastas.count() if hasattr(obj, 'subpastas') else 0

    def get_total_documentos(self, obj):
        return obj.documentos.count() if hasattr(obj, 'documentos') else 0

    def validate(self, attrs):
        eh_drive = attrs.get('eh_drive', getattr(self.instance, 'eh_drive', False))
        link_drive = attrs.get('link_drive', getattr(self.instance, 'link_drive', None))
        pasta_pai = attrs.get('pasta_pai', getattr(self.instance, 'pasta_pai', None))
        obra = attrs.get('obra', getattr(self.instance, 'obra', None))

        if eh_drive and not link_drive:
            raise serializers.ValidationError({'link_drive': 'Informe o link do Google Drive para criar uma Pasta do Drive.'})

        if pasta_pai:
            if obra and pasta_pai.obra_id != obra.id:
                raise serializers.ValidationError({'pasta_pai': 'A pasta pai deve pertencer à mesma obra.'})
            if pasta_pai.eh_drive:
                raise serializers.ValidationError({'pasta_pai': 'Não é possível criar ou mover pastas para dentro de um atalho do Google Drive.'})
            if self.instance and self.instance.id:
                # Verifica ciclo na árvore de pastas
                atual = pasta_pai
                visitados = set()
                while atual:
                    if atual.id == self.instance.id:
                        raise serializers.ValidationError({'pasta_pai': 'Não é possível mover uma pasta para dentro de si mesma ou de uma subpasta sua.'})
                    if atual.id in visitados:
                        break
                    visitados.add(atual.id)
                    atual = atual.pasta_pai

        return attrs


class DocumentoObraSerializer(serializers.ModelSerializer):
    tipo_display = serializers.CharField(source='get_tipo_display', read_only=True)
    criado_por_nome = serializers.CharField(source='criado_por.nome', read_only=True)
    pasta_nome = serializers.CharField(source='pasta.nome', read_only=True, default=None)
    arquivo_url = serializers.SerializerMethodField()

    class Meta:
        from .models import DocumentoObra
        model = DocumentoObra
        fields = [
            'id',
            'obra',
            'pasta',
            'pasta_nome',
            'titulo',
            'nome_arquivo',
            'arquivo',
            'arquivo_url',
            'tipo',
            'tipo_display',
            'publico',
            'tamanho_bytes',
            'versao',
            'criado_por',
            'criado_por_nome',
            'criado_em',
            'atualizado_em',
        ]
        read_only_fields = ['id', 'criado_por', 'tamanho_bytes', 'versao', 'criado_em', 'atualizado_em']

    def get_arquivo_url(self, obj):
        if obj.arquivo:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.arquivo.url)
            return obj.arquivo.url
        return None


class MensagemObraSerializer(serializers.ModelSerializer):
    autor_nome = serializers.CharField(source='autor.nome', read_only=True)
    autor_tipo = serializers.CharField(source='autor.tipo', read_only=True)
    autor_cargo = serializers.SerializerMethodField()
    canal_display = serializers.CharField(source='get_canal_display', read_only=True)

    class Meta:
        from .models import MensagemObra
        model = MensagemObra
        fields = [
            'id',
            'obra',
            'canal',
            'canal_display',
            'autor',
            'autor_nome',
            'autor_tipo',
            'autor_cargo',
            'texto',
            'criado_em',
            'atualizado_em',
        ]
        read_only_fields = ['id', 'autor', 'criado_em', 'atualizado_em']

    def get_autor_cargo(self, obj):
        if obj.autor_id and obj.autor.tipo == 'engenheiro' and hasattr(obj.autor, 'engenheiro'):
            return obj.autor.engenheiro.cargo or 'Fiscal'
        if obj.autor_id and obj.autor.tipo == 'proinfra':
            return 'PROINFRA'
        if obj.autor_id and obj.autor.tipo == 'empresa':
            return obj.autor.cargo or 'Empresa'
        return ''

    def validate_texto(self, value):
        texto = str(value or '').strip()
        if not texto:
            raise serializers.ValidationError('A mensagem não pode estar vazia.')
        return texto

