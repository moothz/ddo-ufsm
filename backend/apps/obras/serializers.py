import datetime
from decimal import Decimal
from rest_framework import serializers
from apps.accounts.models import Engenheiro, Empresa
from apps.accounts.serializers import UsuarioSerializer, to_title_case
from .models import Obra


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
            'quantidade',
            'unidade',
            'area_total',
            'data_inicio',
            'previsao_termino',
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
            'data_inicio',
            'previsao_termino',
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
            'quantidade',
            'unidade',
            'valor_contrato',
            'data_inicio',
            'previsao_termino',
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

    def to_representation(self, instance):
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

