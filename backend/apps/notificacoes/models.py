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


class ConfiguracaoSistema(models.Model):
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
        default='copaproinfra@ufsm.br',
        verbose_name='E-mail Remetente COPA'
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
        obj, _ = cls.objects.get_or_create(id=1)
        return obj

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
        return f"Configurações Gerais (E-mails: {'Ativos' if self.email_notificacoes_ativas else 'Inativos'})"
