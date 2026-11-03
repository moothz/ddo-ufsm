from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models


class UsuarioManager(BaseUserManager):
    def create_user(self, username=None, email=None, password=None, nome='', tipo='proinfra', **extra_fields):
        if not nome:
            raise ValueError('O usuário deve ter um nome.')

        email = self.normalize_email(email) if email else None
        user = self.model(
            username=username,
            email=email,
            nome=nome,
            tipo=tipo,
            **extra_fields
        )
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, username, password=None, email=None, nome='Administrador', **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('tipo', 'proinfra')
        extra_fields.setdefault('ativo', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser precisa ter is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser precisa ter is_superuser=True.')

        return self.create_user(
            username=username,
            email=email,
            password=password,
            nome=nome,
            **extra_fields
        )


class Usuario(AbstractBaseUser, PermissionsMixin):
    TIPO_PROINFRA = 'proinfra'
    TIPO_ENGENHEIRO = 'engenheiro'
    TIPO_EMPRESA = 'empresa'

    TIPO_CHOICES = [
        (TIPO_PROINFRA, 'PROINFRA'),
        (TIPO_ENGENHEIRO, 'Engenheiro'),
        (TIPO_EMPRESA, 'Empresa'),
    ]

    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES, default=TIPO_PROINFRA)
    username = models.CharField(max_length=150, unique=True, null=True, blank=True)
    email = models.EmailField(unique=True, null=True, blank=True)
    nome = models.CharField(max_length=255)
    ativo = models.BooleanField(default=True, help_text='Define se o usuário está ativo no sistema.')
    is_staff = models.BooleanField(default=False, help_text='Define se o usuário pode acessar o Django Admin.')

    # Preferências de Notificação
    notif_medicao_retornada = models.BooleanField(default=True)
    notif_medicao_aprovada = models.BooleanField(default=True)
    notif_nova_vistoria = models.BooleanField(default=True)
    notif_diario_visto = models.BooleanField(default=True)
    notif_diario_comentado = models.BooleanField(default=True)
    notif_alerta_diario = models.BooleanField(default=True)
    notif_nova_medicao = models.BooleanField(default=True)
    notif_novo_diario = models.BooleanField(default=True)

    cpf = models.CharField(
        max_length=11,
        unique=True,
        null=True,
        blank=True,
        verbose_name='CPF',
        help_text='11 dígitos numéricos do CPF do usuário'
    )
    empresa_vinculada = models.ForeignKey(
        'Empresa',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='membros',
        verbose_name='Empresa Vinculada'
    )
    cargo = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='Cargo/Função'
    )

    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    objects = UsuarioManager()

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['nome']

    class Meta:
        verbose_name = 'Usuário'
        verbose_name_plural = 'Usuários'
        ordering = ['-criado_em']

    def __str__(self):
        return f"{self.nome} ({self.get_tipo_display()})"

    @property
    def is_active(self):
        return self.ativo

    @is_active.setter
    def is_active(self, value):
        self.ativo = bool(value)

    @property
    def empresa(self):
        try:
            return self.empresa_perfil
        except Exception:
            pass
        if self.empresa_vinculada_id:
            return self.empresa_vinculada
        raise AttributeError(f"Usuário {self.nome} não possui empresa associada.")


class Engenheiro(models.Model):
    usuario = models.OneToOneField(
        Usuario,
        on_delete=models.CASCADE,
        related_name='engenheiro',
        verbose_name='Usuário'
    )
    siape = models.CharField(
        max_length=20,
        unique=True,
        verbose_name='SIAPE',
        help_text='Matrícula SIAPE do Engenheiro (utilizado para login)'
    )
    cargo = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='Cargo/Função',
        help_text='Ex: Engenheiro Civil, Arquiteto, Técnico em Edificações'
    )
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Engenheiro'
        verbose_name_plural = 'Engenheiros'
        ordering = ['usuario__nome']

    def __str__(self):
        return f"{self.usuario.nome} - SIAPE: {self.siape}"


class Empresa(models.Model):
    usuario = models.OneToOneField(
        Usuario,
        on_delete=models.CASCADE,
        related_name='empresa_perfil',
        verbose_name='Usuário'
    )
    cnpj = models.CharField(
        max_length=14,
        unique=True,
        verbose_name='CNPJ',
        help_text='CNPJ da Empresa com 14 dígitos (apenas números)'
    )
    razao_social = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='Razão Social'
    )
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Empresa'
        verbose_name_plural = 'Empresas'
        ordering = ['usuario__nome']

    def __str__(self):
        return f"{self.razao_social or self.usuario.nome} - CNPJ: {self.cnpj}"
