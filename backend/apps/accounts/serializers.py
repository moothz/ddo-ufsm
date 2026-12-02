import json
import os
import re
from django.conf import settings
from django.contrib.auth import get_user_model, authenticate
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email
from django.db import transaction
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken, TokenError
from .models import Engenheiro, Empresa

Usuario = get_user_model()


def _parse_and_validate_emails(raw_value):
    """Normaliza e valida uma lista de e-mails adicionais (aceita list, JSON string ou string separada por vírgula)."""
    if raw_value is None or raw_value == '':
        return []
    if isinstance(raw_value, str):
        stripped = raw_value.strip()
        if not stripped:
            return []
        if stripped.startswith('['):
            try:
                parsed = json.loads(stripped)
            except (ValueError, TypeError):
                raise serializers.ValidationError('Formato inválido para lista de e-mails adicionais.')
        else:
            parsed = [p.strip() for p in re.split(r'[,;\n]+', stripped) if p.strip()]
    elif isinstance(raw_value, (list, tuple)):
        parsed = list(raw_value)
    else:
        raise serializers.ValidationError('E-mails adicionais devem ser informados como uma lista.')

    limpos = []
    vistos = set()
    for item in parsed:
        email = str(item or '').strip()
        if not email:
            continue
        try:
            validate_email(email)
        except DjangoValidationError:
            raise serializers.ValidationError(f'E-mail adicional inválido: {email}')
        if email.lower() not in vistos:
            vistos.add(email.lower())
            limpos.append(email)
    return limpos


def _validate_logo_file(file_obj):
    if not file_obj:
        return file_obj
    max_mb = getattr(settings, 'MAX_UPLOAD_SIZE_MB', 50)
    if file_obj.size > max_mb * 1024 * 1024:
        raise serializers.ValidationError(f'A logo excede o tamanho máximo de {max_mb}MB.')
    ext = os.path.splitext(getattr(file_obj, 'name', '') or '')[1].lower()
    allowed_exts = {'.png', '.jpg', '.jpeg', '.webp', '.gif', '.svg'}
    content_type = getattr(file_obj, 'content_type', '') or ''
    if ext not in allowed_exts and not content_type.startswith('image/'):
        raise serializers.ValidationError('Envie uma imagem válida para a logo (PNG, JPG, WEBP, GIF ou SVG).')
    return file_obj


def to_title_case(name: str) -> str:
    if not name:
        return ""
    preps = {'de', 'da', 'do', 'das', 'dos', 'e'}
    romans = {'ii', 'iii', 'iv', 'v', 'vi'}
    words = str(name).strip().split()
    result = []
    for i, w in enumerate(words):
        w_lower = w.lower()
        if i > 0 and w_lower in preps:
            result.append(w_lower)
        elif w_lower in romans:
            result.append(w.upper())
        elif "'" in w:
            parts = w.split("'")
            result.append("'".join(p.capitalize() for p in parts))
        else:
            result.append(w_lower.capitalize())
    return " ".join(result)


class UsuarioSerializer(serializers.ModelSerializer):
    siape = serializers.SerializerMethodField()
    engenheiro_id = serializers.SerializerMethodField()
    cnpj = serializers.SerializerMethodField()
    razao_social = serializers.SerializerMethodField()
    logo_url = serializers.SerializerMethodField()
    emails_adicionais = serializers.SerializerMethodField()

    class Meta:
        model = Usuario
        fields = [
            'id',
            'username',
            'email',
            'nome',
            'tipo',
            'ativo',
            'is_staff',
            'siape',
            'engenheiro_id',
            'cnpj',
            'razao_social',
            'logo_url',
            'emails_adicionais',
            'notif_medicao_retornada',
            'notif_medicao_aprovada',
            'notif_nova_vistoria',
            'notif_diario_visto',
            'notif_diario_comentado',
            'notif_alerta_diario',
            'notif_nova_medicao',
            'notif_novo_diario',
            'notif_somente_obras_vinculadas',
            'criado_em',
            'atualizado_em',
        ]
        read_only_fields = ['id', 'username', 'tipo', 'is_staff', 'criado_em', 'atualizado_em']

    def get_siape(self, obj):
        if obj.tipo == 'engenheiro' and hasattr(obj, 'engenheiro'):
            return obj.engenheiro.siape
        return None

    def get_engenheiro_id(self, obj):
        if obj.tipo == 'engenheiro' and hasattr(obj, 'engenheiro'):
            return obj.engenheiro.id
        return None

    def _get_empresa_obj(self, obj):
        if obj.tipo != 'empresa':
            return None
        try:
            return obj.empresa
        except AttributeError:
            return None

    def get_cnpj(self, obj):
        emp = self._get_empresa_obj(obj)
        return emp.cnpj if emp else None

    def get_razao_social(self, obj):
        emp = self._get_empresa_obj(obj)
        return emp.razao_social if emp else None

    def get_logo_url(self, obj):
        emp = self._get_empresa_obj(obj)
        if emp and emp.logo:
            try:
                request = self.context.get('request')
                if request:
                    return request.build_absolute_uri(emp.logo.url)
                return emp.logo.url
            except Exception:
                return None
        return None

    def get_emails_adicionais(self, obj):
        emp = self._get_empresa_obj(obj)
        if emp and isinstance(emp.emails_adicionais, list):
            return emp.emails_adicionais
        return []


class UsuarioMeUpdateSerializer(serializers.ModelSerializer):
    senha_atual = serializers.CharField(write_only=True, required=False, allow_blank=True)
    nova_senha = serializers.CharField(write_only=True, required=False, allow_blank=True, min_length=6)
    logo = serializers.FileField(write_only=True, required=False, allow_null=True)
    remover_logo = serializers.BooleanField(write_only=True, required=False, default=False)
    emails_adicionais = serializers.JSONField(write_only=True, required=False)

    class Meta:
        model = Usuario
        fields = [
            'nome',
            'email',
            'senha_atual',
            'nova_senha',
            'logo',
            'remover_logo',
            'emails_adicionais',
            'notif_medicao_retornada',
            'notif_medicao_aprovada',
            'notif_nova_vistoria',
            'notif_diario_visto',
            'notif_diario_comentado',
            'notif_alerta_diario',
            'notif_nova_medicao',
            'notif_novo_diario',
            'notif_somente_obras_vinculadas',
        ]

    def validate_logo(self, value):
        return _validate_logo_file(value)

    def validate_emails_adicionais(self, value):
        return _parse_and_validate_emails(value)

    def validate(self, attrs):
        nova_senha = attrs.get('nova_senha')
        senha_atual = attrs.get('senha_atual')

        if nova_senha:
            if not senha_atual:
                raise serializers.ValidationError({'senha_atual': 'A senha atual é obrigatória para definir uma nova senha.'})
            if not self.instance.check_password(senha_atual):
                raise serializers.ValidationError({'senha_atual': 'A senha atual informada está incorreta.'})

        return attrs

    def update(self, instance, validated_data):
        senha_atual = validated_data.pop('senha_atual', None)
        nova_senha = validated_data.pop('nova_senha', None)
        logo = validated_data.pop('logo', None)
        remover_logo = validated_data.pop('remover_logo', False)
        has_emails_adicionais = 'emails_adicionais' in validated_data
        emails_adicionais = validated_data.pop('emails_adicionais', None)

        if nova_senha:
            instance.set_password(nova_senha)

        user = super().update(instance, validated_data)

        empresa = getattr(user, 'empresa_perfil', None)
        if empresa:
            update_fields = []
            if remover_logo:
                empresa.logo = None
                update_fields.append('logo')
            elif logo is not None:
                empresa.logo = logo
                update_fields.append('logo')

            if has_emails_adicionais:
                empresa.emails_adicionais = emails_adicionais or []
                update_fields.append('emails_adicionais')

            if update_fields:
                empresa.save(update_fields=update_fields + ['atualizado_em'])

        return user


class CustomTokenObtainPairSerializer(serializers.Serializer):
    login = serializers.CharField(required=True, write_only=True)
    senha = serializers.CharField(required=True, write_only=True, style={'input_type': 'password'})
    tipo = serializers.CharField(required=False, allow_blank=True, write_only=True)

    def validate(self, attrs):
        login = attrs.get('login')
        senha = attrs.get('senha')
        tipo = attrs.get('tipo') or None

        request = self.context.get('request')
        user = authenticate(request=request, login=login, senha=senha, tipo=tipo)

        if not user:
            raise serializers.ValidationError({
                'detail': 'Credenciais inválidas ou conta inativa.'
            })

        if not user.ativo:
            raise serializers.ValidationError({
                'detail': 'Esta conta de usuário foi desativada pela administração.'
            })

        refresh = RefreshToken.for_user(user)

        return {
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'user': UsuarioSerializer(user, context={'request': request}).data
        }


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField(required=True)

    def validate(self, attrs):
        self.token = attrs['refresh']
        return attrs

    def save(self, **kwargs):
        try:
            token = RefreshToken(self.token)
            token.blacklist()
        except TokenError:
            raise serializers.ValidationError({'refresh': 'Token inválido ou expirado.'})


class EngenheiroSerializer(serializers.ModelSerializer):
    nome = serializers.CharField(source='usuario.nome')
    email = serializers.EmailField(source='usuario.email', required=False, allow_null=True, allow_blank=True)
    ativo = serializers.BooleanField(source='usuario.ativo', required=False, default=True)
    senha = serializers.CharField(write_only=True, required=False, allow_blank=True, min_length=6)
    usuario_id = serializers.IntegerField(source='usuario.id', read_only=True)

    class Meta:
        model = Engenheiro
        fields = [
            'id',
            'usuario_id',
            'siape',
            'cargo',
            'nome',
            'email',
            'ativo',
            'senha',
            'criado_em',
            'atualizado_em',
        ]
        read_only_fields = ['id', 'usuario_id', 'criado_em', 'atualizado_em']

    def validate_siape(self, value):
        value = str(value).strip()
        qs = Engenheiro.objects.filter(siape=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('Já existe um engenheiro cadastrado com este SIAPE.')

        user_qs = Usuario.objects.filter(username=value)
        if self.instance and self.instance.usuario:
            user_qs = user_qs.exclude(pk=self.instance.usuario.pk)
        for u in user_qs:
            if hasattr(u, 'engenheiro') or u.tipo != 'engenheiro':
                raise serializers.ValidationError('Já existe um usuário cadastrado com este SIAPE.')

        return value

    def validate(self, attrs):
        attrs = super().validate(attrs)
        usuario_data = attrs.get('usuario', {})
        email = usuario_data.get('email')
        if email:
            qs = Usuario.objects.filter(email__iexact=email)
            if self.instance and self.instance.usuario:
                qs = qs.exclude(pk=self.instance.usuario.pk)
            siape = attrs.get('siape')
            if siape:
                qs = qs.exclude(username=str(siape).strip(), engenheiro__isnull=True)
            if qs.exists():
                raise serializers.ValidationError({'email': 'Este e-mail já está sendo utilizado por outro usuário.'})
        return attrs

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if data.get('nome'):
            data['nome'] = to_title_case(data['nome'])
        return data

    def create(self, validated_data):
        usuario_data = validated_data.pop('usuario', {})
        senha = validated_data.pop('senha', None)
        siape = validated_data['siape']
        nome = to_title_case(usuario_data.get('nome', ''))

        with transaction.atomic():
            usuario = Usuario.objects.filter(username=siape).first()
            if usuario:
                if hasattr(usuario, 'engenheiro'):
                    raise serializers.ValidationError({'siape': 'Já existe um fiscal/engenheiro associado a este SIAPE.'})
                usuario.nome = nome
                usuario.email = usuario_data.get('email') or None
                usuario.tipo = 'engenheiro'
                usuario.ativo = usuario_data.get('ativo', True)
            else:
                usuario = Usuario.objects.create(
                    username=siape,
                    nome=nome,
                    email=usuario_data.get('email') or None,
                    tipo='engenheiro',
                    ativo=usuario_data.get('ativo', True)
                )
            if senha:
                usuario.set_password(senha)
            else:
                usuario.set_unusable_password()
            usuario.save()

            engenheiro = Engenheiro.objects.create(usuario=usuario, **validated_data)
            return engenheiro

    def update(self, instance, validated_data):
        usuario_data = validated_data.pop('usuario', {})
        senha = validated_data.pop('senha', None)
        siape = validated_data.get('siape', instance.siape)

        with transaction.atomic():
            usuario = instance.usuario
            if 'nome' in usuario_data:
                usuario.nome = to_title_case(usuario_data['nome'])
            if 'email' in usuario_data:
                usuario.email = usuario_data['email'] or None
            if 'ativo' in usuario_data:
                usuario.ativo = usuario_data['ativo']
            if siape != instance.siape:
                usuario.username = siape
            if senha:
                usuario.set_password(senha)
            usuario.save()

            instance.siape = siape
            if 'cargo' in validated_data:
                instance.cargo = validated_data['cargo']
            instance.save()
            return instance


class EmpresaSerializer(serializers.ModelSerializer):
    cnpj = serializers.CharField(max_length=20)
    nome = serializers.CharField(source='usuario.nome')
    email = serializers.EmailField(source='usuario.email', required=False, allow_null=True, allow_blank=True)
    ativo = serializers.BooleanField(source='usuario.ativo', required=False, default=True)
    senha = serializers.CharField(write_only=True, required=False, allow_blank=True, min_length=6)
    usuario_id = serializers.IntegerField(source='usuario.id', read_only=True)
    logo = serializers.FileField(required=False, allow_null=True)
    logo_url = serializers.SerializerMethodField()
    remover_logo = serializers.BooleanField(write_only=True, required=False, default=False)
    emails_adicionais = serializers.JSONField(required=False, default=list)

    class Meta:
        model = Empresa
        fields = [
            'id',
            'usuario_id',
            'cnpj',
            'razao_social',
            'nome',
            'email',
            'emails_adicionais',
            'logo',
            'logo_url',
            'remover_logo',
            'ativo',
            'senha',
            'criado_em',
            'atualizado_em',
        ]
        read_only_fields = ['id', 'usuario_id', 'logo_url', 'criado_em', 'atualizado_em']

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

    def validate_logo(self, value):
        return _validate_logo_file(value)

    def validate_emails_adicionais(self, value):
        return _parse_and_validate_emails(value)

    def validate_cnpj(self, value):
        cnpj_clean = re.sub(r'\D', '', str(value))
        if len(cnpj_clean) != 14:
            raise serializers.ValidationError('O CNPJ deve conter exatamente 14 dígitos.')
        qs = Empresa.objects.filter(cnpj=cnpj_clean)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('Já existe uma empresa cadastrada com este CNPJ.')

        user_qs = Usuario.objects.filter(username=cnpj_clean)
        if self.instance and self.instance.usuario:
            user_qs = user_qs.exclude(pk=self.instance.usuario.pk)
        for u in user_qs:
            if hasattr(u, 'empresa_perfil') or u.tipo != 'empresa':
                raise serializers.ValidationError('Já existe um usuário cadastrado com este identificador (CNPJ).')

        return cnpj_clean

    def validate(self, attrs):
        attrs = super().validate(attrs)
        usuario_data = attrs.get('usuario', {})
        email = usuario_data.get('email')
        if email:
            qs = Usuario.objects.filter(email__iexact=email)
            if self.instance and self.instance.usuario:
                qs = qs.exclude(pk=self.instance.usuario.pk)
            cnpj = attrs.get('cnpj')
            if cnpj:
                cnpj_clean = re.sub(r'\D', '', str(cnpj))
                qs = qs.exclude(username=cnpj_clean, empresa_perfil__isnull=True)
            if qs.exists():
                raise serializers.ValidationError({'email': 'Este e-mail já está sendo utilizado por outro usuário.'})
        return attrs

    def create(self, validated_data):
        usuario_data = validated_data.pop('usuario', {})
        senha = validated_data.pop('senha', None)
        validated_data.pop('remover_logo', None)
        cnpj = validated_data['cnpj']
        razao_social = validated_data.get('razao_social', '')

        with transaction.atomic():
            usuario = Usuario.objects.filter(username=cnpj).first()
            if usuario:
                if hasattr(usuario, 'empresa_perfil'):
                    raise serializers.ValidationError({'cnpj': 'Já existe uma empresa cadastrada com este CNPJ.'})
                usuario.nome = usuario_data.get('nome') or razao_social or f"Empresa {cnpj}"
                usuario.email = usuario_data.get('email') or None
                usuario.tipo = 'empresa'
                usuario.ativo = usuario_data.get('ativo', True)
            else:
                usuario = Usuario.objects.create(
                    username=cnpj,
                    nome=usuario_data.get('nome') or razao_social or f"Empresa {cnpj}",
                    email=usuario_data.get('email') or None,
                    tipo='empresa',
                    ativo=usuario_data.get('ativo', True)
                )
            senha_usada = senha or '123456'
            usuario.set_password(senha_usada)
            usuario.save()

            empresa = Empresa.objects.create(usuario=usuario, **validated_data)

            # Disparar e-mail de boas-vindas se houver e-mail cadastrado
            if empresa.get_emails_notificacao():
                try:
                    from apps.notificacoes.tasks import enviar_email_boas_vindas_empresa
                    enviar_email_boas_vindas_empresa.delay(empresa.id, senha_usada)
                except Exception:
                    pass

            return empresa

    def update(self, instance, validated_data):
        usuario_data = validated_data.pop('usuario', {})
        senha = validated_data.pop('senha', None)
        remover_logo = validated_data.pop('remover_logo', False)
        cnpj = validated_data.get('cnpj', instance.cnpj)

        with transaction.atomic():
            usuario = instance.usuario
            if 'nome' in usuario_data:
                usuario.nome = usuario_data['nome']
            if 'email' in usuario_data:
                usuario.email = usuario_data['email'] or None
            if 'ativo' in usuario_data:
                usuario.ativo = usuario_data['ativo']
            if cnpj != instance.cnpj:
                usuario.username = cnpj
            if senha:
                usuario.set_password(senha)
            usuario.save()

            instance.cnpj = cnpj
            if 'razao_social' in validated_data:
                instance.razao_social = validated_data['razao_social']
            if 'emails_adicionais' in validated_data:
                instance.emails_adicionais = validated_data['emails_adicionais']
            if remover_logo:
                instance.logo = None
            elif 'logo' in validated_data and validated_data['logo'] is not None:
                instance.logo = validated_data['logo']
            instance.save()
            return instance


class EmpresaMembroSerializer(serializers.ModelSerializer):
    senha = serializers.CharField(write_only=True, required=False, allow_blank=True, min_length=6)
    cpf = serializers.CharField(max_length=20)

    class Meta:
        model = Usuario
        fields = [
            'id',
            'nome',
            'cpf',
            'email',
            'cargo',
            'ativo',
            'senha',
            'criado_em',
        ]
        read_only_fields = ['id', 'criado_em']

    def validate_cpf(self, value):
        if not value:
            raise serializers.ValidationError('O CPF é obrigatório.')
        cpf_clean = re.sub(r'\D', '', str(value))
        if len(cpf_clean) != 11:
            raise serializers.ValidationError('O CPF deve conter exatamente 11 dígitos.')
        qs = Usuario.objects.filter(cpf=cpf_clean)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('Já existe um usuário cadastrado com este CPF.')
        return cpf_clean

    def create(self, validated_data):
        senha = validated_data.pop('senha', None) or '123456'
        empresa = self.context.get('empresa')
        cpf = validated_data['cpf']
        email = validated_data.get('email') or None

        usuario = Usuario(
            username=f"cpf_{cpf}",
            tipo='empresa',
            empresa_vinculada=empresa,
            **validated_data
        )
        usuario.set_password(senha)
        usuario.save()
        return usuario

    def update(self, instance, validated_data):
        senha = validated_data.pop('senha', None)
        if senha:
            instance.set_password(senha)
        for attr, val in validated_data.items():
            setattr(instance, attr, val)
        instance.save()
        return instance

    def update(self, instance, validated_data):
        usuario_data = validated_data.pop('usuario', {})
        senha = validated_data.pop('senha', None)
        cnpj = validated_data.get('cnpj', instance.cnpj)

        with transaction.atomic():
            usuario = instance.usuario
            if 'nome' in usuario_data:
                usuario.nome = usuario_data['nome']
            if 'email' in usuario_data:
                usuario.email = usuario_data['email'] or None
            if 'ativo' in usuario_data:
                usuario.ativo = usuario_data['ativo']
            if cnpj != instance.cnpj:
                usuario.username = cnpj
            if senha:
                usuario.set_password(senha)
            usuario.save()

            if 'razao_social' in validated_data:
                instance.razao_social = validated_data['razao_social']
            instance.cnpj = cnpj
            instance.save()
            return instance
