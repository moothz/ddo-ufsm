import re
from django.conf import settings
from django.db import models


class Notificacao(models.Model):
    TIPO_NOVO_DIARIO = 'novo_diario'
    TIPO_DIARIO_VISTO = 'diario_visto'
    TIPO_DIARIO_COMENTADO = 'diario_comentado'
    TIPO_NOVA_MEDICAO = 'nova_medicao'
    TIPO_MEDICAO_APROVADA = 'medicao_aprovada'
    TIPO_MEDICAO_RETORNADA = 'medicao_retornada'
    TIPO_NOVA_VISTORIA = 'nova_vistoria'
    TIPO_ALERTA_DIARIO = 'alerta_diario'
    TIPO_PROBLEMA_OBRA = 'problema_obra'
    TIPO_OUTRO = 'outro'

    TIPO_CHOICES = [
        (TIPO_NOVO_DIARIO, 'Novo Diário Publicado'),
        (TIPO_DIARIO_VISTO, 'Diário Marcado como Visto'),
        (TIPO_DIARIO_COMENTADO, 'Novo Comentário em Diário'),
        (TIPO_NOVA_MEDICAO, 'Nova Medição Submetida'),
        (TIPO_MEDICAO_APROVADA, 'Medição Aprovada'),
        (TIPO_MEDICAO_RETORNADA, 'Medição Retornada com Apontamentos'),
        (TIPO_NOVA_VISTORIA, 'Nova Vistoria Registrada'),
        (TIPO_ALERTA_DIARIO, 'Alerta de Diário Atrasado'),
        (TIPO_PROBLEMA_OBRA, 'Problema Reportado em Obra'),
        (TIPO_OUTRO, 'Notificação Geral'),
    ]

    destinatario = models.ForeignKey(
        'accounts.Usuario',
        on_delete=models.CASCADE,
        related_name='notificacoes',
        verbose_name='Destinatário'
    )
    obra = models.ForeignKey(
        'obras.Obra',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='notificacoes',
        verbose_name='Obra'
    )
    tipo = models.CharField(
        max_length=50,
        choices=TIPO_CHOICES,
        default=TIPO_OUTRO,
        verbose_name='Tipo de Notificação'
    )
    titulo = models.CharField(
        max_length=255,
        verbose_name='Título'
    )
    mensagem = models.TextField(
        verbose_name='Mensagem'
    )
    link = models.CharField(
        max_length=255,
        blank=True,
        default='',
        verbose_name='Link de Redirecionamento'
    )
    lida = models.BooleanField(
        default=False,
        verbose_name='Lida'
    )
    criado_em = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Data de Criação'
    )
    atualizado_em = models.DateTimeField(
        auto_now=True,
        verbose_name='Atualizado em'
    )

    class Meta:
        verbose_name = 'Notificação'
        verbose_name_plural = 'Notificações'
        ordering = ['lida', '-criado_em']

    def __str__(self):
        return f"[{'Lida' if self.lida else 'Não Lida'}] {self.titulo} para {self.destinatario.nome}"


def default_respostas_rapidas_diario():
    return ['De Acordo']


def instituicao_logo_upload_path(instance, filename):
    return f"instituicao/logo/{filename}"


class ConfiguracaoSistema(models.Model):
    # Identidade Institucional (editável pelo administrador no painel)
    instituicao_nome = models.CharField(
        max_length=255,
        default='Universidade Federal de Santa Maria',
        blank=True,
        verbose_name='Nome da Instituição',
    )
    instituicao_sigla = models.CharField(
        max_length=40,
        default='UFSM',
        blank=True,
        verbose_name='Sigla da Instituição',
    )
    orgao_nome = models.CharField(
        max_length=255,
        default='Pró-Reitoria de Infraestrutura',
        blank=True,
        verbose_name='Nome do Órgão / Pró-Reitoria',
    )
    orgao_sigla = models.CharField(
        max_length=40,
        default='PROINFRA',
        blank=True,
        verbose_name='Sigla do Órgão',
    )
    setor_nome = models.CharField(
        max_length=255,
        default='',
        blank=True,
        verbose_name='Nome do Setor / Coordenação',
        help_text='Exibido opcionalmente em assinaturas de e-mail (ex: Coordenação de Obras)',
    )
    campus_padrao = models.CharField(
        max_length=255,
        default='',
        blank=True,
        verbose_name='Localização / Campus Padrão',
        help_text='Texto exibido quando uma obra não tiver endereço preenchido',
    )
    cor_primaria = models.CharField(
        max_length=20,
        default='#21376b',
        blank=True,
        verbose_name='Cor Primária (Hex)',
    )
    logo = models.FileField(
        upload_to=instituicao_logo_upload_path,
        null=True,
        blank=True,
        verbose_name='Logo da Instituição',
    )

    # Notificações e E-mail
    email_notificacoes_ativas = models.BooleanField(
        default=True,
        verbose_name='Envio de E-mails Ativo',
        help_text='Ativa ou pausa todos os disparos de e-mail do sistema'
    )
    email_cadastro_empresa_ativo = models.BooleanField(
        default=True,
        verbose_name='E-mail de Boas-vindas da Empresa',
        help_text='Envia e-mail informando credenciais (CNPJ e senha) ao cadastrar empresa'
    )
    email_alerta_diarios_ativo = models.BooleanField(
        default=True,
        verbose_name='Alerta Periódico de Diários Atrasados',
        help_text='Envia e-mails semanais e por limiar para empresas e fiscais'
    )
    limiar_alerta_padrao_dias = models.IntegerField(
        default=5,
        verbose_name='Limiar Padrão sem Diário (dias)'
    )
    copa_email_remetente = models.EmailField(
        default='',
        blank=True,
        verbose_name='E-mail Remetente Institucional'
    )
    respostas_rapidas_diario = models.JSONField(
        default=default_respostas_rapidas_diario,
        blank=True,
        verbose_name='Respostas Rápidas para Comentários de Diário',
        help_text='Lista de textos pré-configurados exibidos como botões rápidos nos comentários de fiscalização'
    )
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Configuração do Sistema'
        verbose_name_plural = 'Configurações do Sistema'

    @classmethod
    def get_solo(cls):
        cor_env = str(getattr(settings, 'COR_PRIMARIA', '#21376b') or '#21376b').strip()
        if not re.match(r'^#[0-9a-fA-F]{6}$', cor_env):
            cor_env = '#21376b'
        defaults = {
            'instituicao_nome': getattr(settings, 'INSTITUICAO_NOME', 'Universidade Federal de Santa Maria'),
            'instituicao_sigla': getattr(settings, 'INSTITUICAO_SIGLA', 'UFSM'),
            'orgao_nome': getattr(settings, 'ORGAO_NOME', 'Pró-Reitoria de Infraestrutura'),
            'orgao_sigla': getattr(settings, 'ORGAO_SIGLA', 'PROINFRA'),
            'setor_nome': getattr(settings, 'SETOR_NOME', ''),
            'campus_padrao': getattr(settings, 'INSTITUICAO_CAMPUS_PADRAO', ''),
            'cor_primaria': cor_env,
            'copa_email_remetente': getattr(settings, 'EMAIL_HOST_USER', '') or '',
        }
        obj, _ = cls.objects.get_or_create(id=1, defaults=defaults)
        return obj

    def get_cor_primaria(self):
        cor = str(self.cor_primaria or '').strip()
        if re.match(r'^#[0-9a-fA-F]{6}$', cor):
            return cor
        return '#21376b'

    def get_logo_url(self, request=None):
        if self.logo:
            try:
                if request:
                    return request.build_absolute_uri(self.logo.url)
                return self.logo.url
            except Exception:
                return None
        return None

    def get_site_url(self):
        site_url = str(getattr(settings, 'SITE_URL', '') or '').strip().rstrip('/')
        if site_url:
            return site_url
        allowed = [
            h.strip() for h in getattr(settings, 'ALLOWED_HOSTS', ['localhost'])
            if h and h.strip() not in ('*', 'backend', 'nginx', '127.0.0.1')
        ]
        # Prefere domínio público em vez de localhost se disponível
        public_hosts = [h for h in allowed if h != 'localhost']
        host = public_hosts[0] if public_hosts else (allowed[0] if allowed else 'localhost')
        scheme = 'https' if (not getattr(settings, 'DEBUG', False) and host != 'localhost') else 'http'
        return f'{scheme}://{host}'

    def get_identidade_dict(self, request=None):
        inst_nome = (self.instituicao_nome or getattr(settings, 'INSTITUICAO_NOME', '') or '').strip()
        inst_sigla = (self.instituicao_sigla or getattr(settings, 'INSTITUICAO_SIGLA', '') or '').strip()
        orgao_nome = (self.orgao_nome or getattr(settings, 'ORGAO_NOME', '') or '').strip()
        orgao_sigla = (self.orgao_sigla or getattr(settings, 'ORGAO_SIGLA', '') or 'PROINFRA').strip()
        setor_nome = (self.setor_nome or getattr(settings, 'SETOR_NOME', '') or '').strip()
        campus_padrao = (
            self.campus_padrao
            or getattr(settings, 'INSTITUICAO_CAMPUS_PADRAO', '')
            or (f'Campus {inst_sigla}' if inst_sigla else 'Local não informado')
        ).strip()
        sistema_nome = (getattr(settings, 'SISTEMA_NOME', 'Controle de Obras') or 'Controle de Obras').strip()
        cor_primaria = self.get_cor_primaria()

        orgao_instituicao = ' '.join(p for p in [orgao_sigla, inst_sigla] if p).strip() or sistema_nome
        orgao_barra_instituicao = ' / '.join(p for p in [orgao_sigla, inst_sigla] if p).strip() or orgao_sigla
        sigla_sistema = f'DDO-{inst_sigla}' if inst_sigla else 'DDO'
        prefixo_partes = ['DDO', orgao_sigla, inst_sigla]
        prefixo_email = '[' + ' '.join(p for p in prefixo_partes if p) + ']'
        subtitulo_institucional = ' — '.join(p for p in [orgao_nome, inst_sigla] if p).strip() or inst_nome
        rodape_institucional = ' — '.join(p for p in [inst_nome, orgao_sigla] if p).strip() or sistema_nome

        return {
            'instituicao_nome': inst_nome,
            'instituicao_sigla': inst_sigla,
            'orgao_nome': orgao_nome,
            'orgao_sigla': orgao_sigla,
            'setor_nome': setor_nome,
            'campus_padrao': campus_padrao,
            'cor_primaria': cor_primaria,
            'sistema_nome': sistema_nome,
            'sigla_sistema': sigla_sistema,
            'orgao_instituicao': orgao_instituicao,
            'orgao_barra_instituicao': orgao_barra_instituicao,
            'subtitulo_institucional': subtitulo_institucional,
            'rodape_institucional': rodape_institucional,
            'prefixo_email': prefixo_email,
            'logo_url': self.get_logo_url(request=request),
        }

    def get_respostas_rapidas_diario(self):
        if not isinstance(self.respostas_rapidas_diario, list):
            return default_respostas_rapidas_diario()
        limpas = []
        vistas = set()
        for item in self.respostas_rapidas_diario:
            texto = str(item or '').strip()
            if texto and texto.lower() not in vistas:
                vistas.add(texto.lower())
                limpas.append(texto)
        return limpas

    def __str__(self):
        return f"Configurações Gerais ({self.orgao_sigla} {self.instituicao_sigla} — E-mails: {'Ativos' if self.email_notificacoes_ativas else 'Inativos'})"
