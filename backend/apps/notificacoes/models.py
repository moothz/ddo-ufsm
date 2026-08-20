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
